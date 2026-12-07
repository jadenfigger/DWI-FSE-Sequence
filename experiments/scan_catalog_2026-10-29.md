# Scanner experiments — October 29, 2026

Four series are in `experiments/10-29-2026/`: two v1.84 FSE-DWI acquisitions with raw data (water phantom `test0`, in-vivo rat brain `tm4`) and two vendor anatomical reconstructions (T1, T2) with no raw data. Both MRDs were read with `get_mrd_3d4` through [`docs/data/oct29_common.py`](../docs/data/oct29_common.py). Each folder PPR is identical to its MRD-embedded protocol (0 differing lines). Both sessions used a surface coil (per the operator). Image-quality results are in the [analysis report](../docs/physical_scanner_experiments_2026-10-29.md).

## Chronology

| Order | Scan | Start (scanner clock, min from test0) | Nominal duration | Outcome |
|---|---|---|---|---|
| 1 | `FSE-DWI_10-29-2026_v184_test0` (phantom) | 0.0 | 21:32 | Complete: 57 / 57 volumes × 3 slices × 153 views |
| 2–3 | T1 `84457`, T2 `84459` (vendor) | not recorded (no MRD) | — | NIfTI only; series numbers suggest T1 before T2 |
| 4 | `tm4/FSE/FSE-DWI_tm4` (in vivo) | 147.2 | 1:52:40 | Console: **"Aborted (timeout)"** at 1:53:17, experiment 282 / 300, view 54 / 153. Raw stream complete for all 300 volumes but misfiled (16 readouts per TR instead of 17); see the report |

`:AcquisitionStartTime` is 7051466768933 (test0) and 7139775891877 (tm4) ticks at `:PerformanceCounterFrequency` 10 000 000.

## FSE-DWI protocols (embedded)

| | test0 (phantom) | tm4 (in vivo) |
|---|---|---|
| PPL (embedded `:PPL`) | `G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl` | **`G:\Beeman_Diff\FSE-DWI\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl`** |
| Slices | 3 × 1.5 mm at −3.49875 / 0 / +3.49875 mm (`FOV_SLICE_OFF` −933 / 0 / 933), interleave 2 | 1 × 1.5 mm at 0 |
| FOV / matrix | 40 mm, 128 × 128 | same |
| Sample period / bandwidth | 20 µs / 50 kHz | same |
| TR / TE / ESP | 2500 / 54 / 13 ms | 2500 / 54 / **11** ms |
| ETL / navigator | 16, nav_on 2 (`VIEWS_PER_SEGMENT` 17, `NO_VIEWS` 153: volume navigator + 8 shots) | same header; **the sequence played 16 readouts per TR** |
| PE order / averages / dummies | centric (1) / 1 / 4 | same |
| δ / Δ | 5.0 ms all rows (`acq_small_deltas` 0 → `sm_delta` 5000) / per-row 15, 25, 40 ms | same |
| Table | 57 rows: b0 × 3 (one per Δ, volumes 1, 20, 39) + b250/500/1000 × 6 directions × 3 Δ | 300 rows: b0 × 12 (volumes 1, 26, 51, … 276; 4 per Δ) + b1000/2500/4000/6000 × 24 directions × 3 Δ |
| Directions | unit vectors in logical axes (x read, y phase, z slice) | 24 per shell; same 24 per Δ; norms 0.999–1.001 |
| RF | rfnum 1, rfcal 594, p180_scale 200, α 90 | same |
| CHESS | on: rect 710 µs, ×256, −1400 Hz, crusher 1000 µs / 6000 | same |
| Phase law (`v184_phase_on`) | 0 | 0 |
| Crushers | independent; train −8223, first −5482, 1000 µs; post-crush 3000 µs / −6000 | same |
| RX / TX gain | 180 / −225 | **0 / −161** |
| Observe frequency offset / `rec_freq` | 0 / 0 | 0 / 0 (centre frequency itself not recorded) |
| Scanner-pipeline outputs in folder | NIfTI, bval/bvec, `_beff.bval` (= nominal: `BMatrixSource` "nominal-fallback"), ADC maps/TSVs, shot-nav phases | none |

### tm4 versus the 29 October plan

The closest planned PPR is the multi-Δ protocol committed in `294ef48` (`experiments/2026-10-29_invivo_scan/…D15-25-40_d4p6_TE54_4shell_3sl_nav2.ppr`, deleted in the current working tree). Differences, plan → acquired: PPL path `G:\J_Figger\…` → `G:\Beeman_Diff\FSE-DWI\…`; 25 → 50 kHz (`SMX`, `gr_var` doubled); ESP 13 → 11 ms; 3 slices → 1 (offset 0; `SLICE_SEPARATION` record 3.5 → 3.50047 mm); δ 4.6 → 5.0 ms; 288 → 300 rows with a different table (12/24/24/32 directions → 24 at every shell); `no_experiments` 288 → 300. TR, TE, ETL, nav_on 2, FOV, matrix, CHESS and crushers are unchanged. The ETL 8 / ETL 16 pre-scan PPRs of the plan were not run (no matching data in the folder).

## tm4 raw-data structure

| | Value |
|---|---|
| Binary dimensions | 300 × 1 × 1 × 1 × 153 × 128, matching the embedded protocol |
| Filled readouts | 43,200, one contiguous prefix: volumes 1–282 complete, 54 views of volume 283, volumes 284–300 empty |
| Host expectation | 300 × 153 = 45,900 (17 per TR); shortfall 2,700 = one readout per TR |
| Actual per-TR content | volume-navigator TR: 16 unencoded echoes; imaging TR: echoes 1–15 phase-encoded (ETL-16 centric order), echo 16 unencoded (per-shot navigator) |
| Never acquired | the 8 outermost PE rows (0–3, 124–127) of every volume |
| Recovered | `oct29_common.stream()` → (300 volumes, 9 TRs, 16, 128); `runs/oct29_recovered/FSE-DWI_tm4_recovered.nii.gz` with `.bval`, `.bvec`, `_beff.bval`, `_Delta_ms.txt` |

## Vendor anatomicals (`tm4/T1`, `tm4/T2`)

| | T1 `84457_grp1.nii.gz` | T2 `84459_grp1.nii.gz` |
|---|---|---|
| Shape | 248 × 256 × 14 | 238 × 256 × 18 |
| Voxel | 0.161 × 0.156 × 1.10 mm | 0.168 × 0.156 × 1.10 mm |
| FOV | 40 × 40 mm, centred x = y = 0 | same |
| Slice centres (header z) | +1.55 to −12.75 mm | +1.55 to −17.15 mm |
| Storage | int16, scl_slope 13.59 / inter 5.15 | int16, scl_slope 0.840 / inter 0.584 |
| Orientation | diagonal affine (qform = sform code 2); header calls it axial, content is coronal (dorsal at low j) | same |
| Brain SNR (bright-brain mask, corner noise) | 13 (20 Oct T1, 3-mm slices: 136) | 12 (20 Oct T2, 3-mm slices: 116) |

The vendor series have no raw data, timestamps or protocol records, so their slice frame cannot be tied to the FSE-DWI slice at offset 0 with certainty. A focal dark void with a bright spot right of midline appears in T2 slices 9–10 and T1 slices 7–8 (header z ≈ −7.3 to −8.4 and −5.1 to −6.2 mm).

## Anomalies and record gaps

* tm4 ran from a different PPL path than the phantom (`G:\Beeman_Diff\…` vs `G:\J_Figger\…`). The operator confirms the file is a byte-identical copy. tm4 did not honour the nav_on 2 raw-view contract: it played 16 readouts per TR, the result of the PPL's in-place nav_on 2 adjustment being applied twice (see the report). This is the cause of the abort and of the scrambled raw data.
* RX gain 0 in vivo (180 for the phantom); TX gain −161 in vivo versus −197 (12 Oct) and −202 (20 Oct).
* Not recorded: centre frequency, shim, coil tune/match and position, animal identity/weight/anaesthesia, temperature, vendor T1/T2 protocols.
* The working tree has the committed 28 and 29 October plan folders deleted (`git status`) and the EVO manual PDF deleted; they remain in `HEAD`.
