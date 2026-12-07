"""Depth profile of b6000/b0 retention in per-shot-corrected centre-slice images (2026-10-20), FSE versus EPI.

Rows inside the oct20_snr brain mask are binned by distance from the dorsal brain edge (surface-coil side);
retention = mean smoothed (1 px) b6000 magnitude / mean smoothed b0 magnitude per bin. b6000 images are per-shot
corrected (oct20_ghost.pocs_phase; FSE shot groups, EPI shot = row % 16). Descriptive only: no noise-floor
correction, and residual banding (test0i) redistributes signal between rows. Run from the repository root.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oct20_common as c  # noqa: E402
import oct20_ghost as g  # noqa: E402
from get_mrd_3d4 import get_mrd_3d4  # noqa: E402

BINS = [(0, 1.5), (1.5, 3), (3, 4.5), (4.5, 6), (6, 8), (8, 11)]


def profile(b0, b6, mask, px_mm):
    b0s, b6s = ndi.gaussian_filter(b0, 1), ndi.gaussian_filter(b6, 1)
    rows = np.flatnonzero(mask.any(1))
    d = (rows - rows.min()) * px_mm
    a = np.array([b0s[r, mask[r]].mean() for r in rows])
    b = np.array([b6s[r, mask[r]].mean() for r in rows])
    return [float(b[(d >= lo) & (d < hi)].mean() / a[(d >= lo) & (d < hi)].mean())
            if np.any((d >= lo) & (d < hi)) else np.nan for lo, hi in BINS]


def main():
    masks = np.load(HERE / "oct20_brain_masks.npz")
    for tag in ["test0i", "test0g", "test0h", "test1"]:
        im = c.images_complex(tag)
        k, _, shot = c.kspace(tag, 1, 0)
        r = g.pocs_phase(k, g.support_mask(np.abs(im[0, 0])), group=shot)
        print(tag, np.round(profile(np.abs(im[0, 0]), np.abs(r["img_after"]), masks[f"mask_{tag}"], 40 / 128), 3))
    k, _, _ = get_mrd_3d4(c.EPI_DIR / "EPI-DWI_10-20-2026_test0_o.MRD")
    k = k[:, 0, :, 0]
    img0 = np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k[0, 1])))
    r = g.pocs_phase(k[1, 1], g.support_mask(np.abs(img0)), group=np.arange(k.shape[2]) % 16)
    print("EPI", np.round(profile(np.abs(img0)[:, ::-1], np.abs(r["img_after"])[:, ::-1],
                                  masks["mask_EPI_native"], 35 / 128), 3))
    print("bins (mm from dorsal brain edge):", BINS)


if __name__ == "__main__":
    main()
