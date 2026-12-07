"""Shared data access for the 2026-10-29 session: water phantom (test0) and in-vivo rat brain (tm4), surface coil.

Import with (from any working directory):
    import sys; sys.path.insert(0, "<repo>/docs/data"); import oct29_common as c

Read-only with respect to experiments/. Image caches live under runs/oct29_cache/ (npz).
Reuses the protocol parser, view splitter and FFT conventions of oct18_common / oct20_common:
* raw(tag)      complex64 (volumes, slices, raw_views, samples); raw_views in ACQUISITION order.
* images(tag)   float32   (volumes, slices, PE, RO); row = phase encode, col = readout.
                Plain centric-reordered FFT magnitude, navigator corrections OFF.
tm4 stopped at experiment 282 of 300 ("Aborted (timeout)"); acquired_volumes() marks only complete volumes.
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
EXP = ROOT / "experiments/10-29-2026"
CACHE = ROOT / "runs/oct29_cache"
FIG = ROOT / "docs/figures/physical_scanner_2026-10-29"
CACHE_REVISION = "oct29-direct-fft-v1"

sys.path.insert(0, str(ROOT / "docs/data"))
sys.path.insert(0, str(ROOT / "scanner/recon"))
import oct18_common as c18  # noqa: E402  (pure helpers only; its registry is not used)

_PRIMARY = OrderedDict([
    ("test0", "FSE-DWI_10-29-2026_v184_test0/FSE-DWI_10-29-2026_v184_test0.MRD"),
    ("tm4", "tm4/FSE/FSE-DWI_tm4.MRD"),
])
T1_NII = EXP / "tm4/T1/84457_grp1.nii.gz"
T2_NII = EXP / "tm4/T2/84459_grp1.nii.gz"


def _build():
    scans = []
    for tag, rel in _PRIMARY.items():
        mrd = EXP / rel
        t = c18._read_header(mrd)
        scans.append(dict(tag=tag, mrd=mrd, folder=mrd.parent, aborted=(tag == "tm4"),
                          start_ticks=int(re.search(r":AcquisitionStartTime\s+(\d+)", t)[1])))
    scans.sort(key=lambda e: e["start_ticks"])
    return OrderedDict((e["tag"], e) for e in scans)


SCANS = _build()
TAGS = list(SCANS)


@lru_cache(maxsize=None)
def header(tag):
    return c18._read_header(SCANS[tag]["mrd"])


@lru_cache(maxsize=None)
def protocol(tag):
    """oct18_common._protocol applied to this session's embedded PPR (same keys and conventions)."""
    c18.SCANS[f"oct29::{tag}"] = dict(tag=tag, mrd=SCANS[tag]["mrd"], aborted=False)
    p = dict(c18._protocol(f"oct29::{tag}"))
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
    f = filled_views(tag)
    return f.all(axis=(1, 2))


def partial_volumes(tag):
    f = filled_views(tag)
    return f.any(axis=(1, 2)) & ~f.all(axis=(1, 2))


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


# ------------------------------------------------------------------------------------------- tm4 recovery
# tm4 played 16 readouts per TR, not the 17 (ETL 16 + navigator) that its nav_on 2 / VIEWS_PER_SEGMENT 17 /
# NO_VIEWS 153 protocol tells the host to expect: the v1.84 nav_on 2 in-place adjustment (views_per_seg -1, no_views and
# gp_init_var rescaled) ran on already-adjusted values (dwfse/ppl interpreter reproduces it). The host filed the continuous
# readout stream into 153-view volumes, so every volume after the first is misaligned; 2700 TRs x 16 = 43200 readouts
# = 282 x 153 + 54, where the console stopped ("Aborted (timeout)"). Per TR: volume-navigator shot = 16 unencoded
# echoes; imaging shot = echoes 1-15 phase-encoded with the standard ETL16 centric table + echo 16 unencoded (PE=0).
STREAM_ETL = 16


def stream(tag="tm4"):
    """complex64 (volumes, shots, readouts per TR, samples) from the contiguous acquired readout stream."""
    p = protocol(tag)
    f = filled_views(tag)
    if p["n_slices"] != 1:
        raise ValueError("stream() handles single-slice scans only")
    s = raw(tag)[:, 0].reshape(-1, p["no_samples"])
    fm = f[:, 0].reshape(-1)
    n = int(fm.sum())
    if not fm[:n].all():
        raise ValueError(f"{tag}: filled views are not a contiguous prefix")
    shots = p["pe_lines"] // STREAM_ETL + 1
    if n != p["volumes"] * shots * STREAM_ETL:
        raise ValueError(f"{tag}: {n} readouts != {p['volumes']} x {shots} x {STREAM_ETL}")
    return s[:n].reshape(p["volumes"], shots, STREAM_ETL, p["no_samples"])


def recovered_kspace(tag="tm4", volume=0, drop_nav_lines=True):
    """(PE, RO) k-space of one volume from stream(): imaging echoes 1-15 placed by the ETL16 centric table.
    Echo 16 of each imaging shot is the unencoded shot navigator; its 8 table rows (0-3, 124-127) are left zero
    when drop_nav_lines, else filled with the navigator (wrong, for comparison only)."""
    import bare_bones_recon_fse as recon
    p = protocol(tag)
    st = stream(tag)[volume]
    img = st[1:]                                         # (8 shots, 16, RO)
    rows = recon.pe_rows(p["pe_lines"], STREAM_ETL, p["pe_order"]).reshape(-1, STREAM_ETL)
    k = np.zeros((p["pe_lines"], p["no_samples"]), np.complex64)
    n_enc = STREAM_ETL - 1 if drop_nav_lines else STREAM_ETL
    for s in range(img.shape[0]):
        k[rows[s, :n_enc]] = img[s, :n_enc]
    return k


def recovered_images_complex(tag="tm4"):
    """complex64 (volumes, PE, RO): plain FFT of recovered_kspace, no navigator/phase correction."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"img_{tag}_recovered.npz"
    if f.exists():
        with np.load(f) as s:
            if str(s["signature"]) == _signature(tag) + "|recovered-v1":
                return s["img"]
    p = protocol(tag)
    img = np.zeros((p["volumes"], p["pe_lines"], p["no_samples"]), np.complex64)
    for v in range(p["volumes"]):
        img[v] = np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(recovered_kspace(tag, v))))
    tmp = f.with_name(f.stem + "." + uuid.uuid4().hex + ".npz")
    np.savez_compressed(tmp, img=img, signature=_signature(tag) + "|recovered-v1")
    tmp.replace(f)
    return img


def rows(tag):
    """Per-volume diffusion row dicts (b, x, y, z, big_delta_us, small_delta_us); volume i uses row i % no_diff_acq."""
    p = protocol(tag)
    return [p["b_rows"][i % p["no_diff_acq"]] for i in range(p["volumes"])]


def noise_sigma_corners(img, frac=0.12):
    return c18.noise_sigma_corners(img, frac)


def minutes_from_first():
    t0 = min(e["start_ticks"] for e in SCANS.values())
    return {t: (e["start_ticks"] - t0) / 1e7 / 60 for t, e in SCANS.items()}
