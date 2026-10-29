# 29 October multi-Delta in-vivo protocol

`FSE-DWI_10-29-2026_v184_D15-25-40_d4p6_TE54_4shell_3sl_nav2/FSE-DWI_10-29-2026_v184_D15-25-40_d4p6_TE54_4shell_3sl_nav2.ppr`,
for the stock `G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl`.

Identical to the 28 October PPR (nav_on 2, 3 × 1.5 mm at −3.5/0/+3.5 mm,
FOV_SLICE_OFF −933/0/933, TR 2500, **TE 54 for every row**, 25 kHz / ESP 13,
ETL 16, 128 × 128, FOV 40, CHESS, phase law off) except the table and δ:

| | Value |
|---|---|
| Δ | 15, 25, 40 ms |
| Shells per Δ | b1000 ×12, b2500 ×24, b4000 ×24, b6000 ×32 directions + 4 b0 |
| Rows | 288 (3 × 96); 12 b0 at rows 1, 25, 49, … 265 |
| δ | **4.6 ms, every row.** 4 ms cannot reach b6000 at Δ15 (PPL b_max 4722); the PPL accepts 4.543 ms and rejects 4.542 ms there. At 4.6 ms, b6000/Δ15 plays at gradient DAC 29,621 of the 30,000 cap (b_max 6155). |
| **Duration** | **1:48:10** = (288 × 9 shots + 4 dummies) × 2.5 s; 22.5 s per volume |

The order (from `make_dirs.py`) spreads b6000/Δ15, the heaviest rows for the
gradients, through the scan. Direction sets are shared: 24 for b2500 and b4000,
and the same vectors at every Δ.

## Expected SNR (centre slice, whole-brain average, after per-shot correction)

TE is fixed, so every Δ has the same SNR:

| | b0 | b1000 | b2500 | b4000 | b6000 |
|---|---|---|---|---|---|
| Per volume / direction | ~113 | ~57 | ~26 | ~16 | ~9–10 |
| Powder average per Δ | 226 (4 b0) | ~198 | ~128 | ~77 | ~50–58 |

Motion sensitivity at b6000 is 10.0, 12.6 and 15.8 rad per mm/s at Δ15, 25 and
40 (δ4.6), so expect the most uncorrected ghosting at Δ40.

## Pre-scan ETL comparison (ETL 8 vs ETL 16)

`FSE-DWI_10-29-2026_v184_ETL8_D40_d4p6_TE54_b0-b6000_N32_3sl_nav2/…` and
`…ETL16…`: the full-scan settings above at Δ40 only, 4 b0 (rows 1, 10, 19,
28) + the full scan's 32 b6000 directions, same order in both. The files
differ only in VIEWS_PER_SEGMENT (9 vs 17); both have NO_VIEWS 153, because
nav_on 2 gives 17 shots × 9 echoes at ETL 8 and 9 shots × 17 echoes at ETL 16.

| | ETL 8 | ETL 16 |
|---|---|---|
| Shots per volume (incl. volume navigator) | 17 | 9 |
| Duration | **25:40** | **13:40** |
| Per-shot navigator echo | echo 9 (≈104 ms after echo 1) | echo 17 (≈208 ms after echo 1) |
| PE blur (modelled PSF FWHM) | ~1.7 px | ~2.7 px |

## Validation

`python experiments/2026-10-29_invivo_scan/build_ppr.py` (reuses the 28
October builder) writes `validation.json`. Everything passes: console order,
table equal to the `make_dirs.py` output, unit directions, rank-6 design per
shell, the PPL's preflight of all 288 rows (each row's Δ and δ), a complete
3-slice volume at b6000/Δ15, and the δ boundary probe above. Not covered:
console acceptance, hardware slice order, gradient heating over the full run,
RF/CHESS on the subject.
