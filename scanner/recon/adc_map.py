"""Voxel-wise ADC maps, one per diffusion-weighted volume, from a recon NIfTI.

  python adc_map.py                    # scan chosen by month/date/test_num/version below
  python adc_map.py <scan>.nii.gz [--mask-frac 0.1]

Reads the files bare_bones_recon_fse.py writes next to the NIfTI:
<stem>.bval (nominal b), <stem>_beff.bval (effective b), <stem>.bvec and,
if present, <stem>.json (per-volume Delta). Works on <stem>_uncorrected.nii.gz
too (it uses the same sidecars).

ADC_i = ln(S0 / S_i) / b_i, with S0 the mean of the b=0 volumes:
  nominal:   b_i = nominal b
  effective: b_i = effective b_i - mean effective b of the b=0 volumes
             (the b=0 volumes carry a small imaging-gradient b of their own)
Units: 1e-3 mm^2/s (= um^2/ms). Voxels outside the mask, or with S <= 0, are 0.

Writes <input>_adc_nominal.nii.gz and <input>_adc_effective.nii.gz (4D, one
volume per diffusion-weighted volume, in acquisition order) and
<input>_adc_volumes.tsv describing each output volume, where <input> is the
NIfTI name without .nii.gz. Also writes the powder-averaged ADC:
<input>_adc_powder_nominal.nii.gz / _effective.nii.gz, one volume per shell
(nominal b, Delta), from ln(S0 / mean over the shell's directions of S) / b,
listed in <input>_adc_powder.tsv.
"""
import argparse
import json
from pathlib import Path

import nibabel as nib
import numpy as np

B0_MAX = 50.0   # s/mm^2; nominal b at or below this counts as a baseline

# --- FILE SELECTION (same variables as bare_bones_recon_fse.py) ---
# Used when no NIfTI is given on the command line: the recon's NIfTI for this scan.
month = "09"
date = "15"
test_num = "1_posx"
version = "v14"
base_dir = r"C:\Users\jaden\Downloads\J_Figger"
stem_name = f"FSE-DWI_{month}-{date}-2026_{version}_test{test_num}"
use_uncorrected = False      # True = <stem>_uncorrected.nii.gz (no phase correction)
filename = rf"{base_dir}\{stem_name}\{stem_name}{'_uncorrected' if use_uncorrected else ''}.nii.gz"


def image_stem(nifti):
    return str(nifti)[:-len(".nii.gz")] if str(nifti).endswith(".nii.gz") else str(Path(nifti).with_suffix(""))


def sidecar_stem(nifti):
    stem = image_stem(nifti)
    if not Path(stem + ".bval").exists() and stem.endswith("_uncorrected"):
        stem = stem[:-len("_uncorrected")]
    return stem


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("nifti", type=Path, nargs="?", default=Path(filename),
                        help="recon NIfTI (default: the file selection variables at the top)")
    parser.add_argument("--mask-frac", type=float, default=0.1,
                        help="mask = mean b0 above this fraction of its 99.5th percentile (0 = no mask)")
    args = parser.parse_args(argv)

    img = nib.load(str(args.nifti))
    data = np.asarray(img.dataobj, dtype=np.float64)
    if data.ndim != 4:
        raise ValueError(f"expected a 4D NIfTI (x, y, slice, volume), got shape {data.shape}")
    side = sidecar_stem(args.nifti)
    b_nom = np.loadtxt(side + ".bval", ndmin=1)
    beff_path = Path(side + "_beff.bval")
    b_eff = np.loadtxt(beff_path, ndmin=1) if beff_path.exists() else b_nom.copy()
    bvec = np.loadtxt(side + ".bvec", ndmin=2)
    if not len(b_nom) == len(b_eff) == bvec.shape[1] == data.shape[3]:
        raise ValueError("bval/beff/bvec lengths do not match the number of volumes")
    deltas = [None] * len(b_nom)
    if Path(side + ".json").exists():
        deltas = json.loads(Path(side + ".json").read_text()).get("BigDeltaByVolume_ms", deltas)

    is_b0 = b_nom <= B0_MAX
    if not is_b0.any():
        raise ValueError("no b=0 volume to use as the reference")
    s0 = data[..., is_b0].mean(axis=3)
    mask = s0 > 0
    if args.mask_frac > 0:
        mask &= s0 > args.mask_frac * np.percentile(s0, 99.5)
    b0_eff = b_eff[is_b0].mean()

    dw = np.flatnonzero(~is_b0)
    out = {kind: np.zeros(data.shape[:3] + (len(dw),), np.float32) for kind in ("nominal", "effective")}
    lines = ["output_volume\tsource_volume\tb_nominal\tb_effective\tDelta_ms\tgx\tgy\tgz\t"
             "median_ADC_nominal\tmedian_ADC_effective"]
    with np.errstate(divide="ignore", invalid="ignore"):
        for k, v in enumerate(dw):
            s = data[..., v]
            good = mask & (s > 0)
            log_ratio = np.log(s0 / s)
            for kind, b in (("nominal", b_nom[v]), ("effective", b_eff[v] - b0_eff)):
                adc = np.where(good, 1e3 * log_ratio / b, 0.0)
                out[kind][..., k] = adc
            med = [float(np.median(out[kind][..., k][good])) if good.any() else float("nan")
                   for kind in ("nominal", "effective")]
            lines.append(f"{k}\t{v}\t{b_nom[v]:g}\t{b_eff[v]:.6g}\t{deltas[v]}\t"
                         + "\t".join(f"{c:.6f}" for c in bvec[:, v]) + f"\t{med[0]:.4f}\t{med[1]:.4f}")

    # Powder average: per shell (nominal b, Delta), mean the signal over its
    # directions first, then ADC = ln(S0 / mean S) / b (b = the shell's mean b).
    shells = sorted({(round(float(b_nom[v])), deltas[v]) for v in dw}, key=lambda s: (s[1] or 0, s[0]))
    powder = {kind: np.zeros(data.shape[:3] + (len(shells),), np.float32) for kind in ("nominal", "effective")}
    plines = ["output_volume\tb_nominal\tb_effective_mean\tDelta_ms\tdirections\t"
              "median_ADC_nominal\tmedian_ADC_effective"]
    with np.errstate(divide="ignore", invalid="ignore"):
        for k, (b, delta) in enumerate(shells):
            vols = [v for v in dw if round(float(b_nom[v])) == b and deltas[v] == delta]
            s = data[..., vols].mean(axis=3)
            good = mask & (s > 0)
            log_ratio = np.log(s0 / s)
            beff = float(b_eff[vols].mean())
            for kind, bb in (("nominal", float(b_nom[vols].mean())), ("effective", beff - b0_eff)):
                powder[kind][..., k] = np.where(good, 1e3 * log_ratio / bb, 0.0)
            med = [float(np.median(powder[kind][..., k][good])) if good.any() else float("nan")
                   for kind in ("nominal", "effective")]
            plines.append(f"{k}\t{b}\t{beff:.6g}\t{delta}\t{len(vols)}\t{med[0]:.4f}\t{med[1]:.4f}")

    stem = image_stem(args.nifti)   # outputs follow the input, e.g. <stem>_uncorrected_adc_*
    maps = {f"adc_{kind}": arr for kind, arr in out.items()}
    maps.update({f"adc_powder_{kind}": arr for kind, arr in powder.items()})
    for name, arr in maps.items():
        res = nib.Nifti1Image(arr, img.affine, img.header)
        res.header.set_data_dtype(np.float32)
        res.header["descrip"] = f"{name.replace('_', ' ')}, 1e-3 mm2/s"[:80].encode()
        nib.save(res, f"{stem}_{name}.nii.gz")
    Path(stem + "_adc_volumes.tsv").write_text("\n".join(lines) + "\n")
    Path(stem + "_adc_powder.tsv").write_text("\n".join(plines) + "\n")
    print(f"{len(dw)} ADC volumes and {len(shells)} powder shells from {int(is_b0.sum())} b0; "
          f"mask {int(mask.sum())} voxels")
    print("\n".join(lines))
    print("\n".join(plines))
    print(f"wrote {stem}_" + ", _".join(f"{n}.nii.gz" for n in maps) + ", _adc_volumes.tsv, _adc_powder.tsv")


if __name__ == "__main__":
    main()
