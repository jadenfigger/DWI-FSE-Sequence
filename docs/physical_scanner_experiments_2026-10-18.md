# v1.84 water/oil phantom qualification, 18 October 2026

**Results report and recommendations for the rat pilot on Monday 19 October and the full session on Tuesday 20 October 2026.** All 48 valid acquisitions were analyzed from raw complex data. The [existing catalog](../experiments/scan_catalog_2026-10-18.md) supplies acquisition chronology and protocol-versus-plan comparisons; this report adds reconstruction validation, quantitative results and scientific decisions. No raw acquisition, frozen sequence, or existing reconstruction implementation was modified.

## Principal findings and decision

**Use stock RF and rectangular CHESS as the starting candidates. The off-center phase problem remains unresolved, so today's data support a centered-slice FSE pilot, not unconditional approval of a whole-brain multislice FSE protocol.** ETL8 is the conservative anatomy/quantification starting point; ETL16 is a useful speed comparison. Retain TE43/ESP11/TR2000 ms, 1-mm thickness, navigator mode 1 and four startup dummy TRs. Recalibrate with the animal and its coil before using the phantom settings.

| Question | Answer from this session | Decision against the plan |
|---|---|---|
| RF winner | Paired RF adds only 0.59% water signal at ETL8 and 0.91% at ETL16; no consistent SNR benefit, higher ETL16 ghosts | Paired candidate fails the >5% improvement rule; retain stock under the predefined rule |
| First-refocusing phase law | Center passes; all four tested nonzero offsets fail in both repeats, even with correction enabled | Off-center qualification FAIL; no validated replacement coefficients |
| Cross-talk / minimum gap | Center losses 0.8%, 27.7%, 37.6% for gaps 1.8, 0.2, 0 mm | 1.8 mm is the smallest **tested** gap meeting the signal criterion; phase qualification is a separate failure |
| CHESS shape | Rectangular oil reduction 72.9%, water retained 99.3%; Gaussian oil reduction 35.6%, water retained 98.9% | Rectangle PASS; Gaussian seed FAIL |
| Navigator 2 | Both centered repeats and the wide low/high-b scan are complete, correctly split and reconstructed | Stored-volume/layout PASS; no motion benefit established |
| Per-row timing | Explicit/inherited equivalent rows agree within about 1%; source events use the intended independent timings | Model/metadata inheritance PASS; only b100 has a timing-matched isolated control |
| Dummy-cycle timing | Four startup dummy TRs occur once for the whole PPR; all slices in one batch share the TR | T9 acquisition estimate is 10:08, rather than 18:00 |
| Water ADC and z bias | Central ADC is about 1.86-1.90 x10^-3 mm2/s across weighting choices; effective b explains most signed z contrast, leaving a 0.7-2.0% z/xy difference depending on weights | Central slice is the primary water benchmark; absolute calibration lacks measured temperature and gradient telemetry |
| b0 versus b10 | b0 image/echo-1 behavior is still anomalous and row history is incompletely controlled | Retain b10 for the reference; do not silently replace it with b0 |
| Drift | Matched stock reference +4.20%; matched paired reference +5.03% over about 65 min | Stock below the practical 5% flag; paired marginally exceeds it |
| Stresses | No missing volumes/lines; ETL32 increases ghosts; short TR, narrow gaps and combined settings lose substantial signal | Complete playback is not image-quality qualification; avoid ETL32, TR1000 and touching slices for routine pilot use |

ADC numbers, conditional uncertainty intervals, drift sensitivity, polarity pairs and the matched closing comparison are reported in T9 below. This separation matters: a nominal-b z discrepancy alone does not prove a gradient-axis calibration fault, and an inferred water temperature is not a temperature measurement.

![Session overview with fixed water and oil masks](figures/physical_scanner_2026-10-18/session_overview_audit.png)

Each panel uses a water-referenced display scale for visual assessment. Cross-panel brightness is not a quantitative comparison across PE128 and PE64: inverse-FFT scaling changes with matrix size. Cyan marks the eroded water annulus; orange marks the eroded oil core. The obvious off-center distortion is present with phase correction both bypassed and enabled.

## Session record and analysis validation

The water annulus surrounds a central oil tube. Common acquired settings were 35-mm FOV, 128 read samples at 25 microseconds (40 kHz), stock or paired v1.84, centric ordering, one average, four startup dummy TRs, receiver gain 30, transmit gain -196, rfcal 594, p180_scale 200 and alpha 90 degrees. TE43/ESP11/TR2000 ms was accepted except for the specified timing/stress tests. Temperature, center frequency, linewidth, independent per-RF calibration and the RF/CHESS decision notes were not recorded. Equal RF settings do not prove independently matched physical flip angles.

The source-flow acquisition estimates sum to **44:38.2** for all 48 scans. From the first recorded start to the modeled end of the last scan is about **69:54.7**; the difference includes inter-scan loading, initialization, handling and other delays. Actual per-scan stop times were not saved, so the latter is a start-time-plus-duration estimate, not a measured session stopwatch total. The catalog preserves the full start-time ledger.

Tests 0 and 1 leave no saved calibration scan or hardware compile/playback log in this dataset. They cannot be retrospectively marked passed. All 42 core stock-route acquisitions are present, plus the three single-slice refreshes, extra CHESS OFF, and both stock/newrf closing routes. Missing optional scans are listed in the catalog: no Gaussian T10 ADC, no settled b1000 extra control, and no optional +/-3.6-mm boundary test. These omissions limit specific conclusions; they do not make the 48 valid acquisitions incomplete.

The shared loader was reviewed and completed before interpreting results. It uses explicit MRD choices, checks binary dimensions against embedded protocols and reconstructs by raw splitting, intended PE reordering and a complex FFT with navigator correction OFF. The short-name all-zero aborted file inside the -2.8-mm phase-on folder is rejected; the complete named primary is used. The valid truncated filename in the +2.8-mm high-b folder is handled explicitly.

| Imaging PE / ETL / navigator | Raw views | Validation |
|---|---:|---|
| 128 / 8 / 1 | 136 | PASS |
| 128 / 16 / 1 | 144 | PASS |
| 128 / 32 / 1 | 160 | PASS |
| 64 / 16 / 1 | 80 | PASS |
| 128 / 16 / 0 | 128 | PASS |
| 128 / 16 / 2 | 153, 17 per block | PASS |

All 48 primary scans contain finite data, every expected stored imaging line is nonzero, and each intended PE row is assigned exactly once. All previous image caches exactly match fresh reconstruction; invalidation now includes provenance. Synthetic ETL8/16/32 phase tests recover known ramp/alternation. Fresh uncached effective-b models reproduce cached results and verify the exact embedded protocol, local PPL and RF-library hashes. These are checks of stored data and the source model; MRD does not contain independent analog gradient or RF telemetry.

**ROIs and noise.** Masks are fixed in physical coordinates across scans and projected onto PE128 or PE64 grids. The water mask excludes the inner wall, outer wall and the shifted oil footprint with a 2-reference-pixel margin. The oil mask is the eroded overlap of the oil footprint and inner tube. The fitted oil shift is about 5.1 read pixels, consistent in scale with the 4.48-pixel shift from -1400 Hz and 312.5 Hz/pixel. No measured spectrum was saved, so this is not a measured carrier calibration. Separate fixed ghost and corner/noise masks are retained. Difference SNR uses SD(image1-image2)/sqrt(2) only for genuinely matching rows; Rayleigh corner sigma uses sqrt(mean(magnitude squared)/2). Both are reported because structured artifacts and two-repeat variability can distort noise estimates.

Two ghost conventions appear below and are labeled: **mean ghost/water**, and **excess RMS ghost/water**, defined as sqrt(max(mean(ghost squared)-mean(noise squared),0))/mean(water). Neither is a percentage of all signal displaced outside the object. Compare like metrics. High-b ratios can rise partly because water attenuates while ghosts or oil remain.

**Uncertainty.** Spatial block intervals preserve paired observations and shared references; they describe spatial variability conditional on these acquisitions. They omit between-scan systematic error, model uncertainty, unknown temperature and actual gradient calibration. T11/T12 low/high-b volumes are not repeats. Navigator phase at high b with CHESS OFF may be oil dominated, so a global navigator fit cannot certify water phase. Fits must be judged with their residuals, echo-window dependence and images.

**Effective b.** The acquired automatic sidecars used nominal fallback. All effective-b conclusions here use the exact embedded protocol and local PPL event model with verified hashes. The model uses instantaneous RF and a primary coherence pathway at the k-space-center echo of a representative imaging shot, includes imaging-gradient cross terms and assumes RF/gradient timing. It is not a measured gradient calibration, a mixed-pathway FSE model, or a full-volume mean. For isotropic water use its trace; for tissue tensor work retain the full six-component matrix and actual orientation metadata.

Validation evidence: [loader audit](../runs/oct18_loader_validation.json), [effective-b provenance audit](../runs/oct18_provenance_validation.json), [independent integration checks](data/oct18_integration_audit.json), [all 373 volume/slice measurements](data/oct18_all_metrics.csv), and [loader API/methods](data/oct18_common_USAGE.md).

## Tests 2/3: RF screen

Purpose: determine whether the paired excitation/refocusing RF produces a repeatable >5% useful signal/SNR gain at ETL8 and ETL16 without losing useful echoes or increasing ghosts/phase modulation. Both RF routes used TE43/ESP11/TR2000, 1-mm centered slice, PE128, b10 +x, nav1, CHESS off, RX30/TX−196 and identical rfcal594/p180_scale200. Independent physical RF calibration records are unavailable, so this is a comparison at the acquired settings.

| RF / ETL | Water repeats | Repeat change | SNR difference | SNR corner Rayleigh (repeat 1 / 2) | Corrected ghosts (repeat 1 / 2) |
|---|---:|---:|---:|---:|---:|
| stock / 8 | 1.1895 / 1.1900 | +0.04% | 43.1 | 81.8 / 109.9 | 5.19% / 3.58% |
| newrf / 8 | 1.1923 / 1.2014 | +0.76% | 46.0 | 105.5 / 146.6 | 5.93% / 3.43% |
| stock / 16 | 1.1211 / 1.1171 | -0.36% | 30.2 | 159.7 / 123.9 | 3.77% / 4.65% |
| newrf / 16 | 1.1303 / 1.1281 | -0.19% | 24.3 | 132.2 / 136.0 | 4.66% / 6.45% |

Paired/stock results:

| ETL | Mean water change | Water change per repeat | Spatial block 95% interval | Difference-SNR change | Raw echo amplitude ratio range |
|---|---:|---:|---:|---:|---:|
| 8 | +0.59% | +0.23% / +0.95% | +0.00% to +1.22% | +6.6% | 0.9993–1.0136 |
| 16 | +0.91% | +0.82% / +0.99% | +0.63% to +1.17% | -19.5% | 0.9871–1.0223 |

**Decision: paired RF does not pass the >5% win rule; retain stock.** Water gains are small and repeatable in sign, but below the predefined threshold at both ETLs. Difference-SNR and corner-SNR do not establish a consistent improvement; corner estimates fluctuate with structured background, so they cannot substitute for the useful-signal result. Paired ETL16 corrected ghosts are higher in both repeats. No retained navigator echo loses >5% absolute amplitude. Centered phase coefficients meet the 5-degree limits, but ~4–6-degree fit residuals mean a two-parameter phase model is not exact. The result provides no evidence for a paired RF advantage in cross-talk or in-vivo B1 behavior.

![RF echo envelopes](figures/physical_scanner_2026-10-18/rf_echo_envelopes.png)

## T4: first-refocusing phase correction

Purpose: test the Oct16-derived bias12/slope−210 correction at0, ±1.2 and±2.8mm, matched phase off/on, with two b10 repeats and high-b1000z outer checks. All use stock RF, 1mm thickness, ETL16, TE43, TR2000, CHESS off, navigator1. The aborted short-name extra MRD was excluded.

Result: the center passes. Every off-center position fails the prescribed joint |ramp|≤5°/echo and |alternation|≤5° limits in both repeats, both phase states, and both first8/all16 windows. The law gives a small improvement at negative offsets, no clear improvement at+1.2mm, and worsens+2.8mm. It is not validated for off-center quantitative imaging.

|z mm|h off→on, all16 °|h off→on, first8 °|RMS on all16 °|water on/off|ghost off→on|
|---:|---:|---:|---:|---:|---:|
|-2.8|-28.1→-22.7|-55.8→-47.6|28.5|1.011|0.214→0.204|
|-1.2|-11.5→-8.1|-22.0→-16.8|10.7|1.013|0.130→0.116|
|+0.0|-1.8→0.1|-1.4→1.5|2.9|1.005|0.040→0.041|
|+1.2|7.3→7.2|20.0→18.5|15.1|0.995|0.111→0.114|
|+2.8|24.8→32.4|56.7→68.0|39.5|0.990|0.217→0.226|

The model is descriptive, not a complete phase correction: phase-on off-center all16 RMS residuals are10–40°, and fitted alternation decreases substantially between first8 and all16. This is an echo-dependent transient. Low-b ramps in the continuous near-zero-ramp branch remain below1°/echo; ramp alone would miss the failure. The alternate (s±180,h±90) representation exactly reproduces the phases, so the minimum-|h| alias may misleadingly report a nearly180° ramp in first8 outer fits. We preserve both branches and use the near-zero-ramp branch only for continuity with the vendor-mode Oct16 analysis. Neither branch passes. An independent circular-residual least-squares refinement agrees with the grid fit to0.051° in h and0.02°/echo in s.

The on/off water-signal changes are only−1.0% to+1.3%. Mean ghost/water is about0.04 at center,0.11–0.13 at±1.2mm and0.20–0.23 at±2.8mm. The law reduces the negative-offset ghost modestly and slightly worsens the positive-offset ghost. These are fixed-mask, navigator-correction-off images; the separate noise-corrected RMS ghost values are in the CSV. The ghost metric differs from the Oct16 implementation, so phase values can be directly window-matched but cross-date ghost ratios should not be numerically equated.

High-b1000z, phase-on:
- z=-2.8mm: full16 low-ramp-branch s=-0.4°/echo,h=-5.8°,RMS=24.0°; first8 s=-0.5,h=-24.9,RMS=19.5. Water=0.120, oil=0.796, ghost/water=0.291, corner SNRwater=19.6. FAIL.
- z=+2.8mm: full16 low-ramp-branch s=-16.4°/echo,h=-78.4°,RMS=55.7°; first8 s=-0.7,h=-89.9,RMS=12.7. Water=0.137, oil=0.786, ghost/water=0.266, corner SNRwater=22.7. FAIL.

CHESS is off; the oil remains about0.79 while water drops to0.12–0.14. The global navigator phase at high b is consequently strongly oil weighted and cannot certify water phase. The large RMS and window dependence at+2.8mm also preclude interpreting its canonical fitted163.6°/echo as a single physical water phase ramp.

An additional water-dominant navigator diagnostic limits the unencoded readout projection to columns12–34 and90–102, outside the fitted shifted-oil footprint with0.55mm margins and inside the water tube. The high-b full16 fits then have near-zero ramp (−0.28/+0.06° per echo), alternation−28.0/+18.1° and residual RMS30.9/28.2° at−2.8/+2.8mm. Both still fail. This supports an off-center water phase problem while showing that the extreme global high-b+2.8 ramp fit was species/projection dependent. The projection selection is not a full chemical-species separation; all fits are saved in the JSON.

Source/units check: the 2D source explicitly multiplies RF bandwidth by0.71 before the slice gradient conversion, yielding nominal2130Hz/mm, not3000Hz/mm. With the actual stored gs_var−1377 the intended integer frequencies are−5961,−2554,0,+2554,+5961Hz and the enabled corrections are+137,+66,+12,−42,−113 units. One unit is0.225°; phase_180−correction is applied only to the first180. The subtraction sign matches the prior phcor0 convention. These are modeled source commands, not scanner RF telemetry. We found no source-frequency sign mismatch that explains the scan failure.

Refit: Oct16 used a true manual phcor0 sweep, giving0.411 and0.363° alternation/unit at−1.2/+1.2mm and zero-correction units+63.8/−43.5; its fitted bias11.58 and slope−44.70units/mm led to the current law. Today the matched first8 off-state h is broadly comparable (values above), but on/off secant responses vary with position and can approach zero or reverse sign. A single zero extrapolated from two phase settings is unstable, and the marked echo-dependent transient makes a global scalar h an incomplete target. No defensible replacement bias/slope is established. Any new law is untested and requires a manual phase sweep plus repeat low/high-b validation at every intended slice location.

A descriptive empirical fit to the five off-state positions is h≈−0.47+19.70z degrees for first8 (spatial-fit RMS1.96°), or h≈−1.83+9.19z for all16 (RMS1.15°), z in mm. With phase on, the corresponding slopes remain19.72 and9.31°/mm: the correction did not flatten the positional dependence. These are observed phase trends, not proposed scanner correction coefficients. First8 on/off secant sensitivities at−2.8,−1.2,0,+1.2,+2.8mm are0.060,0.080,0.242,0.036,−0.100°/unit. Their disagreement with the Oct16 ±1.2 sensitivities, their positional variation, and the negative outer positive-z secant prohibit a validated two-parameter law refit.

Recommendation: retain a centered slice as the established phase-passing pilot geometry. For multislice coverage, acquire a short low-b/high-b navigator and ghost check at every intended position; a nonzero gap addresses cross-talk but does not establish off-center phase validity. Do not treat phase_on1 as a proven cure or deploy an inferred coefficient change for quantitative imaging. At center phase_on1 is acceptable; its signal benefit is below1% and both phase settings pass.


![Phase echo trains](figures/physical_scanner_2026-10-18/phase_echo_trains.png)

![Phase criteria and residuals](figures/physical_scanner_2026-10-18/phase_summary.png)

![Phase magnitude comparisons](figures/physical_scanner_2026-10-18/phase_magnitude.png)

![High-b phase diagnostics](figures/physical_scanner_2026-10-18/phase_highb.png)

## T5: slice cross-talk and minimum tested gap

**Purpose.** Compare each slice with an isolated acquisition at the same physical position, separating saturation from repeat scatter and time drift. All tested T5 scans used stock RF, 1.0-mm slices, ETL16, TE43/TR2000, b10, phase correction enabled and two volumes. Narrow-stack center slices have matching isolated references; their outer slices are not used to infer profile widths.

| Pitch / gap (mm) | z (mm) | Water stack / refresh | Stack / earlier T4 | Drift-interpolated sensitivity | Echo-1 stack / refresh | All-repeat ratio range |
|---|---:|---:|---:|---:|---:|---:|
| 2.8 / 1.8 | -2.8 | 0.9691 | 1.0074 | 0.9754 | 0.9853 | 0.9656–0.9726 |
| 2.8 / 1.8 | +0 | 0.9921 | 1.0011 | 0.9966 | 0.9756 | 0.9906–0.9936 |
| 2.8 / 1.8 | +2.8 | 0.9920 | 0.9996 | 0.9944 | 1.0017 | 0.9864–0.9976 |
| 1.2 / 0.2 | +0 | 0.7225 | 0.7290 | 0.7251 | 0.7789 | 0.7199–0.7252 |
| 1.0 / 0.0 | +0 | 0.6237 | 0.6293 | 0.6254 | 0.6858 | 0.6222–0.6252 |

Repeat range combines minimum/maximum of the two stack volumes and two refreshed single volumes; it is descriptive, not a confidence interval. Interpolation assumes linear drift between T4 and T5 singles and is shown only as sensitivity. Whole-slice navigator echo 1 includes oil and therefore is not a water-specific ROI measurement.

| Same-position refresh / earlier reference | Elapsed (min) | Water change | Whole-slice echo-1 change |
|---|---:|---:|---:|
| z=-2.8 mm | 18.7 | +3.96% | +2.61% |
| z=+0 mm | 11.1 | +0.90% | +0.69% |
| z=+2.8 mm | 14.6 | +0.76% | +1.26% |

| Same-slice comparison | Stack h / refreshed-single h (degrees) | Stack / single phase RMS (degrees, worst repeat) | Stack / single corrected ghosts |
|---|---:|---:|---:|
| pitch 2.8, z=-2.8 | -25.7 / -10.1 | 29.8 / 24.0 | 26.0% / 23.8% |
| pitch 2.8, z=+0 | -0.0 / +1.4 | 4.2 / 4.6 | 4.6% / 4.1% |
| pitch 2.8, z=+2.8 | +30.6 / +30.2 | 37.6 / 38.4 | 29.2% / 27.9% |
| pitch 1.2, z=+0 | +1.8 / +1.4 | 5.7 / 4.6 | 4.8% / 4.1% |
| pitch 1.0, z=+0 | +1.0 / +1.4 | 5.6 / 4.6 | 5.9% / 4.1% |

The first-16-echo navigator phase fit uses the small-ramp alias. Wide outer slices fail the 5-degree alternation criterion, with substantial non-constant residuals in both isolated and stacked acquisitions. The center remains near zero alternation. T5 center mean-signal changes between repeated volumes are 0.13–0.57%; among all corresponding earlier/refreshed singles the largest change is 2.49%. These repeats cannot exclude systematic drift, which is bounded descriptively by the reference table above.

**Result / decision.** Center-slice water loss is 0.8% at the 1.8-mm gap, 27.7% at the 0.2-mm gap and 37.6% with touching nominal slices. The wide stack passes the planned 5% cross-talk-loss threshold at all three matched positions. The narrow stack losses are far larger than the paired-repeat ranges or observed reference drift. The 0.2-mm loss exceeds the October 16 center water loss of 18.6–20.9% (navigator loss 16–18%); corrected phase and ROI conventions differ, so this is not an RF-profile-width measurement or a controlled temporal change.

**Recommendation.** Retain a 1.8-mm nominal gap (2.8-mm pitch for 1-mm slices): it is the smallest tested gap that meets the signal criterion. No gap between 0.2 and 1.8 mm was tested. Cross-talk passing does not certify the off-center phase/ghost behavior; the wide outer slices have substantial ghosts and must also pass T4 image/phase review. These stock-only data cannot compare new-RF excess cross-talk.

![T5 cross-talk](figures/physical_scanner_2026-10-18/crosstalk_oct18.png)

## T6/T10: CHESS and b0-reference analysis

### T6 — purpose, result and decision

Purpose: independently screen rectangular 710 µs/mul256 and Gaussian 7 ms/mul51 CHESS for at least 60% oil reduction while retaining at least 95% of water signal, without worse spatial uniformity or ghosts. Both shapes used the recorded −1400 Hz carrier. No measured carrier/shape calibration or decision note was saved.

| Setup | Oil suppression | Water retained | Oil repeat/drift envelope | Water repeat/drift envelope | Decision |
|---|---:|---:|---:|---:|---|
| rect | 72.88% | 99.29% | 71.52–73.49% | 98.45–100.22% | PASS |
| gauss | 35.58% | 98.93% | 31.09–38.20% | 98.12–99.82% | FAIL: oil suppression |

Rect precedes both OFF references; Gaussian follows both. OFF/OFF_extra provide a repeat/drift sensitivity range, not a true temporal interpolation bracket. Two repeats cannot establish a population confidence interval.

The ranges include all two-ON by four-OFF repeat pairings, so they explicitly include both repeat variation and the OFF-reference difference. They are not 95% confidence intervals. Rectangular CHESS passes even the worst observed pairing. Gaussian fails even the best pairing.

| Setup | Water CV, both repeats | Ghost / water, both repeats |
|---|---:|---:|
| rect | 5.26, 4.20% | 3.54, 2.80% |
| off | 5.58, 4.86% | 3.50, 5.74% |
| off_extra | 5.54, 5.17% | 3.11, 5.22% |
| gauss | 5.35, 4.67% | 3.99, 3.21% |

Rectangular water retention by four annulus quadrants: 100.06%, 100.06%, 99.38%, 98.34%. No gross water-selectivity penalty or new center-slice ghost problem appears. Residual oil remains coherent and far above thermal noise; suppression is incomplete.

### T10 — purpose, result and decision

Purpose: test the b0 first-echo anomaly and compare the same b0+x, b10+x, b100/300/600/1000+z sequence with rectangular CHESS OFF/ON. Gaussian T10 and the optional settled high-b control were not acquired. There is one acquisition per row; four dummy cycles occur once at PPR start, not at row transitions.

| Slice | b10 ON/OFF water | b1000 ON/OFF water | b10 oil reduction | b1000 oil reduction |
|---|---:|---:|---:|---:|
| -2.8 mm | 93.88% | 69.18% | 45.14% | 72.66% |
| +0.0 mm | 97.43% | 86.19% | 66.85% | 74.11% |
| +2.8 mm | 95.89% | 68.08% | 43.66% | 70.93% |

Outer-slice water ghost ratios are approximately 46–59% at b10 and spatial CV is 42–47%; the center is approximately 5–6% ghost/water with 5–6% CV. Outer-slice ADC estimates are retained as distortion-sensitive diagnostics and cannot establish water diffusion accuracy. CHESS does not repair the outer-slice phase/ghost problem.

#### Center-slice ADC

Fitting is in signal space with constant thermal-noise mean-ROI variance weights. The b10 anchor is +x while the four shells are +z, so the anchored result is an operational mixed-direction ADC. The free-intercept b100–1000 fit isolates +z shells; b0 is excluded from both. Fit residuals and thermal-noise weights understate systematic uncertainty when ghosts, history or drift vary between rows.

| b basis / fit | OFF ADC ×10⁻³ mm²/s | Rect ADC ×10⁻³ mm²/s | ON change |
|---|---:|---:|---:|
| requested / b10_to_shells | 2.0546 | 2.1262 | +3.48% |
| requested / free_shells | 1.9762 | 2.0446 | +3.46% |
| effective / b10_to_shells | 1.9307 | 1.9962 | +3.40% |
| effective / free_shells | 1.9105 | 1.9761 | +3.43% |

This sequential OFF/ON image difference cannot be assigned uniquely to direct CHESS water loss: there is no within-row repeat or time-matched second OFF PPR, and ghosts contaminate the OFF high-b water ROI. T6 alone supports water retention at b10; it does not establish ADC equivalence under CHESS. Keep the primary phantom ADC benchmark CHESS OFF for comparability with T9. For the rat pilot, rectangular CHESS ON is the tested candidate if a same-coil in-vivo ON/OFF check confirms water retention and improved fat ghosts; use the same chosen CHESS state for every row of the diffusion table. No oil ADC is inferred from suppressed-oil measurements or ghost-contaminated core signals.

The raw navigator provides a useful independent diagnostic: restrict readout projections to water-only wings outside both the physical inner tube and chemically shifted oil footprint, then average echoes 2–8. Center ON/OFF water retention is 99.27% at b10 and 97.47% at b1000, versus 97.43% and 86.19% in images. This supports image reconstruction/ghost contamination as a substantial contributor to the apparent high-b ON/OFF difference. It does not prove all remaining differences are artifactual.

| Water-wing navigator fit | OFF ADC ×10⁻³ mm²/s | Rect ADC ×10⁻³ mm²/s | ON change |
|---|---:|---:|---:|
| requested / b10_to_shells | 2.1711 | 2.1644 | -0.31% |
| requested / free_shells | 2.0895 | 2.0889 | -0.03% |
| effective / b10_to_shells | 2.0365 | 2.0303 | -0.30% |
| effective / free_shells | 2.0187 | 2.0182 | -0.03% |

#### b0 anomaly and settling

Center total raw navigator L2 echo 1 is 2.70% weaker OFF and 1.46% weaker ON relative to the b0/b10 ratio in echoes 2–8. This mixes oil and water. The water-only projection wings show only 0.11% and 0.57% corresponding deficits. The b0 image water is 1.75% OFF and 2.31% ON below the water-only raw-echo ratio. The image-reference issue remains, but the older whole-water raw echo-1 deficit is not reproduced at its former 4–5% magnitude. No independent b0 repeat isolates a pure b0 pathway effect from history.

Reference sensitivity: anchoring the same +z shell fit to b0 rather than b10 changes the effective-b image ADC by -2.49% OFF and -3.86% ON. This is a diagnostic sensitivity calculation, not the primary ADC estimator.

| Setup | Center imaging echo1 b0/b10, shot 1/2/3/4 | Median echoes2–8 b0/b10, same shots |
|---|---|---|
| off | 0.960, 1.052, 0.985, 0.951 | 1.016, 1.008, 1.020, 1.005 |
| rect | 0.870, 1.069, 1.015, 0.891 | 1.035, 1.047, 1.023, 1.045 |

Matched-ky imaging-line norms compare the same sampling positions between b0 and b10. Their echo1 deficits do not disappear monotonically after the first imaging shot (notably in CHESS ON), so they do not support a simple one-shot settling correction. The volume navigator occurs first; four imaging excitations follow at different ky. These data cannot prove steady state at every row, or distinguish every coherent pathway from state history. Preserve b10 as the reference and consider a repeated b10/b0/b10 diagnostic only if time permits.

### Reproducibility and limits

Run `python docs/data/oct18_chess.py`. Full per-volume/per-slice image metrics, raw echo ratios, fit diagnostics and all three-slice results are in the matching CSV/JSON. The code writes only derived analysis/figures. It does not alter raw scans, frozen sequences or the existing reconstruction implementation.

Figures: `oct18_chess_screen.png`, `oct18_chess_adc_b0.png`, and `oct18_chess_t10_images.png`. Magnitude images use the validated shared loader and fixed phantom geometry. Absolute magnitudes must not be compared across PE128 T6 and PE64 T10 without accounting for FFT scaling.


![CHESS screen](figures/physical_scanner_2026-10-18/oct18_chess_screen.png)

![CHESS ADC and b0 diagnostics](figures/physical_scanner_2026-10-18/oct18_chess_adc_b0.png)

![T10 images](figures/physical_scanner_2026-10-18/oct18_chess_t10_images.png)

## T7: navigator acquisition and explicit correction

Purpose: reproduce the previous mode2 abort challenge, verify complete physical raw volumes and image geometry, then evaluate correction on/off consistently. All automatic/primary comparisons use volume and shot correction OFF.

Binary MRD dimensions independently confirm nav0 = 128 raw views / segment 16, nav1 = 144 / 16, and nav2 = 153 / 17. Both centered nav2 repeats and all six wide low/high-b slice-volumes contain every expected nonzero raw echo. Mode2 splits as a leading 17-view volume train plus eight 17-view imaging blocks; each imaging block contributes 16 PE lines and one shot navigator. The reconstruction has 128 imaging rows, assigns each PE row 0–127 exactly once, and retains the final shot and both outer PE edges. All cases reconstruct 128×128 at 35×35 mm (0.27344 mm pixels); wide slices are −2.8,0,+2.8 mm.

**Operational result: PASS for stored raw completeness, split contract and geometry.** This establishes successful physical acquisition where v1.83 aborted. MRD lacks measured per-echo PE labels and console playback/status evidence; nonzero raw lines plus the intended PE map cannot independently certify analog gradient playback or clear active-matrix/channel warnings. Motion-correction effectiveness remains untested in this stationary phantom.

| Centered b10 mode (correction off) | Water mean | Corner SNR | Repeat SNR | Mean ghost/water | Excess RMS ghost/water |
|---|---:|---:|---:|---:|---:|
| nav0 | 1.15 | 142.1 | 50.4 | 2.86% | 3.44% |
| nav1 | 1.16 | 105.2 | 43.4 | 4.84% | 5.47% |
| nav2 | 1.14 | 97.0 | 37.0 | 5.47% | 6.13% |

Each centered mode has two sequential repeats. Corner SNR includes any background artifacts; repeat SNR includes drift/misalignment and is only a two-repeat estimate. The fixed water annulus excludes walls and the shifted oil crescent.

| Centered b10 dataset | Explicit correction | Water change vs same raw OFF | Mean ghost/water | Excess RMS ghost/water | Repeat SNR | Shot masks (1=applied) |
|---|---|---:|---:|---:|---:|---|
| nav1 | off | +0.00% | 4.84% | 5.47% | 43.4 | n/a,n/a |
| nav1 | volume_deramp_amp | -0.21% | 4.75% | 5.32% | 43.3 | n/a,n/a |
| nav1 | volume_deramp_phase | -0.52% | 6.46% | 7.48% | 44.4 | n/a,n/a |
| nav1 | volume_flatten_phase | +0.51% | 6.72% | 7.86% | 40.9 | n/a,n/a |
| nav2 | off | +0.00% | 5.47% | 6.13% | 37.0 | 00000000,00000000 |
| nav2 | volume_deramp_amp | -0.20% | 5.40% | 6.12% | 37.7 | 00000000,00000000 |
| nav2 | volume_deramp_phase | -0.44% | 6.81% | 8.07% | 34.2 | 00000000,00000000 |
| nav2 | volume_flatten_phase | +0.54% | 7.24% | 8.63% | 32.2 | 00000000,00000000 |
| nav2 | shot_constant | -0.54% | 6.34% | 7.04% | 32.3 | 11111111,11111111 |
| nav2 | shot_linear | -0.54% | 6.42% | 7.16% | 31.9 | 11111111,11111111 |
| nav2 | combined_deramp_shot | -0.91% | 7.59% | 8.95% | 29.9 | 11111111,11111111 |

Centered acquisitions preserve water signal to about 2%, but nav0 has the lowest ghost ratio in this acquisition order. Volume phase correction increases centered ghosting (nav1 mean 4.84→6.46%; nav2 5.47→6.81%); shot constant+linear also increases nav2 ghosting 5.47→6.42%. Amplitude-only deramp makes little difference. These data support keeping corrections OFF for the primary analysis.

| Wide nav2 row | Slice (mm) | OFF water | Volume phase water | OFF mean ghost/water | Volume phase ghost/water | Shot linear ghost/water |
|---|---:|---:|---:|---:|---:|---:|
| b10 | -2.8 | 1.050 | 1.116 | 19.00% | 6.14% | 19.97% |
| b10 | +0 | 1.147 | 1.141 | 3.61% | 5.42% | 4.87% |
| b10 | +2.8 | 1.061 | 1.125 | 19.10% | 6.31% | 18.99% |
| b1000 | -2.8 | 0.123 | 0.133 | 27.78% | 16.45% | 29.10% |
| b1000 | +0 | 0.140 | 0.134 | 16.26% | 14.96% | 16.69% |
| b1000 | +2.8 | 0.146 | 0.140 | 25.57% | 14.11% | 27.06% |

The wide challenge shows a separate phase problem: b10 offcenter ghosts are about 19% while the center is 3.61%. Explicit volume phase correction reduces the offcenter b10 ghosts to 6.14–6.31% and raises their water signal about6%; it worsens the centered b10 ghost ratio to 5.42%. At b1000, the oil stays bright while water attenuates, so ghost/water ratios increase partly because the denominator falls. Volume phase correction helps those ratios but does not validate ADC or correct a hardware phase law. Shot correction gives no consistent image-quality benefit.

All 64 mode2 imaging shots pass the constant+linear eligibility criteria (16 centered,48 wide): no rejected shots, minimum projection SNR 34.25, minimum coherence 0.99568; masks are 11111111 for every slice-volume. Maximum fitted relative constant is 10.37° and maximum absolute slope 0.00198 rad/readout voxel. High navigator SNR at b1000 can be supported by the oil signal and does not establish water-specific accuracy.


Algorithms: volume correction uses the leading volume train’s L2 envelope normalized to echo 1, interpolates a smooth target over |ky| for deramp, applies Wiener regularization eps 0.01, and optionally conjugates the per-echo DC-sum phase. Flatten fully divides the envelope and is a noise-amplifying diagnostic. Per-shot correction fits each appended navigator’s 1D readout projection to the strongest-SNR shot using a 15% peak mask; constant-only uses a weighted circular phase, and constant+linear uses weighted unwrapped least squares. It applies only with navigator SNR ≥ 3, coherence ≥ 0.65 and ≥ 8 retained pixels. Rejected shots remain unchanged. Complete per-shot estimates and rejection reasons are in oct18_navigators.json. All explicit settings reproduce the public run_recon entry point to the numerical precision recorded there.

Recommendation: mode2 is operationally available for a controlled pilot, but retain nav1 with correction OFF as the conservative primary protocol until moving-subject validation supports a navigator correction setting. Differences among nav0/1/2 acquisitions can include the extra navigator excitation and acquisition order. A stationary image-quality comparison does not establish a motion benefit.

![Navigator off/on comparison](figures/physical_scanner_2026-10-18/oct18_navigators_off_on.png)

![Wide navigator challenge](figures/physical_scanner_2026-10-18/oct18_navigators_wide.png)

![Navigator diagnostics](figures/physical_scanner_2026-10-18/oct18_navigators_diagnostics.png)

## T8 — per-row timing and dummy cycles

Purpose: verify independent zero-entry inheritance for Δ and δ, compare repeated equivalent rows and single-condition controls, and resolve the timing budget.

|Row|Requested b|Modeled effective b|Δ / δ (ms)|Water / b10|Fit residual|
|---:|---:|---:|---:|---:|---:|
|1|10|14.39|30 / 4|0.9949|-0.60%|
|2|10|14.39|30 / 4|1.0051|+0.42%|
|3|100|104.08|30 / 4|0.8413|+0.18%|
|4|100|104.08|30 / 4|0.8377|-0.25%|
|5|300|303.42|35 / 4|0.5773|+1.56%|
|6|600|634.40|35 / 5|0.2854|-4.01%|
|7|1000|1024.59|35 / 5|0.1441|+4.03%|

The exact embedded packet maps to the intended timing on all seven rows, with no timer overrun or ignored-gradient hazards. The inherited/explicit b10 pair changes by +1.02%; the equivalent b100 pair by -0.43%. Their repeat-difference SNRs are 40.5 and 48.2. These pairs support independent inheritance and show the scale of adjacent-row variation; they do not independently calibrate gradient timing.

A descriptive common-ADC signal fit gives 1.9577 × 10⁻³ mm²/s and 2.25% relative residual RMS with effective b; using requested b gives 2.0076 × 10⁻³ mm²/s and 3.43% RMS. These scalars are fitted from the same packet; use the independent T9 analysis for ADC inference. Source-event lobe onset intervals are 30.034/35.034 ms; modeled TE=49.049 ms and ESP=11.014 ms. These small event-interpreter residuals are within the existing timing-audit tolerances and must not be presented as measured hardware timing.

- test8_TE_control_b100_x30_d4_stock: packet/control +0.41%; control repeat -0.32%. Timing matched (30/4 ms). Modeled effective-b-only expected ratio 1.0000; after this descriptive adjustment the packet differs by +0.41%.
- test8_TE_control_b300_y35_d4_stock: packet/control +0.96%; control repeat +0.11%. Control Δ=30 ms; packet Δ=35 ms. This comparison cannot validate equivalence of the two timing kernels. Modeled effective-b-only expected ratio 0.9999; after this descriptive adjustment the packet differs by +0.98%.
- test8_TE_control_b600_z35_d5_stock: packet/control -3.63%; control repeat -0.09%. Control Δ=30 ms; packet Δ=35 ms. This comparison cannot validate equivalence of the two timing kernels. Modeled effective-b-only expected ratio 1.0053; after this descriptive adjustment the packet differs by -4.13%.

The complete source mapping contains 39 excitation/echo trains: row counts {'0': 9, '1': 5, '2': 5, '3': 5, '4': 5, '5': 5, '6': 5}. Every train retains the correct mixed-row timing; the dummy counter progresses 0,1,2,3,4 and remains 4 thereafter. Four startup dummy TRs are paid once per PPR. For nav1, one-average ETL16, the source-flow duration is `TR × [Nvol × (PE/16 + 1) + 4]`, with all slices in the batch sharing each TR. T8 packet is 78 s; each two-volume control is 28 s, so T8 totals 162 s (2:42). T9 is `(60×5+4)×2 = 608 s` (10:08), not 18 min. Acquired dimensions and source control flow support this; the next scan starts 99.37 s after the packet starts, ruling out 126 s per-row-dummy execution. Inter-scan clock gaps include handling and are not acquisition stop times.

The acquisition export says `nominal-fallback`. Effective b above was recomputed using the local source and exact embedded protocol (`event-model-primary-pathway`); source SHA256 `4e101368f8d0c1297c01d2ee74f4a78c74d09633bbe21d37bc6656cea1ae73db`. This is modeled timing and a primary-pathway b matrix, not a physically measured waveform or gradient calibration.

The per-volume navigator is the first acquired excitation of each row. Its echo-1 changes across equivalent rows are -0.47%, +0.31%. It combines water/oil and differs from the image ROI weighting. No identical-PE later-shot acquisition is available to separate first-shot transients within a row; the four different imaging PE shots cannot provide that comparison directly.

Pass: per-row source-model inheritance, complete packet acquisition and once-per-PPR dummy accounting. Limited validation: only b100 has a timing-matched single-condition control; b300/b600 control Δ mismatches prevent a definitive mixed-kernel attenuation equivalence claim.

![T8 timing and attenuation](figures/physical_scanner_2026-10-18/T8_timing_attenuation.png)

## T9 — directional ADC (central slice primary)

Purpose: test four diffusion shells, 14 signed directions, polarity, diagonal consistency and distributed b10 stability in water. All 60 rows and three slices are available. Water ROI excludes tube walls, oil footprint and chemical-shift crescent; navigator corrections are off.

| Direction | Requested ADC | Effective ADC | Effective high-shell free intercept ADC |
|---|---:|---:|---:|
| (1, 0, 0) | 1.9085 | 1.9158 (1.8841–1.9445) | 1.9064 |
| (-1, 0, 0) | 1.8208 | 1.8278 (1.7667–1.8895) | 1.7832 |
| (0, 1, 0) | 1.8602 | 1.8674 (1.8337–1.9008) | 1.8470 |
| (0, -1, 0) | 1.8414 | 1.8485 (1.8081–1.8865) | 1.8118 |
| (0, 0, 1) | 1.9726 | 1.8934 (1.8498–1.9355) | 1.8557 |
| (0, 0, -1) | 1.7692 | 1.8609 (1.8083–1.9100) | 1.8083 |
| (1, 1, 1) | 1.9434 | 1.9034 (1.8715–1.9358) | 1.8833 |
| (-1, -1, -1) | 1.7574 | 1.8146 (1.7613–1.8658) | 1.7735 |
| (1, 1, -1) | 1.7907 | 1.8490 (1.8117–1.8909) | 1.8258 |
| (-1, -1, 1) | 1.8464 | 1.8082 (1.7529–1.8668) | 1.7514 |
| (1, -1, 1) | 1.9404 | 1.9004 (1.8616–1.9326) | 1.8888 |
| (-1, 1, -1) | 1.7692 | 1.8269 (1.7826–1.8756) | 1.8051 |
| (-1, 1, 1) | 1.8783 | 1.8395 (1.7943–1.8853) | 1.8234 |
| (1, -1, -1) | 1.8014 | 1.8602 (1.8178–1.9006) | 1.8446 |

| Polarity pair | Requested signed ADC difference (%) | Effective signed difference (%) |
|---|---:|---:|
| (1, 0, 0) / (-1, 0, 0) | 4.70 | 4.70 (2.83–6.71) |
| (0, 1, 0) / (0, -1, 0) | 1.02 | 1.02 (-0.14–2.49) |
| (0, 0, 1) / (0, 0, -1) | 10.88 | 1.73 (0.28–3.16) |
| (1, 1, 1) / (-1, -1, -1) | 10.06 | 4.78 (2.99–6.56) |
| (1, 1, -1) / (-1, -1, 1) | -3.06 | 2.23 (0.73–3.42) |
| (1, -1, 1) / (-1, 1, -1) | 9.23 | 3.95 (1.92–5.69) |
| (-1, 1, 1) / (1, -1, -1) | 4.18 | -1.12 (-2.33–0.20) |

ADC values are in 10^-3 mm²/s. Main fits use weighted signal-domain monoexponentials, free amplitude and all four shared b10+x observations. Weights use an assumed heteroscedastic acquisition-error model: variance = (b10 temporal CV × signal)² + background noise variance / number of independent 2.2 mm blocks. The four b10 references include drift; extrapolating their fractional amplitude instability to every shell is an assumption, not measured repeat variance at each shell. Confidence intervals come separately from a paired spatial block bootstrap (400 draws). The same blocks and references are reused in every direction and matched closing comparison, preserving spatial correlation and shared-reference covariance. Intervals describe spatial sensitivity of this one acquisition conditional on fixed weights, not independent scan repeatability, weight/model uncertainty or absolute calibration.

Mean signed-direction ADC: requested 1.8500, effective 1.8583; effective 95% spatial interval 1.8164–1.8981. Effective z vs mean x/y difference 0.66% (0.02 to 1.34%); requested-b contrast 0.71%.

Weighting sensitivity is material: inverse spatial-block-variance weights give effective ADC 1.9043. Those weights include static water-profile heterogeneity rather than pure acquisition noise. Consequently quote the phantom ADC as approximately 1.8583–1.9043 across plausible weighting choices; subpercent absolute accuracy is unsupported. Larger 4.4 mm blocks give a primary mean-ADC interval 1.8045–1.9125.

The z-axis conclusion depends on weighting: +0.66% under acquisition-derived weights versus +2.00% under spatial-variance weights. Thus today's data do not support transferring a fixed empirical z correction to tissue. The primary effective-b signed z contrast is 1.73% versus 10.88% requested; the modeled imaging/crusher cross term explains most, while residual x and diagonal signed differences remain. Use the full modeled b matrix and validate it; do not subtract a global empirical z scale.

Effective b is recomputed from embedded headers and local PPL, source `event-model-primary-pathway`. It includes imaging/crusher cross terms at the representative central-k-space echo. It is a primary-pathway instantaneous-RF source model, not measured gradient calibration or every FSE pathway. No nominal fallback is accepted.

Nominal b1000 maps to effective b 1043.69 (+z) versus 957.48 (−z), compared with 1000.59 for x/y. These cross terms explain most of the large signed z contrast. Residual sign effects and shell curvature still need confirmation: effective-model per-direction signal residuals span -5.2% to 5.3% across nonreference rows. Shared-reference drift, stimulated/mixed pathways, eddy currents and actual gradient calibration cannot be distinguished by this scan alone.

Effective-fit nonreference residual RMS is 2.32%; b1000 residual RMS is 2.86%, with maximum magnitude 5.31%. The high-shell free-intercept mean is 1.8292; interpolated-reference sensitivity mean is 1.8309. These shifts are method sensitivity and residual curvature, not independent confirmation of absolute ADC accuracy.

Central b10 last/opening change: 1.42%. Distributed references do not breach the 5% signal drift screen. Linear interpolation is reported only as sensitivity, with a free fitted amplitude, since four references do not prove a linear drift law. Shared b10+x is suitable for an approximately isotropic water comparison when its nonzero effective b is modeled. It is not a direction-matched b0 for anisotropic tissue; treating it as zero or ignoring its direction can bias tissue directional ADC.

Conditional pure-water temperature inferred from effective mean ADC is 16.85 °C (spatial interval 16.02–17.62 °C). This is INFERRED, not a recorded or independently measured phantom temperature. Gradient/pathway calibration error and temperature remain confounded. Relation: D=1.635×10^-8(T/215.05−1)^2.063 m²/s, T in K; [Holz, Heil and Sacco, 2000](https://pubs.rsc.org/doi/b005319h), also reproduced in the [NIST diffusion calibration service report, section 4.5.5](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.250-100.pdf).

The weighting-choice temperature range is 16.85–17.74 °C. This interval is a method sensitivity, not a thermometer confidence interval.

Row-change limitation: nav1 supplies one unencoded train before imaging, but no later identical unencoded shot. First/later imaging-shot energies have different centric PE weights and cannot prove settling. All 56 nonreference rows occur once. Four startup dummies are paid once per PPR; absence of row dummies is not proof of a row-change artifact. A settled repeated high-b control is still needed for a causal transient test.

Off-center slices are reported separately because of severe phase/ghost contamination; pooling them with the center would manufacture slice-dependent ADC. Differences in this water phantom are calibration/artifact candidates, never tissue anisotropy.

Matched closing stock ADC (T9 rows 1,20,25,26 versus T13 rows 1–4): effective ADC 1.8357 → 1.8383; change 0.14% (paired spatial interval -0.51 to 0.81%). This sparse comparison mixes different within-T9 times; interpret acquisition drift separately from between-RF differences.

Pass/fail: complete directional acquisition passes; absolute ADC accuracy against measured sample temperature remains unverified. Residual directional and polarity effects and corrupted outer slices require qualification before quantitative multislice use. Use the centered geometry for the pilot baseline; record sample temperature and repeat settled reference/high-b rows before claiming calibration accuracy.

Figures: [directional fits](figures/physical_scanner_2026-10-18/adc_directional.png), [images and fixed water ROI](figures/physical_scanner_2026-10-18/adc_images.png). Complete metrics, residuals, model provenance and raw-shot diagnostics are in `oct18_adc.json` and CSV companions.


![Directional ADC fits](figures/physical_scanner_2026-10-18/adc_directional.png)

![Directional ADC image quality](figures/physical_scanner_2026-10-18/adc_images.png)

## T11/T12: stress limits


**Purpose.** Change one factor at a time from the three-slice wide control, then combine demanding settings. Every stress PPR contains one b10+x and one b1000+z volume; these are different acquisitions, not repeat measurements. Ratios below use the central physical slice at z=0. Outer narrow/combined slices move relative to control and their signal ratios cannot isolate a single factor.

| Setting | Center water b10 / control | Center water b1000 / control | Center ghost b10 / b1000 | Max outer ghost b10 / b1000 |
|---|---:|---:|---:|---:|
| Control | 1.000 | 1.000 | 5.7% / 20.4% | 26.8% / 37.7% |
| ETL32 | 0.908 | 1.060 | 6.2% / 39.1% | 55.2% / 63.4% |
| TE60 | 0.962 | 0.975 | 6.4% / 12.0% | 29.9% / 32.7% |
| TR1000 | 0.519 | 0.562 | 5.0% / 22.5% | 27.4% / 49.6% |
| Thin 0.8 / wide | 0.801 | 0.765 | 5.4% / 33.6% | 27.2% / 38.6% |
| 1.0 / gap 0.2 | 0.729 | 0.756 | 8.0% / 24.2% | 17.1% / 43.0% |
| Combined | 0.193 | 0.247 | 8.9% / 55.8% | 27.2% / 47.0% |

**Raw completeness: PASS.** All seven PPRs have exactly two volumes × three slices × 128 readout samples; each contains all 128 imaging PE lines plus the complete navigator train (144 raw views for ETL16, 160 for ETL32). All raw values are finite, no raw line is identically zero, and no missing-line/early-abort evidence appears. Acquisition completeness is distinct from image-quality qualification.

**TE60: expected-loss behavior; no additional implementation failure demonstrated.** Central low-b retention is 96.2% versus TE43. The conditional two-point expression −17/ln(S60/S43) gives 441 ms, but this is an apparent sequence-dependent attenuation scale, not a measured intrinsic water T2. Outer ghosts remain substantial, similar to control. No relaxation constant was measured independently.

**TR1000: recovery-limited and poor for the pilot.** Central b10 retention is 51.9%. This is consistent with incomplete longitudinal recovery at shorter TR; unknown T1, stimulated-echo history and single low-b measurements prohibit a unique T1 interpretation. Similar high-b retention supports a broad signal penalty rather than missing PE lines. Retain TR2000 until in-vivo recovery/SNR is measured.

**Thin-only: center signal scales with thickness.** At 0.8 mm and the same 2.8-mm pitch (a 2.0-mm gap), center b10 retention is 80.1%: thickness-normalized retention 1.001. This agrees closely with the expected 20% voxel-volume penalty. The historical filename says gap02, but this is a wide stack. Outer phases/ghosts remain unsuitable for unconditional approval; thinning increases slice-select frequency offset at fixed physical z.

**ETL32: complete acquisition, FAIL as a drop-in wide-stack quality setting.** It reduces central signal modestly but increases maximum outer ghosts to roughly half of water signal. A small global phase-ramp/alternation fit over a long train does not certify it: large first-16-echo fit residuals and image ghosts expose non-constant phase history. Use ETL16 as the stress-control fallback and assess ETL32 only after solving off-center quality. The integrated animal pilot recommendation below separately compares ETL8 and ETL16. The b10 echo envelope is not an intrinsic T2 measurement.

**Narrow 0.2-mm gap: cross-talk penalty confirmed.** Center loss is similar to T5, including at b1000. This is a coverage/SNR tradeoff, not evidence for an implementation abort. It fails a ≤5% cross-talk-loss criterion; use wide spacing or independently acquired passes for coverage.

**Combined: complete acquisition, FAIL for routine use.** The actual settings are 0.8-mm slices at centers [−0.8,0,+0.8] (zero nominal gap), ETL32, TE60 and TR1300. This was not a TR1000 test. Center signal falls to the fraction shown above and outer ghosts remain pronounced. The b1000 center corner-noise SNR is only about 7; its 55.8% ghost ratio reflects artifact plus the small water denominator and should not be read as a pure ghost amplitude increase. Thickness, short-TR recovery, longer TE and interslice saturation all plausibly contribute; no factor-matched combination controls permit a quantitative decomposition. Do not interpret the surviving low signal as validation of the combined setting.

**Operational recommendation.** The stress-control baseline is ETL16/TE43/TR2000, 1.0-mm thickness and 2.8-mm pitch; its off-center slices still require phase and ghost qualification. See the integrated recommendation for the centered animal pilot. TE60 and thin slices have understandable center penalties, but their off-center quality still needs review. Neither ETL32, touching slices nor TR1000 has earned routine in-vivo use from this phantom session.

Ghost values are the noise-floor-corrected RMS metric, sqrt(max(mean(ghost²)−mean(noise²),0))/mean(water), using fixed geometry. Large off-center residuals mean the phase pass/fail scalar alone is inadequate; all raw per-volume/slice phase fits (first 16 echoes, small-ramp alias) are retained in the CSV/JSON. No stress repeat was acquired, so small percentage differences have no matched-repeat confidence intervals.

![Stress metrics](figures/physical_scanner_2026-10-18/stress_oct18.png)

![b10 stress images](figures/physical_scanner_2026-10-18/stress_images_oct18.png)

Reproduce with `python docs/data/oct18_crosstalk_stress.py`. Source measurements are in `oct18_crosstalk_stress.json` and `oct18_crosstalk_stress.csv`.

## Test 13: same-RF opening/closing drift

Purpose: separate within-session change from the RF comparison by comparing each closing E16 reference only with its own E16 opening RF reference. Settings, gain, matrix, centered geometry and b10 direction match.

| RF | Elapsed opening to closing | Opening / closing water mean | Drift | Repeat-specific drift | Conditional spatial 95% interval | Plan >5% flag |
|---|---:|---:|---:|---:|---:|---|
| stock | 64.71 min | 1.1191 / 1.1661 | +4.20% | +4.70% / +3.71% | +3.62% to +4.79% | below threshold |
| newrf | 64.22 min | 1.1292 / 1.1861 | +5.03% | +4.66% / +5.41% | +4.56% to +5.57% | flag |

Stock remains below the 5% signal-drift flag; newrf is at the decision boundary and the mean exceeds 5%. The two repeat-specific ratios and conditional interval must be retained: a boundary crossing is a comparability flag, not proof of instrument failure. Opening/closing scans share no measured temperature, centre-frequency or linewidth record, so warming, spectral/field changes and RF stability cannot be distinguished. The same gain settings rule out a documented gain adjustment, not all scanner drift. Closing stock/newrf differences also combine RF with acquisition time and cannot be called drift.

![Matched opening and closing magnitude images](figures/physical_scanner_2026-10-18/rf_opening_closing_images.png)

ADC closing comparison is handled with the T9 directional analysis: compare stock closing with stock T9 using matching geometry and direction rows. No opening newrf ADC exists; newrf closing versus stock T9 confounds RF source with time and is not an ADC drift test.

Uncertainty and SNR caveats: water mask has 3265 pixels. Spatial intervals resample 8×8 blocks, jointly across both images and repeats, with 3000 deterministic samples; they express conditional spatial uncertainty and omit calibration/session variability. Difference noise includes any repeat-dependent structure. Rayleigh estimates assume background noise but observed ghosts contaminate some regions; corner and mask estimates are retained in JSON/CSV for sensitivity checks. The useful-signal threshold and same-direction repeats dominate the RF decision. Raw data and existing reconstructions were untouched.

## Integrated recommendation for Monday's pilot and Tuesday's session

The most useful next step is to establish whether a clean centered-slice acquisition survives the change to the animal and surface coil. The tested 1.8-mm gap kept measured interslice signal loss below 5%; it did not resolve the phase problem. Changing phase coefficients, shortening TR and increasing ETL at the same time would obscure that distinction. No scientifically defensible global replacement phase law can be extracted from today's on/off measurements.

| Setting | Monday 19 October pilot | Tuesday 20 October, conditional on the pilot |
|---|---|---|
| RF | Stock v1.84; recalibrate excitation and refocusing for the actual coil/load | Same calibrated stock route; save physical calibration and gain records |
| First-180 phase | Centered slice: phase_on=1, bias12/slope-210, manual phcor0=0, v183_phmode=0 | Retain the tested centered setting; each nonzero offset must independently pass before use. Do not restore gated mode1/+540 |
| Slice geometry | One centered 1.0-mm slice; no interslice cross-talk | One centered slice is the currently supported FSE starting point. If outer positions pass new tests, use 1.0-mm slices at >=2.8-mm pitch (>=1.8-mm gap). This leaves coverage gaps |
| ETL | 8 for the primary anatomy/quantitative development comparison; short matched ETL16 test for speed | 8 unless ETL16 passes the animal's SNR, blur and ghost comparison. Avoid ETL32 |
| TE / ESP / TR | 43 / 11 / 2000 ms for the unchanged Delta30/delta4, bandwidth and sample count | Same; do not shorten TR because phantom acquisition completed at 1000 ms |
| Matrix / FOV | 128 read x128 PE, 35 mm FOV, 40 kHz; a 64-PE diagnostic is useful for quick controls | 128x128 starting matrix; smaller FOV or other matrix needs its own geometry/timing verification |
| Navigator acquisition | Mode1; retain all complex navigators | Mode1 primary. Mode2 is available for a short controlled motion/correction comparison |
| Reconstruction | Navigator corrections OFF for the baseline; explicitly labeled corrected copies for pilot comparisons | Freeze the selected reconstruction after reviewing images and raw navigator quality. Phantom correction benefit is position/species dependent |
| CHESS | Rectangle710 microseconds, multiplier256 as a seed; measure actual oil/fat offset instead of assuming -1400 Hz. Prefer ON for the rat only after a matched retention/suppression/ghost check | Keep the same qualified CHESS setting across every reference and diffusion row. Gaussian7ms/mul51 is not the selected setup |
| Diffusion timing | Delta30 ms / delta4 ms, unchanged through the diagnostic table | Same timing across directions/shells for the initial comparison; heterogeneous timing is supported but offers no reason to add another contrast variable here |
| Diffusion rows | 16-row diagnostic: four b10+x references, +/-x/y/z at b300 and b1000 | 32-row candidate: four b10+x references, fourteen signed directions at b300 and b1000 |
| Dummy cycles / averages | Four startup dummy TRs once per PPR; one average | Same; whole-table repetitions are optional only after quality is demonstrated |

**Why ETL8 here when most of today's qualification used ETL16?** The current centered stock water signal is about 6% higher at ETL8, and the October12 in-vivo work favored ETL8 for anatomy and phase-encode blur. Today's low-b RF screen alone does not establish high-b ETL8/ETL16 equivalence. ETL16 is the faster candidate and may be the better practical choice if the pilot shows adequate effective resolution and SNR; it is not a failed setting. The stress section's ETL16 fallback means returning from ETL32 to the qualification control, while this integrated recommendation adds the prior in-vivo evidence and explicitly tests ETL8 first.

**CHESS interpretation.** Rectangle passes the phantom low-b suppression/retention gate. The T10 image ADC changes by about 3.4% ON/OFF, whereas the water-dominant navigator analysis is much more stable. This points to reconstruction/species leakage as a confound and does not prove zero tissue effect. Keep CHESS OFF for continuity of the water benchmark and use a short ON/OFF animal comparison to select the rat setting. Given the October12 persistent scalp-fat contamination, qualified rectangular CHESS ON is the preferred rat candidate. If ON sacrifices useful brain signal or leaves contaminating fat ghosts, that setting has not passed simply because it passed in the phantom. The literature basis for selective presaturation is the original [CHESS report](https://pubmed.ncbi.nlm.nih.gov/4001160/); the amplitude/carrier choices here come from this scanner's measurements, not universal pulse values.

### Pilot order and concrete acquisition time

1. Record coil and subject loading, scout/localize the target at the centered slice, shim, measure water linewidth and resonance, measure the actual fat offset, and perform the usual RF calibration. Save those results. Record scanner/sample or subject temperature as available; do not substitute inferred phantom temperature for a measurement. Keep animal preparation and physiology under the laboratory's established protocol.
2. Acquire two centered b10 volumes with stock RF/ETL8, then the same two with ETL16, with CHESS OFF. Source-flow times are **1:16 and 0:44**, respectively. Inspect both repeat images, water/tissue SNR, phase-encode blur, ghosts and first8/full-train phase. This is a comparison of the acquired coil/subject, not a transfer of the phantom B1 map.
3. At the selected ETL, acquire two centered b10 volumes with rectangular CHESS ON using the measured carrier. At ETL8 this adds **1:16**. Compare like tissue/depth ROIs with the immediately preceding OFF scans. Use the phantom's >=60% fat reduction / <=5% useful-water loss as a starting screening rule, while also inspecting scalp leakage and brain signal; apparent anatomy differences and motion must be considered. Save the exact chosen multiplier, carrier and decision.
4. Run the 16-row axis/polarity diagnostic at the selected, fixed settings. At ETL8/PE128/TR2s it takes **9:12**; ETL16/PE128 takes **4:56**. Four distributed b10+x references diagnose drift. Keep opposite polarities adjacent, reverse their order at the second shell, and interleave shell/axis blocks through time. Calculate effective b from the exact PPR before interpreting polarity differences.
5. Add a targeted repeat if the z pair, first imaging echo or row history remains questionable. A useful **8-row PE64/ETL16/TR2s** diagnostic is b10+x twice, b1000+z twice, b1000-z twice, b10+x twice: **1:28**. It preserves identical-condition pairs after changes, which today's T9 lacks. This PE64 module is a separate lower-resolution control; compare its own matching rows. Repeat a problematic pair in reverse order if necessary; no need for a new RF search.
6. If multislice coverage is necessary, use short low/high-b checks at **each exact intended offset** before a full table. Require acceptable water/tissue phase, residuals and images in addition to complete acquisition. A nav2 two-row/three-slice ETL16 PE128/TR2s check has a source-flow time of **0:44** if the slice batch fits in that TR. Treat the wide phantom result as a warning, not a reason to skip this test. A scalar phase fit can pass while images still fail.

The baseline modules 2-4 total **12:28** of source-flow acquisition at ETL8 for the ON screen and main table, or **7:40** if ETL16 is chosen for both. Including the conditional 8-row control in step5 brings these to **13:56** or **9:08**, respectively. Additional repetitions, navigator/offset tests, loading, initialization, scout, shim, spectrum, calibration and image review are extra. These are acquisition ledgers, not promises for elapsed session time. Calibration/manual time cannot be estimated from today's missing logs. None includes the routine EPI comparison; its actual saved protocol determines its time.

The proposed pilot order in the [16-row planning table](data/oct18_recommended_pilot16_rows.csv) is b10; (b300+x,-x, b1000-x,+x); b10; the corresponding z block; b10; the corresponding y block; b10. It has six signed axis directions but only three unique orientations. **It is an axis/polarity/ADC diagnostic, not a full diffusion-tensor design**; its tensor design has rank3.

### Tuesday: criteria for using the full FSE candidate

Use the laboratory EPI acquisition for essential coverage if FSE's outer-slice image quality or motion behavior remains unresolved. The October12 data support EPI as a practical image-quality reference; they also identified direction/b-table metadata discrepancies, so verify actual direction mapping before treating EPI as quantitative directional ground truth. This report does not certify either sequence's absolute ADC calibration.

For an FSE location and reconstruction that pass Monday's checks, the [32-row planning table](data/oct18_recommended_conditional_tuesday32_rows.csv) contains four b10 references plus +/-x, +/-y, +/-z and the eight signed body diagonals at each of b300/b1000. It has **fourteen signed vectors but seven unique orientations**, not fourteen independent orientations. The ideal tensor design has rank6; this is a compact candidate with limited angular precision, not a high-angular-resolution protocol. Integer direction weights are +/-1000 for an axis and +/-577 per nonzero component for a body diagonal; normalized vectors are also supplied. Every proposed row meets the source's direction-norm range. The tables are planning artifacts, not console-ready PPRs or evidence that a changed protocol has been fully validated.

| Candidate, PE128/nav1/TR2000, four startup dummies once | ETL8 | ETL16 |
|---|---:|---:|
| Pilot16, one table pass | 9:12 | 4:56 |
| Tuesday32, one table pass | 18:16 | 9:44 |
| Tuesday32, two table passes in one PPR (64 volumes) | 36:24 | 19:20 |

Formula: time = [Nvol x (imagingPE/ETL + 1) + 4] x TR. These are source-flow estimates for one batch with no gating, one average and the unchanged timing. More slices do not multiply time when they fit in the same TR, but extra slices can require a longer TR; multiple PPRs/batches each pay their own startup and handling overhead. Two separate Tuesday32 PPRs would be 36:32 at ETL8, rather than36:24. Console initialization and operator delay are additional.

For tissue, use direction-matched b300-to-b1000 slopes as a simple check and the **full modeled b matrix** for tensor fitting. Retain b10 for baseline/quality monitoring and explicitly state when it enters a mixed-direction fit. Tissue need not be monoexponential across b10–1000; do not interpret all low-b changes as scanner bias or all directional differences as tissue anisotropy. Do not apply an empirical global z rescaling derived from this phantom: the modeled signed cross terms must be accounted for first, and a single unknown-temperature sample does not uniquely identify gradient gain.

Tuesday's anatomical coverage remains conditional. The 1.8-mm tested gap leaves substantial unsampled tissue; a successful center slice plus cross-talk result does not establish contiguous whole-brain coverage. Additional offset passes still need phase qualification at their actual positions. If those positions fail, collecting a longer directional table does not repair them. Save successful central FSE development data and rely on the established imaging route for essential coverage.

### What to record, and what remains unresolved

Save exact PPL/RF/PPR identities and hashes; full complex MRDs including every navigator; receive/transmit gains; physical RF calibration; coil identity/loading; slice positions, actual gap, orientation and measured FOV; accepted TE/ESP/TR; measured spectrum, center frequency, linewidth and CHESS carrier/multiplier; temperature at the beginning and end of the water control; subject/physiology records required by the laboratory; actual acquisition start/stop times and any warnings, aborts or discarded repeats. Write the chosen RF, CHESS and reconstruction decision with its measured reason. Keep b0/b10 definitions, full diffusion directions and effective-b provenance with the data.

The animal pilot must test **B1/depth dependence, motion/shot phase, tissue and scalp-fat suppression, and the actual intended slice locations**. Today's stationary water/oil phantom does not measure transmit/receive sensitivity under a surface coil, tissue T1/T2 or magnetization transfer, respiration/pulsation sensitivity, moving-subject navigator efficacy, tissue partial-volume effects or absolute gradient accuracy. Water-dominant projection diagnostics reduce oil contamination but are not a full chemical separation. These limitations explain the conditional recommendation; they do not justify changing several sequence settings at once.

Motion-related phase variation in segmented FSE is a known mechanism; navigator correction must be validated for the actual acquisition rather than assumed from an additional stored echo. See [Williams, Redpath and Norris, 1999](https://pubmed.ncbi.nlm.nih.gov/10332849/). This literature supports the mechanism, while the decisions above follow the session's measurements.

## Reproducibility and evidence files

The report is assembled by [oct18_build_report.py](data/oct18_build_report.py) from the authored integration sections and group analyses. Scripts read experimental inputs and write derived results under docs/data, docs/figures/physical_scanner_2026-10-18 and runs. The available subagents performed the requested parallel measurements; Sonnet was not available in this session. The primary analysis verified reconstruction/masks, independently reproduced scalar water/ADC checks, reviewed figures, reconciled competing uncertainty models and signed off the integrated scientific recommendations.

An [independent geometry, source-limit and timing review](data/oct18_independent_geometry_review.md) verified both proposed row tables, their tensor ranks and their duration ledger. It caught and corrected the diagonal direction weights before delivery. Proposed rows pass the source's direction-norm and table-size bounds; a new exact PPR still requires its own full source/console check before acquisition.

| Analysis | Script | Detailed measurements |
|---|---|---|
| Shared loader and validation | [loader](data/oct18_common.py), [raw validation](data/oct18_validate.py), [provenance](data/oct18_provenance_validate.py) | [usage/methods](data/oct18_common_USAGE.md), [raw audit](../runs/oct18_loader_validation.json), [model provenance](../runs/oct18_provenance_validation.json) |
| RF and drift | [oct18_rf_drift.py](data/oct18_rf_drift.py) | [JSON](data/oct18_rf_drift.json), [CSV](data/oct18_rf_drift.csv) |
| Phase | [oct18_phase.py](data/oct18_phase.py) | [JSON](data/oct18_phase.json), [CSV](data/oct18_phase.csv), [exact source phase events](data/oct18_phase_source_events.json) |
| Cross-talk/stresses | [oct18_crosstalk_stress.py](data/oct18_crosstalk_stress.py) | [JSON](data/oct18_crosstalk_stress.json), [CSV](data/oct18_crosstalk_stress.csv) |
| CHESS/b0/ADC | [oct18_chess.py](data/oct18_chess.py) | [JSON](data/oct18_chess.json), [image metrics](data/oct18_chess.csv), [ADC fits](data/oct18_chess_adc.csv), [echo diagnostics](data/oct18_chess_echoes.csv) |
| Navigators | [oct18_navigators.py](data/oct18_navigators.py) | [JSON](data/oct18_navigators.json), [CSV](data/oct18_navigators.csv) |
| Per-row timing | [oct18_timing.py](data/oct18_timing.py) | [JSON](data/oct18_timing.json), [CSV](data/oct18_timing.csv) |
| Directional ADC/closing | [oct18_adc.py](data/oct18_adc.py) | [JSON](data/oct18_adc.json), [direction table](data/oct18_adc_directions.csv), [row table](data/oct18_adc_rows.csv) |
| Integration/next-session planning | [independent audit](data/oct18_integration_audit.py), [row/time generator](data/oct18_recommendations.py) | [all-scan metrics](data/oct18_all_metrics.csv), [planning times](data/oct18_recommended_protocol_times.json) |

Unresolved questions are explicit results: absolute ADC accuracy without measured temperature, a transferable off-center correction law, intermediate safe gaps, fully settled row-history behavior and in-vivo navigator/CHESS/B1 performance were not established. A source-model pass and complete MRD cannot fill those gaps. The immediate supported choices are stock RF, rectangular CHESS as the qualified phantom seed, a centered FSE pilot, and separate validation of off-center coverage.
