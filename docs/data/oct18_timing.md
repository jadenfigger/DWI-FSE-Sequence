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

Candidate one-PPR durations below include three b10 references and four startup dummies, one average, ETL16/nav1. They assume all slices fit inside the stated TR; scan time doubles for two full-table averages except startup dummies are still once per PPR.

|Directions|Nonzero shells|Volumes|PE|TR (ms)|Time|
|---:|---:|---:|---:|---:|---:|
|16|1|19|64|2000|3:18.0|
|16|1|19|64|1300|2:08.7|
|16|1|19|128|2000|5:50.0|
|16|1|19|128|1300|3:47.5|
|16|2|35|64|2000|5:58.0|
|16|2|35|64|1300|3:52.7|
|16|2|35|128|2000|10:38.0|
|16|2|35|128|1300|6:54.7|
|32|1|35|64|2000|5:58.0|
|32|1|35|64|1300|3:52.7|
|32|1|35|128|2000|10:38.0|
|32|1|35|128|1300|6:54.7|
|32|2|67|64|2000|11:18.0|
|32|2|67|64|1300|7:20.7|
|32|2|67|128|2000|20:14.0|
|32|2|67|128|1300|13:09.1|
