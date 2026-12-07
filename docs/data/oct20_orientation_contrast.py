"""Orientation contrast at b6000: 12 October iA (v1.83) centre slice along x, y, z and their geometric mean, after
per-shot phase correction (oct20_ghost.pocs_phase), plus the left/right intensity ratio of today's corrected b6000
images, which flips with the sign of the direction's x component. Writes
docs/figures/physical_scanner_2026-10-20/b6000_orientation.png. Run from the repository root.
"""
import sys
from pathlib import Path

import matplotlib
import nibabel as nib
import numpy as np
from scipy import ndimage as ndi

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oct20_ghost as g  # noqa: E402
from oct12_load import load  # noqa: E402

ROOT = HERE.parents[1]


def main():
    s = load("iA")
    sl, L, N = 3, s["L"], s["N"]
    shot = np.empty(N, int)
    shot[s["rows"]] = np.arange(N) // L
    k = s["kspace"][:, sl]
    b0 = np.abs(np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k[0]))))
    sup = g.support_mask(b0)
    sm = lambda a: ndi.gaussian_filter(a, 0.8)
    im = {lab: sm(np.abs(g.pocs_phase(k[v], sup, group=shot)["img_after"]))
          for v, lab in ((7, "b6000 x (read)"), (8, "b6000 y (phase)"), (9, "b6000 z (slice)"))}
    geo = np.cbrt(np.prod(np.stack(list(im.values())), axis=0))
    panels = [("b10", sm(b0))] + list(im.items()) + [("b6000 geometric mean x, y, z", geo)]
    fig, ax = plt.subplots(1, len(panels), figsize=(3.0 * len(panels), 3.2))
    for a, (lab, img) in zip(ax, panels):
        a.imshow(img, cmap="gray", vmax=np.percentile(img, 99.5))
        a.set_title(lab, fontsize=9, color="#0b0b0b")
        a.set_xlim(25, 105)
        a.set_ylim(100, 30)
        a.axis("off")
    fig.suptitle("12 October iA, centre slice, per-shot corrected: b6000 contrast depends on the gradient direction "
                 "(bright = structure perpendicular to it); bright points are unsuppressed fat (CHESS off)",
                 fontsize=9, color="#52514e")
    fig.tight_layout()
    out = ROOT / "docs/figures/physical_scanner_2026-10-20/b6000_orientation.png"
    fig.savefig(out, dpi=150, facecolor="white")
    print("wrote", out)

    for tag, v in (("test0c", 1), ("test0h", 1), ("test0g", 1), ("test1", 1), ("test1", 2), ("test0i", 1)):
        c = np.asarray(nib.load(ROOT / f"runs/oct20_corrected/{tag}/{tag}_navphase_shotphase.nii.gz").dataobj)
        z = c.shape[2] // 2
        a, b = ndi.gaussian_filter(c[:, :, z, 0].T, 1), ndi.gaussian_filter(c[:, :, z, v].T, 1)
        m = a > 0.3 * a.max()
        lr = lambda x: x[:, :60][m[:, :60]].mean() / x[:, 60:][m[:, 60:]].mean()
        print(f"{tag} v{v}: left/right mean ratio b0 {lr(a):.2f}, b6000 {lr(b):.2f}")


if __name__ == "__main__":
    main()
