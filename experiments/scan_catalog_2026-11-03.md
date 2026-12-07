# Scanner experiments — November 3, 2026

Five series were acquired: three v1.84 FSE-DWI scans with raw data (water phantom `testDa`, in-vivo rat brain `testD` and `testE`) and two vendor series with raw data (a pulse-acquire FID and a T2-weighted FSE anatomical). All used a surface coil (per the operator). The MRDs were read with `get_mrd_3d4` through [`docs/data/nov03_common.py`](../docs/data/nov03_common.py). Image-quality results are in the [analysis report](../docs/physical_scanner_experiments_2026-11-03.md).

## File moves (this session)

The two vendor series were filed inside `FSE-DWI_11-03-2026_v184_testE/` (`fid/` and `t2 mrd/`). They were moved, names unchanged, into folders that follow the 20 October convention, and the empty subfolders were removed. MD5 checksums were identical before and after the move.

| From | To |
|---|---|
| `FSE-DWI_11-03-2026_v184_testE/fid/84835_000_0.MRD` | `FID_11-03-2026/84835_000_0.MRD` |
| `FSE-DWI_11-03-2026_v184_testE/t2 mrd/84837_000_0.MRD` | `T2_11-03-2026/84837_000_0.MRD` |
| `FSE-DWI_11-03-2026_v184_testE/t2 mrd/84837_grp1.nii.gz` | `T2_11-03-2026/84837_grp1.nii.gz` |

**T1 or T2?** The request said "the t1 and FID"; the folder said "t2". The 84837 header settles it. It is `C:\smis\dev\Seq\fse3d_2711.ppl` with TR 2000 ms, effective TE 39 ms (3 × ESP 13), ETL 7, CHESS on: a T2/PD-weighted FSE, not a T1-weighted one. Its 238 × 256 × 5 matrix, 0.168 × 0.156 × 3.0 mm grid and affine are identical to the 20 October **T2** (`T2_10-20-2026/83987`); the 20 October T1 is 248 × 256. The folder is therefore named `T2_11-03-2026`. No T1 series was in the delivered data.

## Chronology

All times are from the embedded `:AcquisitionStartTime` (`:PerformanceCounterFrequency` 10 000 000).

| Order | Series | Sample | Start (min from testDa) | `:AcquisitionStartTime` | Nominal duration | Outcome |
|---|---|---|---|---|---|---|
| 1 | `FSE-DWI_11-03-2026_v184_testDa` | water phantom | 0.0 | 11433990572750 | 0:55 | Complete: 2 / 2 volumes × 1 slice × 144 views |
| 2 | FID `84835` (`1pulsch_phase_clin.ppl`) | in vivo (TX −206, between phantom and testD) | 44.8 | 11460848769774 | 0.3 s TR, 1 FID | Complete: 2048 points |
| 3 | T2 `84837` (`fse3d_2711.ppl`) | in vivo | 45.3 | 11461143515678 | ~1:20 (35 TRs × 2 s + 6 discards) | Complete; vendor NIfTI present |
| 4 | `FSE-DWI_11-03-2026_v184_testD` | in vivo | 48.6 | 11463177259749 | 0:55 | Complete: 2 / 2 volumes × 144 views |
| 5 | `FSE-DWI_11-03-2026_v184_testE` | in vivo | 53.1 | 11465877430234 | 19:40 | Complete: 52 / 52 volumes × 144 views |

The phantom-to-animal changeover took about 45 minutes. testE started 3.6 min after testD ended, which is enough time to check the testD pilot (as the plan asked). The plan's phantom scans testA, testB and testC were **not run**: there is no data for them.

## FSE-DWI protocols (embedded)

| | testDa (phantom) | testD (in vivo) | testE (in vivo) |
|---|---|---|---|
| PPL (embedded `:PPL`) | `G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl` | same | same |
| Slices | 1 × 1.5 mm at 0 | same | same |
| FOV / matrix | 40 mm, 128 × 128 | same | same |
| Sample period / bandwidth | 20 µs / 50 kHz | same | same |
| TR / TE / ESP | 2500 / 54 / 11 ms | same | same |
| ETL / navigator | 16, **nav_on 1** (`VIEWS_PER_SEGMENT` 16, `NO_VIEWS` 144: one volume-navigator train + 8 imaging shots) | same | same |
| Phase-encode DAC | `gp_init_var` −927, SMY 0.028295 | same | same |
| PE order / averages / dummies | centric (1) / 1 / 4 | same | same |
| δ / Δ | 5.0 ms (`sm_delta` 5000) / 40 ms all rows | 5.0 / 40 ms | 5.0 / per-row 15 or 40 ms |
| Table | 2 rows: b0, b6000 along (−0.774, −0.191, 0.604) | same as testDa | 52 rows: b0 × 4 (volumes 1, 14, 27, 40) + b1000/2500/4000/6000 × 6 directions × Δ15/40, shuffled order |
| Directions (testE) | — | — | (−774, −191, 604), (−514, 846, 146), (104, 432, 896), (251, −455, 854), (362, 932, 21), (897, 60, 438) ×10⁻³; logical axes (x read, y phase, z slice) |
| RF | rfnum 1, rfcal 594, p180_scale 200, α 90 | same | same |
| CHESS | on: rect 710 µs, ×256, −1400 Hz, crusher 1000 µs / 6000 | same | same |
| Phase law (`v184_phase_on`) | 0 | 0 | 0 |
| Crushers | independent; train −8223, first −5482, 1000 µs; post-crush 3000 µs / −6000 | same | same |
| **RX / TX gain** | **180 / −197** | **0 / −206** | **0 / −206** |
| Observe frequency offset / `rec_freq` | 0 / 0 (the centre frequency itself is not recorded) | same | same |
| Scanner-pipeline outputs | NIfTI, `_uncorrected`, bval/bvec, `_beff.bval`, `_bmatrix.txt`, `.json`, `_phase_qa.json`, `_navigator_echoes.csv` | same | same |
| `BMatrixSource` (recon json) | **`nominal-fallback`**: `_beff.bval` equals nominal | same | same |

The local effective-b model (`scanner/recon/effective_b.py` via `oct18_common.effective_b`, `event-model-primary-pathway`) gives b0 → 3.6 s/mm². For testE the Δ15 shell means are 1035 / 2554 / 4067 / 6083 and the Δ40 means are 1019 / 2527 / 4031 / 6035, with single rows ranging 1002–1060 at b1000 and 5993–6143 at b6000. testD/testDa b6000 → 6046. Cached in `runs/nov03_cache/*_effective_b.json`.

## Embedded protocols versus the 3 November plan

Each folder `.ppr` is **byte-identical to the plan PPR** it came from (testD and testDa: MD5 `9605ae70…`, = `2026-11-03_scan_plan/…testD.ppr`; testE: `7e7f3b57…`, = plan testE). The folder `acquisition_rows.csv` files are also identical to the plan's. So the folder PPRs are plan copies, not console saves. The comparison that matters is embedded header → plan PPR:

| Scan | Plan PPR it matches | Lines that differ (embedded vs plan) |
|---|---|---|
| testDa | **testD** (9 lines; testA 76, testB 31, testC 33, testE 83) | `:SMY` 0.0282941 → 0.028295; the 7 appended console records (`_pts_mask` … `_ObserveReceiverGain`) |
| testD | testD (9) | same two items |
| testE | testE (9) | same two items |

* **"Da" is the plan's testD PPR run on the water phantom.** Its protocol and table are identical to testD's (b0 + b6000 Δ40 along (−0.774, −0.191, 0.604)). Only the session settings differ: RX 180 / TX −197 (phantom) versus RX 0 / TX −206 (in vivo). It was not a planned scan. It does exercise the nav_on 1 / ETL 16 layout on the phantom 49 minutes before the animal run.
* **SMY:** `build_ppr.py` writes `abs(phase):.6g` = 0.0282941, while the plan README states 0.028295. The console re-derived 0.028295 from `gp_init_var` −927 (the value saved for 20 October test0). The difference is 0.004% and has no effect.
* **RX gain:** the plan asked for RX 180 in vivo. Both in-vivo scans and the vendor T2 ran at **RX 0**. The noise is consistent with that gain (σ = 0.0032–0.0033 image units, tm4 at RX 0: 0.0030).
* Everything else (nav_on 1, views, PE DAC, TR/TE/ESP, bandwidth, δ, Δ, tables, CHESS, crushers, PPL path) is exactly as planned.

## Raw-view contract

nav_on 1 / ETL 16 requires 144 raw views per volume per slice: 16 volume-navigator echoes, then 128 imaging views in 8 shots of 16. On 29 October tm4 played 16 readouts per TR against a 17-readout header and scrambled the file. `nov03_common.view_contract()` checks each volume for (a) all 144 views filled, (b) the volume-navigator peak on echo 1, (c) the imaging-block peak on an echo 1, and (d) echo 1 > echo 16 in every imaging shot. A one-readout slip per TR breaks (b)–(d) in every volume after the first.

| Scan | Filled / expected readouts | Volumes passing | Notes |
|---|---|---|---|
| testDa | 288 / 288 | 1 / 2 | Volume 2 (b6000 water, ~e⁻¹² of b0) is noise only: navigator echo 1 = 1.0 × noise L2, so the amplitude checks are meaningless. The b0 volume passes. |
| testD | 288 / 288 | **2 / 2** | — |
| testE | 7,488 / 7,488 | **52 / 52** | In volumes 22 (b6000 Δ15) and 26 (b4000 Δ15) the k-space peak is echo 1 of shot 6 instead of shot 5, i.e. a one-line ky shift at high gradient. This is not a filing slip. |

The 29 October 16-vs-17 mismatch **did not recur**. The filled-view count equals volumes × 144 exactly in every file, and each TR holds 16 readouts with echo 1 brightest.

## Vendor series

| | FID `84835` | T2 `84837` |
|---|---|---|
| PPL | `C:\smis\dev\Seq\1pulsch_phase_clin.ppl` | `C:\smis\dev\Seq\fse3d_2711.ppl` |
| Acquisition | pulse-acquire, 150-mm slab (non-localised), p90 10 µs at amp 102, TR 300 ms, 2048 points at 20 µs (50 kHz, 41 ms), CHESS off, rfcal 588 | 2D FSE, TR 2000, TE 39, ESP 13, ETL 7, nav_on 1, 256 samples at 30 µs (33.3 kHz), 238 PE lines, 5 slices of **1.5 mm** at −6 / −3 / 0 / 3 / 6 mm (3-mm spacing), CHESS and sat on, 1 average |
| RX / TX gain | 180 / −206 | 0 / −206 |
| Result | Water peak at **−3 Hz** from the observe frequency (on resonance). FWHM **128 Hz** absorption (0.32 ppm) / 204 Hz magnitude. \|FID\| falls to ½ in 0.84 ms. First-point SNR 1250. No resolved lipid peak at −1400 Hz (≤2% of peak in absorption). No earlier FID exists for comparison | Brain SNR (bright-brain mask, corner noise) **112** median over slices (111–124). 20 Oct T2 (same protocol and geometry): **116**. 29 Oct T2: 12 |

The T2 header shows that this 238 × 256 × 5 protocol uses 1.5-mm slices at 3-mm spacing. The 20 October T2 has the identical grid and affine, so it was probably the same protocol. If so, the "3-mm slices" in the 29 October comparison were a slice spacing, not a thickness. That does not affect the conclusion today, which compares equal protocols.

## Anomalies and record gaps

* Planned phantom scans testA–C were not run. testDa (plan testD on the phantom) was run instead.
* RX 0 in vivo, against the planned 180 (as on 29 October). It does not cost measurable SNR at 50 kHz (see report), but it departs from the plan and from the 20 October recommendation.
* `_beff.bval` from the scanner recon is nominal for all three scans (`nominal-fallback`, as on 29 October). Use the locally computed effective b.
* Not recorded: centre frequency (only the `1H 0.0` placeholder), shim, coil tune/match and position, how TX was calibrated, phantom temperature, animal details. The FID gives the frequency offset (−3 Hz) and a global linewidth for the session.
* The vendor series were saved inside the testE folder; they are now moved (above).
