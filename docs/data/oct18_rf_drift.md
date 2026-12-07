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

![RF echo envelopes](../figures/physical_scanner_2026-10-18/rf_echo_envelopes.png)

## Test 13: same-RF opening/closing drift

Purpose: separate within-session change from the RF comparison by comparing each closing E16 reference only with its own E16 opening RF reference. Settings, gain, matrix, centered geometry and b10 direction match.

| RF | Elapsed opening to closing | Opening / closing water mean | Drift | Repeat-specific drift | Conditional spatial 95% interval | Plan >5% flag |
|---|---:|---:|---:|---:|---:|---|
| stock | 64.71 min | 1.1191 / 1.1661 | +4.20% | +4.70% / +3.71% | +3.62% to +4.79% | below threshold |
| newrf | 64.22 min | 1.1292 / 1.1861 | +5.03% | +4.66% / +5.41% | +4.56% to +5.57% | flag |

Stock remains below the 5% signal-drift flag; newrf is at the decision boundary and the mean exceeds 5%. The two repeat-specific ratios and conditional interval must be retained: a boundary crossing is a comparability flag, not proof of instrument failure. Opening/closing scans share no measured temperature, centre-frequency or linewidth record, so warming, spectral/field changes and RF stability cannot be distinguished. The same gain settings rule out a documented gain adjustment, not all scanner drift. Closing stock/newrf differences also combine RF with acquisition time and cannot be called drift.

![Matched opening and closing magnitude images](../figures/physical_scanner_2026-10-18/rf_opening_closing_images.png)

ADC closing comparison is handled with the T9 directional analysis: compare stock closing with stock T9 using matching geometry and direction rows. No opening newrf ADC exists; newrf closing versus stock T9 confounds RF source with time and is not an ADC drift test.

Uncertainty and SNR caveats: water mask has 3265 pixels. Spatial intervals resample 8×8 blocks, jointly across both images and repeats, with 3000 deterministic samples; they express conditional spatial uncertainty and omit calibration/session variability. Difference noise includes any repeat-dependent structure. Rayleigh estimates assume background noise but observed ghosts contaminate some regions; corner and mask estimates are retained in JSON/CSV for sensitivity checks. The useful-signal threshold and same-direction repeats dominate the RF decision. Raw data and existing reconstructions were untouched.
