# Scanner experiments — October 18, 2026

All 48 acquisitions in the v1.84 water/oil phantom session were verified using their MRD-embedded PPR (`:PPL` through `:END`), the adjacent PPR, the planned PPR in the [console-fixed package](2026-10-18_v184_scan_plan_console_fixed/README.md) (`<stem>/<stem>.ppr`; [run order](2026-10-18_v184_scan_plan_console_fixed/run_order.csv)), `protocol_notes.json`, and the auto-reconstruction outputs where they exist. Planned parameters, purposes and decision rules come from the [18 October plan](2026-10-18_v184_scan_plan/README.md); planned durations from its [acquisition ledger](2026-10-18_v184_scan_plan/acquisition_ledger.csv). Embedded metadata takes precedence where files differ. Scans are listed in actual acquisition order, taken from the embedded `:AcquisitionStartTime` (100-ns ticks; the header's `:PerformanceCounterFrequency` is 10 000 000, and all start-to-start intervals agree with the expected scan durations in that unit).

**What ran.** 48 acquisitions were saved. 51 `FSE-DWI_10-18-2026_v184_*` folders exist, 3 are empty, and one holds a second, all-zero MRD, so there are 49 MRD files. The session ran from the first saved scan to the end of the last in **69.9 min** (44.6 min of scan time by the source-flow formula; the rest is the gaps between scans). **All 42 core scans of the selected route were acquired**: the four RF-screen scans (stock E8/E16 and paired-RF `newrf` E8/E16, tests 2 and 3), the ten test-4 phase scans and two high-b scans, the three test-5 stacks, the three test-6 CHESS settings, the four test-7 navigator scans, the four test-8 mixed-timing scans, the test-9 60-row ADC, test 10 (CHESS off and rect710/mul256), the six test-11 stresses, test 12, and the test-13 stock reference and stock closing ADC. After test 3 the session continued on the **stock** RF branch (the plan runs one branch after test 3); the decision itself is not recorded in any file. In terms of the 100-PPR package, 44 of the 50 stock PPRs and 4 of the 50 `newrf` PPRs were acquired.

**Not acquired.** Planned but not acquired: `T10_ADC_gauss7ms_mul51` (the plan runs only one ON shape in test 10; rect710/mul256 was run), the optional `T10_ADC_b1000z_off_extra`, the four optional `T13_optional_boundary_*` (±3.6 mm, enabled/bypassed), every other `newrf` PPR (46 files), and the vendor-protocol set-up of test 1 and the per-shape CHESS calibrations (no scout, spectrum, RF-calibration or CHESS-calibration scan was saved under `experiments/`, so those allowances cannot be audited). **Beyond the core route:** the three `T5_single_*` fallback-refresh scans and the optional `T6_CHESS_off_extra` were acquired (all four are in the package but not in the ledger), and test 13 was run with **both** stock and `newrf` (`test13_selected_reference_newrf`, `test13_ADC_closing_newrf`) although the plan allows only the selected branch after test 3. No acquisition used a PPR outside the package. **Order differs from the plan** in every multi-scan group: tests 2/3 were interleaved by ETL (stock E8, pair E8, stock E16, pair E16 instead of stock E8, E16, pair E8, E16); test-4 offsets ran −2.8, −1.2, +2.8, +1.2, 0 mm with ph1 before ph0 (the plan lists ph0 first), then the high-b scans −2.8 and +2.8 mm; test 6 ran rect, off, off_extra, gauss (plan: off, rect, gauss); test 8 ran the three controls before the combined packet; test 11 ran narrowgap before TE60, with TR1000 last; test 13 ran the closing ADC (newrf, then stock) before the references (stock, then newrf). The re-ordering changed no parameter.

**Anomalies (details in the Anomalies section).** (1) `test4_phase_-2.8mm_ph1_stock` contains a second MRD, `…_test4_phase_-2.MRD`: full size, `:AcquisitionStartTime 0`, all-zero data, and the *ph0* −2.8-mm protocol. It is a header shell for an acquisition that never recorded data, not a partial scan; the real ph0 data are in `test4_phase_-2.8mm_ph0_stock`. (2) `test4_highb_+2.8mm_stock` stores its valid, complete data as `…_test4_highb_+2.MRD`; the file name was cut at the first `.`. (3) `test2_nav1_stock`, `test5_stack_outer12_stock` and `test6_CHESS_extra_off_stock` are empty and match no planned PPR. (4) Only 20 folders carry auto-reconstruction outputs; 28 have just the MRD, PPR and `protocol_notes.json`. (5) The embedded protocols equal the plan except for three one-DAC-count console recalculations (below); TE, ESP and TR were accepted as planned.

**Sample and common settings.** The phantom is the plan's water tube with a smaller submerged oil tube; nothing else about it was recorded. Every scan used v1.84 (`G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl` for stock, `…-1.84_newrf.ppl` for the paired RF), 35-mm FOV, 128 read samples at 25 µs dwell (40 kHz), centric order (`PE_order` 1), one average, four `no_disacq` dummy TRs, b-input mode 1, δ/Δ = 4/30 ms except where the test-8 rows say otherwise, `v183_phmode` 0, `v183_phcal` 0, `phcor0` 0, `rfcal` 594, `p180_scale` 200, α 90, receiver gain **30** and transmit gain **−196** (decoupler −453) for all 48 acquisitions. The plan PPRs carry no gain records, so gains come from the MRDs only. Directions are in the scanner logical axes as stored (x = read, y = phase, z = slice).

## Plan key (tests 0–13)

| Test | Purpose (plan) | Decision rule (plan) | Acquired |
|---|---|---|---|
| 0 | Hashes, vendor compile, WavEd, full PPL model; no acquisition | All release gates before acquiring | Not auditable here (no acquisition) |
| 1 | Scout, shim, water/oil spectrum, independent RF calibration (cap 5:00) | Record temperature, frequency, linewidth, TX/RX, calibrated excitation/refocusing | No saved scan |
| 2 | `02_stock_E8`, `02_stock_E16`: original RF, centred single slice, b10 +x, nav1, PE128, 2 volumes each | Preserve repeats, echo envelope/phase, SNR, ghosts | Yes (4 scans together with test 3) |
| 3 | `03_pair_E8`, `03_pair_E16`: same settings with the paired RF | Paired RF wins only with >5% useful-signal gain in both repeats and no loss/ghost penalty; tie or inconclusive = stock | Yes; session continued on stock |
| 4 | `T4_phase_{0,±1.2,±2.8}mm_ph{0,1}` (10 × 2 volumes, b10 +x) and `T4_highb_±2.8mm` (b1000 +z, 1 volume) | Starting gates abs(ramp) ≤ 5°/echo and abs(alternation) ≤ 5°; failure returns to stock | Yes, stock (10 + 2) |
| 5 | Three-slice stacks outer28 [−2.8, 0, +2.8], inner12 [−1.2, 0, +1.2], inner10 [−1, 0, +1] mm, 2 volumes; `T5_single_*` are fallback refresh files only | Wide-spacing loss >5% prompts review; new-RF excess loss means stock | Stacks yes; 3 singles also acquired |
| 6 | CHESS off, rect710/mul256, gauss7ms/mul51: centred single slice, 2 volumes; per-shape calibration | ≥60% oil reduction with water loss ≤5%; else CHESS stays off | Yes (3 + optional off_extra); no calibration recorded |
| 7 | nav0, nav1, nav2 centred b10 (2 volumes), then `nav2_wide_lowhigh` (3 wide slices, rows b10 +x / b1000 +z) | Complete volume, correct raw views, all PE; abort means log the error and return to nav1 | Yes (4); no abort visible |
| 8 | `TE_tune_combined` (7 rows, PE64, global TE49, ESP11, TR2000) and three single-condition controls (2 volumes) | Match row timing/metadata; infeasible row rejected, never clipped | Yes (4) |
| 9 | `T9_directional_60`: PE64, 3 wide slices, ETL16/nav1, TE43, CHESS off, 60 rows | Fit ADC with uncertainty; inspect row-change transients | Yes |
| 10 | `T10_ADC_off` and one ON shape: rows b0 +x, b10 +x, b100/300/600/1000 +z, PE64, 3 wide slices | Check first-echo b0 anomaly and b10 reference suitability | off + rect710/mul256 yes; gauss7ms no |
| 11 | Control, ETL32, TE60, TR1000, thin08 (0.8 mm, 2.8-mm spacing), narrowgap02 at 1 mm; rows b10 +x / b1000 +z, 2 volumes, 3 slices | Compare each factor with the control; expected T2/recovery loss is not a failure, missing lines/phase/ghost/timer errors are | Yes (6) |
| 12 | One combined `thin08_zero_gap_c-08`: centres [−0.8, 0, +0.8], ETL32, TE60, TR1300 | TR1000 fails the modeled minimum (~1263 ms); 1300 needs vendor confirmation | Yes |
| 13 | `selected_reference` (centre b10 +x, 2 volumes) and `ADC_closing` (b10 +x, b300 +z, b1000 +z, b1000 −z; PE64, 3 wide slices); optional ±3.6-mm boundary scans | Drift >5% or ADC change beyond uncertainty flags comparability; compare the same RF only | Reference and closing yes (stock and newrf); optional boundaries no |

## Chronology and protocol identity

Scans are numbered in acquisition order. Plan test and purpose follow the plan key; `opt.` and `refresh` mark the optional and fallback-refresh scans. Volumes / rows are the embedded `no_experiments` / `no_diff_acq`; slices are the embedded `FOV_OFFSETS` z column (mm); the gap is the edge-to-edge distance between neighbouring slices from the z-offset table (negative would be overlap). Raw dims are experiments · echoes · slices · views_2 · views · samples from the MRD header.

| # | Scan | Plan test | Purpose | RF | Vol / rows (b-table) | Slices z (mm) | Thickness (mm) / gap (mm) | ETL | nav_on | Raw views (dims) |
|---:|---|---|---|---|---|---|---|---:|---:|---|
| 1 | [test02_stock_E8](FSE-DWI_10-18-2026_v184_test02_stock_E8/) | T2 | RF screen: original RF, ETL8, b10 +x | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 8 | 1 | 136 (2·1·1·1·136·128) |
| 2 | [test03_pair_E8](FSE-DWI_10-18-2026_v184_test03_pair_E8/) | T3 | RF screen: paired RF (newrf), ETL8, b10 +x | newrf | 2 / 1 (b10 +x) | 0 | 1 / — | 8 | 1 | 136 (2·1·1·1·136·128) |
| 3 | [test02_stock_E16](FSE-DWI_10-18-2026_v184_test02_stock_E16/) | T2 | RF screen: original RF, ETL16, b10 +x | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 4 | [test03_pair_E16](FSE-DWI_10-18-2026_v184_test03_pair_E16/) | T3 | RF screen: paired RF (newrf), ETL16, b10 +x | newrf | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 5 | [test4_phase_-2.8mm_ph1_stock](FSE-DWI_10-18-2026_v184_test4_phase_-2.8mm_ph1_stock/) | T4 | Phase cal at −2.8 mm, v184_phase_on=1, b10 +x | stock | 2 / 1 (b10 +x) | −2.8 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 6 | [test4_phase_-2.8mm_ph0_stock](FSE-DWI_10-18-2026_v184_test4_phase_-2.8mm_ph0_stock/) | T4 | Phase cal at −2.8 mm, v184_phase_on=0, b10 +x | stock | 2 / 1 (b10 +x) | −2.8 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 7 | [test4_phase_-1.2mm_ph1_stock](FSE-DWI_10-18-2026_v184_test4_phase_-1.2mm_ph1_stock/) | T4 | Phase cal at −1.2 mm, v184_phase_on=1, b10 +x | stock | 2 / 1 (b10 +x) | −1.2 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 8 | [test4_phase_-1.2mm_ph0_stock](FSE-DWI_10-18-2026_v184_test4_phase_-1.2mm_ph0_stock/) | T4 | Phase cal at −1.2 mm, v184_phase_on=0, b10 +x | stock | 2 / 1 (b10 +x) | −1.2 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 9 | [test4_phase_+2.8mm_ph1_stock](FSE-DWI_10-18-2026_v184_test4_phase_+2.8mm_ph1_stock/) | T4 | Phase cal at +2.8 mm, v184_phase_on=1, b10 +x | stock | 2 / 1 (b10 +x) | 2.8 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 10 | [test4_phase_+2.8mm_ph0_stock](FSE-DWI_10-18-2026_v184_test4_phase_+2.8mm_ph0_stock/) | T4 | Phase cal at +2.8 mm, v184_phase_on=0, b10 +x | stock | 2 / 1 (b10 +x) | 2.8 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 11 | [test4_phase_+1.2mm_ph1_stock](FSE-DWI_10-18-2026_v184_test4_phase_+1.2mm_ph1_stock/) | T4 | Phase cal at +1.2 mm, v184_phase_on=1, b10 +x | stock | 2 / 1 (b10 +x) | 1.2 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 12 | [test4_phase_+1.2mm_ph0_stock](FSE-DWI_10-18-2026_v184_test4_phase_+1.2mm_ph0_stock/) | T4 | Phase cal at +1.2 mm, v184_phase_on=0, b10 +x | stock | 2 / 1 (b10 +x) | 1.2 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 13 | [test4_phase_+0mm_ph1_stock](FSE-DWI_10-18-2026_v184_test4_phase_+0mm_ph1_stock/) | T4 | Phase cal at 0 mm, v184_phase_on=1, b10 +x | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 14 | [test4_phase_+0mm_ph0_stock](FSE-DWI_10-18-2026_v184_test4_phase_+0mm_ph0_stock/) | T4 | Phase cal at 0 mm, v184_phase_on=0, b10 +x | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 15 | [test4_highb_-2.8mm_stock](FSE-DWI_10-18-2026_v184_test4_highb_-2.8mm_stock/) | T4 | High-b off-centre confirmation, −2.8 mm, b1000 +z, correction on | stock | 1 / 1 (b1000 +z) | −2.8 | 1 / — | 16 | 1 | 144 (1·1·1·1·144·128) |
| 16 | [test4_highb_+2.8mm_stock](FSE-DWI_10-18-2026_v184_test4_highb_+2.8mm_stock/) | T4 | High-b off-centre confirmation, +2.8 mm, b1000 +z, correction on | stock | 1 / 1 (b1000 +z) | 2.8 | 1 / — | 16 | 1 | 144 (1·1·1·1·144·128) |
| 17 | [test5_stack_outer28_stock](FSE-DWI_10-18-2026_v184_test5_stack_outer28_stock/) | T5 | 3-slice stack [−2.8, 0, +2.8] vs single-slice refs (wide spacing) | stock | 2 / 1 (b10 +x) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 1 | 144 (2·1·3·1·144·128) |
| 18 | [test5_stack_inner12_stock](FSE-DWI_10-18-2026_v184_test5_stack_inner12_stock/) | T5 | 3-slice stack [−1.2, 0, +1.2] (0.2-mm gap) | stock | 2 / 1 (b10 +x) | −1.2, 0, 1.2 | 1 / 0.2 (1.2 pitch) | 16 | 1 | 144 (2·1·3·1·144·128) |
| 19 | [test5_stack_inner10_stock](FSE-DWI_10-18-2026_v184_test5_stack_inner10_stock/) | T5 | 3-slice stack [−1, 0, +1] (0-mm gap) | stock | 2 / 1 (b10 +x) | −1, 0, 1 | 1 / 0 (1 pitch) | 16 | 1 | 144 (2·1·3·1·144·128) |
| 20 | [test5_single_-2.8mm_stock](FSE-DWI_10-18-2026_v184_test5_single_-2.8mm_stock/) | T5 refresh | Fallback single-slice refresh at −2.8 mm (not in core ledger) | stock | 2 / 1 (b10 +x) | −2.8 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 21 | [test5_single_+2.8mm_stock](FSE-DWI_10-18-2026_v184_test5_single_+2.8mm_stock/) | T5 refresh | Fallback single-slice refresh at +2.8 mm (not in core ledger) | stock | 2 / 1 (b10 +x) | 2.8 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 22 | [test5_single_+0mm_stock](FSE-DWI_10-18-2026_v184_test5_single_+0mm_stock/) | T5 refresh | Fallback single-slice refresh at 0 mm (not in core ledger) | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 23 | [test6_CHESS_rect710_mul256_stock](FSE-DWI_10-18-2026_v184_test6_CHESS_rect710_mul256_stock/) | T6 | CHESS ON rect 710 µs / 256 | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 24 | [test6_CHESS_off_stock](FSE-DWI_10-18-2026_v184_test6_CHESS_off_stock/) | T6 | CHESS off, centred single slice | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 25 | [test6_CHESS_off_extra_stock](FSE-DWI_10-18-2026_v184_test6_CHESS_off_extra_stock/) | T6 opt. | Optional extra CHESS-off (drift / bracketing) | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 26 | [test6_CHESS_gauss7ms_mul51_stock](FSE-DWI_10-18-2026_v184_test6_CHESS_gauss7ms_mul51_stock/) | T6 | CHESS ON gauss 7 ms / 51 | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 27 | [test7_nav0_stock](FSE-DWI_10-18-2026_v184_test7_nav0_stock/) | T7 | Navigator mode 0, centred b10 | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 0 | 128 (2·1·1·1·128·128) |
| 28 | [test7_nav1_stock](FSE-DWI_10-18-2026_v184_test7_nav1_stock/) | T7 | Navigator mode 1, centred b10 | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 29 | [test7_nav2_stock](FSE-DWI_10-18-2026_v184_test7_nav2_stock/) | T7 | Navigator mode 2, centred b10 | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 2 | 153 (2·1·1·1·153·128) |
| 30 | [test7_nav2_wide_lowhigh_stock](FSE-DWI_10-18-2026_v184_test7_nav2_wide_lowhigh_stock/) | T7 | nav 2, 3 wide slices, rows b10 +x / b1000 +z | stock | 2 / 2 (b10 +x; b1000 +z) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 2 | 153 (2·1·3·1·153·128) |
| 31 | [test8_TE_control_b100_x30_d4_stock](FSE-DWI_10-18-2026_v184_test8_TE_control_b100_x30_d4_stock/) | T8 | Single-condition control, b100 +x, Δ 30 / δ 4 ms, TE49 | stock | 2 / 1 (b100 +x) | 0 | 1 / — | 16 | 1 | 80 (2·1·1·1·80·128) |
| 32 | [test8_TE_control_b300_y35_d4_stock](FSE-DWI_10-18-2026_v184_test8_TE_control_b300_y35_d4_stock/) | T8 | Single-condition control, b300 +y, Δ 30 / δ 4 ms (see note), TE49 | stock | 2 / 1 (b300 +y) | 0 | 1 / — | 16 | 1 | 80 (2·1·1·1·80·128) |
| 33 | [test8_TE_control_b600_z35_d5_stock](FSE-DWI_10-18-2026_v184_test8_TE_control_b600_z35_d5_stock/) | T8 | Single-condition control, b600 +z, Δ 30 / δ 5 ms (see note), TE49 | stock | 2 / 1 (b600 +z) | 0 | 1 / — | 16 | 1 | 80 (2·1·1·1·80·128) |
| 34 | [test8_TE_tune_combined_stock](FSE-DWI_10-18-2026_v184_test8_TE_tune_combined_stock/) | T8 | 7-row mixed-timing packet, TE49, PE64 | stock | 7 / 7 (b10 +x; b10 +x; b100 +x; b100 +x; b300 +y; b600 +z; b1000 (+++)) | 0 | 1 / — | 16 | 1 | 80 (7·1·1·1·80·128) |
| 35 | [test9_directional_60_stock](FSE-DWI_10-18-2026_v184_test9_directional_60_stock/) | T9 | 60-row directional ADC, PE64, 3 wide slices, CHESS off | stock | 60 / 60 (60 rows: b10 ×4; b100/300/600/1000 ×14 each, 14 signed directions per shell) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 1 | 80 (60·1·3·1·80·128) |
| 36 | [test10_ADC_off_stock](FSE-DWI_10-18-2026_v184_test10_ADC_off_stock/) | T10 | 6-row ADC, CHESS off | stock | 6 / 6 (b0 +x; b10 +x; b100 +z; b300 +z; b600 +z; b1000 +z) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 1 | 80 (6·1·3·1·80·128) |
| 37 | [test10_ADC_rect710_mul256_stock](FSE-DWI_10-18-2026_v184_test10_ADC_rect710_mul256_stock/) | T10 | 6-row ADC, CHESS ON rect 710 µs / 256 | stock | 6 / 6 (b0 +x; b10 +x; b100 +z; b300 +z; b600 +z; b1000 +z) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 1 | 80 (6·1·3·1·80·128) |
| 38 | [test11_control_stock](FSE-DWI_10-18-2026_v184_test11_control_stock/) | T11 | Control: 3 wide slices, b10 +x / b1000 +z | stock | 2 / 2 (b10 +x; b1000 +z) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 1 | 144 (2·1·3·1·144·128) |
| 39 | [test11_ETL32_stock](FSE-DWI_10-18-2026_v184_test11_ETL32_stock/) | T11 | Stress: ETL32 | stock | 2 / 2 (b10 +x; b1000 +z) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 32 | 1 | 160 (2·1·3·1·160·128) |
| 40 | [test11_narrowgap02_at1mm_stock](FSE-DWI_10-18-2026_v184_test11_narrowgap02_at1mm_stock/) | T11 | Stress: narrow 0.2-mm gap at 1-mm slices | stock | 2 / 2 (b10 +x; b1000 +z) | −1.2, 0, 1.2 | 1 / 0.2 (1.2 pitch) | 16 | 1 | 144 (2·1·3·1·144·128) |
| 41 | [test11_TE60_stock](FSE-DWI_10-18-2026_v184_test11_TE60_stock/) | T11 | Stress: TE60 | stock | 2 / 2 (b10 +x; b1000 +z) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 1 | 144 (2·1·3·1·144·128) |
| 42 | [test11_thin08_gap02_stock](FSE-DWI_10-18-2026_v184_test11_thin08_gap02_stock/) | T11 | Stress: 0.8-mm slices, wide 2.8-mm spacing | stock | 2 / 2 (b10 +x; b1000 +z) | −2.8, 0, 2.8 | 0.8 / 2 (2.8 pitch) | 16 | 1 | 144 (2·1·3·1·144·128) |
| 43 | [test11_TR1000_stock](FSE-DWI_10-18-2026_v184_test11_TR1000_stock/) | T11 | Stress: TR1000 | stock | 2 / 2 (b10 +x; b1000 +z) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 1 | 144 (2·1·3·1·144·128) |
| 44 | [test12_combined_thin08_zero_gap_c-08_stock](FSE-DWI_10-18-2026_v184_test12_combined_thin08_zero_gap_c-08_stock/) | T12 | Combined: 0.8-mm slices at [−0.8, 0, +0.8], ETL32, TE60, TR1300 | stock | 2 / 2 (b10 +x; b1000 +z) | −0.8, 0, 0.8 | 0.8 / 0 (0.8 pitch) | 32 | 1 | 160 (2·1·3·1·160·128) |
| 45 | [test13_ADC_closing_newrf](FSE-DWI_10-18-2026_v184_test13_ADC_closing_newrf/) | T13 (newrf) | Closing 4-row ADC repeat (newrf; second RF branch) | newrf | 4 / 4 (b10 +x; b300 +z; b1000 +z; b1000 −z) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 1 | 80 (4·1·3·1·80·128) |
| 46 | [test13_ADC_closing_stock](FSE-DWI_10-18-2026_v184_test13_ADC_closing_stock/) | T13 | Closing 4-row ADC repeat (stock) | stock | 4 / 4 (b10 +x; b300 +z; b1000 +z; b1000 −z) | −2.8, 0, 2.8 | 1 / 1.8 (2.8 pitch) | 16 | 1 | 80 (4·1·3·1·80·128) |
| 47 | [test13_selected_reference_stock](FSE-DWI_10-18-2026_v184_test13_selected_reference_stock/) | T13 | Opening-matched reference, centre b10 +x (stock) | stock | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |
| 48 | [test13_selected_reference_newrf](FSE-DWI_10-18-2026_v184_test13_selected_reference_newrf/) | T13 (newrf) | Reference, centre b10 +x (newrf; second RF branch) | newrf | 2 / 1 (b10 +x) | 0 | 1 / — | 16 | 1 | 144 (2·1·1·1·144·128) |

The test-8 packet rows are, in order: b10 +x (Δ/δ inherited, 30/4 ms), b10 +x (30000/4000 µs explicit), b100 +x (Δ inherited, δ 4000), b100 +x (Δ 30000, δ inherited), b300 +y (35000/4000), b600 +z (35000/5000), b1000 (+++) (35000/5000), identical to the planned `acq_*` arrays. **Note on the three controls:** as planned and as embedded, `b300_y35_d4` carries Δ 30000 / δ 4000 and `b600_z35_d5` carries Δ 30000 / δ 5000 µs (the embedded `acq_deltas` / `acq_small_deltas` and `protocol_notes.json` rows agree), so only the b100 control reproduces its packet row's timing; packet rows 5 and 6 use Δ 35 ms. The test-10 table is the planned b0 +x slot, b10 +x, then b100/300/600/1000 +z, and the test-9 table is the planned 60 rows (4 b10 rows plus 14 signed directions at each of b100/300/600/1000).

### Timing, contrast and gains

Expected duration is `(volumes × shots + 4) × TR`, with shots = PE/ETL + 1 for nav 1/2 and PE/ETL for nav 0 (PE = imaging views); it equals the ledger's source-flow duration for every scan that has a ledger row. Gap = this scan's start minus the previous scan's start plus its expected duration. Minutes are from the first scan (`test02_stock_E8`). The smallest gap is 10.4 s (consistent with the plan's 10-s source-initialisation allowance), so no scan started before the previous one could have finished. Gaps of 60 s or more are marked ▲.

| # | Scan | Start (min) | Expected duration (s) | Gap (s) | TE / ESP / TR (ms) | CHESS (shape / multiplier / frequency) | `v184_phase_on` / `phcor0` | `rfcal` / `p180_scale` / α | RX / TX gain |
|---:|---|---:|---:|---:|---|---|---|---|---|
| 1 | test02_stock_E8 | 0.00 | 76 | — | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 2 | test03_pair_E8 | 1.93 | 76 | 39.6 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 3 | test02_stock_E16 | 3.42 | 44 | 13.6 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 4 | test03_pair_E16 | 4.95 | 44 | 48.0 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 5 | test4_phase_-2.8mm_ph1_stock | 8.10 | 44 | 144.8 ▲ | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 6 | test4_phase_-2.8mm_ph0_stock | 9.55 | 44 | 43.2 | 43 / 11 / 2000 | off | 0 / 0 | 594 / 200 / 90 | 30 / −196 |
| 7 | test4_phase_-1.2mm_ph1_stock | 11.36 | 44 | 64.3 ▲ | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 8 | test4_phase_-1.2mm_ph0_stock | 12.30 | 44 | 12.5 | 43 / 11 / 2000 | off | 0 / 0 | 594 / 200 / 90 | 30 / −196 |
| 9 | test4_phase_+2.8mm_ph1_stock | 13.63 | 44 | 35.6 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 10 | test4_phase_+2.8mm_ph0_stock | 14.80 | 44 | 26.1 | 43 / 11 / 2000 | off | 0 / 0 | 594 / 200 / 90 | 30 / −196 |
| 11 | test4_phase_+1.2mm_ph1_stock | 15.87 | 44 | 20.3 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 12 | test4_phase_+1.2mm_ph0_stock | 17.08 | 44 | 28.9 | 43 / 11 / 2000 | off | 0 / 0 | 594 / 200 / 90 | 30 / −196 |
| 13 | test4_phase_+0mm_ph1_stock | 18.17 | 44 | 21.0 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 14 | test4_phase_+0mm_ph0_stock | 19.84 | 44 | 56.5 | 43 / 11 / 2000 | off | 0 / 0 | 594 / 200 / 90 | 30 / −196 |
| 15 | test4_highb_-2.8mm_stock | 21.14 | 26 | 34.1 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 16 | test4_highb_+2.8mm_stock | 22.62 | 26 | 62.5 ▲ | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 17 | test5_stack_outer28_stock | 23.64 | 44 | 35.0 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 18 | test5_stack_inner12_stock | 24.76 | 44 | 23.6 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 19 | test5_stack_inner10_stock | 25.79 | 44 | 17.8 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 20 | test5_single_-2.8mm_stock | 26.80 | 44 | 16.7 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 21 | test5_single_+2.8mm_stock | 28.26 | 44 | 43.4 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 22 | test5_single_+0mm_stock | 29.22 | 44 | 13.7 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 23 | test6_CHESS_rect710_mul256_stock | 30.36 | 44 | 24.2 | 43 / 11 / 2000 | ON rect 710 µs / mul 256 / −1400 Hz | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 24 | test6_CHESS_off_stock | 31.34 | 44 | 14.8 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 25 | test6_CHESS_off_extra_stock | 32.78 | 44 | 42.7 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 26 | test6_CHESS_gauss7ms_mul51_stock | 33.87 | 44 | 21.3 | 43 / 11 / 2000 | ON gauss 7 ms / mul 51 / −1400 Hz | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 27 | test7_nav0_stock | 36.06 | 40 | 87.5 ▲ | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 28 | test7_nav1_stock | 36.95 | 44 | 12.9 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 29 | test7_nav2_stock | 37.90 | 44 | 13.2 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 30 | test7_nav2_wide_lowhigh_stock | 38.97 | 44 | 20.1 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 31 | test8_TE_control_b100_x30_d4_stock | 40.24 | 28 | 32.3 | 49 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 32 | test8_TE_control_b300_y35_d4_stock | 41.09 | 28 | 23.3 | 49 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 33 | test8_TE_control_b600_z35_d5_stock | 41.83 | 28 | 16.2 | 49 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 34 | test8_TE_tune_combined_stock | 42.58 | 78 | 17.1 | 49 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 35 | test9_directional_60_stock | 44.24 | 608 | 21.4 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 36 | test10_ADC_off_stock | 54.98 | 68 | 36.6 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 37 | test10_ADC_rect710_mul256_stock | 57.08 | 68 | 58.0 | 43 / 11 / 2000 | ON rect 710 µs / mul 256 / −1400 Hz | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 38 | test11_control_stock | 58.73 | 44 | 30.8 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 39 | test11_ETL32_stock | 59.79 | 28 | 19.9 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 40 | test11_narrowgap02_at1mm_stock | 60.78 | 44 | 30.9 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 41 | test11_TE60_stock | 61.78 | 44 | 15.9 | 60 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 42 | test11_thin08_gap02_stock | 62.79 | 44 | 16.7 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 43 | test11_TR1000_stock | 63.69 | 22 | 10.4 | 43 / 11 / 1000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 44 | test12_combined_thin08_zero_gap_c-08_stock | 64.56 | 18.2 | 30.0 | 60 / 11 / 1300 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 45 | test13_ADC_closing_newrf | 65.39 | 48 | 31.8 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 46 | test13_ADC_closing_stock | 66.48 | 48 | 17.2 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 47 | test13_selected_reference_stock | 68.13 | 44 | 51.3 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |
| 48 | test13_selected_reference_newrf | 69.18 | 44 | 18.6 | 43 / 11 / 2000 | off | 1 / 0 | 594 / 200 / 90 | 30 / −196 |

Flagged gaps: #5 `test4_phase_-2.8mm_ph1` follows the RF screen by 144.8 s, the longest gap of the session; it contains the stock-branch decision, loading the test-4 PPRs and, inferred from the zero-data shell, an abandoned first attempt at the ph0 −2.8-mm PPR. #7 (64.3 s), #16 (62.5 s, between the two high-b scans) and #27 (87.5 s, the test 6 to test 7 transition to nav0) are operator time. No gap exceeds 2.5 min and none is long enough to hold a saved calibration scan. No aborted or re-run acquisition is visible in the start-time sequence.

## Deviations from the planned PPRs

Every embedded protocol was diffed record by record (every `:VAR`, `:VAR_ARRAY` and parameter record, in order; no record is reordered or missing) against its planned PPR, `experiments/2026-10-18_v184_scan_plan_console_fixed/<stem>/<stem>.ppr`, ignoring only scanner bookkeeping (`:AcquisitionStartTime`, `:PerformanceCounterFrequency`, the delay records, `:END`). The adjacent folder `.ppr` is **byte-identical to the planned PPR in all 48 scan folders**, so it is the file that was loaded, not a record of the post-console protocol; the embedded copy is the authority.

**TE, ESP and TR were accepted exactly as planned.** The embedded `te` is 43 ms for every scan except test 8 (all four, 49 ms), `test11_TE60_stock` (60 ms) and `test12_combined_thin08_zero_gap_c-08_stock` (60 ms); ESP is 11 ms throughout; TR is 2000 ms except `test11_TR1000_stock` (1000 ms) and test 12 (1300 ms). TE 43 ms (the plan's local-model minimum) was not raised on the console; TE49 for the mixed packet and its controls, TE60 and TR1300 were also kept, and the four dummy TRs are in every file. Whether the console printed warnings is not recorded. `rfcal`, `p180_scale`, α, `phcor0`, `chem_shift_freq` (−1400 Hz, the seed, in every scan including the CHESS-on ones), the CHESS settings, geometry offsets, FOV and every b-table array equal the plan.

**Only three scalar values changed, each by one DAC count, and all on scans where the plan said the console must confirm the calibration:** `gs_var` −1721 → −1722 on the two 0.8-mm scans (`test11_thin08_gap02_stock`, `test12_…`), and `gp_init_var` −1176 → −1177 on the two ETL32 scans (`test11_ETL32_stock`, `test12_…`). These are console recalculations of the slice-select and phase-encode gradients (0.06% and 0.09%), not operator edits. Console re-serialisation without a value change: **R1** `SMY` rounded to six significant figures (for example 0.0323371059 → 0.0323371); **R2** on single-slice scans the orientation/offset records (`MULTI_ORIENTATION`, `X/Y/Z_ANGLE`, `FOV_READ_OFF`, `FOV_PHASE_OFF`) shrink from three entries to one (all zero). Every embedded protocol also gains the records the planned PPRs lack: `_pts_mask 13`, `_use_pdd 0`, `_pdd_tx_mask 8`, `_pdd_rx_mask 8`, `_ObserveTransmitGain −196`, `_DecoupleTransmitGain −453`, `_ObserveReceiverGain 30`.

| # | Scan | Parameter changes vs planned PPR | Re-serialisation only | TE / ESP / TR as run | Adjacent `.ppr` |
|---:|---|---|---|---|---|
| 1 | test02_stock_E8 | none | R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 2 | test03_pair_E8 | none | R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 3 | test02_stock_E16 | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 4 | test03_pair_E16 | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 5 | test4_phase_-2.8mm_ph1_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 6 | test4_phase_-2.8mm_ph0_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 7 | test4_phase_-1.2mm_ph1_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 8 | test4_phase_-1.2mm_ph0_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 9 | test4_phase_+2.8mm_ph1_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 10 | test4_phase_+2.8mm_ph0_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 11 | test4_phase_+1.2mm_ph1_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 12 | test4_phase_+1.2mm_ph0_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 13 | test4_phase_+0mm_ph1_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 14 | test4_phase_+0mm_ph0_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 15 | test4_highb_-2.8mm_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 16 | test4_highb_+2.8mm_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 17 | test5_stack_outer28_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 18 | test5_stack_inner12_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 19 | test5_stack_inner10_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 20 | test5_single_-2.8mm_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 21 | test5_single_+2.8mm_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 22 | test5_single_+0mm_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 23 | test6_CHESS_rect710_mul256_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 24 | test6_CHESS_off_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 25 | test6_CHESS_off_extra_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 26 | test6_CHESS_gauss7ms_mul51_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 27 | test7_nav0_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 28 | test7_nav1_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 29 | test7_nav2_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 30 | test7_nav2_wide_lowhigh_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 31 | test8_TE_control_b100_x30_d4_stock | none | R1, R2 | 49 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 32 | test8_TE_control_b300_y35_d4_stock | none | R1, R2 | 49 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 33 | test8_TE_control_b600_z35_d5_stock | none | R1, R2 | 49 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 34 | test8_TE_tune_combined_stock | none | R1, R2 | 49 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 35 | test9_directional_60_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 36 | test10_ADC_off_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 37 | test10_ADC_rect710_mul256_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 38 | test11_control_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 39 | test11_ETL32_stock | `gp_init_var` −1176 → −1177 | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: `gp_init_var` |
| 40 | test11_narrowgap02_at1mm_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 41 | test11_TE60_stock | none | R1 | 60 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 42 | test11_thin08_gap02_stock | `gs_var` −1721 → −1722 | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: `gs_var` |
| 43 | test11_TR1000_stock | none | R1 | 43 / 11 / 1000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 44 | test12_combined_thin08_zero_gap_c-08_stock | `gs_var` −1721 → −1722; `gp_init_var` −1176 → −1177 | R1 | 60 / 11 / 1300 (as planned) | = planned PPR; vs embedded: `gs_var`, `gp_init_var` |
| 45 | test13_ADC_closing_newrf | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 46 | test13_ADC_closing_stock | none | R1 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 47 | test13_selected_reference_stock | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |
| 48 | test13_selected_reference_newrf | none | R1, R2 | 43 / 11 / 2000 (as planned) | = planned PPR; vs embedded: R1/R2 only |

The zero-data file `test4_phase_-2.8mm_ph1_stock/…_test4_phase_-2.MRD` is not a scan. Its embedded protocol equals the planned **ph0** −2.8-mm PPR (`v184_phase_on` 0) and differs from its own folder's planned and adjacent ph1 PPR only in that value (see Anomalies).

## Data completeness

Expected raw views follow the plan's contract (PE128: ETL8 nav1 = 136, ETL16 nav1 = 144, ETL32 nav1 = 160, nav0 ETL16 = 128, nav2 ETL16 = 153 with 17 views per segment; PE64 ETL16 nav1 = 80). Every MRD was read with `get_mrd_3d4` and every volume and slice was checked for zero raw views, NaN values and mean magnitude. **All 48 acquisitions have the expected raw-view count, the planned number of volumes (equal to `no_experiments` and to the number of b-table rows) and slices, no all-zero volume or slice, no zero raw view (so no truncated shot or trailing zero lines) and no NaN, with plausible magnitudes** (peak |raw| 2.2×10³ to 6.7×10³; the lowest means are the b1000, thin-slice, TR1000 and combined cases, as expected). Mean |raw| below is the range over volumes × slices.

| # | Scan | Expected views | Actual dims | Volumes (planned / acquired) | Slices (planned / acquired) | Zero views / NaN | Mean \|raw\| range | Recon outputs | `BMatrixSource` |
|---:|---|---:|---|---|---|---|---|---|---|
| 1 | test02_stock_E8 | 136 | 2·1·1·1·136·128 | 2 / 2 | 1 / 1 | 0 / 0 | 23.9–23.9 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix + 2 png pairs + 2 extra | nominal-fallback |
| 2 | test03_pair_E8 | 136 | 2·1·1·1·136·128 | 2 / 2 | 1 / 1 | 0 / 0 | 24.1–24.1 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix + 2 png pairs | nominal-fallback |
| 3 | test02_stock_E16 | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 26.1–26.2 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix + 2 png pairs | nominal-fallback |
| 4 | test03_pair_E16 | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 26.3–26.5 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix + 2 png pairs | nominal-fallback |
| 5 | test4_phase_-2.8mm_ph1_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 18.6–18.8 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix + 2 png pairs | nominal-fallback |
| 6 | test4_phase_-2.8mm_ph0_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 17.7–17.8 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix + 2 png pairs | nominal-fallback |
| 7 | test4_phase_-1.2mm_ph1_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 24.6–24.8 | none | — |
| 8 | test4_phase_-1.2mm_ph0_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 23.9–24.0 | none | — |
| 9 | test4_phase_+2.8mm_ph1_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 17.2–17.8 | none | — |
| 10 | test4_phase_+2.8mm_ph0_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 18.3–18.8 | none | — |
| 11 | test4_phase_+1.2mm_ph1_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 24.3–24.5 | none | — |
| 12 | test4_phase_+1.2mm_ph0_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 24.3–24.6 | none | — |
| 13 | test4_phase_+0mm_ph1_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 26.7–26.7 | none | — |
| 14 | test4_phase_+0mm_ph0_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 26.4–26.6 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix + 2 png pairs | nominal-fallback |
| 15 | test4_highb_-2.8mm_stock | 144 | 1·1·1·1·144·128 | 1 / 1 | 1 / 1 | 0 / 0 | 6.7–6.7 | none | — |
| 16 | test4_highb_+2.8mm_stock | 144 | 1·1·1·1·144·128 | 1 / 1 | 1 / 1 | 0 / 0 | 5.5–5.5 | none | — |
| 17 | test5_stack_outer28_stock | 144 | 2·1·3·1·144·128 | 2 / 2 | 3 / 3 | 0 / 0 | 17.4–26.4 | nii.gz 128×128×3×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 18 | test5_stack_inner12_stock | 144 | 2·1·3·1·144·128 | 2 / 2 | 3 / 3 | 0 / 0 | 20.1–24.0 | nii.gz 128×128×3×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 19 | test5_stack_inner10_stock | 144 | 2·1·3·1·144·128 | 2 / 2 | 3 / 3 | 0 / 0 | 17.5–22.5 | nii.gz 128×128×3×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 20 | test5_single_-2.8mm_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 21.5–22.1 | none | — |
| 21 | test5_single_+2.8mm_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 17.8–18.0 | none | — |
| 22 | test5_single_+0mm_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 26.8–26.8 | none | — |
| 23 | test6_CHESS_rect710_mul256_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 25.5–25.6 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 24 | test6_CHESS_off_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 26.7–26.8 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 25 | test6_CHESS_off_extra_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 26.7–26.7 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 26 | test6_CHESS_gauss7ms_mul51_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 25.9–25.9 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 27 | test7_nav0_stock | 128 | 2·1·1·1·128·128 | 2 / 2 | 1 / 1 | 0 / 0 | 15.5–15.6 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 28 | test7_nav1_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 27.0–27.0 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 29 | test7_nav2_stock | 153 | 2·1·1·1·153·128 | 2 / 2 | 1 / 1 | 0 / 0 | 30.0–30.1 | nii.gz 128×128×1×2 + json/bval/bvec/beff/bmatrix + 2 extra | nominal-fallback |
| 30 | test7_nav2_wide_lowhigh_stock | 153 | 2·1·3·1·153·128 | 2 / 2 | 3 / 3 | 0 / 0 | 6.1–30.1 | none | — |
| 31 | test8_TE_control_b100_x30_d4_stock | 80 | 2·1·1·1·80·128 | 2 / 2 | 1 / 1 | 0 / 0 | 35.3–35.3 | nii.gz 128×64×1×2 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 32 | test8_TE_control_b300_y35_d4_stock | 80 | 2·1·1·1·80·128 | 2 / 2 | 1 / 1 | 0 / 0 | 24.8–24.9 | none | — |
| 33 | test8_TE_control_b600_z35_d5_stock | 80 | 2·1·1·1·80·128 | 2 / 2 | 1 / 1 | 0 / 0 | 14.8–14.8 | none | — |
| 34 | test8_TE_tune_combined_stock | 80 | 7·1·1·1·80·128 | 7 / 7 | 1 / 1 | 0 / 0 | 10.4–42.7 | nii.gz 128×64×1×7 + json/bval/bvec/beff/bmatrix + 1 extra | nominal-fallback |
| 35 | test9_directional_60_stock | 80 | 60·1·3·1·80·128 | 60 / 60 | 3 / 3 | 0 / 0 | 7.9–43.9 | nii.gz 128×64×3×60 + json/bval/bvec/beff/bmatrix | nominal-fallback |
| 36 | test10_ADC_off_stock | 80 | 6·1·3·1·80·128 | 6 / 6 | 3 / 3 | 0 / 0 | 8.5–43.5 | none | — |
| 37 | test10_ADC_rect710_mul256_stock | 80 | 6·1·3·1·80·128 | 6 / 6 | 3 / 3 | 0 / 0 | 4.2–41.6 | none | — |
| 38 | test11_control_stock | 144 | 2·1·3·1·144·128 | 2 / 2 | 3 / 3 | 0 / 0 | 5.8–27.3 | none | — |
| 39 | test11_ETL32_stock | 160 | 2·1·3·1·160·128 | 2 / 2 | 3 / 3 | 0 / 0 | 4.7–28.0 | none | — |
| 40 | test11_narrowgap02_at1mm_stock | 144 | 2·1·3·1·144·128 | 2 / 2 | 3 / 3 | 0 / 0 | 6.0–23.8 | none | — |
| 41 | test11_TE60_stock | 144 | 2·1·3·1·144·128 | 2 / 2 | 3 / 3 | 0 / 0 | 4.2–26.1 | none | — |
| 42 | test11_thin08_gap02_stock | 144 | 2·1·3·1·144·128 | 2 / 2 | 3 / 3 | 0 / 0 | 4.8–21.9 | none | — |
| 43 | test11_TR1000_stock | 144 | 2·1·3·1·144·128 | 2 / 2 | 3 / 3 | 0 / 0 | 4.4–14.9 | none | — |
| 44 | test12_combined_thin08_zero_gap_c-08_stock | 160 | 2·1·3·1·160·128 | 2 / 2 | 3 / 3 | 0 / 0 | 2.4–10.0 | none | — |
| 45 | test13_ADC_closing_newrf | 80 | 4·1·3·1·80·128 | 4 / 4 | 3 / 3 | 0 / 0 | 8.5–44.2 | none | — |
| 46 | test13_ADC_closing_stock | 80 | 4·1·3·1·80·128 | 4 / 4 | 3 / 3 | 0 / 0 | 7.9–43.9 | none | — |
| 47 | test13_selected_reference_stock | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 27.4–27.4 | none | — |
| 48 | test13_selected_reference_newrf | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 / 0 | 27.5–27.6 | none | — |

**Reconstruction outputs (20 of 48 folders).** Auto-reconstruction (NIfTI, JSON/bval/bvec, b-matrix text, and `reconstructed_image_*` / `reordered_log_kspace_*` PNGs where listed) exists for: tests 2/3 E8 and E16 (4); the test-4 scans `+0mm_ph0`, `−2.8mm_ph0` and `−2.8mm_ph1`; the three test-5 stacks (NIfTI/JSON only, no PNG); the four test-6 scans; test-7 nav0, nav1 and nav2 (nav2 also has the per-shot navigator-phase `json`/`npy`); `test8_TE_control_b100_x30_d4` and `test8_TE_tune_combined`; and `test9_directional_60`. No reconstruction outputs exist for the other seven test-4 phase scans, either high-b scan, the three test-5 singles, `test7_nav2_wide_lowhigh`, the b300 and b600 test-8 controls, or tests 10, 11, 12 and 13. Folders with `model_validation.json` / `previous_layout_model_validation.json`: `test02_stock_E8` (both), `test7_nav2_wide_lowhigh_stock` and `test8_TE_tune_combined_stock` (previous-layout only); the "previous layout" files describe the pre-console-order-fix byte layout, not the loaded PPRs. Every sidecar reports `BMatrixSource` **nominal-fallback** ("repo PPL not found for …-1.84.ppl"), so the effective-b model was not applied and `EffectiveBValue` equals the requested b (to 1e-12). The NIfTI shapes agree with the MRD (128 × 128 for PE128, 128 × 64 for PE64, with the acquired slices and volumes and no all-zero volume), and the sidecar b-values (one entry per volume), slice offsets and navigator mode match the embedded protocol.

## Planned durations vs actual

The MRD records only the start of each scan, so per-scan wall time is start-to-start; scan time is the expected duration above. The ledger's "source flow" is `(volumes × shots + 4) × TR` and its "conservative" figure is `volumes × (shots + 4) × TR`. The data support the source-flow formula: the start-to-start intervals of `test8_TE_tune_combined` (99.4 s vs 126 s conservative), `test9_directional_60` (644.6 s vs 1080 s), `test10_ADC_rect710_mul256` (98.8 s vs 108 s) and `test13_ADC_closing_newrf` (65.2 s vs 72 s) are shorter than the conservative duration, so the four dummy TRs are paid once per PPR, not per volume. All 42 ledger scans were acquired, so planned and acquired scan time can be compared directly.

| Group | Scans | Planned scan time, source / conservative (s) | Acquired scan time (s) | Of which not in ledger (s) | Elapsed, first start to next group's start (min) | Non-scan time in window (min) |
|---|---:|---:|---:|---:|---:|---:|
| T2 + T3 (RF screen) | 4 | 240 / 272 | 240 | 0 | 8.10 | 4.10 |
| T4 (phase, high-b) | 12 | 492 / 572 | 492 | 0 | 15.54 | 7.34 |
| T5 (stacks + 3 singles) | 6 | 132 / 156 | 264 | 132 | 6.72 | 2.32 |
| T6 (CHESS) | 4 | 132 / 156 | 176 | 44 | 5.71 | 2.77 |
| T7 (navigators) | 4 | 172 / 204 | 172 | 0 | 4.18 | 1.31 |
| T8 (mixed timing) | 4 | 162 / 234 | 162 | 0 | 4.00 | 1.30 |
| T9 (60-row ADC) | 1 | 608 / 1080 | 608 | 0 | 10.74 | 0.61 |
| T10 (ADC off / on) | 2 | 136 / 216 | 136 | 0 | 3.75 | 1.48 |
| T11 + T12 (stresses) | 7 | 244.2 / 293.4 | 244.2 | 0 | 6.66 | 2.59 |
| T13 (closing, references) | 4 | 92 / 124 | 184 | 92 | 4.52 | 1.45 |
| **Total** | 48 | **2410.2 / 3307.4** (40:10.2 / 55:07.4) | **2678.2** (44:38.2) | **268** | **69.91** | **25.27** |

Planned and acquired scan time for the 42 ledger scans are identical (2410.2 s source flow; the ledger's per-scan `source_flow_seconds` matches the embedded-parameter formula for every one), because no scan's volumes, TR or table length changed. The session spent 268 s on scans outside the ledger (three T5 singles 132 s, T6 off_extra 44 s, test-13 `newrf` reference 44 s and closing 48 s) and **25.3 min** between scans (average 32 s per interval, minimum 10.4 s), mostly console set-up (loading each PPR, naming the file, starting the scan). Against the plan's route (core with allowances 47:21 source / 62:18 conservative, 57:21 / 72:18 with the 10-minute contingency, hard ceiling 75:00 of acquisition): the measured span from the first saved scan to the end of the last, **69.9 min**, is inside the ceiling, but it starts at the first saved scan. The test-1 set-up (cap 5:00), the per-shape CHESS calibrations (cap 2:00) and initialisation are not on the MRD clock, so the full acquisition clock cannot be reconstructed; adding only the 5-min test-1 cap would give 74.9 min. The ledger's `actual_seconds` and the `session_record.csv` time fields were not filled in.

## Anomalies

**1. Second MRD in `test4_phase_-2.8mm_ph1_stock` (`…_test4_phase_-2.MRD`): a never-acquired header shell, not an aborted partial scan.**

| | `FSE-DWI_10-18-2026_v184_test4_phase_-2.8mm_ph1_stock.MRD` | `FSE-DWI_10-18-2026_v184_test4_phase_-2.MRD` |
|---|---|---|
| Size (bytes) | 312 079 | 312 067 (12 bytes shorter: the 13-digit start-time field is the single digit `0`) |
| Header dims (`get_mrd_3d4`, experiments · echoes · slices · views_2 · views · samples) | 2 · 1 · 1 · 1 · 144 · 128 | 2 · 1 · 1 · 1 · 144 · 128 (identical: the full volume is allocated, nothing truncated) |
| `:AcquisitionStartTime` | 4270084303381 (8.10 min, scan #5) | **0** |
| Data | non-zero in both volumes (mean \|raw\| 18.6–18.8, max 6342) | **all zeros**: 288 of 288 raw views zero, max \|raw\| 0, both volumes |
| Embedded `v184_phase_on` | 1 (ph1, as the folder name and planned PPR) | **0** (ph0) |
| Embedded protocol otherwise | equals the planned ph1 −2.8-mm PPR | equals the planned **ph0** −2.8-mm PPR, and the real `test4_phase_-2.8mm_ph0_stock` embedded protocol, in every record except the start time |

Interpretation, from the files only (the console log is not available): the console created a result file for the ph0 −2.8-mm PPR and wrote its header, but the acquisition never started. No start time was stamped and no data arrived, so the zeros are an empty preallocated block, not a transmitted-but-silent scan. The name `…_phase_-2` is the planned name cut at the first `.` of `-2.8mm` (the same truncation as anomaly 2). The ph0 −2.8-mm data were then acquired normally as scan #6 under the full name, after ph1 −2.8 mm (#5); this fits the 144.8-s gap before #5 and the ph1-before-ph0 order of every later pair. The zero file must not be analysed or fed to a folder-wide `*.MRD` glob: it would register as an all-zero ph0 −2.8-mm acquisition. The adjacent `.ppr` in that folder is the ph1 PPR (it matches the real ph1 MRD).

**2. `test4_highb_+2.8mm_stock`: MRD named `FSE-DWI_10-18-2026_v184_test4_highb_+2.MRD`.** The file is complete and valid (b1000 +z, 1 volume, 144 raw views, non-zero, start 22.62 min, scan #16); its embedded protocol equals the planned PPR and the adjacent `.ppr`. Only the file name was cut at the first `.` (`+2.8mm` → `+2`); the sibling `test4_highb_-2.8mm_stock` kept its full name. The folder name is correct and is used as the scan tag.

**3. Empty folders.** `test2_nav1_stock`, `test5_stack_outer12_stock` and `test6_CHESS_extra_off_stock` contain no files and match no PPR in the package (the package has `test7_nav1_stock`, `test5_stack_outer28_stock` and `test6_CHESS_off_extra_stock`). Their surviving directory times (local, 18 October: 11:37:24, 11:45:38 and 11:50:34; every other folder carries a later copy time) are spaced like scan #17 (the stacks), scans #24–#25 (CHESS off / off_extra) and scan #28 (nav1): 13.2 min between the first and last folder, against 13.3 min between #17 and #28. This suggests they were misnamed result folders created for those scans and then abandoned. It is an inference; no planned acquisition is missing because of them.

**4. Reconstruction outputs only partly present** (see Data completeness): 20 of 48 folders. The auto-recon sidecars all fell back to nominal b (no PPL on the reconstruction machine). `test7_nav2_wide_lowhigh_stock`, the multislice nav2 challenge, has no reconstruction, but its raw data are complete (153 views × 3 slices × 2 volumes), so no abort or truncation is visible in the data.

## Not recorded

- **Phantom temperature** and its method, time and location (the plan needs it for any absolute ADC interpretation); phantom T1; tube orientation and placement.
- **Centre frequency, linewidth and shim.** `:OBSERVE_FREQUENCY` is the `"1H 0.0"` placeholder and `rec_freq` is 0 in every MRD; no water frequency, linewidth or oil–water offset was saved.
- **Test-1 and CHESS calibration scans** (scout, spectrum, independent RF calibration, per-shape CHESS calibration): no saved MRD or notes. The measured CHESS carrier did not replace the −1400-Hz seed in any CHESS-on protocol, and `rfcal` 594 / `p180_scale` 200 (the plan's seeds) are unchanged throughout, so no calibrated flip-angle update reached the protocols. TX −196 and RX 30 are the only recorded gains and never changed.
- **Console messages and operator log:** any TE/ESP/TR warnings, compile or load messages, the cause of the missing start time in the zero-data file, why two file names were truncated, and why three folders were left empty.
- **Wall-clock times.** Only the performance-counter start (minutes from the first scan) is available; the counter carries no calendar time. The plan's `actual_seconds` and `session_record.csv` fields are blank.
- **The RF-branch decision after test 3** (stock) and the CHESS-shape choice for test 10 (rect710/mul256): inferred from which PPRs were run; no analysis result or decision text is recorded.
- **Vendor compile/WavEd results and hash checks** (test 0), and console acceptance: `vendor_console_acceptance` is still `NOT_VERIFIED` and `full_mapping_status` still `PENDING_RERUN_AFTER_RECORD_ORDER_FIX` in every `protocol_notes.json`.
- **Effective b** (no PPL on the reconstruction machine) and any later analysis results: this catalogue records acquisition only.

