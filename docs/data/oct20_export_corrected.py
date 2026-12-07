"""Export phase-corrected 2026-10-20 images as NIfTI into runs/oct20_corrected/ (local, git-ignored).

Per FSE scan (complete volumes only; all slices), in the orientation of scanner/recon/bare_bones_recon_fse.py
(x = readout, y = phase encode, z = slice, t = volume; same affine conventions, so they overlay the folder NIfTIs):
  <tag>_navphase.nii.gz        slice-phase corrected: the per-echo phase measured by the volume navigator of the
                               SAME SLICE's b0/b10 volume (angle(sum_x nav_e conj(nav_1))) is subtracted from every
                               k-space row of echo e, in every volume. Phase only (no amplitude deramp), so it differs
                               from the folder NIfTIs (navigator 'deramp' + phase, each volume's own navigator) only by
                               the amplitude deramp and the choice of navigator volume.
  <tag>_navphase_shotphase.nii.gz
                               additionally motion corrected: one constant + readout-linear phase per acquisition
                               shot, estimated by support-constrained alternating projection (oct20_ghost.pocs_phase)
                               with the head support taken from that slice's navphase-corrected b0/b10 image. Image-
                               based estimate, not a navigator measurement: see the report's limitations.
EPI (vendor-processed k-space, Nyquist correction already applied by the console):
  EPI_shotphase.nii.gz         per-shot correction over the 16 interleaves (shot = row mod 16).
  EPI_uncorrected.nii.gz       plain FFT of the same k-space, for comparison.
test2 (single echo, one k-space line per excitation, no navigator) cannot be corrected and is not exported.
Each file has .bval, .bvec and a .json with the processing description and per volume/slice GEF before/after.
Run from the repository root: python docs/data/oct20_export_corrected.py
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oct20_common as c  # noqa: E402
import oct20_ghost as g  # noqa: E402
import bare_bones_recon_fse as recon  # noqa: E402
from get_mrd_3d4 import get_mrd_3d4  # noqa: E402

OUT = c.ROOT / "runs/oct20_corrected"


def nav_phase(tag, v, sl):
    nav = c.split(tag, v, sl)["vol_nav"]
    return np.angle(np.sum(nav * np.conj(nav[0:1]), axis=-1))


def to_k(img):
    return np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(img)))


def save(stack, stem, fov_mm, dz_mm, z0_mm, bval, bvec, meta):
    """stack: (volume, slice, PE, RO) magnitude."""
    vol = np.transpose(np.abs(stack), (3, 2, 1, 0)).astype(np.float32)        # RO, PE, slice, volume
    recon.write_nifti(vol, str(stem) + ".nii.gz", fov_mm, dz_mm, z0_mm,
                      "b=" + ",".join(f"{b:g}" for b in bval))
    Path(str(stem) + ".bval").write_text(" ".join(f"{b:g}" for b in bval) + "\n")
    Path(str(stem) + ".bvec").write_text("\n".join(" ".join(f"{x:.6f}" for x in row) for row in np.asarray(bvec).T) + "\n")
    Path(str(stem) + ".json").write_text(json.dumps(meta, indent=1))


def export_fse(tag):
    p = c.protocol(tag)
    vols = np.flatnonzero(c.acquired_volumes(tag))
    S, N, R = p["n_slices"], p["pe_lines"], p["no_samples"]
    nav_img = np.zeros((len(vols), S, N, R), np.complex64)
    full_img = np.zeros_like(nav_img)
    gef = []
    for sl in range(S):
        k0, echo, shot = c.kspace(tag, 0, sl)
        ip = nav_phase(tag, 0, sl)
        zeros = np.zeros(len(ip))
        sup = g.support_mask(np.abs(g.apply_shot_phase(k0, echo, ip, zeros)))
        for i, v in enumerate(vols):
            k, _, _ = c.kspace(tag, v, sl)
            plain = np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k)))
            nav_img[i, sl] = g.apply_shot_phase(k, echo, ip, zeros)
            r = g.pocs_phase(to_k(nav_img[i, sl]), sup, group=shot)
            full_img[i, sl] = r["img_after"]
            gef.append(dict(volume=int(v), slice=sl, z_mm=p["slice_offsets_mm"][sl],
                            gef_uncorrected=g.ghost_metrics(plain, sup)["gef"],
                            gef_navphase=g.ghost_metrics(nav_img[i, sl], sup)["gef"],
                            gef_navphase_shotphase=r["after"]["gef"]))
    offsets = np.asarray(p["slice_offsets_mm"], float)
    dz, z0 = recon.slice_axis(offsets, p["thickness_mm"] if S == 1 else (p["slice_separation_mm"] or 1.0), S)
    rows = [p["b_rows"][p["row_per_volume"][v]] for v in vols]
    bval = [r["b"] for r in rows]
    bvec = [[0, 0, 0] if r["b"] == 0 else np.array([r["x"], r["y"], r["z"]]) / np.linalg.norm([r["x"], r["y"], r["z"]])
            for r in rows]
    base = dict(source_mrd=str(c.SCANS[tag]["mrd"].relative_to(c.ROOT)), volumes=[int(v) for v in vols],
                b=bval, Delta_ms=[r["big_delta_us"] / 1000 for r in rows], delta_ms=[r["small_delta_us"] / 1000 for r in rows],
                slice_offsets_mm=list(map(float, offsets)), axes="x readout, y phase encode, z slice, t volume",
                gef_per_volume_slice=gef)
    d = OUT / tag
    d.mkdir(parents=True, exist_ok=True)
    save(nav_img, d / f"{tag}_navphase", p["fov_mm"], dz, z0, bval, np.array(bvec, float).T,
         dict(base, correction="volume-navigator per-echo phase (b0/b10 navigator of the same slice), phase only"))
    save(full_img, d / f"{tag}_navphase_shotphase", p["fov_mm"], dz, z0, bval, np.array(bvec, float).T,
         dict(base, correction="navphase + per-shot constant/readout-linear phase (oct20_ghost.pocs_phase, shot groups)"))
    return gef


def export_epi():
    k, _, _ = get_mrd_3d4(c.EPI_DIR / "EPI-DWI_10-20-2026_test0_o.MRD")
    k = k[:, 0, :, 0]
    E, S, N, R = k.shape
    plain = np.zeros(k.shape, np.complex64)
    corr = np.zeros_like(plain)
    gef = []
    for s in range(S):
        img0 = np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k[0, s])))
        sup = g.support_mask(np.abs(img0))
        for v in range(E):
            r = g.pocs_phase(k[v, s], sup, group=np.arange(N) % 16)
            plain[v, s], corr[v, s] = r["img_before"], r["img_after"]
            gef.append(dict(volume=v, slice=s, gef_uncorrected=r["before"]["gef"], gef_shotphase=r["after"]["gef"]))
    ep = c.epi_protocol()
    # display orientation of the FSE images: read axis reversed (oct20_common.epi_images)
    plain, corr = plain[..., ::-1], corr[..., ::-1]
    bval = ep["b"]
    bvec = np.array(ep["vec"], float).T
    offs = np.asarray(ep["slice_offsets_mm"], float)
    dz, z0 = recon.slice_axis(offs, ep["thickness_mm"], S)
    d = OUT / "EPI"
    d.mkdir(parents=True, exist_ok=True)
    meta = dict(source_mrd="experiments/EPI-DWI_10-20-2026_test0/EPI-DWI_10-20-2026_test0_o.MRD", b=bval,
                Delta_ms=ep["big_delta_ms"], delta_ms=ep["small_delta_ms"], slice_offsets_mm=list(map(float, offs)),
                fov_mm=ep["fov_mm"], matrix="128 PE x 168 read (pixels 0.273 x 0.208 mm; the NIfTI x spacing is FOV/168)",
                axes="x readout (reversed to the FSE display), y phase encode, z slice, t volume", gef_per_volume_slice=gef)
    for name, arr, note in (("EPI_uncorrected", plain, "plain FFT of vendor-processed k-space"),
                            ("EPI_shotphase", corr, "per-shot constant/readout-linear phase over 16 interleaves")):
        vol = np.transpose(np.abs(arr), (3, 2, 1, 0)).astype(np.float32)
        import nibabel as nib
        aff = np.diag([ep["fov_mm"] / R, ep["fov_mm"] / N, dz, 1.0])
        aff[:3, 3] = [-ep["fov_mm"] / 2, -ep["fov_mm"] / 2, z0]
        img = nib.Nifti1Image(vol, aff)
        img.header.set_xyzt_units("mm")
        nib.save(img, str(d / f"{name}.nii.gz"))
        (d / f"{name}.bval").write_text(" ".join(f"{b:g}" for b in bval) + "\n")
        (d / f"{name}.bvec").write_text("\n".join(" ".join(f"{x:.6f}" for x in row) for row in bvec) + "\n")
        (d / f"{name}.json").write_text(json.dumps(dict(meta, correction=note), indent=1))
    return gef


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {}
    for tag in c.TAGS:
        if tag == "test2":
            continue
        gef = export_fse(tag)
        hb = [x for x in gef if x["volume"] > 0]
        summary[tag] = dict(n=len(gef), median_high_b=dict(
            uncorrected=float(np.median([x["gef_uncorrected"] for x in hb])) if hb else None,
            navphase=float(np.median([x["gef_navphase"] for x in hb])) if hb else None,
            navphase_shotphase=float(np.median([x["gef_navphase_shotphase"] for x in hb])) if hb else None))
        print(tag, summary[tag], flush=True)
    summary["EPI"] = export_epi()
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
