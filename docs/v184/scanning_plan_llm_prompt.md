# Prompt: prepare the v1.84 phantom scanning session

You are the primary scientific and implementation lead. Prepare a concrete, operator-ready scanning plan for the existing v1.84 diffusion FSE sequence. Use subagents of the lowest available model tier for routine source/report audits, protocol assembly, scan-time calculations, and independent review. You command and integrate their work; retain scientific decisions and complex implementation yourself.

The repository is `C:\Miscellaneous\Coding_Projects\Python\mri_processing\processing\DWI-FSE-Sequence`. The phantom is a water-filled tube containing a smaller submerged oil-filled tube. No additional phantom fixture or scanner capability should be assumed.

The user wants approximately 45–75 minutes of total acquisition time, preferably around 60–65 minutes, with a hard planned ceiling of 75 minutes including contingency acquisitions. Report manual setup, loading, analysis, and adjustment time separately. Do not disguise a longer session by excluding dummy cycles, repeats, calibration acquisitions, or failed/repeated acquisitions from the time ledger. If essential measurements cannot fit, explain the tradeoff and identify optional measurements to omit.

## Purpose and RF decision

First acquire a baseline with the original RF pulse, then test ONE existing redesign: the current paired excitation/refocusing source `...-1.84_newrf.ppl`. Do not begin another RF design/search campaign. For EACH source, use exactly TWO RF-screen variations: ETL 8 and ETL 16. Use the usual intended phase settings, not additional deliberately imposed phase offsets. Acquire two repeat volumes at each ETL for a compact repeatability check. These repeats are not additional settings. Always use the shortest valid ESP and first-echo TE compatible with the fixed bandwidth, diffusion timing, and other requirements. Keep TR fixed for the matched comparison; do not shorten TR independently and confound recovery with RF performance.

Suggested compact RF screen: centered single 1-mm slice, FOV 35 mm, 128 read samples and 128 imaging phase encodes, b10 only, nav mode 1, TR 2000 ms, four discard cycles, one average, global Δ=30 ms and δ=4 ms. Explicitly hold the intended phase setting identical for both sources: mode 0, `phcor0=0`, `v184_phase_on=1` (which still applies the center +12-unit correction). Verify minimum TE/ESP from the actual source and console; the distributed defaults are TE 44 ms / ESP 11 ms, not proof of the minimum. A fresh mode-2 source-model boundary check for stock/new RF, ETL8/16, 128 read at40 kHz and three slices found TE43/ESP11 passing, TE41/42 failing, and ESP10 failing. The printed minimum TE of40.332 ms was not the actual accepted boundary. Check the exact nav1 screen separately; use the shortest console-accepted matching timing rather than trusting the displayed minimum. Calibrate each RF source correctly. Match shim, receiver gain, geometry, timing, and reconstruction; equal numerical RF multipliers are not a substitute for equal physical flip angles.

Timing needs reconciliation before finalizing these PPRs: the printed formula predicts84 s for ETL8 and52 s for ETL16, but full-table mapping suggests discard cycles occur once per scan, making the two-volume estimates76 s and44 s. Thus allow approximately2–2.3 minutes per RF source before calibration acquisitions, and verify actual console/runtime behavior. Do not present the printed estimate as measured duration.

Choose the redesign only for a repeatable practical improvement without unacceptable echo modulation, phase instability, ghosts, or signal loss. The latest converged simulations show mixed, modest differences and no compelling overall gain. A tie or inconclusive result favors stock. The centered low-b screen makes the choice provisional: later off-center, profile, diffusion, or multislice failures may require returning to stock. Continue the remaining tests with the selected pulse, including CHESS. ETL32 remains an allowed navigator/stress condition even though it is excluded from the initial RF screen.

## Read these sources before constructing protocols

Resolve disagreements using current source bytes and current converged evidence; distinguish measured findings from model predictions and unverified seeds.

- `docs/v184/README.md`, `CALIBRATION.md`, `chess.md`, `rf_install.md`, and current package manifest/validation records.
- Stock and paired-RF v1.84 PPL/PPR files in `scanner/`, including ETL16/32 and phantom seeds; compare relevant v1.83 code when auditing the reported navigator abort.
- `docs/physical_scanner_experiments_2026-10-16.md` and its referenced data; `10-10-2026_report_methods.md` and relevant experiment analyses for outstanding questions.
- `docs/rf_simulations_2026-10-17/RESULTS.md`, dense/convergence reports, and `docs/rf_design_priorities_2026-10-17.md`. Earlier coarse spatial simulations were unconverged and must not justify RF gain or cross-talk claims.
- Relevant manuals under `scanner/MR-only Manuals/`, available sequence libraries, and existing diagnostic protocols. Verify exact paths rather than assuming a removed manual still exists.
- `tests/test_v184*.py`, `examples/validate_v184.py`, actual-PPL event mapping, and reconstruction/effective-b code as appropriate.

Use primary literature where needed to resolve a scientific question; do not call scanner-specific CHESS seeds universal literature recommendations. Useful starting references are Haase's CHESS paper (https://doi.org/10.1088/0031-9155/30/4/008), Mao on selective presaturation (https://pubmed.ncbi.nlm.nih.gov/1545681/), and the fat-spectrum discussion at https://pmc.ncbi.nlm.nih.gov/articles/PMC3751390/. Water ADC must be interpreted with measured temperature.

## Ordered test blocks and acquisition allocations

The following are budget allocations, not independently validated durations for every final PPR. Derive actual times, and keep a running total. Preserve the established test numbers for traceability; tests 11 and 12 are merged.

| Test | Block | Nominal allocation |
|---|---|---:|
| 0 | Source/protocol audit, vendor compile and load checks | Before acquisition budget |
| 1 | Scout, shim, water/oil spectrum, RF calibration, temperature and reference setup | 5 min |
| 2 | Original RF: ETL8 and ETL16 only, two volumes each | 3 min |
| 3 | Current paired redesign: same two settings; select provisional winner | 3 min |
| 4 | Off-center phase correction, matched bypass/enabled controls | 8 min |
| 5 | Actual slice profile and multislice cross-talk | 6 min |
| 6 | CHESS off, nominal rectangular seed, separate Gaussian seed; calibrate each ON setup | 4 min |
| 7 | Navigator modes and reconstruction, including a complete mode-2 volume | 3 min |
| 8 | Per-row Δ/δ inheritance and mixed-timing acquisition table | 3 min |
| 9 | All-direction water ADC, one PPR | 10–18 min, reconcile below |
| 10 | b0/b10/b100 reference question and small CHESS-on ADC comparison | 3 min |
| 11+12 | Short individual stresses and one valid combined worst case | 7 min |
| 13 | Closing reference/ADC-subset repeat and temperature/drift check | 2 min |
| | Target allocation total | **57–65 min** |
| | Additional contingency acquisition allowance | **Up to 10 min; total ≤75 min** |

Do not spend contingency on an exhaustive RF or CHESS search. If a test fails, record the failure, use a qualified fallback where possible, and preserve time for the core ADC and v1.84 feature checks. Plan compact acquisitions, preferably under 1–2 minutes each outside the grouped ADC PPR, with only the necessary diffusion rows. Group settings into one PPR only when the source actually supports varying them by row; most imaging settings remain global.

### 0–1. Preflight and characterization

Confirm exact PPL, RF library and PPR identities, supported libraries, vendor compilation, memory/IK limit, and WavEd loading before scanner acquisition. Local interpretation is not vendor compilation or hardware qualification. Preserve the frozen source/RF package; put new scanning-plan protocols in a separate directory. Do not silently edit the sequence to make a protocol pass.

Validate all diffusion rows before acquisition: timing, requested b inversion, gradient limits, slice selection and combined gradients, timer readiness, navigator/raw-header/reconstruction consistency, complete phase-encode coverage, row/volume counts, and acquisition duration. Audit late shots and maximum PE gradients, not just the first shot. Use the actual PPL mapper rather than the old hand-translated generator, which does not support v1.84.

During setup, record temperature, central frequency, water linewidth/shim, measured oil-water offsets, geometry, receiver gain and RF calibration. Resolve a pure-water ROI and a pure-oil core with enough pixels to assess CHESS. Keep interfaces/tube walls out of quantitative ROIs. A previous T1=3 s was an assumption; do not report it as measured. A quick relaxation measurement is optional if it fits; otherwise state the uncertainty.

### 4. Off-center phase correction

Explain the fault in plain language: the old sequence had a slice-position-dependent phase error associated with the first refocusing pulse, producing alternating echo phases and potentially ghosts/signal loss. The v1.84 correction is an empirical compensation measured with stock RF, not a universal pulse correction. It changes only the first 180-degree phase:

`effective phcor0 = manual phcor0 + 12 + round(-210 × signed slice frequency / 10000)`

Use mode 0, alpha 90, manual phcor0 zero unless a documented calibration requires otherwise. Compare correction bypassed/enabled with identical conditions at center and both signs of slice offset. Prioritize ±1.2 mm and intended ±2.8-mm positions; ±3.6 mm is a boundary challenge outside the strongest fit evidence and is optional within the allocation. Use compact low-b acquisitions, with a small higher-b confirmation if feasible. Record raw complex echo phase, odd/even alternation, fitted phase ramp, ghosts and magnitude. Existing analysis targets of absolute ramp ≤5 degrees/echo and absolute alternation coefficient ≤5 degrees are starting criteria using the same fitting convention; inspect residuals and wrapping rather than treating a fitted number alone as proof.

For the new RF, remeasure bias/slope and refit if needed; the stock coefficients are only starting seeds. Do not revive the failed v1.83 mode-1 gated/+540 strategy. If phase qualification requires major sequence work, report that separately and use the qualified stock fallback rather than consuming the session.

### 5. Slice profile and cross-talk

Plan a measurement that actually resolves the through-slice profile: a suitable orthogonal readout or a known phantom boundary/geometry with a justified measurement model. Moving a slice through uniform water measures sensitivity variation, not a true slice profile. Do not assume an edge/ramp fixture exists. If the current hardware/phantom cannot yield a defensible profile, explicitly state the limitation and the minimum additional arrangement required; still perform cross-talk measurements.

Compare single-slice signal with the same slice in a three-slice acquisition at matched TR/thickness. For 1-mm slices, use wide spacing as control (2.8-mm center spacing, 1.8-mm gap), then 0.2-mm gap and, if valid, zero gap as challenges. Separate profile width, transition/stopband leakage, integrated signal, and multislice history. Prior water data showed roughly 16–21% signal loss near 0.2-mm gap; changing interleave alone did not fix it. Avoid repeating a broad interleave sweep. If the selected redesign fails this block, return to stock and retain a matched reference for later analysis.

### 6. CHESS: two likely ON setups plus an OFF reference

Use the selected imaging RF consistently. First test the current nominal v1.84 rectangular seed: 710 microseconds, `chess_mul=256`. Second test the existing Gaussian alternative: 7 ms, with the separate `chess_gauss_mul=51` seed. Calibrate the two shapes independently. Include an OFF reference, and an OFF repeat if time allows. The configured -1400 Hz offset is usable only if it matches the measured oil spectrum relative to water. The current 1-ms/6000-DAC spoiler is a seed requiring source/hardware review, not a universal physical prescription.

These amplitudes come from an inferred RF gain model. They are starting values for calibration, not established scanner measurements. Do not reuse the rectangular multiplier for the Gaussian, and do not take the stale 294 value in an older validation JSON as the current default. Evaluate oil suppression AND water retention, signal uniformity, ghosts and timing. Oil has multiple resonances; residual signal is not automatically proof that CHESS wiring failed. Allow only a small targeted frequency/amplitude adjustment if necessary, with a stated reason and remaining budget.

### 7. Navigator checks and the previous halfway abort

The user reports that v1.83 nav mode 2 aborted around halfway, possibly from a gradient amplitude limit. The original error and failed PPR are not yet established; do not claim a proven cause or promise the problem is impossible in v1.84.

Audit the known v1.84 fixes: explicit extra-echo counting instead of scanner Boolean arithmetic, and phase-gradient rescaling after raw-view/header adjustment. Verify all shots, outer PE extrema, intended slices/diffusion amplitudes, ETL8/16 and ETL32 if used. An existing single-row full-volume source-model regression is evidence for its specific configuration, not every proposed protocol.

An additional full-volume source audit completed nav2 at64/128 imaging PE and ETL8/16/32, with three slices, reaching all requested distinct imaging PE values without a source abort. For128PE, raw views/views-per-segment were153/9,153/17 and165/33 respectively; for64PE they were81/9,85/17 and99/33. The checked logical imaging-gradient peaks were within source DAC bounds. However, these long mappings emitted active-channel/matrix-readiness warnings and include interpreter multislice assumptions. This does not establish warning-free physical playback, the cause of the old abort, or feasibility for every diffusion row. Investigate those warnings against manuals/vendor behavior; do not silently dismiss them as harmless.

Before the physical mode-2 challenge, validate the exact PPR in the complete-volume source model. Physically stage a short centered low-b complete volume, then a compact intended multislice low/high-b check. Compare nav modes 0/1/2 where useful, with consistent reconstructed geometry. Mode 1 remains the operational default until mode 2 passes. Use the shortest valid ESP, not an intentionally slowed train. Verify reconstruction policy: v1.84 automatic processing currently disables navigator corrections; assess explicit correction separately where justified.

If mode 2 aborts, capture the exact console error, protocol, diffusion row and shot/PE position; return to mode 1 for the rest of the session. Do not burn the ADC allocation debugging it. Full-volume model checks reduce risk but cannot certify scanner hardware behavior.

### 8. Per-row Δ and δ

Test both `acq_deltas[512]` (big Δ) and `acq_small_deltas[512]` (small δ), in microseconds. Zero inherits the corresponding global scalar independently. Include both zero, explicit global-equivalent values, one zero with the other explicit, and a few genuinely mixed rows with different b-values/directions. Verify row ordering and exported timing metadata. Use only feasible rows after full preflight; possible starting timing pairs are Δ/δ =30/4, 35/4 and 35/5 ms, not guaranteed valid at the baseline TE.

Use ONE sufficiently long global TE for the entire mixed table and matched single-condition controls. Different TE in the controls would confound diffusion timing with T2 decay. Test rejected settings in software before acquisition, not by intentionally provoking hardware aborts. Source limits (Δ≤65535 microseconds, δ≤10000 microseconds) do not guarantee physical feasibility. A rejected row must not be silently clipped or assigned a different b/TE.

### 9. All-direction ADC in one PPR

Use the selected RF and CHESS OFF for the primary ADC comparison. Suggested compact geometry: 128 read samples, 64 imaging PE lines, FOV35 mm, ETL16, nav1, TR2000 ms, one average, four discard cycles, three 1-mm slices in one batch with wide spacing. Keep TE/ESP/TR and Δ/δ fixed across all rows and use the shortest valid timing for those constraints.

Use 14 directions: ±x, ±y, ±z, plus four independent body diagonals and their negatives (eight diagonal directions). Normalize vectors correctly and encode them using the source's actual PPR conventions. Use four nonzero shells: b100, b300, b600 and b1000, giving 56 directional rows. Add FOUR b10 reference rows distributed through the table, for 60 rows total. Pair positive/negative directions reasonably close and interleave references to reduce drift confounding. Provide the exact row order and valid integer/DAC encoding. Do not silently duplicate a full b10 reference for every direction and expand the session.

For this nav1/ETL16 configuration, the expected header is `no_views=80`, `views_per_seg=16`; set `no_diff_acq=60` and `no_experiments=60` for one pass. Confirm these semantics in the actual source: `completed_ex` increments per row before the next diffusion-row jump, and the table repeats only when the cumulative completed count remains below `no_experiments`. Three slices in one batch do not triple duration.

IMPORTANT OPEN TIMING ISSUE: the printed formula gives `60 × (5 shots + 4 discard cycles) × 2 s =1080 s =18 min`. A fresh full-table audit found `disacq_cnt` initialized once near line2354, a commented reset near2517, and an increment/clamp near4518–4525. Two-row event mapping showed the four discard cycles adding8 s ONCE across the table. If confirmed, runtime is approximately `(60 ×5 +4) ×2 s =608 s =10 min08 s`, with roughly10 s per subsequent row, not18 s. Independently reconcile actual control flow, event times, console duration and acquired dimensions. Record both the conservative displayed allocation and the best execution estimate until resolved. Never remove dummy cycles to force the budget, and do not claim four per-row preparation cycles when the source only supplies them at scan start. Assess row-change/centric transient bias and whether a short targeted repeat or settled reference is necessary; do not assume the first acquired shot of each new b condition is in steady state.

Fit water ADC with uncertainty, residuals and direction/polarity comparisons. A shared low-b reference is reasonable for this isotropic-water screen but its actual b/direction and drift must be represented correctly; do not pretend it is a direction-matched zero-gradient measurement. Inspect fits with a free intercept and the nonzero shells as an additional check. Distinguish requested from modeled effective b, include relevant imaging/crusher cross terms, and label the instantaneous-RF/pathway limitations. Exclude noise-floor dominated measurements and oil/interface voxels. Earlier z-direction ADC differences motivate the polarity/diagonal checks; isotropic water should not be interpreted as tissue anisotropy. Do not use b3000/b6000 as mandatory water ADC fit points.

### 10. Low-b references and CHESS effect on a small ADC subset

Check b0, b10 and b100 with otherwise identical settings; earlier scans had a weak/artifactual b0 first echo. Use the same minimal direction subset for CHESS OFF versus the chosen CHESS ON setup, rather than repeating all 14 directions. Keep timing and RF matched. Quantify water ADC/signal change and oil suppression; suppressed oil near the noise floor is not a valid oil ADC measurement.

### 11+12. Compact stress block

Combine the previous individual-stress and worst-case tests. Choose a few short single-factor challenges, followed by ONE combined physically valid worst case. Candidates are ETL32, longer TE, shorter permitted TR, thinner slices, and thin/zero gaps; include a diffusion challenge only within validated gradient/timing limits. Use a small low/high-b subset and the most informative axis, not a full direction/shell table for each stress. Keep acquisitions short and avoid a factorial sweep. State the control for each challenge and distinguish expected signal loss from implementation failure. Do not shorten ESP below the source/console limit.

T1 is a sample property, not an acquisition setting. With this unchanged phantom, use shorter TR to challenge incomplete recovery. Do not claim this creates a shorter-T1 sample. Temperature/composition changes would alter the comparison and potentially water ADC. High-b signal at the noise floor can characterize worst-case detectability but not reliable ADC.

### 13. Closing repeat

Repeat the selected RF reference and a small ADC subset at matched settings, remeasure temperature and central frequency, and quantify drift/repeatability. Compare like RF with like RF; an opening stock reference alone does not establish redesign drift. Retain a selected-RF opening reference from its screening block. Record any fallback, recalibration, gain change, or parameter change explicitly.

## Required deliverables

1. A concise ordered test table: purpose, exact settings, PPR grouping, number of rows/volumes/slices, calculated scan time, expected outcome, quantitative measurements, pass/fail or decision rule, and fallback.
2. A dependency-aware run sheet with RF selection, phase/profile qualification, CHESS choice, navigator fallback, and mandatory versus optional tests. Target approximately57–65 minutes, resolving the dummy-cycle timing discrepancy, and give explicit useful cuts/additions that keep total acquisition within45–75 min. Do not add redundant scans merely to consume the allowance.
3. Concrete standalone PPRs in a new scan-plan directory, if repository access permits, plus a manifest linking every PPR to the correct frozen stock/new-RF PPL and RF libraries. Preserve scanner-compatible encoding/line endings and valid header/row conventions. Do not overwrite source candidates, experiments, or calibration history. If file access is absent, provide exact parameter/row tables and clearly mark anything not validated. Do not invent completed validations.
4. Source-driven validation of every proposed PPR, including complete-volume navigator checks and actual duration/volume counts. Distinguish model pass, vendor compile, console acceptance, and physical measurement. Explain any unresolved issue before presenting the plan as runnable. If a sequence defect is found, report a minimal proposed fix separately; do not silently change the frozen PPL/RF implementation.
5. A compact analysis and recording checklist: raw complex data/navigators, exact sources and PPRs, temperature, frequency/shim, RF/RX gains, image/echo signal and phase, SNR method appropriate to reconstruction/noise, profile/cross-talk, CHESS water retention/oil suppression, requested/effective b, ADC fits and uncertainty, abort logs and drift. Preserve original data; avoid automatic rescaling that hides comparisons.
6. An independent lowest-tier subagent review of scientific controls, source feasibility, header/reconstruction consistency, and the full time ledger. The primary model resolves disagreements and signs off the integrated plan.

Write in plain language suitable for the operator. Explain technical settings only when they affect a decision. Cite local evidence and primary sources where relevant. The goal is a compact, executable qualification session for v1.84 with a limited RF comparison, not an open-ended research program.
