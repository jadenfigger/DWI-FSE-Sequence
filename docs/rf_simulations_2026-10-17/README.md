# RF simulation screening — 17 October 2026

**UNCONVERGED EXPLORATORY RESULTS. The 65-point slice and 17-point neighbor grids alias rapidly varying coherence pathways. The table and ranges below must not be used as performance rankings. See the separate dense/convergence results for credible comparisons.**

Research comparison only. Scanner PPL/PPR/RF assets and the frozen v1.84 package were not changed.

The screen contains 3564 candidate/condition cases (11 pairs × 324), plus 324 stock ESP-12 controls, 12 phase-grid convergence runs, 11 independent EventBloch parity cases, and 18 vendor timing mappings.

## Findings

Coarse-grid numerical rankings were withdrawn after independent convergence checks changed several apparent gains and losses. Agreement with another Bloch integrator verifies the pointwise equations, not spatial integration. Neither solver can compensate for an undersampled slice grid.

Timing and waveform-energy findings are independent of this integration issue: vendor five-lobe requires ESP12 rather than ESP11, and its independently calibrated modeled RF energy is 0.729 times stock. Actual peak-B1/power headroom remains unmeasured.

Basic SLR parameter choices still require a joint geometry/amplitude search: several select a thinner slice at the unchanged gradient, and some exceed the present source multiplier bound. These construction facts do not establish their coherent train performance.

Development priority is convergence-verified coherent train modeling, followed by joint pulse/profile/gradient/amplitude optimization. The coarse screen does not establish DIVERSE, adiabatic, composite or variable-angle performance.

Each quantized real-AM pulse role is independently area-calibrated to 90/180 degrees in the model. Physical RF headroom is unmeasured. Source multipliers are a software feasibility screen. Actual stock 11-ms and 2-ms-pulse 12-ms schedules are used; the latter need the longer echo spacing to pass the PPL guard.

| Pair | Ref peak / stock | Ref energy / stock | Excitation / refocusing FWHM (mm) | Late signal: minimum / median / maximum vs stock ESP11 | Maximum extra neighbor depletion | Source amplitude bound |
|---|---:|---:|---:|---:|---:|---|
| stock_3lobe_1332us | 1.000 | 1.000 | 1.416 / 0.828 | 1.000 / 1.000 / 1.000 | 0.000 percentage points | within |
| current_paired_1332us | 0.997 | 1.000 | 1.432 / 0.828 | 0.902 / 1.003 / 1.051 | -0.003 percentage points | within |
| vendor_5lobe_2000us | 0.846 | 0.729 | 1.395 / 1.045 | 0.282 / 1.127 / 7.887 | 0.180 percentage points | within |
| slr_tbw2.60000_1332us | 1.118 | 1.007 | 0.882 / 0.872 | 0.329 / 0.991 / 3.362 | 3.343 percentage points | within |
| slr_tbw2.83716_1332us | 2.582 | 1.215 | 0.977 / 0.983 | 0.214 / 1.036 / 11.043 | 11.509 percentage points | exceeds |
| slr_tbw3.55000_1332us | 2.705 | 1.711 | 1.255 / 1.260 | 0.322 / 1.335 / 7.716 | 13.745 percentage points | exceeds |
| slr_tbw4.00000_1332us | 2.243 | 1.888 | 1.413 / 1.438 | 0.094 / 1.444 / 15.454 | 5.882 percentage points | exceeds |
| slr_tbw2.60000_2000us | 1.163 | 0.684 | 0.587 / 0.581 | 0.152 / 0.640 / 4.392 | 3.753 percentage points | within |
| slr_tbw2.83716_2000us | 2.594 | 0.848 | 0.651 / 0.654 | 0.098 / 0.677 / 3.690 | 16.516 percentage points | exceeds |
| slr_tbw3.55000_2000us | 2.689 | 1.170 | 0.836 / 0.839 | 0.217 / 0.882 / 8.018 | 15.268 percentage points | exceeds |
| slr_tbw4.00000_2000us | 2.321 | 1.290 | 0.941 / 0.958 | 0.066 / 1.045 / 7.509 | 1.706 percentage points | exceeds |

## Timing-matched controls

For 2-ms pulses, ratios below compare against the stock 1.332-ms pulse at ESP12, separating much of the timing cost from pulse-shape effects. Full timing is still waveform-dependent; these are matched ESP controls, not identical event schedules.

| Pair | Late signal minimum / median / maximum vs stock at ESP12 |
|---|---:|
| vendor_5lobe_2000us | 0.303 / 1.150 / 4.725 |
| slr_tbw2.60000_2000us | 0.201 / 0.658 / 4.861 |
| slr_tbw2.83716_2000us | 0.107 / 0.720 / 6.106 |
| slr_tbw3.55000_2000us | 0.286 / 0.915 / 5.309 |
| slr_tbw4.00000_2000us | 0.069 / 1.132 / 7.885 |

## Numerical checks and limits

The largest complex-signal disagreement between the reduced model and independent EventBloch was 2.17e-14; the largest final-Mz disagreement was 1.83e-13. Each family was checked at ETL32, non-CPMG reference, initial phase45, T2=80ms, and central/neighbor positions.

Phase-grid convergence is reported for the stock, vendor five-lobe and short TBW2.6 SLR at a challenging ETL32 condition. Eight-point and 64-point absolute signals differ slightly; compare candidate/stock ratios as well. This does not establish spatial-grid convergence for every condition.

This is the first centered imaging train from equilibrium, with a modeled 60-us gradient latency, generic T1=3s, CHESS off and the empirical slice phase correction off. The two source reference settings are phcor0=0/200; at this centered geometry their mapped train phases are constant after the first refocuser (270 degrees), with first refocuser 270/225 degrees respectively. These are the existing protocol reference settings, not a newly implemented literature quadratic nCPMG cycle. Initial excitation-phase sweeps intentionally stress dependence on transverse phase. It does not propagate the preceding navigator, repeated slice stack/TR history, measured B1/B0 maps, RF chain response, stochastic diffusion or motion. Neighbor depletion is an isolated-band proxy at the last ADC, not measured cross-talk. Source-mapped gradients are retained, but no diffusion attenuation or quantitative ADC-bias claim is made.

The nominal 1-mm central signal metric must be read alongside profile widths: a wider profile can collect more tissue, and a narrower profile can lose signal by selecting less tissue. FWHM excitation and refocusing-transfer widths measure different responses and do not by themselves define the image slice.

DIVERSE, complex/adiabatic/composite waveforms and variable-angle trains were not simulated here. The numerical ranking applies only to the explicit constant-gradient real-AM bank; literature-based rankings for the other families remain conditional.

## Reproduction

Run `simulate_rf_rank_profiles.py`, `audit_rf_rank_vendor_timing.py`, `simulate_rf_rank_trains.py`, `simulate_rf_rank_controls.py`, then `report_rf_rank_simulations.py` from `examples/`. Outputs and input hashes are recorded in the adjacent JSON files.
