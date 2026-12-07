"""Whole-brain ROI SNR, controlled comparisons and two-point ADC for the 2026-10-20 in-vivo rat-brain session.

Run from the repository root:   python docs/data/oct20_snr.py
(optional)  OCT20_SNR_CACHE=<dir>  caches the per-shot autofocus results between runs (development speed-up only).

Outputs
    docs/data/oct20_snr.csv                  one row per scan / acquired volume / image variant (see FIELDS)
    docs/data/oct20_snr.json                 methods string, parameters, validation, rows, ADC, comparisons, QC
    docs/data/oct20_brain_masks.npz          mask_<scan> (128 x 128 bool, 128 x 168 for EPI native), b0img_<scan>
    docs/figures/physical_scanner_2026-10-20/brain_roi_qc.png (+ _zoom.png, _b6000.png)

Estimator (identical to the Oct 12 in-vivo analysis, docs/physical_scanner_experiments_2026-10-12.md):
    sigma = sqrt(mean(I_bg^2) / 2)  over BOTH readout-side backgrounds (rows 4:124; FSE cols 2:14 and 115:127;
            EPI native 168-column grid cols 2:16 and 152:166)
    S     = sqrt(max(mean(I_ROI^2) - 2 sigma^2, 0));   SNR = S / sigma
Everything is read-only with respect to the MRDs and to the existing analysis modules.
"""
from __future__ import annotations

import csv
import json
import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy import optimize
from skimage.morphology import convex_hull_image, disk
from skimage.registration import phase_cross_correlation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import oct20_common as c  # noqa: E402
import oct20_ghost as g  # noqa: E402
import oct12_load as o12  # noqa: E402
from oct12_roi_analysis import shift_to as o12_shift_to, move as o12_move  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT_CSV = HERE / "oct20_snr.csv"
OUT_JSON = HERE / "oct20_snr.json"
OUT_NPZ = HERE / "oct20_brain_masks.npz"
FIG_DIR = ROOT / "docs/figures/physical_scanner_2026-10-20"
CACHE_DIR = Path(os.environ["OCT20_SNR_CACHE"]) if os.environ.get("OCT20_SNR_CACHE") else None

# ------------------------------------------------------------------------------------------- parameters
MASK_PARAMS = dict(smooth_sigma_px=1.0, core_frac=0.5, core_open_radius_px=2, low_frac=0.2, erode_px=1,
                   ref_percentile=99.5)
NOISE_ROWS = slice(4, 124)
FSE_NOISE_COLS = np.r_[2:14, 115:127]
FSE_NOISE_LEFT, FSE_NOISE_RIGHT = np.r_[2:14], np.r_[115:127]
EPI_NOISE_LEFT, EPI_NOISE_RIGHT = np.r_[2:16], np.r_[152:166]
HIGH_B = 4000.0                      # volumes with nominal b >= this also get the autofocus-corrected variant
RAYLEIGH_MEAN_OVER_STD = np.sqrt(np.pi / (4 - np.pi))   # 1.913
TAGS_MASKED = [t for t in c.TAGS if t != "test2"]


# ------------------------------------------------------------------------------------------- mask method
def _largest(m):
    lab, n = ndi.label(m)
    if n == 0:
        raise ValueError("empty mask")
    return lab == (1 + np.argmax(ndi.sum(m, lab, range(1, n + 1))))


def brain_mask(img, p=None, return_all=False):
    """Semi-automatic whole-brain ROI from a low-b magnitude image (rows = phase encode, dorsal at the top).

    1. sm = Gaussian(img, 1 px); ref = 99.5th percentile of sm.
    2. core = (sm >= 0.5 ref), binary opening with a radius-2 disk (cuts thin bridges to temporalis/scalp), largest
       component, holes filled. The core is the bright dorsal brain; muscle wings (0.2-0.4 ref) fall outside it.
    3. Lateral limits: the first/last column of the core. Dorsal limit per column: first core row of that column.
    4. Extension: pixels with sm >= 0.2 ref, inside the lateral limits and below the dorsal limit, joined to the core
       (this adds the dimmer ventral brain that the surface coil sees weakly).
    5. Convex hull of (core + extension) (closes the interhemispheric notch and dark ventricles), then 1-px erosion
       (4-connected cross, the Oct 12 convention).
    """
    p = dict(MASK_PARAMS) if p is None else p
    sm = ndi.gaussian_filter(np.asarray(img, float), p["smooth_sigma_px"])
    ref = np.percentile(sm, p["ref_percentile"])
    core = ndi.binary_opening(sm >= p["core_frac"] * ref, structure=disk(p["core_open_radius_px"]))
    core = ndi.binary_fill_holes(_largest(core))
    cols = np.flatnonzero(core.any(0))
    c0, c1 = int(cols.min()), int(cols.max())
    win = np.zeros(core.shape, bool)
    win[:, c0:c1 + 1] = True
    top = np.where(core.any(0), core.argmax(0), -1).astype(float)
    idx = np.flatnonzero(top >= 0)
    top = np.interp(np.arange(core.shape[1]), idx, top[idx])
    below = np.arange(core.shape[0])[:, None] >= np.floor(top)[None, :]
    cand = _largest(core | ((sm >= p["low_frac"] * ref) & win & below))
    hull = convex_hull_image(cand)
    m = ndi.binary_erosion(hull, iterations=p["erode_px"]) if p["erode_px"] else hull
    if return_all:
        return m, dict(core=core, hull=hull, ref=float(ref), c0=c0, c1=c1)
    return m


def dice(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    return float(2 * (a & b).sum() / (a.sum() + b.sum()))


# ------------------------------------------------------------------------------------------- estimators
def sigma_stats(I, left, right):
    bg_l, bg_r = I[NOISE_ROWS][:, left], I[NOISE_ROWS][:, right]
    bg = np.concatenate([bg_l.ravel(), bg_r.ravel()])
    return dict(sigma=float(np.sqrt(np.mean(bg ** 2) / 2)), sigma_left=float(np.sqrt(np.mean(bg_l ** 2) / 2)),
                sigma_right=float(np.sqrt(np.mean(bg_r ** 2) / 2)), bg_mean_over_std=float(bg.mean() / bg.std()),
                bg_pixels=int(bg.size))


def roi_stats(I, mask, sigma):
    v = I[mask].astype(float)
    m2 = float(np.mean(v ** 2))
    S = float(np.sqrt(max(m2 - 2 * sigma ** 2, 0.0)))
    return dict(S=S, snr=S / sigma, roi_mean_magnitude=float(v.mean()), roi_rms=float(np.sqrt(m2)),
                roi_mean_over_sigma=float(v.mean() / sigma), noise_power_fraction_in_roi=float(2 * sigma ** 2 / m2),
                mask_px=int(mask.sum()))


def measure(I, mask, left=FSE_NOISE_LEFT, right=FSE_NOISE_RIGHT, sigma_from=None):
    """sigma from `sigma_from` (default: I itself) background, S from `I` inside `mask`."""
    ss = sigma_stats(I if sigma_from is None else sigma_from, left, right)
    return {**ss, **roi_stats(I, mask, ss["sigma"])}


def direction_label(vec, b):
    return o12.direction_label(np.asarray(vec, float))


def adc(S_ref, S_hi, b_ref, b_hi):
    if S_ref <= 0 or S_hi <= 0:
        return float("nan")
    return float(np.log(S_ref / S_hi) / (b_hi - b_ref) * 1e3)          # 1e-3 mm^2/s


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return jsonable(o.tolist())
    return o


# ------------------------------------------------------------------------------------------- autofocus (cached)
def _cache_get(key):
    if CACHE_DIR is None:
        return None
    f = CACHE_DIR / (key + ".pkl")
    return pickle.loads(f.read_bytes()) if f.exists() else None


def _cache_put(key, obj):
    if CACHE_DIR is None:
        return
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    (CACHE_DIR / (key + ".pkl")).write_bytes(pickle.dumps(obj))


def run_autofocus(key, k, shot, support, **kw):
    hit = _cache_get(key)
    if hit is not None:
        return hit
    t0 = time.time()
    r = g.autofocus(k, shot, support, **kw)
    out = dict(img_after=r["img_after"].astype(np.complex64), img_before=r["img_before"].astype(np.complex64),
               before=r["before"], after=r["after"], seconds=time.time() - t0)
    _cache_put(key, out)
    return out


# ------------------------------------------------------------------------------------------- loading today's data
def centre_index(offsets):
    return int(np.argmin(np.abs(np.asarray(offsets, float))))


def fse_scan(tag):
    """Everything needed for the centre slice of one FSE scan."""
    p = c.protocol(tag)
    ok = c.acquired_volumes(tag)
    sl = centre_index(p["slice_offsets_mm"])
    imc = c.images_complex(tag)[:, sl]
    vols = []
    for v in np.flatnonzero(ok):
        r = p["b_rows"][p["row_per_volume"][v]]
        vec = np.array([r["x"], r["y"], r["z"]]) / 1000.0
        k, echo, shot = c.kspace(tag, int(v), sl)
        lines = int(np.any(np.abs(k) > 0, axis=1).sum())
        vols.append(dict(volume=int(v), b=float(r["b"]), vec=vec, Delta_ms=r["big_delta_us"] / 1000.0,
                         delta_ms=r["small_delta_us"] / 1000.0, lines_acquired=lines, lines_expected=int(p["pe_lines"]),
                         complete=bool(lines == p["pe_lines"])))
    return dict(tag=tag, p=p, sl=sl, imc=imc, vols=vols, ref_v=next((d["volume"] for d in vols if d["b"] <= 10), None))


def oct12_scan(key):
    s = o12.load(key)
    sl = centre_index(s["offsets_mm"])
    return s, sl


# ------------------------------------------------------------------------------------------- main
def main():
    t_start = time.time()
    minutes = c.minutes_from_first()
    scans = {t: fse_scan(t) for t in c.TAGS}

    # ------------------------------------------------------------------ 1. masks from each scan's own b0
    masks, mask_info, b0img = {}, {}, {}
    for t in TAGS_MASKED:
        sc = scans[t]
        I = np.abs(sc["imc"][sc["ref_v"]])
        m, d = brain_mask(I, return_all=True)
        masks[t], b0img[t] = m, I
        sc["mask_all"] = d
        mask_info[t] = dict(mask_px=int(m.sum()), mask_px_before_erosion=int(d["hull"].sum()), core_px=int(d["core"].sum()),
                            lateral_cols=[d["c0"], d["c1"]], b0_ref_p99_5_smoothed=d["ref"], source=f"own b0 (volume {sc['ref_v']})")

    # ------------------------------------------------------------------ 1b. EPI masks (native 168 and resampled 128 grid)
    epi_p = c.epi_protocol()
    epi_c = c.epi_images()
    epi_mag = np.abs(epi_c).astype(np.float32)
    epi_sl = centre_index(epi_p["slice_offsets_mm"])
    epi_128 = np.stack([[ndi.zoom(epi_mag[v, s], (1, 128 / epi_mag.shape[-1]), order=1) for s in range(epi_mag.shape[1])]
                        for v in range(epi_mag.shape[0])])
    epi_masks = {}
    for name, I in (("EPI_native", epi_mag[0, epi_sl]), ("EPI_128", epi_128[0, epi_sl])):
        m, d = brain_mask(I, return_all=True)
        epi_masks[name], b0img[name] = m, I
        mask_info[name] = dict(mask_px=int(m.sum()), mask_px_before_erosion=int(d["hull"].sum()), core_px=int(d["core"].sum()),
                               lateral_cols=[d["c0"], d["c1"]], b0_ref_p99_5_smoothed=d["ref"],
                               source="own b0 (EPI volume 0, centre slice index %d)" % epi_sl)

    # ------------------------------------------------------------------ 1c. test2 mask from test0i after an alignment check
    t2 = scans["test2"]
    ki, _, _ = c.kspace("test0i", 1, scans["test0i"]["sl"])
    k2, _, _ = c.kspace("test2", 0, t2["sl"])

    def xprofile(k):
        rows = slice(62, 67)                                  # central ky lines (ky centre = row 64)
        h = np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(k[rows], axes=1), axis=1), axes=1)
        return np.sqrt(np.mean(np.abs(h) ** 2, axis=0))

    pi, p2 = xprofile(ki), xprofile(k2)
    shift_x = phase_cross_correlation(pi[None, :], p2[None, :], upsample_factor=20, normalization=None)[0]
    t2_align = dict(readout_profile_shift_px_test2_to_test0i=float(shift_x[1]),
                    readout_profile_shift_mm=float(shift_x[1] * 40 / 128),
                    profile_correlation=float(np.corrcoef(pi, p2)[0, 1]),
                    method="central 5 ky lines |FFT_ro| of test0i b6000 (same direction/Delta/TE as test2) vs test2; magnitude "
                           "projections along PE are insensitive to the per-line phase scrambling of the ETL=1 acquisition. "
                           "Phase-encode (dorsal-ventral) alignment cannot be measured from test2 alone.")
    masks["test2"] = masks["test0i"].copy()
    b0img["test2"] = b0img["test0i"]
    mask_info["test2"] = dict(mask_px=int(masks["test2"].sum()), source="copy of test0i mask (test2 has no b0)", alignment=t2_align)

    # ------------------------------------------------------------------ 2. motion / alignment between scans (b0 based)
    motion = {}
    ref_tag = "test0"
    for t in TAGS_MASKED:
        d = scans[t]["mask_all"]["hull"]
        rr, cc = np.nonzero(d)
        pitch = scans[t]["p"]["fov_mm"] / 128.0
        motion[t] = dict(centroid_row_px=float(rr.mean()), centroid_col_px=float(cc.mean()),
                         centroid_row_mm_from_image_centre=float((rr.mean() - 64) * pitch),
                         centroid_col_mm_from_image_centre=float((cc.mean() - 64) * pitch),
                         top_row_px=int(rr.min()), bottom_row_px=int(rr.max()), left_col_px=int(cc.min()), right_col_px=int(cc.max()),
                         width_mm=float((cc.max() - cc.min() + 1) * pitch), height_mm=float((rr.max() - rr.min() + 1) * pitch),
                         minutes_from_first=minutes[t])
        if scans[t]["p"]["fov_mm"] == 40.0 and t != ref_tag:
            a = ndi.gaussian_filter(b0img[ref_tag], 1)[30:110, 15:115]
            b = ndi.gaussian_filter(b0img[t], 1)[30:110, 15:115]
            sh = phase_cross_correlation(a / a.max(), b / b.max(), upsample_factor=20, normalization=None)[0]
            motion[t]["phasecorr_shift_to_test0_rows_cols_px"] = [float(sh[0]), float(sh[1])]
            motion[t]["phasecorr_shift_to_test0_rows_cols_mm"] = [float(sh[0] * 40 / 128), float(sh[1] * 40 / 128)]

    # ------------------------------------------------------------------ 3. SNR rows (today's FSE)
    rows = []
    corrected = {}                                   # (tag, volume) -> complex corrected image
    af_meta = {}

    def fse_meta(sc):
        p = sc["p"]
        return dict(TE_ms=p["te_ms"], TR_ms=p["tr_ms"], thickness_mm=p["thickness_mm"], rx_gain=p["rx_gain"],
                    tx_gain=p["tx_gain"], etl=p["etl"], fov_mm=p["fov_mm"], n_slices=p["n_slices"],
                    centre_slice_index=sc["sl"], z_mm=p["slice_offsets_mm"][sc["sl"]], p180_scale=p["p180_scale"],
                    chess_on=p["chess"]["on"], esp_ms=p["esp_ms"], nav_on=p["nav_on"])

    for t in c.TAGS:
        sc = scans[t]
        meta = fse_meta(sc)
        mk = masks[t]
        mask_src = "own b0" if t != "test2" else "test0i b0 mask (aligned copy)"
        support_ref = np.abs(scans["test0i" if t == "test2" else t]["imc"][scans["test0i" if t == "test2" else t]["ref_v"]])
        support = g.support_mask(support_ref)
        for vd in sc["vols"]:
            v = vd["volume"]
            I = np.abs(sc["imc"][v])
            base = dict(session="2026-10-20", scan=t, modality="FSE", mask_source=mask_src, grid="128x128", volume=v,
                        volume_complete=vd["complete"], lines_acquired=vd["lines_acquired"], lines_expected=vd["lines_expected"],
                        b_nominal_s_mm2=vd["b"], direction=("0" if vd["b"] <= 0 else direction_label(vd["vec"], vd["b"])),
                        gx=vd["vec"][0], gy=vd["vec"][1], gz=vd["vec"][2], Delta_ms=vd["Delta_ms"], delta_ms=vd["delta_ms"],
                        minutes_from_first_scan=minutes[t], **meta)
            rows.append(dict(base, image_variant="uncorrected", **measure(I, mk)))
            if vd["b"] >= HIGH_B and sc["p"]["etl"] > 1:      # ETL1 (test2): one group per line overfits -> no corrected variant
                k, echo, shot = c.kspace(t, v, sc["sl"])
                r = run_autofocus(f"oct20_{t}_v{v}", k, shot, support)
                Ic = np.abs(r["img_after"])
                corrected[(t, v)] = r["img_after"]
                af_meta[(t, v)] = dict(gef_before=r["before"]["gef"], gef_after=r["after"]["gef"], seconds=r["seconds"],
                                       support_px=int(support.sum()))
                rows.append(dict(base, image_variant="autofocus_corrected", **measure(Ic, mk)))
                print(f"{t} v{v} b{vd['b']:.0f}: SNR {rows[-2]['snr']:.2f} -> corrected {rows[-1]['snr']:.2f} "
                      f"(GEF {r['before']['gef']:.3f}->{r['after']['gef']:.3f}, {r['seconds']:.0f}s)", flush=True)

    # ------------------------------------------------------------------ 4. EPI rows (native + resampled)
    epi_t = minutes["EPI"]
    epi_meta = dict(TE_ms=epi_p["te_ms"], TR_ms=epi_p["tr_ms"], thickness_mm=epi_p["thickness_mm"], rx_gain=epi_p["rx_gain"],
                    tx_gain=epi_p["tx_gain"], etl=8, fov_mm=epi_p["fov_mm"], n_slices=epi_p["n_slices"],
                    centre_slice_index=epi_sl, z_mm=epi_p["slice_offsets_mm"][epi_sl], p180_scale=None,
                    chess_on=epi_p["chess_on"], esp_ms=None, nav_on=epi_p["nav_on"])
    for v in range(epi_mag.shape[0]):
        b = float(epi_p["b"][v])
        vec = np.array(epi_p["vec"][v], float)
        base = dict(session="2026-10-20", scan="EPI", modality="EPI", mask_source="own EPI b0", volume=v,
                    volume_complete=True, lines_acquired=128, lines_expected=128, b_nominal_s_mm2=b,
                    direction=("0" if b <= 0 else direction_label(vec, b)), gx=vec[0], gy=vec[1], gz=vec[2],
                    Delta_ms=epi_p["big_delta_ms"], delta_ms=epi_p["small_delta_ms"], minutes_from_first_scan=epi_t,
                    image_variant="uncorrected", **epi_meta)
        rows.append(dict(base, grid="128x128 (168->128 read resample; sigma on native)",
                         **measure(epi_128[v, epi_sl], epi_masks["EPI_128"], EPI_NOISE_LEFT, EPI_NOISE_RIGHT,
                                   sigma_from=epi_mag[v, epi_sl])))
        rows.append(dict(base, grid="128x168 native", **measure(epi_mag[v, epi_sl], epi_masks["EPI_native"],
                                                                EPI_NOISE_LEFT, EPI_NOISE_RIGHT)))
        # background statistics of the resampled image itself (information only)
        rs = sigma_stats(epi_128[v, epi_sl], np.r_[2:12], np.r_[116:126])
        rows[-2]["sigma_on_resampled_background"] = rs["sigma"]

    # ------------------------------------------------------------------ 5. Oct 12 validation and reference values
    iv_stored = np.load(HERE / "oct12_roi_masks.npz")["iv_brain"].astype(bool)
    o12rows, validation = [], {}
    o12_masks = {}
    o12_corrected = {}
    for key in ("iA", "iE", "iF"):
        s, sl = oct12_scan(key)
        ref_img = s["img"][0, sl]
        auto, d = brain_mask(ref_img, return_all=True)
        o12_masks[key] = auto
        meta = dict(TE_ms=s["te"], TR_ms=s["tr"], thickness_mm=s["thickness_mm"], rx_gain=s["gains"]["rx"], tx_gain=s["gains"]["tx"],
                    etl=s["L"], fov_mm=s["fov_mm"], n_slices=s["S"], centre_slice_index=sl, z_mm=s["offsets_mm"][sl],
                    p180_scale=o12.var(s["text"], "p180_scale"), chess_on=o12.var(s["text"], "chess_on", 0),
                    esp_ms=s["esp"], nav_on=s["nav"])
        for src, mk in (("auto (oct20_snr method)", auto), ("Oct 12 stored iv_brain", iv_stored)):
            for v in range(s["E"]):
                I = s["img"][v, sl]
                vec = s["vec"][v]
                o12rows.append(dict(session="2026-10-12", scan=key, modality="FSE", mask_source=src, grid="128x128", volume=v,
                                    volume_complete=True, lines_acquired=128, lines_expected=128, b_nominal_s_mm2=float(s["b"][v]),
                                    direction=("0" if s["b"][v] <= 10 else direction_label(vec, s["b"][v])),
                                    gx=vec[0], gy=vec[1], gz=vec[2], Delta_ms=s["big_delta_ms"], delta_ms=s["small_delta_ms"],
                                    minutes_from_first_scan=None, image_variant="uncorrected", **meta, **measure(I, mk)))
        validation[key] = dict(dice_vs_stored=dice(auto, iv_stored), auto_px=int(auto.sum()), stored_px=int(iv_stored.sum()),
                               px_only_auto=int((auto & ~iv_stored).sum()), px_only_stored=int((iv_stored & ~auto).sum()))
        if key == "iA":                                  # autofocus on the Oct 12 b6000 volumes of iA (for iA-vs-test0b)
            support = g.support_mask(ref_img)
            shot_of_row = np.zeros(s["N"], int)
            shot_of_row[s["rows"]] = np.arange(s["N"]) // s["L"]
            for v in np.flatnonzero(s["b"] >= HIGH_B):
                kk = s["kspace"][v, sl]
                r = run_autofocus(f"oct12_iA_v{v}", kk, shot_of_row, support)
                o12_corrected[(key, int(v))] = r["img_after"]
                vec = s["vec"][v]
                o12rows.append(dict(session="2026-10-12", scan=key, modality="FSE", mask_source="auto (oct20_snr method)",
                                    grid="128x128", volume=int(v), volume_complete=True, lines_acquired=128, lines_expected=128,
                                    b_nominal_s_mm2=float(s["b"][v]), direction=direction_label(vec, s["b"][v]),
                                    gx=vec[0], gy=vec[1], gz=vec[2], Delta_ms=s["big_delta_ms"], delta_ms=s["small_delta_ms"],
                                    minutes_from_first_scan=None, image_variant="autofocus_corrected", **meta,
                                    **measure(np.abs(r["img_after"]), auto)))
                print(f"Oct12 iA v{v}: corrected SNR {o12rows[-1]['snr']:.2f}", flush=True)
            # consistency of the autofocus input with the loader image
            validation[key]["autofocus_input_matches_loader_image"] = bool(
                np.allclose(np.abs(r["img_before"]), s["img"][int(v), sl], rtol=1e-3, atol=1e-4 * s["img"][int(v), sl].max()))
    # EPI-invivoA (Oct 12)
    e12 = o12.load_epi("epiA")
    esl = centre_index(e12["offsets_mm"])
    iA_ref = o12.load("iA")["img"][0, 3]
    sh_epi = o12_shift_to(iA_ref, e12["img"][0, esl])
    epi12_stored = o12_move(iv_stored, sh_epi)
    epi12_auto, d12 = brain_mask(e12["img"][0, esl], return_all=True)
    epi12_auto_native, _ = brain_mask(e12["mag"][0, esl], return_all=True)
    o12_masks["epiA_128"] = epi12_auto
    o12_masks["epiA_native"] = epi12_auto_native
    validation["epiA"] = dict(dice_vs_stored_shifted=dice(epi12_auto, epi12_stored), auto_px=int(epi12_auto.sum()),
                              stored_px=int(epi12_stored.sum()), stored_mask_shift_rows_cols=[int(x) for x in sh_epi])
    emeta = dict(TE_ms=e12["te"], TR_ms=e12["tr"], thickness_mm=e12["thickness_mm"], rx_gain=None, tx_gain=None, etl=8,
                 fov_mm=35.0, n_slices=e12["S"], centre_slice_index=esl, z_mm=e12["offsets_mm"][esl], p180_scale=None,
                 chess_on=None, esp_ms=None, nav_on=None)
    for src, mk, mag_img, grid in (("auto (oct20_snr method)", epi12_auto, e12["img"], "128x128 (168->128 read resample; sigma on native)"),
                                   ("Oct 12 stored iv_brain (shifted)", epi12_stored, e12["img"], "128x128 (168->128 read resample; sigma on native)")):
        for v in range(e12["E"]):
            vec = e12["vec"][v]
            o12rows.append(dict(session="2026-10-12", scan="EPI-invivoA", modality="EPI", mask_source=src, grid=grid, volume=v,
                                volume_complete=True, lines_acquired=128, lines_expected=128, b_nominal_s_mm2=float(e12["b"][v]),
                                direction=("0" if e12["b"][v] <= 0 else direction_label(vec, e12["b"][v])), gx=vec[0], gy=vec[1],
                                gz=vec[2], Delta_ms=e12["big_delta_ms"], delta_ms=e12["small_delta_ms"],
                                minutes_from_first_scan=None, image_variant="uncorrected", **emeta,
                                **measure(mag_img[v, esl], mk, EPI_NOISE_LEFT, EPI_NOISE_RIGHT, sigma_from=e12["mag"][v, esl])))
    for v in range(e12["E"]):
        vec = e12["vec"][v]
        o12rows.append(dict(session="2026-10-12", scan="EPI-invivoA", modality="EPI", mask_source="auto (oct20_snr method)",
                            grid="128x168 native", volume=v, volume_complete=True, lines_acquired=128, lines_expected=128,
                            b_nominal_s_mm2=float(e12["b"][v]), direction=("0" if e12["b"][v] <= 0 else direction_label(vec, e12["b"][v])),
                            gx=vec[0], gy=vec[1], gz=vec[2], Delta_ms=e12["big_delta_ms"], delta_ms=e12["small_delta_ms"],
                            minutes_from_first_scan=None, image_variant="uncorrected", **emeta,
                            **measure(e12["mag"][v, esl], epi12_auto_native, EPI_NOISE_LEFT, EPI_NOISE_RIGHT)))

    # validation table: SNR auto vs stored for identical volumes
    def key_of(r):
        return (r["scan"], r["volume"], r["grid"], r["image_variant"])
    stored = {key_of(r): r for r in o12rows if r["mask_source"].startswith("Oct 12 stored")}
    val_rows = []
    for r in o12rows:
        if not r["mask_source"].startswith("auto") or key_of(r) not in stored or r["image_variant"] != "uncorrected":
            continue
        s_ = stored[key_of(r)]
        val_rows.append(dict(scan=r["scan"], volume=r["volume"], b=r["b_nominal_s_mm2"], direction=r["direction"], grid=r["grid"],
                             snr_auto=r["snr"], snr_stored=s_["snr"], diff_pct=100 * (r["snr"] / s_["snr"] - 1),
                             S_auto=r["S"], S_stored=s_["S"], sigma=r["sigma"]))
    reported = {"iA b10": 46.8, "iE b10": 77.26, "iF b10": 60.54, "iF b6000 +y": 5.16, "iE b6000 +y": 6.76, "iA b6000 +x": 4.31,
                "EPI-invivoA b0": 56.8}

    def pick(rowsl, scan, vol, src, grid=None, variant="uncorrected"):
        for r in rowsl:
            if (r["scan"] == scan and r["volume"] == vol and r["mask_source"].startswith(src) and r["image_variant"] == variant
                    and (grid is None or r["grid"].startswith(grid))):
                return r
        raise KeyError((scan, vol, src))

    vsum = {}
    for name, (scan, vol, grid) in {"iA b10": ("iA", 0, "128x128"), "iE b10": ("iE", 0, "128x128"), "iF b10": ("iF", 0, "128x128"),
                                    "iF b6000 +y": ("iF", 1, "128x128"), "iE b6000 +y": ("iE", 1, "128x128"),
                                    "iA b6000 +x": ("iA", 7, "128x128"), "EPI-invivoA b0": ("EPI-invivoA", 0, "128x128")}.items():
        a = pick(o12rows, scan, vol, "auto", grid)
        s_ = pick(o12rows, scan, vol, "Oct 12 stored", grid)
        vsum[name] = dict(reported=reported[name], snr_stored_mask_recomputed=s_["snr"], snr_auto_mask=a["snr"],
                          auto_vs_reported_pct=100 * (a["snr"] / reported[name] - 1), auto_vs_stored_pct=100 * (a["snr"] / s_["snr"] - 1))
    d_all = np.array([abs(v["diff_pct"]) for v in val_rows])
    validation["summary"] = dict(reported_vs_auto=vsum, n_compared_volumes=len(val_rows), median_abs_pct_diff_auto_vs_stored=float(np.median(d_all)),
                                 max_abs_pct_diff_auto_vs_stored=float(d_all.max()),
                                 max_abs_pct_diff_high_b_ge_3000=float(max([abs(v["diff_pct"]) for v in val_rows if v["b"] >= 3000] or [np.nan])),
                                 rows=val_rows)

    # ------------------------------------------------------------------ 6. ADC (two-point, nominal b, 1e-3 mm^2/s)
    def find(session, scan, vol, variant, mask_source_prefix=None, grid_prefix=None, pool=None):
        pool = rows if pool is None else pool
        for r in pool:
            if (r["session"] == session and r["scan"] == scan and r["volume"] == vol and r["image_variant"] == variant
                    and (mask_source_prefix is None or r["mask_source"].startswith(mask_source_prefix))
                    and (grid_prefix is None or r["grid"].startswith(grid_prefix))):
                return r
        return None

    adc_rows = []
    ref_info = {}
    for t in c.TAGS:
        sc = scans[t]
        if t == "test2":
            ref = find("2026-10-20", "test0i", scans["test0i"]["ref_v"], "uncorrected")
            cross = True
        else:
            ref = find("2026-10-20", t, sc["ref_v"], "uncorrected")
            cross = False
        for vd in sc["vols"]:
            if vd["b"] <= ref["b_nominal_s_mm2"]:
                continue
            for variant in ("uncorrected", "autofocus_corrected"):
                hi = find("2026-10-20", t, vd["volume"], variant)
                if hi is None:
                    continue
                flags = []
                if cross:
                    flags.append("CROSS-SCAN reference: b0 from test0i (ETL16 FSE, TR3000, same TE34/Delta20) vs test2 ETL1 single-line excitations")
                if hi["snr"] < 5:
                    flags.append("high-b SNR<5: near noise floor (noise power %.0f%% of ROI mean-square)" % (100 * hi["noise_power_fraction_in_roi"]))
                if not vd["complete"]:
                    flags.append("INVALID: partial k-space (%d/%d lines, k-space centre row missing)" % (vd["lines_acquired"], vd["lines_expected"]))
                val = adc(ref["S"], hi["S"], ref["b_nominal_s_mm2"], vd["b"])
                hi["adc_ref_scan"] = "test0i" if cross else t
                hi["adc_ref_volume"] = ref["volume"]
                hi["adc_ref_b"] = ref["b_nominal_s_mm2"]
                hi["adc_1e3_mm2_s"] = val
                hi["adc_flag"] = "; ".join(flags)
                adc_rows.append(dict(scan=t, volume=vd["volume"], image_variant=variant, b=vd["b"], direction=hi["direction"],
                                     Delta_ms=vd["Delta_ms"], TE_ms=hi["TE_ms"], TR_ms=hi["TR_ms"], rx_gain=hi["rx_gain"],
                                     ref_scan=hi["adc_ref_scan"], ref_volume=ref["volume"], ref_b=ref["b_nominal_s_mm2"],
                                     ref_S=ref["S"], ref_snr=ref["snr"], S_high=hi["S"], snr_high=hi["snr"], adc_1e3_mm2_s=val,
                                     adc_if_S_high_10pct_higher=adc(ref["S"], hi["S"] * 1.1, ref["b_nominal_s_mm2"], vd["b"]),
                                     flags=hi["adc_flag"]))
    # EPI
    for variant_grid in ("128x128", "128x168"):
        ref = find("2026-10-20", "EPI", 0, "uncorrected", grid_prefix=variant_grid)
        hi = find("2026-10-20", "EPI", 1, "uncorrected", grid_prefix=variant_grid)
        flags = ["EPI: vendor-processed k-space; Delta20 TE32; direction differs from Oct 12 EPI"]
        if hi["snr"] < 5:
            flags.append("high-b SNR<5: near noise floor (noise power %.0f%% of ROI mean-square)" % (100 * hi["noise_power_fraction_in_roi"]))
        val = adc(ref["S"], hi["S"], ref["b_nominal_s_mm2"], hi["b_nominal_s_mm2"])
        hi["adc_ref_scan"], hi["adc_ref_volume"], hi["adc_ref_b"], hi["adc_1e3_mm2_s"], hi["adc_flag"] = "EPI", 0, 0.0, val, "; ".join(flags)
        adc_rows.append(dict(scan="EPI (%s)" % ("resampled 128" if variant_grid == "128x128" else "native 168"), volume=1,
                             image_variant="uncorrected", b=hi["b_nominal_s_mm2"], direction=hi["direction"], Delta_ms=hi["Delta_ms"],
                             TE_ms=hi["TE_ms"], TR_ms=hi["TR_ms"], rx_gain=hi["rx_gain"], ref_scan="EPI", ref_volume=0, ref_b=0.0,
                             ref_S=ref["S"], ref_snr=ref["snr"], S_high=hi["S"], snr_high=hi["snr"], adc_1e3_mm2_s=val,
                             adc_if_S_high_10pct_higher=adc(ref["S"], hi["S"] * 1.1, 0.0, hi["b_nominal_s_mm2"]), flags="; ".join(flags)))
    # Oct 12 reference ADCs (auto mask and stored mask), b10 (FSE) or b0 (EPI) -> high b, same convention
    adc_oct12 = []
    for src in ("auto", "Oct 12 stored"):
        for scan in ("iA", "iE", "iF", "EPI-invivoA"):
            ref = find("2026-10-12", scan, 0, "uncorrected", src, "128x128", pool=o12rows)
            for r in o12rows:
                if (r["scan"] == scan and r["mask_source"].startswith(src) and r["image_variant"] == "uncorrected"
                        and r["grid"].startswith("128x128") and r["b_nominal_s_mm2"] > ref["b_nominal_s_mm2"]):
                    adc_oct12.append(dict(scan=scan, mask=src, volume=r["volume"], b=r["b_nominal_s_mm2"], direction=r["direction"],
                                          Delta_ms=r["Delta_ms"], TE_ms=r["TE_ms"], snr_high=r["snr"], ref_snr=ref["snr"],
                                          adc_1e3_mm2_s=adc(ref["S"], r["S"], ref["b_nominal_s_mm2"], r["b_nominal_s_mm2"])))

    # ------------------------------------------------------------------ 7. controlled comparisons
    def get(session, scan, vol, variant="uncorrected", src=None, grid=None):
        pool = rows if session == "2026-10-20" else o12rows
        r = find(session, scan, vol, variant, src, grid, pool=pool)
        if r is None:
            raise KeyError((session, scan, vol, variant, src, grid))
        return r

    def v0(scan):
        return get("2026-10-20", scan, scans[scan]["ref_v"])

    comparisons = {}
    # --- 7.1 receiver gain
    rx30 = ["test0", "test0c", "test0d", "test0e"]
    snr30 = np.array([v0(t)["snr"] for t in rx30])
    f0 = v0("test0f")
    gc = {}
    for t in rx30:
        r = v0(t)
        gc[t] = dict(b0_snr=r["snr"], S=r["S"], sigma=r["sigma"], rx_gain=r["rx_gain"], slice_offsets_mm=scans[t]["p"]["slice_offsets_mm"],
                     snr_ratio_rx180_over_this=f0["snr"] / r["snr"], S_ratio_rx180_over_this=f0["S"] / r["S"],
                     sigma_ratio_rx180_over_this=f0["sigma"] / r["sigma"])
    hb = {}
    for t in ("test0", "test0c", "test0d", "test0e", "test0f"):
        for variant in ("uncorrected", "autofocus_corrected"):
            r = get("2026-10-20", t, 1, variant)
            hb[f"{t}_{variant}"] = dict(snr=r["snr"], S=r["S"], sigma=r["sigma"])
    # like-for-like: test0d/test0e (RX30) vs test0f (RX180) share the +-3/+-6 mm slice set; test0/test0c use +-2/+-5 mm
    de = ["test0d", "test0e"]
    snr_de = float(np.mean([v0(t)["snr"] for t in de]))
    S_de = float(np.mean([v0(t)["S"] for t in de]))
    sig_de = float(np.mean([v0(t)["sigma"] for t in de]))
    snr_0c = float(np.mean([v0(t)["snr"] for t in ("test0", "test0c")]))
    pair_pct = [100 * (v0("test0c")["snr"] / v0("test0")["snr"] - 1), 100 * (v0("test0e")["snr"] / v0("test0d")["snr"] - 1)]
    repeat_cv = float(np.sqrt(np.mean([(pp / 100) ** 2 / 2 for pp in pair_pct])))         # per-scan CV from two repeat pairs
    comparisons["rx_gain_30_vs_180"] = dict(
        scans=dict(rx30_matched="test0d, test0e", rx30_other_slice_set="test0, test0c", rx180="test0f"),
        parameters_identical="TE59, TR2000, ETL16, 1.5 mm, FOV40, CHESS on, p180_scale 200, tx gain -202, 5 slices, b0 / b6000 Delta45 pair",
        parameters_differ=dict(rx_gain="30 (test0, test0c, test0d, test0e) vs 180 (test0f)",
                               slice_set="test0/test0c +-2/+-5 mm (2 mm spacing); test0d/test0e/test0f +-3/+-6 mm (3 mm spacing); centre slice 0 mm in all",
                               time_order="test0 (0 min), test0c (11.5), test0d (14.5), test0e (17.7), test0f (24.3)"),
        b0=gc,
        b0_snr_rx30_test0d_test0e_mean=snr_de, b0_snr_rx30_test0_test0c_mean=snr_0c, b0_snr_rx180_test0f=f0["snr"],
        snr_ratio_rx180_over_rx30_matched_slice_set=float(f0["snr"] / snr_de),
        S_ratio_rx180_over_rx30_matched=float(f0["S"] / S_de), sigma_ratio_rx180_over_rx30_matched=float(f0["sigma"] / sig_de),
        gain_ratio_in_dB_from_S_matched=float(20 * np.log10(f0["S"] / S_de)), gain_ratio_in_dB_from_sigma_matched=float(20 * np.log10(f0["sigma"] / sig_de)),
        nominal_ratio_if_0p1dB_per_unit=float(10 ** (150 * 0.1 / 20)),
        repeat_pairs_snr_diff_pct=dict(test0_vs_test0c=pair_pct[0], test0d_vs_test0e=pair_pct[1]),
        per_scan_repeat_cv_pct=100 * repeat_cv,
        slice_set_effect_at_rx30_snr_ratio_3mm_over_2mm_spacing=float(snr_de / snr_0c),
        b6000=hb,
        expected="SNR ratio 1.0 if thermal-noise limited at both gains (signal and noise scale together); an SNR deficit at RX30 "
                 "would indicate digitisation/post-gain noise that does not scale with gain.")
    # --- 7.2 TR
    g_, h_ = v0("test0g"), v0("test0h")
    r_meas_S = h_["S"] / g_["S"]
    r_meas_snr = h_["snr"] / g_["snr"]

    def t1_from_ratio(r, tr_short, tr_long):
        if not (tr_short / tr_long < r < 1):
            return float("nan")
        f = lambda T1: (1 - np.exp(-tr_short / T1)) / (1 - np.exp(-tr_long / T1)) - r
        return float(optimize.brentq(f, 1.0, 1e6))

    train = scans["test0g"]["p"]["etl"] * scans["test0g"]["p"]["esp_ms"]
    cv = repeat_cv
    r_hi, r_lo = r_meas_S * (1 + np.sqrt(2) * cv), r_meas_S * (1 - np.sqrt(2) * cv)
    r_hi5, r_lo5 = r_meas_S * 1.05, r_meas_S * 0.95
    comparisons["tr_2000_vs_3000"] = dict(
        scans=dict(tr3000="test0g", tr2000="test0h"),
        parameters_identical="TE54, ETL16, 2 mm single slice, FOV40, RX180, CHESS on, b0 volume (Delta40 recorded), same session ~4 min apart",
        parameters_differ=dict(TR_ms="3000 (test0g) vs 2000 (test0h)", time_order="test0g at 41.9 min, test0h at 46.2 min"),
        S_tr3000=g_["S"], S_tr2000=h_["S"], sigma_tr3000=g_["sigma"], sigma_tr2000=h_["sigma"],
        snr_tr3000=g_["snr"], snr_tr2000=h_["snr"], measured_ratio_S_2000_over_3000=r_meas_S, measured_ratio_snr_2000_over_3000=r_meas_snr,
        expected_ratio_T1_1900ms=float((1 - np.exp(-2000 / 1900)) / (1 - np.exp(-3000 / 1900))),
        implied_T1_ms_simple=t1_from_ratio(r_meas_S, 2000, 3000),
        implied_T1_ms_simple_range_ratio_pm_repeat_cv=[t1_from_ratio(r_hi, 2000, 3000), t1_from_ratio(r_lo, 2000, 3000)],
        implied_T1_ms_simple_range_ratio_pm_5pct=[t1_from_ratio(r_hi5, 2000, 3000), t1_from_ratio(r_lo5, 2000, 3000)],
        implied_T1_ms_recovery_time_TR_minus_echo_train=t1_from_ratio(r_meas_S, 2000 - train, 3000 - train),
        echo_train_ms_used=float(train),
        model="S ~ 1 - exp(-TR/T1) (full spoiling, 90 deg excitation, TR >> echo train); alternative subtracts ETL*ESP from TR",
        caveats="Single pair, no repeat; RMS-weighted ROI signal; imperfect/slice-profile-dependent refocusing and CHESS saturation "
                "make steady-state recovery differ from the ideal formula; ranges use sqrt(2) x the repeat-pair CV (optimistic: consecutive "
                "identical scans) and +-5% of the ratio (includes ~3% ROI-definition and drift). Brain T1 is spatially heterogeneous "
                "(WM/GM/CSF), so this is an apparent whole-brain T1.")
    # --- 7.3 TE
    i_, g2 = v0("test0i"), v0("test0g")
    S_ratio_te = i_["S"] / g2["S"]
    t2app = (54.0 - 34.0) / np.log(S_ratio_te) if S_ratio_te > 1 else float("nan")
    snr_ratio_te = i_["snr"] / g2["snr"]
    t2app_snr = (54.0 - 34.0) / np.log(snr_ratio_te)
    t2_lo = (54.0 - 34.0) / np.log(S_ratio_te * 1.05)
    t2_hi = (54.0 - 34.0) / np.log(S_ratio_te * 0.95)
    comparisons["te_34_vs_54"] = dict(
        scans=dict(te34="test0i", te54="test0g"),
        parameters_identical="TR3000, ETL16, 2 mm single slice, FOV40, RX180, CHESS on, b0 volume (no diffusion gradient)",
        parameters_differ=dict(TE_ms="34 vs 54", Delta_ms_recorded="20 vs 40 (irrelevant at b=0)", time_order="test0g 41.9 min, test0i 69.1 min"),
        S_te34=i_["S"], S_te54=g2["S"], sigma_te34=i_["sigma"], sigma_te54=g2["sigma"], snr_te34=i_["snr"], snr_te54=g2["snr"],
        ratio_S_34_over_54=S_ratio_te, ratio_snr_34_over_54=snr_ratio_te, apparent_T2_ms=float(t2app),
        apparent_T2_ms_from_snr_ratio=float(t2app_snr), apparent_T2_ms_range_ratio_pm_5pct=[float(t2_lo), float(t2_hi)],
        note_sigma="S ratio is primary: both scans use the same RX gain, so sigma is physically identical; the 3.7% sigma difference in the "
                   "background estimates (test0i b0 0.0273 vs test0g b0 0.0264) is estimator noise and moves T2app by about 3 ms",
        model="S = S0 exp(-TE/T2app), TE = recorded effective TE (centric ordering puts the k-space centre at the first echo)",
        caveats="CPMG echo-train/stimulated-echo contributions, B1 and slice-profile effects, T1 saturation identical (same TR) but 27 min "
                "between scans (anaesthesia, temperature, head position); apparent whole-brain RMS T2, not tissue T2.")
    # --- 7.4 Oct 12 iF vs today's test0g
    iF0 = get("2026-10-12", "iF", 0, src="auto")
    iF0s = get("2026-10-12", "iF", 0, src="Oct 12 stored")
    vol_ratio = (40.0 / 35.0) ** 2
    comparisons["oct12_iF_vs_test0g"] = dict(
        scans=dict(oct12="iF (volume 0, b10 +y recorded)", oct20="test0g (volume 0, b0)"),
        parameters_identical="TE54, TR3000, ETL16, 2 mm slices, Delta40, RX gain 180, 128x128 matrix, dwell 25 us (40 kHz), one average, 4 dummies",
        parameters_differ=dict(FOV_mm="35 vs 40 (in-plane voxel 0.273 vs 0.3125 mm)", small_delta_ms="4 vs 5", b="10 vs 0 (<1.5% attenuation)",
                               slices="7 (2 mm thick, 1.2-2.8 mm spacing, outer neighbours overlap 0.8 mm: slice cross-talk/MT) vs 1 single slice",
                               chess="off (v1.83) vs on (v1.84)", p180_scale="185 vs 200", tx_gain="-197 vs -202",
                               animal_session="Oct 12 vs Oct 20 (coil placement, loading, anatomy level of the centre slice, physiology)"),
        snr_oct12_iF_auto_mask=iF0["snr"], snr_oct12_iF_stored_mask=iF0s["snr"], snr_oct20_test0g=g2["snr"],
        S_oct12=iF0["S"], S_oct20=g2["S"], sigma_oct12=iF0["sigma"], sigma_oct20=g2["sigma"],
        ratio_oct20_over_oct12_auto=g2["snr"] / iF0["snr"], ratio_oct20_over_oct12_stored=g2["snr"] / iF0s["snr"],
        expected_ratio_from_voxel_volume=vol_ratio,
        voxel_volume_ul_oct12=(35 / 128) ** 2 * 2.0, voxel_volume_ul_oct20=(40 / 128) ** 2 * 2.0,
        voxel_volume_normalised_ratio_auto=g2["snr"] / iF0["snr"] / vol_ratio,
        voxel_volume_normalised_ratio_stored=g2["snr"] / iF0s["snr"] / vol_ratio,
        snr_per_ul_oct12_auto=iF0["snr"] / ((35 / 128) ** 2 * 2.0), snr_per_ul_oct20=g2["snr"] / ((40 / 128) ** 2 * 2.0))
    # --- 7.5 iA vs test0b
    iA10, iA10s = get("2026-10-12", "iA", 0, src="auto"), get("2026-10-12", "iA", 0, src="Oct 12 stored")
    iA6, iA6s = get("2026-10-12", "iA", 7, src="auto"), get("2026-10-12", "iA", 7, src="Oct 12 stored")
    iA6c = get("2026-10-12", "iA", 7, "autofocus_corrected", src="auto")
    b10, b6, b6c = v0("test0b"), get("2026-10-20", "test0b", 1), get("2026-10-20", "test0b", 1, "autofocus_corrected")
    comparisons["oct12_iA_vs_test0b"] = dict(
        scans=dict(oct12="iA (b10 +x; b6000 +x = volume 7)", oct20="test0b (b10 +x; b6000 +x)"),
        parameters_identical="v1.83 PPL, ETL8, TE44, TR2000, 1 mm slices, FOV35, Delta30, delta4, RX180, p180_scale 185, CHESS off, nav 1, same b-table entries (b10 / b6000 +x)",
        parameters_differ=dict(slices="7 slices (-5.2...+5.2 mm; centre neighbours at +-2.8 mm) vs 3 slices (+-1.2 mm)",
                               tx_gain="-197 vs -202", animal_session="Oct 12 vs Oct 20; test0b is 7.4 min into the session; anatomical level of the centre slice differs"),
        b10=dict(oct12_auto=iA10["snr"], oct12_stored=iA10s["snr"], oct20=b10["snr"], ratio_auto=b10["snr"] / iA10["snr"],
                 ratio_stored=b10["snr"] / iA10s["snr"], S_oct12=iA10["S"], S_oct20=b10["S"], sigma_oct12=iA10["sigma"], sigma_oct20=b10["sigma"]),
        b6000_x_uncorrected=dict(oct12_auto=iA6["snr"], oct12_stored=iA6s["snr"], oct20=b6["snr"], ratio_auto=b6["snr"] / iA6["snr"],
                                 ratio_stored=b6["snr"] / iA6s["snr"]),
        b6000_x_autofocus_corrected=dict(oct12=iA6c["snr"], oct20=b6c["snr"], ratio=b6c["snr"] / iA6c["snr"]),
        b6000_over_b10_signal_retention=dict(oct12_auto=iA6["S"] / iA10["S"], oct20=b6["S"] / b10["S"],
                                             oct20_corrected=b6c["S"] / b10["S"], oct12_corrected=iA6c["S"] / iA10["S"]))
    # --- 7.6 EPI
    e0g, e1g = get("2026-10-20", "EPI", 0, grid="128x128"), get("2026-10-20", "EPI", 1, grid="128x128")
    e0n, e1n = get("2026-10-20", "EPI", 0, grid="128x168"), get("2026-10-20", "EPI", 1, grid="128x168")
    o0, o0s = get("2026-10-12", "EPI-invivoA", 0, src="auto", grid="128x128"), get("2026-10-12", "EPI-invivoA", 0, src="Oct 12 stored", grid="128x128")
    on0 = get("2026-10-12", "EPI-invivoA", 0, src="auto", grid="128x168")
    o_hi = {d: get("2026-10-12", "EPI-invivoA", vv, src="auto", grid="128x128") for d, vv in (("+x", 7), ("+y", 8), ("+z", 9))}
    o_hi_n = {d: get("2026-10-12", "EPI-invivoA", vv, src="auto", grid="128x168") for d, vv in (("+x", 7), ("+y", 8), ("+z", 9))}
    comparisons["epi_oct20_vs_oct12"] = dict(
        scans=dict(oct20="EPI test0 (b0, b6000 dir (-0.08,0.92,0.38))", oct12="EPI-invivoA (b0, b6000 +x/+y/+z)"),
        parameters_identical="lab EPI (16 shots, 8 echoes/shot), TR3000, 2 mm, 3 slices +-2.2 mm, FOV35, 128 PE x 168 read, vendor-processed k-space, delta4",
        parameters_differ=dict(TE_ms="32 (Oct 20) vs 44 (Oct 12)", Delta_ms="20 vs 30", rx_gain="180 vs 180 (Oct 12 EPI value not recorded in this loader)",
                               chess="on vs not recorded", b6000_direction="(-0.08,0.92,0.38) vs x, y, z",
                               animal_session="different day, coil position and slice level"),
        today_b0_snr_resampled128=e0g["snr"], today_b0_snr_native=e0n["snr"], today_b6000_snr_resampled128=e1g["snr"],
        today_b6000_snr_native=e1n["snr"], today_sigma_b0=e0g["sigma"], today_sigma_b6000=e1g["sigma"],
        oct12_b0_snr_resampled128_auto=o0["snr"], oct12_b0_snr_resampled128_stored=o0s["snr"], oct12_b0_snr_native_auto=on0["snr"],
        oct12_b0_reported=56.8, oct12_b6000_snr_resampled128_auto={k: v["snr"] for k, v in o_hi.items()},
        oct12_b6000_snr_native_auto={k: v["snr"] for k, v in o_hi_n.items()},
        ratio_b0_oct20_over_oct12_resampled=e0g["snr"] / o0["snr"], ratio_b0_oct20_over_oct12_native=e0n["snr"] / on0["snr"],
        ratio_b6000_oct20_over_oct12_y_resampled=e1g["snr"] / o_hi["+y"]["snr"],
        ratio_b6000_oct20_over_oct12_mean_xyz_resampled=e1g["snr"] / float(np.mean([v["snr"] for v in o_hi.values()])),
        signal_retention_b6000_over_b0_today=e1g["S"] / e0g["S"],
        signal_retention_b6000_over_b0_oct12_mean_xyz=float(np.mean([v["S"] for v in o_hi.values()]) / o0["S"]),
        note="TE shorter by 12 ms today: an S(32)/S(44) gain of exp(12/T2app) is expected for the b0 signal (see te_34_vs_54 T2app); "
             "Delta is 10 ms shorter, so at equal nominal b the diffusion-gradient lobes are longer/weaker but nominal b is the same.")
    # --- also FSE today vs EPI today (same session) for context
    comparisons["fse_vs_epi_today_b0"] = dict(
        fse_test0g_b0_snr=g2["snr"], fse_test0i_b0_snr=i_["snr"], epi_b0_snr_resampled128=e0g["snr"],
        note="not matched: FOV 40 vs 35, TE 54/34 vs 32, FSE 2 mm single slice vs EPI 2 mm 3 slices")

    t1s, t0f = v0("test1"), v0("test0f")
    comparisons["single_vs_multi_slice_today"] = dict(
        scans=dict(single_slice="test1", five_slices="test0f (+-3/+-6 mm)", five_slices_close="test0/test0c (+-2/+-5 mm)"),
        parameters_identical="TE59, TR2000, ETL16, 1.5 mm, FOV40, RX180, CHESS on, same b0/b6000 pair",
        parameters_differ=dict(n_slices="1 vs 5", time="test1 25.9 min vs test0f 24.3 min"),
        b0_snr_test1=t1s["snr"], b0_snr_test0f=t0f["snr"], ratio_single_over_five=t1s["snr"] / t0f["snr"],
        S_ratio_single_over_five=t1s["S"] / t0f["S"],
        b0_snr_rx30_two_slice_sets=dict(spacing_2mm=snr_0c, spacing_3mm=snr_de),
        note="Multi-slice interleaving costs SNR (RF cross-talk / magnetisation-transfer saturation between slices); an additional factor "
             "1.5/2 in thickness separates test1/test0f from test0g/h/i. Relevant when comparing single-slice and multi-slice scans.")

    # ------------------------------------------------------------------ 8b. EPI ghost check (context for the EPI b6000 ADC)
    epi_ghost = {}
    sup_e = g.support_mask(epi_mag[0, epi_sl].astype(float))
    sup_o = g.support_mask(e12["mag"][0, esl].astype(float))
    for name, mags, sup, vols in (("EPI_20261020_native", epi_mag[:, epi_sl].astype(float), sup_e, [0, 1]),
                                  ("EPI_invivoA_20261012_native", e12["mag"][:, esl].astype(float), sup_o, [0, 7, 8, 9])):
        for v in vols:
            mm = g.ghost_metrics(mags[v], sup)
            epi_ghost[f"{name}_v{v}"] = dict(gef=mm["gef"], ghost_to_signal_rms=mm["ghost_to_signal_rms"], snr_support_rms=mm["snr_support_rms"])
    gh = epi_ghost["EPI_20261020_native_v1"]["gef"]
    gh0 = epi_ghost["EPI_20261020_native_v0"]["gef"]
    epi_ghost["EPI_20261020_adc_if_ghost_energy_returned_to_object"] = dict(
        adc_1e3_mm2_s=adc(e0n["S"] / np.sqrt(1 - gh0), e1n["S"] / np.sqrt(1 - gh), 0.0, 6000.0), adc_measured=adc(e0n["S"], e1n["S"], 0.0, 6000.0),
        note="rough estimate only: S scaled by 1/sqrt(1-GEF) (GEF = ghost energy fraction, oct20_ghost.ghost_metrics, native grid) for b0 and b6000")
    comparisons["epi_ghost_check"] = epi_ghost

    # ------------------------------------------------------------------ 8. mask sensitivity (b0 SNR)
    sens = {}
    variants = {"default": MASK_PARAMS,
                "low_frac_0.15": dict(MASK_PARAMS, low_frac=0.15), "low_frac_0.25": dict(MASK_PARAMS, low_frac=0.25),
                "low_frac_0.30": dict(MASK_PARAMS, low_frac=0.30), "core_frac_0.4": dict(MASK_PARAMS, core_frac=0.4),
                "core_frac_0.6": dict(MASK_PARAMS, core_frac=0.6), "erode_0px": dict(MASK_PARAMS, erode_px=0),
                "erode_2px": dict(MASK_PARAMS, erode_px=2)}
    for t in TAGS_MASKED:
        Ib = b0img[t]
        sg = sigma_stats(np.abs(scans[t]["imc"][scans[t]["ref_v"]]), FSE_NOISE_LEFT, FSE_NOISE_RIGHT)["sigma"]
        sens[t] = {name: roi_stats(Ib, brain_mask(Ib, pp), sg)["snr"] for name, pp in variants.items()}
    sens["iA (Oct 12)"] = {}
    sA = o12.load("iA")
    for name, pp in variants.items():
        I_ = sA["img"][0, 3]
        sg = sigma_stats(I_, FSE_NOISE_LEFT, FSE_NOISE_RIGHT)["sigma"]
        sens["iA (Oct 12)"][name] = roi_stats(I_, brain_mask(I_, pp), sg)["snr"]
    sens_sum = {name: dict(min=float(min(sens[t][name] for t in TAGS_MASKED)), max=float(max(sens[t][name] for t in TAGS_MASKED))) for name in variants}
    rel = {name: float(np.mean([sens[t][name] / sens[t]["default"] for t in TAGS_MASKED]) - 1) for name in variants}

    # ------------------------------------------------------------------ 9. seed consistency: b6000 corrected energy inside the b0 mask
    seed = {}
    for (t, v), im in corrected.items():
        Ic = np.abs(im)
        sg = sigma_stats(Ic, FSE_NOISE_LEFT, FSE_NOISE_RIGHT)["sigma"]
        e = Ic ** 2 - 2 * sg ** 2                     # unclipped: zero expectation for pure noise
        support = g.support_mask(np.abs(scans["test0i" if t == "test2" else t]["imc"][scans["test0i" if t == "test2" else t]["ref_v"]]))
        dil = ndi.binary_dilation(masks[t], iterations=3)
        head = support
        seed[f"{t}_v{v}"] = dict(frac_energy_in_mask=float(e[masks[t]].sum() / e.sum()), frac_energy_in_mask_dilated_3px=float(e[dil].sum() / e.sum()),
                                 frac_energy_in_head_support=float(e[head].sum() / e.sum()),
                                 frac_energy_outside_support=float(e[~head].sum() / e.sum()))

    # ------------------------------------------------------------------ outputs
    all_rows = rows + o12rows
    fields = ["session", "scan", "modality", "mask_source", "image_variant", "grid", "volume", "volume_complete", "lines_acquired",
              "lines_expected", "b_nominal_s_mm2", "direction", "gx", "gy", "gz", "Delta_ms", "delta_ms", "TE_ms", "TR_ms",
              "thickness_mm", "rx_gain", "tx_gain", "etl", "fov_mm", "n_slices", "centre_slice_index", "z_mm", "p180_scale",
              "chess_on", "esp_ms", "nav_on", "minutes_from_first_scan", "mask_px", "sigma", "sigma_left", "sigma_right",
              "bg_mean_over_std", "bg_pixels", "S", "snr", "roi_mean_magnitude", "roi_rms", "roi_mean_over_sigma",
              "noise_power_fraction_in_roi", "sigma_on_resampled_background", "adc_ref_scan", "adc_ref_volume", "adc_ref_b",
              "adc_1e3_mm2_s", "adc_flag"]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in all_rows:
            w.writerow({k: (f"{r[k]:.8g}" if isinstance(r.get(k), (float, np.floating)) else r.get(k)) for k in fields})

    arrays = {}
    for t in c.TAGS:
        arrays[f"mask_{t}"] = masks[t]
    arrays["mask_EPI_native"] = epi_masks["EPI_native"]
    arrays["mask_EPI_128"] = epi_masks["EPI_128"]
    for t in TAGS_MASKED:
        arrays[f"b0img_{t}"] = b0img[t].astype(np.float32)
    arrays["b0img_EPI_native"] = b0img["EPI_native"].astype(np.float32)
    arrays["b0img_EPI_128"] = b0img["EPI_128"].astype(np.float32)
    for k_, m_ in o12_masks.items():
        arrays[f"mask_oct12_{k_}_auto"] = m_
    arrays["mask_oct12_stored_iv_brain"] = iv_stored
    arrays["mask_oct12_stored_epiA_shifted"] = epi12_stored
    arrays["noise_cols_fse"] = FSE_NOISE_COLS
    arrays["noise_cols_epi_native"] = np.r_[EPI_NOISE_LEFT, EPI_NOISE_RIGHT]
    arrays["noise_rows"] = np.arange(4, 124)
    np.savez_compressed(OUT_NPZ, **arrays)

    methods = (
        "Centre slice (z = 0, index of the slice with the smallest |offset|) of every acquired volume. Images: plain centric-reordered "
        "2D FFT magnitude, navigator corrections off (oct20_common.images_complex); EPI: plain 2D FFT of the vendor-processed k-space "
        "(oct20_common.epi_images), 128 PE x 168 read, read axis reversed as in the FSE display. "
        "BRAIN ROI (semi-automatic, from each scan's own b0 centre slice; test2 has no b0 and reuses the test0i mask): sm = Gaussian(|b0|, 1 px); "
        "ref = 99.5th percentile of sm; core = opening(sm >= 0.5 ref, radius-2 disk), largest component, holes filled; lateral limits = first/last "
        "column of the core; per-column dorsal limit = first core row; extension = pixels with sm >= 0.2 ref inside the lateral limits and below "
        "the dorsal limit, joined to the core; convex hull of core+extension; then 1-pixel erosion (4-connected cross, Oct 12 convention). "
        "This keeps the whole brain (including the dim ventral part seen weakly by the surface coil) and excludes scalp, temporalis muscle, skull, "
        "neck/ventral extracranial tissue (all <0.4 ref or outside the lateral/dorsal limits). Parameters in 'parameters'. "
        "EPI: the same method run separately on the native 128x168 b0 and on the 128-column resampled b0 (linear interpolation of the magnitude along "
        "read, scipy.ndimage.zoom order 1, as oct12_load.load_epi). "
        "NOISE: sigma = sqrt(mean(I_bg^2)/2) over rows 4:124 and both readout-side background column blocks (FSE 128-grid columns 2:14 and 115:127; "
        "EPI native 168-grid columns 2:16 and 152:166; the EPI resampled-grid SNR uses the NATIVE-grid sigma, as on Oct 12), measured on the volume's own image "
        "(also for autofocus-corrected images). These columns are free of phase-encode ghosts (ghosts lie in the object columns); left/right sigma and "
        "background mean/std (Rayleigh 1.913) are reported per row as checks. "
        "SIGNAL: S = sqrt(max(mean(I_ROI^2) - 2 sigma^2, 0)) (noise-floor-corrected RMS magnitude over the ROI); SNR = S/sigma. 'roi_mean_magnitude' is the plain mean of "
        "|I| in the ROI. "
        "AUTOFOCUS-CORRECTED variant (nominal b >= 4000 only): oct20_ghost.autofocus(k, shot_of_row, support_mask(|b0 image|))['img_after'] "
        "(per-shot constant + readout-linear phase minimising ghost-region energy); not computed for test2 (ETL1: every line is its own excitation, "
        "a per-line correction has as many free phases as lines and overfits); same ROI and background regions. Uncorrected volumes are the primary numbers. "
        "ADC (10^-3 mm^2/s) = ln(S_ref/S_b)/(b - b_ref) with nominal b and the noise-floor-corrected ROI amplitude S, reference = the scan's b0 (b10 for test0b) "
        "uncorrected, high-b either uncorrected or autofocus-corrected; test2 uses test0i b0 as a cross-scan reference. "
        "VALIDATION: the same automatic method applied to Oct 12 iA/iE/iF centre slices (b10 reference) and EPI-invivoA b0; compared with the stored "
        "oct12_roi_masks.npz iv_brain mask (Dice) and with the reported SNRs. "
        "NOTE: only COMPLETE volumes are analysed (oct20_common.acquired_volumes). test1 volume 3 (b4000, Delta25) is a partial acquisition "
        "(navigator + 3 of 8 imaging shots, scan stopped; k-space centre row missing) and is excluded: no SNR/ADC for it (not quantitative)."
    )
    result = dict(
        methods=methods, parameters=dict(mask=MASK_PARAMS, noise_rows="4:124", fse_noise_cols_left="2:14", fse_noise_cols_right="115:127",
                                         epi_noise_cols_left_native="2:16", epi_noise_cols_right_native="152:166", high_b_threshold=HIGH_B,
                                         rayleigh_mean_over_std=RAYLEIGH_MEAN_OVER_STD),
        partial_volumes_excluded={t: [int(i) for i in np.flatnonzero(c.partial_volumes(t))] for t in c.TAGS if c.partial_volumes(t).any()},
        masks=mask_info, motion_b0_masks=motion, test2_alignment=t2_align, validation_oct12=validation,
        mask_sensitivity_b0_snr=dict(variants=sens, summary_range_across_today_scans=sens_sum, mean_relative_change_vs_default=rel),
        b6000_autofocus_energy_in_masks=seed, autofocus_meta={f"{t}_v{v}": m for (t, v), m in af_meta.items()},
        rows=rows, oct12_rows=o12rows, adc=adc_rows, adc_oct12_reference=adc_oct12, comparisons=comparisons,
        stored_oct12_adc_reference_from_oct12_roi_results_json="docs/data/oct12_roi_results.json (adc_nom): iA b10->b6000 x/y/z 0.401/0.415/0.422; iE y 0.407; iF y 0.410; EPI x/y/z 0.422/0.430/0.448",
        runtime_s=time.time() - t_start)
    OUT_JSON.write_text(json.dumps(jsonable(result), indent=1), encoding="utf-8")

    make_figures(scans, masks, b0img, epi_masks, epi_mag, epi_128, epi_sl, corrected, o12_masks, iv_stored, epi12_stored, e12, esl, rows)
    print("wrote", OUT_CSV, OUT_JSON, OUT_NPZ, "runtime %.0fs" % (time.time() - t_start))


# ------------------------------------------------------------------------------------------- figures
def _panel(ax, img, mask=None, title="", noise=None, extra_contour=None, gamma=0.5, crop=None, vmax=None):
    ref = np.percentile(ndi.gaussian_filter(img, 1.0), 99.5) if vmax is None else vmax
    ax.imshow((np.asarray(img) / ref).clip(0, 1) ** gamma, cmap="gray", interpolation="nearest")
    if mask is not None:
        ax.contour(mask.astype(float), [0.5], colors="r", linewidths=1.0)
    if extra_contour is not None:
        ax.contour(extra_contour.astype(float), [0.5], colors="m", linewidths=1.0, linestyles="--")
    if noise is not None:
        for (c0, c1) in noise:
            ax.add_patch(plt.Rectangle((c0 - 0.5, 3.5), c1 - c0, 120, fill=False, ec="cyan", lw=0.8, ls="--"))
    ax.set_title(title, fontsize=8)
    if crop is not None:
        ax.set_xlim(crop[2], crop[3])
        ax.set_ylim(crop[1], crop[0])
    ax.set_xticks([])
    ax.set_yticks([])


def make_figures(scans, masks, b0img, epi_masks, epi_mag, epi_128, epi_sl, corrected, o12_masks, iv_stored, epi12_stored, e12, esl, rows):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    snr = {(r["scan"], r["volume"], r["image_variant"], r["grid"]): r for r in rows}
    fse_noise = [(2, 14), (115, 127)]
    s_iA, s_iF = o12.load("iA"), o12.load("iF")
    panels = []
    for t in TAGS_MASKED:
        r = snr[(t, scans[t]["ref_v"], "uncorrected", "128x128")]
        panels.append((b0img[t], masks[t], f"{t} b0 (TE{r['TE_ms']:.0f}/TR{r['TR_ms']:.0f}, RX{r['rx_gain']})\n{masks[t].sum()} px  SNR {r['snr']:.1f}  sigma {r['sigma']:.4f}", fse_noise, None))
    I2 = np.abs(scans["test2"]["imc"][0])
    r2 = snr[("test2", 0, "uncorrected", "128x128")]
    panels.append((I2, masks["test0i"], f"test2 b6000 (ETL1, no b0) + test0i mask\nSNR {r2['snr']:.1f} sigma {r2['sigma']:.4f}", fse_noise, None))
    re_ = snr[("EPI", 0, "uncorrected", "128x168 native")]
    panels.append((epi_mag[0, epi_sl], epi_masks["EPI_native"], f"EPI b0 native 128x168\n{epi_masks['EPI_native'].sum()} px SNR {re_['snr']:.1f}", [(2, 16), (152, 166)], None))
    re2 = snr[("EPI", 0, "uncorrected", "128x128 (168->128 read resample; sigma on native)")]
    panels.append((epi_128[0, epi_sl], epi_masks["EPI_128"], f"EPI b0 resampled 128x128\n{epi_masks['EPI_128'].sum()} px SNR {re2['snr']:.1f}", [(2, 12), (116, 126)], None))
    panels.append((s_iA["img"][0, 3], o12_masks["iA"], f"VALIDATION Oct12 iA b10: auto (red) vs stored (magenta)\nDice {dice(o12_masks['iA'], iv_stored):.3f}", fse_noise, iv_stored))
    panels.append((s_iF["img"][0, 3], o12_masks["iF"], f"VALIDATION Oct12 iF b10: auto vs stored\nDice {dice(o12_masks['iF'], iv_stored):.3f}", fse_noise, iv_stored))
    panels.append((e12["img"][0, esl], o12_masks["epiA_128"], f"VALIDATION Oct12 EPI-invivoA b0 (128): auto vs stored\nDice {dice(o12_masks['epiA_128'], epi12_stored):.3f}", [(2, 12), (116, 126)], epi12_stored))
    ncol = 5
    nrow = int(np.ceil(len(panels) / ncol))
    fig, axs = plt.subplots(nrow, ncol, figsize=(4.6 * ncol, 4.6 * nrow))
    for ax in axs.ravel():
        ax.axis("off")
    for ax, (img, m, title, noise, extra) in zip(axs.ravel(), panels):
        ax.axis("on")
        _panel(ax, img, m, title, noise, extra)
    fig.suptitle("Brain ROI QC, 2026-10-20 centre slices (gamma 0.5; red = ROI after 1-px erosion; cyan dashed = readout-side noise columns used for sigma; magenta = Oct 12 stored mask)", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "brain_roi_qc.png", dpi=75)
    plt.close(fig)

    # zoom on the head
    fig, axs = plt.subplots(3, 5, figsize=(4.4 * 5, 3.4 * 3))
    for ax in axs.ravel():
        ax.axis("off")
    zp = [(i, m, t, n, e) for (i, m, t, n, e) in panels]
    for ax, (img, m, title, noise, extra) in zip(axs.ravel(), zp):
        ax.axis("on")
        crop = (35, 100, 20, 110) if img.shape[1] == 128 else (35, 100, 25, 145)
        _panel(ax, img, m, title.split("\n")[0], None, extra, crop=crop)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "brain_roi_qc_zoom.png", dpi=75)
    plt.close(fig)

    # corrected b6000 images with the b0 mask
    keys = sorted(corrected, key=lambda k: (c.TAGS.index(k[0]), k[1]))
    fig, axs = plt.subplots(3, 5, figsize=(4.4 * 5, 3.6 * 3))
    for ax in axs.ravel():
        ax.axis("off")
    for ax, (t, v) in zip(axs.ravel(), keys):
        ax.axis("on")
        r = snr[(t, v, "autofocus_corrected", "128x128")]
        Ic = np.abs(corrected[(t, v)])
        _panel(ax, Ic, masks[t], f"{t} v{v} b{r['b_nominal_s_mm2']:.0f} D{r['Delta_ms']:.0f} corrected\nSNR {r['snr']:.1f} (uncorr {snr[(t, v, 'uncorrected', '128x128')]['snr']:.1f})",
               None, None, gamma=0.7, crop=(25, 110, 15, 115), vmax=np.percentile(Ic[masks[t]], 99.5))
    fig.tight_layout()
    fig.savefig(FIG_DIR / "brain_roi_qc_b6000.png", dpi=75)
    plt.close(fig)


if __name__ == "__main__":
    main()
