"""testE (3 Nov 2026): diagnosis and validation of the Delta-dependent dorsal/ventral split in S(Delta40)/S(Delta15).

Run from the repository root:   python docs/data/nov04_testE_echo_phase_qc.py

Reads (never writes) the raw MRD, the existing recon NIfTI (`..._testE.nii.gz`, b0-navigator echo phase + image-based
per-shot phase) and the opt-in re-reconstruction `..._testE_pvecho.nii.gz` (bare_bones_recon_fse.py
--echo-phase-mode per-volume --output-suffix _pvecho), plus the MADI brain mask (read only).
Writes plots and numbers to experiments/FSE-DWI_11-03-2026_v184_testE/qc/.

Conventions: k-space rows in acquisition order, ETL 16 x 8 shots, centric (PE_order 1): shot s, echo e (0-based) sits at
row 64 + s - 4 - 4e (s < 4, ky < 0) or 64 + s - 4 + 4e (s >= 4, ky >= 0). Volumes are reported 1-based
(= acquisition_rows.csv row_1based). Image arrays are (PE row y, readout x); NIfTI axis 0 = x, axis 1 = y. y < 58 is the
coil side (bright), y > 64 the far side.

Diagnostics (per DW volume, against the b0 mean k-space after the b0 navigator echo phase)
  * per-line phase c = sum_x k conj(k_ref); fit per volume  phase(s, e) = alpha_s + psi_e  [echo-dependent, ky-even]
    and, separately,  phase(s, e) = alpha_s + beta_odd * ky + beta_even * |ky|  over echoes 1-4 (ky in lines):
    a per-shot ky shift / image-domain PE-linear phase is ky-ODD, the CPMG echo phase is ky-EVEN.
  * ky-peak location: energy centroid of rows 56-71 minus the b0 centroid, and the -ky/+ky echo-1 energy asymmetry.
  * per-echo amplitude of the imaging echoes relative to the reference, and the volume navigator's own per-echo phase.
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
sys.path.insert(0, str(ROOT / "scanner/recon"))
import nov03_common as c  # noqa: E402
import bare_bones_recon_fse as recon  # noqa: E402
import phase_correction as pc  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

TAG = "testE"
EXPDIR = c.SCANS[TAG]["folder"]
STEM = EXPDIR / EXPDIR.name
QC = EXPDIR / "qc"
MASK = Path(r"C:\Miscellaneous\Coding_Projects\Python\mri_processing\processing\madi_gpu\Custom_MADI"
            r"\data\outputs\FSE-DWI_11-03-2026_v184_testE\prep\brain_mask.nii.gz")
ETL, N, NS = 16, 128, 8
FAR, NEAR = 64, 58                      # y > FAR, y < NEAR (MADI convention)
GHOST_ROWS = np.r_[2:24, 104:126]       # rows far from the object along PE (object rows 37-81)
NOISE_COLS = np.r_[2:14, 115:126]       # readout-side background outside the head


def load_nifti(path):
    import nibabel as nib
    V = nib.load(str(path)).get_fdata()
    return np.transpose(V[:, :, 0, :], (2, 1, 0))          # (volumes, y, x)


def brain_mask():
    import nibabel as nib
    return nib.load(str(MASK)).get_fdata()[:, :, 0].T > 0.5


def kspace_tables():
    K = c.raw(TAG)[:, 0]
    nav, img = K[:, :ETL], K[:, ETL:]
    b = np.array(c.protocol(TAG)["b_per_volume"])
    b0 = np.flatnonzero(b == 0)
    ep0 = np.angle(sum(pc.echo_inner_products(nav[v]) for v in b0))
    kE = np.array([pc.apply_echo_phase(img[v], ep0, ETL) for v in range(len(b))])
    ref = kE[b0].mean(0)
    rows = recon.pe_rows(N, ETL, 1)
    ky = (rows - N // 2).reshape(NS, ETL)                    # (shot, echo), lines
    out = []
    for v in range(len(b)):
        cc = np.sum(kE[v] * np.conj(ref), axis=1).reshape(NS, ETL)
        alpha = np.angle(cc[:, 0])
        rel = np.angle(cc * np.exp(-1j * alpha)[:, None])                     # (shot, echo) phase rel. echo 1
        psi_img = np.angle((cc * np.exp(-1j * alpha)[:, None]).sum(0))
        psi_img -= psi_img[0]
        psi_neg = np.angle((cc[:4] * np.exp(-1j * alpha[:4])[:, None]).sum(0))
        psi_pos = np.angle((cc[4:] * np.exp(-1j * alpha[4:])[:, None]).sum(0))
        # ky-odd vs ky-even linear model over echoes 1-4 (high SNR), per volume, shot constants free.
        e4 = slice(0, 4)
        y = np.unwrap(rel[:, e4], axis=1).ravel()
        X = np.zeros((y.size, NS + 2))
        for s in range(NS):
            X[s * 4:(s + 1) * 4, s] = 1
        X[:, NS] = ky[:, e4].ravel()
        X[:, NS + 1] = np.abs(ky[:, e4]).ravel()
        sol = np.linalg.lstsq(X, y, rcond=None)[0]
        amp = (np.linalg.norm(kE[v], axis=1) / np.linalg.norm(ref, axis=1)).reshape(NS, ETL)
        en = np.zeros(N)
        en[rows] = np.linalg.norm(kE[v], axis=1) ** 2
        win = np.arange(56, 72)
        cen = float((en[win] * win).sum() / en[win].sum())
        nv = np.angle(pc.echo_inner_products(nav[v])) - ep0
        out.append(dict(volume=v + 1, psi_img=psi_img, psi_neg=psi_neg - psi_neg[0], psi_pos=psi_pos - psi_pos[0],
                        psi_nav=np.angle(np.exp(1j * (nv - nv[0]))), alpha=alpha, beta_odd=sol[NS], beta_even=sol[NS + 1],
                        amp_rel=(amp / amp[:, :1]).mean(0), centroid=cen,
                        echo1_neg_over_pos=float((amp[:4, 0] ** 2).sum() / (amp[4:, 0] ** 2).sum())))
    b0c = np.mean([out[v]["centroid"] for v in b0])
    for o in out:
        o["centroid_shift_lines"] = o["centroid"] - b0c
    return out


def ghost_floor(I):
    """RMS in the object's columns (brain-mask columns) at rows far from the object along PE, over background RMS."""
    cols = np.flatnonzero(brain_mask().any(0))
    g = I[np.ix_(GHOST_ROWS, cols)]
    n = I[np.ix_(GHOST_ROWS, NOISE_COLS)]
    return float(np.sqrt(np.mean(g ** 2)) / np.sqrt(np.mean(n ** 2)))


def main():
    QC.mkdir(exist_ok=True)
    R = c.rows(TAG)
    b = np.array([r["b"] for r in R])
    D = np.array([r["big_delta_us"] / 1000 for r in R])
    g = np.array([[r["x"], r["y"], r["z"]] for r in R]) / 1000
    G = np.sqrt(np.maximum(b, 0) / (D - 5 / 3))                   # diffusion-gradient amplitude, arbitrary units
    m = brain_mask()
    Y = np.arange(128)[:, None] * np.ones((1, 128))
    far, near = m & (Y > FAR), m & (Y < NEAR)
    before = load_nifti(STEM.with_name(STEM.name + ".nii.gz"))
    after = load_nifti(STEM.with_name(STEM.name + "_pvecho.nii.gz"))
    uncorr = load_nifti(STEM.with_name(STEM.name + "_uncorrected.nii.gz"))
    qa_b = json.loads(STEM.with_name(STEM.name + "_phase_qa.json").read_text().replace("NaN", "null"))
    qa_a = json.loads(STEM.with_name(STEM.name + "_pvecho_phase_qa.json").read_text().replace("NaN", "null"))
    T = kspace_tables()

    # ---------------- diagnostics table ----------------
    diag = []
    for v in range(len(b)):
        t = T[v]
        diag.append(dict(volume=v + 1, b=b[v], Delta_ms=D[v], gx=g[v, 0], gy=g[v, 1], gz=g[v, 2], G_gy=G[v] * g[v, 1],
                         psi2_img_deg=np.degrees(t["psi_img"][1]), psi2_neg_deg=np.degrees(t["psi_neg"][1]),
                         psi2_pos_deg=np.degrees(t["psi_pos"][1]), psi2_nav_deg=np.degrees(t["psi_nav"][1]),
                         psi4_img_deg=np.degrees(t["psi_img"][3]), psi4_nav_deg=np.degrees(t["psi_nav"][3]),
                         beta_odd_deg_per_line=np.degrees(t["beta_odd"]), beta_even_deg_per_line=np.degrees(t["beta_even"]),
                         shot_phase_sd_deg=pc.circular_sd_deg(t["alpha"]), centroid_shift_lines=t["centroid_shift_lines"],
                         echo1_neg_over_pos=t["echo1_neg_over_pos"],
                         amp_rel_e2=t["amp_rel"][1], amp_rel_e3=t["amp_rel"][2], amp_rel_e4=t["amp_rel"][3],
                         gef_final_before=qa_b[v]["GEF_final"], gef_final_after=qa_a[v]["GEF_final"],
                         ghost_floor_uncorrected=ghost_floor(uncorr[v]), ghost_floor_before=ghost_floor(before[v]),
                         ghost_floor_after=ghost_floor(after[v])))
    with (QC / "diagnostics_per_volume.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(diag[0]))
        w.writeheader()
        for r in diag:
            w.writerow({k: (round(float(x), 5) if isinstance(x, (float, np.floating)) else x) for k, x in r.items()})
    dw = b > 0
    col = lambda k: np.array([r[k] for r in diag], float)
    summary = dict(
        n_dw=int(dw.sum()),
        corr_psi2_img_vs_G_gy=float(np.corrcoef(np.cos(np.radians(col("psi2_img_deg")[dw])), np.abs(col("G_gy")[dw]))[0, 1]),
        psi2_neg_vs_pos_circular_diff_median_deg=float(np.median(np.abs(np.angle(np.exp(1j * np.radians(
            col("psi2_neg_deg")[dw] - col("psi2_pos_deg")[dw])), deg=True)))),
        psi2_neg_vs_neg_of_pos_circular_diff_median_deg=float(np.median(np.abs(np.angle(np.exp(1j * np.radians(
            col("psi2_neg_deg")[dw] + col("psi2_pos_deg")[dw])), deg=True)))),
        psi2_nav_vs_img_corr_cos=float(np.corrcoef(np.cos(np.radians(col("psi2_nav_deg")[dw])),
                                                   np.cos(np.radians(col("psi2_img_deg")[dw])))[0, 1]),
        psi2_nav_vs_img_corr_sin=float(np.corrcoef(np.sin(np.radians(col("psi2_nav_deg")[dw])),
                                                   np.sin(np.radians(col("psi2_img_deg")[dw])))[0, 1]),
        abs_beta_odd_median_deg_per_line=float(np.median(np.abs(col("beta_odd_deg_per_line")[dw]))),
        abs_beta_even_median_deg_per_line=float(np.median(np.abs(col("beta_even_deg_per_line")[dw]))),
        corr_abs_beta_odd_vs_abs_G_gy=float(np.corrcoef(np.abs(col("beta_odd_deg_per_line")[dw]), np.abs(col("G_gy")[dw]))[0, 1]),
        corr_abs_beta_even_vs_abs_G_gy=float(np.corrcoef(np.abs(col("beta_even_deg_per_line")[dw]), np.abs(col("G_gy")[dw]))[0, 1]),
        corr_centroid_shift_vs_G_gy=float(np.corrcoef(col("centroid_shift_lines")[dw], col("G_gy")[dw])[0, 1]),
        centroid_shift_range_lines=[float(col("centroid_shift_lines")[dw].min()), float(col("centroid_shift_lines")[dw].max())],
        corr_echo1_asym_vs_G_gy=float(np.corrcoef(col("echo1_neg_over_pos")[dw], col("G_gy")[dw])[0, 1]),
    )

    # ---------------- validation: Delta40 / Delta15 split ----------------
    pairs = {}
    for v, r in enumerate(R):
        if r["b"] > 0:
            pairs.setdefault((r["b"], r["x"], r["y"], r["z"]), {})[D[v]] = v
    val = []
    for bb in [1000, 2500, 4000, 6000]:
        for k, d in sorted(pairs.items()):
            if k[0] != bb:
                continue
            i15, i40 = d[15.0], d[40.0]
            row = dict(b=bb, direction=f"({k[1] / 1000:+.2f},{k[2] / 1000:+.2f},{k[3] / 1000:+.2f})", vol_D15=i15 + 1, vol_D40=i40 + 1,
                       psi2_D15_deg=diag[i15]["psi2_img_deg"])
            for lab, V in [("uncorrected", uncorr), ("before", before), ("after", after)]:
                Rm = V[i40] / np.maximum(V[i15], 1e-9)
                row[f"far_{lab}"] = float(np.median(Rm[far]))
                row[f"near_{lab}"] = float(np.median(Rm[near]))
                row[f"split_{lab}"] = row[f"far_{lab}"] / row[f"near_{lab}"]
            row.update(gef15_before=diag[i15]["gef_final_before"], gef15_after=diag[i15]["gef_final_after"],
                       ghost15_before=diag[i15]["ghost_floor_before"], ghost15_after=diag[i15]["ghost_floor_after"],
                       ghost40_before=diag[i40]["ghost_floor_before"], ghost40_after=diag[i40]["ghost_floor_after"])
            val.append(row)
    with (QC / "validation_delta_ratio.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(val[0]))
        w.writeheader()
        for r in val:
            w.writerow({k: (round(float(x), 4) if isinstance(x, (float, np.floating)) else x) for k, x in r.items()})
    lo = [r for r in val if r["b"] in (1000, 2500)]
    for lab in ("before", "after"):
        s = np.array([np.log(r[f"split_{lab}"]) for r in lo])
        summary[f"b1000_2500_log_split_rms_{lab}"] = float(np.sqrt(np.mean(s ** 2)))
        summary[f"b1000_2500_split_range_{lab}"] = [float(np.exp(s.min())), float(np.exp(s.max()))]
        gy = np.array([float(r["direction"].split(",")[1]) for r in lo])
        summary[f"b1000_2500_corr_split_vs_gy_{lab}"] = float(np.corrcoef(s, gy)[0, 1])
    b0v = np.flatnonzero(b == 0)
    summary["b0_max_rel_change_in_brain"] = float(max(np.abs(after[v] - before[v])[m].max() / before[v][m].max() for v in b0v))
    summary["b0_rms_rel_change_in_brain"] = float(max(np.sqrt(np.mean((after[v] - before[v])[m] ** 2)) / np.sqrt(np.mean(before[v][m] ** 2)) for v in b0v))
    for lab, key in [("before", "gef_final_before"), ("after", "gef_final_after")]:
        for d_ in (15, 40):
            sel = dw & (D == d_)
            summary[f"gef_final_median_D{d_}_{lab}"] = float(np.nanmedian([diag[v][key] for v in np.flatnonzero(sel)]))
            summary[f"ghost_floor_median_D{d_}_{lab}"] = float(np.median([diag[v][f"ghost_floor_{lab}"] for v in np.flatnonzero(sel)]))
        summary[f"ghost_floor_median_b0_{lab}"] = float(np.median([diag[v][f"ghost_floor_{lab}"] for v in b0v]))
    (QC / "summary.json").write_text(json.dumps(summary, indent=1))
    figures(T, diag, val, before, after, uncorr, b, D, g, G, m, far, near)
    return summary, val


def figures(T, diag, val, before, after, uncorr, b, D, g, G, m, far, near):
    e = np.arange(1, ETL + 1)
    # 1. per-echo phase: imaging (both k-space halves) vs navigator.
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.3))
    for a, (v15, v40, lab) in zip(ax, [(21, 7, "g (0.36, 0.93, 0.02) b1000"), (43, 24, "g (−0.51, 0.85, 0.15) b1000"),
                                        (42, 44, "g (−0.77, −0.19, 0.60) b1000 (control)")]):
        for v, colr in [(v15, "C3"), (v40, "C0")]:
            t = T[v - 1]
            a.plot(e[:10], np.degrees(t["psi_neg"])[:10], "v-", color=colr, ms=4, label=f"vol {v} Δ{D[v - 1]:.0f} imaging, shots 0–3 (ky<0)")
            a.plot(e[:10], np.degrees(t["psi_pos"])[:10], "^--", color=colr, ms=4, label=f"vol {v} imaging, shots 4–7 (ky>0)")
            a.plot(e[:10], np.degrees(t["psi_nav"])[:10], "o:", color=colr, mfc="none", ms=5, label=f"vol {v} volume navigator")
        for v in np.flatnonzero(b == 0):
            a.plot(e[:10], np.degrees(T[v]["psi_img"])[:10], "k-", lw=0.6, alpha=0.6)
        a.axhline(0, color="0.7", lw=0.6)
        a.set_title(lab + "\n(black: the 4 b0 volumes)", fontsize=9)
        a.set_xlabel("echo"); a.set_ylabel("phase rel. echo 1 and b0 (deg)"); a.legend(fontsize=6)
    plt.tight_layout()
    plt.savefig(QC / "echo_phase_D15_vs_D40.png", dpi=110)
    plt.close()

    # 2. ky-odd (shift) vs ky-even (echo) components, ky-peak shift, vs G*g_y.
    dw = b > 0
    Gy = np.array([r["G_gy"] for r in diag])
    fig, ax = plt.subplots(1, 4, figsize=(19, 4.2))
    for d_, colr, mk in [(15, "C3", "s"), (40, "C0", "o")]:
        s = dw & (D == d_)
        ax[0].scatter(Gy[s], [diag[v]["beta_odd_deg_per_line"] for v in np.flatnonzero(s)], c=colr, marker=mk, label=f"Δ{d_}")
        ax[1].scatter(Gy[s], [diag[v]["beta_even_deg_per_line"] for v in np.flatnonzero(s)], c=colr, marker=mk, label=f"Δ{d_}")
        ax[2].scatter(Gy[s], [diag[v]["psi2_img_deg"] for v in np.flatnonzero(s)], c=colr, marker=mk, label=f"Δ{d_} imaging")
        ax[2].scatter(Gy[s], [diag[v]["psi2_nav_deg"] for v in np.flatnonzero(s)], facecolors="none", edgecolors=colr, marker=mk, label=f"Δ{d_} navigator")
        ax[3].scatter(Gy[s], [diag[v]["centroid_shift_lines"] for v in np.flatnonzero(s)], c=colr, marker=mk, label=f"Δ{d_}")
    for a, t in zip(ax, ["ky-ODD phase slope (per-shot ky shift / PE-linear), deg/line",
                         "ky-EVEN phase slope (echo-dependent), deg/line",
                         "echo-2 phase ψ₂ (deg)", "k-space energy centroid − b0 (lines)"]):
        a.set_xlabel("G · g_y (∝ √(b/(Δ−δ/3)) · g_y)"); a.set_title(t, fontsize=9); a.legend(fontsize=7); a.axhline(0, color="0.7", lw=0.6)
    plt.tight_layout()
    plt.savefig(QC / "ky_odd_even_vs_gy.png", dpi=110)
    plt.close()

    # 3. ratio maps Delta40/Delta15 at b1000, before / after.
    v1 = [r for r in val if r["b"] == 1000]
    fig, ax = plt.subplots(3, 6, figsize=(18, 9))
    for j, r in enumerate(v1):
        i15, i40 = r["vol_D15"] - 1, r["vol_D40"] - 1
        for i, (lab, V) in enumerate([("uncorrected", uncorr), ("before", before), ("after (pvecho)", after)]):
            Rm = np.where(m, V[i40] / np.maximum(V[i15], 1e-9), np.nan)
            im = ax[i, j].imshow(Rm[30:90, 25:95], cmap="RdBu_r", vmin=0.4, vmax=1.6, extent=(24.5, 94.5, 89.5, 29.5))
            ax[i, j].axhline(FAR, color="k", lw=0.5); ax[i, j].axhline(NEAR, color="k", lw=0.5)
            ax[i, j].set_title(f"{r['direction']} {lab}\nfar {r['far_' + lab.split()[0]]:.2f} / near {r['near_' + lab.split()[0]]:.2f}", fontsize=7)
            ax[i, j].set_xticks([]); ax[i, j].set_yticks([])
    fig.colorbar(im, ax=ax, shrink=0.6, label="S(Δ40)/S(Δ15), b1000")
    plt.suptitle("b1000 S(Δ40)/S(Δ15) inside the MADI brain mask; lines at y = 58 and 64 (coil side at top)", fontsize=10)
    plt.savefig(QC / "ratio_maps_b1000_before_after.png", dpi=100)
    plt.close()

    # 4. PE profiles of vol 21 (Delta15) vs vol 7 (Delta40), before/after, and the b0.
    cols = slice(45, 75)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    for a, (lab, V) in zip(ax, [("before", before), ("after (pvecho)", after)]):
        for v, colr in [(21, "C3"), (7, "C0")]:
            a.plot(V[v - 1][:, cols].mean(1), color=colr, label=f"vol {v} Δ{D[v - 1]:.0f} b1000")
        a.plot(V[0][:, cols].mean(1) * 0.48, "k:", label="b0 vol 1 × 0.48")
        a.set_xlim(20, 110); a.set_xlabel("PE row y (coil side at low y)"); a.set_ylabel("mean over cols 45–74")
        a.set_title(f"g (0.36, 0.93, 0.02), {lab}", fontsize=9); a.legend(fontsize=7)
    plt.tight_layout()
    plt.savefig(QC / "pe_profile_vol21_vs_vol7.png", dpi=110)
    plt.close()

    # 5. validation summary.
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
    lab = [f"b{r['b']} {r['direction']}" for r in val]
    x = np.arange(len(val))
    ax[0].bar(x - 0.2, [np.log2(r["split_before"]) for r in val], 0.4, label="before")
    ax[0].bar(x + 0.2, [np.log2(r["split_after"]) for r in val], 0.4, label="after (pvecho)")
    ax[0].set_xticks(x); ax[0].set_xticklabels(lab, rotation=90, fontsize=6); ax[0].axhline(0, color="k", lw=0.6)
    ax[0].set_ylabel("log2 (far / near median of S(Δ40)/S(Δ15))"); ax[0].legend(fontsize=7)
    ax[1].bar(x - 0.2, [r["ghost15_before"] for r in val], 0.4, label="Δ15 before")
    ax[1].bar(x + 0.2, [r["ghost15_after"] for r in val], 0.4, label="Δ15 after")
    ax[1].set_xticks(x); ax[1].set_xticklabels(lab, rotation=90, fontsize=6)
    ax[1].set_ylabel("ghost / background RMS (far PE rows, object columns)"); ax[1].legend(fontsize=7)
    plt.tight_layout()
    plt.savefig(QC / "validation_summary.png", dpi=110)
    plt.close()


if __name__ == "__main__":
    s, v = main()
    print(json.dumps(s, indent=1))
    for r in v:
        print(f"b{r['b']:<5} {r['direction']:22s} D15 vol {r['vol_D15']:2d} psi2 {r['psi2_D15_deg']:6.0f} | "
              f"before far/near {r['far_before']:.2f}/{r['near_before']:.2f} -> after {r['far_after']:.2f}/{r['near_after']:.2f} | "
              f"GEF15 {r['gef15_before']:.3f}->{r['gef15_after']:.3f} | ghost15 {r['ghost15_before']:.2f}->{r['ghost15_after']:.2f}")
