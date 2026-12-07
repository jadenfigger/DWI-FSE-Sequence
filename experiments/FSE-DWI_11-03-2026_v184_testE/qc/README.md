# testE: Δ-dependent PE split in S(Δ40)/S(Δ15) — diagnosis and opt-in fix (4 Nov 2026)

Code: `docs/data/nov04_testE_echo_phase_qc.py` (all numbers and plots here); recon option in
`scanner/recon/bare_bones_recon_fse.py` + `phase_correction.volume_echo_phase`. Existing NIfTIs are untouched.
Volume numbers are 1-based (= `acquisition_rows.csv` `row_1based`). Image y = PE row (NIfTI axis 1); y < 58 is the coil
side (bright), y > 64 the far side.

## Recon chain (as used for the existing NIfTIs)

1. `get_mrd_3d4` → raw (expts, 1, slices, 1, 144 views, 128); nav_on 1: views 0–15 = volume-navigator train (one unencoded
   excitation with the volume's diffusion preparation), views 16–143 = imaging rows in acquisition order, shot-major
   (row i: shot i // 16, echo i % 16).
2. `pe_rows` (PE_order 1, centric): shot s, echo e (0-based) → image row 64 + s − 4 − 4e (s = 0–3, ky < 0) or
   64 + s − 4 + 4e (s = 4–7, ky ≥ 0). Echo 1 fills rows 60–67; echo e covers |ky| ≈ 4e … 4e + 3 on both sides.
3. Echo phase (`EchoPhaseCorrection`): per-echo constant phase from the **b0 volume navigators pooled** (one set for the
   whole scan), removed from every volume.
4. Image-based per-shot phase (`ImageShotPhaseCorrection`): POCS constant + readout-linear per shot against the head
   support, kept only where GEF drops by > 0.005. GEF = `phase_correction.ghost_fraction`.
5. Magnitude FFT → NIfTI; `_uncorrected` = step 2 only.

## Cause found

**A per-volume, diffusion-gradient-dependent per-echo phase (CPMG phase), even in ky — not a per-shot ky shift.**

* In the affected Δ15 volumes the imaging echoes carry a phase relative to echo 1 that is the same in the ky < 0 half
  (shots 0–3) and the ky > 0 half (shots 4–7). Echo 2: vol 21 −89° / −85°, vol 43 −96° / −93°, vol 29 163° / 160°,
  vol 25 176° / 177°. Over all 48 DW volumes the two halves agree to a median 9.9°. A ky shift / PE-linear phase is odd in
  ky (ψ₋ = −ψ₊) and fits much worse (median 42.9°).
* Matched Δ40 volumes (7, 24) and low-|g_y| Δ15 volumes (42, 33, 10) have echo phases ≤ ~30°; b0 volumes ≤ 4°.
* k-space centre: the energy centroid of rows 56–71 moves by only −0.12 … +0.23 lines (r = −0.31 with G·g_y), and the
  echo-1 −ky/+ky energy asymmetry does not track the affected volumes (0.87–0.96 in affected and unaffected alike).
  Per-shot constant phases are small in the affected volumes (circular SD 5–9°). No per-shot ky shift of consequence.
* Echo amplitude: echo 3 relative to the reference is 0.95–0.97 in vols 21/43 against 1.08–1.26 in unaffected
  volumes, a secondary ~20% CPMG amplitude loss (not corrected).
* The volume navigator sees the same phase (r = 0.76 for cos/sin of ψ₂, navigator vs imaging), but its magnitude
  differs (vol 21 e2: navigator −145°, imaging −87°). That is why a navigator-based correction does less well (below).
* Mechanism: a phase step of ~90–180° on the echo-2 band (|ky| 4–7) relative to echo 1, applied to every shot, is a
  ky-even complex k-space weighting. It redistributes signal along PE at the 5–10 mm scale (the bright coil-side peak
  drops, the far side rises), leaves the edges in place, and its ringing raises the PE ghost floor. The b0-pooled echo
  phase cannot see it, and the per-shot correction cannot fix it (it is per echo, not per shot). The per-shot step
  actually enlarges the split (vol 21/7: uncorrected 0.69 / 1.11, corrected 0.56 / 1.23).

## Correction (opt-in, default off)

`bare_bones_recon_fse.py --echo-phase-mode per-volume [--echo-phase-snr-min 5] --output-suffix _pvecho`.
This applies, after the b0 echo phase and before the shot corrections, each volume's residual per-echo constant phase,
self-calibrated from its own imaging echoes against the b0 mean:
* per row, c = Σₓ k conj(k_ref);
* each shot's echo-1 phase is removed;
* the result is summed over the 8 shots per echo, so the ±ky halves cancel the phase a real attenuation adds;
* echoes below SNR 5 hold the last reliable phase.

The method is recorded in the JSON (`VolumeEchoPhaseCorrection`, per-volume phases) and per volume in `_phase_qa.json`
(`VolumeEchoPhase_deg`, `VolumeEchoPhaseSNR`, `GEF_volume_echo_phase`). The default mode reproduces the existing
NIfTIs to 1.2e-7.

Output: `FSE-DWI_11-03-2026_v184_testE_pvecho.nii.gz` (+ `.json`, `_phase_qa.json`, `.bval`, `.bvec`, `_beff.bval`,
`_bmatrix.txt`). The `_beff.bval` here is the local effective b (`event-model-primary-pathway`), not nominal. The
uncorrected image and navigator CSV are identical to the existing ones and were not copied.

## Validation (median S(Δ40)/S(Δ15) in the MADI brain mask, far y > 64 / near y < 58)

| b | direction | Δ15 vol | ψ₂ (Δ15) | before | after |
|---|---|---|---|---|---|
| 1000 | (−0.77, −0.19, 0.60) | 42 | 19° | 1.03 / 1.02 | 1.00 / 1.02 |
| 1000 | (−0.51, 0.85, 0.15) | 43 | −94° | **0.61 / 1.25** | 1.01 / 0.99 |
| 1000 | (0.10, 0.43, 0.90) | 12 | −65° | 0.85 / 1.13 | 1.09 / 1.00 |
| 1000 | (0.25, −0.46, 0.85) | 33 | 13° | 1.13 / 1.01 | 1.04 / 1.01 |
| 1000 | (0.36, 0.93, 0.02) | 21 | −87° | **0.56 / 1.23** | 0.85 / 1.02 |
| 1000 | (0.90, 0.06, 0.44) | 10 | −24° | 0.92 / 1.02 | 1.01 / 1.00 |
| 2500 | (−0.77, −0.19, 0.60) | 11 | 16° | 1.02 / 0.95 | 1.02 / 0.95 |
| 2500 | (−0.51, 0.85, 0.15) | 29 | 162° | **0.59 / 1.25** | 0.94 / 0.93 |
| 2500 | (0.10, 0.43, 0.90) | 38 | −108° | **0.65 / 1.28** | 1.12 / 0.92 |
| 2500 | (0.25, −0.46, 0.85) | 52 | 12° | 0.94 / 1.01 | 0.89 / 1.02 |
| 2500 | (0.36, 0.93, 0.02) | 25 | 177° | **0.52 / 1.38** | 1.00 / 0.95 |
| 2500 | (0.90, 0.06, 0.44) | 28 | −39° | 0.79 / 1.05 | 0.92 / 1.01 |

* far/near split at b1000–2500: RMS log split 0.525 → **0.097**; range 0.37–1.13 → 0.84–1.21; correlation with g_y
  −0.94 → **+0.09** (no new g_y dependence).
* GEF (recon final), median: Δ15 0.057 → **0.029**, Δ40 0.033 → 0.032. Affected Δ15 volumes: 0.08–0.12 → 0.026–0.033.
* Ghost floor (RMS in the brain-mask columns at PE rows 2–23 and 104–125, over the readout-side background), median:
  Δ15 1.28 → 1.17, Δ40 1.21 → 1.18, b0 1.87 → 1.85. Worst volumes: 21 2.52 → 1.38, 43 2.74 → 1.51, 12 2.58 → 2.13.
* b0: max change inside the brain 0.47% of the brain maximum (RMS 0.43%).
* Residual: (0.36, 0.93, 0.02) b1000 still shows 0.85 / 1.02 and (0.10, 0.43, 0.90) b2500 a slight overshoot
  (1.12 / 0.92). This is consistent with the uncorrected ~20% echo-3+ amplitude loss and with ψ varying along y; neither is
  modelled. b4000–6000 (table in `validation_delta_ratio.csv`) improve too (e.g. vol 31 0.61 / 1.07 → 0.92 / 0.90, GEF
  0.151 → 0.035), but the Δ40 b6000 rows have their own bad phases and per-direction SNR ≤ 10, so read them with care.
* A volume-navigator version of the same correction (prototype, not shipped) gave b1000 (0.36, 0.93, 0.02) 0.80 / 1.04,
  and it over-corrected (0.25, −0.46, 0.85) to 1.23 / 0.98.

## Files

| File | Content |
|---|---|
| `diagnostics_per_volume.csv` | per volume: ψ₂ imaging (both halves) and navigator, ky-odd/even slopes, centroid shift, echo amplitudes, GEF and ghost floor before/after |
| `validation_delta_ratio.csv` | all 24 (b, direction) pairs: far/near medians for uncorrected / before / after, GEF, ghost floor |
| `summary.json` | aggregate statistics quoted above |
| `echo_phase_D15_vs_D40.png` | per-echo phase, ky < 0 vs ky > 0 halves and navigator, vols 21/7, 43/24, 42/44 |
| `ky_odd_even_vs_gy.png` | ky-odd, ky-even, ψ₂ and centroid shift vs G·g_y |
| `ratio_maps_b1000_before_after.png` | Δ40/Δ15 maps, b1000, uncorrected / before / after |
| `pe_profile_vol21_vs_vol7.png` | PE profiles of vol 21 vs vol 7, before / after |
| `validation_summary.png` | split and ghost floor per pair, before / after |
