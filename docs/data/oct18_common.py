"""Shared data access and metrics for the 2026-10-18 v1.84 water/oil phantom scans.

Import with (from any working directory):
    import sys; sys.path.insert(0, "<repo>/docs/data"); import oct18_common as c

Read-only with respect to experiments/. Heavy results are cached under runs/oct18_cache/ (npz).
See docs/data/oct18_common_USAGE.md for the API summary, axis conventions and caveats.

Conventions
-----------
* raw(tag)      complex64 (volumes, slices, raw_views, samples); raw_views in ACQUISITION order.
* images(tag)   float32   (volumes, slices, PE, RO); image[..., row, col]: row = phase encode, col = readout.
                Plain centric-reordered FFT magnitude, navigator corrections OFF (as tools/b1_dam_map.reconstruct).
* masks         boolean (PE, RO) per slice, same orientation as an image.
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
import re
import sys
import uuid
import warnings
from collections import OrderedDict
from contextlib import redirect_stdout
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"
PLAN_FIXED = EXP / "2026-10-18_v184_scan_plan_console_fixed"
CACHE = ROOT / "runs/oct18_cache"
FIG = ROOT / "docs/figures/physical_scanner_2026-10-18"
PREFIX = "FSE-DWI_10-18-2026_v184_"
REFERENCE_TAG = "test6_CHESS_off_stock"          # default mask reference (centred single slice, CHESS off, b10)
CACHE_REVISION = "oct18-direct-fft-v2"

sys.path.insert(0, str(ROOT / "scanner/recon"))
sys.path.insert(0, str(ROOT / "tools"))


class ScanUnavailable(RuntimeError):
    """Raised by raw()/images()/... for scans that contain no usable data (the aborted acquisition)."""


# ====================================================================================== scan registry
def _read_header(path):
    blob = Path(path).read_bytes()
    i = blob.rfind(b":PPL")
    if i < 0:
        raise ValueError(f"no embedded PPR in {path}")
    return blob[i:].decode("latin-1")


def _group_of(suffix):
    m = re.match(r"test0*(\d+)", suffix)
    return f"T{m.group(1)}" if m else "T?"


def _build_scans():
    entries = []
    for d in sorted(EXP.glob(PREFIX + "*")):
        if not d.is_dir():
            continue
        suffix = d.name[len(PREFIX):]
        mrds = sorted(d.glob("*.MRD"))
        if not mrds:
            continue                                   # empty folders: test2_nav1, test5_stack_outer12, test6_CHESS_extra_off
        # Explicit selection prevents the all-zero truncated phase_-2.MRD being used.
        primary_path = d / (d.name + ".MRD")
        if suffix == "test4_highb_+2.8mm_stock":
            primary_path = d / (PREFIX + "test4_highb_+2.MRD")
        if not primary_path.exists():
            raise ValueError(f"Missing explicitly named primary MRD: {primary_path}; candidates={mrds}")
        primary = [primary_path]
        notes_f = d / "protocol_notes.json"
        notes = json.loads(notes_f.read_text(encoding="utf-8")) if notes_f.exists() else {}
        entries.append((suffix, d, primary[0], notes, False))
        for m in mrds:
            if m != primary[0]:
                entries.append((f"T4_{suffix[len('test4_'):]}_aborted" if suffix.startswith("test4_") else suffix + "_aborted",
                                d, m, notes, True))
    out = []
    for suffix, d, mrd, notes, extra in entries:
        t = _read_header(mrd)
        start = int(re.search(r":AcquisitionStartTime\s+(\d+)", t)[1])
        out.append(dict(tag=suffix, folder=d, mrd=mrd, group=_group_of(d.name[len(PREFIX):]),
                        plan_id=notes.get("original_id") or notes.get("id"),
                        source=("newrf" if suffix.endswith("newrf") else "stock"),
                        start_ticks=start, aborted=extra, mrd_name_nonstandard=(mrd.stem != d.name),
                        notes_path=(d / "protocol_notes.json") if notes else None,
                        planned_ppr=PLAN_FIXED / d.name / (d.name + ".ppr")))
    prim = sorted([e for e in out if not e["aborted"]], key=lambda e: e["start_ticks"])
    t0 = prim[0]["start_ticks"]
    scans = OrderedDict()
    for i, e in enumerate(prim):
        e["order"] = i
        e["minutes_from_first"] = (e["start_ticks"] - t0) / 1e7 / 60.0
        scans[e["tag"]] = e
    for e in out:
        if e["aborted"]:
            e["order"] = None
            e["minutes_from_first"] = None
            scans[e["tag"]] = e
    return scans


SCANS = _build_scans()                                       # chronological, aborted extra tag(s) last
TAGS = [t for t, e in SCANS.items() if not e["aborted"]]     # recommended iteration list (chronological)
ABORTED_TAG = "T4_phase_-2.8mm_ph1_stock_aborted"
ALIASES = {"test4_phase_-2.8mm_ph1_stock_aborted": ABORTED_TAG}


def _tag(tag):
    tag = ALIASES.get(tag, tag)
    if tag not in SCANS:
        raise KeyError(f"unknown scan tag {tag!r}; see oct18_common.TAGS")
    return tag


def groups():
    """OrderedDict group ('T2', 'T4', ...) -> list of primary tags in chronological order."""
    g = OrderedDict()
    for t in TAGS:
        g.setdefault(SCANS[t]["group"], []).append(t)
    return g


# ====================================================================================== header / variables
@lru_cache(maxsize=None)
def header(tag):
    """Embedded PPR text (read from the ':PPL' line at the end of the MRD)."""
    return _read_header(SCANS[_tag(tag)]["mrd"])


def _var(text, name, default=None):
    m = re.search(rf"^:[A-Za-z_0-9]+\s+{re.escape(name)},\s*(-?[\d.]+)", text, re.M)
    return float(m.group(1)) if m else default


def pvar(tag, name, default=None):
    """Scalar protocol variable from the embedded PPR (float; also finds :NO_VIEWS no_views, ... style lines)."""
    return _var(header(tag), name, default)


def _array(text, name):
    m = re.search(rf":VAR_ARRAY {re.escape(name)},\s*\d+,(.*?)(?=\r?\n:)", text, re.S)
    return np.array([float(v) for v in re.findall(r"-?[\d.]+", m.group(1))]) if m else np.array([])


def parr(tag, name):
    """Array protocol variable (np.ndarray, full stored length, e.g. 512 for acq_b)."""
    return _array(header(tag), name)


def _slice_offsets(text):
    m = re.search(r":FOV_OFFSETS\s+\d+(.*?)(?=\r?\n:)", text, re.S)
    if not m:
        return []
    vals = [float(v) for v in re.findall(r"-?[\d.]+", m.group(1))]
    return vals[2::3]                                   # rows are (x, y, z); keep z


def _thickness(text):
    m = re.search(r":SLICE_THICKNESS\s+\w+,\s*-?\d+,\s*([\d.]+)", text, re.M)
    return float(m.group(1)) if m else None


def _slice_separation(text):
    m = re.search(r":SLICE_SEPARATION\s+\w+,\s*-?\d+,\s*([\d.]+)", text, re.M)
    return float(m.group(1)) if m else None


def _ppl_path(text):
    m = re.search(r"^:PPL\s+(.*?)\s*$", text, re.M)
    return m.group(1) if m else None


def raw_view_contract(pe, etl, nav):
    """Expected raw view count for `pe` imaging lines, imaging ETL `etl` and nav_on `nav` (the documented contracts)."""
    if pe <= 0 or etl <= 0 or pe % etl:
        raise ValueError(f"PE {pe} must be positive and divisible by ETL {etl}")
    if nav == 0:
        return pe
    if nav == 1:
        return pe + etl
    if nav == 2:
        return (etl + 1) * (1 + pe // etl)
    raise ValueError(f"nav_on {nav}")


@lru_cache(maxsize=None)
def _protocol(tag):
    t = header(tag)
    g = lambda n, d=None: _var(t, n, d)
    gi = lambda n, d=None: (None if g(n, d) is None else int(round(g(n, d))))
    ppl = _ppl_path(t)
    nav = gi("nav_on", 0)
    vps = gi("views_per_seg")
    no_views = gi("no_views")
    etl = vps - 1 if nav == 2 else vps               # imaging echoes per shot (nav_on 2 stores ETL+1 as VIEWS_PER_SEGMENT)
    if nav == 2:
        pe = (no_views // (etl + 1) - 1) * etl
    elif nav == 1:
        pe = no_views - etl
    else:
        pe = no_views
    n_exp = gi("no_experiments", 1)
    n_diff = gi("no_diff_acq", 1)
    acq = lambda n: _array(t, n)[:n_diff]
    big = g("big_delta", 0.0)
    big = (big + 65536.0 if big < 0 else big)
    deltas, sdeltas = acq("acq_deltas"), acq("acq_small_deltas")
    rows = []
    for i in range(n_diff):
        rows.append(dict(b=float(acq("acq_b")[i]), x=float(acq("acq_x")[i]), y=float(acq("acq_y")[i]),
                         z=float(acq("acq_z")[i]),
                         big_delta_us=float(deltas[i] if deltas.size and deltas[i] != 0 else big),
                         small_delta_us=float(sdeltas[i] if sdeltas.size and sdeltas[i] != 0 else g("sm_delta", 0.0))))
    sp = g("sample_period", 250)
    dwell_us = sp / 10.0
    nsamp = gi("no_samples")
    bw_hz = 1e6 / dwell_us
    gain = lambda k: (int(re.search(rf":_Observe{k}Gain\s+(-?\d+)", t)[1]) if re.search(rf":_Observe{k}Gain\s+(-?\d+)", t) else None)
    offsets = _slice_offsets(t)
    n_sl = gi("no_slices", 1)
    chess = dict(on=gi("chess_on"), gauss=gi("chess_gauss"), mul=gi("chess_mul"), gauss_mul=gi("chess_gauss_mul"),
                 freq_hz=g("chem_shift_freq"), t_rect_us=g("t_chess"), t_gauss_ms=g("t_chess_gauss"),
                 tcrush_us=g("tcrush_chess"), crush_amp=g("gs_chess_amp"))
    ppl_name = Path(ppl.replace("\\", "/")).name if ppl else None
    shots = (pe // etl) + (1 if nav in (1, 2) else 0)           # excitations (TRs) per volume
    p = dict(
        tag=tag, ppl=ppl, ppl_name=ppl_name,
        rf_source=("newrf" if ppl_name and "newrf" in ppl_name.lower() else "stock"),
        rfnum=gi("rfnum"), rfcal=gi("rfcal"), p180_scale=gi("p180_scale"), alpha=g("alpha"),
        te_ms=g("te"), esp_ms=g("esp"), tr_ms=g("tr"),
        etl=etl, views_per_seg=vps, nav_on=nav, no_views_raw=no_views, pe_lines=pe, shots_per_volume=shots,
        pe_order=gi("PE_order"), pf_echoes=gi("PF_echoes"), echoes_to_discard=gi("echoes_to_discard"),
        no_experiments=n_exp, volumes=n_exp, no_averages=gi("no_averages"), no_disacq=gi("no_disacq"),
        n_slices=n_sl, slice_offsets_mm=offsets, thickness_mm=_thickness(t), slice_separation_mm=_slice_separation(t),
        slice_interleave=gi("slice_interleave"), fov_mm=float(re.search(r"^:FOV\s+([\d.]+)", t, re.M)[1]), no_samples=nsamp,
        dwell_us=dwell_us, bandwidth_hz=bw_hz, hz_per_px=bw_hz / nsamp if nsamp else None,
        diff_on=gi("diff_on"), b_input_mode=gi("b_input_mode"), no_diff_acq=n_diff, b_rows=rows,
        acq_b=[r["b"] for r in rows], acq_x=[r["x"] for r in rows], acq_y=[r["y"] for r in rows], acq_z=[r["z"] for r in rows],
        acq_deltas=list(deltas), acq_small_deltas=list(sdeltas), sm_delta_us=g("sm_delta"), big_delta_us=big,
        diff_grad_scale=g("diff_grad_scale"),
        chess=chess,
        v184_phase_on=gi("v184_phase_on"), v184_phase_bias=gi("v184_phase_bias"), v184_phase_slope=gi("v184_phase_slope"),
        phcor0=gi("phcor0"), v183_phmode=gi("v183_phmode"), v183_phcal=gi("v183_phcal"),
        rx_gain=gain("Receiver"), tx_gain=gain("Transmit"),
        start_ticks=int(re.search(r":AcquisitionStartTime\s+(\d+)", t)[1]),
    )
    p["raw_views_expected"] = raw_view_contract(pe, etl, nav)
    p["expected_duration_s"] = (n_exp * shots + (p["no_disacq"] or 0)) * p["tr_ms"] / 1000.0   # source-flow formula
    p["b_per_volume"] = [rows[i % n_diff]["b"] for i in range(n_exp)] if n_diff else []
    p["row_per_volume"] = [i % n_diff for i in range(n_exp)] if n_diff else []
    return p


def protocol(tag):
    """Summary dict of the embedded protocol (copy; see keys below).

    ppl, rf_source ('stock'|'newrf' from the PPL file name), rfnum, rfcal, p180_scale, alpha, te_ms, esp_ms, tr_ms,
    etl (IMAGING echoes per shot; for nav_on 2 views_per_seg = etl+1), views_per_seg, nav_on, no_views_raw, pe_lines,
    shots_per_volume, slice_offsets_mm, thickness_mm, b_rows [dict(b,x,y,z,big_delta_us,small_delta_us)],
    b_per_volume (volume i uses row i % no_diff_acq), chess{on,gauss,mul,gauss_mul,freq_hz,t_rect_us,t_gauss_ms,...},
    v184_phase_on, phcor0, v183_phmode, rx_gain, tx_gain, no_experiments(=volumes), dwell_us, bandwidth_hz, hz_per_px,
    raw_views_expected, expected_duration_s, start_ticks.
    """
    return dict(_protocol(_tag(tag)))


# ====================================================================================== plan / notes cross-check
def notes(tag):
    """protocol_notes.json of the scan's folder (the planned parameters), or {}."""
    f = SCANS[_tag(tag)]["notes_path"]
    return json.loads(Path(f).read_text(encoding="utf-8")) if f else {}


def notes_diff(tag):
    """List of 'field: notes vs embedded' strings where protocol_notes.json disagrees with the embedded protocol."""
    n, p = notes(tag), protocol(tag)
    if not n:
        return ["no protocol_notes.json"]
    d = []
    def chk(name, a, b, tol=1e-6):
        if a is None or b is None:
            return
        if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
            same = len(a) == len(b) and all(abs(float(x) - float(y)) <= tol for x, y in zip(a, b))
        else:
            same = abs(float(a) - float(b)) <= tol
        if not same:
            d.append(f"{name}: notes {a} vs embedded {b}")
    chk("pe", n.get("pe"), p["pe_lines"]); chk("etl", n.get("etl"), p["etl"]); chk("nav", n.get("nav"), p["nav_on"])
    chk("te_ms", n.get("te_ms"), p["te_ms"]); chk("tr_ms", n.get("tr_ms"), p["tr_ms"])
    chk("esp_ms", n.get("echo_spacing_ms"), p["esp_ms"]); chk("alpha", n.get("alpha_deg"), p["alpha"])
    chk("volumes", n.get("volumes"), p["volumes"]); chk("no_views", n.get("no_views"), p["no_views_raw"])
    chk("slice_offsets_mm", n.get("slices"), p["slice_offsets_mm"], 1e-3)
    chk("phase_on", n.get("phase_on"), p["v184_phase_on"]); chk("no_disacq", n.get("no_disacq"), p["no_disacq"])
    chk("thickness_mm", n.get("thin_mm") or 1.0, p["thickness_mm"], 1e-6)
    ch = n.get("chess")
    if ch:
        c = p["chess"]
        chk("chess", ch, [c["on"], c["gauss"], c["mul"], c["t_rect_us"], c["t_gauss_ms"], c["gauss_mul"]])
    rows = n.get("rows") or []
    for i, r in enumerate(rows):
        if i >= len(p["b_rows"]):
            d.append(f"row {i} missing in embedded protocol"); continue
        q = p["b_rows"][i]
        for k in ("b", "x", "y", "z", "big_delta_us", "small_delta_us"):
            if k in r:
                a = r[k]
                if a == 0 and k in ("big_delta_us", "small_delta_us"):      # 0 = inherit the scalar value
                    a = p["big_delta_us"] if k == "big_delta_us" else p["sm_delta_us"]
                chk(f"row{i}.{k}", a, q[k])
    if rows and len(rows) != p["no_diff_acq"]:
        d.append(f"rows: notes {len(rows)} vs embedded no_diff_acq {p['no_diff_acq']}")
    return d


_SKIP_PLAN_KEYS = {"rec_freq"}


def plan_diff(tag):
    """Embedded header vs the planned console PPR (experiments/2026-10-18_v184_scan_plan_console_fixed/<folder>/*.ppr):
    list of ':VAR' scalar/array differences (gains and AcquisitionStartTime are not part of the PPR and ignored)."""
    f = SCANS[_tag(tag)]["planned_ppr"]
    if not Path(f).exists():
        return ["no planned PPR"]
    side = Path(f).read_bytes().decode("latin-1")
    emb = header(tag)
    d = []
    names = sorted(set(re.findall(r"^:(?:VAR|NO_\w+|VIEWS_PER_SEGMENT|EXPERIMENT_ARRAY)\s+(\w+),", side, re.M)))
    for n in names:
        if n in _SKIP_PLAN_KEYS:
            continue
        a, b = _var(side, n), _var(emb, n)
        if a != b:
            d.append(f"{n}: plan {a} vs embedded {b}")
    for n in sorted(set(re.findall(r"^:VAR_ARRAY (\w+),", side, re.M))):
        a, b = _array(side, n), _array(emb, n)
        if a.shape != b.shape or not np.allclose(a, b):
            d.append(f"{n}[]: differs ({int(np.sum(a[:min(len(a), len(b))] != b[:min(len(a), len(b))]))} entries)")
    if _slice_offsets(side) != _slice_offsets(emb):
        d.append(f"FOV_OFFSETS: plan {_slice_offsets(side)} vs embedded {_slice_offsets(emb)}")
    return d


def timing_check():
    """Chronology check: list of (tag, start_minutes, gap_to_previous_start_min, previous_expected_duration_min,
    gap - previous duration). Start ticks are 100-ns units; every gap is >= the previous scan's (volumes*shots+4)*TR."""
    rows, prev = [], None
    for t in TAGS:
        e, p = SCANS[t], _protocol(t)
        if prev is not None:
            gap = e["minutes_from_first"] - SCANS[prev]["minutes_from_first"]
            dur = _protocol(prev)["expected_duration_s"] / 60.0
            rows.append((t, e["minutes_from_first"], gap, dur, gap - dur))
        prev = t
    return rows


# ====================================================================================== raw data and view split
class _LRU(dict):
    def __init__(self, n):
        super().__init__(); self.n = n; self.order = []

    def get_or(self, key, fn):
        if key in self:
            self.order.remove(key); self.order.append(key)
            return self[key]
        v = fn()
        self[key] = v; self.order.append(key)
        while len(self.order) > self.n:
            del self[self.order.pop(0)]
        return v


_RAW = _LRU(6)


def _check_available(tag):
    if SCANS[tag]["aborted"]:
        p = _protocol(tag)
        raise ScanUnavailable(f"{tag}: aborted acquisition (AcquisitionStartTime 0, all-zero k-space, "
                              f"v184_phase_on={p['v184_phase_on']}); no data. Use the primary scan instead.")


def raw(tag):
    """Complex raw k-space, np.complex64, shape (volumes, slices, raw_views, samples).

    Axis 0 = experiment/volume (acq_b row = volume % no_diff_acq), axis 1 = slice in table/position order (same
    order as protocol(tag)['slice_offsets_mm']), axis 2 = raw view in ACQUISITION order (nav + imaging; see
    split_views), axis 3 = readout sample. It is get_mrd_3d4(...)[0][:, 0, :, 0] (echo and view_2 axes squeezed).
    Raises ScanUnavailable for the aborted/all-zero MRD.
    """
    tag = _tag(tag)
    _check_available(tag)

    def load():
        from get_mrd_3d4 import get_mrd_3d4
        k, dims, _ = get_mrd_3d4(SCANS[tag]["mrd"])
        p = _protocol(tag)
        expected = [p["volumes"], 1, p["n_slices"], 1, p["no_views_raw"], p["no_samples"]]
        if list(dims) != expected:
            raise ScanUnavailable(f"{tag}: binary dimensions {dims} != embedded protocol {expected}")
        a = np.ascontiguousarray(k[:, 0, :, 0])
        if not np.any(a):
            raise ScanUnavailable(f"{tag}: k-space is all zero")
        return a
    return _RAW.get_or(tag, load)


def split_views(k, nav_on, etl, pe_lines, pe_order=1):
    """Split one (volume, slice) raw view array k (raw_views, samples) into its parts. `etl` = IMAGING echoes per shot.

    nav_on 0: imaging only (no navigators).
    nav_on 1: views [0, etl) = volume navigator echo train (one unencoded excitation); then pe_lines imaging views.
    nav_on 2: views_per_seg = etl+1. Block 0 (etl+1 views) = volume navigator train: echoes 0..etl-1 are the usable
              train, the extra (etl+1)-th view is an appended unencoded row that bare_bones_recon discards
              (`vol_nav_extra`). Then pe_lines/etl blocks of (etl+1) views: etl imaging echoes + 1 appended unencoded
              per-shot navigator echo (`shot_nav`).
    Returns dict: vol_nav (L, S) or None, vol_nav_extra (1, S) or None, shot_nav (shots, S) or None,
      img_lines (N, S) acquisition order, echo (N,) echo index 0..etl-1, shot (N,) shot index, pe_row (N,) image row,
      kspace (N, S) k-space sorted into image rows (kspace[pe_row] = img_lines; feed to ifft2 as recon does).
    """
    k = np.asarray(k)
    if k.ndim != 2:
        raise ValueError(f"Expected (raw_views, samples), received {k.shape}")
    exp = raw_view_contract(pe_lines, etl, nav_on)
    if k.shape[0] != exp:
        raise ValueError(f"raw views {k.shape[0]} != contract {exp} (nav_on {nav_on}, ETL {etl}, PE {pe_lines})")
    out = dict(vol_nav=None, vol_nav_extra=None, shot_nav=None)
    if nav_on == 0:
        img = k
    elif nav_on == 1:
        out["vol_nav"], img = k[:etl], k[etl:]
    else:
        out["vol_nav"], out["vol_nav_extra"] = k[:etl], k[etl:etl + 1]
        blocks = k[etl + 1:].reshape(-1, etl + 1, k.shape[1])
        img, out["shot_nav"] = blocks[:, :etl].reshape(pe_lines, -1), blocks[:, etl]
    N = pe_lines
    rows = _pe_rows(N, etl, pe_order)
    ks = np.zeros((N, k.shape[1]), dtype=k.dtype)
    ks[rows] = img
    out.update(img_lines=img, echo=np.arange(N) % etl, shot=np.arange(N) // etl, pe_row=rows, kspace=ks)
    return out


def _pe_rows(N, etl, pe_order):
    import bare_bones_recon_fse as recon
    return recon.pe_rows(N, etl, pe_order)


def split(tag, volume=0, slice_=0):
    """split_views for one (volume, slice) of `tag` using its embedded protocol."""
    p = _protocol(_tag(tag))
    return split_views(raw(tag)[volume, slice_], p["nav_on"], p["etl"], p["pe_lines"], p["pe_order"])


def view_contract_report(tag):
    """dict(ok, raw_views_mrd, raw_views_embedded, expected_from_notes, expected_from_protocol, note) for one scan.
    expected_from_notes uses protocol_notes.json (pe, etl, nav) as an independent source."""
    tag = _tag(tag)
    p = _protocol(tag)
    n = notes(tag)
    mrd_views = None
    if not SCANS[tag]["aborted"]:
        mrd_views = int(raw(tag).shape[2])
    else:
        mrd_views = p["no_views_raw"]
    en = None
    if n and all(k in n for k in ("pe", "etl", "nav")):
        etl_n = n["etl"] - (0 if n["nav"] != 2 else 0)   # notes etl is the imaging ETL for nav 2 as well (checked in self-check)
        en = raw_view_contract(n["pe"], etl_n, n["nav"])
    ok = (mrd_views == p["no_views_raw"] == p["raw_views_expected"]) and (en is None or en == mrd_views)
    return dict(tag=tag, ok=bool(ok), raw_views_mrd=mrd_views, raw_views_embedded=p["no_views_raw"],
                expected_from_notes=en, expected_from_protocol=p["raw_views_expected"],
                nav_on=p["nav_on"], etl=p["etl"], views_per_seg=p["views_per_seg"], pe=p["pe_lines"])


# ====================================================================================== images
def _cache_file(kind, tag):
    CACHE.mkdir(parents=True, exist_ok=True)
    return CACHE / f"{kind}_{re.sub(r'[^A-Za-z0-9_.+-]', '_', tag)}.npz"


def _reconstruct(tag):
    """Direct split/reorder/FFT; identical to run_recon's nav-off image path, without side effects."""
    p = _protocol(tag)
    stack = np.empty((p["volumes"], p["n_slices"], p["pe_lines"], p["no_samples"]), np.complex64)
    for v in range(p["volumes"]):
        for sl in range(p["n_slices"]):
            k = split(tag, v, sl)["kspace"]
            stack[v, sl] = np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k)))
    return stack


def _image_cache_signature(tag):
    mrd = SCANS[tag]["mrd"]
    stat = mrd.stat()
    return json.dumps(dict(revision=CACHE_REVISION, mrd=str(mrd), size=stat.st_size,
                           mtime_ns=stat.st_mtime_ns, header_sha256=hashlib.sha256(header(tag).encode("latin-1")).hexdigest()), sort_keys=True)


_IMG = _LRU(8)


def images_complex(tag):
    """Complex64 images (volumes, slices, PE, RO), navigator corrections off, cached as runs/oct18_cache/img_<tag>.npz.
    Same FFT as the recon (ifft2 of the centric-sorted k-space with fftshift); no phase correction of any kind."""
    tag = _tag(tag)
    _check_available(tag)

    def load():
        f = _cache_file("img", tag)
        if f.exists():
            with np.load(f) as saved:
                if "signature" in saved and str(saved["signature"]) == _image_cache_signature(tag):
                    return saved["img"]
        img = _reconstruct(tag)
        tmp = f.with_name(f.stem + "." + uuid.uuid4().hex + ".npz")
        np.savez_compressed(tmp, img=img, signature=_image_cache_signature(tag))
        tmp.replace(f)
        return img
    return _IMG.get_or(tag, load)


def images(tag):
    """float32 magnitude images (volumes, slices, PE, RO) (row = phase encode, col = readout); navigator corrections
    off (tools/b1_dam_map.reconstruct / run_recon with nav_mode='off', shot_nav_mode='off')."""
    return np.abs(images_complex(tag)).astype(np.float32)


# ====================================================================================== geometry and masks
PX_MM = 35.0 / 128.0          # reference readout pixel (FOV 35 mm / 128); mask margins are defined in these units
MARGIN_PX = 2.0               # erosion/exclusion margin around every boundary, in reference pixels


def _slice_index(tag, slice_=None):
    if slice_ is not None:
        return int(slice_)
    off = np.abs(np.asarray(_protocol(tag)["slice_offsets_mm"], float))
    return int(np.argmin(off)) if off.size else 0


def _coords(shape, fov_mm):
    """Pixel-centre coordinates (mm) of an (PE, RO) image grid; origin = FOV centre (FFT pixel N/2)."""
    ny, nx = shape
    y = (np.arange(ny) - ny / 2.0) * fov_mm / ny
    x = (np.arange(nx) - nx / 2.0) * fov_mm / nx
    return np.meshgrid(y, x, indexing="ij")


def _largest(mask):
    lab, n = ndimage.label(mask)
    if n == 0:
        return mask
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    return lab == (1 + int(np.argmax(sizes)))


def fit_geometry(img, fov_mm=35.0):
    """Fit the annulus + core geometry of ONE 2-D magnitude image (PE, RO); all lengths in mm, origin = FOV centre.

    outer  : water tube = disc of area equal to the filled bright annulus (water >= 0.7 x water level)
    inner  : the hole in the annulus = inner tube including its glass wall (disc of equal area)
    oil    : the grey chemically-shifted oil footprint inside the hole, fitted as a disc (centre, radius) by least
             squares; oil_dx_px is its displacement from the inner-tube centre along readout (columns), oil_dy_px
             along phase encode.
    Returns dict(cy, cx, R, hy, hx, Rh, oy, ox, ro, oil_dx_px, oil_dy_px, water_level, oil_level, crescent_level, ok).
    """
    img = np.asarray(img, float)
    Y, X = _coords(img.shape, fov_mm)
    px_y, px_x = fov_mm / img.shape[0], fov_mm / img.shape[1]
    pix_area = px_y * px_x
    p99 = np.percentile(img, 99)
    obj = ndimage.binary_fill_holes(img > 0.25 * p99)
    wl = float(np.percentile(img[obj], 90))
    B = _largest(img > 0.7 * wl)
    F = ndimage.binary_fill_holes(B)
    H = _largest(F & ~B)
    circ = lambda m: (float((Y * m).sum() / m.sum()), float((X * m).sum() / m.sum()), float(np.sqrt(m.sum() * pix_area / np.pi)))
    cy, cx, R = circ(F)
    hy, hx, Rh = circ(H)
    inside = np.hypot(Y - hy, X - hx) <= Rh
    yv, xv, iv = Y[inside], X[inside], img[inside]

    def sse(oy, ox, r):
        d = np.hypot(yv - oy, xv - ox)
        m = np.clip((r - d) / px_x + 0.5, 0.0, 1.0)
        A = np.stack([np.ones_like(m), m], axis=1)
        coef, *_ = np.linalg.lstsq(A, iv, rcond=None)
        r_ = iv - A @ coef
        return float(r_ @ r_), coef
    best = None
    for dx in np.arange(-12, 12.01, 0.5):
        for dy in (-2, -1, 0, 1, 2):
            for r in np.arange(0.4 * Rh, 1.0 * Rh, 0.75):
                v, _ = sse(hy + dy * px_y, hx + dx * px_x, r)
                if best is None or v < best[0]:
                    best = (v, dy * px_y, dx * px_x, r)
    _, ody, odx, r = best
    for step in (0.5, 0.25, 0.125):
        improved = True
        while improved:
            improved = False
            for dy in (-step, 0, step):
                for dx in (-step, 0, step):
                    for dr in (-step, 0, step):
                        v, _ = sse(hy + ody + dy * px_y, hx + odx + dx * px_x, r + dr * px_x)
                        if v < best[0] - 1e-12:
                            best = (v, ody + dy * px_y, odx + dx * px_x, r + dr * px_x)
                            improved = True
            _, ody, odx, r = best
    _, coef = sse(hy + ody, hx + odx, r)
    ok = bool(coef[1] > 0.1 * wl and 0.5 * Rh < r < Rh + 1.0 and R > 1.5 * Rh)
    return dict(cy=cy, cx=cx, R=R, hy=hy, hx=hx, Rh=Rh, oy=hy + ody, ox=hx + odx, ro=float(r),
                oil_dx_px=float(odx / px_x), oil_dy_px=float(ody / px_y), water_level=wl,
                oil_level=float(coef[0] + coef[1]), crescent_level=float(coef[0]), ok=ok, fov_mm=fov_mm)


class MaskSet:
    """Boolean masks on one (PE, RO) grid. Attributes: water, oil, background, ghost, noise, object (all (PE, RO)).

    water      annulus between outer and inner tube, eroded MARGIN_PX from every edge and from the oil footprint
    oil        oil core: inside the (shifted) oil footprint AND inside the inner-tube circle, eroded MARGIN_PX
    object     outer tube disc dilated by 2 x MARGIN_PX (everything that can carry signal or ringing)
    background everything outside `object`
    ghost      background rows above/below the tube (outside its PE extent + margin) in the tube's readout columns
    noise      corners: outside the tube's PE extent AND outside its readout extent (+ 2 x MARGIN_PX)
    """
    def __init__(self, geom, shape, fov_mm=35.0, margin_px=MARGIN_PX):
        self.geom, self.shape, self.fov_mm = dict(geom), tuple(shape), fov_mm
        g = geom
        Y, X = _coords(shape, fov_mm)
        m = margin_px * PX_MM
        d_out = np.hypot(Y - g["cy"], X - g["cx"])
        d_in = np.hypot(Y - g["hy"], X - g["hx"])
        d_oil = np.hypot(Y - g["oy"], X - g["ox"])
        self.water = (d_out <= g["R"] - m) & (d_in >= g["Rh"] + m) & (d_oil >= g["ro"] + m)
        self.oil = (d_oil <= g["ro"] - m) & (d_in <= g["Rh"] - m)
        self.object = d_out <= g["R"] + 2 * m
        self.background = ~self.object
        xlo, xhi = g["cx"] - g["R"] - 2 * m, g["cx"] + g["R"] + 2 * m
        ylo, yhi = g["cy"] - g["R"] - 2 * m, g["cy"] + g["R"] + 2 * m
        cols = (X >= xlo) & (X <= xhi)
        rows_out = (Y < ylo) | (Y > yhi)
        self.ghost = self.background & cols & rows_out
        self.noise = (~cols) & rows_out

    def counts(self):
        return {k: int(getattr(self, k).sum()) for k in ("water", "oil", "background", "ghost", "noise")}


_GEOM = {}


def geometry(ref=REFERENCE_TAG, slice_=None, volumes=None):
    """Geometry dict (see fit_geometry) of the reference scan: mean magnitude over `volumes` (default: all volumes
    with b <= 20, else all) of the slice nearest z = 0 (or `slice_`). Cached in memory and runs/oct18_cache/geom_*.json."""
    ref = _tag(ref)
    si = _slice_index(ref, slice_)
    key = (ref, si, None if volumes is None else tuple(volumes))
    if key in _GEOM:
        return _GEOM[key]
    f = CACHE / f"geom_{re.sub(r'[^A-Za-z0-9_.+-]', '_', ref)}_s{si}_{'all' if volumes is None else '-'.join(map(str, volumes))}.json"
    CACHE.mkdir(parents=True, exist_ok=True)
    if f.exists():
        g = json.loads(f.read_text())
    else:
        img = images(ref)
        p = _protocol(ref)
        if volumes is None:
            volumes = [i for i, b in enumerate(p["b_per_volume"]) if b <= 20] or list(range(img.shape[0]))
        g = fit_geometry(img[list(volumes), si].mean(axis=0), p["fov_mm"])
        f.write_text(json.dumps(g, indent=1))
    _GEOM[key] = g
    return g


def masks(tag, slice_=None, ref=REFERENCE_TAG):
    """MaskSet for scan `tag` (shape taken from its protocol; PE64 scans get 64-row masks from the same mm geometry).

    ref = a tag  -> geometry fitted once on that scan's central slice (default 'test6_CHESS_off_stock'); every scan
                    and slice then uses IDENTICAL physical ROIs (assumes the phantom did not move between scans);
    ref = 'self' -> geometry fitted on this scan's own `slice_` (mean over its b<=20 volumes), per slice.
    """
    tag = _tag(tag)
    p = _protocol(tag)
    shape = (p["pe_lines"], p["no_samples"])
    if ref == "self":
        img = images(tag)
        si = _slice_index(tag, slice_)
        vols = [i for i, b in enumerate(p["b_per_volume"]) if b <= 20] or list(range(img.shape[0]))
        g = fit_geometry(img[vols, si].mean(axis=0), p["fov_mm"])
    else:
        g = geometry(ref)
    return MaskSet(g, shape, p["fov_mm"])


def water_mask(tag, slice_=None, ref=REFERENCE_TAG):
    """Boolean (PE, RO) water-annulus mask (identical for every slice unless ref='self'); see MaskSet."""
    return masks(tag, slice_, ref).water


def oil_mask(tag, slice_=None, ref=REFERENCE_TAG):
    return masks(tag, slice_, ref).oil


def background_mask(tag, slice_=None, ref=REFERENCE_TAG):
    return masks(tag, slice_, ref).background


def ghost_mask(tag, slice_=None, ref=REFERENCE_TAG):
    return masks(tag, slice_, ref).ghost


def noise_mask(tag, slice_=None, ref=REFERENCE_TAG):
    return masks(tag, slice_, ref).noise


def expected_oil_shift_px(tag):
    """Oil displacement (px, +col) predicted from the protocol's CHESS carrier: -chem_shift_freq / (Hz per pixel)."""
    p = _protocol(_tag(tag))
    return -p["chess"]["freq_hz"] / p["hz_per_px"]


@lru_cache(maxsize=None)
def effective_b(tag, strict=True):
    """Local-PPL primary-pathway b tensor metadata, per volume; never silently use a nominal fallback.

    The returned scanner/recon/effective_b metadata includes EffectiveBValue, BMatrix (six components),
    BMatrixSource, warnings and source/RF hashes. This is a source model, not measured gradient calibration.
    Set strict=False only to inspect the failure metadata (and explicitly report any nominal fallback).
    """
    from bare_bones_recon_fse import read_diffusion
    from effective_b import effective_b as build
    tag = _tag(tag)
    _check_available(tag)
    p = _protocol(tag)
    with redirect_stdout(io.StringIO()):
        result = build(header(tag), read_diffusion(header(tag)), p["volumes"], p["pe_lines"], p["pe_order"],
                       cache_dir=CACHE / "effective_b")
    if strict and not result["BMatrixSource"].startswith("event-model-primary-pathway"):
        raise RuntimeError(f"{tag}: local PPL effective-b failed: {result['BMatrixWarnings']}")
    return result


# ====================================================================================== metrics
def roi_mean(img, mask):
    v = np.asarray(img)[mask]
    return float(v.mean()) if v.size else float("nan")


def roi_std(img, mask):
    v = np.asarray(img)[mask]
    return float(v.std(ddof=1)) if v.size > 1 else float("nan")


def noise_sigma_corners(img, frac=0.12):
    """Rayleigh-corrected noise sigma from the four corners (tools/b1_dam_map.noise_sigma: sqrt(mean(I^2)/2),
    corners = 12% of each side, at least 4 px). Corners ignore the ghost/oil geometry; use noise_sigma_mask for ROI-based."""
    import b1_dam_map as b1
    return float(b1.noise_sigma(np.asarray(img), frac))


def noise_sigma_mask(img, mask):
    """Rayleigh-corrected sigma over a mask (use MaskSet.noise): sqrt(mean(I^2)/2)."""
    v = np.asarray(img, float)[mask]
    return float(np.sqrt(np.mean(v ** 2) / 2.0)) if v.size else float("nan")


def repeat_noise(img1, img2, mask):
    """Noise SD from two repeats of the same acquisition: SD(img1 - img2 inside mask) / sqrt(2)."""
    d = (np.asarray(img1, float) - np.asarray(img2, float))[mask]
    return float(d.std(ddof=1) / np.sqrt(2.0)) if d.size > 1 else float("nan")


def snr(img, signal_mask, sigma):
    """mean(img in signal_mask) / sigma; sigma = a number (e.g. noise_sigma_corners(img) or repeat_noise(...))."""
    return roi_mean(img, signal_mask) / sigma


def ghost_ratio(img, ms, corrected=False):
    """mean(img in ms.ghost) / mean(img in ms.water).  corrected=True removes the noise floor in quadrature:
    sqrt(max(mean(g^2) - mean(n^2), 0)) / mean(water), n from ms.noise (the previous session's convention, RMS-based)."""
    w = roi_mean(img, ms.water)
    if not corrected:
        return roi_mean(img, ms.ghost) / w
    g2 = float(np.mean(np.asarray(img, float)[ms.ghost] ** 2))
    n2 = float(np.mean(np.asarray(img, float)[ms.noise] ** 2))
    return float(np.sqrt(max(g2 - n2, 0.0)) / w)


def scan_metrics(tag, volume=0, slice_=None, ref=REFERENCE_TAG):
    """Convenience: dict of water/oil means, noise sigmas, SNRs and ghost ratios for one (volume, slice)."""
    tag = _tag(tag)
    si = _slice_index(tag, slice_)
    stack = images(tag)
    img = stack[volume, si]
    ms = masks(tag, si, ref)
    sig_c = noise_sigma_corners(img)
    sig_m = noise_sigma_mask(img, ms.noise)
    out = dict(tag=tag, volume=volume, slice=si, water=roi_mean(img, ms.water), oil=roi_mean(img, ms.oil),
               sigma_corners=sig_c, sigma_mask=sig_m, snr_water=roi_mean(img, ms.water) / sig_c,
               snr_oil=roi_mean(img, ms.oil) / sig_c, ghost=ghost_ratio(img, ms), ghost_corr=ghost_ratio(img, ms, True),
               water_cv=roi_std(img, ms.water) / roi_mean(img, ms.water))
    p = _protocol(tag)
    # A matched b alone is insufficient: direction and both lobe timings must also match.
    rows = p["b_rows"]
    same_row = rows[p["row_per_volume"][0]] == rows[p["row_per_volume"][1]] if stack.shape[0] >= 2 else False
    if same_row:
        out["repeat_sigma_water"] = repeat_noise(stack[0, si], stack[1, si], ms.water)
    return out


# ====================================================================================== navigator echo train
def volume_nav(tag, volume=0, slice_=0, include_extra=False):
    """Volume-navigator echo train, complex (L, samples), L = imaging ETL (nav_on 1, 2); None for nav_on 0.
    nav_on 2 with include_extra=True also returns the appended unencoded (ETL+1)-th view (L+1 rows)."""
    p = _protocol(_tag(tag))
    if p["nav_on"] == 0:
        return None
    s = split(tag, volume, slice_)
    nav = s["vol_nav"]
    if include_extra and s["vol_nav_extra"] is not None:
        nav = np.concatenate([nav, s["vol_nav_extra"]], axis=0)
    return nav


def echo_envelope(tag, volume=0, slice_=0, kind="l2", normalize=False, include_extra=False):
    """Volume-navigator echo amplitudes, (L,) float; None for nav_on 0.

    kind='l2'       L2 norm of each raw k-space line (= norm of its 1-D readout projection, Parseval; what
                    bare_bones_recon.nav_envelope uses; insensitive to readout phase ramps; noise adds in quadrature).
    kind='proj_sum' sum over readout of |1-D FFT of the line| (area of the magnitude projection; linear in signal).
    kind='kcenter'  |line[N/2+1]|: the k_x=0 sample of the echo (peak at sample index 65 in these scans) = |sum of the
                    complex projection|; drops if the projection carries a phase ramp.
    normalize=True divides by echo 1. Raw units depend on the RX gain (30 for all of today's scans)."""
    nav = volume_nav(tag, volume, slice_, include_extra)
    if nav is None:
        return None
    if kind == "l2":
        a = np.linalg.norm(nav, axis=1)
    elif kind == "proj_sum":
        a = np.abs(np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(nav, axes=1), axis=1), axes=1)).sum(axis=1)
    elif kind == "kcenter":
        a = np.abs(nav[:, nav.shape[1] // 2 + 1])
    else:
        raise ValueError(kind)
    a = a.astype(float)
    return a / a[0] if normalize else a


def echo_phase_fit(tag, volume=0, slice_=0, n_echoes=None):
    """Odd/even alternation and echo-phase ramp of the volume-navigator train (generalises
    tools/offcentre_phase_cal.read_scan + fit_ramp to any ETL and nav_on 1/2). Returns None for nav_on 0.

    Model (deg): phi_e = a + s (e-1) + h (-1)^e, e = 1..L, from the inner-product phase of every echo against echo 1,
    angle(sum_x nav_e conj(nav_1)). Result dict: s (deg/echo), h (deg, odd/even alternation), rms (deg), alias_s,
    alias_h (the (s+-180, h+-90) alias, identical echo phases), ip_deg (L,) per-echo inner-product phases (wrapped),
    amp (L,) l2 amplitudes, L, z_mm, tag, volume, slice. The tool's PASS limits are |s|,|h| <= 5 deg.
    n_echoes limits the fit to the first n echoes (late echoes of ETL 32 are noisy)."""
    nav = volume_nav(tag, volume, slice_)
    if nav is None:
        return None
    import offcentre_phase_cal as opc
    if n_echoes:
        nav = nav[:n_echoes]
    ip = np.angle(np.sum(nav * np.conj(nav[0:1]), axis=-1))
    fit = opc.fit_ramp(ip)
    p = _protocol(_tag(tag))
    fit.update(ip_deg=np.degrees(ip), amp=np.linalg.norm(nav, axis=1), L=int(nav.shape[0]), tag=_tag(tag),
               volume=volume, slice=slice_, z_mm=p["slice_offsets_mm"][slice_],
               b=p["b_per_volume"][volume] if p["b_per_volume"] else None)
    return fit


def echo_phase_fit_scan(tag, volume=0, n_echoes=None):
    """Per-slice fits for one volume with the +z/-z alias resolution of tools/offcentre_phase_cal.analyse_scan
    (the ramp is odd in slice frequency). Returns the list of per-slice dicts (keys of analyse_scan: s, h, rms_deg,
    alias_s, alias_h, z_mm, verdict, ip_deg, ...); None for nav_on 0."""
    p = _protocol(_tag(tag))
    if p["nav_on"] == 0:
        return None
    import offcentre_phase_cal as opc
    ips = []
    for sl in range(p["n_slices"]):
        nav = volume_nav(tag, volume, sl)
        nav = nav[:n_echoes] if n_echoes else nav
        ips.append(np.angle(np.sum(nav * np.conj(nav[0:1]), axis=-1)))
    bw = opc.RF_BW.get(p["rfnum"], 3000)
    scan = dict(offsets_mm=np.asarray(p["slice_offsets_mm"], float), hz_per_mm=0.71 * bw / p["thickness_mm"],
                ip=np.array(ips), phmode=p["v183_phmode"], phcal=p["v183_phcal"], L=len(ips[0]), volume=volume,
                b=None, label=tag, rfnum=p["rfnum"], rf_bw_hz=bw, thickness_mm=p["thickness_mm"], nsamp=p["no_samples"])
    return opc.analyse_scan(scan)["slices"]
