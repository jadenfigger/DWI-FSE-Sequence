"""Shared data access for the 2026-10-20 in-vivo rat-brain session (v1.83/v1.84 FSE-DWI and the lab EPI).

Import with (from any working directory):
    import sys; sys.path.insert(0, "<repo>/docs/data"); import oct20_common as c

Read-only with respect to experiments/. Image caches live under runs/oct20_cache/ (npz).
Reuses the protocol parser, view splitter and FFT conventions of oct18_common (see oct18_common_USAGE.md):
* raw(tag)      complex64 (volumes, slices, raw_views, samples); raw_views in ACQUISITION order.
* images(tag)   float32   (volumes, slices, PE, RO); row = phase encode, col = readout.
                Plain centric-reordered FFT magnitude, navigator corrections OFF.
Slices are in table/position order (protocol(tag)['slice_offsets_mm']).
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
CACHE = ROOT / "runs/oct20_cache"
FIG = ROOT / "docs/figures/physical_scanner_2026-10-20"
CACHE_REVISION = "oct20-direct-fft-v2"

sys.path.insert(0, str(ROOT / "docs/data"))
sys.path.insert(0, str(ROOT / "scanner/recon"))
import oct18_common as c18  # noqa: E402  (pure helpers only; its registry is not used)

# Primary MRD per tag, chosen explicitly. The test0c folder also holds a byte-identical copy of test0's MRD
# (`FSE-DWI_10-20-2026_v184_test0.MRD`); the folder named v183_test0b holds the v1.83 MRD named v184_test0b.
_PRIMARY = OrderedDict([
    ("test0", "FSE-DWI_10-20-2026_v184_test0/FSE-DWI_10-20-2026_v184_test0.MRD"),
    ("test0b", "FSE-DWI_10-20-2026_v183_test0b/FSE-DWI_10-20-2026_v184_test0b.MRD"),
    ("test0c", "FSE-DWI_10-20-2026_v184_test0c/FSE-DWI_10-20-2026_v184_test0c.MRD"),
    ("test0d", "FSE-DWI_10-20-2026_v184_test0d/FSE-DWI_10-20-2026_v184_test0d.MRD"),
    ("test0e", "FSE-DWI_10-20-2026_v184_test0e/FSE-DWI_10-20-2026_v184_test0e.MRD"),
    ("test0f", "FSE-DWI_10-20-2026_v184_test0f/FSE-DWI_10-20-2026_v184_test0f.MRD"),
    ("test1", "FSE-DWI_10-20-2026_v184_test1/FSE-DWI_10-20-2026_v184_test1.MRD"),
    ("test0g", "FSE-DWI_10-20-2026_v184_test0g/FSE-DWI_10-20-2026_v184_test0g.MRD"),
    ("test0h", "FSE-DWI_10-20-2026_v184_test0h/FSE-DWI_10-20-2026_v184_test0h.MRD"),
    ("test0i", "FSE-DWI_10-20-2026_v184_test0i/FSE-DWI_10-20-2026_v184_test0i.MRD"),
    ("test2", "FSE-DWI_10-20-2026_v184_test2/FSE-DWI_10-20-2026_v184_test2.MRD"),
])
DUPLICATE_MRDS = {"FSE-DWI_10-20-2026_v184_test0c/FSE-DWI_10-20-2026_v184_test0.MRD": "test0"}
EPI_DIR = EXP / "EPI-DWI_10-20-2026_test0"


def _build():
    scans = []
    for tag, rel in _PRIMARY.items():
        mrd = EXP / rel
        t = c18._read_header(mrd)
        scans.append(dict(tag=tag, mrd=mrd, folder=mrd.parent, aborted=False,
                          start_ticks=int(re.search(r":AcquisitionStartTime\s+(\d+)", t)[1])))
    scans.sort(key=lambda e: e["start_ticks"])
    return OrderedDict((e["tag"], e) for e in scans)


SCANS = _build()
TAGS = list(SCANS)                                   # FSE tags in acquisition order


@lru_cache(maxsize=None)
def header(tag):
    return c18._read_header(SCANS[tag]["mrd"])


@lru_cache(maxsize=None)
def protocol(tag):
    """oct18_common._protocol applied to this session's embedded PPR (same keys and conventions)."""
    c18.SCANS[f"oct20::{tag}"] = dict(tag=tag, mrd=SCANS[tag]["mrd"], aborted=False)
    p = dict(c18._protocol(f"oct20::{tag}"))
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
        _RAW.clear()                                  # keep one raw array in memory (test1 is large)
        _RAW[tag] = np.ascontiguousarray(k[:, 0, :, 0])
    return _RAW[tag]


def acquired_volumes(tag):
    """Boolean per volume: True only for COMPLETE volumes (every raw view of every slice has nonzero data).
    test1 volume 3 is partial (navigator + 3 of 8 imaging shots, scan stopped) and is therefore False."""
    r = raw(tag)
    return np.array([bool(np.all(np.any(np.abs(r[v]) > 0, axis=2))) for v in range(r.shape[0])])


def partial_volumes(tag):
    """Boolean per volume: some but not all raw views contain data (an acquisition stopped mid-volume)."""
    r = raw(tag)
    filled = np.any(np.abs(r) > 0, axis=3)                     # (vol, slice, view)
    return np.array([bool(filled[v].any() and not filled[v].all()) for v in range(r.shape[0])])


def split(tag, volume=0, slice_=0):
    p = protocol(tag)
    k = raw(tag)[volume, slice_]
    if p["pe_order"] == 5:
        # Single-echo sequential order (v1.84 PE_order_5 with views_per_seg 1, nav_on 0 required): view i is the
        # PE step -no_views/2 + i, so acquisition order is already image-row order; each line is its own excitation.
        if p["etl"] != 1 or p["nav_on"] != 0:
            raise ValueError(f"{tag}: PE_order 5 handled only for ETL1/nav0")
        n = p["pe_lines"]
        return dict(vol_nav=None, vol_nav_extra=None, shot_nav=None, img_lines=k, echo=np.zeros(n, int),
                    shot=np.arange(n), pe_row=np.arange(n), kspace=np.array(k))
    return c18.split_views(k, p["nav_on"], p["etl"], p["pe_lines"], p["pe_order"])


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


# ------------------------------------------------------------------------------------------- EPI
@lru_cache(maxsize=None)
def epi_header():
    return c18._read_header(EPI_DIR / "EPI-DWI_10-20-2026_test0.MRD")


def epi_protocol():
    t = epi_header()
    g = lambda n: c18._var(t, n)
    nb = int(g("no_b_steps"))
    b = c18._array(t, "b_steps_array")[:nb]
    vec = c18._array(t, "diff_grad_dir")[:3 * nb].reshape(nb, 3) / 1000.0
    return dict(te_ms=g("te"), tr_ms=g("tr"), n_slices=int(g("no_slices")), volumes=int(g("no_experiments")),
                b=b.tolist(), vec=vec.tolist(), big_delta_ms=g("big_delta") / 1000, small_delta_ms=g("sm_delta") / 1000,
                slice_offsets_mm=c18._slice_offsets(t), thickness_mm=c18._thickness(t),
                chess_on=int(g("chess_on")), nav_on=int(g("nav_on")), rx_gain=int(re.search(r":_ObserveReceiverGain\s+(-?\d+)", t)[1]),
                tx_gain=int(re.search(r":_ObserveTransmitGain\s+(-?\d+)", t)[1]), fov_mm=float(re.search(r"^:FOV\s+([\d.]+)", t, re.M)[1]),
                start_ticks=int(re.search(r":AcquisitionStartTime\s+(\d+)", t)[1]), ppl=c18._ppl_path(t))


def epi_images():
    """Lab EPI from the vendor-processed k-space (<stem>_o.MRD), plain 2D FFT, read axis reversed to match the FSE
    display (as docs/data/oct12_load.load_epi). Returns complex (E, S, 128, 168)."""
    from get_mrd_3d4 import get_mrd_3d4
    k, dims, _ = get_mrd_3d4(EPI_DIR / "EPI-DWI_10-20-2026_test0_o.MRD")
    k = k[:, 0, :, 0]
    img = np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k, axes=(-2, -1))), axes=(-2, -1))
    return img[..., ::-1]


def epi_raw():
    """Unprocessed EPI raw (E, S, views, samples) from the primary MRD (16 views x 1344 samples per slice)."""
    from get_mrd_3d4 import get_mrd_3d4
    k, dims, _ = get_mrd_3d4(EPI_DIR / "EPI-DWI_10-20-2026_test0.MRD")
    return k[:, 0, :, 0]


# ------------------------------------------------------------------------------------------- metrics
def noise_sigma_corners(img, frac=0.12):
    return c18.noise_sigma_corners(img, frac)


def minutes_from_first():
    t0 = min(min(e["start_ticks"] for e in SCANS.values()), epi_protocol()["start_ticks"])
    out = {t: (e["start_ticks"] - t0) / 1e7 / 60 for t, e in SCANS.items()}
    out["EPI"] = (epi_protocol()["start_ticks"] - t0) / 1e7 / 60
    return out
