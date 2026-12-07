"""In-vivo image-quality table: measured (12/20 Oct) and projected protocols.

Whole-brain centre-slice ROI SNR, 12 October convention (oct20_snr.py).
b6000 "corrected" = after per-shot phase correction. Projection model,
anchored on the 20 October single-slice scans (it reproduces test0g, test0h,
test0i and test1 within ~5% of each other):

  SNR_b0   = 86.0 * (thk/1.5) * (FOV/40)^2 * sqrt(40/BW_kHz)
             * (1-exp(-TR/T1)) / (1-exp(-2000/T1)) * exp(-(TE-59)/T2) * MS
  SNR_b6k  = 0.079 * SNR_b0            (corrected; measured 0.077-0.081, no
                                        resolvable Delta dependence, Delta 20-45)
  T1 2.1 s (TR3000/2000 = 0.80), apparent T2 37 ms (TE34/54 = 1.71),
  MS = centre-slice multislice factor (measured 0.68 for 5 x 1.5 mm, 1.5-mm
  gaps; others estimated). Powder = per-direction corrected SNR * sqrt(N).

Run from the repository root: python docs/data/oct29_iq_table.py
"""
import csv
from math import ceil, exp, sqrt
from pathlib import Path

import numpy as np

OUT = Path(__file__).with_name("oct29_iq_table.csv")
T1, T2, T2_TRAIN = 2100.0, 37.0, 50.0
REF_SNR, RET = 86.0, 0.079
UNCORR = 0.70            # median uncorrected/corrected b6000 SNR, 20 Oct (range 0.36-0.99)
FAT_HZ = 1400.0


def psf_fwhm(etl, esp, n=128, t2=T2_TRAIN):
    """PE point-spread FWHM (px) for centric ordering, echo 1 at k=0."""
    shots = n // etl
    ky = np.arange(-n // 2, n // 2)
    echo = np.floor(np.abs(ky + 0.5) / (shots / 2))
    h = np.exp(-echo * esp / t2)
    up = 16
    p = np.abs(np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(np.pad(h, (n * (up - 1) // 2,) * 2)))))
    idx = np.flatnonzero(p >= 0.5 * p.max())
    return (idx[-1] - idx[0] + 1) / up


def m1(b, Delta, delta):
    """Phase per unit tissue velocity (rad per mm/s), rectangular lobes."""
    D, d = Delta * 1e-3, delta * 1e-3
    return D * sqrt(b / (D - d / 3))


def te_min(Delta, delta, bw):
    # Fitted to the v1.84 PPL's printed minimum TE at 25/33.3/40 kHz.
    return Delta + delta + 3.13 + 128 / bw


def esp_min(bw):
    return ceil(7.302 + 128 / bw)


def b0_model(thk, fov, bw, tr, te, ms):
    return (REF_SNR * thk / 1.5 * (fov / 40) ** 2 * sqrt(40 / bw)
            * (1 - exp(-tr / T1)) / (1 - exp(-2000 / T1)) * exp(-(te - 59) / T2) * ms)


def row(src, label, *, slices, thk, pitch, fov, tr, te, Delta, delta, bw, esp, etl, ms,
        b0=None, b6_unc=None, b6_cor=None, gef=None, note="", shots=None):
    shots = shots or 128 // etl + 1
    t_vol = shots * tr / 1000
    if b0 is None:
        b0 = b0_model(thk, fov, bw, tr, te, ms)
    if b6_cor is None:
        b6_cor = RET * b0
    if b6_unc is None:
        b6_unc = UNCORR * b6_cor
    fwhm = psf_fwhm(etl, esp) if etl > 1 else None
    ideal = psf_fwhm(128, 0.0)
    r = {
        "source": src, "protocol": label,
        "geometry": f"{slices}x{thk:g}mm" + (f" @{pitch:g}" if slices > 1 else ""),
        "TR_ms": tr, "TE_ms": te, "Delta/delta_ms": f"{Delta:g}/{delta:g}",
        "BW_kHz/ESP_ms": f"{bw:g}/{esp:g}" if esp else f"{bw:g}/-", "ETL": etl,
        "multislice_factor": ms,
        "b0_SNR": round(b0, 1),
        "b6000_SNR_uncorr": round(b6_unc, 1), "b6000_SNR_corr": round(b6_cor, 1),
        "b6000/b0": round(b6_cor / b0, 3),
        "GEF_b6000_uncorr->corr": gef or "~0.1-0.8 -> ~0.07-0.12",
        "m1_rad_per_mm_s": round(m1(6000, Delta, delta), 1),
        "PE_PSF_FWHM_px": round(fwhm, 2) if fwhm else "-",
        "PE_blur_vs_ideal_%": round(100 * (fwhm / ideal - 1)) if fwhm else "-",
        "fat_shift_px": round(FAT_HZ / (bw * 1000 / 128), 1),
        "s_per_volume": round(t_vol, 1),
        "b0_SNR_per_sqrt_s": round(b0 / sqrt(t_vol), 1),
        "b6000_corr_per_sqrt_s": round(b6_cor / sqrt(t_vol), 2),
    }
    for n in (12, 24, 30, 48):
        r[f"powder_N{n}"] = round(b6_cor * sqrt(n), 1)
    total = (28 * shots + 4) * tr / 1000          # 4 b0 + 24 b6000
    r["time_4b0+24dir"] = f"{int(total // 60)}:{int(total % 60):02d}"
    r["note"] = note + ("; b6000/dir < 3: Rician floor" if b6_cor < 3 else "")
    return r


def main():
    M, P = "measured", "projected"
    rows = [
        # --- measured, 20 October (v1.84, FOV 40, 40 kHz, ESP 11, ETL 16) ---
        row(M, "test0g Oct20", slices=1, thk=2, pitch=0, fov=40, tr=3000, te=54, Delta=40, delta=5,
            bw=40, esp=11, etl=16, ms=1, b0=165.8, b6_unc=8.2, b6_cor=12.7, gef="0.62 -> 0.07"),
        row(M, "test0h Oct20", slices=1, thk=2, pitch=0, fov=40, tr=2000, te=54, Delta=40, delta=5,
            bw=40, esp=11, etl=16, ms=1, b0=131.0, b6_unc=10.3, b6_cor=10.4, gef="0.08 -> 0.07"),
        row(M, "test0i Oct20", slices=1, thk=2, pitch=0, fov=40, tr=3000, te=34, Delta=20, delta=5,
            bw=40, esp=11, etl=16, ms=1, b0=274.0, b6_unc=20.1, b6_cor=22.3, gef="0.28 -> 0.09",
            note="dir 0.92 y (EPI-matched)"),
        row(M, "test1 Oct20 (D45)", slices=1, thk=1.5, pitch=0, fov=40, tr=2000, te=59, Delta=45, delta=5,
            bw=40, esp=11, etl=16, ms=1, b0=86.4, b6_unc=6.6, b6_cor=6.8, gef="0.12 -> 0.05"),
        row(M, "test1 Oct20 (D35)", slices=1, thk=1.5, pitch=0, fov=40, tr=2000, te=59, Delta=35, delta=5,
            bw=40, esp=11, etl=16, ms=1, b0=86.4, b6_unc=6.4, b6_cor=6.6, gef="0.16 -> 0.09"),
        row(M, "test0f Oct20 (RX180)", slices=5, thk=1.5, pitch=3, fov=40, tr=2000, te=59, Delta=45, delta=5,
            bw=40, esp=11, etl=16, ms=0.68, b0=58.6, b6_unc=4.1, b6_cor=4.2, gef="0.16 -> 0.08"),
        row(M, "test0d Oct20 (RX30)", slices=5, thk=1.5, pitch=3, fov=40, tr=2000, te=59, Delta=45, delta=5,
            bw=40, esp=11, etl=16, ms=0.68, b0=53.2, b6_unc=2.2, b6_cor=4.2, gef="0.75 -> 0.07"),
        row(M, "test0e Oct20 (RX30)", slices=5, thk=1.5, pitch=3, fov=40, tr=2000, te=59, Delta=45, delta=5,
            bw=40, esp=11, etl=16, ms=0.68, b0=54.3, b6_unc=3.0, b6_cor=4.4, gef="0.56 -> 0.07"),
        row(M, "test0 Oct20 (RX30)", slices=5, thk=1.5, pitch=2, fov=40, tr=2000, te=59, Delta=45, delta=5,
            bw=40, esp=11, etl=16, ms=0.59, b0=47.0, b6_unc=1.3, b6_cor=3.6, gef="0.83 -> 0.11",
            note="inner gaps 0.5 mm"),
        row(M, "test0c Oct20 (RX30)", slices=5, thk=1.5, pitch=2, fov=40, tr=2000, te=59, Delta=45, delta=5,
            bw=40, esp=11, etl=16, ms=0.59, b0=47.1, b6_unc=3.8, b6_cor=3.8, gef="0.05 -> 0.03",
            note="identical repeat of test0"),
        row(M, "test0b Oct20 v1.83", slices=3, thk=1, pitch=1.2, fov=35, tr=2000, te=44, Delta=30, delta=4,
            bw=40, esp=11, etl=8, ms=None, b0=55.9, b6_unc=4.9, b6_cor=5.3, gef="0.24 -> 0.12",
            note="+x, CHESS off, b10 ref"),
        row(M, "iA Oct12 v1.83 +x", slices=7, thk=1, pitch=1.2, fov=35, tr=2000, te=44, Delta=30, delta=4,
            bw=40, esp=11, etl=8, ms=None, b0=48.5, b6_unc=4.4, b6_cor=4.7, gef="0.24 (x)", note="b10 ref"),
        row(M, "iA Oct12 v1.83 +y", slices=7, thk=1, pitch=1.2, fov=35, tr=2000, te=44, Delta=30, delta=4,
            bw=40, esp=11, etl=8, ms=None, b0=48.5, b6_unc=3.9, b6_cor=5.1, gef="0.50 (y)", note="b10 ref"),
        row(M, "iA Oct12 v1.83 +z", slices=7, thk=1, pitch=1.2, fov=35, tr=2000, te=44, Delta=30, delta=4,
            bw=40, esp=11, etl=8, ms=None, b0=48.5, b6_unc=3.8, b6_cor=4.4, gef="0.34 (z)", note="b10 ref"),
        row(M, "iE Oct12 v1.83 ETL8 +y", slices=7, thk=2, pitch=1.2, fov=35, tr=3000, te=54, Delta=40, delta=4,
            bw=40, esp=11, etl=8, ms=None, b0=79.0, b6_unc=6.7, b6_cor=6.7, gef="-", note="uncorrected only; overlapping slices"),
        row(M, "iF Oct12 v1.83 ETL16 +y", slices=7, thk=2, pitch=1.2, fov=35, tr=3000, te=54, Delta=40, delta=4,
            bw=40, esp=11, etl=16, ms=None, b0=61.1, b6_unc=5.1, b6_cor=5.1, gef="-", note="uncorrected only; overlapping slices"),
        row(M, "lab EPI Oct20", slices=3, thk=2, pitch=2.2, fov=35, tr=3000, te=32, Delta=20, delta=4,
            bw=200, esp=0, etl=1, shots=16, ms=None, b0=96.3, b6_unc=4.1, b6_cor=7.9,
            gef="0.50-0.76 -> 0.05-0.08", note="16-shot EPI; 0.84 ms/line"),
    ]
    today = dict(slices=3, thk=1.5, pitch=3.5, fov=40, tr=2500, te=54, Delta=40, delta=4,
                 bw=25, esp=13, etl=16, ms=0.80)

    def proj(label, note="", **changes):
        cfg = {**today, **changes}
        if cfg["etl"] > 1 and cfg["esp"] < esp_min(cfg["bw"]):
            raise ValueError(f"{label}: ESP below PPL minimum")
        if cfg["te"] < te_min(cfg["Delta"], cfg["delta"], cfg["bw"]):
            raise ValueError(f"{label}: TE below PPL minimum")
        return row(P, label, note=note, **cfg)

    rows += [
        proj("TODAY: 3x1.5@3.5, TR2500, TE54, D40/d4, 25k", "MS 0.80 assumed (0.68-0.90)"),
        proj("  bandwidth 40k / ESP11", bw=40, esp=11),
        proj("  bandwidth 33.3k / ESP12", bw=33.3, esp=12),
        proj("  TR 2000", tr=2000),
        proj("  TR 3000", tr=3000),
        proj("  TR 4000", tr=4000),
        proj("  D20 / TE33 (min)", Delta=20, te=33),
        proj("  D30 / TE43 (min)", Delta=30, te=43),
        proj("  D45 / TE58 (min)", Delta=45, te=58),
        proj("  ETL 8 (17 shots)", etl=8),
        proj("  single slice 1.5 mm", slices=1, ms=1.0),
        proj("  single slice 2 mm", slices=1, thk=2, ms=1.0),
        proj("  3 x 2 mm @3.5", thk=2),
        proj("  5 x 1.5 mm @3.5", slices=5, ms=0.70, note="MS est. from 0.68 measured @3 mm"),
        proj("  single 2 mm, TR3000, D20/TE33", slices=1, thk=2, ms=1.0, tr=3000, Delta=20, te=33,
             note="max-SNR corner"),
        proj("Oct20 plan: 7x1@2, TR2000, TE59, D45/d5, 40k", slices=7, thk=1, pitch=2, tr=2000, te=59,
             Delta=45, delta=5, bw=40, esp=11, ms=0.55, note="MS est."),
        row(P, "lab EPI at 100 kHz (est.)", slices=3, thk=2, pitch=2.2, fov=35, tr=3000, te=35.4, Delta=20,
            delta=4, bw=100, esp=0, etl=1, shots=16, ms=None, b0=96.3 * sqrt(2) * exp(-3.4 / T2),
            note="ESP ~2.5 ms, PE 51 Hz/px"),
        row(P, "lab EPI at 50 kHz (est.)", slices=3, thk=2, pitch=2.2, fov=35, tr=3000, te=42, Delta=20,
            delta=4, bw=50, esp=0, etl=1, shots=16, ms=None, b0=96.3 * 2 * exp(-10 / T2),
            note="ESP ~4.1 ms, PE 30 Hz/px, T2* blur"),
    ]
    for r in rows:
        if r["multislice_factor"] is None:
            r["multislice_factor"] = "-"
    with OUT.open("w", newline="", encoding="utf8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT} ({len(rows)} rows)")
    return rows


if __name__ == "__main__":
    main()
