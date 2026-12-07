"""Lateral high-b streak in off-centre FSE slices (2026-10-20): signal retention from the volume navigator.

The b6000 images of positive-z slices show a bright PE-direction streak at a fixed readout column outside the
brain. The volume navigator (16-echo unencoded train, first shot of each volume) gives the readout projection of
the whole slice without phase encoding, so it measures the tissue signal at that column directly, free of the PE
smear. Retention = navigator echo-1 projection at b6000 / at b0 (background-subtracted, same slice and scan).
Apparent ADC = -ln(retention) / 6000 (nominal b, mm^2/s), reported in 1e-3 mm^2/s.
Streak column = argmax of the column-median b6000 image magnitude outside the central brain columns.
Writes docs/data/oct20_fat_streak.csv. Run from the repository root.
"""
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oct20_common as c  # noqa: E402


def projection(nav):
    return np.abs(np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(nav, axes=1), axis=1), axes=1))


def main():
    rows = []
    for tag in ["test0", "test0c", "test0d", "test0e", "test0f"]:
        p = c.protocol(tag)
        im = c.images(tag)
        for sl, z in enumerate(p["slice_offsets_mm"]):
            pr = [projection(c.split(tag, v, sl)["vol_nav"])[0] for v in (0, 1)]
            bg = [np.median(np.concatenate([x[4:16], x[-16:-4]])) for x in pr]
            sig = [np.clip(x - b, 0, None) for x, b in zip(pr, bg)]
            colmed = np.median(im[1, sl], axis=0)
            brain = slice(50, 90)
            mask = np.ones(colmed.size, bool)
            mask[brain] = False
            mask[:8] = mask[-8:] = False
            sc = int(np.flatnonzero(mask)[np.argmax(colmed[mask])])
            w = slice(sc - 2, sc + 3)
            ret_s = sig[1][w].sum() / sig[0][w].sum()
            ret_b = sig[1][brain].sum() / sig[0][brain].sum()
            rows.append(dict(tag=tag, slice=sl, z_mm=round(z, 2), rx_gain=p["rx_gain"], streak_col=sc,
                             streak_colmedian_over_bg=float(colmed[sc] / np.median(colmed)),
                             streak_retention=float(ret_s), brain_retention=float(ret_b),
                             streak_adc_e3=float(-np.log(max(ret_s, 1e-6)) / 6000 * 1e3),
                             brain_adc_e3=float(-np.log(max(ret_b, 1e-6)) / 6000 * 1e3),
                             streak_b0_fraction_of_brain=float(sig[0][w].sum() / sig[0][brain].sum())))
            r = rows[-1]
            print(f"{tag} z{z:+.1f}: col {sc} streak/bg {r['streak_colmedian_over_bg']:.1f}  retention streak "
                  f"{ret_s:.2f} (ADC {r['streak_adc_e3']:.2f}) vs brain {ret_b:.3f} (ADC {r['brain_adc_e3']:.2f})")
    with (HERE / "oct20_fat_streak.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
