"""In-vivo rat brain (tm4), 29 October 2026: readout-stream recovery, SNR, ghosting, signal decay and ADC per Delta.

Run from the repository root:   python docs/data/oct29_invivo.py

The tm4 MRD is misfiled (see oct29_common: 16 readouts per TR were filed as 17-view nav_on 2 shots). Everything
here uses the recovered stream (oct29_common.stream / recovered_images_complex), plain FFT, no navigator or
per-shot phase correction.

Outputs
    docs/data/oct29_invivo_volumes.csv      one row per volume: b, Delta, direction, sigma, S, SNR, GEF
    docs/data/oct29_invivo_summary.json     recovery arithmetic, per-(b, Delta) SNR/GEF/powder signal, ADC fits,
                                            Oct 20 comparison
    docs/figures/physical_scanner_2026-10-29/*.png
    runs/oct29_recovered/FSE-DWI_tm4_recovered.nii.gz (+ .bval, .bvec, _beff.bval when the effective-b model ran)

SNR convention (Oct 12/20): sigma = sqrt(mean(I_bg^2)/2) over both readout-side backgrounds (rows 4:124, cols 2:14
and 115:127); S = sqrt(max(mean(I_ROI^2) - 2 sigma^2, 0)); whole-brain ROI from oct20_snr.brain_mask on the mean of
the 12 b0 volumes. Powder signal per (b, Delta) = sqrt(mean over directions of (mean(I_ROI^2) - 2 sigma^2)).
GEF = oct20_ghost.ghost_metrics with the head support of the mean b0.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import oct29_common as c  # noqa: E402
import oct20_common as c20  # noqa: E402
import oct20_ghost as g  # noqa: E402
import oct20_snr as s20  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

TAG = "tm4"
OUT_CSV = HERE / "oct29_invivo_volumes.csv"
OUT_JSON = HERE / "oct29_invivo_summary.json"
OUT_NII = ROOT / "runs/oct29_recovered"
EFF_B_CACHE = c.CACHE / "tm4_effective_b.json"
FIG = c.FIG
SHELLS = [0, 1000, 2500, 4000, 6000]
DELTAS = [15, 25, 40]
# Dorsal right-hemisphere cortex just under the surface coil (image rows = PE, dorsal at the top; cols = readout).
# Rows 49-53 sit 0.5-2.0 mm below the cortical surface (row ~47.5), cols 67-76 avoid the midline (col 63), the lateral
# edge (col ~80) and the ventricle at rows 55-57. Whole-brain SNR is dominated by surface-coil fall-off.
CORTEX_ROWS, CORTEX_COLS = slice(49, 54), slice(67, 77)
# Noise box of the same size and rows, in the readout-side background (b0 mean there is 1.2-1.3 sigma, i.e. noise
# only; its sigma matches the full background strips within 1%, with ~7% per-volume scatter from 50 px).
NOISE_BOX_ROWS, NOISE_BOX_COLS = slice(49, 54), slice(113, 123)
OUT_CORTEX_CSV = HERE / "oct29_invivo_cortex_snr.csv"


def cortex_mask(shape=(128, 128)):
    m = np.zeros(shape, bool)
    m[CORTEX_ROWS, CORTEX_COLS] = True
    return m


def box_snr(img, rows=CORTEX_ROWS, cols=CORTEX_COLS, noise_rows=NOISE_BOX_ROWS, noise_cols=NOISE_BOX_COLS):
    """(S^2 estimate, sigma, SNR): sigma = sqrt(mean(I_noise^2)/2), S = sqrt(max(mean(I_ROI^2) - 2 sigma^2, 0))."""
    sig = float(np.sqrt(np.mean(img[noise_rows, noise_cols].astype(float) ** 2) / 2))
    s2 = float(np.mean(img[rows, cols].astype(float) ** 2) - 2 * sig ** 2)
    return s2, sig, np.sqrt(max(s2, 0.0)) / sig


def cortex_snr_table(b, D, I):
    """Per (b, Delta): per-direction SNR (mean, SD) and powder-averaged SNR in the cortex box, noise from the
    same-size noise box. Powder S = sqrt(mean over directions of the S^2 estimates); powder SNR = S_powder * sqrt(n) /
    mean sigma, the SNR of the direction-averaged signal."""
    meas = np.array([box_snr(I[v]) for v in range(len(b))])
    S2, sig, snr = meas[:, 0], meas[:, 1], meas[:, 2]
    S0 = np.sqrt(S2[b == 0].mean())
    rows = []
    for bb in SHELLS:
        for d in ([None] if bb == 0 else DELTAS + [None]):
            sel = (b == bb) if d is None else ((b == bb) & (D == d))
            n = int(sel.sum())
            Sp = np.sqrt(max(S2[sel].mean(), 0.0))
            rows.append(dict(b=bb, Delta_ms=("all" if d is None else d), n=n,
                             snr_per_direction_mean=float(snr[sel].mean()), snr_per_direction_sd=float(snr[sel].std(ddof=1)),
                             powder_snr=float(Sp * np.sqrt(n) / sig[sel].mean()), S_over_S0=float(Sp / S0)))
    with OUT_CORTEX_CSV.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    return rows


def recovery_check():
    p = c.protocol(TAG)
    f = c.filled_views(TAG)[:, 0]
    n = int(f.sum())
    shots = p["shots_per_volume"]
    return dict(
        raw_views_per_volume_expected=p["no_views_raw"], volumes=p["volumes"], trs=p["volumes"] * shots,
        dummy_trs=p["no_disacq"], readouts_expected_by_host=p["volumes"] * p["no_views_raw"],
        readouts_acquired=n, readouts_per_tr=n / (p["volumes"] * shots),
        complete_volumes_as_filed=int(c.acquired_volumes(TAG).sum()),
        views_in_partial_volume=int(f[c.partial_volumes(TAG)].sum()),
        missing_readouts=p["volumes"] * p["no_views_raw"] - n,
        nominal_duration_s=p["expected_duration_s"], console_elapsed_at_abort_s=1 * 3600 + 53 * 60 + 17)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    p = c.protocol(TAG)
    R = c.rows(TAG)
    b = np.array(p["b_per_volume"])
    D = np.array([r["big_delta_us"] / 1000 for r in R])
    vec = np.array([[r["x"], r["y"], r["z"]] for r in R]) / 1000.0
    img = c.recovered_images_complex(TAG)
    I = np.abs(img)

    b0 = np.flatnonzero(b == 0)
    mean_b0 = I[b0].mean(0)
    mask = s20.brain_mask(mean_b0)
    support = g.support_mask(mean_b0)
    np.save(c.CACHE / "tm4_brain_mask.npy", mask)

    rows = []
    for v in range(p["volumes"]):
        m = s20.measure(I[v], mask)
        gm = g.ghost_metrics(I[v], support)
        rows.append(dict(volume=v + 1, b=b[v], Delta_ms=D[v], delta_ms=R[v]["small_delta_us"] / 1000,
                         gx=vec[v, 0], gy=vec[v, 1], gz=vec[v, 2], sigma=m["sigma"], S=m["S"], snr=m["snr"],
                         S2=m["roi_rms"] ** 2 - 2 * m["sigma"] ** 2, gef=gm["gef"]))
    with OUT_CSV.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=[k for k in rows[0] if k != "S2"])
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(float(x), 6) if isinstance(x, (float, np.floating)) else x)
                        for k, x in r.items() if k != "S2"})
    S2 = np.array([r["S2"] for r in rows])
    snr = np.array([r["snr"] for r in rows])
    gef = np.array([r["gef"] for r in rows])

    summary = dict(recovery=recovery_check(), mask_px=int(mask.sum()), shells={}, adc={})
    S0 = np.sqrt(S2[b0].mean())
    for d in DELTAS:
        Sp = []
        for bb in SHELLS:
            sel = (b == 0) if bb == 0 else ((b == bb) & (D == d))
            Sp.append(float(np.sqrt(max(S2[sel].mean(), 0.0))))
            if bb == 0 and d != DELTAS[0]:
                continue
            key = "b0_all" if bb == 0 else f"b{bb}_D{d}"
            summary["shells"][key] = dict(n=int(sel.sum()), snr_mean=float(snr[sel].mean()), snr_sd=float(snr[sel].std()),
                                          gef_median=float(np.nanmedian(gef[sel])), gef_max=float(np.nanmax(gef[sel])),
                                          powder_S_over_S0=Sp[-1] / S0)
        Sp = np.array(Sp)
        bv = np.array(SHELLS) / 1000.0
        mono = np.linalg.lstsq(np.vstack([np.ones(3), -bv[:3]]).T, np.log(Sp[:3]), rcond=None)[0]
        dki = np.linalg.lstsq(np.vstack([np.ones(5), -bv, bv ** 2 / 6]).T, np.log(Sp), rcond=None)[0]
        per_dir = -np.log(np.sqrt(np.clip(S2[(b == 1000) & (D == d)], 1e-30, None)) / S0)
        summary["adc"][f"D{d}"] = dict(
            S_over_S0=(Sp / Sp[0]).tolist(),
            two_point_um2_ms={str(bb): float(-np.log(Sp[i] / Sp[0]) / bv[i]) for i, bb in enumerate(SHELLS) if bb},
            mono_0_2500=float(mono[1]), dki_D=float(dki[1]), dki_K=float(dki[2] / dki[1] ** 2),
            b1000_per_direction_mean=float(per_dir.mean()), b1000_per_direction_sem=float(per_dir.std(ddof=1) / np.sqrt(per_dir.size)))

    # Effective b (local v1.84 source model) if the slow model has been cached by effective_b_cache().
    if EFF_B_CACHE.exists():
        eb = np.array(json.loads(EFF_B_CACHE.read_text())["eff_b"])
        summary["effective_b"] = {f"b{bb}_D{d}": float(eb[(b == bb) & (D == d)].mean())
                                  for bb in SHELLS for d in DELTAS if ((b == bb) & (D == d)).any()}
        summary["effective_b_source"] = json.loads(EFF_B_CACHE.read_text())["source"]
        for d in DELTAS:
            sel = (b == 1000) & (D == d)
            a = -np.log(np.sqrt(np.clip(S2[sel], 1e-30, None)) / S0) / (eb[sel] / 1000.0)
            summary["adc"][f"D{d}"]["b1000_per_direction_mean_effective_b"] = float(a.mean())
            summary["adc"][f"D{d}"]["b1000_per_direction_sem_effective_b"] = float(a.std(ddof=1) / np.sqrt(a.size))
    else:
        eb = None

    # Oct 20 single-slice reference, scaled to today's gain / TR / TE (oct29_iq_table model: T1 2.1 s, T2 37 ms).
    ref = next(r for r in csv.DictReader((HERE / "oct20_snr.csv").open()) if r["scan"] == "test1"
               and r["image_variant"] == "uncorrected" and r["volume"] == "0")
    gain = 10 ** ((float(ref["rx_gain"]) - p["rx_gain"]) / 200.0)          # gain records are 0.1 dB
    t1, t2 = 2100.0, 37.0
    relax = (1 - np.exp(-p["tr_ms"] / t1)) / (1 - np.exp(-float(ref["TR_ms"]) / t1)) * np.exp(-(p["te_ms"] - float(ref["TE_ms"])) / t2)
    summary["oct20_comparison"] = dict(
        ref="oct20 test1 vol 0 (single 1.5-mm slice, RX 180, TX -202, 40 kHz, TR 2000, TE 59)",
        ref_S=float(ref["S"]), ref_sigma=float(ref["sigma"]), ref_snr=float(ref["snr"]),
        expected_S_today=float(ref["S"]) / gain * relax,
        expected_sigma_today_bw_scaled=float(ref["sigma"]) / gain * np.sqrt(p["bandwidth_hz"] / 40000.0),
        measured_S_today=float(S0), measured_sigma_today=float(np.mean([r["sigma"] for r in rows])),
        measured_snr_b0=float(snr[b0].mean()), tx_gain_today=p["tx_gain"], tx_gain_ref=int(ref["tx_gain"]))
    oc = summary["oct20_comparison"]
    oc["signal_ratio_expected_over_measured"] = oc["expected_S_today"] / oc["measured_S_today"]
    oc["expected_snr_today"] = oc["expected_S_today"] / oc["expected_sigma_today_bw_scaled"]
    OUT_JSON.write_text(json.dumps(summary, indent=1, default=float))

    summary["cortex_roi"] = dict(rows="49-53", cols="67-76", px=int(cortex_mask().sum()),
                                 table=cortex_snr_table(b, D, I))
    OUT_JSON.write_text(json.dumps(summary, indent=1, default=float))
    figures(p, b, D, I, mask, eb)
    roi_figure(b, I, mask)
    write_nifti(p, b, vec, I, eb)
    return summary


def roi_figure(b, I, mask):
    """Cortex signal box (red) and same-size noise box (cyan) on the mean b0; whole-brain outline for reference."""
    from matplotlib.patches import Rectangle
    sig = np.mean([box_snr(I[v])[1] for v in np.flatnonzero(b == 0)])
    box = lambda r, cc, col: Rectangle((cc.start - 0.5, r.start - 0.5), cc.stop - cc.start, r.stop - r.start,
                                       fill=False, ec=col, lw=1.4)
    nr, nc = CORTEX_ROWS.stop - CORTEX_ROWS.start, CORTEX_COLS.stop - CORTEX_COLS.start
    fig, a = plt.subplots(figsize=(7.2, 7.6))
    mb0 = I[b == 0].mean(0) / sig
    a.imshow(mb0, cmap="gray", vmin=0, vmax=np.percentile(mb0, 99.8))
    a.add_patch(box(CORTEX_ROWS, CORTEX_COLS, "r"))
    a.add_patch(box(NOISE_BOX_ROWS, NOISE_BOX_COLS, "c"))
    a.contour(mask, [0.5], colors="y", linewidths=0.6, linestyles="--")
    a.set_title(f"tm4 mean of 12 b0 (S/σ). Red = cortex signal box, rows {CORTEX_ROWS.start}–{CORTEX_ROWS.stop - 1}, "
                f"cols {CORTEX_COLS.start}–{CORTEX_COLS.stop - 1}\n({nr * nc} px, {nr * 0.3125:.2f} × {nc * 0.3125:.2f} mm). "
                f"Cyan = noise box, same size, rows {NOISE_BOX_ROWS.start}–{NOISE_BOX_ROWS.stop - 1}, "
                f"cols {NOISE_BOX_COLS.start}–{NOISE_BOX_COLS.stop - 1}.\nYellow dashed = whole-brain ROI (reference only)",
                fontsize=8.5)
    a.set_xlabel("readout column"); a.set_ylabel("phase-encode row (dorsal / coil side at top)")
    plt.tight_layout()
    plt.savefig(FIG / "tm4_roi.png", dpi=120)
    plt.close()


def figures(p, b, D, I, mask, eb):
    # Powder-average images per (b, Delta), in units of sigma.
    sig = np.sqrt(np.mean(I[0][4:124][:, np.r_[2:14, 115:127]] ** 2) / 2)
    fig, ax = plt.subplots(3, 5, figsize=(14, 8.6))
    for i, d in enumerate(DELTAS):
        for j, bb in enumerate(SHELLS):
            sel = (b == 0) if bb == 0 else ((b == bb) & (D == d))
            pw = I[sel].mean(0) / sig
            ax[i, j].imshow(pw[30:100, 24:104], cmap="gray", vmin=0, vmax=np.percentile(pw, 99.8))
            ax[i, j].set_title(f"b{bb} Δ{d}  n={sel.sum()}" + ("  (all 12 b0)" if bb == 0 else ""), fontsize=8)
            ax[i, j].axis("off")
    plt.suptitle("tm4 recovered: magnitude mean over directions (cropped), each panel own window; noise-floor bias not removed", fontsize=9)
    plt.tight_layout()
    plt.savefig(FIG / "tm4_powder_by_b_delta.png", dpi=100)
    plt.close()

    # Signal decay per Delta and SNR per volume over time.
    js = json.loads(OUT_JSON.read_text())
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    for d in DELTAS:
        ax[0].semilogy(SHELLS, js["adc"][f"D{d}"]["S_over_S0"], "o-", label=f"Δ{d} ms")
    ax[0].set_xlabel("nominal b (s/mm²)"); ax[0].set_ylabel("powder S / S0 (brain ROI)"); ax[0].legend()
    ax[0].set_title("Brain-ROI powder signal decay", fontsize=10)
    v = np.arange(1, p["volumes"] + 1)
    snr = np.array([s20.measure(I[k], mask)["snr"] for k in range(p["volumes"])])
    for bb, col in zip(SHELLS, ["k", "C0", "C1", "C2", "C3"]):
        s = b == bb
        ax[1].plot(v[s], snr[s], ".", color=col, ms=4, label=f"b{bb}")
    ax[1].set_xlabel("volume (acquisition order, 22.5 s each)"); ax[1].set_ylabel("whole-brain SNR")
    ax[1].set_title("Per-volume SNR through the 1:52:40 run (recovered)", fontsize=10); ax[1].legend(fontsize=7, ncol=5)
    plt.tight_layout()
    plt.savefig(FIG / "tm4_decay_and_stability.png", dpi=100)
    plt.close()


def write_nifti(p, b, vec, I, eb):
    import nibabel as nib
    OUT_NII.mkdir(parents=True, exist_ok=True)
    vol = np.transpose(I, (2, 1, 0))[:, :, None, :]                  # (RO, PE, 1, volumes), x = readout, y = PE
    dx = p["fov_mm"] / p["no_samples"]
    dy = p["fov_mm"] / p["pe_lines"]
    aff = np.diag([dx, dy, p["thickness_mm"], 1.0])
    aff[:3, 3] = [-dx * p["no_samples"] / 2, -dy * p["pe_lines"] / 2, p["slice_offsets_mm"][0]]
    im = nib.Nifti1Image(vol.astype(np.float32), aff)
    im.header.set_xyzt_units("mm")
    im.header["descrip"] = b"tm4 recovered 16/TR stream, plain FFT, no nav corr"
    stem = OUT_NII / "FSE-DWI_tm4_recovered"
    nib.save(im, str(stem) + ".nii.gz")
    (OUT_NII / "FSE-DWI_tm4_recovered.bval").write_text(" ".join(f"{x:.0f}" for x in b) + "\n")
    (OUT_NII / "FSE-DWI_tm4_recovered.bvec").write_text("\n".join(" ".join(f"{x:.6f}" for x in vec[:, k]) for k in range(3)) + "\n")
    D = [r["big_delta_us"] / 1000 for r in c.rows(TAG)]
    (OUT_NII / "FSE-DWI_tm4_recovered_Delta_ms.txt").write_text(" ".join(f"{x:g}" for x in D) + "\n")
    if eb is not None:
        (OUT_NII / "FSE-DWI_tm4_recovered_beff.bval").write_text(" ".join(f"{x:.1f}" for x in eb) + "\n")


def effective_b_cache():
    """Slow (minutes): local-PPL primary-pathway effective b for every tm4 row; cached for main()."""
    import oct18_common as c18
    c.protocol(TAG)
    res = c18.effective_b(f"oct29::{TAG}", strict=False)
    EFF_B_CACHE.write_text(json.dumps(dict(source=res["BMatrixSource"], eff_b=list(map(float, res["EffectiveBValue"])),
                                           bmatrix=np.asarray(res["BMatrix"]).tolist())))


if __name__ == "__main__":
    if "--effective-b" in sys.argv:
        effective_b_cache()
    s = main()
    print(json.dumps(dict(recovery=s["recovery"], oct20=s["oct20_comparison"]), indent=1, default=float))
