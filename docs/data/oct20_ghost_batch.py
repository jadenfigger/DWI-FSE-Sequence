"""Per-volume, per-slice ghost metrics and per-shot autofocus for every 2026-10-20 FSE acquisition.

Writes docs/data/oct20_ghost_fse.csv. For each acquired volume and slice: GEF before, after true per-shot
constant+readout-linear phase correction, and after the same correction with a random 16-row grouping
(control: same number of free parameters, no acquisition structure). Support comes from the scan's own b0
(volume 0) at that slice, or from test0i b0 for test2 (same FOV 40 mm, z = 0, 2 mm, TE34).
Run from the repository root: python docs/data/oct20_ghost_batch.py
"""
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oct20_common as c  # noqa: E402
import oct20_ghost as g  # noqa: E402

OUT = Path(__file__).resolve().parent / "oct20_ghost_fse.csv"


def main():
    rng = np.random.default_rng(20261020)
    rows = []
    for tag in c.TAGS:
        if tag == "test2":
            continue                                   # 128 single-line shots: handled in oct20_ghost_lines.py
        p = c.protocol(tag)
        im = c.images_complex(tag)
        ok = c.acquired_volumes(tag)
        for sl, z in enumerate(p["slice_offsets_mm"]):
            sup = g.support_mask(np.abs(im[0, sl]))
            for v in np.flatnonzero(ok):
                r = p["b_rows"][p["row_per_volume"][v]]
                k, echo, shot = c.kspace(tag, v, sl)
                af = g.autofocus(k, shot, sup)
                fake = rng.permutation(np.repeat(np.arange(shot.max() + 1), p["etl"]))
                ff = g.autofocus(k, fake, sup, n_starts=3)
                a = np.angle(np.exp(1j * (af["a"] - np.angle(np.mean(np.exp(1j * af["a"]))))))
                b = af["b"] - af["b"].mean()
                rows.append(dict(
                    tag=tag, volume=int(v), slice=sl, z_mm=round(z, 3), b=r["b"],
                    gx=r["x"] / 1000, gy=r["y"] / 1000, gz=r["z"] / 1000,
                    Delta_ms=r["big_delta_us"] / 1000, delta_ms=r["small_delta_us"] / 1000,
                    te_ms=p["te_ms"], tr_ms=p["tr_ms"], thk_mm=p["thickness_mm"], etl=p["etl"],
                    rx_gain=p["rx_gain"], sigma=af["before"]["sigma"],
                    snr_support_before=af["before"]["snr_support_rms"], snr_support_after=af["after"]["snr_support_rms"],
                    gef_before=af["before"]["gef"], gef_after_shot=af["after"]["gef"], gef_after_fake=ff["after"]["gef"],
                    shot_phase_sd_deg=float(np.degrees(np.sqrt(np.mean(a ** 2)))),
                    shot_linear_sd_rad=float(np.sqrt(np.mean(b ** 2))),
                    shot_a_deg=" ".join(f"{x:.0f}" for x in np.degrees(af["a"])),
                    shot_b_rad=" ".join(f"{x:.2f}" for x in af["b"])))
                print(f"{tag} v{v} z{z:+.1f} b{r['b']:.0f}: GEF {rows[-1]['gef_before']:.3f} -> "
                      f"{rows[-1]['gef_after_shot']:.3f} (fake {rows[-1]['gef_after_fake']:.3f})", flush=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
