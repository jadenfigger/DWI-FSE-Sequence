### T9 — directional ADC (central slice primary)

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

Conditional pure-water temperature inferred from effective mean ADC is 16.85 °C (spatial interval 16.02–17.62 °C). This is INFERRED, not a recorded or independently measured phantom temperature. Gradient/pathway calibration error and temperature remain confounded. Relation: D=1.635×10^-8(T/215.05−1)^2.063 m²/s, T in K; [Holz, Heil and Sacco, 2000](https://pubs.rsc.org/doi/b005319h).

The weighting-choice temperature range is 16.85–17.74 °C. This interval is a method sensitivity, not a thermometer confidence interval.

Row-change limitation: nav1 supplies one unencoded train before imaging, but no later identical unencoded shot. First/later imaging-shot energies have different centric PE weights and cannot prove settling. All 56 nonreference rows occur once. Four startup dummies are paid once per PPR; absence of row dummies is not proof of a row-change artifact. A settled repeated high-b control is still needed for a causal transient test.

Off-center slices are reported separately because of severe phase/ghost contamination; pooling them with the center would manufacture slice-dependent ADC. Differences in this water phantom are calibration/artifact candidates, never tissue anisotropy.

Matched closing stock ADC (T9 rows 1,20,25,26 versus T13 rows 1–4): effective ADC 1.8357 → 1.8383; change 0.14% (paired spatial interval -0.51 to 0.81%). This sparse comparison mixes different within-T9 times; interpret acquisition drift separately from between-RF differences.

Pass/fail: complete directional acquisition passes; absolute ADC accuracy against measured sample temperature remains unverified. Residual directional and polarity effects and corrupted outer slices require qualification before quantitative multislice use. Use the centered geometry for the pilot baseline; record sample temperature and repeat settled reference/high-b rows before claiming calibration accuracy.

Figures: [directional fits](../figures/physical_scanner_2026-10-18/adc_directional.png), [images and fixed water ROI](../figures/physical_scanner_2026-10-18/adc_images.png). Complete metrics, residuals, model provenance and raw-shot diagnostics are in `oct18_adc.json` and CSV companions.
