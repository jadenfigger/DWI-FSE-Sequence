"""Ghost metrics and per-shot phase correction for the lab EPI (2026-10-20 and 2026-10-12 in vivo) and the
single-echo FSE test2, plus the model-free adjacent-line phase-step statistic for every sequence.

EPI k-space: vendor-processed <stem>_o.MRD (128 PE x 168 read), multi-shot interleaved: epidw_509_SH_MAZ04.ppl with
no_views 16 / views_per_seg 1 gives 16 segments; each shot's echo train steps ky by 16 rows (gp_var_blip *
no_segments) from a shot-dependent start (current_segment * gp_var_mu_cor), so row r belongs to shot r % 16. Raw
experiment 0 is the Nyquist-reference navigator scan and is absent from the processed file.
Per-shot correction uses oct20_ghost.pocs_phase with groups = shot (constant + readout-linear phase). Controls:
contiguous 8-row groups (same parameter count, no shot structure) and random 16-group permutations.

Adjacent-line phase step: angle(sum_x k[r+1, x] conj(k[r, x])) over central rows (sorted k-space). For a smooth
object it is small and reproducible; independent per-shot phase errors make it random. Reported as the circular
SD (degrees). Rows used: FSE 52-76 (k-space centre 64), EPI 18-39 (centre 28).

Writes docs/data/oct20_ghost_epi.csv and docs/data/oct20_adjacent_phase.csv.
Run from the repository root: python docs/data/oct20_ghost_epi.py
"""
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oct20_common as c  # noqa: E402
import oct20_ghost as g  # noqa: E402
from get_mrd_3d4 import get_mrd_3d4  # noqa: E402

EPI = {"EPI-1020": c.EXP / "EPI-DWI_10-20-2026_test0" / "EPI-DWI_10-20-2026_test0_o.MRD",
       "EPI-1012-invivoA": c.EXP / "EPI-DWI_10-12-2026_invivoA" / "EPI-DWI_10-12-2026_invivoA_o.MRD"}
EPI_HDR = {"EPI-1020": c.EXP / "EPI-DWI_10-20-2026_test0" / "EPI-DWI_10-20-2026_test0.MRD",
           "EPI-1012-invivoA": c.EXP / "EPI-DWI_10-12-2026_invivoA" / "EPI-DWI_10-12-2026_invivoA.MRD"}


def circ_sd_deg(d):
    return float(np.degrees(np.sqrt(-2 * np.log(max(np.abs(np.mean(np.exp(1j * d))), 1e-12)))))


def adjacent_phase(k, rows):
    K = k[rows]
    return np.angle(np.sum(K[1:] * np.conj(K[:-1]), axis=1))


def epi_rows(key):
    t = c18_header(EPI_HDR[key])
    nb = int(c.c18._var(t, "no_b_steps"))
    b = c.c18._array(t, "b_steps_array")[:nb]
    vec = c.c18._array(t, "diff_grad_dir")[:3 * nb].reshape(nb, 3) / 1000.0
    return b, vec, c.c18._var(t, "big_delta") / 1000, c.c18._var(t, "sm_delta") / 1000, c.c18._slice_offsets(t)


def c18_header(path):
    return c.c18._read_header(path)


def main():
    rng = np.random.default_rng(20261020)
    ghost_rows, adj_rows = [], []
    for key, path in EPI.items():
        k, dims, _ = get_mrd_3d4(path)
        k = k[:, 0, :, 0]
        b, vec, Delta, delta, offs = epi_rows(key)
        E, S = k.shape[:2]
        for s in range(S):
            sup = g.support_mask(np.abs(np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k[0, s])))))
            inter = np.arange(k.shape[2]) % 16
            contig = np.arange(k.shape[2]) // 8
            for v in range(E):
                ri = g.pocs_phase(k[v, s], sup, group=inter)
                rq = g.pocs_phase(k[v, s], sup, group=contig)
                fk = [g.pocs_phase(k[v, s], sup, group=rng.permutation(inter))["after"]["gef"] for _ in range(3)]
                bi = v % len(b)
                ghost_rows.append(dict(scan=key, volume=v, slice=s, z_mm=offs[s], b=float(b[bi]),
                                       gx=vec[bi, 0], gy=vec[bi, 1], gz=vec[bi, 2], Delta_ms=Delta, delta_ms=delta,
                                       gef_before=ri["before"]["gef"], gef_after_shot=ri["after"]["gef"],
                                       gef_after_contiguous=rq["after"]["gef"], gef_after_fake=float(np.mean(fk)),
                                       snr_support_before=ri["before"]["snr_support_rms"],
                                       snr_support_after=ri["after"]["snr_support_rms"],
                                       shot_phase_sd_deg=circ_sd_deg(ri["a"])))
                adj_rows.append(dict(scan=key, volume=v, slice=s, b=float(b[bi]), gx=vec[bi, 0], gy=vec[bi, 1],
                                     gz=vec[bi, 2], Delta_ms=Delta,
                                     adj_phase_circsd_deg=circ_sd_deg(adjacent_phase(k[v, s], np.arange(18, 40)))))
                print(f"{key} s{s} v{v} b{b[bi]:.0f}: GEF {ghost_rows[-1]['gef_before']:.3f} -> "
                      f"{ghost_rows[-1]['gef_after_shot']:.3f} (contig {ghost_rows[-1]['gef_after_contiguous']:.3f}, "
                      f"fake {ghost_rows[-1]['gef_after_fake']:.3f}); adjacent-phase SD "
                      f"{adj_rows[-1]['adj_phase_circsd_deg']:.0f}", flush=True)

    # test2: single echo, one PE line per excitation; support from test0i b0 (same geometry, nearest in time)
    sup = g.support_mask(np.abs(c.images_complex("test0i")[0, 0]))
    k2, _, _ = c.kspace("test2", 0, 0)
    gm = g.ghost_metrics(np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k2))), sup)
    p2 = c.protocol("test2")
    r2 = p2["b_rows"][0]
    ghost_rows.append(dict(scan="test2", volume=0, slice=0, z_mm=0.0, b=r2["b"], gx=r2["x"] / 1000, gy=r2["y"] / 1000,
                           gz=r2["z"] / 1000, Delta_ms=r2["big_delta_us"] / 1000, delta_ms=r2["small_delta_us"] / 1000,
                           gef_before=gm["gef"], gef_after_shot=np.nan, gef_after_contiguous=np.nan,
                           gef_after_fake=np.nan, snr_support_before=gm["snr_support_rms"], snr_support_after=np.nan,
                           shot_phase_sd_deg=np.nan))
    # adjacent-line phase for every FSE volume at its centre slice
    for tag in c.TAGS:
        p = c.protocol(tag)
        zi = int(np.argmin(np.abs(np.array(p["slice_offsets_mm"]))))
        for v in np.flatnonzero(c.acquired_volumes(tag)):
            k, _, _ = c.kspace(tag, v, zi)
            r = p["b_rows"][p["row_per_volume"][v]]
            adj_rows.append(dict(scan=tag, volume=int(v), slice=zi, b=r["b"], gx=r["x"] / 1000, gy=r["y"] / 1000,
                                 gz=r["z"] / 1000, Delta_ms=r["big_delta_us"] / 1000,
                                 adj_phase_circsd_deg=circ_sd_deg(adjacent_phase(k, np.arange(52, 77)))))
    for name, rows in (("oct20_ghost_epi.csv", ghost_rows), ("oct20_adjacent_phase.csv", adj_rows)):
        with (HERE / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print("test2 GEF", round(gm["gef"], 3), "SNR_support", round(gm["snr_support_rms"], 2))
    epi_corrected_adc()


def epi_corrected_adc():
    """Brain-ROI SNR and two-point ADC of today's EPI centre slice before and after per-shot correction, with the
    oct20_snr.py native-grid brain mask and noise columns (12 October SNR convention)."""
    k, _, _ = get_mrd_3d4(EPI["EPI-1020"])
    k = k[:, 0, :, 0]
    s = 1
    img0 = np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k[0, s])))
    r = g.pocs_phase(k[1, s], g.support_mask(np.abs(img0)), group=np.arange(k.shape[2]) % 16)
    mask = np.load(HERE / "oct20_brain_masks.npz")["mask_EPI_native"]

    def amp(img):
        I = np.abs(img)[:, ::-1]
        bg = np.concatenate([I[4:124, 2:16].ravel(), I[4:124, 152:166].ravel()])
        sig = np.sqrt(np.mean(bg ** 2) / 2)
        return np.sqrt(max(np.mean(I[mask] ** 2) - 2 * sig ** 2, 0)), sig

    (s0, n0), (s1, n1), (s1c, n1c) = amp(img0), amp(r["img_before"]), amp(r["img_after"])
    print(f"EPI centre slice brain SNR: b0 {s0 / n0:.1f}, b6000 {s1 / n1:.2f} uncorrected, {s1c / n1c:.2f} corrected; "
          f"ADC {np.log(s0 / s1) / 6000 * 1e3:.3f} uncorrected, {np.log(s0 / s1c) / 6000 * 1e3:.3f} corrected (1e-3 mm2/s)")


if __name__ == "__main__":
    main()
