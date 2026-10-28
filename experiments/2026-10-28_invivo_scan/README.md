# 28 October in-vivo protocol

`FSE-DWI_10-28-2026_v184_D40_d4_4shell_N24_3sl_nav2/FSE-DWI_10-28-2026_v184_D40_d4_4shell_N24_3sl_nav2.ppr`
is the 20 October test1 protocol with the changes below. Load it with the stock
`G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl`.

| Setting | test1 (20 Oct) | This PPR |
|---|---|---|
| TR / TE | 2000 / 59 ms | **2500 / 54 ms** (PPL minimum TE 52.25 ms) |
| Bandwidth / ESP | 40 kHz / 11 ms | **25 kHz (40 µs dwell) / 13 ms**, the minimum ESP at 25 kHz |
| Δ / δ | 15–45 / 5 ms | **40 / 4 ms on every row** |
| Table | 400 rows, 4 Δ | **100 rows**: b0 ×4 (rows 1, 26, 51, 76), 24 directions at each of b1000/2500/4000/6000 |
| Navigator | nav_on 1 (144 raw views) | **nav_on 2**: NO_VIEWS 153, VIEWS_PER_SEGMENT 17 |
| Slices | 1 × 1.5 mm | **3 × 1.5 mm at −3.5 / 0 / +3.5 mm** (2-mm gaps) |
| FOV_SLICE_OFF | 0 | **−933 / 0 / 933** (PPL: 400 units per slice thickness → ±3.499 mm) |
| Read / phase DACs | gr_var −1287, gp_init_var −927 | gr_var −804 (25 kHz), gp_init_var −985 (153 raw views) |

Unchanged: 128 × 128, FOV 40 mm, ETL 16, centric PE_order 1, CHESS rectangular
710 µs / mul 256 / −1400 Hz, p180_scale 200, rfcal 594 (inherited seed),
phase law off (`v184_phase_on 0`, mode 0, phcor0 0), slice_interleave 2.

**Duration 37:40** = (100 volumes × 9 shots + 4 dummies) × 2.5 s.

At the console: recalibrate RF for this animal and coil, set the water
frequency (at 25 kHz each 195 Hz is a 1-px readout shift), keep RX gain at 180
for the whole session, and check that the bandwidth field reads 25.0 kHz /
40 µs.

## Quick pilot

`FSE-DWI_10-28-2026_v184_pilot_b0_b6000_y_x_3sl_nav2/…pilot_b0_b6000_y_x_3sl_nav2.ppr`:
identical settings (nav_on 2, 3 slices, TR 2500, TE 54, 25 kHz/ESP 13,
Δ40/δ4), three volumes: b0, b6000 along **+y** (phase encode, dorsoventral:
the worst axis for motion ghosting on 12 and 20 October) and b6000 along
**+x** (readout, left–right: the best). **1:17.5.** One volume per direction
shows whether the nav_on 2 correction works; ranking the directions needs
repeats, because identical repeats ghosted anywhere from 0.05 to 0.83 GEF on 20 October.

## Validation

`python experiments/2026-10-28_invivo_scan/build_ppr.py` rebuilds the PPR and
writes `validation.json`. All checks pass: console record order, table equal to
`make_dirs.py` output, unit directions (b6000 plays 6005), rank-6 tensor design
per shell, the actual PPL's preflight of all 100 rows with no abort, and one
complete b6000 volume through all three slices (153 ADCs per slice, all 128 PE
lines, no timer overrun). Not covered: vendor console acceptance, hardware
slice ordering, RF/CHESS on the subject, a full 100-volume playback.

## Changing the directions

```powershell
python scanner/recon/make_dirs.py --delta "40:0=4,1000=24,2500=24,4000=24,6000=24" --small-delta-ms 4 --into <this.ppr> --out <new.ppr>
```

Change the counts/b-values in `--delta`; everything else in the PPR is kept.
See `scanner/recon/make_dirs.md`.

## Reconstruction

`python scanner/recon/bare_bones_recon_fse.py <scan>.MRD` reads nav_on 2 from
the embedded protocol and, by default for v1.84:

1. removes the per-echo off-centre phase measured by each slice's b0 volume navigators;
2. applies the nav_on 2 per-shot navigator phase (constant + readout-linear);
3. refines the per-shot phase from the image (support-constrained), keeping it only where it lowers ghosting.

It writes the corrected `<scan>.nii.gz`, `<scan>_uncorrected.nii.gz`,
`<scan>_phase_qa.json` (ghost energy fraction after each step, per volume and
slice) and prints a summary. For diffusion-weighted volumes, the "navigator
minus image" spread versus the image-based spread shows whether the nav_on 2
echo actually tracks the motion phase. That is the first in-vivo test of it.
