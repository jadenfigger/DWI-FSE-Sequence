"""3 November 2026: SNR, diffusion decay, ADC per Delta, ghosting, navigator echoes and comparisons with 29 Oct / 20 Oct.

Run from the repository root:   python docs/data/nov03_invivo.py
(first run with --effective-b to cache the local-PPL effective b; it takes ~30 s for all three scans)

Scans: testDa (water phantom), testD and testE (in-vivo rat brain), all nav_on 1 / ETL 16 / 144 raw views, surface coil.
Images are the plain centric FFT (nov03_common.images, identical to the recon's `_uncorrected.nii.gz`); the recon's
corrected NIfTI (b0 navigator per-echo phase + image-based per-shot phase) is used only to measure what that
correction changes.

Outputs
    docs/data/nov03_volumes.csv        one row per volume of testDa / testD / testE: b, Delta, direction, effective b,
                                       cortex-box and whole-brain SNR, GEF (own, plain FFT and recon-corrected), recon QA
    docs/data/nov03_cortex_snr.csv     cortex-box table per (b, Delta) for testD / testE (plain and recon-corrected)
    docs/data/nov03_brain_snr.csv      the same with the whole-brain ROI
    docs/data/nov03_navigator.csv      noise-corrected volume-navigator envelopes per (scan, b, Delta), with tm4
    docs/data/nov03_testD_vs_past.csv  testD against tm4 and 20 Oct test0/c/d/e/f/test1/test0g/h
    docs/data/nov03_summary.json       everything else (ADC fits, Delta comparison, phantom, FID, vendor T2)
    docs/figures/physical_scanner_2026-11-03/*.png

SNR conventions (as 29 Oct): cortex box rows 49-53 x cols 67-76, noise box rows 49-53 x cols 113-122,
sigma = sqrt(mean(I_noise^2)/2), S = sqrt(max(mean(I^2) - 2 sigma^2, 0)); powder SNR = S_powder sqrt(n) / mean sigma
with S_powder^2 = mean over directions of the S^2 estimates. Whole-brain: oct20_snr.brain_mask on the mean b0 and
oct20_snr.measure (sigma from both readout-side strips). GEF: oct20_ghost.ghost_metrics with the head support of the
mean b0.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "scanner/recon"))
import nov03_common as c  # noqa: E402
import oct29_common as c29  # noqa: E402
import oct20_common as c20  # noqa: E402
import oct20_ghost as g  # noqa: E402
import oct20_snr as s20  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

FIG = c.FIG
OUT_VOL = HERE / "nov03_volumes.csv"
OUT_CORTEX = HERE / "nov03_cortex_snr.csv"
OUT_BRAIN = HERE / "nov03_brain_snr.csv"
OUT_NAV = HERE / "nov03_navigator.csv"
OUT_PAST = HERE / "nov03_testD_vs_past.csv"
OUT_JSON = HERE / "nov03_summary.json"
SHELLS = [0, 1000, 2500, 4000, 6000]
DELTAS = [15, 40]
# Same boxes as 29 October (oct29_invivo.py). Today's dorsal cortical surface is at row ~46.5 (tm4: ~46.8) and the
# midline at col ~57-59, the right lateral brain edge at col ~80, so the box sits on the same anatomy: 2.5-6.5 px
# (0.8-2.0 mm) below the surface, 8-19 px right of the midline. The noise box is outside the head on both days.
CORTEX_ROWS, CORTEX_COLS = slice(49, 54), slice(67, 77)
NOISE_BOX_ROWS, NOISE_BOX_COLS = slice(49, 54), slice(113, 123)
# 20 October: the brain sits ~5 px lower; the 29 Oct report used rows 55-59 x cols 64-73 for test1. The rows for the
# other 20 Oct scans follow each scan's own dorsal surface (surface_row + 3 ... + 7), cols 64-73 throughout.
OCT20_COLS = slice(64, 74)
TM4_CORTEX_B0, TM4_BRAIN_B0 = 27.1, 18.0          # 29 Oct report (recovered tm4, mean of 12 b0)
EXPECTED_CORTEX_B0 = (100, 125)                    # 29 Oct projection for a normal setup at these settings
TX_HISTORY = {"2026-10-12 in vivo": -197, "2026-10-20 in vivo": -202, "2026-10-29 in vivo (tm4)": -161}


# ------------------------------------------------------------------------------------------- estimators
def box_snr(img, rows=CORTEX_ROWS, cols=CORTEX_COLS, noise_rows=NOISE_BOX_ROWS, noise_cols=NOISE_BOX_COLS, sigma=None):
    """(S^2 estimate, sigma, SNR): sigma = sqrt(mean(I_noise^2)/2), S = sqrt(max(mean(I_ROI^2) - 2 sigma^2, 0))."""
    sig = float(np.sqrt(np.mean(img[noise_rows, noise_cols].astype(float) ** 2) / 2)) if sigma is None else sigma
    s2 = float(np.mean(img[rows, cols].astype(float) ** 2) - 2 * sig ** 2)
    return s2, sig, np.sqrt(max(s2, 0.0)) / sig


def surface_row(im, cols=slice(64, 78)):
    """Dorsal cortical surface: first row where the column-averaged smoothed profile reaches half its maximum."""
    from scipy import ndimage as ndi
    prof = ndi.gaussian_filter(np.asarray(im, float), 1)[:, cols].mean(1)
    i = int(np.argmax(prof[:90]))
    half = prof[i] / 2
    j = int(np.flatnonzero(prof[:i] < half)[-1])
    return j + (half - prof[j]) / (prof[j + 1] - prof[j])


def vectors(tag_rows):
    return np.array([[r["x"], r["y"], r["z"]] for r in tag_rows]) / 1000.0


def scan_arrays(tag):
    p = c.protocol(tag)
    R = c.rows(tag)
    b = np.array(p["b_per_volume"], float)
    D = np.array([r["big_delta_us"] / 1000 for r in R])
    eb = c.effective_b(tag)
    return p, R, b, D, vectors(R), (np.array(eb["eff_b"]) if eb else None), eb


def recon_corrected(tag):
    """Recon's corrected magnitude (volumes, PE, RO): the NIfTI is (RO, PE, 1, volumes)."""
    import nibabel as nib
    V = nib.load(str(c.recon_file(tag, ".nii.gz"))).get_fdata()
    return np.transpose(V[:, :, 0, :], (2, 1, 0)).astype(np.float32)


def recon_qa(tag):
    return json.loads(c.recon_file(tag, "_phase_qa.json").read_text().replace("NaN", "null"))


def shell_table(b, D, S2, sig, snr, S0, shells=SHELLS, deltas=DELTAS):
    rows = []
    for bb in shells:
        for d in ([None] if bb == 0 else deltas + [None]):
            sel = (b == bb) if d is None else ((b == bb) & (D == d))
            n = int(sel.sum())
            if n == 0:
                continue
            Sp = np.sqrt(max(S2[sel].mean(), 0.0))
            rows.append(dict(b=bb, Delta_ms=("all" if d is None else d), n=n,
                             snr_per_direction_mean=float(snr[sel].mean()),
                             snr_per_direction_sd=float(snr[sel].std(ddof=1)) if n > 1 else float("nan"),
                             powder_snr=float(Sp * np.sqrt(n) / sig[sel].mean()), S_over_S0=float(Sp / S0)))
    return rows


def write_csv(path, rows):
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(float(v), 6) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})


def fit_decay(bv, Sp):
    """Mono-exponential 0-2500 (first 3 points) and DKI 0-6000 on powder S; b in ms/um^2, ADC in um^2/ms."""
    bv, Sp = np.asarray(bv, float), np.asarray(Sp, float)
    mono = np.linalg.lstsq(np.vstack([np.ones(3), -bv[:3]]).T, np.log(Sp[:3]), rcond=None)[0]
    dki = np.linalg.lstsq(np.vstack([np.ones(len(bv)), -bv, bv ** 2 / 6]).T, np.log(Sp), rcond=None)[0]
    return dict(mono_0_2500=float(mono[1]), dki_D=float(dki[1]), dki_K=float(dki[2] / dki[1] ** 2),
                two_point={str(int(round(x * 1000))): float(-np.log(Sp[i] / Sp[0]) / (bv[i] - bv[0]))
                           for i, x in enumerate(bv) if i})


# ------------------------------------------------------------------------------------------- per-scan measurements
def measure_scan(tag, I, Icorr, b, D, vec, eb, mask, support, qa):
    rows = []
    for v in range(len(b)):
        s2, sig_box, snr_box = box_snr(I[v])
        m = s20.measure(I[v], mask)
        gm = g.ghost_metrics(I[v], support)
        gc = g.ghost_metrics(Icorr[v], support)
        s2c, sigc, snrc = box_snr(Icorr[v])
        q = qa[v]
        rows.append(dict(scan=tag, volume=v + 1, b=b[v], Delta_ms=D[v], gx=vec[v, 0], gy=vec[v, 1], gz=vec[v, 2],
                         b_eff=(eb[v] if eb is not None else float("nan")),
                         cortex_S2=s2, cortex_sigma=sig_box, cortex_snr=snr_box,
                         brain_sigma=m["sigma"], brain_S=m["S"], brain_snr=m["snr"],
                         brain_S2=m["roi_rms"] ** 2 - 2 * m["sigma"] ** 2,
                         gef_plain=gm["gef"], gef_corrected=gc["gef"],
                         cortex_S2_corrected=s2c, cortex_sigma_corrected=sigc, cortex_snr_corrected=snrc,
                         recon_gef_uncorrected=q["GEF_uncorrected"], recon_gef_echo_phase=q["GEF_echo_phase"],
                         recon_gef_final=q["GEF_final"], recon_image_shot_applied=q["ImageShotApplied"],
                         recon_image_shot_residual_sd_deg=q["ImageShotResidualSD_deg"]))
    return rows


# ------------------------------------------------------------------------------------------- navigator envelopes
def nav_rows_from_csv(tag):
    """Volume-navigator echoes per experiment: noise-corrected amplitude sqrt(max(l2^2 - NoiseL2^2, 0)) / echo-1."""
    by = {}
    for r in csv.DictReader(c.recon_file(tag, "_navigator_echoes.csv").open()):
        if r["kind"] != "volume":
            continue
        by.setdefault(int(r["Experiment"]), []).append(r)
    out = {}
    for e, rr in by.items():
        rr.sort(key=lambda r: int(r["index"]))
        l2 = np.array([float(r["l2"]) for r in rr])
        n2 = float(rr[0]["NoiseL2"]) ** 2
        a = np.sqrt(np.clip(l2 ** 2 - n2, 0, None))
        out[e] = dict(amp=a / a[0], l2=l2, noise_l2=np.sqrt(n2), phase=np.array([float(r["phase_deg"]) for r in rr]),
                      echo1_over_noise=float(l2[0] / np.sqrt(n2)))
    return out


def tm4_nav_envelopes():
    """tm4 recovered volume-navigator train (stream TR 0 = 16 unencoded echoes), same L2 / noise convention as the recon
    (noise from the readout edges of PE rows 4-7 / 120-123, since rows 0-3 / 124-127 were never acquired)."""
    import bare_bones_recon_fse as recon
    st = c29.stream("tm4")
    p = c29.protocol("tm4")
    out = []
    for v in range(p["volumes"]):
        nav = st[v, 0]
        l2 = np.linalg.norm(nav, axis=1)
        k = c29.recovered_kspace("tm4", v)
        n2 = recon.noise_l2(k[4:124]) ** 2
        a = np.sqrt(np.clip(l2 ** 2 - n2, 0, None))
        out.append(a / a[0])
    return np.array(out)


def cpmg_phase_analysis(rows_E):
    """Echo-3+ loss versus the echo-2 phase of the volume navigator (DC-sample phase relative to echo 1, from the recon
    CSV), and the reproducibility of that phase for the same (b, Delta, direction) row in tm4 (recovered stream)."""
    nv = nav_rows_from_csv("testE")
    vol = [int(r["volume"]) for r in rows_E]
    ph2 = np.array([nv[v]["phase"][1] for v in vol])
    e2 = np.array([nv[v]["amp"][1] for v in vol])
    e3 = np.array([nv[v]["amp"][2] for v in vol])
    gef = np.array([r["gef_plain"] for r in rows_E])
    gef_f = np.array([r["recon_gef_final"] for r in rows_E])
    b = np.array([r["b"] for r in rows_E])
    D = np.array([r["Delta_ms"] for r in rows_E])
    st = c29.stream("tm4")
    key = {}
    for v, r in enumerate(c29.rows("tm4")):
        key.setdefault((r["b"], r["big_delta_us"], r["x"], r["y"], r["z"]), []).append(v)
    pairs = []
    for i, r in enumerate(rows_E):
        if r["b"] == 0:
            continue
        k = key.get((r["b"], r["Delta_ms"] * 1000, round(r["gx"] * 1000), round(r["gy"] * 1000), round(r["gz"] * 1000)))
        if not k:
            continue
        dc = st[k[0], 0].sum(1)
        pairs.append((r["b"], r["Delta_ms"], ph2[i], float(np.degrees(np.angle(dc[1] * np.conj(dc[0]))))))
    pr = np.array(pairs)
    dphi = np.abs(np.angle(np.exp(1j * np.radians(pr[:, 2] - pr[:, 3])), deg=True))
    lo_b = pr[:, 0] <= 2500
    rng = np.random.default_rng(0)
    perm = [np.median(np.abs(np.angle(np.exp(1j * np.radians(pr[lo_b, 2] - rng.permutation(pr[lo_b, 3]))), deg=True)))
            for _ in range(2000)]
    pos = b > 0
    low = pos & (e3 < 0.45)
    high = pos & (e3 >= 0.5)
    out = dict(
        corr_e3_cos_ph2=float(np.corrcoef(e3, np.cos(np.radians(ph2)))[0, 1]),
        e2_range=[float(e2.min()), float(e2.max())], e3_range=[float(e3.min()), float(e3.max())],
        e3_when_abs_ph2_lt_45=float(e3[np.abs(ph2) < 45].mean()), e3_when_abs_ph2_gt_135=float(e3[np.abs(ph2) > 135].mean()),
        n_abs_ph2_gt_90={f"D{d}": int(((np.abs(ph2) > 90) & (D == d) & pos).sum()) for d in DELTAS},
        n_abs_ph2_gt_90_by_b={f"b{bb}_D{d}": int(((np.abs(ph2) > 90) & (D == d) & (b == bb)).sum()) for bb in SHELLS[1:] for d in DELTAS},
        gef_plain_median_e3_lt_045=float(np.median(gef[low])), gef_plain_median_e3_ge_05=float(np.median(gef[high])),
        gef_final_median_e3_lt_045=float(np.median(gef_f[low])), gef_final_median_e3_ge_05=float(np.median(gef_f[high])),
        n_e3_lt_045=int(low.sum()), n_e3_ge_05=int(high.sum()),
        corr_gef_plain_e3=float(np.corrcoef(gef[pos], e3[pos])[0, 1]),
        tm4_pairs=len(pr), tm4_median_abs_dphi_b_le_2500=float(np.median(dphi[lo_b])), tm4_n_b_le_2500=int(lo_b.sum()),
        tm4_median_abs_dphi_b_le_2500_shuffled_mean=float(np.mean(perm)),
        tm4_shuffled_p=float(np.mean(np.array(perm) <= np.median(dphi[lo_b]))),
        tm4_median_abs_dphi_b_ge_4000=float(np.median(dphi[~lo_b])))
    return out, dict(ph2=ph2, e3=e3, b=b, D=D, gef=gef, pairs=pr)


# ------------------------------------------------------------------------------------------- comparisons with past scans
def past_comparison(bD, ID, ID_corr_unused=None):
    """testD b0/b6000 against the same nominal measurement on earlier days. Returns rows and image panels."""
    rows, panels = [], []

    def add(label, day, b0img, hiimg, box_rows, box_cols, meta, b0_is_mean=False):
        mask = s20.brain_mask(b0img)
        sup = g.support_mask(b0img)
        m0, m1 = s20.measure(b0img, mask), s20.measure(hiimg, mask)
        s0, sig0, snr0 = box_snr(b0img, box_rows, box_cols)
        s1, sig1, snr1 = box_snr(hiimg, box_rows, box_cols)
        g1 = g.ghost_metrics(hiimg, sup)["gef"]
        g0 = g.ghost_metrics(b0img, sup)["gef"]
        S2b0 = m0["roi_rms"] ** 2 - 2 * m0["sigma"] ** 2
        S2b1 = m1["roi_rms"] ** 2 - 2 * m1["sigma"] ** 2
        rows.append(dict(scan=label, day=day, **meta, cortex_rows=f"{box_rows.start}-{box_rows.stop - 1}",
                         cortex_cols=f"{box_cols.start}-{box_cols.stop - 1}", b0_is_mean_of_volumes=b0_is_mean,
                         cortex_snr_b0=snr0, cortex_snr_b6000=snr1,
                         cortex_ratio=np.sqrt(max(s1, 0)) / np.sqrt(max(s0, 1e-30)),
                         brain_px=int(mask.sum()), brain_snr_b0=m0["snr"], brain_snr_b6000=m1["snr"],
                         brain_ratio=np.sqrt(max(S2b1, 0)) / np.sqrt(S2b0), gef_b0=g0, gef_b6000=g1))
        panels.append((label, b0img, hiimg, box_rows, box_cols, mask))

    def meta(p, vrow):
        return dict(TR_ms=p["tr_ms"], TE_ms=p["te_ms"], Delta_ms=vrow["big_delta_us"] / 1000,
                    direction=f"({vrow['x'] / 1000:+.3f},{vrow['y'] / 1000:+.3f},{vrow['z'] / 1000:+.3f})",
                    thickness_mm=p["thickness_mm"], n_slices=p["n_slices"], bandwidth_khz=p["bandwidth_hz"] / 1000,
                    rx_gain=p["rx_gain"], tx_gain=p["tx_gain"])

    p = c.protocol("testD")
    add("testD", "2026-11-03", ID[0], ID[1], CORTEX_ROWS, CORTEX_COLS, meta(p, c.rows("testD")[1]))
    # testE repeat of the same measurement: mean of its 4 b0 and its b6000/Delta40 volume along the same vector.
    pE, RE, bE, DE, vE, _, _ = scan_arrays("testE")
    IE = c.images("testE")[:, 0]
    k = [i for i, r in enumerate(RE) if r["b"] == 6000 and r["big_delta_us"] == 40000 and (r["x"], r["y"], r["z"]) == (-774, -191, 604)]
    add("testE (same row)", "2026-11-03", IE[bE == 0].mean(0), IE[k[0]], CORTEX_ROWS, CORTEX_COLS, meta(pE, RE[k[0]]), True)
    # tm4: exact match.
    p29 = c29.protocol("tm4")
    R29 = c29.rows("tm4")
    I29 = np.abs(c29.recovered_images_complex("tm4"))
    b29 = np.array(p29["b_per_volume"])
    k = [i for i, r in enumerate(R29) if r["b"] == 6000 and r["big_delta_us"] == 40000 and (r["x"], r["y"], r["z"]) == (-774, -191, 604)]
    add(f"tm4 vol {k[0] + 1}", "2026-10-29", I29[b29 == 0].mean(0), I29[k[0]], CORTEX_ROWS, CORTEX_COLS, meta(p29, R29[k[0]]), True)
    # 20 October.
    for t in ["test0", "test0c", "test0d", "test0e", "test0f", "test1", "test0g", "test0h"]:
        pp = c20.protocol(t)
        sl = pp["slice_offsets_mm"].index(0.0)
        I20 = c20.images(t)[:, sl]
        r0 = surface_row(I20[0])
        br = slice(55, 60) if t == "test1" else slice(int(round(r0 + 3)), int(round(r0 + 3)) + 5)
        add(f"10-20 {t}", "2026-10-20", I20[0], I20[1], br, OCT20_COLS, meta(pp, pp["b_rows"][1]))
    return rows, panels


# ------------------------------------------------------------------------------------------- phantom
def phantom(Da, ba):
    """testDa: b0 + b6000 (water at b6000 is ~e^-12 of b0: the b6000 volume is a noise image)."""
    I = Da
    left = np.r_[2:14]
    sig_b6000_all = float(np.sqrt(np.mean(I[1].astype(float) ** 2) / 2))
    bg = I[1].ravel()
    sig_b0_left = float(np.sqrt(np.mean(I[0][4:124][:, left].astype(float) ** 2) / 2))
    sig_b6000_left = float(np.sqrt(np.mean(I[1][4:124][:, left].astype(float) ** 2) / 2))
    sm = I[0]
    roi = sm > 0.5 * np.percentile(sm, 99.5)
    S0 = float(np.sqrt(max(np.mean(I[0][roi] ** 2) - 2 * sig_b6000_all ** 2, 0)))
    S2_hi = float(np.mean(I[1][roi] ** 2) - 2 * sig_b6000_all ** 2)
    n = int(roi.sum())
    # Upper bound on the b6000 signal: S^2 estimate + 2 standard errors of the mean of I^2 (noise only: var(I^2) = 4 sigma^4).
    s2_ub = max(S2_hi, 0) + 2 * 2 * sig_b6000_all ** 2 / np.sqrt(n)
    cols = np.flatnonzero(roi.any(0))
    rowsr = np.flatnonzero(roi.any(1))
    edge_col_profile = I[0][40:60, 120:128].mean(0) / sig_b6000_all
    nav = nav_rows_from_csv("testDa")
    return dict(
        sigma_b6000_whole_image=sig_b6000_all, sigma_b0_left_strip=sig_b0_left, sigma_b6000_left_strip=sig_b6000_left,
        b6000_mean_over_std=float(bg.mean() / bg.std()), roi_px=n, roi_cols=[int(cols.min()), int(cols.max())],
        roi_rows=[int(rowsr.min()), int(rowsr.max())], b0_S=S0, b0_snr_b6000_noise=S0 / sig_b6000_all,
        b0_snr_left_strip=S0 / sig_b0_left, b6000_S2_estimate=S2_hi, b6000_S_upper=float(np.sqrt(s2_ub)),
        adc_lower_bound_um2_ms=float(np.log(S0 / np.sqrt(s2_ub)) / 6.0),
        b0_right_edge_cols_120_127_over_sigma=edge_col_profile.round(1).tolist(),
        nav_b0=nav[1]["amp"].tolist(), nav_b6000_echo1_over_noise=nav[2]["echo1_over_noise"],
        nav_b0_echo1_over_noise=nav[1]["echo1_over_noise"])


# ------------------------------------------------------------------------------------------- FID and vendor T2
def fid_analysis():
    from get_mrd_3d4 import get_mrd_3d4
    from scipy.signal import find_peaks
    t = c.vendor_header("FID 84835")
    k, dims, _ = get_mrd_3d4(c.FID_MRD)
    f = k.reshape(-1).astype(complex)
    dwell = float(re.search(r":SAMPLE_PERIOD sample_period, (\d+)", t)[1]) / 10 * 1e-6
    n = f.size
    sig = float(np.std(f[-400:]) / np.sqrt(2))
    pad = 8
    F = np.fft.fftshift(np.fft.fft(f, n * pad))
    fr = np.fft.fftshift(np.fft.fftfreq(n * pad, dwell))
    m = np.abs(F)
    i = int(m.argmax())

    def fwhm(y):
        h = y[i] / 2
        lo = i - np.argmax(y[i::-1] < h)
        hi = i + np.argmax(y[i:] < h)
        return float(fr[hi] - fr[lo])
    phs = np.linspace(-np.pi, np.pi, 721)
    ph = phs[np.argmax([(F * np.exp(1j * q)).real[i - 50 * pad:i + 50 * pad].sum() for q in phs])]
    A = (F * np.exp(1j * ph)).real
    pk, _ = find_peaks(m, height=m[i] * 0.03, distance=20 * pad)
    a = np.abs(f)
    tt = np.arange(n) * dwell
    g_ = lambda name: (re.search(rf":VAR {name}, (-?\d+)", t) or [None, None])[1]
    return dict(ppl=t.splitlines()[0][5:], samples=n, dwell_us=dwell * 1e6, bandwidth_khz=1e-3 / dwell,
                acq_ms=n * dwell * 1e3, tr_ms=g_("tr"), p90_us=g_("p90"), p90_amp=g_("p90_amp"), rfcal=g_("rfcal"),
                chess_on=g_("chess_on"), slab_mm=float(re.search(r":SLICE_THICKNESS gs_var, -?\d+, ([\d.]+)", t)[1]),
                rx_gain=int(re.search(r":_ObserveReceiverGain (-?\d+)", t)[1]),
                tx_gain=int(re.search(r":_ObserveTransmitGain (-?\d+)", t)[1]),
                observe_frequency=re.search(r":OBSERVE_FREQUENCY (.*)", t)[1].strip(),
                peak_offset_hz=float(fr[i]), fwhm_magnitude_hz=fwhm(m), fwhm_absorption_hz=fwhm(A),
                fwhm_absorption_ppm=fwhm(A) / 400.0, zero_order_phase_deg=float(np.degrees(ph)),
                first_point_snr=float(a[0] / sig), t_half_ms=float(tt[np.argmax(a < 0.5 * a[0])] * 1e3),
                t_1e_ms=float(tt[np.argmax(a < a[0] / np.e)] * 1e3),
                side_peaks_hz_rel=[(round(float(fr[j])), round(float(m[j] / m[i]), 3)) for j in pk if j != i],
                _spectrum=(fr, m, A), _fid=(tt, a))


def vendor_t2_snr(path):
    """Brain SNR of a vendor-reconstructed series, per slice: sigma = sqrt(mean(corner^2)/2) (12% corners),
    S = sqrt(mean(I^2) - 2 sigma^2) in the bright-brain mask (smoothed > 0.5 x 99.5th percentile, largest component).
    Reproduces the 20/29 Oct figures (T2 116 / 12)."""
    import nibabel as nib
    from scipy import ndimage as ndi
    V = nib.load(str(path)).get_fdata()[..., 0]
    nx, ny, nz = V.shape
    cx, cy = int(nx * 0.12), int(ny * 0.12)
    out = []
    for z in range(nz):
        I = V[:, :, z]
        cor = np.concatenate([I[:cx, :cy].ravel(), I[-cx:, :cy].ravel(), I[:cx, -cy:].ravel(), I[-cx:, -cy:].ravel()])
        sig = np.sqrt(np.mean(cor ** 2) / 2)
        sm = ndi.gaussian_filter(I, 2)
        mk = sm > 0.5 * np.percentile(sm, 99.5)
        lab, n = ndi.label(mk)
        mk = lab == (1 + np.argmax(ndi.sum(mk, lab, range(1, n + 1))))
        out.append(dict(slice=z, snr=float(np.sqrt(max(np.mean(I[mk] ** 2) - 2 * sig ** 2, 0)) / sig),
                        mask_px=int(mk.sum()), corner_mean_over_std=float(cor.mean() / cor.std())))
    return dict(shape=list(V.shape), zooms=[float(x) for x in nib.load(str(path)).header.get_zooms()[:3]],
                per_slice=out, median_snr=float(np.median([o["snr"] for o in out])), volume=V)


def vendor_t2_protocol():
    t = c.vendor_header("T2 84837")
    v = lambda name: float(re.search(rf":VAR {name}, (-?[\d.]+)", t)[1])
    return dict(ppl=t.splitlines()[0][5:], tr_ms=v("tr"), te_ms=v("te"), esp_ms=v("esp"),
                etl=int(re.search(r":VIEWS_PER_SEGMENT views_per_seg, (\d+)", t)[1]),
                no_views=int(re.search(r":NO_VIEWS no_views, (\d+)", t)[1]), nav_on=int(v("nav_on")),
                no_samples=int(re.search(r":NO_SAMPLES no_samples, (\d+)", t)[1]),
                bandwidth=re.search(r':SAMPLE_PERIOD sample_period, \d+, \d+, "([^"]+)"', t)[1],
                slices=int(re.search(r":NO_SLICES no_slices, (\d+)", t)[1]),
                thickness_mm=float(re.search(r":SLICE_THICKNESS gs_var, -?\d+, ([\d.]+)", t)[1]),
                slice_offsets_mm=[float(x) for x in re.findall(r"\n, 0, 0, (-?[\d.]+)", t.split(":FOV_OFFSETS")[1].split(":VAR")[0])],
                chess_on=int(v("chess_on")), sat_on=int(v("sat_on")), averages=int(re.search(r":NO_AVERAGES no_averages, (\d+)", t)[1]),
                rx_gain=int(re.search(r":_ObserveReceiverGain (-?\d+)", t)[1]),
                tx_gain=int(re.search(r":_ObserveTransmitGain (-?\d+)", t)[1]))


# ------------------------------------------------------------------------------------------- main
def main():
    FIG.mkdir(parents=True, exist_ok=True)
    summary = dict(view_contract={}, cortex={}, brain={}, adc={}, delta={}, ghost={}, nav={}, image_shot={})
    for t in c.TAGS:
        vc = c.view_contract(t)
        summary["view_contract"][t] = dict(volumes_ok=sum(x["ok"] for x in vc), volumes=len(vc),
                                           filled_views=sum(x["filled"] for x in vc),
                                           expected_views=len(vc) * c.protocol(t)["no_views_raw"],
                                           noise_only_volumes=[x["volume"] for x in vc if x["noise_only"]],
                                           peak_not_ky0=[(x["volume"], x["img_peak_shot"], x["img_peak_echo"]) for x in vc if not x["img_peak_is_ky0"]],
                                           failures=[x for x in vc if not x["ok"]])

    allrows = []
    data = {}
    for t in ["testD", "testE"]:
        p, R, b, D, vec, eb, ebd = scan_arrays(t)
        I = c.images(t)[:, 0]
        Ic = recon_corrected(t)
        b0 = I[b == 0].mean(0)
        mask, support = s20.brain_mask(b0), g.support_mask(b0)
        rows = measure_scan(t, I, Ic, b, D, vec, eb, mask, support, recon_qa(t))
        allrows += rows
        data[t] = dict(p=p, R=R, b=b, D=D, vec=vec, eb=eb, I=I, Ic=Ic, mask=mask, support=support, rows=rows)
        summary["effective_b_source_" + t] = ebd["source"] if ebd else "not cached (run --effective-b)"
    # Phantom rows (cortex/brain boxes are meaningless there; kept for the GEF / QA columns).
    pa, Ra, ba, Dda, va, eba, _ = scan_arrays("testDa")
    Ia = c.images("testDa")[:, 0]
    qa = recon_qa("testDa")
    for v in range(len(ba)):
        allrows.append(dict(scan="testDa", volume=v + 1, b=ba[v], Delta_ms=Dda[v], gx=va[v, 0], gy=va[v, 1], gz=va[v, 2],
                            b_eff=(eba[v] if eba is not None else float("nan")),
                            recon_gef_uncorrected=qa[v]["GEF_uncorrected"], recon_gef_echo_phase=qa[v]["GEF_echo_phase"],
                            recon_gef_final=qa[v]["GEF_final"], recon_image_shot_applied=qa[v]["ImageShotApplied"],
                            recon_image_shot_residual_sd_deg=qa[v]["ImageShotResidualSD_deg"]))
    write_csv(OUT_VOL, [{k: v for k, v in r.items() if k not in ("cortex_S2", "brain_S2", "cortex_S2_corrected")} for r in allrows])

    # ---- SNR tables (testD single b0/b6000; testE per b, Delta) ----
    ctab, btab = [], []
    for t in ["testD", "testE"]:
        d = data[t]
        rr = d["rows"]
        b, D = d["b"], d["D"]
        f = lambda k: np.array([r[k] for r in rr], float)
        for variant, s2k, sk, nk in [("plain", "cortex_S2", "cortex_sigma", "cortex_snr"),
                                     ("recon-corrected", "cortex_S2_corrected", "cortex_sigma_corrected", "cortex_snr_corrected")]:
            S2, sig, snr = f(s2k), f(sk), f(nk)
            S0 = np.sqrt(S2[b == 0].mean())
            for r in shell_table(b, D, S2, sig, snr, S0, deltas=[40] if t == "testD" else DELTAS):
                ctab.append(dict(scan=t, image=variant, **r))
        S2, sig, snr = f("brain_S2"), f("brain_sigma"), f("brain_snr")
        S0 = np.sqrt(S2[b == 0].mean())
        for r in shell_table(b, D, S2, sig, snr, S0, deltas=[40] if t == "testD" else DELTAS):
            btab.append(dict(scan=t, image="plain", mask_px=int(d["mask"].sum()), **r))
        d["S0_cortex"], d["S0_brain"] = float(np.sqrt(f("cortex_S2")[b == 0].mean())), float(S0)
    write_csv(OUT_CORTEX, ctab)
    write_csv(OUT_BRAIN, btab)
    summary["cortex"]["table"] = ctab
    summary["brain"]["table"] = btab

    # b0 stability and SNR vs expectation.
    dE = data["testE"]
    b0v = np.flatnonzero(dE["b"] == 0)
    summary["cortex"]["testE_b0_per_volume"] = [dE["rows"][v]["cortex_snr"] for v in b0v]
    summary["brain"]["testE_b0_per_volume"] = [dE["rows"][v]["brain_snr"] for v in b0v]
    summary["cortex"]["testE_b0_S_per_volume"] = [float(np.sqrt(dE["rows"][v]["cortex_S2"])) for v in b0v]
    summary["cortex"]["testE_b0_volumes"] = (b0v + 1).tolist()
    summary["cortex"]["testD_b0"] = data["testD"]["rows"][0]["cortex_snr"]
    summary["brain"]["testD_b0"] = data["testD"]["rows"][0]["brain_snr"]
    summary["cortex"]["tm4_b0"] = TM4_CORTEX_B0
    summary["brain"]["tm4_b0"] = TM4_BRAIN_B0
    summary["cortex"]["expected_b0_range"] = EXPECTED_CORTEX_B0
    summary["sigma"] = dict(testD_box=data["testD"]["rows"][0]["cortex_sigma"], testD_strips=data["testD"]["rows"][0]["brain_sigma"],
                            testE_box_mean=float(np.mean([r["cortex_sigma"] for r in dE["rows"]])),
                            testE_strips_mean=float(np.mean([r["brain_sigma"] for r in dE["rows"]])))
    summary["gains"] = {t: dict(rx=c.protocol(t)["rx_gain"], tx=c.protocol(t)["tx_gain"]) for t in c.TAGS}
    summary["gains"]["tx_history"] = TX_HISTORY

    # ---- testE vs tm4, same 6 directions / b / Delta ----
    summary["tm4_same_rows"] = tm4_same_rows(dE)

    # ---- decay and ADC per Delta (testE) ----
    for roi, s2k in [("cortex", "cortex_S2"), ("brain", "brain_S2")]:
        S2 = np.array([r[s2k] for r in dE["rows"]])
        b, D, eb = dE["b"], dE["D"], dE["eb"]
        S0 = np.sqrt(S2[b == 0].mean())
        for d in DELTAS:
            Sp, bn, be = [], [], []
            for bb in SHELLS:
                sel = (b == 0) if bb == 0 else ((b == bb) & (D == d))
                Sp.append(np.sqrt(max(S2[sel].mean(), 0.0)))
                bn.append(bb / 1000)
                be.append((eb[sel].mean() if eb is not None else np.nan) / 1000)
            Sp = np.array(Sp)
            per = (b == 1000) & (D == d)
            a_nom = -np.log(np.sqrt(np.clip(S2[per], 1e-30, None)) / S0) / 1.0
            a_eff = -np.log(np.sqrt(np.clip(S2[per], 1e-30, None)) / S0) / ((eb[per] - eb[b == 0].mean()) / 1000) if eb is not None else a_nom * np.nan
            summary["adc"][f"{roi}_D{d}"] = dict(
                S_over_S0=(Sp / Sp[0]).tolist(), b_eff_shell_mean=[x * 1000 for x in be],
                nominal=fit_decay(bn, Sp), effective=fit_decay(be, Sp) if eb is not None else None,
                b1000_per_direction_nominal=dict(mean=float(a_nom.mean()), sem=float(a_nom.std(ddof=1) / np.sqrt(a_nom.size))),
                b1000_per_direction_effective=dict(mean=float(a_eff.mean()), sem=float(a_eff.std(ddof=1) / np.sqrt(a_eff.size))))
        # Paired Delta15 - Delta40 per direction (same 6 vectors at both Delta), per shell.
        key = lambda r: (r["gx"], r["gy"], r["gz"])
        pairs = {}
        for v, r in enumerate(dE["rows"]):
            if r["b"] > 0:
                pairs.setdefault((r["b"], key(r)), {})[r["Delta_ms"]] = v
        for bb in SHELLS[1:]:
            diffs_n, diffs_e, ratio = [], [], []
            for (b_, _), dd in pairs.items():
                if b_ != bb or set(dd) != {15.0, 40.0}:
                    continue
                s15, s40 = np.sqrt(max(S2[dd[15.0]], 1e-30)), np.sqrt(max(S2[dd[40.0]], 1e-30))
                ratio.append(s15 / s40)
                diffs_n.append(-np.log(s15 / S0) / (bb / 1000) + np.log(s40 / S0) / (bb / 1000))
                if eb is not None:
                    e0 = eb[b == 0].mean()
                    diffs_e.append(-np.log(s15 / S0) / ((eb[dd[15.0]] - e0) / 1000) + np.log(s40 / S0) / ((eb[dd[40.0]] - e0) / 1000))
            sem = lambda x: float(np.std(x, ddof=1) / np.sqrt(len(x)))
            summary["delta"][f"{roi}_b{bb}"] = dict(
                n_pairs=len(ratio), S15_over_S40_mean=float(np.mean(ratio)), S15_over_S40_sem=sem(ratio),
                adc_diff_nominal_mean=float(np.mean(diffs_n)), adc_diff_nominal_sem=sem(diffs_n),
                adc_diff_effective_mean=float(np.mean(diffs_e)) if diffs_e else None,
                adc_diff_effective_sem=sem(diffs_e) if diffs_e else None)

    # ---- ghosting by Delta and the per-shot correction (testE) ----
    for bb in SHELLS:
        for d in ([None] if bb == 0 else DELTAS):
            sel = [r for r in dE["rows"] if r["b"] == bb and (d is None or r["Delta_ms"] == d)]
            med = lambda k: float(np.nanmedian([np.nan if r[k] is None else r[k] for r in sel]))
            Sp_plain = np.sqrt(max(np.mean([r["cortex_S2"] for r in sel]), 0))
            Sp_corr = np.sqrt(max(np.mean([r["cortex_S2_corrected"] for r in sel]), 0))
            summary["ghost"][f"b{bb}" + ("" if d is None else f"_D{d}")] = dict(
                n=len(sel), gef_plain_median=med("gef_plain"), gef_corrected_median=med("gef_corrected"),
                recon_gef_uncorrected_median=med("recon_gef_uncorrected"), recon_gef_echo_phase_median=med("recon_gef_echo_phase"),
                recon_gef_final_median=med("recon_gef_final"),
                image_shot_applied=int(sum(bool(r["recon_image_shot_applied"]) for r in sel)),
                residual_sd_deg_median=med("recon_image_shot_residual_sd_deg"),
                cortex_powder_S_corrected_over_plain=float(Sp_corr / Sp_plain) if Sp_plain > 0 else None)

    # ---- navigator envelopes ----
    navrows = []
    for t in ["testDa", "testD", "testE"]:
        nv = nav_rows_from_csv(t)
        p, R, b, D, vec, eb, _ = scan_arrays(t)
        for bb in SHELLS:
            for d in ([None] if bb == 0 else DELTAS):
                sel = [v for v in range(len(b)) if b[v] == bb and (bb == 0 or D[v] == d)]
                if not sel:
                    continue
                A = np.array([nv[v + 1]["amp"] for v in sel])
                navrows.append(dict(scan=t, b=bb, Delta_ms=("—" if bb == 0 else d), n=len(sel),
                                    echo1_over_noise_l2=float(np.mean([nv[v + 1]["echo1_over_noise"] for v in sel])),
                                    **{f"e{i + 1}": float(A[:, i].mean()) for i in range(16)},
                                    **{f"e{i + 1}_sd": float(A[:, i].std()) for i in (1, 2, 3)}))
    tmA = tm4_nav_envelopes()
    p29 = c29.protocol("tm4")
    R29 = c29.rows("tm4")
    b29 = np.array(p29["b_per_volume"])
    D29 = np.array([r["big_delta_us"] / 1000 for r in R29])
    dirs6 = {tuple(r) for r in (dE["vec"][dE["b"] > 0] * 1000).round().astype(int).tolist()}
    for bb in SHELLS:
        for d in ([None] if bb == 0 else [15, 25, 40]):
            for subset in (["all"] if bb == 0 else ["all", "testE 6"]):
                sel = [v for v in range(len(b29)) if b29[v] == bb and (bb == 0 or D29[v] == d)
                       and (subset == "all" or (R29[v]["x"], R29[v]["y"], R29[v]["z"]) in dirs6)]
                A = tmA[sel]
                navrows.append(dict(scan="tm4" + ("" if subset == "all" else " (testE dirs)"), b=bb,
                                    Delta_ms=("—" if bb == 0 else d), n=len(sel),
                                    **{f"e{i + 1}": float(A[:, i].mean()) for i in range(16)},
                                    **{f"e{i + 1}_sd": float(A[:, i].std()) for i in (1, 2, 3)}))
    write_csv(OUT_NAV, navrows)
    summary["nav"]["rows"] = navrows
    summary["cpmg_phase"], cp = cpmg_phase_analysis(dE["rows"])

    # ---- testD vs past ----
    past, panels = past_comparison(data["testD"]["b"], data["testD"]["I"])
    write_csv(OUT_PAST, past)
    summary["past"] = past

    # ---- phantom, FID, vendor T2 ----
    summary["phantom"] = phantom(Ia, ba)
    fid = fid_analysis()
    summary["fid"] = {k: v for k, v in fid.items() if not k.startswith("_")}
    t2 = {"2026-11-03 T2 84837": vendor_t2_snr(c.T2_NII),
          "2026-10-20 T2 83987": vendor_t2_snr(c.EXP / "T2_10-20-2026/83987_grp1.nii.gz"),
          "2026-10-20 T1 83988": vendor_t2_snr(c.EXP / "T1_10-20-2026/83988_grp1.nii.gz"),
          "2026-10-29 T2 84459": vendor_t2_snr(c29.T2_NII),
          "2026-10-29 T1 84457": vendor_t2_snr(c29.T1_NII)}
    summary["vendor"] = {k: {kk: vv for kk, vv in v.items() if kk != "volume"} for k, v in t2.items()}
    summary["vendor_t2_protocol"] = vendor_t2_protocol()
    summary["chronology_min"] = c.minutes_from_first()
    summary["start_ticks"] = c.all_start_ticks()
    OUT_JSON.write_text(json.dumps(summary, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))

    figures(data, Ia, panels, navrows, fid, t2, summary)
    cpmg_figure(cp)
    return summary


def cpmg_figure(cp):
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.4))
    for d, col, mk in [(15, "C3", "s"), (40, "C0", "o")]:
        s = (cp["D"] == d) & (cp["b"] > 0)
        ax[0].scatter(cp["ph2"][s], cp["e3"][s], s=12 + cp["b"][s] / 150, c=col, marker=mk, alpha=0.8, label=f"Δ{d} (size ∝ b)")
        ax[2].scatter(cp["e3"][s], cp["gef"][s], s=12 + cp["b"][s] / 150, c=col, marker=mk, alpha=0.8, label=f"Δ{d}")
    s = cp["b"] == 0
    ax[0].scatter(cp["ph2"][s], cp["e3"][s], c="k", marker="*", s=60, label="b0")
    x = np.linspace(-180, 180, 361)
    ax[0].plot(x, 0.37 + 0.19 * np.cos(np.radians(x)), "k:", lw=0.8, label="0.37 + 0.19 cos φ₂ (guide)")
    ax[0].set_xlabel("echo-2 phase φ₂ relative to echo 1 (deg)"); ax[0].set_ylabel("echo 3 / echo 1")
    ax[0].set_title("testE volume navigator: echo-3 loss vs φ₂", fontsize=10); ax[0].legend(fontsize=7)
    pr = cp["pairs"]
    for lo, col, lab in [(True, "C2", "b ≤ 2500"), (False, "0.6", "b ≥ 4000 (tm4 SNR ≤ 3)")]:
        s = (pr[:, 0] <= 2500) == lo
        ax[1].scatter(pr[s, 3], pr[s, 2], c=col, s=18, label=lab)
    ax[1].plot([-180, 180], [-180, 180], "k:", lw=0.8)
    ax[1].set_xlabel("tm4 (29 Oct) φ₂, same row (deg)"); ax[1].set_ylabel("testE (3 Nov) φ₂ (deg)")
    ax[1].set_title("same (b, Δ, direction) row on two days", fontsize=10); ax[1].legend(fontsize=7)
    ax[2].set_xlabel("echo 3 / echo 1"); ax[2].set_ylabel("GEF, plain FFT"); ax[2].legend(fontsize=7)
    ax[2].set_title("ghosting vs echo-3 loss (b > 0)", fontsize=10)
    plt.tight_layout()
    plt.savefig(FIG / "cpmg_phase.png", dpi=100)
    plt.close()


def tm4_same_rows(dE):
    """Cortex-box and whole-brain S and SNR for tm4's volumes with testE's 6 directions at Delta 15 and 40 (identical
    protocol), against testE. Ratios are testE / tm4."""
    p29 = c29.protocol("tm4")
    R29 = c29.rows("tm4")
    b29 = np.array(p29["b_per_volume"])
    D29 = np.array([r["big_delta_us"] / 1000 for r in R29])
    I29 = np.abs(c29.recovered_images_complex("tm4"))
    mask29 = s20.brain_mask(I29[b29 == 0].mean(0))
    dirs6 = {tuple(r) for r in (dE["vec"][dE["b"] > 0] * 1000).round().astype(int).tolist()}
    out = []
    S2t = np.array([box_snr(I29[v])[0] for v in range(len(b29))])
    sgt = np.array([box_snr(I29[v])[1] for v in range(len(b29))])
    mt = [s20.measure(I29[v], mask29) for v in range(len(b29))]
    S2tb = np.array([m["roi_rms"] ** 2 - 2 * m["sigma"] ** 2 for m in mt])
    S0t, S0tb = np.sqrt(S2t[b29 == 0].mean()), np.sqrt(S2tb[b29 == 0].mean())
    S2e = np.array([r["cortex_S2"] for r in dE["rows"]])
    S2eb = np.array([r["brain_S2"] for r in dE["rows"]])
    S0e, S0eb = np.sqrt(S2e[dE["b"] == 0].mean()), np.sqrt(S2eb[dE["b"] == 0].mean())
    for bb in SHELLS:
        for d in ([None] if bb == 0 else DELTAS):
            st = [v for v in range(len(b29)) if b29[v] == bb and (bb == 0 or D29[v] == d)
                  and (bb == 0 or (R29[v]["x"], R29[v]["y"], R29[v]["z"]) in dirs6)]
            se = [v for v in range(len(dE["b"])) if dE["b"][v] == bb and (bb == 0 or dE["D"][v] == d)]
            pt, pe = np.sqrt(max(S2t[st].mean(), 0)), np.sqrt(max(S2e[se].mean(), 0))
            out.append(dict(b=bb, Delta_ms=d, n_tm4=len(st), n_testE=len(se),
                            tm4_cortex_S_over_S0=float(pt / S0t), testE_cortex_S_over_S0=float(pe / S0e),
                            tm4_brain_S_over_S0=float(np.sqrt(max(S2tb[st].mean(), 0)) / S0tb),
                            testE_brain_S_over_S0=float(np.sqrt(max(S2eb[se].mean(), 0)) / S0eb),
                            cortex_signal_ratio=float(pe / pt),
                            cortex_snr_ratio=float((pe / np.mean([dE["rows"][v]["cortex_sigma"] for v in se])) / (pt / sgt[st].mean()))))
    return out


# ------------------------------------------------------------------------------------------- figures
def figures(data, Ia, panels, navrows, fid, t2, summary):
    dD, dE = data["testD"], data["testE"]
    box = lambda r, cc, col, lw=1.4: Rectangle((cc.start - 0.5, r.start - 0.5), cc.stop - cc.start, r.stop - r.start,
                                               fill=False, ec=col, lw=lw)
    # 1. ROI figure: testD b0, testE mean b0, tm4 mean b0, each in units of its own noise-box sigma.
    I29 = np.abs(c29.recovered_images_complex("tm4"))
    b29 = np.array(c29.protocol("tm4")["b_per_volume"])
    ims = [("testD b0 (vol 1)", dD["I"][0], dD["mask"]), ("testE mean of 4 b0", dE["I"][dE["b"] == 0].mean(0), dE["mask"]),
           ("29 Oct tm4 mean of 12 b0", I29[b29 == 0].mean(0), s20.brain_mask(I29[b29 == 0].mean(0)))]
    fig, ax = plt.subplots(1, 3, figsize=(16, 6))
    for a, (n, im, mk) in zip(ax, ims):
        s2, sig, snr = box_snr(im)
        a.imshow(im / sig, cmap="gray", vmin=0, vmax=np.percentile(im / sig, 99.8))
        a.add_patch(box(CORTEX_ROWS, CORTEX_COLS, "r"))
        a.add_patch(box(NOISE_BOX_ROWS, NOISE_BOX_COLS, "c"))
        a.contour(mk, [0.5], colors="y", linewidths=0.6, linestyles="--")
        a.set_title(f"{n}\n(display S/σ, own window; box SNR of this image {snr:.0f}, per-volume values in the tables)", fontsize=8)
        a.set_xlabel("readout column"); a.set_ylabel("PE row (dorsal / coil at top)")
    plt.suptitle("Red: cortex box rows 49–53 × cols 67–76 (50 px). Cyan: noise box rows 49–53 × cols 113–122. "
                 "Yellow dashed: whole-brain ROI", fontsize=9)
    plt.tight_layout()
    plt.savefig(FIG / "roi_boxes.png", dpi=110)
    plt.close()

    # 2. Same windowing (S/sigma 0-160) side by side: today vs tm4, to show the SNR change directly.
    fig, ax = plt.subplots(1, 2, figsize=(11, 5.6))
    for a, (n, im, _) in zip(ax, [ims[1], ims[2]]):
        sig = box_snr(im)[1]
        a.imshow((im / sig)[30:100, 24:104], cmap="gray", vmin=0, vmax=160)
        a.set_title(f"{n}, S/σ on a common 0–160 scale", fontsize=9)
        a.axis("off")
    plt.tight_layout()
    plt.savefig(FIG / "b0_today_vs_tm4_common_scale.png", dpi=110)
    plt.close()

    # 3. testD vs past: b0 and b6000 for every comparison scan, boxes shown.
    n = len(panels)
    fig, ax = plt.subplots(2, n, figsize=(2.3 * n, 5.4))
    for j, (lab, b0, hi, br, bc, mk) in enumerate(panels):
        sig = box_snr(b0, br, bc)[1]
        for i, im in enumerate([b0, hi]):
            a = ax[i, j]
            a.imshow((im / sig)[30:100, 24:104], cmap="gray", vmin=0,
                     vmax=np.percentile(im / sig, 99.8 if i == 0 else 99.5), extent=(23.5, 103.5, 99.5, 29.5))
            a.add_patch(box(br, bc, "r", 0.8))
            a.axis("off")
        r = next(x for x in summary["past"] if x["scan"] == lab)
        ax[0, j].set_title(f"{lab}\nb0 cortex {r['cortex_snr_b0']:.0f}", fontsize=7)
        ax[1, j].set_title(f"b6000 Δ{r['Delta_ms']:.0f}  ratio {r['cortex_ratio']:.3f}\nGEF {r['gef_b6000']:.2f}", fontsize=7)
    plt.suptitle("b0 (top) and b6000 along (−0.77, −0.19, 0.60) (bottom; 10-20 test0g/h: (−0.77, 0, 0.60)), "
                 "each panel its own window; red = cortex box", fontsize=8)
    plt.tight_layout()
    plt.savefig(FIG / "testD_vs_past.png", dpi=110)
    plt.close()

    # 4. testE powder-average images per (b, Delta).
    sig = np.mean([r["cortex_sigma"] for r in dE["rows"]])
    fig, ax = plt.subplots(2, 5, figsize=(14, 6))
    for i, d in enumerate(DELTAS):
        for j, bb in enumerate(SHELLS):
            sel = (dE["b"] == 0) if bb == 0 else ((dE["b"] == bb) & (dE["D"] == d))
            pw = dE["I"][sel].mean(0) / sig
            ax[i, j].imshow(pw[30:100, 24:104], cmap="gray", vmin=0, vmax=np.percentile(pw, 99.8))
            ax[i, j].set_title(f"b{bb} Δ{d}  n={sel.sum()}" + ("  (all 4 b0)" if bb == 0 else ""), fontsize=8)
            ax[i, j].axis("off")
    plt.suptitle("testE: magnitude mean over directions (cropped), plain FFT, each panel own window", fontsize=9)
    plt.tight_layout()
    plt.savefig(FIG / "testE_powder_by_b_delta.png", dpi=100)
    plt.close()

    # 5. Decay per Delta (cortex and brain) with tm4 overlay, and the per-volume cortex SNR.
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.4))
    tmr = summary["tm4_same_rows"]
    for k, roi in enumerate(["cortex", "brain"]):
        for d, col in zip(DELTAS, ["C3", "C0"]):
            s = summary["adc"][f"{roi}_D{d}"]
            ax[k].semilogy(SHELLS, s["S_over_S0"], "o-", color=col, label=f"testE Δ{d}")
            ax[k].semilogy(SHELLS, [1] + [r[f"tm4_{roi}_S_over_S0"] for r in tmr if r["b"] > 0 and r["Delta_ms"] == d],
                           "x--", color=col, alpha=0.6, label=f"tm4 Δ{d} (same 6 dirs)")
        ax[k].set_xlabel("nominal b (s/mm²)"); ax[k].set_ylabel(f"powder S / S0 ({roi})"); ax[k].legend(fontsize=7)
        ax[k].set_title(f"{roi} powder decay", fontsize=10)
    v = np.arange(1, len(dE["b"]) + 1)
    snr = np.array([r["cortex_snr"] for r in dE["rows"]])
    for bb, col in zip(SHELLS, ["k", "C0", "C1", "C2", "C3"]):
        for d, mk in zip(DELTAS, ["o", "s"]):
            s = (dE["b"] == bb) & ((dE["D"] == d) | (bb == 0))
            if bb == 0 and d == 15:
                continue
            ax[2].plot(v[s], snr[s], mk, color=col, ms=4, mfc="none" if d == 15 else col,
                       label=f"b{bb}" + ("" if bb == 0 else f" Δ{d}"))
    ax[2].set_yscale("log"); ax[2].set_xlabel("volume (acquisition order, 22.5 s each)"); ax[2].set_ylabel("cortex-box SNR")
    ax[2].legend(fontsize=6, ncol=3); ax[2].set_title("testE per-volume cortex SNR", fontsize=10)
    plt.tight_layout()
    plt.savefig(FIG / "testE_decay_and_snr.png", dpi=100)
    plt.close()

    # 6. Navigator envelopes.
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.4))
    e = np.arange(1, 17)
    get = lambda scan, bb, d: next((r for r in navrows if r["scan"] == scan and r["b"] == bb and r["Delta_ms"] == d), None)
    for scan, st, col in [("testE", "-", "C0"), ("testD", ":", "C1"), ("tm4", "--", "C3")]:
        r = get(scan, 0, "—")
        ax[0].plot(e, [r[f"e{i}"] for i in e], st + "o", color=col, ms=3, label=f"{scan} b0 (n={r['n']})")
    r = get("testDa", 0, "—")
    ax[0].plot(e, [r[f"e{i}"] for i in e], "-s", color="C2", ms=3, label="testDa phantom b0")
    ax[0].set_title("b0 volume-navigator envelope (noise-corrected L2 / echo 1)", fontsize=9)
    for k, d in enumerate(DELTAS):
        for bb, col in zip(SHELLS, ["k", "C0", "C1", "C2", "C3"]):
            r = get("testE", bb, "—" if bb == 0 else d)
            ax[k + 1].plot(e, [r[f"e{i}"] for i in e], "-o", color=col, ms=3, label=f"testE b{bb}")
            if bb:
                r = get("tm4 (testE dirs)", bb, d)
                ax[k + 1].plot(e, [r[f"e{i}"] for i in e], "--", color=col, alpha=0.5, lw=1)
        ax[k + 1].set_title(f"testE Δ{d} by b (dashed: tm4, same 6 directions)", fontsize=9)
    for a in ax:
        a.set_xlabel("echo"); a.set_ylabel("relative amplitude"); a.legend(fontsize=7); a.set_ylim(0, 1.15)
    plt.tight_layout()
    plt.savefig(FIG / "navigator_envelopes.png", dpi=100)
    plt.close()

    # 7. Ghosting by b and Delta, and the per-shot correction.
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    for d, col in zip(DELTAS, ["C3", "C0"]):
        xs = [bb for bb in SHELLS]
        gp = [summary["ghost"][f"b{bb}" + ("" if bb == 0 else f"_D{d}")]["gef_plain_median"] for bb in xs]
        gc = [summary["ghost"][f"b{bb}" + ("" if bb == 0 else f"_D{d}")]["recon_gef_final_median"] for bb in xs]
        ax[0].plot(xs, gp, "o-", color=col, label=f"Δ{d} plain FFT")
        ax[0].plot(xs, gc, "s--", color=col, label=f"Δ{d} recon final (per-shot corrected)")
        for r in dE["rows"]:
            if r["Delta_ms"] == d and r["b"] > 0:
                ax[1].plot(r["recon_gef_uncorrected"], r["recon_gef_final"], "o" if d == 40 else "s", color=col,
                           ms=3 + r["b"] / 1500, mfc="none" if d == 15 else col, alpha=0.8)
    ax[0].set_xlabel("nominal b"); ax[0].set_ylabel("median GEF"); ax[0].legend(fontsize=7)
    ax[0].set_title("testE ghost energy fraction by b and Δ", fontsize=10)
    lim = max(r["recon_gef_uncorrected"] for r in dE["rows"]) * 1.05
    ax[1].plot([0, lim], [0, lim], "k:", lw=0.8)
    ax[1].set_xlabel("recon GEF uncorrected"); ax[1].set_ylabel("recon GEF final"); ax[1].set_title(
        "per volume (red Δ15 open, blue Δ40 filled; size ∝ b)", fontsize=10)
    plt.tight_layout()
    plt.savefig(FIG / "testE_ghosting.png", dpi=100)
    plt.close()

    # 8. Phantom.
    sigp = summary["phantom"]["sigma_b6000_whole_image"]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6))
    ax[0].imshow(Ia[0] / sigp, cmap="gray", vmin=0, vmax=np.percentile(Ia[0] / sigp, 99.8)); ax[0].set_title("testDa b0 (S/σ)", fontsize=9)
    ax[1].imshow(Ia[1] / sigp, cmap="gray", vmin=0, vmax=4); ax[1].set_title("testDa b6000 (S/σ, 0–4): noise only", fontsize=9)
    r = get("testDa", 0, "—")
    ax[2].plot(e, [r[f"e{i}"] for i in e], "-s", color="C2", label="11-03 testDa b0 (ESP 11, 1 slice)")
    ax[2].plot(e[:4], [1, 1.03, 1.14, 1.05], "k--o", ms=3, label="10-29 test0 b0 (ESP 13, centre of 3 slices), first 4 echoes")
    ax[2].plot(e[:3], [1, 0.72, 0.75], "k:x", label="10-29 test0 b1000 (e2 0.72, e3 0.75)")
    ax[2].set_xlabel("echo"); ax[2].set_ylabel("relative amplitude"); ax[2].legend(fontsize=7); ax[2].set_ylim(0, 1.3)
    ax[2].set_title("phantom volume-navigator envelope", fontsize=9)
    plt.tight_layout()
    plt.savefig(FIG / "phantom_testDa.png", dpi=100)
    plt.close()

    # 9. FID.
    fr, m, A = fid["_spectrum"]
    tt, a = fid["_fid"]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].plot(tt * 1e3, a / a[0]); ax[0].set_xlim(0, 10); ax[0].set_xlabel("ms"); ax[0].set_ylabel("|FID| / first point")
    ax[0].set_title(f"FID 84835 ({fid['ppl'].split(chr(92))[-1]}), T½ {fid['t_half_ms']:.2f} ms", fontsize=9)
    ax[1].plot(fr, m / m.max(), label="magnitude"); ax[1].plot(fr, A / A.max(), label="absorption (zero-order phased)")
    ax[1].set_xlim(-3000, 3000); ax[1].axvline(-1400, color="k", ls=":", lw=0.8)
    ax[1].text(-1400, 0.9, " CHESS −1400 Hz", fontsize=7)
    ax[1].set_xlabel("Hz from observe frequency"); ax[1].legend(fontsize=7)
    ax[1].set_title(f"peak {fid['peak_offset_hz']:+.0f} Hz, FWHM {fid['fwhm_absorption_hz']:.0f} Hz absorption / "
                    f"{fid['fwhm_magnitude_hz']:.0f} Hz magnitude", fontsize=9)
    plt.tight_layout()
    plt.savefig(FIG / "fid_84835.png", dpi=100)
    plt.close()

    # 10. Vendor T2, Nov 3 vs Oct 20 (same protocol and geometry), common display scaling per series.
    A3, A20 = t2["2026-11-03 T2 84837"]["volume"], t2["2026-10-20 T2 83987"]["volume"]
    fig, ax = plt.subplots(2, 5, figsize=(15, 6.4))
    for i, (lab, V) in enumerate([("11-03 T2 84837", A3), ("10-20 T2 83987", A20)]):
        vmax = np.percentile(V, 99.7)
        for z in range(5):
            ax[i, z].imshow(V[:, :, z].T, cmap="gray", vmin=0, vmax=vmax)
            ax[i, z].set_title(f"{lab} sl {z}", fontsize=8); ax[i, z].axis("off")
    plt.suptitle("Vendor T2 (fse3d_2711, TR 2000 / TE 39 / ETL 7): 3 Nov vs 20 Oct, same geometry; displayed as stored "
                 "(dorsal at j = 0, top)", fontsize=9)
    plt.tight_layout()
    plt.savefig(FIG / "vendor_T2_nov03_vs_oct20.png", dpi=90)
    plt.close()


if __name__ == "__main__":
    if "--effective-b" in sys.argv:
        for t in c.TAGS:
            c.effective_b(t, compute=True)
    s = main()
    print(json.dumps(dict(view_contract={k: {kk: vv for kk, vv in v.items() if kk != "failures"} for k, v in s["view_contract"].items()},
                          cortex_testD_b0=s["cortex"]["testD_b0"], cortex_testE_b0=s["cortex"]["testE_b0_per_volume"],
                          brain_testD_b0=s["brain"]["testD_b0"], brain_testE_b0=s["brain"]["testE_b0_per_volume"],
                          gains=s["gains"]), indent=1, default=float))
