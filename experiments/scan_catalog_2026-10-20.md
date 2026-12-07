# Scanner experiments — October 20, 2026

All 12 acquisitions that carry an embedded protocol (11 FSE-DWI and 1 lab EPI) were verified using their MRD-embedded PPR (`:PPL` through `:END`), the adjacent PPR, the planned PPRs of the [20 October in-vivo plan package](2026-10-20_invivo_full_scan/README.md) ([manifest](2026-10-20_invivo_full_scan/manifest.json) and each PPR's `acquisition_rows.csv`), the raw k-space read with `get_mrd_3d4`, and the NIfTI, JSON, bval and bvec sidecars where they exist. Two vendor-reconstructed anatomical NIfTIs (T1 and T2) have no MRD or PPR and are described from their headers only. Scans are listed in actual acquisition order, taken from the embedded `:AcquisitionStartTime` (100-ns ticks; `:PerformanceCounterFrequency` is 10 000 000 in all 12 MRDs, so the FSE and EPI scans share one clock). Embedded metadata takes precedence where files differ. Every file in the 20 October folders has the same file-system time (17:25 on 20 October); that is a copy time, not an acquisition time. Image-quality results (ghosting, SNR and similar) are not part of this catalogue; the [analysis report](../docs/physical_scanner_experiments_2026-10-20.md) covers them.

**What ran.** 11 FSE-DWI scans and 1 EPI scan, in this order: test0, test0b, test0c, test0d, test0e, test0f, test1, **EPI test0**, test0g, test0h, test0i, test2. From the first start to the model end of test2 the session spans **84.5 min**; the scan time is about **18.0 min** (using the 70 s of data actually present in test1 and, inferred, 144 s for the EPI), and the remaining 66.5 min is the gaps between scans. The FSE scans fall into four groups. (1) The *test0 series* (test0, test0c, test0d, test0e, test0f): five-slice, 1.5-mm, 40-mm-FOV scans with two volumes each, b0 at Δ15 ms and b6000 at Δ45 ms; each is the planned 400-row table with `no_experiments` and `no_diff_acq` cut to 2 and the geometry replaced. test0 and test0c have identical embedded protocols (slices −5, −2, 0, 2, 5 mm), as do test0d and test0e (−6, −3, 0, 3, 6 mm); test0f repeats test0d/e with the receiver gain raised from 30 to 180. (2) test0b, a v1.83 scan (ETL 8, TE 44 ms, 35-mm FOV, three 1-mm slices at ±1.2 mm, b10 and b6000 along +x). (3) test1, the planned 400-row protocol loaded with a one-slice geometry and **stopped during its fourth volume**: 3 complete volumes, 64 of the 144 raw views of volume 4, and volumes 5–400 empty. (4) The in-vivo timing and direction tests test0g, test0h and test0i, and the single-echo test2 (one 2-mm slice each; TE 54, 54, 34 and 34 ms). The lab EPI (three 2-mm slices, b0 and b6000, TE 32 ms, TR 3000 ms) ran between test1 and test0g. The two vendor anatomical series (T1 and T2, five slices at 3-mm spacing) have no recorded time.

**Not acquired.** The planned 400-volume protocol was never completed, neither short offset-check PPR (`…_offset_check_ph0`, `…_offset_check_ph1`) was run, and no scan used the planned seven 1-mm slices at −6 … +6 mm (2-mm pitch). No scan has `v184_phase_on` 1; every v1.84 scan has it 0. No b1000 or b2500 volume was acquired anywhere, and the only b4000 data are the partial fourth volume of test1. There is no reconstruction of test1 (MRD and PPR only). No scan note, animal record or console log was saved.

**Anomalies (details in the Anomalies section).** (1) test1 was stopped after 3 complete volumes plus 64 of 144 raw views of the fourth (volume index 3); `oct20_common.acquired_volumes` returns only the 3 complete volumes and `oct20_common.partial_volumes` flags index 3 as partial. (2) `FSE-DWI_10-20-2026_v184_test0c/` also contains a second MRD, `…_v184_test0.MRD`, and a complete set of test0 sidecars, all byte-identical to the files in the test0 folder. (3) The folder `FSE-DWI_10-20-2026_v183_test0b/` holds files named `…_v184_test0b.*`; the embedded PPL is v1.83. (4) test0b was run with `v183_phmode` 1 and `v183_phcal` 530, the only nonzero phase-mode setting of the day. (5) The receiver gain was not held fixed: 30, 180, 30, 30, 30, then 180 from test0f. (6) The adjacent PPRs of test0c and test1 disagree with their embedded protocols (slice offsets, number of slices). (7) The test0 and test0c slice offsets (−5, −2, 0, 2, 5 mm) disagree with the 3-mm `SLICE_SEPARATION` record. (8) The test2 JSON reports `PEOrder` 1 while the embedded `PE_order` is 5. (9) EPI `btable.txt` holds zeros only, and the EPI FOV is 35 mm against 40 mm for the FSE scans. (10) test0g and test0h store a b6000 direction of norm 0.982, not 1.

**Sample and common settings.** In-vivo rat brain; nothing else about the animal, anaesthesia, coil, temperature, shim or centre frequency was recorded (`:OBSERVE_FREQUENCY` is the `"1H 0.0"` placeholder and `rec_freq` is 0 in all 12 MRDs). Gating is off (`gating` 0) in every scan. All FSE scans except test0b use the stock v1.84 PPL `G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl`; test0b embeds `G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl`; the EPI embeds `G:\J_Figger\epidw_509_SH_MAZ04.ppl`. Common FSE settings: 128 read samples at 25 µs dwell (40 kHz, 312.5 Hz per pixel), 128 imaging phase-encode lines, one average, four `no_disacq` dummy TRs, b-input mode 1, ESP 11 ms, FOV 40 mm (35 mm in test0b), δ = 5 ms (4 ms in test0b), global Δ 30 ms with a per-row Δ in every v1.84 table, centric order (`PE_order` 1; 5 in test2), crusher −8223 and diffusion crusher −5482 DAC, `rfnum` 1, `rfcal` 594, α 90, `p180_scale` 200 (185 in test0b), `phcor0` 0, zero in-plane FOV offsets and zero orientation angles. TX gain is −202 and decoupler gain −453 in all 12 scans; RX gain is 30 or 180 (below). The planned PPRs carry no gain records, so gains come from the MRDs only. Directions are in the scanner logical axes as stored (x = read, y = phase, z = slice), written ×1000 in the PPR and divided by 1000 here.

## Protocol identity

Scans are numbered in acquisition order. Volumes are the embedded `no_experiments` / the volumes whose raw data are complete. The b rows are the first `no_diff_acq` rows of the embedded `acq_b`, `acq_x/y/z` and `acq_deltas` arrays (b in s/mm²; direction x, y, z as stored/1000; Δ/δ in ms). v1.83 has no per-row Δ, so test0b uses the global Δ 30 / δ 4 ms. The purpose column is **inferred** from the embedded values and the file names; no scan note exists.

| # | Scan | PPL | Volumes | b rows (direction; Δ/δ) | Inferred purpose |
|---:|---|---|---|---|---|
| 1 | [test0](FSE-DWI_10-20-2026_v184_test0/) | 1.84 | 2 / 2 | b0 (1, 0, 0) Δ15/δ5; b6000 (−0.774, −0.191, 0.604) Δ45/δ5 | Five-slice b0 + b6000 pair at the shortest and longest planned Δ (rows 1–2 of the planned table); slices −5, −2, 0, 2, 5 mm; RX 30 |
| 2 | [test0b](FSE-DWI_10-20-2026_v183_test0b/) | 1.83 | 2 / 2 | b10 (1, 0, 0) Δ30/δ4; b6000 (1, 0, 0) Δ30/δ4 | v1.83 reference: equal to the 12 October scan F (3 slices ±1.2 mm, `v183_phmode` 1, `v183_phcal` 530) except for an added b6000 +x volume and the gains |
| 3 | [test0c](FSE-DWI_10-20-2026_v184_test0c/) | 1.84 | 2 / 2 | as test0 | Repeat of test0 (embedded protocols identical) |
| 4 | [test0d](FSE-DWI_10-20-2026_v184_test0d/) | 1.84 | 2 / 2 | as test0 | Same rows as test0 with slices at −6, −3, 0, 3, 6 mm |
| 5 | [test0e](FSE-DWI_10-20-2026_v184_test0e/) | 1.84 | 2 / 2 | as test0 | Repeat of test0d (embedded protocols identical) |
| 6 | [test0f](FSE-DWI_10-20-2026_v184_test0f/) | 1.84 | 2 / 2 | as test0 | test0d/e geometry repeated at RX 180 (only the gain differs) |
| 7 | [test1](FSE-DWI_10-20-2026_v184_test1/) | 1.84 | 400 / 3 (+1 partial) | 400 rows equal to the planned table (below); rows 1–4: b0 (1, 0, 0) Δ15; b6000 (−0.774, −0.191, 0.604) Δ45; b6000 (0.582, 0.258, 0.771) Δ35; b4000 (−0.685, 0.548, 0.479) Δ25, all δ5 | Attempt at the planned full protocol with a single 1.5-mm slice at z = 0; stopped during volume 4 |
| 8 | [EPI test0](EPI-DWI_10-20-2026_test0/) | `epidw_509_SH_MAZ04` | 2 b-steps (3 raw experiments) / 3 | b0 (0, 0, 0); b6000 (−0.082, 0.921, 0.382); Δ20/δ4 | Lab EPI with b0 and b6000; its b6000 direction is reused by test0i and test2 |
| 9 | [test0g](FSE-DWI_10-20-2026_v184_test0g/) | 1.84 | 2 / 2 | b0 (1, 0, 0) Δ40/δ5; b6000 (−0.774, 0, 0.604) Δ40/δ5 | Timing like the 12 October scan iF (TE 54, TR 3000, 2-mm slice, Δ40) with δ5; b6000 direction is the test0 direction with the y component removed |
| 10 | [test0h](FSE-DWI_10-20-2026_v184_test0h/) | 1.84 | 2 / 2 | as test0g | test0g at TR 2000 (the only embedded difference) |
| 11 | [test0i](FSE-DWI_10-20-2026_v184_test0i/) | 1.84 | 2 / 2 | b0 (1, 0, 0) Δ20/δ5; b6000 (−0.082, 0.921, 0.382) Δ20/δ5 | TE 34, Δ20, TR 3000; b6000 direction equal to the EPI b6000 direction |
| 12 | [test2](FSE-DWI_10-20-2026_v184_test2/) | 1.84 | 1 / 1 | b6000 (−0.082, 0.921, 0.382) Δ20/δ5 | Single-echo version of the test0i b6000 row (ETL 1, no navigator, 128 excitations) |

Direction norms (|d| = √(x²+y²+z²)/1000 of the stored integers): 1.000 for every b0/b10 row and for test0b; 1.0002 for the (−0.774, −0.191, 0.604) rows; 1.0004 for the (−0.082, 0.921, 0.382) rows; **0.982 for the (−0.774, 0, 0.604) row of test0g and test0h** (|d|² 0.964; the v1.84 PPL accepts 0.95 … 1.05 and does not renormalise). The sidecar `bvec` files are renormalised to unit length. The b0 row of every v1.84 scan carries the nominal direction (1, 0, 0) (a literal zero row is rejected by the PPL), but the reconstruction writes (0, 0, 0) to the `bvec` of b = 0 volumes.

### Geometry and readout

Slices are the z column of the embedded `FOV_OFFSETS` (mm). Nominal gap is the edge-to-edge distance between neighbouring slices from that table; the slice-profile tails are not modelled. The PPL positions slices from `FOV_SLICE_OFF` (DAC), not from the `SLICE_SEPARATION` record. Raw dims are experiments · echoes · slices · views_2 · views · samples from the MRD header.

| # | Scan | Slices z (mm) | Thickness / nominal gap (mm) | `SLICE_SEPARATION` record (mm) | ETL (`views_per_seg`) | nav_on | `PE_order` | Raw views (dims) | FOV / matrix / bandwidth |
|---:|---|---|---|---|---:|---:|---:|---|---|
| 1 | test0 | −4.99875, −2, 0, 2, 4.99875 (DAC −1333, −533, 0, 533, 1333) | 1.5 / 1.50, 0.50, 0.50, 1.50 (pitch 2.999, 2, 2, 2.999) | 3 (**disagrees**) | 16 | 1 | 1 | 144 (2·1·5·1·144·128) | 40 mm; 128 × 128; 40 kHz |
| 2 | test0b | −1.2, 0, 1.2 (DAC −480, 0, 480) | 1 / 0.2 | 1.2 | 8 | 1 | 1 | 136 (2·1·3·1·136·128) | 35 mm; 128 × 128; 40 kHz |
| 3 | test0c | as test0 | as test0 | 3 (**disagrees**) | 16 | 1 | 1 | 144 (2·1·5·1·144·128) | 40 mm; 128 × 128; 40 kHz |
| 4 | test0d | −6, −3, 0, 3, 6 (DAC −1600, −800, 0, 800, 1600) | 1.5 / 1.5 | 3 | 16 | 1 | 1 | 144 (2·1·5·1·144·128) | 40 mm; 128 × 128; 40 kHz |
| 5 | test0e | as test0d | as test0d | 3 | 16 | 1 | 1 | 144 (2·1·5·1·144·128) | 40 mm; 128 × 128; 40 kHz |
| 6 | test0f | as test0d | as test0d | 3 | 16 | 1 | 1 | 144 (2·1·5·1·144·128) | 40 mm; 128 × 128; 40 kHz |
| 7 | test1 | 0 | 1.5 / — | 3 (one slice) | 16 | 1 | 1 | 144 (400·1·1·1·144·128) | 40 mm; 128 × 128; 40 kHz |
| 8 | EPI test0 | −2.2, 0, 2.2 (DAC −440, 0, 440) | 2 / 0.2 | 0.2 (a gap, not a pitch; the pitch is 2.2) | n/a (1) | 1 | n/a | 16 views × 1344 samples (3·1·3·1·16·1344) | 35 mm; vendor image 256 × 128; 200 kHz (5 µs dwell) |
| 9 | test0g | 0 | 2 / — | 3 (one slice) | 16 | 1 | 1 | 144 (2·1·1·1·144·128) | 40 mm; 128 × 128; 40 kHz |
| 10 | test0h | 0 | 2 / — | 3 (one slice) | 16 | 1 | 1 | 144 (2·1·1·1·144·128) | 40 mm; 128 × 128; 40 kHz |
| 11 | test0i | 0 | 2 / — | 3 (one slice) | 16 | 1 | 1 | 144 (2·1·1·1·144·128) | 40 mm; 128 × 128; 40 kHz |
| 12 | test2 | 0 | 2 / — | 3 (one slice) | 1 | 0 | 5 (single echo) | 128 (1·1·1·1·128·128) | 40 mm; 128 × 128; 40 kHz |

For nav_on 1 the 144 raw views are one 16-echo volume-navigator train followed by 8 imaging shots of 16 echoes; test0b has 8 + 16 shots of 8 echoes (136 views); test2 has 128 single-echo excitations and no navigator. The `SLICE_SEPARATION` DAC value is 2140 for the 1.5-mm scans, 1605 for the 2-mm scans and 1284 for test0b; with the thickness known it follows the mm value, so it is a record of the typed pitch and not an independent position.

## Chronology, timing, contrast and gains

Expected duration is `(volumes × shots + no_disacq) × TR`, with shots = 128/ETL + 1 for nav 1 (9 for ETL 16, 17 for ETL 8) and 128 for test2 (nav 0, ETL 1); the four dummy TRs are paid once per scan. **Gap** is the next scan's start minus this scan's start minus its expected duration; no gap is negative, so no scan started before the previous one could have finished. The smallest gap is 50.5 s (test0f to test1). Minutes are from the first scan (test0).

| # | Scan | Start (min) | Expected duration (s) | Gap to next start (s) | TE / ESP / TR (ms) | CHESS (shape / multiplier / frequency) | `v184_phase_on` / `phcor0` / `v183_phmode` / `v183_phcal` | `rfcal` / `p180_scale` / α | `slice_interleave` | RX / TX gain |
|---:|---|---:|---:|---:|---|---|---|---|---:|---|
| 1 | test0 | 0.00 | 44 | 402.0 | 59 / 11 / 2000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 2 | 30 / −202 |
| 2 | test0b | 7.43 | 76 | 166.8 | 44 / 11 / 2000 | off | n/a (v1.83) / 0 / **1 / 530** | 594 / 185 / 90 | 1 | 180 / −202 |
| 3 | test0c | 11.48 | 44 | 139.3 | 59 / 11 / 2000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 2 | 30 / −202 |
| 4 | test0d | 14.53 | 44 | 148.8 | 59 / 11 / 2000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 2 | 30 / −202 |
| 5 | test0e | 17.75 | 44 | 351.4 | 59 / 11 / 2000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 2 | 30 / −202 |
| 6 | test0f | 24.34 | 44 | 50.5 | 59 / 11 / 2000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 2 | 180 / −202 |
| 7 | test1 | 25.91 | 7208 for 400 volumes; 80 for the 4 volumes with data; 70 for the data present | 200.0 (270.0 start to start) | 59 / 11 / 2000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 1 | 180 / −202 |
| 8 | EPI test0 | 30.41 | 144 (inferred, below) | 545.3 (689.3 start to start; inferred) | 32 / n/a / 3000 | ON 710 µs / mul 310 / −1400 Hz (no shape flag in the EPI PPL; rect inferred) | n/a | 594 / 200 / 90 | 3 | 180 / −202 |
| 9 | test0g | 41.90 | 66 | 189.5 | 54 / 11 / 3000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 1 | 180 / −202 |
| 10 | test0h | 46.16 | 44 | 1333.1 | 54 / 11 / 2000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 1 | 180 / −202 |
| 11 | test0i | 69.11 | 66 | 460.9 | 34 / 11 / 3000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 1 | 180 / −202 |
| 12 | test2 | 77.89 | 396 | — | 34 / 11 (unused, ETL 1) / 3000 | ON rect 710 µs / mul 256 / −1400 Hz | 0 / 0 / 0 / 0 | 594 / 200 / 90 | 1 | 180 / −202 |

All CHESS-on FSE scans have `chess_gauss` 0 (rectangular), `t_chess` 710 µs, `chess_mul` 256, `chem_shift_freq` −1400 Hz, CHESS crusher 1000 µs / 6000 DAC; test0b has `chess_on` 0 (its stored `chess_mul` is 294). The EPI stores `chess_mul` 310, `tcrush_chess` 3000 µs and `gs_chess_amp` 8000. For all v1.84 scans `v184_phase_bias` 12 and `v184_phase_slope` −210 are stored but inactive (`v184_phase_on` 0). The EPI expected duration is the PPL's own duration printout, `TR × segments × slice batches × averages × experiments` = 3 s × 16 × 1 × 1 × 3 (a single slice batch because `batch_slices` 0 is set to `no_slices`); the four discarded acquisitions are not included, and this formula has not been checked against the data, so the 144 s and the 545 s gap are inferred.

**Gains.** RX gain is 30 for test0, test0c, test0d and test0e and 180 for test0b, test0f, test1, the EPI, test0g, test0h, test0i and test2; it changes at test0b (30 → 180), test0c (180 → 30) and test0f (30 → 180). TX gain (−202) and decoupler gain (−453) are constant. The gain changes are not recorded in any PPR. **Gaps.** The longest gap is 1333 s (22.2 min) between test0h and test0i; the next longest are 402 s after test0, 351 s after test0e and, inferred, 545 s after the EPI. Nothing in the files says what happened in these intervals (the vendor T1/T2 series, shimming and calibration are possible but unrecorded); test1 stopped about 70 s into its run (inferred) and the EPI started 270 s after it.

### test0-series repeats: embedded differences

All 176 header records (every `:VAR`, `:VAR_ARRAY` and parameter record; the record sets and their order are identical across the five scans, and the start time, the six zero delay records and `:PerformanceCounterFrequency` are bookkeeping) were compared for test0, test0c, test0d, test0e and test0f. **Only three records differ**, plus the start time:

| Embedded record | test0 | test0c | test0d | test0e | test0f |
|---|---|---|---|---|---|
| `FOV_SLICE_OFF` (DAC) | −1333, −533, 0, 533, 1333 | −1333, −533, 0, 533, 1333 | −1600, −800, 0, 800, 1600 | −1600, −800, 0, 800, 1600 | −1600, −800, 0, 800, 1600 |
| `FOV_OFFSETS` z (mm) | −4.99875, −2, 0, 2, 4.99875 | −4.99875, −2, 0, 2, 4.99875 | −6, −3, 0, 3, 6 | −6, −3, 0, 3, 6 | −6, −3, 0, 3, 6 |
| `_ObserveReceiverGain` | 30 | 30 | 30 | 30 | 180 |
| `:AcquisitionStartTime` (bookkeeping) | 6135644626713 | 6142532528098 | 6144365394590 | 6146293409677 | 6150247166145 |

Everything else (TE 59, ESP 11, TR 2000, thickness 1.5 mm, `SLICE_SEPARATION` 3 mm / 2140 DAC, 5 slices, interleave 2, rows 1–2 of the table, `no_diff_acq` 2, CHESS, phase controls, TX −202, decoupler −453) is the same. test0 = test0c and test0d = test0e are exact embedded repeats; test0d → test0f differs only in RX gain; test0c → test0d differs only in the slice offsets. The raw data of the repeats are different acquisitions (the MRD hashes differ).

### test0 series versus the planned full PPR

Every test0-series header still contains the **complete planned 400-row table**: `acq_b`, `acq_x/y/z` and `acq_deltas` hold the planned values in rows 3–400 (zero elements differ from the plan), and only the first two rows are used (`no_diff_acq` 2, `no_experiments` 2). Rows 1–2 are the planned rows 1 and 2: b0 (1, 0, 0) Δ15 and b6000 (−0.774, −0.191, 0.604) Δ45. The same holds for test0g, test0h and test0i (rows 3–400 equal to the plan; rows 1–2 edited) and for test2 (row 1 edited; row 2 still holds the test0i b6000 row, rows 3–400 equal to the plan). This indicates that every v1.84 scan of the day was made by editing the planned full PPR at the console (inferred). `acq_small_deltas` and `acq_grad` are all zero in every v1.84 scan, so δ comes from the global `sm_delta` 5000 µs and the b-value input mode 1 sets the gradient.

## Planned package versus acquisition

The package defines three PPRs, all v1.84 stock with TE 59 / ESP 11 / TR 2000 ms, ETL 16 with the navigator, 144 raw views, δ 5 ms, a 40-mm FOV, seven 1-mm slices at −6, −4, −2, 0, 2, 4, 6 mm (2-mm pitch, 1-mm nominal gap), CHESS rectangular 710 µs / mul 256 / −1400 Hz, `v183_phmode` 0, `v183_phcal` 0 and `phcor0` 0.

| Planned PPR | Content | Acquired as planned? | Evidence |
|---|---|---|---|
| `FSE-DWI_10-20-2026_v184_full_D15-45_d5_N24_7sl_pitch2p0` (on disk as `FSE-DWI_10-20-2026_v184_test0.ppr`; sha256 779e96e9… equals the manifest hash) | 400 rows: b0 ×16 (four per Δ, one every 25 rows) and 24 directions at each of b1000, b2500, b4000, b6000 for each of Δ15, 25, 35, 45 ms; `v184_phase_on` 0; 7208 s (2:00:08) | **No.** Only test1 carries the 400-row table; it ran with one slice and stopped during volume 4 | test1 rows and order equal `acquisition_rows.csv` exactly; geometry differs; 3.4 volumes acquired |
| `…_offset_check_ph0` | 8 rows (b0 +x and b1000 +z at each Δ), `v184_phase_on` 0, 152 s | **No** | No embedded protocol has 8 volumes, a b1000 row or seven slices |
| `…_offset_check_ph1` | same 8 rows, `v184_phase_on` 1 | **No** | No v1.84 embedded protocol has `v184_phase_on` 1 (all 10 v1.84 FSE scans have 0; test0b and the EPI have no such field) |

Closest matches: test1 for the full PPR (identical table, TE/ESP/TR, ETL, navigator, CHESS, δ, phase controls and FOV, but one 1.5-mm slice at z = 0 instead of seven 1-mm slices, `slice_interleave` 1 instead of 2); no scan resembles either offset-check PPR except through the shared table prefix. The test0 series is therefore the "ad-hoc 2-volume b0/b6000" protocol set, derived from rows 1–2 of the full PPR.

**Embedded protocol versus the planned full PPR, record by record** (ignoring the bookkeeping records):

| # | Scan | Table rows used | Slice geometry (plan: 7 slices, 1 mm, record 2 mm, interleave 2) | TE / TR (plan 59 / 2000) | Other differences |
|---:|---|---|---|---|---|
| 1 | test0 | rows 1–2 of 400 (identical to plan rows 1–2) | 5 slices as in the identity table, 1.5 mm (`gs_var` −918), record 3 mm, interleave 2 | as plan | `SMX`, `SMY` re-serialised (see below); 7 scanner records added |
| 2 | test0b | — | v1.83, not comparable with the v1.84 package | 44 / 2000 | different PPL, FOV 35, ETL 8, CHESS off, v1.83 phase fields, `p180_scale` 185 |
| 3 | test0c | as test0 | as test0 | as plan | as test0 |
| 4 | test0d | as test0 | −6 … 6 mm at 3-mm pitch | as plan | as test0 |
| 5 | test0e | as test0 | as test0d | as plan | as test0 |
| 6 | test0f | as test0 | as test0d | as plan | as test0 |
| 7 | test1 | all 400 rows (identical, same order, tails zero) | 1 slice at 0, 1.5 mm, record 3 mm, interleave 1 | as plan | `no_experiments` 400 and `no_diff_acq` 400 as plan |
| 8 | EPI | — | not applicable | 32 / 3000 | different PPL |
| 9 | test0g | rows 1–2 edited: Δ40, Δ40; row 2 direction (−0.774, 0, 0.604) | 1 slice at 0, 2 mm (`gs_var` −688), record 3 mm (1605 DAC), interleave 1 | 54 / 3000 | as test0 |
| 10 | test0h | as test0g | as test0g | 54 / 2000 | as test0 |
| 11 | test0i | rows 1–2 edited: Δ20, Δ20; row 2 direction (−0.082, 0.921, 0.382) | as test0g | 34 / 3000 | as test0 |
| 12 | test2 | row 1 only: b6000 (−0.082, 0.921, 0.382) Δ20 | as test0g | 34 / 3000 | `NO_VIEWS` 128, `VIEWS_PER_SEGMENT` 1, `nav_on` 0, `PE_order` 5, `SMY` 0.0251511 and `gp_init_var` −824 (the planned 0.028295 and −927 scaled by 128/144) |

Console re-serialisation in every v1.84 scan: `SMX` 0.03929736 → 0.0392986 and `SMY` 0.02829410 → 0.028295 (both +0.003%); the multi-entry orientation and offset records (`MULTI_ORIENTATION`, `X/Y/Z_ANGLE`, `FOV_READ_OFF`, `FOV_PHASE_OFF`) shrink to the number of slices (all zero). Every embedded protocol also gains seven records the planned PPRs lack: `_pts_mask 13`, `_use_pdd 0`, `_pdd_tx_mask 8`, `_pdd_rx_mask 8`, `_ObserveTransmitGain`, `_DecoupleTransmitGain`, `_ObserveReceiverGain`.

### test1: the attempted full protocol

The embedded test1 protocol equals the planned full PPR in the 400-row table, its order, and every record other than the geometry. The 400 rows contain, per b and Δ (ms):

| b (s/mm²) | Δ15 | Δ25 | Δ35 | Δ45 | Total |
|---:|---:|---:|---:|---:|---:|
| 0 | 4 | 4 | 4 | 4 | 16 |
| 1000 | 24 | 24 | 24 | 24 | 96 |
| 2500 | 24 | 24 | 24 | 24 | 96 |
| 4000 | 24 | 24 | 24 | 24 | 96 |
| 6000 | 24 | 24 | 24 | 24 | 96 |

The b0 rows are rows 1, 26, 51, …, 376 (every 25th), Δ15 for rows 1–76, Δ25 for 101–176, Δ35 for 201–276 and Δ45 for 301–376. There are 24 distinct directions per nonzero shell (the same 24-direction set at each b); every row has |d| between 0.9995 and 1.0006; δ is 5 ms in all rows. The four rows that have data:

| Row (volume) | b | Direction (x, y, z) | Δ/δ (ms) | Raw views present |
|---:|---:|---|---|---|
| 1 (volume 1) | 0 | (1, 0, 0) | 15/5 | 144 of 144 |
| 2 (volume 2) | 6000 | (−0.774, −0.191, 0.604) | 45/5 | 144 of 144 |
| 3 (volume 3) | 6000 | (0.582, 0.258, 0.771) | 35/5 | 144 of 144 |
| 4 (volume 4) | 4000 | (−0.685, 0.548, 0.479) | 25/5 | **64 of 144** (views 0–63 contiguous) |

The MRD is allocated for 400 volumes (59 004 944 bytes). Volume 4 holds the 16-echo navigator train (views 0–15) and the first three of the eight imaging shots (views 16–63); views 64–143 and everything in volumes 5–400 (maximum |raw| 0) are zero. Of the 57 600 raw views, 496 are nonzero (3 × 144 + 64). The expected duration of the four volumes is (4 × 9 + 4) × 2 s = 80 s; the data present correspond to 4 dummy TRs, 27 shots for volumes 1–3 and 4 shots of volume 4, 35 TRs = 70 s, so the acquisition was interrupted about 70–72 s after it started (inferred), and the next scan (the EPI) started 270 s after test1 did. The cause of the stop is not recorded. In `oct20_common`, `acquired_volumes('test1')` is True for volume indices 0–2 only and `partial_volumes('test1')` is True for index 3 only (no other scan has a partial volume); a plain nonzero-sample test per volume would wrongly count index 3 as acquired. Volumes here are numbered from 1 (index + 1). test1 has no sidecars, NIfTI or PNGs.

## Sidecars and reconstruction outputs

NIfTI shape is read × phase × slices × volumes. Every sidecar JSON reports `BMatrixSource` **nominal-fallback** ("repo PPL not found for …-1.84.ppl", or …-1.83.ppl for test0b), `BMatrixCalibrationApplied` false, and an `EffectiveBValue` equal to the requested b (to 2×10⁻¹²); `_beff.bval` equals `.bval` in every folder, and the `_bmatrix.txt` of each nonzero-b volume is b·d·dᵀ in logical axes (trace equal to b). The JSON `bval_s_per_mm2`, `BigDeltaByVolume_ms`, `SmallDeltaByVolume_ms`, `SliceOffsets_mm` and `NavigatorMode` equal the embedded `acq_b`, `acq_deltas`, δ, `FOV_OFFSETS` z column and `nav_on` in every folder, the `bvec` equals the embedded direction normalised to unit length (no axis permutation or sign flip; b = 0 volumes written as (0, 0, 0)), and all NIfTI volumes are nonzero.

| # | Scan | NIfTI shape; voxel (mm) | Auto-reconstruction PNGs | Sidecar notes |
|---:|---|---|---|---|
| 1 | test0 | 128 × 128 × 5 × 2; 0.3125 × 0.3125 × 2.4994 | none | JSON `SliceSpacing_mm` 2.499375 is the mean of the uneven offsets (record 3; actual pitch 2.999, 2, 2, 2.999); the NIfTI affine places the slices uniformly from −4.99875 mm |
| 2 | test0b | 128 × 128 × 3 × 2; 0.2734 × 0.2734 × 1.2 | none | `bvec` (1, 0, 0) for both volumes; b-matrix diagonal only |
| 3 | test0c | 128 × 128 × 5 × 2; as test0 | none | Own sidecars equal test0's JSON, bvec, bval and b-matrix byte for byte; the NIfTI data differ. The folder also holds the seven test0 files (below) |
| 4 | test0d | 128 × 128 × 5 × 2; 0.3125 × 0.3125 × 3.0 | none | JSON identical to test0e and test0f |
| 5 | test0e | 128 × 128 × 5 × 2; 0.3125 × 0.3125 × 3.0 | none | as test0d |
| 6 | test0f | 128 × 128 × 5 × 2; 0.3125 × 0.3125 × 3.0 | none | as test0d |
| 7 | test1 | none | none | MRD and PPR only |
| 8 | EPI test0 | `_o.nii.gz` 256 × 128 × 3 × 2 (float64); 0.1367 × 0.2734 × 2.2 | none | No JSON, bval or bvec; vendor `btable.txt` (zeros only) |
| 9 | test0g | 128 × 128 × 1 × 2; 0.3125 × 0.3125 × 2.0 | 4: `reconstructed_image_exp_{1,2}_slice_1.png`, `reordered_log_kspace_exp_{1,2}_slice_1.png` | `bvec` (−0.788364, 0, 0.615209) is the renormalised direction |
| 10 | test0h | 128 × 128 × 1 × 2; 0.3125 × 0.3125 × 2.0 | 4 (same names) | as test0g |
| 11 | test0i | 128 × 128 × 1 × 2; 0.3125 × 0.3125 × 2.0 | 4 (same names) | |
| 12 | test2 | 128 × 128 × 1 × 1; 0.3125 × 0.3125 × 2.0 | 2: `reconstructed_image_exp_1_slice_1.png`, `reordered_log_kspace_exp_1_slice_1.png` | JSON `PEOrder` is 1; the embedded `PE_order` is 5 and `NavigatorMode` 0 |

Auto-reconstruction PNGs exist only for test0g, test0h, test0i and test2. In every JSON the scalar `BigDelta_ms` is the global 30 ms (test0b: 30 ms is also the real value); for the v1.84 scans the per-row Δ is in `BigDeltaByVolume_ms`. For single-slice scans `SliceSpacing_mm` equals the slice thickness (2.0), not the 3-mm `SLICE_SEPARATION` record.

**Duplicate files in `FSE-DWI_10-20-2026_v184_test0c/`.** Seven files named `FSE-DWI_10-20-2026_v184_test0.{MRD,bval,bvec,json,nii.gz}`, `…_test0_beff.bval` and `…_test0_bmatrix.txt` are byte-identical to the files of the same names in `FSE-DWI_10-20-2026_v184_test0/` (md5 of the MRD 6c8f26b2bf7d9d5689e5678487a359e4, which differs from the real test0c MRD, ed48b70624c1fb2cf89f90357694e685). They are a copy of test0, not a separate acquisition. The test0c folder contains no `test0.ppr`.

## Data completeness

Every MRD was read with `get_mrd_3d4`. Expected raw views follow the contract (nav 1: 128/ETL shots × ETL + ETL navigator views: ETL 16 → 144, ETL 8 → 136; nav 0 ETL 1 → 128). No scan has NaN values. Mean |raw| is the range over the complete volume × slice blocks (a plausibility check only).

| # | Scan | Expected views | Dims | Volumes (embedded / complete) | Slices | Zero views | Mean \|raw\| range |
|---:|---|---:|---|---|---|---|---|
| 1 | test0 | 144 | 2·1·5·1·144·128 | 2 / 2 | 5 / 5 | 0 of 1440 | 0.76–2.65 |
| 2 | test0b | 136 | 2·1·3·1·136·128 | 2 / 2 | 3 / 3 | 0 of 816 | 4.71–13.37 |
| 3 | test0c | 144 | 2·1·5·1·144·128 | 2 / 2 | 5 / 5 | 0 of 1440 | 0.77–2.86 |
| 4 | test0d | 144 | 2·1·5·1·144·128 | 2 / 2 | 5 / 5 | 0 of 1440 | 0.76–3.17 |
| 5 | test0e | 144 | 2·1·5·1·144·128 | 2 / 2 | 5 / 5 | 0 of 1440 | 0.75–3.24 |
| 6 | test0f | 144 | 2·1·5·1·144·128 | 2 / 2 | 5 / 5 | 0 of 1440 | 4.49–21.07 |
| 7 | test1 | 144 | 400·1·1·1·144·128 | 400 / **3** (+ volume 4 with 64 of 144 views) | 1 / 1 | 57 104 of 57 600 | 4.99–15.02 (volume 4: 5.51 over its 64 views) |
| 8 | EPI test0 | — | raw 3·1·3·1·16·1344; `_o` 2·1·3·1·128·168 | 3 raw / 3; 2 processed | 3 / 3 | none all-zero | see the EPI section |
| 9 | test0g | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 of 288 | 5.74–25.57 |
| 10 | test0h | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 of 288 | 5.44–20.52 |
| 11 | test0i | 144 | 2·1·1·1·144·128 | 2 / 2 | 1 / 1 | 0 of 288 | 6.79–38.88 |
| 12 | test2 | 128 | 1·1·1·1·128·128 | 1 / 1 | 1 / 1 | 0 of 128 | 8.43 |

All embedded PPR records for the MRD dimensions (`no_experiments`, `no_slices`, `no_views`, `no_samples`) agree with the binary dimensions.

## Lab EPI (EPI-DWI_10-20-2026_test0)

The folder holds the primary MRD (`EPI-DWI_10-20-2026_test0.MRD`), the vendor-processed `_o.MRD` and `_o.nii.gz`, `EPI-DWI_10-20-2026_test0.RPR`, `btable.txt`, the PPL `epidw_509_SH_MAZ04.ppl` and its `.fth`, and the PPR `epidwi_04_5X36_ReveseB0.ppr` (its name does not follow the `EPI-DWI_10-20-2026_test0.ppr` pattern of 12 October). The embedded PPL path is `G:\J_Figger\epidw_509_SH_MAZ04.ppl`; on 12 October it was `G:\N_Yamada\EPI_Diff\2024-09-10\epidw_509_SH_MAZ04.ppl`.

| Item | Embedded MRD protocol | Adjacent `epidwi_04_5X36_ReveseB0.ppr` | `btable.txt` |
|---|---|---|---|
| TE / TR | 32 / 3000 ms | 32 / 3000 ms | — |
| Slices | 3 at −2.2, 0, 2.2 mm, 2 mm (`gs_var` −688), `slice_interleave` 3, `SLICE_SEPARATION` 0.2 | identical | — |
| FOV / readout | 35 mm; 1344 samples at 5 µs (200 kHz); 16 views, `views_per_seg` 1; vendor image 256 × 128 (RPR `OUTPUT_SIZE1` 256, `OUTPUT_SIZE2` 128) | identical | — |
| Diffusion timing | Δ 20 ms (`big_delta` 20000), δ 4 ms (`sm_delta` 4000; `sm_delta1` 4500), `big_delta_mult` 1 | identical | — |
| `no_b_steps` | 2 | 2 | 2 rows |
| `b_steps_array`, first entries | 0, 6000 (then 1000 …; remaining entries are the template's 1000/2500/4000/5000/6000 shells, unused) | identical | all zeros |
| `diff_grad_dir`, first entries | (0, 0, 0), (−82, 921, 382) (then the template's 36-direction sets, unused) | identical | all zeros |
| `EXPERIMENT_ARRAY` (`no_experiments`) | 3 | 3 | — |
| Navigator / CHESS / saturation | `nav_on` 1, `no_navs` 1; `chess_on` 1, `chess_mul` 310, `t_chess` 710 µs, −1400 Hz; `sat_on` 1 with every `PB_on` 0 | identical | — |
| RX / TX / decoupler gain | 180 / −202 / −453 | not stored | — |

**Adjacent PPR versus embedded: no difference** in any of the key values (te, tr, `b_steps_array`, `diff_grad_dir`, `no_slices`, `FOV_OFFSETS`, thickness, FOV, Δ, δ, CHESS) nor in any other record; the only differences are the seven scanner-side records the PPR cannot hold (`_pts_mask`, `_use_pdd`, `_pdd_tx_mask`, `_pdd_rx_mask` and the three gain records). This differs from 12 October, when the EPI adjacent PPR stored TE 32 against an embedded 42.

**`btable.txt`** contains two rows of `0.000000 0.000000 0.000000 0.000000` (74 bytes) and therefore records neither the b6000 value nor the (−0.082, 0.921, 0.382) direction; the embedded arrays give b0 with direction (0, 0, 0) and b6000 along (−0.082, 0.921, 0.382) and are used here. No EPI JSON, bval or bvec exists.

**Experiment counts.** The raw MRD holds 3 experiments for 2 b-steps. The EPI PPL requires `no_experiments − nav_on × no_navs` to be divisible by `no_b_steps × no_diff_dir` (3 − 1 = 2), so raw experiment 1 is the navigator experiment and experiments 2 and 3 are the b0 and b6000 steps. The vendor `_o.MRD` (2 · 1 · 3 · 1 · 128 · 168) and `_o.nii.gz` (256 × 128 × 3 × 2, float64, voxel 0.1367 × 0.2734 × 2.2 mm) hold the 2 b-step volumes; their per-slice mean |k| (55.5, 59.1, 94.1 and 12.0, 11.7, 12.3) match raw experiments 2 and 3 (55.2, 57.5, 93.1 and 12.0, 11.7, 12.3), while raw experiment 1 (105.6, 128.7, 171.6) matches neither. Nothing is zero.

## Vendor anatomical images (T1 and T2)

No MRD, PPR, JSON or timing exists for these two NIfTIs, so only header facts are reported.

| Series | File | Matrix (x · y · slices) | Voxel (mm) | Field of view (mm) | Slice centres z in the NIfTI affine (mm) |
|---|---|---|---|---|---|
| T1 | [`T1_10-20-2026/83988_grp1.nii.gz`](T1_10-20-2026/83988_grp1.nii.gz) | 248 × 256 × 5 | 0.1613 × 0.1563 × 3.0 | 40.0 × 40.0 × 15.0 | 2.5, −0.5, −3.5, −6.5, −9.5 |
| T2 | [`T2_10-20-2026/83987_grp1.nii.gz`](T2_10-20-2026/83987_grp1.nii.gz) | 238 × 256 × 5 | 0.1681 × 0.1563 × 3.0 | 40.0 × 40.0 × 15.0 | 2.5, −0.5, −3.5, −6.5, −9.5 |

Both are stored as int16 with a scale, `sform_code` and `qform_code` 2, orientation RAI. The slice thickness is not stored (the 3.0 mm is the slice spacing); the stack centre in the file's own coordinates is z = −3.5 mm. The scan numbers 83987 (T2) and 83988 (T1) suggest T2 was acquired before T1 (inferred). **Inferred correspondence only:** both are five slices at 3-mm spacing over a 40-mm FOV, as in the five-slice FSE geometry of test0d, test0e and test0f (−6, −3, 0, 3, 6 mm; 40-mm FOV), but the MRD records only offsets relative to the console stack centre, so no registration between the anatomical and FSE slices can be stated from the files. The in-plane matrices (248 × 256, 238 × 256) are finer than the 128 × 128 of the FSE scans.

## Anomalies

**1. test1 was stopped during its fourth volume.** The embedded protocol has 400 volumes and 400 diffusion rows; the MRD is allocated for all 400. Volumes 1–3 are complete (144 of 144 raw views each: b0 Δ15 +x, b6000 Δ45, b6000 Δ35). Volume 4 (b4000 Δ25) holds only views 0–63 (the 16-echo volume navigator and imaging shots 1–3 of 8, that is 48 of 128 phase-encode lines); views 64–143 are zero. Volumes 5–400 are zero (maximum |raw| 0). Only 496 of 57 600 raw views are nonzero. The data present correspond to about 70 s of a nominal 7208 s protocol. No reconstruction exists. The reason for the stop is not recorded; the next scan, the EPI, started 270 s after test1. The 400-row table, its order and every record other than geometry equal the planned full PPR (the test1 PPR on disk, however, lists five slices; see item 5).

**2. Duplicate MRD and sidecars in the test0c folder.** `FSE-DWI_10-20-2026_v184_test0c/` holds two MRDs: the real `…_test0c.MRD` and `…_v184_test0.MRD`, which is byte-identical to the test0 folder's MRD (same size 1 497 267 bytes, same md5), plus the six matching test0 sidecars. The copy is not an acquisition; a `*.MRD` glob over the folder would count test0 twice. The real test0c and test0 MRDs are different acquisitions (different hashes; identical embedded protocols).

**3. Folder and file naming.** The folder `FSE-DWI_10-20-2026_v183_test0b/` contains `FSE-DWI_10-20-2026_v184_test0b.*`. The embedded PPL is `G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl` and the adjacent PPR agrees with the embedded protocol, so the scan is v1.83; the "v184" in the file names is only a label. The reconstruction sidecars of test0b say "repo PPL not found for …-1.83.ppl".

**4. test0b phase-mode settings.** test0b has `v183_phmode` 1 and `v183_phcal` 530 (the 12 October calibration setting F). Every other scan has `v183_phmode` 0 and `v183_phcal` 0 (v1.84 scans) and `v184_phase_on` 0. The README of the plan states that phase mode 0 is to be used and that no empirical first-180 phase law is applied in the full PPR; test0b is the only scan that departs from it, and it is v1.83.

**5. Adjacent PPR versus embedded protocol.** The adjacent PPR equals the embedded protocol (apart from the seven scanner records) for 10 of 12 scans. The two exceptions: (a) **test0c**: the adjacent PPR lists `FOV_SLICE_OFF` −1600 … 1600 and `FOV_OFFSETS` −6 … 6 mm, the embedded protocol and the JSON/NIfTI list −1333 … 1333 and −4.99875 … 4.99875 mm. The adjacent PPRs of test0c, test0d, test0e and test0f are byte-identical files (sha256 acc7bb73…) although the embedded protocols of test0c and test0d differ in slice offsets, and the test0f RX gain cannot appear in a PPR. (b) **test1**: the adjacent PPR lists 5 slices at 0, ±2, ±4 mm (`FOV_SLICE_OFF` ±1067, ±533, 0), `slice_interleave` 2 and 5-entry orientation records; the embedded protocol and the MRD dimensions have 1 slice at z = 0 and interleave 1. The embedded protocol is authoritative (the raw file contains one slice).

**6. Slice offsets versus the `SLICE_SEPARATION` record (test0, test0c).** The record says 3 mm, the offsets are −4.99875, −2, 0, 2, 4.99875 mm, i.e. pitches 2.999, 2, 2 and 2.999 mm and edge-to-edge gaps 1.50, 0.50, 0.50 and 1.50 mm for 1.5-mm slices. The DAC table (−1333, −533, 0, 533, 1333 at 266.7 DAC/mm) gives −4.99875, −1.99875, 0, 1.99875, 4.99875 mm; the `FOV_OFFSETS` record stores ±2 for the inner pair. The NIfTI and JSON describe uniform 2.499375-mm spacing starting at −4.99875 mm, which does not match the played positions of the inner slices (−2.499 and 2.499 mm in the file against ±2 mm acquired). test0d, test0e and test0f (−6 … 6 mm, record 3 mm) are consistent. All scans use the same z-offset convention as before: the PPL positions slices from `FOV_SLICE_OFF`.

**7. Receiver gain not held constant.** RX 30 (test0), 180 (test0b), 30 (test0c, test0d, test0e), 180 (test0f onward and the EPI). TX −202 and decoupler −453 are constant. No PPR records the change, and the gain setting for test0b sits between two RX-30 scans of different protocols. Raw amplitudes in the RX-30 scans are correspondingly lower (mean |raw| 0.75–3.24 against 4.49–38.88 for the RX-180 FSE scans).

**8. Non-unit stored direction (test0g, test0h).** The b6000 direction (−774, 0, 604) has norm 0.982 (|d|² 0.964), inside the PPL's accepted band (0.95–1.05) and not renormalised by the PPL; the other directions have norms of 0.9995–1.0006. The sidecar `bvec` (−0.788364, 0, 0.615209) is renormalised, and the sidecar b-matrix is the nominal b·d·dᵀ for the unit vector; whether the played b equals 6000 for this row is not established here.

**9. Sidecar mismatches and conventions.** (a) test2: JSON `PEOrder` 1 against embedded `PE_order` 5 (single echo, sequential phase-encode order); whether the automatic reconstruction applied the single-echo ordering to the NIfTI and PNGs is not recorded. (b) The JSON scalar `BigDelta_ms` (30) is the global default, not the per-row Δ actually used in the v1.84 scans (15/45, 40/40, 20/20, 20). (c) The reconstruction writes (0, 0, 0) in the `bvec` of b = 0 volumes, whereas the embedded b0 rows carry (1, 0, 0). (d) `SliceSpacing_mm` is 2.499375 for test0/test0c (mean of uneven offsets) and equals the thickness for single-slice scans. (e) All sidecars are nominal-fallback; no effective-b model was applied.

**10. EPI.** (a) `btable.txt` holds zeros only (2 rows × 4 columns) and disagrees with the embedded b-values and directions. (b) The raw MRD has 3 experiments for 2 b-steps (a navigator experiment, section above). (c) FOV 35 mm, against 40 mm for the v1.84 FSE scans; the EPI voxel is 0.1367 × 0.2734 mm. (d) Embedded b-steps/directions beyond the first two entries are the unused 5 × 36 template (file name `…5X36…`). (e) The EPI PPL path (`G:\J_Figger\…`) differs from the 12 October one (`G:\N_Yamada\…`), and the PPL and FTH sources were saved in the folder this time. (f) The b0 step has direction (0, 0, 0), not along the b6000 direction.

**11. Plan package file naming.** The full PPR in `2026-10-20_invivo_full_scan/FSE-DWI_10-20-2026_v184_full_D15-45_d5_N24_7sl_pitch2p0/` is stored as `FSE-DWI_10-20-2026_v184_test0.ppr`, while the manifest, `validation.json` and the bundle zip name it `…_full_D15-45_d5_N24_7sl_pitch2p0.ppr`; the file hash (779e96e9…) equals the manifest's, and the folder's modification time (09:39) is later than the bundle's (09:35). It appears the file was renamed after the bundle was built, so that the console would save its output as "test0" (inferred). The path in the manifest does not exist on disk.

**12. Console-rewritten values and unused table rows.** `SMX` and `SMY` are re-serialised in every v1.84 scan (+0.003%); test2's `SMY` and `gp_init_var` are scaled by 128/144 for the 128-view single-echo train, as the console scaled them by raw-view count on 12 October. All v1.84 scans keep the unused rows 3–400 of the planned table (test2 also keeps a copy of the test0i b6000 row in row 2). These are not errors but they mean the embedded arrays are longer than the acquired protocols.

**13. Time gaps and unrecorded scans.** The gaps between scans reach 22.2 min (test0h to test0i) and nothing is recorded in them; the vendor T1 and T2 series carry no acquisition time and may have been acquired in any of the gaps (not established).

## Not recorded

- **Animal and set-up:** animal identifier, weight, anaesthesia, physiological monitoring, coil, temperature, positioning and orientation relative to the magnet (all orientation angles are zero), shim, linewidth and the centre/water frequency. `:OBSERVE_FREQUENCY` is the `"1H 0.0"` placeholder and `rec_freq` is 0 in every MRD.
- **Calibrations:** no RF calibration result (`rfcal` 594 and `p180_scale` 200, or 185 for the v1.83 scan, are the inherited seeds in every file), no CHESS frequency or suppression check (the −1400 Hz seed is unchanged in every CHESS-on scan), no scout or shim scan, and no console warnings or messages.
- **Operator log:** why test1 was stopped, why test0b used the v1.83 PPL with `v183_phmode` 1, why RX gain changed, why the test0c folder holds a copy of test0, and what was done in the 22.2-min gap before test0i.
- **Times:** only the performance-counter start of each MRD exists; there are no calendar or clock times, and none at all for the T1/T2 series.
- **Effective b:** the reconstruction machine had no PPL, so every sidecar uses the nominal b-values; no effective-b or full-waveform b-matrix is part of this catalogue.
- **Console acceptance of the planned PPRs:** `vendor_console_acceptance` is `NOT_PERFORMED` in the plan's `validation.json`, and no scan used a planned PPR unchanged.
