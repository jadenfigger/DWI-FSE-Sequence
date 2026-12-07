# October 20 in-vivo full scan candidate

The full PPR is in the matching `FSE-DWI_10-20-2026_v184_full_D15-45_d5_N24_7sl_pitch2p0/`
folder. Use the existing **stock v1.84** PPL, not the new-RF variant. Its scanner
path remains `G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl` as in the seed PPR.
Exact source/template/generator/PPR hashes are in `manifest.json`.

| Setting | Full PPR |
|---|---|
| Requested b-values | 0, 1000, 2500, 4000, 6000 s/mm² at every Delta |
| Directions | 24 at each nonzero b-value and each Delta; same vector set reused |
| Big Delta | 15, 25, 35, 45 ms |
| Small delta | **5 ms**, revised from 4 ms after the gradient-limit check |
| Baselines | Four b0s per Delta, 16 total; one b0 every 25 rows |
| Rows/volumes | 400, one pass, one average |
| TE / ESP / TR | 59 / 11 / 2000 ms |
| Slices | Seven, **1-mm thickness**, 2-mm center spacing, 1-mm nominal gap |
| Physical centers | −6, −4, −2, 0, +2, +4, +6 mm relative to stack center |
| Matrix / FOV | 128 read samples ×128 imaging PE lines; 40×40 mm |
| Raw views / ETL | 144 /16, including one 16-echo volume navigator |
| Navigation / phase | nav_on1, v183_phmode0, phcal0, phcor0=0 |
| First-180 empirical phase law | OFF in full PPR; short OFF/ON comparison PPRs included |
| Slice interleave | 2; the source interpreter does not model vendor slice ordering |
| RF | Stock rfnum1, alpha90, p180_scale200; rfcal594 is an inherited calibration seed |
| CHESS | ON, rectangular 710 us / multiplier256 / −1400 Hz, inherited seeds |
| Reconstruction | Volume and shot navigator correction OFF for baseline |
| Estimated acquisition duration | **2:00:08** before console/operator overhead or gating |

Duration uses `(400 × (128/16 + 1) + 4) × 2 seconds`: one slice batch,
four startup dummy TRs paid once. Seven slices fit the source's TR guard at
these settings. Changing batch size, gating, TR, averages or table repetitions
changes duration. This is a source-flow estimate, not an elapsed-time guarantee.

The generator is `scanner/recon/make_dirs.py`; the local builder calls its
`build_rows` and `order_rows` with common small delta5 and interleaved b0s.
Every acquisition's b, direction and Delta remain aligned. Acquisition order
and row labels are included in each folder's `acquisition_rows.csv`. The full
table uses 400 of the 512 available rows. All array tails are zero-padded.

## Why small delta changed

At Delta15 ms and the stored gradient calibration, the PPL's nominal b ceiling
is b4722 for delta4 ms. It rejects b6000 before acquisition. The exact smallest
integer-us small delta accepted by the PPL for b6000/Delta15 is **4543 us**:
4542 us gives bmax5998 and is rejected; 4543 us gives bmax6003 and reaches ADC.
Use **5000 us** here for margin; its bmax is **7165**. All four Deltas and all
requested b-values are retained. These are source/calibration-dependent limits,
not independently measured gradient or absolute b calibration.

## State of multislice imaging

The latest available qualification data are from October 18. Only the centered
slice passed the off-center phase study. Every tested nonzero location, both
signs at 1.2 and 2.8 mm, failed the joint phase criteria with both empirical
phase-law states. Mean ghost/water was roughly 4% at center, 11–13% at ±1.2 mm
and 20–23% at ±2.8 mm. Those are low-b phantom measurements, not predicted animal
results at the new offsets.

Use **v183_phmode0**, rather than mode1/phcal+540, which produced strong echo
ramps and banding in the October16 comparison. A single manually optimized
phcor0 at +1.2 mm once produced about 7% ghosts (phcor0−40), but it did not
qualify opposite-sign slices or establish a transferable global correction.
There is no demonstrated mode/offset combination that makes all seven
off-center slices clean. Phase mode, navigator mode and first-180 phase-law
enable are separate controls; nav1 does not select phase mode1.

Cross-talk is a separate problem: for 1-mm slices, tested center water loss was
about 28% at 1.2-mm pitch and <5% at 2.8-mm pitch. **2.0-mm pitch was not tested**;
its 1-mm gap is an intermediate selected by the user. The requested ±4/±6-mm
positions extend beyond the latest phase qualification. Spacing slices farther
apart does not itself resolve the off-center phase error. Retain zero stack
center and do not interpret quantitative outer-slice diffusion without checking
their phase, ghosts and usable tissue signal.

Short PPRs `...offset_check_ph0` and `...offset_check_ph1` have the same exact
geometry, TE/TR, delta5, CHESS and navigation as the full candidate. Each acquires
b0+x and b1000+z at each Delta (eight volumes, about **2:32** per PPR). They differ
only in the first-180 phase law enable. Run the OFF baseline first, and compare
the ON version if needed. These tests can reveal failure before a two-hour
scan; passing them is not proof that all b6000 directions have sufficient SNR.
The full PPR defaults to OFF because the law was not validated off center and
extrapolating it to ±6 mm is unsupported. Keep correction OFF in the initial
reconstruction; any corrected comparison must be labeled separately.

Evidence: `docs/data/oct18_phase.md`, `docs/data/oct18_crosstalk_stress.md`,
`docs/data/oct18_navigators.md`, and `docs/physical_scanner_experiments_2026-10-16.md`.
Motion-related phase errors can also cause segmented FSE ghosts; the stationary
phantom does not validate motion correction in an animal ([Williams et al.,
1999](https://pubmed.ncbi.nlm.nih.gov/10332849/)).

## What validation establishes

`validation.json` records checks of the exact final PPR bytes and source hash:

- Latin-1/CRLF records follow the PPL's complete console parameter order.
- All seven geometry/orientation entries, acquisition-array lengths, requested
  shell counts, b0 spacing, direction norms and reconstruction timing agree.
- The actual PPL executes the preflight for **all 400 rows**, including unsigned
  Delta35/45 unwrap and small delta5 in every row, without an abort message.
- A sampled b6000/Delta15 volume is traversed completely at all seven modeled
  positions (reduced to one experiment and no dummies for this probe). It stores
  all 144 raw echoes and all 128 unique imaging PE lines per slice. Sampled
  combined logical gradient peaks stay within 32767 DAC and no timer overrun,
  RF/ADC range or gradient-range failure occurs.

**This is not a complete 400-volume playback simulation, vendor-console
acceptance, measured thermal qualification, or off-center image validation.**
The model retains the same active-matrix playback warnings seen in the October18
source validation. It also explicitly does not model vendor multislice position
ordering; sequential fallback coverage does not validate slice_interleave2 on
hardware. Signed storage warnings for Delta35/45 are expected and the source's
unsigned unwrap is checked. Do not interpret the source-check pass as clearing
all playback warnings.

The full protocol's orientation and calibration are inherited seeds. Set the
actual animal orientation/stack center, **RF calibration for the current coil
and load**, receive settings, and measured water/fat frequency at the console.
The rectangular CHESS seeds require a retention/suppression check on the actual
subject. The recent in-vivo b6000 SNR below was already low, and today's 1-mm
slices/TE59/TR2000 differ from that acquisition.

Rebuild with `python experiments/2026-10-20_invivo_full_scan/build_pprs.py` and
check with `python experiments/2026-10-20_invivo_full_scan/validate_pprs.py`.

## Most recent in-vivo Delta40 / b6000 SNR

Independent subagent reconstruction identifies **FSE-DWI_10-12-2026_v183_invivoF**
as the latest matching actual scan. Center brain SNR is **5.16** using the
repository's noise-floor-corrected RMS tissue signal and Rayleigh background
noise estimator. Raw reconstruction reproduces the established ROI analysis
exactly. Its settings were Delta40/delta4, b6000+y, ETL16/nav1, **2-mm thickness,
TE54/TR3000**, one average. This does not directly predict today's SNR.

The independent report, exact SNR formulas, masks and per-slice caveats are at
`tmp/oct20_recent_invivo_snr/report.md`; its reproduction script and JSON are in
the same folder. No matched repeat exists for repeat-difference SNR. The
uncorrected mean-magnitude/sigma alternative is 4.71; 5.16 follows the established
RMS convention. Outer-slice template measurements are exploratory and affected
by artifacts, not validated whole-brain measurements.
