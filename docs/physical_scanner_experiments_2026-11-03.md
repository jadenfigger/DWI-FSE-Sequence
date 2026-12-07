# Scanner session, 3 November 2026: water phantom and in-vivo rat brain (surface coil)

**Results report.** Three v1.84 FSE-DWI acquisitions (water phantom `testDa`, in-vivo rat brain `testD` and `testE`) and two vendor series (FID `84835`, T2 `84837`) were reviewed from raw k-space, the scanner-recon sidecars and the headers. The [scan catalog](../experiments/scan_catalog_2026-11-03.md) is the acquisition record. Analysis code: [`docs/data/nov03_common.py`](data/nov03_common.py) (loader, raw-view contract check, cached effective b) and [`docs/data/nov03_invivo.py`](data/nov03_invivo.py) (every number and figure here). No raw data, scan outputs, sequence source or existing analysis module was modified.

Measured values are stated as such. Interpretations that go beyond the data are marked *inferred*.

## Principal findings

| Question | Answer from the data | Consequence |
|---|---|---|
| Did the 29 October signal deficit persist? | **No.** Cortex-box b0 SNR is **131** (testD) and **124.5 ± 9.8** (testE, 4 b0 volumes). On 29 October (tm4) it was 27.1. Whole-brain b0 SNR is **96.7 / 94.4 ± 1.1**, against 18.0. Noise is the same as 29 October (σ 0.0032–0.0033 vs 0.0030, RX 0 both days), so the **MR signal is 4.66× higher**. The ratio is the same at every shell (4.6–5.5 for the identical tm4 rows), and S/S0 matches tm4 within noise. Today's values equal the normal-setup projection from 20 October (cortex ≈125–128, whole brain ≈100). | 29 October was a uniform multiplicative signal loss in the session setup. Today's setup is normal, and testE is a usable dataset. |
| What does the TX gain say? | **TX −206** in vivo today (FID, T2, testD, testE). The earlier normal days were −197 (12 Oct) and −202 (20 Oct); 29 October was **−161**. On all four in-vivo days a TX near −200 went with normal signal, and the one day at −161 (+4.5 dB more RF) had 4.7× less signal. The vendor T2 tells the same story: brain SNR **112** today, 116 on 20 October (same protocol and geometry), 12 on 29 October. | The recorded TX gain is the cheapest early warning. A value more than ~2 dB above −200 should stop the session for a coil/tune/match check. |
| Did the 16-vs-17 readout slip recur? | **No.** All three files hold exactly volumes × 144 readouts. Every in-vivo volume (2/2 testD, 52/52 testE) passes the layout check (navigator peak on echo 1, imaging peak on an echo 1, echo 1 > echo 16 in every shot). nav_on 1 has no in-place header rewrite. | nav_on 1 / ETL 16 is safe to use as is. |
| testD versus the same measurement on earlier days | b6000/b0 (Δ40, vector (−0.774, −0.191, 0.604)): cortex **0.066**, whole brain **0.072**, GEF 0.11. tm4's exact row: 0.067 / 0.070. 20 October scans with low ghosting (GEF ≤ 0.16): 0.066–0.081. Strongly ghosted ones (GEF 0.56–0.83): 0.023–0.050. b6000 cortex SNR 8.4 (tm4 2.0; 20 Oct test1 8.6). | High-b signal retention is reproducible across days once ghosting is low. The ghosting, not the sequence, sets the scatter. |
| Echo-train loss at Δ15 (29 Oct finding) | **Confirmed in part, and now explained.** On average echoes 3+ lose more at Δ15 than Δ40 at b1000–4000 (e3/e1 0.47 / 0.40 / 0.42 vs 0.56 / 0.55 / 0.53), but the order reverses at b6000 (0.53 vs 0.44). The loss is not uniform. It is set almost entirely by the **phase of echo 2 relative to echo 1** in that volume's navigator (r = 0.985 between e3/e1 and cos φ₂). Volumes with \|φ₂\| < 45° have e3/e1 = 0.555 at any b and Δ, and those with \|φ₂\| > 135° have 0.22. Echo 2 itself is 0.56–0.62 in every volume. **The phase repeats for the same (b, Δ, direction) row on 29 October** (median \|Δφ₂\| 17° at b ≤ 2500 vs 45° for shuffled pairs, p = 0.002). | This is a deterministic violation of the CPMG phase condition by the diffusion block. Inferred: gradient-driven (eddy currents, lobe imbalance across the first 180° or vibration), largest for +y-heavy directions at Δ15. It is not random motion. It also drives the ghosting (below). |
| Ghosting and the image-based per-shot correction | Plain-FFT median GEF is 0.04 at b0 and 0.04–0.11 at b > 0, higher at Δ15 than at Δ40 for b1000–4000. Volumes with e3/e1 < 0.45 have median GEF **0.157**, against 0.059 for e3/e1 ≥ 0.5. The recon's per-shot correction was applied to all 52 volumes. It lowers median GEF to 0.032–0.038 at Δ40 but only to 0.047–0.074 at Δ15, and it raises cortex powder signal by 0.5–10%. The b0-navigator per-echo phase step changes nothing here (median GEF ratio 0.995). | Per-shot phase correction works, but it cannot undo an echo-amplitude modulation. The residual Δ15 ghosting is the CPMG-phase effect. |
| Diffusion results (testE) | Cortex powder S/S0 at b1000 / 2500 / 4000 / 6000 = 0.461 / 0.201 / 0.121 / 0.076 (Δ15) and 0.495 / 0.217 / 0.119 / 0.071 (Δ40). Per-direction cortex SNR is 60 / 25 / 15 / 9 to 10: **b6000 single directions are now above the noise floor** (tm4: 1.8). With effective b, the b0→b1000 per-direction ADC is 0.759 ± 0.043 (Δ15) and 0.694 ± 0.016 (Δ40) µm²/ms in the cortex box, and 0.718 ± 0.019 / 0.706 ± 0.015 in the whole brain. | At low b, ADC is slightly higher at short Δ (cortex +0.065 ± 0.034, 1.9 SEM; brain +0.012 ± 0.009). At high b, Δ15 retains more signal, but that difference disappears when volumes with bad CPMG phase are excluded. **No Δ dependence is resolved beyond ~2 SEM.** |
| Phantom testDa | It is the plan's testD PPR on water (b0 + b6000). The b6000 volume is pure noise (water: e⁻¹²), so ADC ≥ 1.04 µm²/ms only. b0 SNR is 171. There is no b0 noise haze (b0 and b6000 background σ agree within 2%). The b0 navigator envelope is 1, 0.75, 0.84, 0.76, 0.75 …, with **no echo-2 excess** (29 Oct, 3 slices / ESP 13: 1, 1.03, 1.14, 1.05). | The b0 vs b > 0 echo-2 step cannot be tested with this table. The 29 October b0 excess did not appear in a single-slice ESP-11 b0. Run the planned testB/testC. |
| FID and vendor T2 | FID (150-mm slab, in vivo): water peak **−3 Hz** from the observe frequency, FWHM **128 Hz** absorption (0.32 ppm), \|FID\| half-life 0.84 ms, no resolved lipid peak. T2 brain SNR 112 (20 Oct 116). | Centre frequency was on resonance. Keep the FID as the session's frequency/linewidth record; there is no earlier FID to compare its linewidth with. |

![today's b0 versus tm4, same S/σ scale](figures/physical_scanner_2026-11-03/b0_today_vs_tm4_common_scale.png)

## What ran

| | Phantom `testDa` | In vivo `testD` | In vivo `testE` |
|---|---|---|---|
| Plan PPR | testD (not planned for the phantom) | testD | testE |
| Table | b0, b6000 Δ40 along (−0.774, −0.191, 0.604) | same | 4 b0 + b1000/2500/4000/6000 × 6 directions × Δ15/40 |
| Common | 1 × 1.5 mm at 0, FOV 40, 128², 50 kHz, TR 2500, TE 54, ESP 11, ETL 16, nav_on 1 (144 views), δ 5 ms, CHESS on, PPL `G:\J_Figger\…-1.84.ppl` | same | same |
| RX / TX | 180 / −197 | **0** / −206 | **0** / −206 |
| Start (min) / duration | 0 / 0:55 | 48.6 / 0:55 | 53.1 / 19:40 |
| Outcome | complete | complete | complete |

The planned phantom scans testA–C were not run. Embedded protocols equal the plan PPRs except for the console's SMY rounding (0.0282941 → 0.028295) and the gain records (catalog). The plan asked for RX 180 in vivo; RX 0 was used. That costs no measurable SNR at 50 kHz: σ in the box matches the background strips within 1–2%, and RX 0 vs 120 gave equal SNR on 12 October. It still departs from the plan.

## Signal and SNR

![cortex signal and noise boxes](figures/physical_scanner_2026-11-03/roi_boxes.png)

The boxes are the 29 October ones, unchanged. The anatomy has not moved enough to justify shifting them. Today's dorsal cortical surface is at row ≈46.5 (tm4: ≈46.8), the midline at column ≈57–59 and the right lateral edge at ≈80. The signal box (rows 49–53 × cols 67–76, 50 px) therefore sits 0.8–2.0 mm below the surface, 8–19 px right of the midline, in dorsal right cortex as on 29 October. The noise box (rows 49–53 × cols 113–122) is outside the head; its σ agrees with the full readout-side strips within 2% (0.00321 vs 0.00326 testD; 0.00332 vs 0.00328 testE mean). The whole-brain ROI is `oct20_snr.brain_mask` on each scan's mean b0 (923 px testD, 1000 px testE; tm4 919).

### Cortex box (primary)

S = √(max(mean(I²) − 2σ², 0)) in the signal box, σ = √(mean(I²)/2) in the noise box, per volume. Powder-averaged SNR = S_powder · √n / mean σ, with S_powder² the mean of the per-direction S² estimates. Plain FFT, no correction.

| Scan | b | Δ (ms) | n | Per-direction SNR (mean ± SD) | Powder-averaged SNR | powder S/S0 |
|---|---|---|---|---|---|---|
| testD | 0 | — | 1 | 131.1 | 131.1 | 1 |
| testD | 6000 | 40 | 1 | 8.4 | 8.4 | 0.066 |
| testE | 0 | — | 4 | 124.5 ± 9.8 | 247.9 | 1 |
| testE | 1000 | 15 | 6 | 59.6 ± 6.2 | 146.2 | 0.461 |
| testE | 1000 | 40 | 6 | 62.3 ± 5.8 | 152.0 | 0.495 |
| testE | 2500 | 15 | 6 | 25.2 ± 4.4 | 63.1 | 0.201 |
| testE | 2500 | 40 | 6 | 26.6 ± 2.1 | 65.0 | 0.217 |
| testE | 4000 | 15 | 6 | 15.4 ± 2.5 | 38.2 | 0.121 |
| testE | 4000 | 40 | 6 | 15.5 ± 1.9 | 38.0 | 0.119 |
| testE | 6000 | 15 | 6 | 10.1 ± 1.8 | 24.8 | 0.076 |
| testE | 6000 | 40 | 6 | 8.6 ± 0.9 | 21.1 | 0.071 |

Pooling both Δ gives powder SNR 211 (b1000), 91 (b2500), 54 (b4000) and 32 (b6000). On the recon-corrected images the cortex b0 is 126.5 and every b > 0 row is 0–10% higher (`docs/data/nov03_cortex_snr.csv`, `image` = recon-corrected).

### Whole brain

| Scan | b | Δ | n | Per-direction SNR | Powder SNR | S/S0 |
|---|---|---|---|---|---|---|
| testD | 0 | — | 1 | 96.7 | 96.7 | 1 |
| testD | 6000 | 40 | 1 | 6.9 | 6.9 | 0.072 |
| testE | 0 | — | 4 | 94.4 ± 1.1 | 188.8 | 1 |
| testE | 1000 | 15 / 40 | 6 / 6 | 45.1 ± 2.5 / 45.7 ± 2.2 | 110.5 / 111.9 | 0.478 / 0.489 |
| testE | 2500 | 15 / 40 | 6 / 6 | 20.6 ± 2.0 / 20.3 ± 1.8 | 50.6 / 49.9 | 0.219 / 0.216 |
| testE | 4000 | 15 / 40 | 6 / 6 | 11.9 ± 1.8 / 11.1 ± 1.4 | 29.4 / 27.4 | 0.128 / 0.119 |
| testE | 6000 | 15 / 40 | 6 / 6 | 7.5 ± 1.4 / 6.6 ± 0.9 | 18.6 / 16.3 | 0.080 / 0.070 |

### Against 29 October and the expectation

| | Cortex b0 SNR | Whole-brain b0 SNR | σ (box) | TX |
|---|---|---|---|---|
| 29 Oct tm4 (recovered, 12 b0) | 27.1 | 18.0 | 0.0030 | −161 |
| **3 Nov testD / testE** | **131.1 / 124.5** | **96.7 / 94.4** | 0.0032 / 0.0033 | −206 |
| Projection for a normal setup | 125–128 (20 Oct test1 108–111 × TR 1.13 × TE 1.14 × √(40/50)) | ≈100 (86.4 × 1.15) | — | −197 / −202 |

testE versus tm4, same 6 directions at the same b and Δ (identical protocol): the cortex signal ratio is 4.66 at b0 and 4.62 / 4.71 / 4.86 / 4.65 / 5.23 / 4.86 / 4.75 / 5.50 at b1000–6000 × Δ15/40. Cortex S/S0 agrees, e.g. b1000 Δ15 0.461 vs 0.465 and Δ40 0.495 vs 0.490. The b ≥ 4000 ratios scatter 2–18% above the b0 ratio, as expected when tm4's power-domain noise correction works at a per-direction SNR of only 2–3 and n = 6. **The ~5× deficit of 29 October is gone, and it was the same factor at every b, as a setup loss should be.** The b0 S of testE is stable over the 20-minute run: 0.422 / 0.426 / 0.417 / 0.421 at volumes 1 / 14 / 27 / 40.

**TX gain.** By reciprocity (*inferred*), the 4.5 dB extra TX of 29 October (1.68× RF amplitude) accounts for 1.7× of the 4.7× signal difference. The rest needs an additional receive-side loss (detuning or mismatch degrades receive more than reciprocity alone predicts) or a miscalibrated flip. These records cannot separate the two. TX near −200 today, on 12 October and on 20 October, with normal signal on all three days, makes the TX record a reliable go/no-go flag.

## testD against past scans

![b0 and b6000 for every comparison scan](figures/physical_scanner_2026-11-03/testD_vs_past.png)

All are b6000 along (−0.774, −0.191, 0.604) (20 Oct test0g/h: (−0.774, 0, 0.604), 11° away), from the centre slice of the plain FFT, using the same SNR and GEF code. The 20 October cortex box follows that day's surface (≈5 px lower): rows = surface + 3 … + 7, cols 64–73, with test1 at rows 55–59 as in the 29 October report. Note the single-volume σ: test1 gives 111 here, 108 with σ averaged over its three volumes.

| Scan | Day | TR / TE / Δ | slices × mm | BW kHz | RX / TX | cortex SNR b0 / b6000 | cortex b6000/b0 | brain b6000/b0 | GEF b6000 |
|---|---|---|---|---|---|---|---|---|---|
| **testD** | 11-03 | 2500 / 54 / 40 | 1 × 1.5 | 50 | 0 / −206 | **131 / 8.4** | **0.066** | **0.072** | 0.11 |
| testE, same row (vol 32, b0 = mean of 4) | 11-03 | same | same | 50 | 0 / −206 | 133 / 9.4 | 0.083 | 0.074 | 0.05 |
| tm4 vol 160 (exact row) | 10-29 | same | same | 50 | 0 / −161 | 30 / 2.0 | 0.067 | 0.070 | 0.27* |
| 10-20 test0 | 10-20 | 2000 / 59 / 45 | 5 × 1.5 | 40 | 30 / −202 | 68 / 1.3 | 0.023 | 0.028 | 0.83 |
| 10-20 test0c | 10-20 | same | 5 × 1.5 | 40 | 30 / −202 | 61 / 5.5 | 0.080 | 0.081 | 0.05 |
| 10-20 test0d | 10-20 | same | 5 × 1.5 | 40 | 30 / −202 | 76 / 3.1 | 0.040 | 0.041 | 0.75 |
| 10-20 test0e | 10-20 | same | 5 × 1.5 | 40 | 30 / −202 | 74 / 3.9 | 0.050 | 0.055 | 0.56 |
| 10-20 test0f | 10-20 | same | 5 × 1.5 | 40 | 180 / −202 | 77 / 5.1 | 0.066 | 0.072 | 0.16 |
| 10-20 test1 | 10-20 | same | 1 × 1.5 | 40 | 180 / −202 | 111 / 8.6 | 0.076 | 0.076 | 0.12 |
| 10-20 test0g | 10-20 | 3000 / 54 / 40 | 1 × 2.0 | 40 | 180 / −202 | 241 / 11.5 | 0.049 | 0.050 | 0.62 |
| 10-20 test0h | 10-20 | 2000 / 54 / 40 | 1 × 2.0 | 40 | 180 / −202 | 166 / 14.1 | 0.081 | 0.079 | 0.08 |

\* tm4 b6000 is at SNR 2, so its GEF is noise-limited.

* **The b6000/b0 ratio is reproducible when ghosting is low.** testD, tm4 and the 20 October scans with GEF ≤ 0.16 all give 0.066–0.083 (cortex) and 0.070–0.081 (brain), despite different days, TR, TE and Δ. The four strongly ghosted 20 October scans (GEF 0.56–0.83) lose 40–70% of the ROI signal into ghosts (0.023–0.050). Today neither b6000 at this vector ghosted strongly.
* **SNR:** testD's b6000 cortex SNR (8.4) is 4× tm4's and equals 20 October test1's (8.6, single slice, TR 2000 / TE 59 / 40 kHz / RX 180). The 2-mm 20 October scans are higher, as their 1.33× thickness (and TR 3000 for test0g) predicts.
* **Ghosting:** testD b6000 GEF 0.115 plain, 0.049 after the recon's per-shot correction; the testE repeat gives 0.046 plain. Both are in the low range of 20 October (0.05–0.83 for this vector), consistent with that day's finding that high-b ghosting is stochastic.

## testE: diffusion decay and ADC per Δ

![powder images](figures/physical_scanner_2026-11-03/testE_powder_by_b_delta.png)

![decay per Δ against tm4, and per-volume cortex SNR](figures/physical_scanner_2026-11-03/testE_decay_and_snr.png)

The recon's `_beff.bval` equals nominal (`BMatrixSource` "nominal-fallback"), so effective b was computed locally with `scanner/recon/effective_b.py` (`event-model-primary-pathway`; `nov03_common.effective_b`). b0 → 3.6 s/mm². Shell means: Δ15 1035 / 2554 / 4067 / 6083, Δ40 1019 / 2527 / 4031 / 6035. Δ15 rows sit 1.5–3.5% above nominal and Δ40 rows 0.6–1.9%. Units below are µm²/ms (= 10⁻³ mm²/s), powder signal with power-domain noise correction, plain FFT.

| ROI | Δ | b0→b1000 per direction, nominal / effective (mean ± SEM, n = 6) | 2-point powder b0→b1000 / →b2500 / →b6000 (effective) | mono 0–2500 (eff.) | DKI D / K, 0–6000 (eff.) |
|---|---|---|---|---|---|
| cortex | 15 | 0.782 ± 0.042 / **0.759 ± 0.043** | 0.750 / 0.630 / 0.424 | 0.624 | 0.746 / 0.58 |
| cortex | 40 | 0.705 ± 0.017 / **0.694 ± 0.016** | 0.693 / 0.605 / 0.438 | 0.601 | 0.717 / 0.54 |
| brain | 15 | 0.741 ± 0.024 / **0.718 ± 0.019** | 0.716 / 0.596 / 0.415 | 0.590 | 0.710 / 0.59 |
| brain | 40 | 0.717 ± 0.018 / **0.706 ± 0.015** | 0.705 / 0.607 / 0.441 | 0.602 | 0.716 / 0.54 |

Paired by direction (the same 6 vectors at both Δ), Δ15 − Δ40, effective b:

| ROI | b1000 ADC diff | S15/S40 at b2500 | b4000 | b6000 |
|---|---|---|---|---|
| cortex | +0.065 ± 0.034 | 0.90 ± 0.06 | 1.01 ± 0.05 | 1.06 ± 0.06 |
| brain | +0.012 ± 0.009 | 1.01 ± 0.01 | 1.07 ± 0.02 | 1.14 ± 0.04 |

* **Low b:** the short-Δ ADC is slightly higher, the direction expected for restricted diffusion (D falls with diffusion time). Effective b removes about 40% of the nominal difference (cortex 0.077 → 0.065, brain 0.024 → 0.012). What remains is 1.4–1.9 SEM. This is not a resolved effect, but it now has the precision that tm4 lacked (tm4 effective-b b1000 ADC 0.767 / 0.746 at Δ15 / 40).
* **High b:** in the whole brain Δ15 keeps 7% (b4000) and 14% (b6000) more signal than Δ40, giving a higher apparent kurtosis at short Δ (K 0.59 vs 0.54). Gray-matter exchange would predict that sign (*inferred*). **It is confounded, though:** 3 of the 6 Δ40 b6000 volumes, and none of the Δ15 ones, have a bad CPMG phase (\|φ₂\| > 90°, next section), which costs ROI signal through ghosting. Using only volumes with \|φ₂\| < 60°, b6000 brain S/S0 is 0.079 (Δ15, n = 5) versus 0.078 (Δ40, n = 2), and the difference disappears. **Treat the high-b Δ difference as unresolved.**
* Absolute values sit close to 29 October (brain b0→b1000 effective 0.705–0.718 today vs 0.746–0.767; b6000 S/S0 0.070–0.080 vs 0.073–0.077). The small offset at b1000 fits the different brain-ROI size (1000 vs 919 px) and slice position. It is not a sequence change.

## Navigator echoes and the CPMG phase

![navigator envelopes](figures/physical_scanner_2026-11-03/navigator_envelopes.png)

Source: the recon's `_navigator_echoes.csv` (volume navigator, one unencoded 16-echo train per volume, using the volume's own diffusion preparation). The amplitude is noise-corrected, √(L2² − NoiseL2²) / echo 1. Echo-1 L2 / noise L2 is 86 at b0 and 6.5–7 at b6000. tm4 was recomputed from its recovered stream with the same definitions.

* **b0 envelope (in vivo):** 1, 0.60, 0.56, 0.40, 0.34, 0.25, 0.21, 0.17 …, the same in testD, testE and tm4 (0.60 / 0.58 / 0.42 / 0.36). The echo train itself is unchanged across days.
* **By b and Δ (testE, mean of 6 directions), e3/e1:**

| b | Δ15 | Δ40 | tm4 Δ15 / Δ40 (24 directions) |
|---|---|---|---|
| 0 | 0.56 | 0.56 | 0.58 |
| 1000 | 0.47 | 0.56 | 0.52 / 0.57 |
| 2500 | 0.40 | 0.55 | 0.44 / 0.55 |
| 4000 | 0.42 | 0.53 | 0.37 / 0.54 |
| 6000 | **0.53** | **0.44** | 0.42 / 0.51 |

![echo-3 loss versus echo-2 phase; the same rows on two days; ghosting versus echo-3 loss](figures/physical_scanner_2026-11-03/cpmg_phase.png)

**The average hides a two-state pattern.** Per volume, e2/e1 is 0.56–0.62 in every one of the 52 volumes, while e3/e1 ranges from 0.18 to 0.57. That spread is predicted almost exactly by the phase of echo 2 relative to echo 1 in the same train (DC-sample phase, `phase_deg`): r(e3/e1, cos φ₂) = **0.985**. Volumes with \|φ₂\| < 45° give e3/e1 = 0.555 whatever their b and Δ; volumes with \|φ₂\| > 135° give 0.22. Ten of the 48 b > 0 volumes have \|φ₂\| > 90°: 2 / 3 / 2 / 0 at Δ15 b1000–6000 and 0 / 0 / 0 / 3 at Δ40. That count is what makes Δ15 look worse at b1000–4000 and Δ40 worse at b6000. They are mainly the +y-heavy (phase-encode axis) directions (0.36, 0.93, 0.02), (−0.51, 0.85, 0.15) and (0.10, 0.43, 0.90).

**The phase is reproducible across days.** For the 48 testE rows that also occur in tm4, φ₂ for the same (b, Δ, direction) differs by a median of 17° at b ≤ 2500 (24 pairs), against 45° when the pairing is shuffled (p = 0.002, 2000 permutations). At b ≥ 4000 tm4's navigator SNR (≤ 3) makes the comparison uninformative (median 66°).

Interpretation (*inferred*): the diffusion preparation leaves the magnetization at a row-dependent phase relative to the refocusing axis. With the surface coil's imperfect refocusing, the CPMG component (echo 2, then the stable train) survives, while the non-CPMG component dephases from echo 3 on. φ₂ measures the misalignment. The effect is deterministic for a given row and shows up on two days with two animals, so it is driven by the gradients: eddy currents, an imbalance between the two diffusion lobes around the first 180°, or gradient-induced vibration. These data cannot separate those causes. Random brain motion does not repeat between days. The phase is larger at Δ15 than at Δ40 at similar amplitude (Δ15 b1000 versus Δ40 b2500, both G ∝ 8–9), so lobe timing matters as well as amplitude. The 29 October statement "echoes 3+ lose more at Δ15" holds on average at b ≤ 4000, but the mechanism is this phase and it is row-specific.

## Ghosting and the per-shot correction

![GEF by b and Δ, before and after the recon correction](figures/physical_scanner_2026-11-03/testE_ghosting.png)

| b | Δ | GEF plain (median) | recon final (median) | cortex powder S corrected / plain | per-shot residual SD (deg) |
|---|---|---|---|---|---|
| 0 | — | 0.042 | 0.034 | 1.025 | 5.0 |
| 1000 | 15 / 40 | 0.070 / 0.044 | 0.051 / 0.032 | 1.008 / 1.045 | 9.1 / 9.8 |
| 2500 | 15 / 40 | 0.104 / 0.070 | 0.074 / 0.033 | 1.005 / 1.075 | 11.6 / 13.2 |
| 4000 | 15 / 40 | 0.109 / 0.085 | 0.069 / 0.035 | 1.062 / 1.072 | 13.5 / 14.5 |
| 6000 | 15 / 40 | 0.082 / 0.093 | 0.047 / 0.038 | 1.102 / 1.087 | 14.5 / 16.7 |

* Ghosting is low overall, well below the 0.5–0.8 seen on 20 October at b6000. It is higher at Δ15 for b1000–4000, the opposite of what motion sensitivity (√(bΔ)) predicts. It tracks the CPMG phase instead: median GEF 0.157 (plain) / 0.086 (final) for the 10 volumes with e3/e1 < 0.45, against 0.059 / 0.033 for the 32 with e3/e1 ≥ 0.5 (r = −0.54 plain, −0.76 final).
* The recon's image-based per-shot correction (constant + readout-linear phase per shot, kept only where it lowers GEF) was applied to all 52 volumes. At Δ40 it brings every shell to 0.032–0.038. At Δ15 it leaves 0.047–0.074, the residual being largely the bad-phase volumes. *Inferred:* a per-shot phase can remove the shot-to-shot phase scatter, but not an echo-dependent amplitude modulation whose depth itself varies with the shot's phase.
* The b0-navigator per-echo phase step does nothing for this centred slice: b0 echo phases are within ±4° (testE), and the median GEF ratio with/without it is 0.995. The recon-corrected images carry 0.5–10% more cortex signal at b > 0, largest at high b, where ghost energy is returned to the object.

## Phantom testDa

![phantom](figures/physical_scanner_2026-11-03/phantom_testDa.png)

| | Value |
|---|---|
| Protocol | plan testD on water: b0 + b6000 Δ40, RX 180 / TX −197; phantom temperature not recorded |
| Object | bright dome on the coil side, off-centre to +x: ROI (b0 > 0.5 × 99.5th pct) columns 56–119, rows 33–58; the edge reaches the right FOV border at ~3σ |
| b0 SNR | **171**, σ from the b6000 image (Rayleigh mean/SD 1.905, noise only). The left-strip σ of the b0 image agrees within 2% (0.0325 vs 0.0318), so **no b0 haze** (29 Oct test0: b0 corner noise inflated 3–6×) |
| b6000 | noise only: S² estimate < 0 in the ROI, navigator echo 1 = 1.0 × noise L2. ADC ≥ **1.04 µm²/ms** (2σ bound): consistent with water but uninformative |
| b0 navigator | 1, 0.75, 0.84, 0.76, 0.75, 0.73, 0.71, 0.68 … 0.54 (echo 16); b0 echo phases 15–35° |
| Ghosting | recon b0 GEF 0.042 → 0.028 |
| View contract | b0 passes; b6000 is noise (not testable) |

The 29 October phantom showed echo 2 at 1.03 × echo 1 at b0 and 0.72 at every b > 0. Today's b0 already shows the lower level (0.75), with the echo-3 > echo-2 pattern of a refocusing-error train. The b > 0 half of that comparison is missing, because b6000 water has no signal. *Inferred:* the 29 October b0 excess belonged to that configuration (3 slices, ESP 13 ms) and is not a general b0 property. The planned testC (b5–b1000 along x, b0 at start, middle, end) is the scan that settles it.

## FID and vendor T2

![FID](figures/physical_scanner_2026-11-03/fid_84835.png)

**FID `84835`** (`1pulsch_phase_clin.ppl`, acquired 3.9 min before testD on the animal, RX 180, TX −206): a non-localised pulse-acquire over a 150-mm slab, 2048 points at 50 kHz. The water peak is at **−3 Hz** from the observe frequency, so the frequency was on resonance. Linewidth is **128 Hz** FWHM in absorption (0.32 ppm at 400 MHz) and 204 Hz in magnitude. \|FID\| falls to ½ in 0.84 ms and to 1/e in 1.38 ms, with first-point SNR 1250. There is no resolved lipid peak; absorption at −1400 Hz (the CHESS frequency) is ≤ 2% of the peak. This is a whole-head global linewidth including scalp and muscle, so it is an upper bound for the imaging slice. No earlier FID exists in the repository to compare with. `tools/frequency_check.py` does not apply (it needs two imaging scans at 20 and 40 kHz).

![vendor T2](figures/physical_scanner_2026-11-03/vendor_T2_nov03_vs_oct20.png)

**T2 `84837`** (`fse3d_2711.ppl`; TR 2000, TE 39, ESP 13, ETL 7, 5 × 1.5 mm at 3-mm spacing, 238 × 256, 33 kHz, RX 0, TX −206). The header is unambiguously the T2 protocol (see the catalog: the request said "t1"). Brain SNR, with the 29 October method (bright-brain mask, 12% corner noise, Rayleigh-checked: corner mean/SD 1.83–1.86):

| | 11-03 T2 84837 | 10-20 T2 83987 | 10-29 T2 84459 | 10-20 T1 83988 | 10-29 T1 84457 |
|---|---|---|---|---|---|
| Median over slices | **112** | 116 | 12 | 136 | 13 |
| Per slice | 111 / 124 / 116 / 112 / 111 | 126 / 123 / 115 / 110 / 116 | 8–14 | 118–143 | 12–16 |

Same protocol, matrix and affine as 20 October, and the same SNR within 4%. Image correlation with 20 October is 0.79, a different acquisition of similar anatomy. The vendor scan independently confirms that the 29 October loss was session-specific and is gone.

## What is working, what is not

**Working**

* Session setup: signal back to the 20 October level (cortex b0 125–131, whole brain 94–97), TX −206, frequency on resonance.
* nav_on 1 / ETL 16 layout on the v1.84 PPL from `G:\J_Figger`: every volume matches the 144-view contract, and no recovery was needed.
* The testE dataset: complete, stable (b0 S ±1% over 20 min), per-direction b6000 cortex SNR 9–10, low ghosting after the recon's per-shot correction (median GEF ≤ 0.04 at Δ40, ≤ 0.074 at Δ15).
* The scanner recon's image-based per-shot correction, and its new `_navigator_echoes.csv`, which made the CPMG-phase analysis possible.

**Not working / open**

* **Row-dependent CPMG phase** after the diffusion block: it costs echo 3+ amplitude in ~20% of b > 0 volumes and is the main source of residual ghosting at Δ15. It is reproducible across days.
* The scanner recon still writes nominal `_beff.bval` (`nominal-fallback`). Its effective-b model does not find the PPL on the recon machine.
* No phantom calibration today: testA–C were not run, and testDa's b6000 is uninformative for water.
* RX 0 in vivo against the plan's 180. Not costly at 50 kHz, but it deviates from the agreed protocol.

## Recommendations for the next session

1. **Keep today's setup routine, and gate on TX.** Record the TX gain and FID (frequency, FWHM) before the first DWI, and run the 55-s testD pilot. Proceed only if TX is within ~2 dB of −200 and the cortex box b0 SNR is ≥ 100 (single 1.5-mm slice, 50 kHz). Today's baseline: TX −206, −3 Hz, 128 Hz, cortex 131.
2. **Run the phantom scans that were skipped, testB first.** testB (Δ15 vs Δ40 at b1000/b2500 along x, y, z in water) is the direct test of the CPMG-phase finding. If the phantom volume navigators show the same row-dependent φ₂ (motion-free), the cause is gradient hardware: eddy currents or lobe balance. Then testA (±axis pairs: gradient calibration or cross terms) and testC (low-b echo-2 step).
3. **Correct the CPMG phase at its source.** The phase is reproducible per (b, Δ, direction), so it can be measured once (phantom testB, or the volume navigators of a short in-vivo pre-scan) and compensated. Two routes are possible: a per-row refocusing-pulse phase offset in the PPL (the existing `v184_phase_bias` is one value for all rows), or rebalancing of the diffusion lobes / eddy-current pre-emphasis on the axes involved (the +y-heavy directions are worst). Until then, flag volumes with \|φ₂\| > 90° from the navigator CSV and analyse with and without them.
4. **Reconstruction:** feed the local effective b into the recon (install the PPL path it searches, or pass it explicitly) so `_beff.bval` is no longer nominal. Use the recon-corrected NIfTI for analysis; it returns 0.5–10% of the high-b signal from the ghosts.
5. **Use RX 180** as planned (RX 0 is the same SNR here, but keep one gain across sessions). Keep b0 interleaved; testE's 4 b0 at volumes 1/14/27/40 confirmed stability.
6. **For Δ dependence:** with today's SNR, 6 directions per (b, Δ) give ~2-SEM sensitivity to a 0.02–0.06 µm²/ms ADC difference. Either fix the CPMG phase first (so that Δ15 and Δ40 carry the same artefact), or double the directions at b1000 and b4000, before claiming a diffusion-time effect.

## Summary of key numbers

| Quantity | Value |
|---|---|
| Cortex b0 SNR | testD 131.1; testE 124.5 ± 9.8 (n = 4); tm4 27.1; expected 100–128 |
| Whole-brain b0 SNR | testD 96.7; testE 94.4 ± 1.1; tm4 18.0; expected ≈100 |
| Signal today / 29 Oct (same rows) | 4.66 at b0; 4.6–5.5 at b1000–6000; noise σ the same (RX 0 both days) |
| TX gain | −206 in vivo (Oct 12 −197, Oct 20 −202, Oct 29 −161); phantom −197 |
| Raw views | 144 per volume in every file; 52/52 testE and 2/2 testD volumes pass the layout check |
| testD b6000/b0 | cortex 0.066, brain 0.072 (tm4 0.067 / 0.070; low-ghost 20 Oct 0.066–0.081); b6000 cortex SNR 8.4 |
| testE cortex powder S/S0 (Δ15 / Δ40) | b1000 0.461 / 0.495; b2500 0.201 / 0.217; b4000 0.121 / 0.119; b6000 0.076 / 0.071 |
| testE b1000 ADC, effective b | cortex 0.759 ± 0.043 / 0.694 ± 0.016; brain 0.718 ± 0.019 / 0.706 ± 0.015 µm²/ms (Δ15 / Δ40) |
| CPMG phase | r(e3/e1, cos φ₂) = 0.985; e3/e1 0.555 (\|φ₂\| < 45°) vs 0.22 (\|φ₂\| > 135°); 10/48 b > 0 volumes \|φ₂\| > 90°; cross-day median \|Δφ₂\| 17° vs 45° shuffled |
| GEF (testE, plain → recon final) | b0 0.042 → 0.034; b > 0 0.044–0.109 → 0.032–0.074 |
| Phantom testDa | b0 SNR 171; b6000 noise only (ADC ≥ 1.04); b0 navigator e2/e1 0.75 |
| FID | −3 Hz, FWHM 128 Hz (0.32 ppm), T½ 0.84 ms |
| Vendor T2 brain SNR | 112 (20 Oct 116, 29 Oct 12) |

**Anomalies:** testA–C not run, and the unplanned testDa run instead; RX 0 in vivo (plan: 180); scanner `_beff.bval` nominal; vendor series filed inside the testE folder (moved); the "t1" in the request is a T2 by header; row-dependent CPMG phase in ~20% of b > 0 volumes; testE volumes 22 and 26 have their k-space peak one shot off centre (high-b ky shift, not a filing error).

## Files

| File | Content |
|---|---|
| `docs/data/nov03_common.py` | Loader for testDa/testD/testE and the vendor headers; `view_contract()`; cached `effective_b()` |
| `docs/data/nov03_invivo.py` | Reproduces every number and figure here (`--effective-b` first time) |
| `docs/data/nov03_volumes.csv` | Per volume: b, Δ, direction, effective b, cortex and brain SNR, GEF plain / recon, recon QA |
| `docs/data/nov03_cortex_snr.csv`, `nov03_brain_snr.csv` | Per (scan, b, Δ) tables, plain and recon-corrected (cortex) |
| `docs/data/nov03_navigator.csv` | Navigator envelopes per (scan, b, Δ), with tm4 (all and testE-direction subsets) |
| `docs/data/nov03_testD_vs_past.csv` | testD against tm4 and 20 October |
| `docs/data/nov03_summary.json` | Everything above, plus the CPMG-phase statistics, phantom, FID, vendor T2 and chronology |
| `docs/figures/physical_scanner_2026-11-03/` | Figures in this report |
| `runs/nov03_cache/` | Image and effective-b caches (git-ignored) |
