"""Off-centre b6000 slices (2026-10-20 test0 series): deterministic per-echo and random per-shot corrections combined.

Support: from the b0 image of the same slice after subtracting its volume-navigator per-echo phase (the off-centre
b0 is itself ghosted). Navigator per-echo phase ip_e = angle(sum_x nav_e conj(nav_1)) is subtracted from the
k-space rows of echo e (oct20_ghost.apply_shot_phase with echo groups). Per-shot correction: oct20_ghost.pocs_phase
with shot groups. Variants: none, navigator only, shot only, navigator (own b6000 volume) + shot, navigator (b0
volume) + shot. Writes docs/data/oct20_offcentre_b6000.csv. Run from the repository root.
"""
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oct20_common as c  # noqa: E402
import oct20_ghost as g  # noqa: E402


def nav_phase(tag, v, sl):
    nav = c.split(tag, v, sl)["vol_nav"]
    return np.angle(np.sum(nav * np.conj(nav[0:1]), axis=-1))


def to_k(img):
    return np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(img)))


def main():
    rows = []
    for tag in ["test0", "test0c", "test0d", "test0e", "test0f"]:
        p = c.protocol(tag)
        for sl, z in enumerate(p["slice_offsets_mm"]):
            if abs(z) < 0.1:
                continue
            k0, echo, shot = c.kspace(tag, 0, sl)
            ip0 = nav_phase(tag, 0, sl)
            sup = g.support_mask(np.abs(g.apply_shot_phase(k0, echo, ip0, np.zeros(16))))
            k1, _, _ = c.kspace(tag, 1, sl)
            ip1 = nav_phase(tag, 1, sl)
            zeros = np.zeros(16)
            nav_own = g.apply_shot_phase(k1, echo, ip1, zeros)
            nav_b0 = g.apply_shot_phase(k1, echo, ip0, zeros)
            rows.append(dict(
                tag=tag, z_mm=round(z, 2), rx_gain=p["rx_gain"],
                gef_before=g.ghost_metrics(np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k1))), sup)["gef"],
                gef_nav=g.ghost_metrics(nav_own, sup)["gef"],
                gef_shot=g.pocs_phase(k1, sup, group=shot)["after"]["gef"],
                gef_nav_shot=g.pocs_phase(to_k(nav_own), sup, group=shot)["after"]["gef"],
                gef_b0nav_shot=g.pocs_phase(to_k(nav_b0), sup, group=shot)["after"]["gef"]))
            print(rows[-1], flush=True)
    with (HERE / "oct20_offcentre_b6000.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    a = np.array([[r[k] for k in ("gef_before", "gef_nav", "gef_shot", "gef_nav_shot", "gef_b0nav_shot")] for r in rows])
    print("median before / nav / shot / nav+shot / b0nav+shot:", np.round(np.median(a, 0), 3))


if __name__ == "__main__":
    main()
