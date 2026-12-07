"""Shared data access for the 2026-11-03 session: water phantom (testDa) and in-vivo rat brain (testD, testE), surface coil.

Import with (from any working directory):
    import sys; sys.path.insert(0, "<repo>/docs/data"); import nov03_common as c

Read-only with respect to experiments/. Image caches live under runs/nov03_cache/ (npz).
Reuses the protocol parser, view splitter and FFT conventions of oct18_common / oct29_common:
* raw(tag)      complex64 (volumes, slices, raw_views, samples); raw_views in ACQUISITION order.
* images(tag)   float32   (volumes, slices, PE, RO); row = phase encode, col = readout.
                Plain centric-reordered FFT magnitude, navigator corrections OFF.
All three scans are nav_on 1 / ETL 16 / NO_VIEWS 144 (16 volume-navigator echoes + 128 imaging views per slice).
view_contract() checks that every volume honours that layout (the 29 October tm4 run did not).
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import uuid
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"
PLAN = EXP / "2026-11-03_scan_plan"
CACHE = ROOT / "runs/nov03_cache"
FIG = ROOT / "docs/figures/physical_scanner_2026-11-03"
CACHE_REVISION = "nov03-direct-fft-v1"

sys.path.insert(0, str(ROOT / "docs/data"))
sys.path.insert(0, str(ROOT / "scanner/recon"))
import oct18_common as c18  # noqa: E402  (pure helpers only; its registry is not used)

_PRIMARY = OrderedDict([
    ("testDa", "FSE-DWI_11-03-2026_v184_testDa/FSE-DWI_11-03-2026_v184_testDa.MRD"),
    ("testD", "FSE-DWI_11-03-2026_v184_testD/FSE-DWI_11-03-2026_v184_testD.MRD"),
    ("testE", "FSE-DWI_11-03-2026_v184_testE/FSE-DWI_11-03-2026_v184_testE.MRD"),
])
SAMPLE = {"testDa": "water phantom", "testD": "in vivo", "testE": "in vivo"}
FID_MRD = EXP / "FID_11-03-2026/84835_000_0.MRD"
T2_MRD = EXP / "T2_11-03-2026/84837_000_0.MRD"
T2_NII = EXP / "T2_11-03-2026/84837_grp1.nii.gz"
VENDOR = OrderedDict([("FID 84835", FID_MRD), ("T2 84837", T2_MRD)])


def _ticks(text):
    return int(re.search(r":AcquisitionStartTime\s+(\d+)", text)[1])


def _build():
    scans = []
    for tag, rel in _PRIMARY.items():
        mrd = EXP / rel
        t = c18._read_header(mrd)
        scans.append(dict(tag=tag, mrd=mrd, folder=mrd.parent, aborted=False, start_ticks=_ticks(t)))
    scans.sort(key=lambda e: e["start_ticks"])
    return OrderedDict((e["tag"], e) for e in scans)


SCANS = _build()
TAGS = list(SCANS)


@lru_cache(maxsize=None)
def header(tag):
    return c18._read_header(SCANS[tag]["mrd"])


@lru_cache(maxsize=None)
def vendor_header(name):
    return c18._read_header(VENDOR[name])


@lru_cache(maxsize=None)
def protocol(tag):
    """oct18_common._protocol applied to this session's embedded PPR (same keys and conventions)."""
    c18.SCANS[f"nov03::{tag}"] = dict(tag=tag, mrd=SCANS[tag]["mrd"], aborted=False)
    p = dict(c18._protocol(f"nov03::{tag}"))
    p["tag"] = tag
    return p


def pvar(tag, name, default=None):
    return c18._var(header(tag), name, default)


def parr(tag, name):
    return c18._array(header(tag), name)


_RAW = {}


def raw(tag):
    """complex64 (volumes, slices, raw_views, samples), acquisition view order."""
    if tag not in _RAW:
        from get_mrd_3d4 import get_mrd_3d4
        k, dims, _ = get_mrd_3d4(SCANS[tag]["mrd"])
        p = protocol(tag)
        expected = [p["volumes"], 1, p["n_slices"], 1, p["no_views_raw"], p["no_samples"]]
        if list(dims) != expected:
            raise ValueError(f"{tag}: binary dimensions {dims} != embedded protocol {expected}")
        _RAW[tag] = np.ascontiguousarray(k[:, 0, :, 0])
    return _RAW[tag]


def filled_views(tag):
    """Boolean (volumes, slices, raw_views): the raw view holds nonzero data."""
    return np.any(np.abs(raw(tag)) > 0, axis=3)


def acquired_volumes(tag):
    """Boolean per volume: True only for COMPLETE volumes (every raw view of every slice has nonzero data)."""
    return filled_views(tag).all(axis=(1, 2))


def view_contract(tag):
    """Raw-view layout check for nav_on 1. Per volume: (a) all NO_VIEWS views filled; (b) the brightest readout of the
    volume-navigator block is its echo 1 and the navigator echo-1 amplitude is the largest of the 16 navigator echoes
    (an unencoded train decays); (c) in the imaging block the brightest readout is an echo 1 (the centric table puts
    the innermost lines on echo 1; ky = 0 is echo 1 of the middle shot, but a motion/eddy ky shift at high b can move
    the peak to echo 1 of the neighbouring shot, so `img_peak_is_ky0` is reported separately); (d) every imaging
    shot's echo-1 amplitude exceeds its echo-16 amplitude. A 16-vs-17 slip (29 Oct) breaks (b)-(d) in every volume
    after the first. Volumes whose signal is at the noise floor (phantom b6000) cannot pass (b)-(d) and are flagged
    by `noise_only` (navigator echo-1 peak < 5x the median per-readout peak of the whole volume)."""
    p = protocol(tag)
    r = raw(tag)
    etl, pe = p["etl"], p["pe_lines"]
    f = filled_views(tag)
    out = []
    import bare_bones_recon_fse as recon
    rows = recon.pe_rows(pe, etl, p["pe_order"])            # acquisition index -> image row
    ky0_acq = int(np.flatnonzero(rows == pe // 2)[0])
    for v in range(p["volumes"]):
        for sl in range(p["n_slices"]):
            a = np.abs(r[v, sl]).max(axis=1)                  # peak magnitude per readout
            nav, img = a[:etl], a[etl:]
            shots = img.reshape(-1, etl)
            peak = int(np.argmax(img))
            noise_only = bool(nav[0] < 5 * np.median(a))
            out.append(dict(volume=v + 1, slice=sl + 1, filled=int(f[v, sl].sum()), expected=p["no_views_raw"],
                            nav_peak_echo=int(np.argmax(nav)) + 1, img_peak_acq=peak, img_peak_echo=peak % etl + 1,
                            img_peak_shot=peak // etl + 1, img_peak_is_ky0=peak == ky0_acq,
                            echo1_gt_echo16_all_shots=bool((shots[:, 0] > shots[:, -1]).all()), noise_only=noise_only,
                            ok=bool(f[v, sl].all() and np.argmax(nav) == 0 and peak % etl == 0
                                    and (shots[:, 0] > shots[:, -1]).all())))
    return out


def split(tag, volume=0, slice_=0):
    p = protocol(tag)
    return c18.split_views(raw(tag)[volume, slice_], p["nav_on"], p["etl"], p["pe_lines"], p["pe_order"])


def _signature(tag):
    st = SCANS[tag]["mrd"].stat()
    return json.dumps(dict(revision=CACHE_REVISION, mrd=str(SCANS[tag]["mrd"]), size=st.st_size, mtime_ns=st.st_mtime_ns,
                           header_sha256=hashlib.sha256(header(tag).encode("latin-1")).hexdigest()), sort_keys=True)


def images_complex(tag):
    """complex64 (volumes, slices, PE, RO); no navigator or phase correction. Unacquired volumes are left zero."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"img_{tag}.npz"
    if f.exists():
        with np.load(f) as s:
            if str(s["signature"]) == _signature(tag):
                return s["img"]
    p = protocol(tag)
    ok = acquired_volumes(tag)
    img = np.zeros((p["volumes"], p["n_slices"], p["pe_lines"], p["no_samples"]), np.complex64)
    for v in np.flatnonzero(ok):
        for sl in range(p["n_slices"]):
            img[v, sl] = np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(split(tag, v, sl)["kspace"])))
    tmp = f.with_name(f.stem + "." + uuid.uuid4().hex + ".npz")
    np.savez_compressed(tmp, img=img, signature=_signature(tag))
    tmp.replace(f)
    return img


def images(tag):
    return np.abs(images_complex(tag)).astype(np.float32)


def kspace(tag, volume=0, slice_=0):
    """Centric-reordered imaging k-space (PE, RO) and its per-row echo index (0-based) and shot index."""
    s = split(tag, volume, slice_)
    echo = np.empty(len(s["pe_row"]), int)
    shot = np.empty(len(s["pe_row"]), int)
    echo[s["pe_row"]] = s["echo"]
    shot[s["pe_row"]] = s["shot"]
    return s["kspace"], echo, shot


def rows(tag):
    """Per-volume diffusion row dicts (b, x, y, z, big_delta_us, small_delta_us); volume i uses row i % no_diff_acq."""
    p = protocol(tag)
    return [p["b_rows"][i % p["no_diff_acq"]] for i in range(p["volumes"])]


def recon_file(tag, suffix):
    """Scanner-recon output next to the MRD, e.g. recon_file('testE', '_navigator_echoes.csv')."""
    d = SCANS[tag]["folder"]
    return d / f"{d.name}{suffix}"


def recon_json(tag, suffix=".json"):
    return json.loads(recon_file(tag, suffix).read_text().replace("NaN", "null"))


def effective_b(tag, compute=False):
    """Local-PPL primary-pathway effective b per volume (oct18_common.effective_b, strict), cached as JSON in CACHE.
    The scanner-side recon wrote `_beff.bval` = nominal (`BMatrixSource` "nominal-fallback") for all three scans.
    Returns None when not cached and compute is False (the model takes minutes)."""
    f = CACHE / f"{tag}_effective_b.json"
    if f.exists():
        d = json.loads(f.read_text())
        if d.get("signature") == _signature(tag):
            return d
    if not compute:
        return None
    protocol(tag)
    res = c18.effective_b(f"nov03::{tag}", strict=True)
    d = dict(signature=_signature(tag), source=res["BMatrixSource"], eff_b=list(map(float, res["EffectiveBValue"])),
             bmatrix=np.asarray(res["BMatrix"]).tolist(), warnings=list(map(str, res.get("BMatrixWarnings", []))))
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d))
    return d


def noise_sigma_corners(img, frac=0.12):
    return c18.noise_sigma_corners(img, frac)


def all_start_ticks():
    """Embedded :AcquisitionStartTime for the FSE-DWI scans and the two vendor series, in acquisition order."""
    d = {t: e["start_ticks"] for t, e in SCANS.items()}
    d.update({n: _ticks(vendor_header(n)) for n in VENDOR})
    return OrderedDict(sorted(d.items(), key=lambda kv: kv[1]))


def minutes_from_first():
    t = all_start_ticks()
    t0 = min(t.values())
    return OrderedDict((k, (v - t0) / 1e7 / 60) for k, v in t.items())
