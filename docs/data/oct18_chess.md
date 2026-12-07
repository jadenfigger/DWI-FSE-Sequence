# T6/T10 CHESS and b0-reference analysis

## T6 — purpose, result and decision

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

## T10 — purpose, result and decision

Purpose: test the b0 first-echo anomaly and compare the same b0+x, b10+x, b100/300/600/1000+z sequence with rectangular CHESS OFF/ON. Gaussian T10 and the optional settled high-b control were not acquired. There is one acquisition per row; four dummy cycles occur once at PPR start, not at row transitions.

| Slice | b10 ON/OFF water | b1000 ON/OFF water | b10 oil reduction | b1000 oil reduction |
|---|---:|---:|---:|---:|
| -2.8 mm | 93.88% | 69.18% | 45.14% | 72.66% |
| +0.0 mm | 97.43% | 86.19% | 66.85% | 74.11% |
| +2.8 mm | 95.89% | 68.08% | 43.66% | 70.93% |

Outer-slice water ghost ratios are approximately 46–59% at b10 and spatial CV is 42–47%; the center is approximately 5–6% ghost/water with 5–6% CV. Outer-slice ADC estimates are retained as distortion-sensitive diagnostics and cannot establish water diffusion accuracy. CHESS does not repair the outer-slice phase/ghost problem.

### Center-slice ADC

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

### b0 anomaly and settling

Center total raw navigator L2 echo 1 is 2.70% weaker OFF and 1.46% weaker ON relative to the b0/b10 ratio in echoes 2–8. This mixes oil and water. The water-only projection wings show only 0.11% and 0.57% corresponding deficits. The b0 image water is 1.75% OFF and 2.31% ON below the water-only raw-echo ratio. The image-reference issue remains, but the older whole-water raw echo-1 deficit is not reproduced at its former 4–5% magnitude. No independent b0 repeat isolates a pure b0 pathway effect from history.

Reference sensitivity: anchoring the same +z shell fit to b0 rather than b10 changes the effective-b image ADC by -2.49% OFF and -3.86% ON. This is a diagnostic sensitivity calculation, not the primary ADC estimator.

| Setup | Center imaging echo1 b0/b10, shot 1/2/3/4 | Median echoes2–8 b0/b10, same shots |
|---|---|---|
| off | 0.960, 1.052, 0.985, 0.951 | 1.016, 1.008, 1.020, 1.005 |
| rect | 0.870, 1.069, 1.015, 0.891 | 1.035, 1.047, 1.023, 1.045 |

Matched-ky imaging-line norms compare the same sampling positions between b0 and b10. Their echo1 deficits do not disappear monotonically after the first imaging shot (notably in CHESS ON), so they do not support a simple one-shot settling correction. The volume navigator occurs first; four imaging excitations follow at different ky. These data cannot prove steady state at every row, or distinguish every coherent pathway from state history. Preserve b10 as the reference and consider a repeated b10/b0/b10 diagnostic only if time permits.

## Reproducibility and limits

Run `python docs/data/oct18_chess.py`. Full per-volume/per-slice image metrics, raw echo ratios, fit diagnostics and all three-slice results are in the matching CSV/JSON. The code writes only derived analysis/figures. It does not alter raw scans, frozen sequences or the existing reconstruction implementation.

Figures: `oct18_chess_screen.png`, `oct18_chess_adc_b0.png`, and `oct18_chess_t10_images.png`. Magnitude images use the validated shared loader and fixed phantom geometry. Absolute magnitudes must not be compared across PE128 T6 and PE64 T10 without accounting for FFT scaling.
