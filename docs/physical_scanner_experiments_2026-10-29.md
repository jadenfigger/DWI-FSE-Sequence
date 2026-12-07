# Scanner session, 29 October 2026: water phantom and in-vivo rat brain (surface coil)

**Results report.** Two v1.84 FSE-DWI acquisitions (water phantom `test0`, in-vivo rat brain `tm4`) and two vendor anatomical series (T1, T2) were reviewed from raw k-space and headers. The [scan catalog](../experiments/scan_catalog_2026-10-29.md) is the acquisition record. Analysis code: [`docs/data/oct29_common.py`](data/oct29_common.py) (loader + tm4 stream recovery) and [`docs/data/oct29_invivo.py`](data/oct29_invivo.py) (tables, figures, recovered NIfTI). No raw data, sequence source or existing reconstruction code was modified.

## Principal findings

| Question | Answer from the data | Consequence |
|---|---|---|
| Why did tm4 stop with "Aborted (timeout)"? | **The pulse program finished; the host was still waiting for data that was never going to come.** The protocol (nav_on 2, `VIEWS_PER_SEGMENT` 17, `NO_VIEWS` 153) tells the host to expect 17 readouts per TR, i.e. 300 × 153 = 45,900 readouts. The sequence played **16** readouts per TR. 2,700 TRs × 16 = **43,200** readouts = 282 × 153 + **54**: exactly the console's "experiment 282, view 54". The nominal duration (2,704 TR × 2.5 s) is 1:52:40; the console aborted at 1:53:17, 37 s after the last TR. The PPL (identical file to the phantom's) ran with its nav_on 2 adjustment applied twice; the interpreter reproduces the pattern exactly. | No hardware fault is implied. All 300 volumes were acquired and are recoverable. The v1.84 nav_on 2 block should stop rewriting its protocol variables in place (Recommendations). |
| Why is the SNR so low / why do non-first echoes have strange amplitudes? | **Mostly the 16-vs-17 misalignment.** The host filed the continuous 16-per-TR stream into 17-view shots, so every shot boundary after the first slips by one readout per TR. The k-space centre (echo 1) therefore lands on a different "echo" in each shot and volume (offset advancing by 7 echoes per volume, since 153 mod 16 = 9). Any reconstruction that trusts the 153/17 header produces noise-like, striped images, and the navigator "echo 1" looks like noise with bright late echoes. Re-parsing as 9 TRs × 16 readouts per volume recovers clean images for all 300 volumes. | Use the recovered data (`runs/oct29_recovered/`); the scanner-pipeline reconstruction of tm4 is invalid. |
| After recovery, is the SNR what was expected? | **No, about 6× too low, and the vendor anatomicals show the same loss.** Whole-brain b0 SNR is **18.0** (12 b0 volumes, SD 0.2); the projection for these settings from the 20 October single-slice scans is ~100. Noise is normal for RX 0 / 50 kHz (σ 0.0034 vs 0.0038 expected), so the deficit is **MR signal**: 0.061 vs ≈0.38 expected (6.2×). It is uniform with depth (same dorsoventral profile shape as 20 October) and constant over the whole 1:53 run. RX gain 0 is not the cause (≤9% on 20 October; 0% at matched settings on 12 October). **The vendor T1 and T2 brain SNR is 13 and 12 today versus 136 and 116 on 20 October** (3.5–3.8× lower after scaling for 1.1- vs 3-mm slices), and those scans do not use our PPL. The one recorded setup difference is the transmit gain: **−161 versus −197/−202** on both earlier in-vivo days (+4.1 dB, 1.6× RF amplitude for the same flip). | The low SNR is a session-setup problem (coil position/tuning/matching, RF power calibration, or centre frequency, none recorded), not a sequence problem. Check these before the next in-vivo run (Recommendations). |
| Is the echo train itself abnormal? | **The oddity the console showed is a filing artefact; two smaller real effects remain.** The recovered in-vivo b0 navigator envelope (1, 0.60, 0.58, 0.42, 0.37, …) matches 20 October test0g/test0h (1, 0.60, 0.56, 0.41, 0.34, …). Real effects: (1) in the phantom, echo 2 drops from 1.03 × echo 1 at b0 to 0.72–0.73 at every b > 0, because the diffusion lobes spoil pathways that feed echoes 2+ at b0; (2) in vivo, echoes 3+ lose more at Δ15 (largest gradients) than at Δ40 (e3/e1 at b2500: 0.45 vs 0.55). | Use a small-b reference instead of b0; expect more echo-train loss, and probably more artefact, at short Δ / high G. |
| Diffusion contrast | As expected, at low SNR. Brain powder S/S0 at b1000/2500/4000/6000 = 0.45–0.47 / 0.21 / 0.12 / 0.073–0.077 (Oct 20: b6000 0.077–0.081). Per-direction SNR 8.3 / 3.8 / 2.2 / **1.3**. b0→b6000 ADC 0.43–0.44 ×10⁻³ mm²/s (Oct 20: 0.40–0.44). | b4000–6000 single directions are at the magnitude noise floor: usable only as powder averages with noise-floor handling. |
| Δ dependence | b0→b1000 ADC 0.794 / 0.771 / 0.760 µm²/ms at Δ 15 / 25 / 40 ms with nominal b; **0.767 / 0.752 / 0.746 (± 0.007) with modelled effective b**. Ghosting also falls with Δ (b2500 median GEF 0.12 / 0.085 / 0.072), the opposite of motion sensitivity, which rises with Δ; it removes ≈0.01 more signal at Δ15. | After effective b and the ghost bias, the residual Δ15–Δ40 difference (≈0.01) is within ~1 SEM: no resolvable Δ dependence at this SNR. |

![tm4 as filed (top) and recovered (bottom)](figures/physical_scanner_2026-10-29/tm4_filed_vs_recovered.png)

## What ran

| | Phantom `test0` | In vivo `tm4` | 29 Oct plan (multi-Δ PPR, commit 294ef48) |
|---|---|---|---|
| PPL path (embedded) | `G:\J_Figger\…-1.84.ppl` | **`G:\Beeman_Diff\FSE-DWI\…-1.84.ppl`** | `G:\J_Figger\…-1.84.ppl` |
| Slices | 3 × 1.5 mm at −3.5/0/+3.5 mm | **1 × 1.5 mm at 0** | 3 × 1.5 mm at ±3.5 |
| BW / ESP | **50 kHz** / 13 ms | **50 kHz / 11 ms** | 25 kHz / 13 ms |
| TR / TE / ETL / nav | 2500 / 54 / 16 / nav_on 2 | same | same |
| δ / Δ | 5.0 / 15, 25, 40 | **5.0** / 15, 25, 40 | 4.6 / 15, 25, 40 |
| Table | 57 rows: 3 b0 + b250/500/1000 × 18 | **300 rows: 12 b0 + 24 directions for every b1000/2500/4000/6000 × Δ** | 288 rows: 12 b0 + 12/24/24/32 directions |
| RX / TX gain | 180 / −225 | **0 / −161** | — |
| Nominal duration | 21:32 | 1:52:40 | 1:48:10 |
| Outcome | complete, 17 readouts/TR as expected | "Aborted (timeout)" at 1:53:17; 16 readouts/TR | — |

tm4 started 147.2 min after test0 (scanner clock). The T1 and T2 series have no raw data or timestamps.

## Why tm4 aborted

![raw readout amplitudes as filed and re-parsed](figures/physical_scanner_2026-10-29/tm4_raw_view_alignment.png)

The left panel is the raw MRD as filed: each row is one 153-view volume, cyan lines are where the host thinks shots start (every 17 views). The bright k-space-centre readouts (echo 1 of each shot) instead recur every **16** readouts, so they drift diagonally across the assumed grid. The right panel re-parses the same contiguous stream as 9 TRs × 16 readouts: echo 1 of every TR lines up, the 12 b0 volumes (1, 26, 51 …) are identical and bright, and volume 1 is no longer special.

Evidence chain:

1. **Readout count.** The filled views form one contiguous prefix of 43,200 readouts (282 complete volumes + 54 views of volume 283; volumes 284–300 empty). 43,200 = 300 volumes × 9 TRs × 16 exactly.
2. **Periodicity.** In the as-filed data the centre line appears at view 0, 16, 32 … of volume 1 and at offset (−153·v) mod 16 in volume v. This predicts every observed bright echo (e.g. volume 2 at echo 8, volume 5 at echo 13, volume 26 at echo 16) and predicts that only every 16th volume (1, 17, 33, …; 0-based 153·v ≡ 0 mod 16) looks normal in its first shot. The first pass, which sampled volumes 1–30 and every 10th after, found exactly 1, 17, 81, 161 and 241.
3. **What each TR contains.** Volume-navigator TR: 16 unencoded echoes. Imaging TR: echoes 1–15 phase-encoded in the standard ETL-16 centric order (echo 1 of shot 5 is ky = 0; the echo-1 amplitudes 43, 65, 87, 106, 112, 103, 82, 60 are symmetric about it) and **echo 16 unencoded**: its readout profile correlates 0.96 with the volume navigator's echo 16 (echo 15: 0.34) and has the same amplitude. So the shot navigator is present but the 16th imaging echo is not; rows 0–3 and 124–127 (the 8 outermost of 128 PE lines) were never acquired.
4. **Timing.** The sequence completed all 2,700 imaging TRs + 4 dummies in 6,760 s (1:52:40). The host, expecting 2,700 more readouts, gave up 37 s later. The manuals in `scanner/MR-only Manuals` and the EVO PPL manual do not document an acquisition "timeout" (searched); the arithmetic does not need one to be documented.

**Mechanism: the nav_on 2 adjustment was applied twice.** The operator confirms that `G:\Beeman_Diff\…-1.84.ppl` is a byte-identical copy of `G:\J_Figger\…-1.84.ppl`, so the same source played 17 readouts per TR for the phantom and 16 for tm4. For nav_on 2 the v1.84 PPL rewrites three header variables in place before the run (lines 597–605): `views_per_seg` 17 → 16, `no_views` 153 → 144, `gp_init_var` × 144/153. The repository's PPL interpreter (`dwfse/ppl`) shows:

| Interpreter input (tm4 protocol) | Readouts per TR | Imaging-shot phase-encode multipliers | PE step `gp_inc` |
|---|---|---|---|
| As acquired: 17 / 153 / −985 | 17 | −4, −8 … −64, then 0 | −35 |
| Adjustment already applied once: 16 / 144 / −927 | **16** | −4, −8 … **−60, then 0** | −35 |

The second row reproduces every observed property of tm4: 16 readouts per TR, an all-unencoded volume-navigator TR, 15 phase-encoded echoes in the standard centric positions, the navigator on echo 16, the outer 8 lines missing and an unchanged 40-mm FOV (the step depends on `gp_init_var / no_views`, both rescaled together). The 16/144 inputs also pass every PPL check silently (144 % 16 = 0; 120 imaging lines divisible by 2 × 15).

Echo timing confirms that the train itself was one echo shorter, rather than 17 echoes with one readout lost. In the 12 b0 volume-navigator trains, the 16th readout is 0.97 ± 0.03 of the amplitude extrapolated for echo 16 from echoes 9–15, and 1.14 ± 0.04 of that for echo 17. b1000 agrees (0.95 ± 0.09 vs 1.13 ± 0.11).

The EVO manual states that header variables are "initialised just before the program begins to execute", so a normal start applies the adjustment once. The in-vivo run therefore started from variable values that had already been through it once. These records cannot show how; candidates are a stopped-and-restarted run, a setup/prescan pass, or a repeat/queued run that reused the program state. `views_per_seg`, `no_views` and `gp_init_var` are ordinary (not `common`) variables, so they are not adjusted interactively. The fault is latent in the v1.84 design. Overwriting protocol variables in place is safe only if the program always starts from the PPR values. Once the adjusted values are fed back in, the result is a different but valid-looking protocol (ETL 15 + navigator), and nothing can detect it from inside the PPL.

## Real echo-train effects (after recovery)

![echo envelopes](figures/physical_scanner_2026-10-29/echo_envelopes.png)

Left: the in-vivo b0 navigator envelope matches 20 October once recovered; the as-filed "envelope" of volume 26 (red) shows the spurious flat noise and the echo-16 spike the console displayed. Centre: in the phantom, echo 2+ drop by ~28% as soon as b > 0 (see Phantom). Right: in vivo, echo 2 is unchanged by b (0.59–0.60 at b0, b1000 and b2500), but **echoes 3+ lose more at Δ15 than at Δ40** (e3/e1 b0 0.58; b1000 0.53 vs 0.57; b2500 0.45 vs 0.55). Δ15 needs 1.7× the diffusion-gradient amplitude of Δ40 for the same b, so this is a gradient-amplitude-dependent violation of the CPMG condition (eddy-current or concomitant-field phase after the diffusion block), not motion.

Whether this also structures the residual image ghosting cannot be established at this SNR. On the six most-ghosted Δ15 b1000/b2500 volumes, per-shot autofocus (8 groups) does no better than random 8-row groupings. Per-echo autofocus (15 groups) lowers GEF from 0.10–0.20 to 0.01–0.07, but random 15-group partitions with the same parameter count reach 0.03–0.14, and per-echo clearly beats both controls in only 1 of 8 volumes (volume 69: 0.014 vs 0.061 / 0.084). The navigator envelopes, averaged over 24 volumes per cell, are the robust evidence; the image-domain attribution is not.

## Signal and SNR

![today's b0 versus 20 October](figures/physical_scanner_2026-10-29/b0_vs_oct20.png)

| | Value |
|---|---|
| Whole-brain ROI | 919 px (Oct 20 test1: 1006 px), `oct20_snr.brain_mask` on the mean of the 12 b0 volumes |
| b0 SNR, each of 12 volumes over 1:53 | 17.5–18.4 (mean 18.0); S falls 3% over the first 76 volumes (0.0624 → 0.0603), then flat |
| Expected b0 SNR | ≈100: Oct 20 test1 (86.4) × TR 2500/2000 (1.13) × TE 54/59 (1.14) × √(40/50) (0.89); the 29 Oct plan predicted ~113 for 3 slices at 25 kHz |
| Noise σ (image units) | 0.0034 measured; 0.0038 expected from Oct 20 RX 180 → RX 0 (−18 dB) at 50 kHz. Phantom/in-vivo raw noise per gain step agree (ratio 8.9 vs 7.9 nominal) |
| Brain signal S | 0.061 measured; 0.38 expected → **6.2× deficit** |

What the deficit is **not**:

* **Receiver gain 0.** On 12 October, Q (RX 120) and QQ (RX 0) at identical settings gave SNR 88.3 and 89.7; on 20 October RX 30 cost 9% against RX 180. Noise today scales with gain as expected. RX 0 is not recommended (Oct 20 report), but it explains ≤10%, not 6×.
* **Bandwidth.** 50 kHz instead of the planned 25 kHz costs √2 relative to the plan, but it is already inside the ≈100 expectation.
* **Signal decay during the run.** S is flat across all 12 b0 volumes (the apparent "fade" in the as-filed data was the misalignment).
* **The echo train.** Its shape matches 20 October exactly.

**The vendor anatomicals independently show the loss.** Brain SNR (bright-brain mask, corner noise, Rayleigh background checked: mean/SD 1.82–1.88) of the vendor reconstructions:

| | 20 October (3-mm slices) | 29 October (1.1-mm slices) | ratio after ×(3/1.1) thickness scaling |
|---|---|---|---|
| T1 | 136 | 13.1 | 3.8× lower |
| T2 | 116 | 11.8 | 3.6× lower |

Same in-plane matrix and FOV both days; other vendor protocol settings (TR, averages, bandwidth) are not recorded, so the residual ratio is approximate. These sequences share nothing with the FSE-DWI PPL, so the loss belongs to the session setup.

What the deficit is consistent with: a uniform loss of MR signal at the coil, with the same depth profile shape as 20 October. The recorded difference is TX −161 versus −197/−202 (+3.6–4.1 dB, assuming 0.1-dB units as for RX), which means today's setup needed 1.6× more RF amplitude for the calibrated flip. By reciprocity a coil that is 1.6× less efficient in transmit also receives 1.6× less signal, so coil position/tuning/matching is a strong candidate but accounts for only part of 6×. An RF power calibration that is too high, or a centre frequency that is off (CHESS at −1400 Hz, slice selection), would add to it. None of these is recorded in the MRD. The brain also appears narrower in readout today (≈12 mm vs 15 mm on 20 October), so the slice position or animal differs.

## Diffusion results (recovered tm4)

![powder images per b and Δ](figures/physical_scanner_2026-10-29/tm4_powder_by_b_delta.png)

| b | SNR per direction (Δ15 / 25 / 40) | powder S/S0 (Δ15 / 25 / 40) | median GEF (Δ15 / 25 / 40) |
|---|---|---|---|
| 0 (12 vols) | 18.0 | 1 | 0.043 |
| 1000 | 8.1 / 8.3 / 8.4 | 0.453 / 0.463 / 0.468 | 0.064 / 0.051 / 0.044 |
| 2500 | 3.7 / 3.8 / 3.8 | 0.206 / 0.211 / 0.211 | 0.123 / 0.085 / 0.072 |
| 4000 | 2.2 / 2.2 / 2.1 | 0.121 / 0.120 / 0.120 | 0.151 / 0.126 / 0.110 |
| 6000 | 1.4 / 1.3 / 1.3 | 0.077 / 0.075 / 0.073 | 0.178 / 0.147 / 0.151 |

| Δ (ms) | 2-point ADC b0→b1000 | b0→b2500 | b0→b6000 | mono 0–2500 | DKI D / K (0–6000) |
|---|---|---|---|---|---|
| 15 | 0.792 | 0.632 | 0.426 | 0.623 | 0.754 / 0.59 |
| 25 | 0.770 | 0.623 | 0.433 | 0.615 | 0.740 / 0.58 |
| 40 | 0.759 | 0.622 | 0.437 | 0.615 | 0.736 / 0.57 |

![signal decay per Δ and per-volume SNR over the run](figures/physical_scanner_2026-10-29/tm4_decay_and_stability.png)

### Cortex ROI SNR (dorsal right cortex under the coil)

Whole-brain SNR averages over the surface-coil fall-off, so the primary SNR figure for this session uses a small rectangle in the dorsal right-hemisphere cortex. It spans rows 49–53 × columns 67–76: 50 px, 1.56 × 3.13 mm, 0.5–2.0 mm below the cortical surface, clear of the midline, the lateral edge and the ventricle. Noise comes from a box of the same size and rows in the readout-side background (rows 49–53 × columns 113–122). Its b0 mean is 1.2–1.3 σ (noise only), and its σ matches the full background strips within 1%, with ~7% per-volume scatter from 50 px.

![cortex signal and noise boxes](figures/physical_scanner_2026-10-29/tm4_roi.png)

| b | Δ (ms) | n | Per-direction SNR (mean ± SD) | Powder-averaged SNR |
|---|---|---|---|---|
| 0 | — | 12 | 27.1 ± 2.5 | 93.1 |
| 1000 | 15 | 24 | 12.4 ± 1.3 | 60.8 |
| 1000 | 25 | 24 | 12.9 ± 1.4 | 63.2 |
| 1000 | 40 | 24 | 13.2 ± 1.3 | 64.4 |
| 2500 | 15 | 24 | 5.2 ± 1.2 | 25.6 |
| 2500 | 25 | 24 | 5.6 ± 0.9 | 27.8 |
| 2500 | 40 | 24 | 5.9 ± 0.8 | 28.9 |
| 4000 | 15 | 24 | 2.9 ± 0.8 | 14.3 |
| 4000 | 25 | 24 | 3.0 ± 0.7 | 15.0 |
| 4000 | 40 | 24 | 3.1 ± 0.4 | 15.3 |
| 6000 | 15 | 24 | 1.8 ± 0.5 | 9.2 |
| 6000 | 25 | 24 | 1.8 ± 0.5 | 8.9 |
| 6000 | 40 | 24 | 1.8 ± 0.3 | 8.8 |

Per-direction SNR: S = √(mean(I²) − 2σ²) in the signal box, σ = √(mean(I²)/2) in the noise box, per volume (for b0, per volume of the 12). Powder-averaged SNR = S_powder · √n / mean σ, where S_powder pools the noise-corrected power over the n directions. It is the SNR of the direction-averaged signal; pooling all three Δ gives 108.9 (b1000), 47.5 (b2500), 25.8 (b4000) and 15.5 (b6000).

Cortex b0 SNR is 1.5× the whole-brain value (27.1 vs 18.0). The same boxes placed the same way on 20 October test1 give 108.0: signal rows 55–59 × cols 64–73 (1.5 mm below its cortical surface, 4–13 px right of its midline), noise rows 55–59 × cols 113–122 with σ averaged over its 3 complete volumes. Scaled to today's TR, TE and bandwidth that is 125, so today's cortex is 4.6× below. That day's noise box reads ~9% above its background strips; with the strips the deficit is 5.1×.

At b1000–4000, Δ15 has the lowest SNR, and at b2500–4000 also the largest spread. That fits the short-Δ echo-train loss and ghosting above, so a Δ trend in this small ROI is not a clean diffusion-time effect. Values, including powder S/S0: `docs/data/oct29_invivo_cortex_snr.csv`.

### Whole-brain ROI tables

Units µm²/ms (= 10⁻³ mm²/s), nominal b, brain-ROI powder signal with power-domain noise correction, no per-shot correction. GEF at b ≥ 4000 is noise-limited (per-direction SNR ≈ 1–2) and should be read as an upper bound on detectability, not a ghost measurement.

Observations:

* **Ghosting is low and falls with Δ.** Uncorrected median GEF is ≤ 0.18 at every shell, far below the 0.5–0.8 seen at b6000 on 20 October. At this SNR much of the ghost energy is hidden in noise, so this is not evidence that motion ghosting has gone. The decrease with Δ at fixed b (gradient amplitude falls with Δ) fits the gradient-amplitude-dependent echo-train loss above (eddy currents/vibration) better than tissue motion, which would grow with Δ. Autofocus controls cannot confirm the ghost structure at this SNR (see Real echo-train effects).
* **No resolvable Δ dependence after corrections.** With nominal b, b0→b1000 ADC falls 4% from Δ15 to Δ40 (0.794 → 0.760). The local v1.84 effective-b model (`event-model-primary-pathway`) puts the Δ15 rows higher above nominal than the Δ40 rows (b1000 mean 1035 / 1026 / 1019; b6000 6083 / 6054 / 6035), giving 0.767 / 0.752 / 0.746 ± 0.007. The extra ROI signal that Δ15 ghosting removes accounts for another ≈0.01. What remains (≈0.01, ~1 SEM) is not distinguishable from zero.
* **Bright dorsolateral spots** persist at b4000–6000 (Δ25/40 most clearly), at the dorsal brain edge either side of the midline. Signal that survives b6000 is lipid-like or vascular; this matches the 20 October lipid streak that CHESS missed.
* **Per-shot navigator.** Echo 16 of each shot is an unencoded navigator at TE + 165 ms, with b0 amplitude only ≈1.3× the noise L2. It is unusable for per-shot phase correction at b > 0.

## Phantom test0

![phantom, plain FFT, b0 and b1000 at each Δ and slice](figures/physical_scanner_2026-10-29/phantom_slices_b0_b1000.png)

The phantom run is structurally sound: 57 / 57 volumes, 17 readouts per TR, so the `G:\J_Figger` v1.84 PPL honoured the nav_on 2 contract at ESP 13 / 50 kHz. Its scanner-pipeline outputs (NIfTI, ADC maps) are valid. Their `_beff.bval` is a copy of the nominal b (`BMatrixSource` "nominal-fallback": the effective-b model could not find the PPL on the recon machine).

| | Value |
|---|---|
| Object | water, bright and dome-shaped on the coil side, fading over ~8 mm with depth (surface coil); ~20 mm across in readout |
| Centre-slice b0 SNR | ≈570 using the noise of the b > 0 volumes (σ 0.0284); 90–96 with b0 corner noise, which is inflated 3–6× by a diffuse b0 haze (see below) |
| Ghosting, plain FFT | strong PE ghost bands at ±3.5 mm (echo-2 phase −158° / +145°: the known off-centre phase error, phase law off); the scanner's navigator per-echo phase correction brings b0 GEF to 0.04–0.05 at all slices |
| ADC, centre slice, nominal b (OLS b0–1000) | 1.92 / 1.89 / 1.87 ×10⁻³ mm²/s at Δ15 / 25 / 40 (± 0.05); b ≥ 250 only 1.95 / 1.92 / 1.90 |
| Δ dependence | none (slope −1.9 ± 2.9 ×10⁻⁶ mm²/s per ms, ANOVA p = 0.63): the per-row Δ machinery behaves as free diffusion predicts |
| Absolute ADC | 5–15% below 2.0–2.3, i.e. a phantom at ≈17–18 °C (10 October water gave 1.85 at ~16–17 °C); temperature not recorded |
| b0 offset | b0 sits 9–11% below the log-linear extrapolation from b ≥ 250, so b0→b ADCs rise with b (1.58 / 1.78 / 1.85 at b250 / 500 / 1000, Δ15) |
| Direction dependence | ADC at b1000 ranges from 1.66 to 1.92 across the 6 directions, reproducibly at every Δ and in the scanner TSV. Modelled effective b (1004–1061 per row) narrows it only to 1.64–1.95. The x-heavy directions are lowest ((−0.87, −0.43, 0.25): 1.64–1.66; (0.87, −0.25, 0.42): 1.75–1.78) and the y-heavy (vertical) direction highest ((0.36, 0.93, 0.08): 1.87–1.95). Candidates: a per-axis gradient-calibration error or readout-axis cross term (the −x and +x directions differ, which a cross term would produce), or convection along the vertical axis. An isotropic phantom should not do this; a ±polarity pair along x, y and z would separate the explanations. |

**The b0 volume is not a clean reference.** At b0 the echo train is 1, 1.03, 1.14, 1.05 … (centre slice); as soon as b > 0 (already at b250) echo 2 falls to 0.72–0.73 of echo 1 in every volume and every slice (SD ≤ 0.006), and echo 3 falls further as b rises (0.81 / 0.79 / 0.75 at b250 / 500 / 1000). With surface-coil refocusing errors, part of the b0 signal in echoes 2+ comes from pathways that were not refocused by the first 180° (stimulated echoes from the diffusion interval); any diffusion lobe dephases them. The same unspoiled pathways plausibly explain the diffuse b0 haze and the 10% deficit of b0 against the b > 0 fit. The 12–18 October protocols used a b10 reference volume, which puts the reference on the same pathways as the diffusion-weighted volumes. Today's tables used true b0.

## Anatomical series

![vendor T2, middle slices](figures/physical_scanner_2026-10-29/anat_T2_middle_montage.png)

T1 montage: [anat_T1_middle_montage.png](figures/physical_scanner_2026-10-29/anat_T1_middle_montage.png).

T1 (`84457`, 248 × 256 × 14) and T2 (`84459`, 238 × 256 × 18) are single vendor-reconstructed volumes, 0.16 × 0.156 × 1.1 mm, 40 × 40 mm FOV, slice centres from +1.55 mm to −12.75 (T1) / −17.15 mm (T2). The header labels them axial, but the content is coronal (montages are displayed with dorsal at the bottom, j = 0). The brain is anatomically normal: about 14–15 mm wide, hemispheres and bright ventricles on T2. Neither shows ghosting or motion in the background. Surface-coil fall-off is moderate (far-side midline 0.44–0.52 of near side on T1, 0.57–0.59 on T2). Both are noisy (brain SNR 12–13; see Signal and SNR). A focal dark void with a bright spot right of the midline appears in T2 slices 9–10 and T1 slices 7–8 (header z −7.3 to −8.4 and −5.1 to −6.2 mm). It looks like a vessel or susceptibility focus, and should be checked against the animal's history. Whether the two series share a z frame, and where the FSE-DWI slice at offset 0 falls in them, cannot be established from the headers.

## Recommendations

1. **Stop the PPL from rewriting its own protocol variables.** In the nav_on 2 block, keep `views_per_seg`, `no_views` and `gp_init_var` untouched and derive runtime copies (ETL, imaging views, rescaled PE amplitude) from them, so that a re-entered or restarted program cannot compound the adjustment. Until then, reload the protocol before every nav_on 2 run, and after a stop or setup pass check the first saved volume. The loader's `filled_views` should advance 17 readouts per TR, and the navigator TR should show 17 unencoded echoes.
2. **Add a raw-view sanity check to the reconstruction.** Before reconstructing, check that the filled-view count equals volumes × `NO_VIEWS`, and that the brightest readout of each shot falls on its echo 1 at the expected period. `oct29_common.stream()` already recovers the 16/TR case from the filled-view count; `bare_bones_recon_fse.py` does not, and would silently produce scrambled tm4 images.
3. **Before the next in-vivo scan, record the setup:** centre frequency, TX gain from the RF calibration and how it was obtained, coil tune/match, and coil position relative to the head. Compare TX with −197/−202 (12 and 20 October); a value near −161 again means the coil coupling is worse or the calibration is off. Run a 30-s b0 pilot and check whole-brain b0 SNR ≈ 80–100 (single 1.5-mm slice, 40–50 kHz) before starting a 2-h protocol.
4. **Use RX 180** (Oct 20 recommendation) and the planned 25 kHz bandwidth (√2 SNR over 50 kHz) unless the shorter ESP is the point of the experiment.
5. **Use a small-b reference (b10–b50) instead of true b0** in the tables, as on 12–18 October, so that reference and diffusion-weighted volumes share the same echo pathways (phantom: b0 is 10% off the b > 0 fit and has a different echo train).
6. **Watch short-Δ / high-G rows.** At Δ15 the later echoes lose more signal, and ghosting is higher. If this persists at normal SNR, a per-echo phase correction measured from each volume's own navigator train (not only the b0 navigators) is the matching fix. Today's navigator SNR is too low to test it.
7. **For tm4 itself:** use the recovered data; analyse b ≥ 2500 only as powder averages with a noise-floor-aware fit, use the effective-b sidecar, and treat any Δ dependence as unresolved at this SNR.
8. **Phantom direction dependence:** add ±x, ±y, ±z b1000 pairs to the next phantom run to separate gradient calibration/cross terms from convection.

## Files

| File | Content |
|---|---|
| `docs/data/oct29_common.py` | Loader for both scans; `stream()`, `recovered_kspace()`, `recovered_images_complex()` for tm4 |
| `docs/data/oct29_invivo.py` | Reproduces every tm4 number and figure here; `--effective-b` also runs the slow effective-b model |
| `docs/data/oct29_invivo_volumes.csv`, `oct29_invivo_summary.json` | Per-volume and per-shell results (whole-brain ROI) |
| `docs/data/oct29_invivo_cortex_snr.csv` | Cortex-box SNR per b and Δ (`CORTEX_ROWS` / `CORTEX_COLS` and `NOISE_BOX_ROWS` / `NOISE_BOX_COLS` in `oct29_invivo.py`) |
| `runs/oct29_recovered/FSE-DWI_tm4_recovered.nii.gz` (+ `.bval`, `.bvec`, `_beff.bval`, `_Delta_ms.txt`) | Recovered magnitude volumes (128 × 128 × 1 × 300, x = readout, y = PE), plain FFT, no navigator correction; `runs/` is git-ignored |
| `docs/figures/physical_scanner_2026-10-29/` | Figures in this report |
