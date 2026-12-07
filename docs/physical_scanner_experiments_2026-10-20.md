# In-vivo rat-brain diffusion MRI, 20 October 2026

**Results report.** The session tested v1.84 FSE-DWI at b6000 in vivo, compared against the lab EPI, a single-echo spin-echo variant and the 12 October in-vivo scans. All 12 acquisitions were reconstructed from raw complex k-space. The [scan catalog](../experiments/scan_catalog_2026-10-20.md) is the acquisition record: protocols, chronology, gains, sidecars and anomalies. This report covers image formation, the cause of the high-b ghosting, signal and ADC, and consequences for the planned 400-volume protocol. No raw data, sequence source or existing reconstruction code was modified.

## Principal findings

**The b6000 ghosting is a shot-to-shot phase error caused by tissue motion during the diffusion gradients.** It is not a defect of the FSE echo train, the off-centre phase scheme, CHESS or the reconstruction. The same mechanism ghosts the lab EPI and a single-echo spin-echo scan. Its severity at a given direction is stochastic (it depends on when each shot lands in the physiological cycle). Its average severity is anisotropic: diffusion encoding along the phase-encode axis (dorsoventral) is the most sensitive, then slice (rostro-caudal), then readout (left-right). A per-shot constant-plus-readout-linear phase correction removes most of it, which is exactly what a per-shot navigator (`nav_on 2`) would measure.

| Question | Answer from the data | Consequence |
|---|---|---|
| Why is there substantial ghosting at b6000? | The diffusion gradients make each shot's magnetization carry a phase proportional to tissue velocity: 11–17 rad per mm/s at today's b6000 settings, so ~0.2 mm/s of brain motion gives π radians. Each of the 8 shots (16 for EPI, 128 for single-echo) gets a different phase, and the magnitude reconstruction of interleaved k-space then produces ghosts. b0 volumes have no diffusion-gradient motion sensitivity and are clean at the centre slice (ghost energy fraction, GEF, 3–6%). | The cause is in the diffusion preparation + multi-shot sampling, not the echo train. |
| Is it really per-shot phase? | Fitting one constant + readout-linear phase **per shot** cuts the median GEF of the 22 strongly ghosted slice-volumes from 0.47 to 0.12. The same fit grouped **by echo** (16 groups, twice the parameters) leaves 0.43; by k-space half leaves 0.47. Shot grouping beats echo grouping in 21 of 22 cases. The phase step between adjacent central k-space lines (no model) is 9–15° at b0 and 24–113° at b6000. | Per-shot navigator correction targets the right error. |
| Why some directions/volumes and not others? | (1) **Stochastic:** five repeats of one identical protocol and direction give centre-slice GEF 0.05, 0.16, 0.56, 0.75 and 0.83; within one volume, slices acquired at different times in the TR differ (test0c: centre 0.05, +2 mm 0.81). (2) **Anisotropic:** on 12 October, pure-axis b6000 volumes gave GEF x 0.24, y 0.50, z 0.34 (FSE iA) and x 0.07, y 0.32–0.41, z 0.08–0.12 (EPI); at b3000 only y ghosted. (3) **Dose:** velocity sensitivity scales with √(bΔ); b1000 (≤6 rad per mm/s) was clean on every axis on 12 October. | Expect a large, random fraction of high-b volumes to ghost; worst for directions with a large phase-encode (y) component and long Δ. |
| Same origin as the EPI ghosting? | **Yes.** Today's EPI b6000 GEF 0.50/0.76/0.69 (three slices) falls to 0.05/0.08/0.05 with per-shot correction over its 16 interleaves; contiguous 8-row grouping leaves 0.45/0.71/0.62. Adjacent-line phase scatter is 48–92° at EPI b6000 versus 11–15° at b0. The single-echo FSE (test2, one excitation per k-space line) is the most ghosted of all (GEF 0.71). Differences in *appearance* follow from the shot pattern (FSE centric: replicas ~FOV/4 apart; EPI 16 interleaves: dense replicas overlapping the brain; single-echo: noise-like smear). | Changing the readout (EPI vs FSE) does not cure it; phase navigation, gating or motion-compensated encoding does. |
| How does today compare with 12 October? | Comparably or better. The v1.83 reference (test0b) matches 12 October's iA (b10 SNR 55.9 vs 48.5 with 3 vs 7 slices; same b6000 retention 0.086 vs 0.089), and the 12 October scans show the same high-b ghosting (iA b6000 GEF 0.24–0.50 by axis). After per-shot correction, every FSE and EPI b0→b6000 ROI ADC is 0.40–0.44 ×10⁻³ mm²/s, as on 12 October; uncorrected values scatter up to 0.60. The in-vivo multislice penalty is large: single slice ×1.48 the centre-slice SNR of five slices. | The v1.84 sequence itself is behaving as expected; motion phase and multislice signal loss are the limits. |
| What about the off-centre slices? | b0 off-centre ghosting is the known off-centre phase problem, now seen in vivo: GEF 0.14–0.20 at ±5–6 mm and 0.07–0.09 at ±2 mm. It is deterministic (repeats agree within 0.01–0.05) and echo-structured (removed by per-echo, not per-shot, correction). **Applying the volume navigator's measured per-echo phase brings it to 0.03–0.07.** At b6000 it adds to the motion ghosting. | Keep the volume-navigator phase correction on (the folder NIfTIs already use it). The error is set by the echo-2 phase, which follows the same 28–32° per kHz law in vivo and in the phantom (a ~80–90-µs first-interval offset). |
| The bright PE streak in positive-z b6000 slices? | Real lateral tissue at readout column 29–30 at z = +5/+6 mm that keeps 26–41% of its signal at b6000 (apparent ADC 0.15–0.23 ×10⁻³ mm²/s; brain keeps 3–7%, ADC ≈0.5). The signature of lipid that CHESS missed off-centre, smeared along PE by the same shot phase. | CHESS needs an off-centre check; fat-like signal will bias high-b ROIs at outer slices. |

**Consequence for the planned protocol.** The 400-volume table spans b1000–6000 at Δ15–45 ms. Velocity sensitivity rises from 4 to 17 rad per mm/s across that grid, so without per-shot correction the ghosting, and the signal it removes from a brain ROI, would vary systematically with Δ and b. Uncorrected ghosting raises the apparent ROI ADC (test0: 0.60 uncorrected versus 0.43 ×10⁻³ mm²/s after per-shot correction), so a Δ-dependence of ADC measured this way would partly be a Δ-dependence of motion sensitivity.

![Centre slice: baseline, b6000 and b6000 after per-shot phase correction for every scan](figures/physical_scanner_2026-10-20/overview_centre.png)

## What ran

Twelve acquisitions with embedded protocols (11 FSE-DWI, 1 lab EPI) and two vendor anatomical series (T1, T2) were saved over 84.5 min; gating was off throughout and no animal, coil, shim or frequency record was saved. Details and anomalies are in the [catalog](../experiments/scan_catalog_2026-10-20.md). The analysis groups the scans as follows.

| Group | Scans | What they isolate |
|---|---|---|
| Five-slice b0/b6000 repeats | test0, test0c (z = 0, ±2, ±5 mm); test0d, test0e, test0f (0, ±3, ±6 mm) | Identical protocol and direction (−0.774, −0.191, 0.604), Δ45/δ5, TE59, 1.5 mm, ETL16; test0f differs only in RX gain (180 vs 30) |
| v1.83 reference | test0b | 12 October scan F protocol (ETL8, TE44, 3 × 1 mm at ±1.2 mm, mode1/phcal530, CHESS off) plus b6000 +x |
| Full protocol attempt | test1 | Planned 400-row table at one 1.5-mm slice; stopped after 3 complete volumes (b0 Δ15; b6000 Δ45; b6000 Δ35) and 3 of 8 shots of a fourth (b4000 Δ25), which is excluded |
| Timing/direction tests | test0g (TE54, TR3000, 2 mm, Δ40), test0h (same, TR2000), test0i (TE34, Δ20, EPI direction) | 12 October iF-like timing; TR effect; EPI-matched direction |
| Single-echo | test2 | test0i's b6000 row with ETL1 (128 excitations, one k-space line each), no navigator |
| Lab EPI | EPI test0 | Multi-shot (16 interleaves) spin-echo EPI, b0 + b6000 along (−0.082, 0.921, 0.382), Δ20/δ4, TE32, TR3000, 3 × 2 mm |

Logical axes: x = readout (left–right in these coronal images), y = phase encode (dorsoventral; the surface coil is dorsal), z = slice (rostro-caudal). No EPI comparison figure file was found in the repository or the usual user folders, so the EPI acquisition itself is the comparison.

## Methods

**Reconstruction.** FSE: plain centric-reordered 2D FFT of the raw imaging lines, navigator corrections off (unlike the scan-folder NIfTIs, which apply the volume-navigator deramp and per-echo phase) (`docs/data/oct20_common.py`, reusing the validated `oct18_common` parser and splitter; single-echo `PE_order 5` is sequential). EPI: plain 2D FFT of the vendor-processed k-space (`_o.MRD`), whose rows belong to shot `r mod 16` (from `epidw_509_SH_MAZ04.ppl`: 16 segments, blips scaled by the segment count, shot-dependent start). Raw EPI experiment 0 is the Nyquist reference scan and is not in the processed file.

**Ghost energy fraction (GEF).** Head support from the same slice's b0 (Otsu threshold, largest component, filled, dilated 3 px). Ghost region = the object's readout columns outside the support. GEF = E_ghost / (E_ghost + E_support), with E = Σ(I² − 2σ²) and σ a robust Rayleigh estimate from readout-side background. Phase errors only move energy (Parseval), so GEF is the fraction of the object's signal energy displaced along PE. Centre-slice b0 sets the floor at 0.03–0.06.

**Per-shot phase correction.** In hybrid (ky, x) space, the rows of shot s are multiplied by exp(−i(a_s + b_s·x)); the 2 × (shots − 1) parameters minimise ghost-region energy (Powell, `oct20_ghost.autofocus`) or are found by support-constrained alternating projection (`oct20_ghost.pocs_phase`, same results within 0.01 GEF). This is an image-based stand-in for a per-shot navigator: a navigator echo measures exactly a constant and a readout-linear phase per shot. Controls use the same model with the wrong grouping: random 16-row groups, echo groups, k-space halves, and for EPI contiguous 8-row groups. A per-line fit (one group per line) overfits (drives GEF to zero and recovers no shot structure) and is not used.

**Model-free check.** Adjacent-line phase step: angle(Σ_x k[r+1, x]·conj(k[r, x])) over the central k-space rows, summarised as a circular SD. For a smooth object it is small and reproducible; independent per-shot phases make it random.

**SNR, ADC.** 12 October convention: whole-brain centre-slice ROI, σ = √(mean(I_bg²)/2) from both readout-side backgrounds, S = √(max(mean(I_ROI²) − 2σ², 0)), SNR = S/σ, two-point ADC from S with nominal b (`docs/data/oct20_snr.py`; masks validated against the stored 12 October masks, Dice 0.94–0.95, SNR within 1–4%).

**Velocity sensitivity.** First gradient moment of a rectangular Stejskal–Tanner pair, m1 = γGδΔ with G from b = γ²G²δ²(Δ − δ/3): the phase per unit tissue velocity along the gradient. Ramps (200 µs) are ignored.

## Why the b6000 volumes ghost

### The error is per shot

At the centre slice, every b0 volume is clean (GEF 0.03–0.06) and needs essentially no correction (fitted shot phases within ~15°). The b6000 volumes range from clean to severely ghosted:

| Scan (centre slice) | b, direction, Δ (ms) | GEF uncorrected | per-shot correction (8 groups) | per-echo control (16 groups) | fitted shot-phase SD |
|---|---|---:|---:|---:|---:|
| test0 | 6000, (−0.77, −0.19, 0.60), 45 | 0.83 | 0.11 | 0.73 | 87° |
| test0c | same | 0.05 | 0.03 | 0.03 | 7° |
| test0d | same | 0.75 | 0.07 | 0.70 | 74° |
| test0e | same | 0.56 | 0.07 | 0.54 | 53° |
| test0f | same (RX 180) | 0.16 | 0.08 | 0.15 | 20° |
| test1 v1 | same, single slice | 0.12 | 0.05 | 0.11 | 20° |
| test1 v2 | 6000, (0.58, 0.26, 0.77), 35 | 0.16 | 0.09 | 0.15 | 17° |
| test0g | 6000, (−0.77, 0, 0.60), 40, TR3000 | 0.62 | 0.07 | 0.60 | 62° |
| test0h | same, TR2000 | 0.08 | 0.07 | 0.04 | 6° |
| test0i | 6000, (−0.08, 0.92, 0.38), 20, TE34 | 0.28 | 0.09 | 0.23 | 23° |
| test0b (v1.83, ETL8, 16 shots) | 6000, +x, 30 | 0.24 | 0.12 | — | 48° |
| test2 (single echo) | 6000, (−0.08, 0.92, 0.38), 20 | 0.71 | not correctable (1 line per shot) | — | — |
| b0 volumes (all scans) | — | 0.03–0.06 | 0.02–0.04 | — | 5–10° |

Over all slices of every complete high-b ETL16 volume (`docs/data/oct20_ghost_controls.csv`), the 22 slice-volumes with GEF > 0.2 have median GEF 0.47 uncorrected, **0.12 with per-shot groups**, 0.43 with per-echo groups and 0.47 with k-space-half groups. The per-echo model has twice the free parameters of the per-shot model and still fails in 21 of 22 cases. A deterministic echo-train error (eddy currents from the diffusion lobes, imperfect refocusing, CPMG violation within the train) would be removed by echo grouping; a shot-to-shot error would not. The data select the second. Random 16-row groupings (`docs/data/oct20_ghost_fse.csv`) are a weaker control: with the same number of parameters they sometimes absorb a single outlying shot and reach 0.10–0.16, but never the per-shot result in the severe cases (test0 0.44, test0g 0.14 versus 0.11 and 0.07). Across the 33 high-b slice-volumes the uncorrected GEF tracks the fitted shot-phase spread closely (Spearman ρ = 0.91); 76% have GEF > 0.2 and 39% have GEF > 0.4.

The phase step between adjacent central k-space lines gives the same answer without a model. Adjacent rows in the centric FSE centre bands come from different shots; at b0 their phase step has a circular SD of 9–15°, at b6000 24° in the clean volumes (test0c, test0h) and 61–113° in the ghosted ones (test0, test0d, test0e, test0g). Correction also returns signal to the brain: centre-slice support SNR rises from 1.4 to 3.3 (test0), 2.1 to 4.0 (test0d) and 7.6 to 11.8 (test0g).

![GEF before and after per-shot correction, with controls](figures/physical_scanner_2026-10-20/ghost_mechanism.png)

### Motion during the diffusion gradients explains the size and the randomness

| Protocol | G (mT/m) | m1 (rad per mm/s) | velocity for π phase (µm/s) |
|---|---:|---:|---:|
| FSE today b6000 Δ45 δ5 (test0 series) | 278 | 16.7 | 188 |
| FSE today b6000 Δ40 δ5 (test0g/h) | 296 | 15.8 | 199 |
| FSE today b6000 Δ20 δ5 (test0i, test2) | 428 | 11.4 | 275 |
| EPI today b6000 Δ20 δ4 | 530 | 11.3 | 277 |
| 12 Oct FSE/EPI b6000 Δ30 δ4 | 428 | 13.7 | 229 |
| 12 Oct FSE/EPI b3000 Δ30 δ4 | 302 | 9.7 | 324 |
| 12 Oct FSE/EPI b1000 Δ30 δ4 | 175 | 5.6 | 561 |

Pulsatile brain motion and respiratory head motion in an anaesthetized rat plausibly reach tenths of a mm/s, so each b6000 shot carries a phase of order radians that depends on the instant of its diffusion encoding. Shots are 2–3 s apart and gating was off, so their phases are effectively independent draws: some volumes happen to land at similar phases (test0c, test0h: clean) and others do not (test0, test0d: severe). Slices within one TR are encoded at different instants, so one volume can be clean at one slice and ghosted at the next (test0c: 0.05 at the centre, 0.81 at +2 mm; test0: 0.83 at the centre, 0.08 at −2 mm). This stochastic behaviour is the signature of physiological motion; a sequence calibration error would repeat. The fitted readout-linear terms (up to ~6 rad across the 40-mm FOV, an echo shift of about one k-space sample) indicate spatially varying, not just bulk, motion.

**Why the echo train is not the cause.** The train is CPMG-phased, so a random shot phase splits each shot's magnetization into CPMG and non-CPMG parts; with imperfect refocusing under the surface coil the non-CPMG part decays and oscillates. That would add per-echo amplitude structure, but (a) echo-grouped correction adds nothing beyond its degrees of freedom, (b) the single-echo scan, which has no train, ghosts most, and (c) the EPI, a different readout, ghosts the same way. The residual GEF after per-shot correction (0.07–0.11 versus 0.03–0.06 at b0) is the part a constant-plus-linear model cannot represent: nonlinear spatial phase from non-rigid brain motion, a per-shot phase gradient along y (a ky displacement; adding it to the model reduced test0i only from 0.088 to 0.073 and its fitted shifts were degenerate), and noise. It is most visible in test0i because its SNR is about twice that of the other b6000 scans.

## Why some directions and not others

Two effects combine.

**Chance.** The five identical test0-series repeats share one direction and Δ, yet their centre-slice GEF spans 0.05–0.83, and their slices span 0.06–0.84. With one volume per direction, as in today's scans, the ghost level of a given direction is mostly the luck of its eight shot timings. Today's data alone cannot rank directions.

**Anisotropy of the motion.** The 12 October in-vivo scans contain the same b-values along pure x, y and z, which today's do not. Re-analysed with today's metric (`docs/data/oct20_oct12_ghost.csv`, `docs/data/oct20_ghost_epi.csv`):

| 12 October, centre slice | x (readout, left–right) | y (phase encode, dorsoventral) | z (slice, rostro-caudal) |
|---|---:|---:|---:|
| FSE iA b1000 GEF | 0.04 | 0.06 | 0.03 |
| FSE iA b3000 GEF | 0.10 | **0.46** | 0.15 |
| FSE iA b6000 GEF | 0.24 | **0.50** | 0.34 |
| FSE iA b6000 shot-phase SD | 30° | 70° | 53° |
| EPI b6000 GEF (three slices) | 0.07 / 0.07 / 0.08 | **0.41 / 0.32 / 0.40** | 0.09 / 0.12 / 0.08 |
| EPI b6000 adjacent-line phase SD | 16–18° | 51–62° | 25–32° |

Over every slice of the four 12 October v1.83 scans (iA, iD, iE, iF; 84 slice-volumes at b ≥ 1000) the median GEF is 0.07 along x, 0.15 along z and 0.19 along y, and it rises with b: 0.06 at b1000, 0.14 at b3000 and 0.25 at b6000. Where brain SNR is at least 3, the per-shot grouping beats the random grouping in 98% of those slice-volumes. Both sequences, acquired on a different day, rank y > z > x. The ss-MGOT scans of that day (iB, iC) also ghost mainly along y (median 0.26), but their high-b SNR (1–1.5) is too low to test the correction. Dorsoventral motion (respiration lifting the head and body, and brain pulsation) is the largest component in a prone animal; left–right motion is the smallest. Today's EPI direction is 0.92 y and ghosts at 0.50–0.76; today's FSE direction has only 0.19 y but large x and z components and the longest Δ (m1 16.7), so it still ghosts in most repeats. Both the encoding axis and its strength matter: at b1000 (m1 5.6) no axis ghosted.

![Direction dependence on 12 October and today](figures/physical_scanner_2026-10-20/direction_dependence.png)

## FSE versus EPI: the same origin

The EPI is a 16-shot interleaved spin-echo EPI: shot s fills rows s, s + 16, …. Its vendor navigator (a separate reference experiment) corrects odd/even Nyquist ghosts only; nothing corrects shot-to-shot diffusion phase. Its b0 is clean (GEF 0.07), its b6000 is not (0.50, 0.76, 0.69 in the three slices). Per-shot correction over the 16 interleaves leaves 0.05, 0.08 and 0.05; contiguous 8-row groups (the same parameter count, wrong structure) leave 0.45, 0.71 and 0.62. The 12 October EPI behaves the same way, ghosting along y only.

The appearance differs because the shot pattern differs:

* **FSE, centric ETL16, 8 shots:** each 4-row band of k-space holds one row from each of 4 shots, shots 0–3 in the lower half and 4–7 in the upper half. Shot-to-shot phase therefore modulates k-space with a 4-row period and a half-plane step: discrete replicas about FOV/4 (10 mm) apart plus a broad smear.
* **EPI, 16 interleaves:** a 16-row period puts replicas about FOV/16 (2.2 mm) apart, overlapping the brain as banding and blur.
* **Single-echo FSE (test2), 128 shots:** every line has its own phase, so the brain is smeared across the whole PE FOV (GEF 0.71) and no per-shot correction is possible without a navigator per line.

The model-free adjacent-line phase scatter at high b is 48–92° in today's EPI, 24–113° in the FSE and 102° in the single-echo scan, against 9–15° at b0 in all three. More shots per image means more independent phases, which is why the single-echo scan is worst and a single-shot readout would be immune.

![Adjacent-line phase step: baseline versus high b in every sequence](figures/physical_scanner_2026-10-20/adjacent_phase.png)

## Off-centre slices at b0: the deterministic error

At b0 the centre slice is clean in every repeat, and every off-centre slice shows banding and PE replicas (`docs/data/oct20_offcentre.csv`). This error is the opposite of the b6000 one: it repeats exactly and it is structured by echo.

| z (mm) | Repeats | b0 GEF uncorrected | per-echo correction (16 groups) | per-shot correction (8 groups) | **volume-navigator per-echo phase applied** |
|---:|---|---:|---:|---:|---:|
| −6 | test0d, e, f | 0.19 ± 0.01 | 0.04 | 0.18 | **0.05** |
| −5 | test0, c | 0.20 ± 0.03 | 0.03 | 0.18 | **0.04** |
| −3 | test0d, e, f | 0.14 ± 0.01 | 0.03 | 0.12 | **0.03** |
| −2 | test0, c | 0.09 ± 0.01 | 0.03 | 0.07 | **0.03** |
| 0 | all five | 0.04 ± 0.01 | 0.04 | 0.03 | 0.04 |
| +2 | test0, c | 0.07 ± 0.01 | 0.03 | 0.05 | **0.03** |
| +3 | test0d, e, f | 0.10 ± 0.04 | 0.05 | 0.07 | **0.05** |
| +5 | test0, c | 0.14 ± 0.01 | 0.04 | 0.12 | **0.05** |
| +6 | test0d, e, f | 0.15 ± 0.05 | 0.06 | 0.12 | **0.07** |

(Mean ± SD over repeats; the correction columns are means.)

* **Deterministic.** Matched positions agree between repeats within 0.005–0.05 GEF. The ghost pattern removed by per-echo correction correlates between repeats at the same position (r = 0.83, minimum 0.70) far more than between different positions (0.45), including across the RX-gain change. Ghosting grows with distance from the centre, reaching 0.14–0.20 at ±5–6 mm. That is comparable to the phantom's ghost/water of 21% at ±2.8 mm on 18 October, measured with a different metric.
* **Per echo, not per shot.** Correcting one phase per echo removes it (to 0.03–0.06); correcting one phase per shot does not.
* **The volume navigator already measures it.** Subtracting the navigator's own per-echo phase (relative to echo 1; the constant-per-echo option of the existing reconstruction) brings the off-centre b0 slices to 0.03–0.07, within 0.001–0.013 of the image-based fit. Applying it to echoes 1–2 alone does as well as all 16, and the inverted sign worsens ghosting to 0.10–0.33. The analysis baseline in this report has the navigator correction off (per the plan). The NIfTIs in the scan folders, written by `bare_bones_recon_fse.py` with navigator `deramp` + phase correction, already include it: their off-centre b0 GEF matches the navigator-corrected values here (test0d −6 mm 0.055, test0 −5 mm 0.044). These data say it should stay on for off-centre slices.
* **What matters is echo 2.** In the centric train, echo 1 carries 83–95% of the image energy and echo 2 3–12%. The navigator and image-based phases agree at echo 2 (circular correlation 0.99, median difference 9.5°) and roughly at echo 3 (0.69); later echoes are unconstrained by the image. The echo-2 phase relative to echo 1 follows one clean linear law across both slice geometries and all repeats: **31.7° per kHz of slice-offset frequency** (45° per mm at 1.5 mm; rms 8°), equivalent to a fixed ≈88-µs offset. The phantom on 18 October gives 27.9° per kHz (≈78 µs) by the same measure. The in-vivo and phantom off-centre errors are therefore the same deterministic first-interval phase/timing error, expressed per kHz so it transfers across slice thickness.
* **The scalar ramp/alternation summary hides this.** Ramp is below 1° per echo everywhere. The all-16-echo alternation scales weakly with offset (0.72° per kHz, r² 0.57, against 4.3° per kHz in the phantom), and the first-8 alternation is non-monotonic. The 18 October pass rule (|ramp| and |alternation| ≤ 5°) passes 8 of 20 off-centre b0 slices whose GEF reaches 0.22. The energy-weighted incoherence of the navigator echo phases predicts GEF far better (r = 0.86, against 0.41 for |alternation|). The first-refocusing phase law was off (`v184_phase_on 0`) in every scan today, so a correction derived from the 31.7°/kHz echo-2 law is a candidate for a matched on/off test; it is not validated here.
* **Residual.** After per-echo correction a small shot-structured residual remains at some b0 slices (per-echo + per-shot: 0.016–0.040), consistent with a little motion phase even without diffusion weighting.

At b6000 the off-centre slices carry both errors, and the two corrections stack (`docs/data/oct20_offcentre_b6000.csv`, 20 slice-volumes). Median GEF is 0.48 uncorrected, 0.42 with the navigator per-echo phase alone, 0.16 with per-shot correction alone and **0.11 with both**. The navigator of the b6000 volume and that of the b0 volume give the same result (0.11), confirming that the per-echo part is deterministic. The residual is highest at ±5–6 mm (up to 0.27 in one slice), where SNR is lowest and the lateral fat sits.

![Off-centre b0 ghosting and navigator phase](figures/physical_scanner_2026-10-20/offcentre_b0.png)

## Lateral fat at the positive-z outer slices

The bright PE streak in the z = +5/+6-mm b6000 images sits at readout column 29–30, outside the brain, in all five repeats. The volume navigator, which records the readout projection of the whole slice without phase encoding, shows real tissue there at b0 (30–40× background in the projection). At b6000 that tissue keeps 26–41% of its b0 signal (apparent ADC 0.15–0.23 ×10⁻³ mm²/s), while the brain columns of the same projection keep 3–7% (ADC 0.46–0.58). The streak columns found at z = +2/+3 mm retain only 6–9%, like brain, and are brain ghosts. This near-zero diffusivity is the signature of lipid, the same signature the 12 October CHESS-off scans showed (≈55% retention). CHESS is on here, so it is leaving lateral lipid unsuppressed at the caudal positive-z positions, plausibly because the local B0 offset there moves the fat line out of the 710-µs rectangular CHESS band. It is not seen at the centre slice, where the dorsal scalp fat seen on 12 October (and in today's CHESS-off test0b) is suppressed. Its own shot-to-shot phase smears it along PE across the brain.

![Lateral fat at z = +6 mm](figures/physical_scanner_2026-10-20/fat_streak.png)

## Signal, SNR and ADC, and comparison with 12 October

All values are centre-slice whole-brain ROI, 12 October convention (`docs/data/oct20_snr.json`). The automatic masks reproduce the stored 12 October masks (Dice 0.94–0.95) and their published SNR within +0.9 to +3.5% (iA b10 48.5 vs 46.8 reported; iF b10 61.1 vs 60.5; iF b6000 +y 5.12 vs 5.16). Bracketed values are after per-shot correction.

| Scan | Protocol differences | b0 SNR | b6000 SNR | b0→b6000 ADC (10⁻³ mm²/s) |
|---|---|---:|---:|---|
| test0, test0c | 5 slices, ±2/±5 mm, RX 30, TE59, 1.5 mm | 47.0, 47.1 | 1.3 [3.6], 3.8 [3.8] | 0.60 [0.43], 0.42 [0.42] |
| test0d, test0e | 5 slices, ±3/±6 mm, RX 30 | 53.2, 54.3 | 2.2 [4.2], 3.0 [4.4] | 0.53 [0.43], 0.48 [0.42] |
| test0f | as test0d/e, RX 180 | 58.6 | 4.1 [4.2] | 0.44 [0.44] |
| test1 | single slice, RX 180 | 86.4 | Δ45: 6.6 [6.8]; Δ35: 6.4 [6.6] | 0.43 [0.42]; 0.44 [0.43] |
| test0g | single 2-mm slice, TE54, TR3000, Δ40 | 165.8 | 8.2 [12.7] | 0.50 [0.43] |
| test0h | as test0g, TR2000 | 131.0 | 10.3 [10.4] | 0.42 [0.42] |
| test0i | single 2-mm slice, TE34, TR3000, Δ20 | 274.0 | 20.1 [22.3] | 0.44 [0.42] |
| test0b (v1.83) | ETL8, 3 × 1 mm, TE44, FOV 35, b10 reference, +x Δ30 | 55.9 | 4.9 [5.3] | 0.41 [0.40] |
| test2 (single echo) | ETL1, otherwise test0i's b6000 row | — | 13.6 (ghosted) | 0.50 vs test0i b0 (cross-scan, ghosted) |
| EPI | 3 × 2 mm, TE32, TR3000, Δ20/δ4 | 96.3 | 4.1 [7.9] | 0.54 [0.42] |

**ADC agrees once the ghosting is removed.** Every corrected b0→b6000 ROI ADC lies between 0.40 and 0.44 ×10⁻³ mm²/s, for FSE and EPI, across Δ20–45 and all directions, matching 12 October's b10→b6000 values (FSE iA x/y/z 0.41/0.42/0.43, iE/iF y 0.41, EPI 0.42–0.45). Uncorrected values scatter up to 0.60 in proportion to their GEF. The ROI ADC is therefore dominated by the image-formation error, not by tissue, whenever ghosting is present. These are two-point, nominal-b, single-direction values with b6000 SNR of 3–22; they show agreement, not an absolute calibration, and no Δ-dependence can be resolved from them.

**Controlled comparisons within today's session.**

* **Multislice costs signal in vivo.** The single-slice test1 and the five-slice test0f differ only in slice count and positions; centre-slice b0 SNR is 86.4 versus 58.6 (×1.48). Moving the neighbouring slices from ±3 to ±2 mm (gap 1.5 → 0.5 mm) costs a further 13% (53.8 → 47.0, repeat-to-repeat variation 0.3–2.2%). The second effect matches the phantom cross-talk result; the first, at 1.5-mm gaps, is larger than the phantom's <5% and is consistent with magnetisation transfer from the other slices' refocusing pulses in tissue (not tested directly).
* **Receiver gain.** RX 180 versus 30 at identical protocol: +9% b0 SNR (test0f 58.6 versus test0d/e 53.8). Signal and noise both scale by about 6 (15–16 dB). RX 30 costs a little SNR but is not severely receiver-limited; corrected b6000 SNR is indistinguishable (4.2 versus 4.2–4.4).
* **TR 3000 versus 2000** (test0g/test0h): signal ratio 0.80, implying brain T1 ≈ 1.9–2.3 s (single pair).
* **TE 34 versus 54** (test0i/test0g): signal ratio 1.71, apparent T2 ≈ 37 ms. The 20-ms shorter TE gives the largest SNR gain of the day, and Δ20 at TE34 reaches b6000 with δ5.

**Versus 12 October.**

* **v1.83 (test0b versus iA).** Same protocol family; test0b has 3 slices instead of 7 and the mode-1/phcal-530 phase setting. b10 SNR 55.9 versus 48.5 (×1.15, plausibly the fewer slices); b6000 +x SNR 4.9 versus 4.4; b6000/b10 retention 0.086 versus 0.089. The coil, animal set-up and sequence perform comparably on the two days.
* **v1.84 test0g versus iF (same TE54/TR3000/Δ40/2 mm).** b0 SNR 165.8 versus 61.1 (×2.7; ×2.1 after the 40- versus 35-mm FOV voxel size). iF had seven overlapping slices (0.8-mm overlap), CHESS off and p180_scale 185; today's single-slice advantage alone is ×1.48. About ×1.4 remains unexplained by recorded parameters (slice level, coil placement and animal differ).
* **EPI.** b0 SNR 96.3 versus 59.0 on 12 October (TE 32 versus 44 ms predicts ×1.38). b6000 retention is 0.040 today against 0.073 on 12 October: today's y-weighted direction ghosted (GEF 0.76) while 12 October's averaged three axes, two of them clean. After per-shot correction the EPI ADC is 0.42, as on 12 October.
* **FSE versus EPI efficiency.** At the matched EPI direction and Δ20, FSE test0i reaches b0 SNR 274 and corrected b6000 SNR 22.3 in 27 s per volume (2-mm slice, 40-mm FOV), against EPI 96.3 and 7.9 in 48 s (2-mm slices, 35-mm FOV). Per √time and per voxel volume the FSE advantage is about 2.9× at both b-values. test0i is a single slice and the EPI three; applying today's measured ×1.48 multislice penalty leaves about 2× in FSE's favour, close to the 1.5–2× range estimated on 12 October. Neither sequence is usable at b6000 without shot-phase correction.
* **Depth dependence (suggestive only).** In the corrected images at the matched direction and Δ, FSE b6000/b0 retention in the dorsal 3 mm under the coil is 0.050–0.061 against the EPI's 0.069–0.078, but it is higher than the EPI's at 4.5–8 mm depth (0.12 versus 0.08). A random shot phase makes half of each shot's magnetization non-CPMG, and that half is lost wherever the refocusing angle departs from 180°, which under a surface coil depends on depth. That mechanism would lower FSE retention near the coil, as observed, but it cannot raise it deeper. test0i's residual horizontal banding also distorts a row-wise profile. A B1 map or a b6000 `p180_scale` sweep would separate refocusing loss from anatomy.

![Brain ROI masks and noise regions](figures/physical_scanner_2026-10-20/brain_roi_qc_zoom.png)

## Consequences and next steps

1. **Per-shot phase navigation is the priority.** v1.84 already has `nav_on 2`, which appends a phase-encode-free navigator echo to every shot; the layout was validated in the phantom on 18 October but was not run today. The correction it enables (constant + readout-linear phase per shot) is exactly the model that removed about 70–90% of the ghost energy in today's ghosted volumes. Run a short matched nav1/nav2 pair at b6000 along y, the worst axis, and verify that the measured navigator phases reproduce the image-based ones. Nonlinear residuals (~0.07–0.11 GEF) will remain.
2. **Respiratory gating** (`gating 1`; the PPL supports it) would place every shot at the same point of the breathing cycle and remove the largest dorsoventral component, at the cost of time. Cardiac pulsation would remain.
3. **Lower the velocity sensitivity where the science allows.** At b6000, Δ15 gives m1 10.1 versus 16.7 rad per mm/s at Δ45 (`motion_sensitivity_grid.png`). The planned b × Δ grid crosses from the clean regime (b1000, ≤7 rad per mm/s) into the ghosting regime (≥~10). A velocity-compensated (first-moment-nulled) diffusion waveform would remove bulk-motion phase at a TE cost.
4. **Do not read ADC from uncorrected high-b multishot images.** Ghosting moves brain signal into the background and biases ROI ADC upward by an amount that varies by volume, direction and Δ.
5. **Fewer shots help, more hurt.** ETL8 (16 shots) has more independent shot phases than ETL16 (8); single-echo (128) is unusable at high b without line navigators. The 12 October ETL8 iA ghosted at b3000/b6000 as well.
6. **Hold the receiver gain at 180** (+9% SNR over 30) and keep it fixed across a session; it changed three times today (30 → 180 → 30 → 180).
7. **Off-centre and multislice:** the deterministic off-centre echo-phase error is measured well enough by the existing volume navigator to remove most of it in reconstruction (GEF 0.14–0.20 → 0.03–0.07 at b0); keep that correction on, as in the folder NIfTIs. At b6000 it must be combined with per-shot correction: together they take the off-centre median from 0.48 to 0.11. Multislice also costs a third of the centre-slice SNR at 1.5-mm gaps (×1.48 for a single slice). A single-slice or few-wide-slice protocol is the efficient choice until both are addressed. CHESS needs an off-centre fat check at the outer slices.
8. **Record physiology.** Respiratory rate/trace and heart rate would let shot phases be related to the cycle; none was saved today.

## Why the corrected b6000 intensity is uneven

The corrected b6000 images are not geometrically distorted. They are not shifted against b0 (0–1 px by phase correlation, except test1 v2, whose contrast differs). They are no more blurred along phase encode than along readout: the k-space width ratio b6000/b0 is the same within ±0.3 along both axes. The uneven intensity is contrast, from four sources.

1. **Orientation contrast dominates a single-direction b6000 image.** Signal survives where the tissue's restricted axis lies along the gradient, so a fibre bundle is bright when it runs perpendicular to the gradient and darkest of all when it runs parallel. On 12 October (iA, pure axes), the corpus callosum, which runs left–right, is a bright horizontal band at b6000 along y and z and is absent along x (`b6000_orientation.png`). Every b6000 volume today used one oblique, mostly-x direction, which suppresses the callosum and favours structures running dorsoventrally or rostro-caudally (the bilateral vertical bands in the retention maps). White matter as a class appears bright only in a direction-averaged image (the geometric mean of x, y and z shows the callosum). Grey matter is not dark at b6000 either: corrected whole-brain retention is 4–9%, versus roughly twice that in the brightest bands.
2. **Oblique directions break left–right symmetry.** Mirror-image fibres in the two hemispheres make different angles with an oblique gradient. Today's left/right b6000 intensity ratio is 1.08–1.10 for directions with x = −0.77 and flips to 0.82 for test1 v2 (x = +0.58), acquired minutes later in the same scan and slice; b0 is 0.98–0.99 throughout. test0i (x = −0.08) is still 1.13, so slice obliquity, coil asymmetry or residual artefact also contribute.
3. **Surface-coil depth weighting and the noise floor.** Receive sensitivity falls from dorsal to ventral. At b0 the SNR stays high enough to hide this, but at b6000 (brain SNR 3–22) the ventral brain approaches the magnitude noise floor, which compresses contrast and adds a positive bias where signal is lowest.
4. **Residual image-formation error.** Per-shot correction leaves GEF 0.07–0.11 (nonlinear phase it cannot model), visible as test0i's banding. FSE retention may also be depth-dependent through non-CPMG refocusing loss (see the depth comparison above).

A directional protocol with direction-averaged (trace or powder) high-b images, or a tensor/kurtosis fit, is needed before white matter can be compared with grey matter. Single-direction b6000 images should be read as orientation maps.

![b6000 orientation contrast on 12 October](figures/physical_scanner_2026-10-20/b6000_orientation.png)

## Corrected images

| Correction | Where | Notes |
|---|---|---|
| Slice-phase (volume-navigator per-echo phase + amplitude deramp) | `experiments/FSE-DWI_10-20-2026_*/<scan>.nii.gz` (already there, from the auto-reconstruction) | All FSE scans except test1 (no reconstruction) |
| Slice-phase only, phase without deramp | `runs/oct20_corrected/<tag>/<tag>_navphase.nii.gz` | Navigator of the same slice's b0/b10 volume applied to every volume; overlays the folder NIfTIs (same affine; r = 0.998 at b0) |
| Slice-phase + motion (per-shot) | `runs/oct20_corrected/<tag>/<tag>_navphase_shotphase.nii.gz` | Per-shot constant + readout-linear phase from the image (support from that slice's corrected b0); median high-b GEF per scan falls to 0.07–0.12 (test0b 0.19, CHESS off) |
| EPI motion (per-shot) | `runs/oct20_corrected/EPI/EPI_shotphase.nii.gz` (and `EPI_uncorrected.nii.gz`) | 16 interleaves; vendor Nyquist correction already in the input |
| test2 | none | One k-space line per excitation and no navigator: not correctable |

Every file has `.bval`, `.bvec` and a `.json` with the source MRD, volumes, b/Δ/δ, true slice offsets and per-volume/slice GEF before and after; `runs/oct20_corrected/summary.json` collects the medians. test1 files hold its 3 complete volumes only. For test0/test0c the slice positions (−5, −2, 0, 2, 5 mm) are unevenly spaced, so the NIfTI z axis is approximate, as in the folder NIfTIs; the JSON has the true offsets. The motion-corrected images are an image-based estimate for inspection and comparison, not a validated reconstruction: they use the head support as a constraint and cannot recover nonlinear phase. `runs/` is git-ignored; regenerate with `python docs/data/oct20_export_corrected.py`.

## Limitations

Ghost metrics depend on a support mask; at b6000 the brain SNR is 3–18, so GEF has a noise-dependent floor (~0.03–0.08) and small differences are not meaningful. Per-shot correction is image-based (it uses the support as a constraint) and therefore optimistic relative to a real navigator, which measures phase from its own noisy echo. The direction analysis rests on one pure-axis set per sequence from a different day and animal; anatomical axes are inferred from image orientation, not from a localizer record. Velocity sensitivities use rectangular lobes and nominal b; actual gradient waveforms and calibration were not measured. The fat assignment rests on diffusivity and location, not on a chemical-shift-resolved measurement. One animal, one session, no physiological monitoring.

## Reproducibility and evidence

Run from the repository root: `docs/data/oct20_common.py` (loader), `oct20_ghost.py` (metrics, autofocus, alternating projection), `oct20_ghost_batch.py` → [oct20_ghost_fse.csv](data/oct20_ghost_fse.csv), `oct20_ghost_controls.py` → [oct20_ghost_controls.csv](data/oct20_ghost_controls.csv), `oct20_ghost_epi.py` → [oct20_ghost_epi.csv](data/oct20_ghost_epi.csv), [oct20_adjacent_phase.csv](data/oct20_adjacent_phase.csv) and the corrected EPI ROI SNR/ADC (printed), `oct20_offcentre_b6000.py` → [oct20_offcentre_b6000.csv](data/oct20_offcentre_b6000.csv), `oct20_oct12_ghost.py` → [oct20_oct12_ghost.csv](data/oct20_oct12_ghost.csv), `oct20_snr.py` → [oct20_snr.csv](data/oct20_snr.csv) / [oct20_snr.json](data/oct20_snr.json), `oct20_offcentre.py` → [oct20_offcentre.csv](data/oct20_offcentre.csv) / [oct20_offcentre.json](data/oct20_offcentre.json), `oct20_fat_streak.py` → [oct20_fat_streak.csv](data/oct20_fat_streak.csv), `oct20_depth_profile.py` (FSE/EPI retention versus depth, printed), `oct20_orientation_contrast.py` → `b6000_orientation.png` and left/right ratios, `oct20_figures.py` → `docs/figures/physical_scanner_2026-10-20/`, `oct20_export_corrected.py` → `runs/oct20_corrected/`. Image caches are written to `runs/oct20_cache/`.
