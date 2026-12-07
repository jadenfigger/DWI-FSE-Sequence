"""Text-free 2 x 2 comparison: FSE test0g (TE54, TR3000, 2 mm, Delta40, b6000 along (-0.77, 0, 0.60)) versus the lab EPI
(TE32, TR3000, 2 mm, Delta20, b6000 along (-0.08, 0.92, 0.38)), centre slice, b0 and b6000, both per-shot phase corrected.
test0g is the cleanest corrected FSE at the EPI's TR and thickness; test0i matches the EPI direction and Delta but keeps
residual banding after correction. Images from runs/oct20_corrected (oct20_export_corrected.py). Rows: FSE, EPI;
columns: b0, b6000. Same physical scale and crop size; each panel windowed from a lightly smoothed
copy (b0: 1.15 x maximum; b6000: 99.8th percentile).
Writes docs/figures/physical_scanner_2026-10-20/fse_vs_epi.png. Run from the repository root.
"""
from pathlib import Path

import matplotlib
import nibabel as nib
import numpy as np
from scipy import ndimage as ndi

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CORR = ROOT / "runs/oct20_corrected"
CROP_W, CROP_H = 23.0, 15.5          # mm, readout x phase encode


def load(path, sl):
    a = np.asarray(nib.load(path).dataobj)
    return a[:, :, sl, 0].T, a[:, :, sl, 1].T          # rows = phase encode, cols = readout


def extent(shape, fov_x, fov_y):
    ny, nx = shape
    return [-fov_x / 2, fov_x / 2, fov_y / 2, -fov_y / 2], fov_x / nx, fov_y / ny


def centre(b0, dx, dy):
    m = b0 > 0.35 * np.percentile(b0, 99.5)
    yy, xx = np.nonzero(m)
    return (xx.mean() - b0.shape[1] / 2 + 0.5) * dx, (yy.mean() - b0.shape[0] / 2 + 0.5) * dy


def main():
    f0, f6 = load(CORR / "test0g/test0g_navphase_shotphase.nii.gz", 0)
    e0, e6 = load(CORR / "EPI/EPI_shotphase.nii.gz", 1)
    fe, fdx, fdy = extent(f0.shape, 40.0, 40.0)
    ee, edx, edy = extent(e0.shape, 35.0, 35.0)
    rows = [((f0, f6), fe, centre(f0, fdx, fdy)), ((e0, e6), ee, centre(e0, edx, edy))]

    fig, ax = plt.subplots(2, 2, figsize=(7.6, 5.2), facecolor="black")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01, wspace=0.02, hspace=0.03)
    for r, ((b0, b6), ext, (cx, cy)) in enumerate(rows):
        for c, img in enumerate((b0, b6)):
            a = ax[r, c]
            a.imshow(img, cmap="gray", extent=ext, interpolation="lanczos",
                     vmin=0, vmax=(np.percentile(ndi.gaussian_filter(img, 1.5), 99.8) if c
                                     else 1.15 * ndi.gaussian_filter(img, 1.0).max()))
            a.set_xlim(cx - CROP_W / 2, cx + CROP_W / 2)
            a.set_ylim(cy + CROP_H / 2 + 0.5, cy - CROP_H / 2 + 0.5)
            a.set_aspect("equal")
            a.axis("off")
    out = ROOT / "docs/figures/physical_scanner_2026-10-20/fse_vs_epi.png"
    fig.savefig(out, dpi=200, facecolor="black")
    print("wrote", out)


if __name__ == "__main__":
    main()
