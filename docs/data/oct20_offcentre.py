"""Off-centre b0 ghosting in the 2026-10-20 in-vivo rat-brain session: navigator phase law, image ghost level,
repeatability.

Data: v1.84 FSE-DWI, ETL16, centric order, 128 PE lines (8 shots) + a 16-echo volume navigator (nav_on 1), five
repeats of a 2-volume (b0, b6000) protocol with 5 slices (test0/test0c at z = -5,-2,0,+2,+5 mm; test0d/e/f at
z = -6,-3,0,+3,+6 mm; 1.5-mm slices, slice_interleave 2, v183_phmode 0, phcal 0, phcor0 0, v184_phase_on 0;
RX gain 30 except test0f = 180). The phantom reference is docs/data/oct18_phase.csv (T4, phase_on 0, b10).

Outputs (run from the repo root, python docs/data/oct20_offcentre.py [--workers N] [--no-cache]):
  docs/data/oct20_offcentre.csv   one row per (tag, volume, slice): navigator fits (3 echo windows), nav quality, and for
                                  b0 the ghost metrics, autofocus phases and navigator-vs-autofocus agreement
  docs/data/oct20_offcentre.json  everything above plus scaling fits, phantom comparison, symmetry, repeatability
  docs/figures/physical_scanner_2026-10-20/offcentre_b0.png

Method notes
* Navigator phase model (tools/offcentre_phase_cal.fit_ramp, analyse_scan): ip_e = angle(sum_x nav_e conj(nav_1)),
  phi_e = a + s (e-1) + h (-1)^e, e = 1..L, alias (s+-180, h+-90) resolved jointly for +z/-z pairs. The primary window is
  all 16 echoes; first 8 echoes (phantom T4 comparison) and last 8 echoes (steady state; e' = e - 8 keeps the parity of
  (-1)^e so s and h keep their meaning) are fitted the same way. Offset frequency f = z * 0.71 * RF-BW / thickness
  (1420 Hz/mm in vivo, 2130 Hz/mm in the 1-mm phantom).
* Ghost metrics: oct20_ghost.ghost_metrics (GEF = ghost energy / (ghost + support energy), noise-corrected).
  Support chain per slice: provisional = Otsu x LEVEL_MULT on the smoothed uncorrected b0 -> echo-grouped autofocus
  (16 groups, constant + readout-linear) -> support from the corrected image (default Otsu, dil 3) -> echo-grouped
  autofocus again. GEF before / after-echo / after-shot (8 groups) / after-random (16 groups of 8 rows) /
  after-echo (constant only) / after-navigator-phase (constant per echo, taken from ip_e) are all evaluated on the SAME
  final support.
* Autofocus implementation: fast_autofocus has exactly the objective and parametrisation of oct20_ghost.autofocus but is
  minimised with analytic gradients (L-BFGS-B, zero + 2 random starts) because the Powell version takes ~2 min per call
  on this shared machine. The final echo-grouped fit of every test0d slice is repeated with g.autofocus and compared in
  the JSON (validation_vs_g_autofocus: cost within 0.03-0.2 %, GEF identical to 1e-3).
* Navigator vs autofocus: the autofocus constant a_e (rows of echo e multiplied by exp(-i a_e)) estimates the same
  quantity as ip_e. Both are zero for echo 1 by construction, so no constant is fitted. In the centric train echo 1
  carries 83-95 % of the k-space energy, echoes 2-4 about 5-14 %, and echoes 5-16 < 0.4 % each, so a_e of late echoes is
  not constrained by the image (flat cost); agreement is therefore reported per echo.
* extras stage: navigator phase applied to the first n echoes only, echo correction followed by shot-grouped
  autofocus, and the removed ghost map |before - echo-corrected| used for the repeatability correlation.
* First run from scratch takes ~15-25 min with 6-8 workers (autofocus stages are cached in runs/oct20_cache/offcentre).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import optimize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/data"))
sys.path.insert(0, str(ROOT / "tools"))
import oct20_common as c  # noqa: E402
import oct20_ghost as g  # noqa: E402
import offcentre_phase_cal as opc  # noqa: E402

OUT_CSV = ROOT / "docs/data/oct20_offcentre.csv"
OUT_JSON = ROOT / "docs/data/oct20_offcentre.json"
FIG_DIR = ROOT / "docs/figures/physical_scanner_2026-10-20"
OUT_FIG = FIG_DIR / "offcentre_b0.png"
PHANTOM_CSV = ROOT / "docs/data/oct18_phase.csv"
PHANTOM_JSON = ROOT / "docs/data/oct18_phase.json"
GCACHE = c.CACHE / "offcentre"

TAGS = ["test0", "test0c", "test0d", "test0e", "test0f"]
FAMILY = {"test0": "A", "test0c": "A", "test0d": "B", "test0e": "B", "test0f": "B"}
WINDOWS = {"all16": slice(0, 16), "first8": slice(0, 8), "last8": slice(8, 16)}
LEVEL_MULT = 1.5            # provisional support threshold = LEVEL_MULT x Otsu (fraction of the 99.5th percentile)
REV = "oct20-offcentre-v1"
FIG_TAG = "test0d"


# ------------------------------------------------------------------------------------------------ small helpers
def wrap180(x):
    return (np.asarray(x, float) + 180.0) % 360.0 - 180.0


def circ_mean_deg(x, w=None):
    x = np.radians(np.asarray(x, float))
    w = np.ones_like(x) if w is None else np.asarray(w, float)
    return float(np.degrees(np.angle(np.sum(w * np.exp(1j * x)))))


def circ_corr(a_deg, b_deg):
    """Circular-circular correlation coefficient (Jammalamadaka-SenGupta), in [-1, 1]."""
    a, b = np.radians(a_deg), np.radians(b_deg)
    sa = np.sin(a - np.angle(np.mean(np.exp(1j * a))))
    sb = np.sin(b - np.angle(np.mean(np.exp(1j * b))))
    den = np.sqrt(np.sum(sa ** 2) * np.sum(sb ** 2))
    return float(np.sum(sa * sb) / den) if den > 0 else float("nan")


def circ_stats(a_deg, ip_deg, w=None, sel=None):
    """Agreement of two per-echo phase vectors (deg): direct circular rms difference, rms after removing a constant
    (weighted circular mean), mean resultant length of the difference, circular correlation, constant offset."""
    a, ip = np.asarray(a_deg, float), np.asarray(ip_deg, float)
    sel = np.arange(len(a)) if sel is None else np.asarray(sel)
    w = np.ones(len(a)) if w is None else np.asarray(w, float)
    d, ww = wrap180(a - ip)[sel], w[sel]
    const = circ_mean_deg(d, ww)
    res = wrap180(d - const)
    return dict(rms_direct=float(np.sqrt(np.sum(ww * d ** 2) / np.sum(ww))),
                rms_const_removed=float(np.sqrt(np.sum(ww * res ** 2) / np.sum(ww))),
                resultant=float(np.abs(np.sum(ww * np.exp(1j * np.radians(d))) / np.sum(ww))),
                circ_corr=circ_corr(a[sel], ip[sel]), const_deg=const, n=int(len(sel)))


def linfit(x, y, through_origin=False):
    x, y = np.asarray(x, float), np.asarray(y, float)
    A = x[:, None] if through_origin else np.stack([np.ones_like(x), x], 1)
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    r = y - A @ coef
    dof = max(len(y) - A.shape[1], 1)
    s2 = float(np.sum(r ** 2) / dof)
    cov = s2 * np.linalg.inv(A.T @ A)
    sst = float(np.sum((y - (0.0 if through_origin else y.mean())) ** 2))
    out = dict(slope=float(coef[-1]), slope_se=float(np.sqrt(cov[-1, -1])), rms_resid=float(np.sqrt(np.mean(r ** 2))),
               r2=float(1 - np.sum(r ** 2) / sst) if sst > 0 else float("nan"), n=int(len(y)))
    out["intercept"] = 0.0 if through_origin else float(coef[0])
    out["intercept_se"] = 0.0 if through_origin else float(np.sqrt(cov[0, 0]))
    return out


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return jsonable(o.tolist())
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


# ------------------------------------------------------------------------------------------------ navigator
def nav_arrays(tag, vol):
    """ip (S, L) rad, amp (S, L), coh (S, L): inner-product phase vs echo 1, L2 amplitude, coherence with echo 1."""
    p = c.protocol(tag)
    ips, amps, cohs = [], [], []
    for sl in range(p["n_slices"]):
        nav = c.split(tag, vol, sl)["vol_nav"]
        inner = np.sum(nav * np.conj(nav[0:1]), axis=-1)
        amp = np.linalg.norm(nav, axis=1)
        ips.append(np.angle(inner))
        amps.append(amp)
        cohs.append(np.abs(inner) / (amp * amp[0]))
    return np.array(ips), np.array(amps), np.array(cohs)


def nav_fits(tag, ip, window):
    """oct18/offcentre_phase_cal analyse_scan on the chosen echo window (joint +z/-z alias selection)."""
    p = c.protocol(tag)
    bw = opc.RF_BW.get(p["rfnum"], 3000)
    w = WINDOWS[window]
    scan = dict(offsets_mm=np.asarray(p["slice_offsets_mm"], float), hz_per_mm=0.71 * bw / p["thickness_mm"],
                ip=np.array(ip)[:, w], phmode=p["v183_phmode"], phcal=p["v183_phcal"], L=int(ip[:, w].shape[1]),
                volume=0, b=None, label=tag, rfnum=p["rfnum"], rf_bw_hz=bw, thickness_mm=p["thickness_mm"],
                nsamp=p["no_samples"])
    return opc.analyse_scan(scan)["slices"]


def fit_curve(ip_deg, s, h):
    """Model phases a + s (e-1) + h (-1)^e (deg, wrapped) with a = circular mean of the residual."""
    e = np.arange(1, len(ip_deg) + 1, dtype=float)
    base = s * (e - 1.0) + h * (-1.0) ** e
    a = circ_mean_deg(np.asarray(ip_deg) - base)
    return wrap180(a + base), a


def collect_nav():
    """rows keyed (tag, volume, slice) with fits for the three windows."""
    rows = {}
    for tag in TAGS:
        p = c.protocol(tag)
        for vol in range(p["volumes"]):
            ip, amp, coh = nav_arrays(tag, vol)
            fits = {w: nav_fits(tag, ip, w) for w in WINDOWS}
            for sl in range(p["n_slices"]):
                f16 = fits["all16"][sl]
                r = dict(tag=tag, rx_gain=int(p["rx_gain"]), volume=int(vol), b=float(p["b_per_volume"][vol]), slice=sl,
                         z_mm=float(p["slice_offsets_mm"][sl]), f_hz=f16["f_hz"], f_khz=f16["f_hz"] / 1000.0,
                         thickness_mm=float(p["thickness_mm"]))
                for w in WINDOWS:
                    f = fits[w][sl]
                    r.update({f"s_{w}": f["s"], f"h_{w}": f["h"], f"rms_{w}": f["rms_deg"],
                              f"alias_s_{w}": f["alias_s"], f"alias_h_{w}": f["alias_h"]})
                r["alias_flag_all16"] = "canonical" if (abs(f16["s"]) < 90) else "s~180 branch"
                r.update(amp1=float(amp[sl, 0]), amp_last_over_1=float(amp[sl, -1] / amp[sl, 0]),
                         coh_mean=float(np.mean(coh[sl])), coh_min=float(np.min(coh[sl])), coh_last=float(coh[sl, -1]),
                         ip_deg=np.degrees(ip[sl]), amp_rel=amp[sl] / amp[sl, 0], coh=coh[sl])
                s, h = f16["s"], f16["h"]
                r["fit_curve_deg"], r["fit_const_deg"] = fit_curve(np.degrees(ip[sl]), s, h)
                rows[(tag, vol, sl)] = r
    return rows


# ------------------------------------------------------------------------------------------------ ghost worker
def _sig(tag):
    return hashlib.sha256((c._signature(tag) + REV + str(LEVEL_MULT)).encode()).hexdigest()[:16]


def _support_level(im, mult):
    sm = g.ndimage.gaussian_filter(np.asarray(im, float), 1.0)
    return mult * g._otsu(sm) / np.percentile(sm, 99.5)


def _iou(a, b):
    return float((a & b).sum() / max((a | b).sum(), 1))


def _gm(img, sup):
    m = g.ghost_metrics(img, sup)
    return dict(gef=float(m["gef"]), ratio=float(m["ghost_to_signal_rms"]), snr=float(m["snr_support_rms"]),
                sigma=float(m["sigma"]), n_support=m["n_support"], n_ghost=m["n_ghost"])


def fast_autofocus(k, group, support, linear=True, n_starts=3, seed=0, maxiter=1000):
    """Same objective and parametrisation as oct20_ghost.autofocus (per-group constant [+ readout-linear] phase
    exp(-i (a_g + b_g xn)) on rows of the hybrid (x, ky) data, group 0 fixed as reference, minimise the energy in the
    ghost region) but minimised with analytic gradients (L-BFGS-B) instead of Powell, ~10x faster. Starts: zero and
    random constants. Validated against g.autofocus on test0d (see JSON 'validation_vs_g_autofocus'): identical minima
    to < 1e-6 relative in cost. Returns the same dict keys as g.autofocus."""
    groups = np.unique(group[group >= 0])
    G = len(groups)
    gmap = np.full(group.shape, G, int)
    for i, gg in enumerate(groups):
        gmap[group == gg] = i
    sup, gh, nz = g.regions(support)
    h = g._hybrid(k)
    N, nx = h.shape
    xn = (np.arange(nx) - nx // 2) / nx
    ghf = gh.astype(float)

    def unpack(p):
        a = np.zeros(G + 1)
        b = np.zeros(G + 1)
        a[1:G] = p[:G - 1]
        if linear:
            b[1:G] = p[G - 1:]
        return a, b

    def fg(p):
        a, b = unpack(p)
        Y = h * np.exp(-1j * (a[gmap][:, None] + b[gmap][:, None] * xn[None, :]))
        img = np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(Y, axes=0), axis=0), axes=0)
        W = ghf * img
        cost = float(np.sum(np.abs(W) ** 2))
        Gd = np.fft.fftshift(np.fft.fft(np.fft.ifftshift(W, axes=0), axis=0), axes=0) / N     # adjoint of the ky transform
        T = np.imag(np.conj(Gd) * Y)
        ga = 2.0 * np.bincount(gmap, T.sum(1), minlength=G + 1)
        gb = 2.0 * np.bincount(gmap, (T * xn[None, :]).sum(1), minlength=G + 1)
        return cost, (np.concatenate([ga[1:G], gb[1:G]]) if linear else ga[1:G])

    npar = (G - 1) * (2 if linear else 1)
    rng = np.random.default_rng(seed)
    starts = [np.zeros(npar)] + [np.concatenate([rng.uniform(-np.pi, np.pi, G - 1), np.zeros(npar - (G - 1))])
                                 for _ in range(n_starts - 1)]
    best = None
    for p0 in starts:
        r = optimize.minimize(fg, p0, jac=True, method="L-BFGS-B",
                              options=dict(maxiter=maxiter, maxfun=2 * maxiter, ftol=1e-11, gtol=1e-8))
        if best is None or r.fun < best.fun:
            best = r
    a, b = unpack(best.x)
    img0 = g._image_from_hybrid(h)
    img1 = g._image_from_hybrid(h * np.exp(-1j * (a[gmap][:, None] + b[gmap][:, None] * xn[None, :])))
    return dict(a=a[:G], b=b[:G], groups=groups, img_before=img0, img_after=img1,
                before=g.ghost_metrics(img0, support), after=g.ghost_metrics(img1, support), cost=best.fun)


def ghost_task(args):
    """All ghost analysis of the b0 volume of one slice. Cached as npz."""
    tag, sl, use_cache = args
    GCACHE.mkdir(parents=True, exist_ok=True)
    f = GCACHE / f"{tag}_sl{sl}.npz"
    sig = _sig(tag)
    if use_cache and f.exists():
        with np.load(f, allow_pickle=False) as s:
            if str(s["signature"]) == sig:
                return {k: s[k] for k in s.files}
    t0 = time.time()
    p = c.protocol(tag)
    k, echo, shot = c.kspace(tag, 0, sl)
    nav = c.split(tag, 0, sl)["vol_nav"]
    ip = np.angle(np.sum(nav * np.conj(nav[0:1]), axis=-1))
    img0 = g._image_from_hybrid(g._hybrid(k))
    mag0 = np.abs(img0)
    sup0 = g.support_mask(mag0, level=_support_level(mag0, LEVEL_MULT))
    sup_naive = g.support_mask(mag0)                                  # plain Otsu on the uncorrected image
    # 1) echo-grouped autofocus on the provisional support; 2) support from the corrected image; 3) rerun
    af1 = fast_autofocus(k, echo, sup0, linear=True)
    sup1 = g.support_mask(np.abs(af1["img_after"]))
    af2 = fast_autofocus(k, echo, sup1, linear=True)
    sup2 = g.support_mask(np.abs(af2["img_after"]))                   # stability check of the support
    # controls on the same final support sup1
    afs = fast_autofocus(k, shot, sup1, linear=True)                     # 8 shot groups
    rng = np.random.default_rng(20261020 + 100 * TAGS.index(tag) + sl)
    rnd = rng.permutation(np.repeat(np.arange(16), p["pe_lines"] // 16))
    afr = fast_autofocus(k, rnd, sup1, linear=True)                   # 16 random groups of 8 rows
    afc = fast_autofocus(k, echo, sup1, linear=False)                  # echo, constant only
    img_nav = g.apply_shot_phase(k, echo, ip, np.zeros(16))
    img_navn = g.apply_shot_phase(k, echo, -ip, np.zeros(16))
    e_rows = np.array([np.sum(np.abs(k[echo == e]) ** 2) for e in range(16)])
    out = dict(
        signature=np.array(sig), z_mm=np.array(p["slice_offsets_mm"][sl]), seconds=np.array(time.time() - t0),
        mag_before=mag0.astype(np.float32), mag_echo=np.abs(af2["img_after"]).astype(np.float32),
        mag_shot=np.abs(afs["img_after"]).astype(np.float32), mag_nav=np.abs(img_nav).astype(np.float32),
        sup0=sup0, sup1=sup1, sup2=sup2, sup_naive=sup_naive, sup_naive_area=np.array(int(sup_naive.sum())),
        a_echo=af2["a"], b_echo=af2["b"], cost_echo=np.array(af2["cost"]), a_echo_pass1=af1["a"],
        a_shot=afs["a"], b_shot=afs["b"], a_echoc=afc["a"], ip=ip, echo_energy=e_rows,
        iou_12=np.array(_iou(sup1, sup2)), iou_01=np.array(_iou(sup0, sup1)),
        area0=np.array(int(sup0.sum())), area1=np.array(int(sup1.sum())), area2=np.array(int(sup2.sum())),
        cost_pass1=np.array(af1["cost"]),
    )
    metrics = dict(
        before=_gm(img0, sup1), before_naive=_gm(img0, sup_naive), before_sup0=_gm(img0, sup0),
        echo=_gm(af2["img_after"], sup1), echo_pass1=_gm(af1["img_after"], sup1), shot=_gm(afs["img_after"], sup1),
        random16=_gm(afr["img_after"], sup1), echo_const=_gm(afc["img_after"], sup1),
        nav=_gm(img_nav, sup1), nav_neg=_gm(img_navn, sup1),
        before_sup2=_gm(img0, sup2), echo_sup2=_gm(af2["img_after"], sup2))
    for key, val in metrics.items():
        for mk, mv in val.items():
            out[f"m_{key}_{mk}"] = np.array(mv)
    with np.errstate(all="ignore"):
        tmp = f.with_name(f.stem + ".tmp.npz")
        np.savez_compressed(tmp, **out)
        tmp.replace(f)
    return out


def load_ghost(tag, sl):
    with np.load(GCACHE / f"{tag}_sl{sl}.npz", allow_pickle=False) as s:
        if str(s["signature"]) != _sig(tag):
            raise RuntimeError(f"stale ghost cache for {tag} slice {sl}")
        return {k: s[k] for k in s.files}


def run_ghost(workers, use_cache):
    allj = [(t, sl) for t in TAGS for sl in range(c.protocol(t)["n_slices"])]

    def fresh(t, sl):
        f = GCACHE / f"{t}_sl{sl}.npz"
        if not (use_cache and f.exists()):
            return False
        try:
            load_ghost(t, sl)
            return True
        except Exception:
            return False

    todo = [(t, sl, use_cache) for t, sl in allj if not fresh(t, sl)]
    print(f"ghost stage: {len(allj)} slices, {len(todo)} to compute with {workers} workers", flush=True)
    if todo:
        with ProcessPoolExecutor(max_workers=min(workers, len(todo))) as ex:
            for j, r in zip(todo, ex.map(ghost_task, todo)):
                print(f"  done {j[0]} slice {j[1]} z={float(r['z_mm']):+.1f}: GEF {float(r['m_before_gef']):.3f} -> "
                      f"echo {float(r['m_echo_gef']):.3f}, shot {float(r['m_shot_gef']):.3f}  ({float(r['seconds']):.0f} s)",
                      flush=True)
    return {(t, sl): load_ghost(t, sl) for t, sl in allj}


VALIDATION_TAG = "test0d"


def validate_task(args):
    """Rerun the final echo-grouped autofocus with oct20_ghost.autofocus (Powell, 6 starts) on the cached final support
    and compare with fast_autofocus (cost, GEF after, per-echo phases)."""
    tag, sl, use_cache = args
    f = GCACHE / f"valid_{tag}_sl{sl}.npz"
    sig = _sig(tag)
    if use_cache and f.exists():
        with np.load(f, allow_pickle=False) as sv:
            if str(sv["signature"]) == sig:
                return {k_: sv[k_] for k_ in sv.files}
    gr = load_ghost(tag, sl)
    k, echo, shot = c.kspace(tag, 0, sl)
    t0 = time.time()
    ref = g.autofocus(k, echo, gr["sup1"], linear=True)
    a_ref = wrap180(np.degrees(ref["a"]))
    a_fast = wrap180(np.degrees(gr["a_echo"]))
    d = wrap180(a_ref - a_fast)
    out = dict(signature=np.array(sig), cost_powell=np.array(ref["cost"]), cost_fast=np.array(gr["cost_echo"]),
               gef_powell=np.array(ref["after"]["gef"]), gef_fast=np.array(gr["m_echo_gef"]),
               a_rms_diff_deg=np.array(float(np.sqrt(np.mean(d ** 2)))), a_max_abs_diff_deg=np.array(float(np.max(np.abs(d)))),
               seconds=np.array(time.time() - t0), z_mm=np.array(float(gr["z_mm"])))
    tmp = f.with_name(f.stem + ".tmp.npz")
    np.savez_compressed(tmp, **out)
    tmp.replace(f)
    return out


def run_validation(workers, use_cache):
    p = c.protocol(VALIDATION_TAG)
    jobs = [(VALIDATION_TAG, sl, use_cache) for sl in range(p["n_slices"])]
    print(f"validation vs g.autofocus: {len(jobs)} slices with {workers} workers", flush=True)
    with ProcessPoolExecutor(max_workers=min(workers, len(jobs))) as ex:
        res = list(ex.map(validate_task, jobs))
    rows = []
    for j, r in zip(jobs, res):
        rows.append(dict(tag=j[0], slice=j[1], z_mm=float(r["z_mm"]), cost_powell=float(r["cost_powell"]),
                         cost_fast=float(r["cost_fast"]),
                         cost_rel_diff=float((r["cost_fast"] - r["cost_powell"]) / r["cost_powell"]),
                         gef_powell=float(r["gef_powell"]), gef_fast=float(r["gef_fast"]),
                         a_rms_diff_deg=float(r["a_rms_diff_deg"]), a_max_abs_diff_deg=float(r["a_max_abs_diff_deg"])))
        print("  ", rows[-1], flush=True)
    return rows


def _hybrid_to_k(h):
    return np.fft.fftshift(np.fft.fft(np.fft.ifftshift(h, axes=1), axis=1), axes=1)


def extras_task(args):
    """Second-stage ghost diagnostics per slice (cached): navigator phase applied to the first n echoes only, echo-grouped
    correction followed by shot-grouped autofocus (residual shot-structured ghost), and the removed ghost map."""
    tag, sl, use_cache = args
    f = GCACHE / f"extra_{tag}_sl{sl}.npz"
    sig = _sig(tag)
    if use_cache and f.exists():
        with np.load(f, allow_pickle=False) as s:
            if str(s["signature"]) == sig:
                return {k_: s[k_] for k_ in s.files}
    gr = load_ghost(tag, sl)
    k, echo, shot = c.kspace(tag, 0, sl)
    sup1, ip = gr["sup1"], gr["ip"]
    h = g._hybrid(k)
    nx = h.shape[1]
    xn = (np.arange(nx) - nx // 2) / nx
    img0 = g._image_from_hybrid(h)
    out = dict(signature=np.array(sig))
    for n in (2, 3, 4, 8):
        a = np.where(np.arange(16) < n, ip, 0.0)
        out[f"m_navfirst{n}_gef"] = np.array(g.ghost_metrics(g.apply_shot_phase(k, echo, a, np.zeros(16)), sup1)["gef"])
    h2 = h * np.exp(-1j * (gr["a_echo"][echo][:, None] + gr["b_echo"][echo][:, None] * xn[None, :]))
    imge = g._image_from_hybrid(h2)
    afs2 = fast_autofocus(_hybrid_to_k(h2), shot, sup1, linear=True)
    out["m_echoshot_gef"] = np.array(afs2["after"]["gef"])
    out["m_echoshot_before_gef"] = np.array(g.ghost_metrics(imge, sup1)["gef"])
    out["a_shot_after_echo"] = afs2["a"]
    out["ghostmap"] = np.abs(img0 - imge).astype(np.float32)
    tmp = f.with_name(f.stem + ".tmp.npz")
    np.savez_compressed(tmp, **out)
    tmp.replace(f)
    return out


def run_extras(workers, use_cache):
    allj = [(t, sl) for t in TAGS for sl in range(c.protocol(t)["n_slices"])]
    jobs = [(t, sl, use_cache) for t, sl in allj]
    print(f"extras stage: {len(jobs)} slices with {workers} workers", flush=True)
    with ProcessPoolExecutor(max_workers=min(workers, len(jobs))) as ex:
        res = list(ex.map(extras_task, jobs))
    return {(t, sl): r for (t, sl), r in zip(allj, res)}


# ------------------------------------------------------------------------------------------------ analysis
def slice_ghost_row(gr, ex):
    """flat scalar dict from one cached ghost result (+ extras)."""
    r = {}
    for key in ("before", "before_naive", "echo", "echo_pass1", "shot", "random16", "echo_const", "nav", "nav_neg",
                "before_sup0", "before_sup2", "echo_sup2"):
        r[f"gef_{key}"] = float(gr[f"m_{key}_gef"])
        r[f"ratio_{key}"] = float(gr[f"m_{key}_ratio"])
    for n in (2, 3, 4, 8):
        r[f"gef_nav_first{n}"] = float(ex[f"m_navfirst{n}_gef"])
    r["gef_echo_then_shot"] = float(ex["m_echoshot_gef"])
    r.update(sigma=float(gr["m_before_sigma"]), snr_support_before=float(gr["m_before_snr"]),
             snr_support_echo=float(gr["m_echo_snr"]), n_support=int(gr["m_before_n_support"]),
             n_ghost=int(gr["m_before_n_ghost"]), support_area_naive=int(gr["sup_naive_area"]),
             support_area_prov=int(gr["area0"]), support_area_final=int(gr["area1"]),
             support_iou_prov_final=float(gr["iou_01"]), support_iou_final_next=float(gr["iou_12"]))
    r["af_a_deg"] = wrap180(np.degrees(gr["a_echo"]))
    r["af_b_rad"] = np.asarray(gr["b_echo"])
    r["af_a_shot_deg"] = wrap180(np.degrees(gr["a_shot"]))
    r["af_a_const_deg"] = wrap180(np.degrees(gr["a_echoc"]))
    r["af_a_pass1_deg"] = wrap180(np.degrees(gr["a_echo_pass1"]))
    r["echo_energy_frac"] = np.asarray(gr["echo_energy"]) / np.sum(gr["echo_energy"])
    return r


def agreement(a_deg, ip_deg, energy_frac):
    """Navigator ip_e vs image echo-autofocus a_e. Both are referenced to echo 1 (zero there by construction), so no
    constant is fitted and echo 1 is excluded from the summaries. Image energy is concentrated in the first echoes of
    the centric train (echo 1 ~85-95 %), so the autofocus phase of late echoes is essentially unconstrained."""
    a, ip, w = np.asarray(a_deg, float), np.asarray(ip_deg, float), np.asarray(energy_frac, float)
    d = wrap180(a - ip)
    return dict(d_deg=d, d_echo2=float(d[1]), d_echo3=float(d[2]), d_echo4=float(d[3]),
                rms_echo2_4=float(np.sqrt(np.mean(d[1:4] ** 2))), rms_echo2_16=float(np.sqrt(np.mean(d[1:] ** 2))),
                rms_echo5_16=float(np.sqrt(np.mean(d[4:] ** 2))),
                rms_w_echo2_16=float(np.sqrt(np.sum(w[1:] * d[1:] ** 2) / np.sum(w[1:]))),
                energy_echo1=float(w[0]), energy_echo2=float(w[1]), energy_echo3=float(w[2]), energy_echo4=float(w[3]),
                energy_echo5_16=float(np.sum(w[4:])))


def agreement_summary(nav, ghost_rows):
    """Across slices, per echo: circular correlation, rms and median |difference| between autofocus and navigator."""
    keys = sorted(ghost_rows, key=lambda k: (TAGS.index(k[0]), k[2]))
    groups = dict(offcentre=[k for k in keys if abs(nav[k]["z_mm"]) >= 1.5], centre=[k for k in keys if abs(nav[k]["z_mm"]) < 0.05])
    out = {}
    for name, ks in groups.items():
        rows = []
        for e in range(1, 16):
            a = np.array([ghost_rows[k]["af_a_deg"][e] for k in ks])
            ip = np.array([nav[k]["ip_deg"][e] for k in ks])
            d = wrap180(a - ip)
            rows.append(dict(echo=e + 1, circ_corr=circ_corr(a, ip), rms_diff=float(np.sqrt(np.mean(d ** 2))),
                             median_abs_diff=float(np.median(np.abs(d))), mean_signed_diff=circ_mean_deg(d),
                             nav_ip_rms=float(np.sqrt(np.mean(ip ** 2))),
                             energy_frac_mean=float(np.mean([ghost_rows[k]["echo_energy_frac"][e] for k in ks]))))
        out[name] = dict(n=len(ks), per_echo=rows,
                         rms_diff_echo2_4_mean=float(np.mean([ghost_rows[k]["agreement"]["rms_echo2_4"] for k in ks])),
                         rms_w_echo2_16_mean=float(np.mean([ghost_rows[k]["agreement"]["rms_w_echo2_16"] for k in ks])),
                         rms_echo5_16_mean=float(np.mean([ghost_rows[k]["agreement"]["rms_echo5_16"] for k in ks])))
    return out


def _fit_window(ip_rad, win):
    """(s, h) of one echo window (near-zero-ramp branch); same fit_ramp as the in vivo analysis."""
    f = opc.fit_ramp(np.asarray(ip_rad)[WINDOWS[win]])
    return (f["s"], f["h"]) if abs(f["s"]) <= 90 else (f["alias_s"], f["alias_h"])


def phantom_points():
    """18 Oct phantom (T4, phase_on 0, b10, two repeats per z): s, h per window from the stored per-echo phases, on the
    near-zero-ramp branch (checked against oct18_phase.csv), plus the per-echo phases."""
    import pandas as pd
    J = json.loads(PHANTOM_JSON.read_text())
    rows = [r for r in J["rows"] if r["phase_on"] == 0 and r["b"] == 10.0 and r["n_echoes"] == 16]
    d = pd.read_csv(PHANTOM_CSV)
    d = d[(d.phase_on == 0) & (d.b == 10.0)]
    by_z = {}
    for r in rows:
        by_z.setdefault(float(r["z_mm"]), []).append(r)
    pts = {w: [] for w in WINDOWS}
    for z in sorted(by_z):
        for w in WINDOWS:
            hs, ss = [], []
            for r in by_z[z]:
                s_, h_ = _fit_window(np.radians(r["ip_deg"]), w)
                ss.append(s_)
                hs.append(h_)
            g16 = d[(d.z_mm == z) & (d.n_echoes == 16)]
            pts[w].append(dict(z_mm=z, h=float(np.mean(hs)), s=float(np.mean(ss)), n=len(hs), h_values=[float(x) for x in hs],
                               ghost_to_water=float(g16.ghost.mean()), ghost_corr=float(g16.ghost_corr.mean()),
                               ip_deg=[r["ip_deg"] for r in by_z[z]]))
    # consistency with the CSV (all16 and first8): must agree to < 0.3 deg
    for n_e, w in ((16, "all16"), (8, "first8")):
        for q in pts[w]:
            sub = d[(d.z_mm == q["z_mm"]) & (d.n_echoes == n_e)]
            hc = [r.canonical_alternation if abs(r.canonical_ramp) <= 90 else r.alias_alternation for _, r in sub.iterrows()]
            assert abs(np.mean(hc) - q["h"]) < 0.3, (w, q["z_mm"], np.mean(hc), q["h"])
    return pts


PHANTOM_HZ_PER_MM = 0.71 * 3000 / 1.0          # 1-mm slices, rfnum 1 (3 kHz): 2130 Hz/mm
INVIVO_HZ_PER_MM = 0.71 * 3000 / 1.5           # 1.5-mm slices: 1420 Hz/mm


def scaling_analysis(nav, phantom):
    """h and s versus z (mm) and offset frequency for b0, all repeats; phantom for comparison."""
    out = {}
    b0 = [r for r in nav.values() if r["volume"] == 0]
    subsets = {"all_repeats": b0, "rx30": [r for r in b0 if r["rx_gain"] == 30], "rx180": [r for r in b0 if r["rx_gain"] == 180],
               "geometry_A_test0_test0c": [r for r in b0 if FAMILY[r["tag"]] == "A"],
               "geometry_B_test0d_e_f": [r for r in b0 if FAMILY[r["tag"]] == "B"]}
    for w in WINDOWS:
        out[w] = {}
        for name, rs in subsets.items():
            z = np.array([r["z_mm"] for r in rs])
            fk = np.array([r["f_khz"] for r in rs])
            hh = np.array([r[f"h_{w}"] for r in rs])
            ss = np.array([r[f"s_{w}"] for r in rs])
            out[w][name] = dict(h_vs_z=linfit(z, hh), h_vs_z_origin=linfit(z, hh, True), h_vs_fkhz=linfit(fk, hh),
                                h_vs_fkhz_origin=linfit(fk, hh, True), s_vs_z=linfit(z, ss), s_mean=float(ss.mean()),
                                s_sd=float(ss.std(ddof=1)), s_abs_max=float(np.max(np.abs(ss))))
        zs = sorted({round(r["z_mm"]) for r in b0})
        out[w]["per_z"] = []
        for zk in zs:
            rs = [r for r in b0 if round(r["z_mm"]) == zk]
            hv = [r[f"h_{w}"] for r in rs]
            sv = [r[f"s_{w}"] for r in rs]
            out[w]["per_z"].append(dict(z_mm=zk, f_khz=float(np.mean([r["f_khz"] for r in rs])), n=len(rs), tags=[r["tag"] for r in rs],
                                        h_values=hv, h_mean=float(np.mean(hv)),
                                        h_sd=float(np.std(hv, ddof=1)) if len(hv) > 1 else None,
                                        s_values=sv, s_mean=float(np.mean(sv)),
                                        s_sd=float(np.std(sv, ddof=1)) if len(sv) > 1 else None,
                                        rms_values=[r[f"rms_{w}"] for r in rs]))
    out["phantom"] = {}
    for name in WINDOWS:
        pts = phantom[name]
        z = np.array([q["z_mm"] for q in pts])
        h = np.array([q["h"] for q in pts])
        fk = z * PHANTOM_HZ_PER_MM / 1000.0
        out["phantom"][name] = dict(h_vs_z=linfit(z, h), h_vs_fkhz=linfit(fk, h), h_vs_fkhz_origin=linfit(fk, h, True),
                                    points=[{k_: v for k_, v in q.items() if k_ != "ip_deg"} for q in pts],
                                    hz_per_mm=PHANTOM_HZ_PER_MM)
    out["invivo_vs_phantom_prediction"] = {}
    for w in ("all16", "first8"):
        law = out["phantom"][w]["h_vs_fkhz"]
        rows = []
        for r in b0:
            pred = law["intercept"] + law["slope"] * r["f_khz"]
            rows.append(dict(tag=r["tag"], z_mm=r["z_mm"], f_khz=r["f_khz"], h_obs=r[f"h_{w}"], h_pred_phantom_f=float(pred)))
        nz = [q for q in rows if abs(q["z_mm"]) > 0.5]
        obs = np.array([q["h_obs"] for q in nz])
        pred = np.array([q["h_pred_phantom_f"] for q in nz])
        ratio = lambda sgn: float(np.mean([q["h_obs"] for q in nz if np.sign(q["z_mm"]) == sgn]) /
                                  np.mean([q["h_pred_phantom_f"] for q in nz if np.sign(q["z_mm"]) == sgn]))
        out["invivo_vs_phantom_prediction"][w] = dict(rows=rows, slope_obs_on_pred=linfit(pred, obs, True),
                                                      mean_ratio_by_sign=dict(plus=ratio(1), minus=ratio(-1)))
    return out


def _fit_k(z, ip_deg, kgrid=np.arange(-150.0, 150.0001, 0.05)):
    res = wrap180(np.asarray(ip_deg)[None, :] - kgrid[:, None] * np.asarray(z)[None, :])
    cost = np.sqrt(np.mean(res ** 2, axis=1))
    j = int(np.argmin(cost))
    return float(kgrid[j]), float(cost[j])


def early_echo_law(nav, phantom):
    """Phase of echoes 2..4 relative to echo 1 as a function of slice position: wrapped linear law ip_e = k z through the
    origin (grid search), in vivo (all b0) and phantom (b10, phase off), also per kHz of offset frequency and as a time
    delay tau = k / (360 f_per_mm)."""
    b0 = [r for r in nav.values() if r["volume"] == 0]
    z = np.array([r["z_mm"] for r in b0])
    zp = np.array([q["z_mm"] for q in phantom["all16"] for _ in q["ip_deg"]])
    out = {}
    for e in (2, 3, 4):
        ip = np.array([r["ip_deg"][e - 1] for r in b0])
        k, rms = _fit_k(z, ip)
        ipp = np.array([ipd[e - 1] for q in phantom["all16"] for ipd in q["ip_deg"]])
        kp, rmsp = _fit_k(zp, ipp)
        out[f"echo{e}"] = dict(
            invivo=dict(k_deg_per_mm=k, k_deg_per_khz=k / (INVIVO_HZ_PER_MM / 1000), rms_deg=rms,
                        tau_us=k / (360.0 * INVIVO_HZ_PER_MM) * 1e6),
            phantom=dict(k_deg_per_mm=kp, k_deg_per_khz=kp / (PHANTOM_HZ_PER_MM / 1000), rms_deg=rmsp,
                         tau_us=kp / (360.0 * PHANTOM_HZ_PER_MM) * 1e6),
            invivo_per_z=[dict(z_mm=zk, ip_deg=[float(r["ip_deg"][e - 1]) for r in b0 if round(r["z_mm"]) == zk])
                          for zk in sorted({round(r["z_mm"]) for r in b0})],
            phantom_per_z=[dict(z_mm=q["z_mm"], ip_deg=[float(ipd[e - 1]) for ipd in q["ip_deg"]]) for q in phantom["all16"]])
    return out


def predictors(nav, ghost_rows):
    """Which navigator summary tracks the uncorrected GEF across the 25 b0 slices?"""
    from scipy import stats
    keys = sorted(ghost_rows, key=lambda k: (TAGS.index(k[0]), k[2]))
    gef = np.array([ghost_rows[k]["gef_before"] for k in keys])
    cand = {}
    cand["abs_h_all16"] = [abs(nav[k]["h_all16"]) for k in keys]
    cand["abs_h_first8"] = [abs(nav[k]["h_first8"]) for k in keys]
    cand["abs_h_last8"] = [abs(nav[k]["h_last8"]) for k in keys]
    cand["rms_all16"] = [nav[k]["rms_all16"] for k in keys]
    cand["abs_s_all16"] = [abs(nav[k]["s_all16"]) for k in keys]
    cand["abs_ip_echo2"] = [abs(float(wrap180(nav[k]["ip_deg"][1]))) for k in keys]
    inc = []
    for k in keys:
        w = ghost_rows[k]["echo_energy_frac"]
        inc.append(1.0 - abs(np.sum(w * np.exp(1j * np.radians(nav[k]["ip_deg"])))) ** 2)
    cand["energy_weighted_incoherence"] = inc
    out = {}
    for name, v in cand.items():
        v = np.array(v, float)
        out[name] = dict(pearson=float(stats.pearsonr(v, gef)[0]), spearman=float(stats.spearmanr(v, gef)[0]))
    return out


def per_z_summary(nav, ghost_rows):
    out = []
    keys = sorted(ghost_rows, key=lambda k: (TAGS.index(k[0]), k[2]))
    for zk in sorted({round(nav[k]["z_mm"]) for k in keys}):
        ks = [k for k in keys if round(nav[k]["z_mm"]) == zk]
        row = dict(z_mm=zk, n=len(ks), tags=[k[0] for k in ks])
        for name in ("s_all16", "h_all16", "rms_all16", "s_first8", "h_first8", "s_last8", "h_last8"):
            v = np.array([nav[k][name] for k in ks])
            row[name] = float(v.mean())
            row[name + "_sd"] = float(v.std(ddof=1)) if len(v) > 1 else None
        for name in ("gef_before", "gef_echo", "gef_shot", "gef_random16", "gef_echo_const", "gef_nav", "gef_nav_first2",
                     "gef_nav_first3", "gef_echo_then_shot", "ratio_before", "ratio_echo"):
            v = np.array([ghost_rows[k][name] for k in ks])
            row[name] = float(v.mean())
            row[name + "_sd"] = float(v.std(ddof=1)) if len(v) > 1 else None
        out.append(row)
    return out


def symmetry_analysis(nav, ghost_rows):
    """Even/odd parts of h (and GEF) about z = 0, per repeat and |z| pair."""
    out = []
    for tag in TAGS:
        p = c.protocol(tag)
        zs = [float(z) for z in p["slice_offsets_mm"]]
        for i, zi in enumerate(zs):
            if zi <= 0.05:
                continue
            j = int(np.argmin(np.abs(np.array(zs) + zi)))
            r_p, r_m = nav[(tag, 0, i)], nav[(tag, 0, j)]
            row = dict(tag=tag, absz=round(zi, 2), rx_gain=r_p["rx_gain"])
            for w in WINDOWS:
                hp, hm = r_p[f"h_{w}"], r_m[f"h_{w}"]
                row[f"h_plus_{w}"], row[f"h_minus_{w}"] = hp, hm
                row[f"h_odd_{w}"], row[f"h_even_{w}"] = (hp - hm) / 2.0, (hp + hm) / 2.0
            row["ip2_plus"], row["ip2_minus"] = float(r_p["ip_deg"][1]), float(r_m["ip_deg"][1])
            gp, gm = ghost_rows[(tag, 0, i)], ghost_rows[(tag, 0, j)]
            for key in ("gef_before", "gef_echo", "gef_shot", "gef_echo_then_shot"):
                row[f"{key}_plus"], row[f"{key}_minus"] = gp[key], gm[key]
            out.append(row)
    return out


def pair_corr(img_a, img_b, region):
    a, b = img_a[region].astype(float), img_b[region].astype(float)
    return float(np.corrcoef(a, b)[0, 1])


def repeatability(nav, gres, ghost_rows, extras):
    out = dict(groups=[], pair_types={})
    keys = sorted({round(c.protocol(t)["slice_offsets_mm"][sl]) for t in TAGS for sl in range(5)})
    allpairs = []
    for zk in keys:
        members = []
        for t in TAGS:
            for sl, z in enumerate(c.protocol(t)["slice_offsets_mm"]):
                if round(z) == zk:
                    members.append((t, sl))
        if len(members) < 2:
            continue
        sup_union = np.zeros_like(gres[members[0]]["sup1"], bool)
        for m in members:
            sup_union |= gres[m]["sup1"]
        gh = g.regions(sup_union)[1]
        grp = dict(z_key_mm=zk, members=[f"{t}:{sl}" for t, sl in members], n_ghost_px=int(gh.sum()), pairs=[])
        for ia in range(len(members)):
            for ib in range(ia + 1, len(members)):
                (ta, sa), (tb, sb) = members[ia], members[ib]
                pr = dict(a=ta, b=tb, rx_pair=f"{c.protocol(ta)['rx_gain']}/{c.protocol(tb)['rx_gain']}",
                          r_ghost_before=pair_corr(gres[(ta, sa)]["mag_before"], gres[(tb, sb)]["mag_before"], gh),
                          r_ghost_echo=pair_corr(gres[(ta, sa)]["mag_echo"], gres[(tb, sb)]["mag_echo"], gh),
                          r_ghostmap=pair_corr(extras[(ta, sa)]["ghostmap"], extras[(tb, sb)]["ghostmap"], gh))
                # mismatched-slice control: slice sa of repeat a against every other slice of repeat b (same geometry)
                ctrl = {"before": [], "echo": [], "ghostmap": []}
                if FAMILY[ta] == FAMILY[tb]:
                    for sj in range(c.protocol(tb)["n_slices"]):
                        if sj == sb:
                            continue
                        ghm = g.regions(gres[(ta, sa)]["sup1"] | gres[(tb, sj)]["sup1"])[1]
                        ctrl["before"].append(pair_corr(gres[(ta, sa)]["mag_before"], gres[(tb, sj)]["mag_before"], ghm))
                        ctrl["echo"].append(pair_corr(gres[(ta, sa)]["mag_echo"], gres[(tb, sj)]["mag_echo"], ghm))
                        ctrl["ghostmap"].append(pair_corr(extras[(ta, sa)]["ghostmap"], extras[(tb, sj)]["ghostmap"], ghm))
                for kk in ctrl:
                    pr[f"r_mismatch_{kk}_mean"] = float(np.mean(ctrl[kk])) if ctrl[kk] else None
                aa, ab = ghost_rows[(ta, 0, sa)]["af_a_deg"], ghost_rows[(tb, 0, sb)]["af_a_deg"]
                ia_, ib_ = nav[(ta, 0, sa)]["ip_deg"], nav[(tb, 0, sb)]["ip_deg"]
                pr["af_echo2_diff"] = float(wrap180(aa[1] - ab[1]))
                pr["nav_echo2_diff"] = float(wrap180(ia_[1] - ib_[1]))
                pr["nav_phase_rms_diff"] = circ_stats(ia_, ib_)["rms_direct"]
                pr["nav_phase_rms_diff_first8"] = circ_stats(ia_, ib_, sel=np.arange(8))["rms_direct"]
                pr["nav_phase_circ_corr"] = circ_corr(ia_, ib_)
                grp["pairs"].append(pr)
                allpairs.append((zk, pr))
        grp["gef"] = {}
        for key in ("gef_before", "gef_echo", "gef_shot", "gef_random16", "gef_nav", "gef_echo_then_shot"):
            v = np.array([ghost_rows[(t, 0, sl)][key] for t, sl in members])
            grp["gef"][key] = dict(values=v.tolist(), mean=float(v.mean()), sd=float(v.std(ddof=1)), min=float(v.min()),
                                   max=float(v.max()), rel_sd=float(v.std(ddof=1) / v.mean()) if v.mean() else None)
        out["groups"].append(grp)

    def summ(sel, name):
        v = [p for z, p in sel]
        if not v:
            return
        mm = lambda key: (float(np.mean([p[key] for p in v if p[key] is not None])) if any(p[key] is not None for p in v) else None)
        out["pair_types"][name] = dict(
            n=len(v), r_ghost_before_mean=float(np.mean([p["r_ghost_before"] for p in v])),
            r_ghost_before_min=float(np.min([p["r_ghost_before"] for p in v])),
            r_ghost_echo_mean=float(np.mean([p["r_ghost_echo"] for p in v])),
            r_ghostmap_mean=float(np.mean([p["r_ghostmap"] for p in v])),
            r_ghostmap_min=float(np.min([p["r_ghostmap"] for p in v])),
            r_mismatch_before_mean=mm("r_mismatch_before_mean"), r_mismatch_echo_mean=mm("r_mismatch_echo_mean"),
            r_mismatch_ghostmap_mean=mm("r_mismatch_ghostmap_mean"),
            nav_phase_rms_diff_mean=float(np.mean([p["nav_phase_rms_diff"] for p in v])),
            nav_phase_rms_diff_first8_mean=float(np.mean([p["nav_phase_rms_diff_first8"] for p in v])),
            nav_echo2_absdiff_mean=float(np.mean([abs(p["nav_echo2_diff"]) for p in v])),
            af_echo2_absdiff_mean=float(np.mean([abs(p["af_echo2_diff"]) for p in v])))
    summ([(z, p) for z, p in allpairs if z != 0], "offcentre_all_pairs")
    summ([(z, p) for z, p in allpairs if z == 0], "centre_all_pairs")
    summ([(z, p) for z, p in allpairs if z != 0 and p["rx_pair"] == "30/30"], "offcentre_rx30_rx30")
    summ([(z, p) for z, p in allpairs if z != 0 and p["rx_pair"] in ("30/180", "180/30")], "offcentre_rx30_rx180")
    summ([(z, p) for z, p in allpairs if z != 0 and abs(z) >= 5], "offcentre_outer_5_6mm")
    summ([(z, p) for z, p in allpairs if z != 0 and abs(z) < 5], "offcentre_inner_2_3mm")
    return out


# ------------------------------------------------------------------------------------------------ figure
def make_figure(nav, gres, ghost_rows, scaling, phantom, early, tag=FIG_TAG):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec
    from matplotlib.lines import Line2D

    plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "legend.fontsize": 7})
    p = c.protocol(tag)
    zs = [float(z) for z in p["slice_offsets_mm"]]
    order = sorted(range(5), key=lambda i: -zs[i])               # +z at the top, -z at the bottom
    fig = plt.figure(figsize=(17.5, 17))
    outer = GridSpec(1, 2, figure=fig, width_ratios=[3.0, 1.35], wspace=0.15, left=0.025, right=0.985, top=0.955,
                     bottom=0.05)
    left = GridSpecFromSubplotSpec(5, 3, subplot_spec=outer[0], wspace=0.06, hspace=0.16, width_ratios=[1, 1, 1.25])
    right = GridSpecFromSubplotSpec(5, 1, subplot_spec=outer[1], hspace=0.50)
    for row, i in enumerate(order):
        gr, nv, gm = gres[(tag, i)], nav[(tag, 0, i)], ghost_rows[(tag, 0, i)]
        vmax = 0.55 * np.percentile(gr["mag_before"][gr["sup1"]], 98)
        for col, (key, ttl) in enumerate((("mag_before", "uncorrected"), ("mag_echo", "echo-corrected (autofocus, 16 groups)"))):
            ax = fig.add_subplot(left[row, col])
            ax.imshow(gr[key], cmap="gray", vmin=0, vmax=vmax, interpolation="nearest")
            ax.contour(gr["sup1"], [0.5], colors="#ff7f0e", linewidths=0.6)
            gef = gm["gef_before"] if key == "mag_before" else gm["gef_echo"]
            ax.text(0.03, 0.04, f"GEF {gef * 100:.1f}%", transform=ax.transAxes, color="w", fontsize=8, fontweight="bold",
                    bbox=dict(facecolor="k", alpha=0.55, pad=1.5, lw=0))
            ax.set_xticks([])
            ax.set_yticks([])
            if row == 0:
                ax.set_title(f"b0 {ttl}")
            if col == 0:
                ax.set_ylabel(f"z = {zs[i]:+.0f} mm", fontsize=10, fontweight="bold")
        ax = fig.add_subplot(left[row, 2])
        e = np.arange(1, 17)
        ax.axhline(0, color="0.8", lw=0.6)
        ax.plot(e, nv["fit_curve_deg"], "-", color="#d62728", lw=1.0, zorder=2)
        ax.plot(e, nv["ip_deg"], "o", ms=4, color="#1f77b4", zorder=3)
        ax.plot(e[:4], wrap180(gm["af_a_deg"])[:4], "s", mfc="none", ms=5.5, color="#2ca02c", mew=1.3, zorder=4)
        ax.plot(e[4:], wrap180(gm["af_a_deg"])[4:], ".", ms=3.5, color="#2ca02c", alpha=0.35, zorder=1)
        ax.set_ylim(-190, 300)
        ax.set_yticks([-180, -90, 0, 90, 180])
        ax.set_xlim(0.3, 16.7)
        ax.yaxis.tick_right()
        ax.grid(alpha=0.25, lw=0.4)
        ag = gm["agreement"]
        ax.text(0.02, 0.97, f"all16 fit: s={nv['s_all16']:+.1f}°/echo, h={nv['h_all16']:+.1f}°, rms {nv['rms_all16']:.0f}°\n"
                f"echo 2: nav {wrap180(nv['ip_deg'][1]):+.0f}° / image {gm['af_a_deg'][1]:+.0f}°;  "
                f"echo 3: {wrap180(nv['ip_deg'][2]):+.0f}° / {gm['af_a_deg'][2]:+.0f}°\n"
                f"GEF nav-corrected {gm['gef_nav'] * 100:.1f}%", transform=ax.transAxes, va="top", fontsize=6.4,
                bbox=dict(facecolor="w", alpha=0.88, pad=1.5, lw=0), zorder=5)
        if row == 0:
            ax.set_title("navigator phase vs echo (deg)")
        if row == 4:
            ax.set_xlabel("echo")
        else:
            ax.set_xticklabels([])
    colors = {"test0": "#1f77b4", "test0c": "#17becf", "test0d": "#d62728", "test0e": "#ff7f0e", "test0f": "#9467bd"}
    markers = {"test0": "o", "test0c": "s", "test0d": "o", "test0e": "s", "test0f": "^"}
    b0 = [r for r in nav.values() if r["volume"] == 0]
    ph16, ph8 = phantom["all16"], phantom["first8"]
    axh, axf, axs, axe, axg = (fig.add_subplot(right[i]) for i in range(5))
    pz = np.array([q["z_mm"] for q in ph16])
    pf = pz * PHANTOM_HZ_PER_MM / 1000
    for t in TAGS:
        rs = sorted([r for r in b0 if r["tag"] == t], key=lambda r: r["z_mm"])
        z = [r["z_mm"] for r in rs]
        fk = [r["f_khz"] for r in rs]
        kw = dict(color=colors[t], marker=markers[t], ls="none", ms=4.5, mfc=colors[t] if t != "test0f" else "none")
        axh.plot(z, [r["h_all16"] for r in rs], **kw)
        axf.plot(fk, [r["h_all16"] for r in rs], **kw)
        axs.plot(z, [r["s_all16"] for r in rs], **kw)
        axe.plot(fk, [wrap180(r["ip_deg"][1]) for r in rs], **kw)
        gz = [ghost_rows[(t, 0, r["slice"])] for r in rs]
        axg.plot(z, [q["gef_before"] * 100 for q in gz], marker=markers[t], color=colors[t], ls="none", ms=4.5, mfc=kw["mfc"])
        axg.plot(z, [q["gef_echo"] * 100 for q in gz], marker=markers[t], color="0.35", ls="none", ms=3.2, mfc="none", alpha=0.8)
    axh.plot(pz, [q["h"] for q in ph16], "kD-", ms=4.5, lw=0.8, label="phantom 18 Oct (1 mm), all 16 echoes")
    axh.plot(pz, [q["h"] for q in ph8], "D--", color="0.45", ms=3.5, lw=0.7, mfc="none", label="phantom, first 8 echoes")
    axf.plot(pf, [q["h"] for q in ph16], "kD-", ms=4.5, lw=0.8)
    axf.plot(pf, [q["h"] for q in ph8], "D--", color="0.45", ms=3.5, lw=0.7, mfc="none")
    pz8 = scaling["first8"]["per_z"]
    axh.plot([q["z_mm"] for q in pz8], [q["h_mean"] for q in pz8], "v--", color="#d62728", ms=4.5, lw=0.7, mfc="none",
             label="in vivo, first 8 echoes (mean of repeats)")
    axf.plot([q["f_khz"] for q in pz8], [q["h_mean"] for q in pz8], "v--", color="#d62728", ms=4.5, lw=0.7, mfc="none")
    axs.plot(pz, [q["s"] for q in ph16], "kD-", ms=4.5, lw=0.8)
    sc = scaling["all16"]["all_repeats"]
    zz = np.linspace(-6.5, 6.5, 2)
    axh.plot(zz, sc["h_vs_z"]["intercept"] + sc["h_vs_z"]["slope"] * zz, color="#d62728", lw=1,
             label=f"in vivo all16 linear fit: {sc['h_vs_z']['slope']:.2f}°/mm (phantom {scaling['phantom']['all16']['h_vs_z']['slope']:.1f})")
    fz = np.linspace(-9.2, 9.2, 2)
    axf.plot(fz, sc["h_vs_fkhz"]["intercept"] + sc["h_vs_fkhz"]["slope"] * fz, color="#d62728", lw=1,
             label=f"in vivo all16 fit {sc['h_vs_fkhz']['slope']:.2f}°/kHz")
    ph = scaling["phantom"]["all16"]["h_vs_fkhz"]
    axf.plot(fz, ph["intercept"] + ph["slope"] * fz, "k:", lw=1, label=f"phantom all16 fit {ph['slope']:.2f}°/kHz")
    # echo-2 phase panel: phantom points and the wrapped in vivo law
    for q in ph16:
        for ipd in q["ip_deg"]:
            axe.plot(q["z_mm"] * PHANTOM_HZ_PER_MM / 1000, wrap180(ipd[1]), "kD", ms=4.5)
    kf = early["echo2"]["invivo"]["k_deg_per_khz"]
    fgrid = np.linspace(-9.2, 9.2, 600)
    yl = wrap180(kf * fgrid)
    yl[np.r_[False, np.abs(np.diff(yl)) > 180]] = np.nan
    axe.plot(fgrid, yl, color="#d62728", lw=1, label=f"in vivo law {kf:.1f}°/kHz (rms {early['echo2']['invivo']['rms_deg']:.0f}°)")
    kp = early["echo2"]["phantom"]["k_deg_per_khz"]
    yp = wrap180(kp * fgrid)
    yp[np.r_[False, np.abs(np.diff(yp)) > 180]] = np.nan
    axe.plot(fgrid, yp, "k:", lw=1, label=f"phantom law {kp:.1f}°/kHz (rms {early['echo2']['phantom']['rms_deg']:.0f}°)")
    for ax, ttl, yl_ in ((axh, "alternation h vs slice position (b0, all repeats)", "h (deg)"),
                         (axf, "alternation h vs slice-offset frequency", "h (deg)"),
                         (axs, "ramp s vs slice position", "s (deg/echo)"),
                         (axe, "phase of echo 2 vs echo 1 (navigator) vs offset frequency", "echo-2 phase (deg)")):
        ax.axhline(0, color="0.75", lw=0.6)
        ax.axvline(0, color="0.75", lw=0.6)
        ax.set_title(ttl)
        ax.set_ylabel(yl_)
        ax.grid(alpha=0.25, lw=0.4)
    axh.set_xlabel("slice z (mm)")
    axf.set_xlabel("offset frequency f = z * 0.71 RF-BW / thickness (kHz)")
    axs.set_xlabel("slice z (mm)")
    axe.set_xlabel("offset frequency f (kHz)")
    axe.set_ylim(-190, 190)
    axe.set_yticks([-180, -90, 0, 90, 180])
    axh.legend(fontsize=6.2, loc="upper left")
    axf.legend(fontsize=6.2, loc="upper left")
    axe.legend(fontsize=6.2, loc="lower center")
    axs.set_ylim(-4, 4)
    axs.text(0.02, 0.06, "black diamonds: phantom; in vivo and phantom both near zero ramp (|s| < 1°/echo)",
             transform=axs.transAxes, fontsize=6.3)
    axg.set_title("ghost energy fraction at b0: uncorrected (colour), echo-corrected (grey)")
    axg.set_ylabel("GEF (%)")
    axg.set_xlabel("slice z (mm)")
    axg.grid(alpha=0.25, lw=0.4)
    axg.set_ylim(bottom=0)
    leg = [Line2D([], [], color=colors[t], marker=markers[t], ls="none", ms=5, mfc=colors[t] if t != "test0f" else "none",
                  label=f"{t}{' (RX 180)' if t == 'test0f' else ' (RX 30)'}") for t in TAGS]
    leg.append(Line2D([], [], color="0.35", marker="o", ls="none", ms=4, mfc="none", label="echo-corrected"))
    axg.legend(handles=leg, fontsize=6.3, ncol=2, loc="upper center")
    nav_leg = [Line2D([], [], color="#1f77b4", marker="o", ls="none", ms=4.5, label="navigator $ip_e$ (phase vs echo 1)"),
               Line2D([], [], color="#d62728", lw=1.2, label="fit a + s(e-1) + h(-1)$^e$, all 16 echoes"),
               Line2D([], [], color="#2ca02c", marker="s", mfc="none", ls="none", ms=5, label="image echo-autofocus $a_e$")]
    nav_leg[2] = Line2D([], [], color="#2ca02c", marker="s", mfc="none", ls="none", ms=5,
                        label="image echo-autofocus $a_e$ (squares: echoes 1-4, >95% of the k-space energy; "
                              "dots: echoes 5-16, not determined by the image)")
    fig.legend(handles=nav_leg, loc="lower left", bbox_to_anchor=(0.27, 0.006), ncol=3, fontsize=7.2, frameon=False)
    fig.suptitle(f"In-vivo rat brain, v1.84 FSE-DWI b0 (ETL16 centric, 128 PE, 1.5 mm slices): navigator phase and PE ghosting "
                 f"vs slice position.  Left: {tag}.  Right: b0 of all five repeats, phantom (18 Oct) overlaid.",
                 fontsize=10, y=0.985)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIG, dpi=130, bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8, help="processes for the autofocus stages")
    ap.add_argument("--no-cache", action="store_true", help="recompute the cached ghost results")
    ap.add_argument("--stage", choices=["all", "ghost", "validate"], default="all")
    args = ap.parse_args(argv)

    gres = run_ghost(args.workers, not args.no_cache)
    if args.stage == "ghost":
        return 0
    validation = run_validation(args.workers, not args.no_cache)
    if args.stage == "validate":
        return 0
    extras = run_extras(args.workers, not args.no_cache)
    nav = collect_nav()
    phantom = phantom_points()

    ghost_rows = {}
    for (tag, sl), gr in gres.items():
        r = slice_ghost_row(gr, extras[(tag, sl)])
        r["agreement"] = agreement(r["af_a_deg"], nav[(tag, 0, sl)]["ip_deg"], r["echo_energy_frac"])
        ghost_rows[(tag, 0, sl)] = r

    scaling = scaling_analysis(nav, phantom)
    early = early_echo_law(nav, phantom)
    symmetry = symmetry_analysis(nav, ghost_rows)
    rep = repeatability(nav, gres, ghost_rows, extras)
    agsum = agreement_summary(nav, ghost_rows)
    pred = predictors(nav, ghost_rows)
    pzs = per_z_summary(nav, ghost_rows)

    import pandas as pd
    flat, full = [], []
    for key in sorted(nav, key=lambda k: (TAGS.index(k[0]), k[1], k[2])):
        r = dict(nav[key])
        row = {k: v for k, v in r.items() if not isinstance(v, np.ndarray)}
        row["ip_deg"] = " ".join(f"{x:.1f}" for x in r["ip_deg"])
        row["amp_rel"] = " ".join(f"{x:.4f}" for x in r["amp_rel"])
        row["fit_curve_deg"] = " ".join(f"{x:.1f}" for x in r["fit_curve_deg"])
        full_row = dict(r)
        if key in ghost_rows:
            gr = ghost_rows[key]
            ag = gr["agreement"]
            for k_, v in gr.items():
                if k_ == "agreement" or isinstance(v, np.ndarray):
                    continue
                row[k_] = v
            row["af_a_deg"] = " ".join(f"{x:.1f}" for x in gr["af_a_deg"])
            row["af_b_rad"] = " ".join(f"{x:.3f}" for x in gr["af_b_rad"])
            row["echo_energy_frac"] = " ".join(f"{x:.4f}" for x in gr["echo_energy_frac"])
            for k_, v in ag.items():
                if k_ != "d_deg":
                    row[f"agree_{k_}"] = v
            full_row.update(ghost=gr)
        flat.append(row)
        full.append(full_row)
    pd.DataFrame(flat).to_csv(OUT_CSV, index=False, float_format="%.5g")

    meta = dict(script="docs/data/oct20_offcentre.py", rev=REV, level_mult=LEVEL_MULT, tags=TAGS,
                windows={k: [v.start, v.stop] for k, v in WINDOWS.items()},
                hz_per_mm_invivo=INVIVO_HZ_PER_MM, hz_per_mm_phantom=PHANTOM_HZ_PER_MM,
                protocols={t: dict(rx_gain=c.protocol(t)["rx_gain"], z_mm=c.protocol(t)["slice_offsets_mm"],
                                   thickness_mm=c.protocol(t)["thickness_mm"], slice_interleave=c.protocol(t)["slice_interleave"],
                                   tr_ms=c.protocol(t)["tr_ms"], te_ms=c.protocol(t)["te_ms"], esp_ms=c.protocol(t)["esp_ms"],
                                   chess_on=c.protocol(t)["chess"]["on"])
                           for t in TAGS},
                autofocus="fast_autofocus (L-BFGS, analytic gradient, 3 starts); identical objective to oct20_ghost.autofocus, "
                          "validated against it on test0d (validation_vs_g_autofocus)",
                notes=["ip_e referenced to echo 1; autofocus a_e referenced to echo 1 (group 0); no constant fitted in the "
                       "navigator-vs-autofocus comparison",
                       "GEF before / echo / shot / random16 / nav are all evaluated on the final support derived from the "
                       "echo-corrected image"])
    OUT_JSON.write_text(json.dumps(jsonable(dict(
        meta=meta, per_z_summary=pzs, scaling=scaling, early_echo_law=early, agreement_summary=agsum, predictors_of_gef=pred,
        symmetry=symmetry, repeatability=rep, phantom={w: [{k_: v for k_, v in q.items() if k_ != "ip_deg"} for q in pts]
                                                       for w, pts in phantom.items()},
        validation_vs_g_autofocus=validation, slices=full)), indent=1))
    make_figure(nav, gres, ghost_rows, scaling, phantom, early)
    print(f"wrote {OUT_CSV}\nwrote {OUT_JSON}\nwrote {OUT_FIG}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
