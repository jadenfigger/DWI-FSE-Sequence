# v1.84 source audit for the phantom plan

Audit scope: source and model behavior only. No scanner compile, console acceptance, or physical behavior is established here. The current scan-plan prompt is in `docs/v184/scanning_plan_llm_prompt.md`; the requested `experiments/2026-10-18_v184_scan_plan` directory did not exist when this audit began.

## Findings for the operator plan

### Console `DISCARD` and the four dummy cycles are different controls

`scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl:109` declares `DISCARD 0, 128, 6, no_discard`; this controls digital-filter output samples. The EVO Pulse Sequence Program Manual, section 2.2.3.3 (printed p.20), says the DSP first discards two buffered input points, then applies the user-set DISCARD count to filtered output points. This is not a count of dummy TRs.

The independent dummy-cycle setting is `no_disacq`. The PPL initializes `disacq_cnt=0` once at `experiment_loop` (`:2352-2355`), while the reset at `:2517` is commented out. At `:4518-4525` it increments after a completed slice acquisition and clamps to `no_disacq`; the `disacq_loop` then precedes the imaging-view loop. With a one-slice, one-batch plan, four dummy cycles are therefore paid once at the beginning of the scan, rather than once for each diffusion row or `no_experiments` volume. The printed validator estimate at `:3425-3431` instead adds `no_disacq` to the shot count and multiplies that total by `no_experiments`.

For the compact two-volume screen at TR 2 s, no averages, and one slice: ETL8 has 16 imaging shots plus one nav1 shot per volume; ETL16 has 8 imaging shots plus one nav1 shot. The printed formula gives 84 s and 52 s, respectively. If the counter behaves as the source flow indicates, the estimate is `(2×17+4)×2=76 s` and `(2×9+4)×2=44 s`. Treat those as source-derived estimates pending actual console/runtime timing. This conclusion is specific to the one-batch, one-slice setup; slice batching, gating, averages, and the scanner's handling of acquisition dimensions can change elapsed time.

### `completed_ex` counts volume-table passes; `no_experiments` is the requested total volume count

The source rejects `no_diff_acq<1`, requires `no_experiments % no_diff_acq == 0`, and requires `no_experiments >= no_diff_acq` (`:765-778`). `completed_ex` is reset once before `experiment_loop` (`:2353`) and incremented only after the image/slice/average loops, immediately before the next diffusion-table row or loop termination (`:4561-4568`). Thus a table of 60 rows requires `no_diff_acq=60`, `no_experiments=60` for one pass. A table of 10 rows with `no_experiments=10` is one pass; using 20 asks for a second pass. For the test PPR, do not infer rows solely from a UI label: check its `no_diff_acq`, `no_experiments`, and array contents.

The manual's EXPERIMENT_ARRAY description (section 2.2.5.5, printed p.32) says it defines the experiment-array dimension. Its data-storage discussion (section 5.3, printed pp.129-130) places experiments outside slice and view acquisition. In the PPL implementation here, `completed_ex` advances after slice batching, so three slices do not multiply the experiment count, though they do multiply imaging work if acquired sequentially.

### Navigator headers must reserve the navigator echoes without losing requested imaging PE

For nav1, `no_views_eff=no_views-views_per_seg` (`:974-999`): use raw header `PE+ETL`, `views_per_seg=ETL`. For nav2, the console's raw header groups one navigator echo with each shot. The source first stores raw view count, changes internal ETL from `ETL+1` to `ETL`, converts the raw count to imaging views, and rescales `gp_init_var` by converted/raw counts (`:597-605`). The v1.84 fix matters because v1.83 performed the conversion but did not rescale the phase-gradient calibration. v1.84 also expresses the extra crusher echo as an explicit conditional (`:1428`); its builder comment records that this replaces `views_per_seg+(nav_on==2)` and avoids relying on scanner/PPL boolean arithmetic (`examples/build_v184_ppl.py:69-70`). These fixes address header/gradient mapping and the extra echo bookkeeping; they do not establish why the earlier v1.83 scan reportedly aborted.

| Imaging PE | ETL | nav0 raw views / VPS | nav1 raw views / VPS | nav2 raw views / VPS |
|---:|---:|---:|---:|---:|
| 64 | 8 | 64 / 8 | 72 / 8 | 81 / 9 |
| 64 | 16 | 64 / 16 | 80 / 16 | 85 / 17 |
| 64 | 32 | 64 / 32 | 96 / 32 | 99 / 33 |
| 128 | 8 | 128 / 8 | 136 / 8 | 153 / 9 |
| 128 | 16 | 128 / 16 | 144 / 16 | 153 / 17 |
| 128 | 32 | 128 / 32 | 160 / 32 | 165 / 33 |

These headers follow the current source contract. The nav2 counts for 64/128 PE and ETL8/16/32 are also stated in the scan-plan prompt, which reports a full-volume source mapping reaching the distinct imaging PE values at three slices. An ETL32 check still has to pass the exact planned b rows and slice positions before it is called runnable.

### Full-volume validation needs all rows and late shots

The current `tests/test_v184.py` has useful but bounded coverage: it tests nav0/1/2 echo counts on the initial train (`test_nav_mode_two_has_nine_lines_and_nav_zero_one_keep_eight`), two diffusion rows and their row-specific Δ/δ values, and invalid-row preflight before playback. These are not full-volume guarantees for a proposed scan plan. `examples/validate_v184.py` explicitly calls its gates source-model/static-source checks and says they are not vendor compilation or scanner qualification.

For each final exact PPR, map the actual PPL through the complete requested playback, including every dummy cycle, row, volume repetition, imaging shot, and slice. Fail the validation if the interpreter reaches its shot cap before normal completion. Record per row and per slice: visited imaging PE values, their count and uniqueness, lowest/highest PE, first and last shot indices, b/direction/Δ/δ values, RF and ADC counts, timer overruns, rejected/ignored gradients, unready matrices, and abort/error messages. Require the requested 64 or 128 distinct imaging PE values for every row/slice, with navigator samples tallied separately. Inspect the final PE shots and outer PE extrema explicitly; a one-shot or initial-shot test cannot validate late phase-encode extrema. Repeat the audit for the exact stock and paired-RF PPLs if both will be scanned.

A full-volume nav2 run previously summarized in `docs/v184/scanning_plan_llm_prompt.md` covers 64/128 imaging PE, ETL8/16/32 and three slices, but that is not proof for a different row table or exact PPR. It also does not replace per-row checks of worst-case diffusion amplitude and combined gradients.

### Active-channel and matrix-readiness warnings are unresolved

The EVO manual directly documents a real hazard: `MR3040_SetList` only works when the specified channel is inactive; it has no effect on an active channel (section 3.5.6, printed p.72). `MR3040_CreateMatrix` cannot target the currently active matrix (3.5.16, printed p.75); `MR3040_MatrixStatus` exposes CALCULATING and COMPLETE flags (3.5.18, printed p.75), and `MR3040_SelectMatrix` warns that unpredictable results occur if calculations are made on the active matrix (3.5.19, printed p.76). These warnings make active-channel and matrix readiness checks relevant rather than cosmetic.

The local interpreter warns when it sees `SetList` on an active channel (`dwfse/ppl/interp.py:256`) or matrix use before modeled readiness (`dwfse/ppl/events.py:76-81`). However, the interpreter explicitly labels its modeled `complete()` synchronization behavior as an inference from self-consistency and prior acquisitions (`dwfse/ppl/interp.py:47`), not a fact established by the manual. The manual's `complete()` reference concerns acquisition completion/digital filtering (section 3.3.1.20, printed p.56); it does not document that `complete()` waits for gradient channels or proves matrix readiness. Therefore the model's warning-free/ignored-event result is not enough to dismiss warnings in a long mapped traversal. Keep them as unresolved until the exact sequence is vendor-compiled/simulated or scanner timing/status evidence confirms the relevant channel/matrix state. Do not claim physical mode2 qualification from the local mapper.

### TE/ESP boundary for the proposed screen

The current paired-RF and stock PPR builders set TE44 ms and ESP11 ms as seeds (`examples/build_v184_ppl.py:184-201`); these are defaults, not proven minima. Source minimum-TE logic varies with diffusion timing and gradient/crusher parameters (`scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl:2747-3035`), and timing-mode audits use modeled event centers, not scanner timing. The current planning prompt reports that a nav2 source-model boundary challenge at 128 read samples, 40 kHz, Δ30 ms, δ4 ms and three slices passed TE43/ESP11, failed TE41-42 and failed ESP10; it also reports a displayed minimum of 40.332 ms that did not equal the actual accepted boundary. Use this only as a boundary to check: it is nav2, source-model evidence and is not an established nav1 or console minimum. For each ETL and each source, obtain the shortest matching TE/ESP accepted by the actual console at the fixed read bandwidth and Δ/δ, then map and vendor-validate that exact PPR. Keep the console's accepted result and the source's printed minimum separately in the run record.

## Evidence index

- Current source: `scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl` (line references above).
- v1.83 comparison: `scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl` (`nav_on==2` header conversion lacks `gp_init_var` rescaling).
- Source-model gates: `tests/test_v184.py`, `tests/test_v184_recon.py`, `examples/validate_v184.py`, `examples/audit_v184_timing.py`, `dwfse/ppl/run.py`.
- Manual: `scanner/MR-only Manuals/Sequence manuals/EVO Pulse Sequence Program Manual.pdf`, sections 2.2.3.3, 2.2.5.5, 3.3.1.20, 3.5.6, 3.5.16-3.5.19, and 5.3.
- Existing scan-plan context: `docs/v184/scanning_plan_llm_prompt.md`.

## Follow-up: executed nav1 TE/ESP grid and compact volume counters

### Exact source-model grid

I mapped the current stock (`scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl`) and paired (`..._newrf.ppl`) programs with their ETL8 PPR seeds using `dwfse.ppl.run.map_events`, `rf_latency_us=3.0`, and `examples.validate_v182_v1912.NOMINAL`. Overrides fixed the center slice, one slice/batch, 128 read samples, `sample_period=250` (40 kHz), PE128 with nav1 header 136/VPS8, Δ30,000 µs, δ4,000 µs, TR2,000 ms, b10, four dummy cycles, CHESS off, and `report_on=1`. This is a source-model boundary check, not vendor or console acceptance.

| TE / ESP | Stock | Paired RF | Output / notes |
|---|---|---|---|
| 41 / 11 ms | Rejected before RF/ADC | Same | `TE too short: pre-180 balance = -7115 ticks` |
| 42 / 11 ms | Rejected before RF/ADC | Same | `TE too short: pre-180 balance = -2115 ticks` |
| 43 / 11 ms | 9 RF-library pulses, 8 ADCs | Same | Passes source preflight and reaches first nav1 train |
| 44 / 11 ms | 9 RF-library pulses, 8 ADCs | Same | Passes source preflight and reaches first nav1 train |
| 43 / 10 ms | Rejected before RF/ADC | Same | `esp too short: increase esp to at least 11 ms` |
| 44 / 10 ms | Rejected before RF/ADC | Same | Same ESP rejection |

All six mapped cases had zero timer-overrun flags and zero gradient flags. The passing cases report `Minimum TE = 40332 us` and `Minimum esp = 11 ms (10502 us)`; the 40.332-ms displayed TE minimum is not sufficient for the actual TE balance branch. Passing cases also emit 16 `matrix_active` interpreter notices in this bounded traversal, so “pass” here means only that timing preflight proceeds and events are emitted; the matrix warning remains unresolved as above. The stock/paired match indicates that changing the RF library does not alter this source-model boundary for the tested condition. Check each final PPR in the vendor console and preserve console acceptance separately.

### Compact nav1/nav2 PE and dummy-cycle audit

I mapped two completed ETL16 volumes at one slice, PE128, b10, Δ30/δ4, TR2 s, `no_disacq=4`, using `max_shots=40`. The nav1 raw header was 144/VPS16 and nav2 was 153/VPS17. Both traversals emitted both requested `completed_ex` values. Per volume, after removing records marked `Dummy_Cycles=1`, each mode had exactly 128 distinct imaging `gp_mul` values, from −64 through +63. Nav samples remain separate at PE zero; nav1's 144 ADCs/volume comprise 128 imaging plus 16 volume-nav echoes, while nav2's 153 comprise 128 imaging plus its 25 navigator echoes (one volume train and one per imaging shot, as modeled).

Across both volumes, nav1 generated 352 ADC records: 64 marked dummy (four ETL16 dummy trains, once at scan start), then 144 per volume. Nav2 generated 374 ADC records: 68 marked dummy (four ETL17 dummy trains), then 153 per volume. The observed `Dummy_Cycles` flag count therefore confirms the counter-level conclusion that the four dummy trains occur once for this two-volume, single-batch/single-slice mapping; it does not prove scanner elapsed time. These results are limited to one diffusion row, one slice, and this specific ETL/header combination. They do not replace full planned-table mapping.

Do not add a three-repeat randomized RF block on the basis of source behavior: the operator request specifies two repeat volumes per RF/ETL condition, and the source audit supplies no evidence that a third repeat is needed. A uniform-water signal-versus-offset scan is also not a slice-profile measurement; it measures sensitivity variation with position. Keep the existing plan wording that requests a defensible boundary/orthogonal profile measurement if the available phantom geometry supports it, and labels an unavailable true profile as unresolved.

### Boundary follow-up across ETL8/16 and both RF sources

The executed grid above was repeated for ETL16 (`no_views=144`, VPS16) as well as ETL8, using the corresponding stock and paired PPR seeds. All 24 combinations had the same result: TE41/42 at ESP11 emitted no RF-library/ADC events and were rejected by the pre-180 balance; TE43/44 at ESP11 emitted 9/8 (ETL8) or 17/16 (ETL16) RF-library/ADC events with zero timer and gradient flags; TE43/44 at ESP10 emitted no RF/ADC and were rejected because the minimum ESP is 11 ms. Both sources printed minimum TE 40,332 µs and minimum ESP 10,502 µs. The passing runs carried 16 `matrix_active` interpreter notices for ETL8 and 32 for ETL16.

This supplements the earlier caution: the nav1 exact centered single-slice grid has now been checked in the repository event model, and it matches the reported nav2 boundary for these settings. It remains model evidence only. The exact check used TE/ESP and diffusion values specified above, one slice, report-on, nav1 and 40-kHz 128-sample readout; three-slice and final console PPR checks remain separate.

### Slice loop interpretation and volume accounting

The sequence loop order is `slice_batch_loop` → `disacq_loop` → `phase_encode_loop` → `view_block_loop` → `multislice_loop` (`:2511-2536`), with `disacq_cnt` incremented only after the slice batch completes (`:4510-4525`). Thus a three-slice batch traverses three slices within each shot/table view and advances the dummy counter after that batch; it does not imply three independent complete volume tables. The printed duration formula multiplies by `no_slices/batch_slices` (`:3428-3430`), so three slices in one batch have multiplier one in that estimate. A full three-slice event mapping is not required to establish this control-flow fact; physical per-slice timing still depends on scanner behavior.

The one-slice/two-volume ETL16 nav1 source mapping emitted 22 shot events total: 18 volume/nav1 shots plus four initial dummy shots. `Dummy_Cycles=1` marked 64 ADC records (4×16 echoes) across the entire two-volume run; the two actual volumes each emitted 144 ADCs (128 imaging +16 nav1). The corresponding nav2 mapping emitted 22 shot events and marked 68 dummy ADCs (4×17), with 153 ADCs per actual volume (128 imaging +25 navigator). Both nav1 and nav2 had exactly 128 distinct imaging `gp_mul` values from −64 to +63 per volume after excluding dummy ADCs; navigator PE-zero samples were included as navigator events and not counted as imaging lines. The modeled ADC-event endpoint was around 42.26 s; this is not full scan elapsed time because the terminal TR/setup tail is not represented by the last ADC timestamp.

Navigator PE bookkeeping detail: the coverage tally used imaging-only ADC events (`Dummy_Cycles=0`, `nav_cnt=1`; for nav2 also `echo_cnt < views_per_seg`). For each completed volume this yields exactly 128 ADC events with 128 distinct `gp_mul` values, −64…+63, in both nav modes. The excluded navigator ADCs are 16 per nav1 volume (`nav_cnt=0`) and 25 per nav2 volume (the 16-echo volume navigator plus one final PE-zero echo for each of nine shots); the excluded events carry `gp_mul=0`. The full raw ADC counts remain 144 (nav1) and 153 (nav2) per volume.


## Follow-up: T8 seven-row timing packet and phase-encode calibration

### Seven-row T8 TE/ESP boundary with corrected global fallbacks

I used the current generated T8 combined PPRs (`experiments/2026-10-18_v184_scan_plan/{stock,newrf}/T8_TE_tune_combined_*.ppr`) with their seven configured diffusion rows, nav1, ETL16, 64 imaging PE (`NO_VIEWS=80`, VPS16), 128 read samples at 40 kHz, four dummy cycles, one centered slice, and ESP11 ms. The PPR's zero global Delta/delta defaults make rows with a zero table entry inherit zero; to audit the builder fix I explicitly overrode global `big_delta=30000` us and `sm_delta=4000` us. I swept global TE 43–55 ms using the actual stock and paired PPLs, `rf_latency_us=3`, `NOMINAL`, and a one-shot cap. v1.84's full diffusion-row preflight occurs before the first emitted shot, so this checks all seven rows; at TE49 the preflight event record contains all seven row indices before playback. It is still a model check, not a vendor compile or console acceptance.

**Shortest passing modeled global timing is TE49 ms / ESP11 ms for both sources.** TE48 is rejected by `TE too short: pre-180 balance`; TE45 also hits the reported TE minimum; TE43/44 abort on the 35-ms Delta rows with `V184 E037` / `E038` (big Delta exceeds the maximum allowed for the selected TE). At TE49 both stock and paired source reach the first ETL16 train (17 RF-library pulses / 16 ADCs) with zero timer and gradient flags and no hard timing/Delta errors. The printed per-row minimum TE is lower (typically around 40.432 ms, with later rows differing), and minimum ESP prints 10.602 ms (rounded to 11 ms); neither printed minimum alone predicts the combined table's accepted TE. The `V184 E042 x y z` messages are the source's direction report, not errors.

The three same-global-timing controls were also mapped at TE49 / ESP11, global Delta30 ms / delta4 ms. `b100_x30_d4`, `b300_y35_d4` (named control's actual row uses Δ30/δ4), and `b600_z35_d5` all reached the first ETL16 train for both sources with zero timer/gradient flags and no hard timing error. The last control printed row minimum TE41.432 ms; the shared TE49 remains necessary to match the combined table. Two volumes are requested in each control PPR; the one-shot model cap checks its setup and first train only, not full acquisition duration.

### Why phase-encode calibration must follow raw header size

The builder's scaling rule matches both source math and recorded acquisition evidence. The EVO manual says the PPL `FOV` keyword causes ParSetup to write `PHASE_VAR` as the multiplier used to achieve the requested FOV (EVO manual §5.9.3, printed p.154). In v1.84 the PPL comments that `gp_init_var` is the initial PE value passed from ParSetup and computes `gp_inc = scale(templ1, 2, no_views)` (`scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl:1619-1636`). For nav1, runtime `no_views` remains the raw header count while `no_views_eff` removes the navigator train (`:974-999`); keeping the same PE step therefore requires scaling the header-supplied `gp_init_var` in proportion to raw views. Historical records confirm this: the 2026-10-07 audit reports ETL8 scans embedded `gp_init_var=-1000`, `SMY=0.0305406` at raw136 and ETL16 scans `-1059`, `0.0323371` at raw144, i.e. the same 144/136 raw-header scale. Sidecar PPRs for several scans were stale, so use the MRD-embedded protocol as the acquisition record.

The 2026-10-12 nav audit documents the failure mode: v1.83 nav2 scans at raw153 retained `gp_init_var=-1125`, but source conversion reduced the internal view count to136 without correcting that value, producing a 1.125× PE step and inferred phase FOV31.1 mm instead of35 mm. v1.84 stores raw views, converts the count and rescales `gp_init_var` by converted/raw (`scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl:597-605`); combined with a ParSetup-consistent raw-header PPR of −1125 at raw153, this returns the internal value to −1000.

Therefore a copied ETL16 seed with raw144 but stale `gp_init_var=-1000` / `SMY=0.0305406` is geometrically inconsistent for nav1; the historically supported matching values are `-1059` / `0.0323371`. The plan builder uses `gp_init_var=-round(1000*raw_views/136)` and `SMY=0.0305406*raw_views/136` (`build_scan_plan.py:210-214`), which gives each new raw header the corresponding ParSetup-style scale. For nav2, the source conversion then rescales `gp_init_var` to the internal header convention. Keep both PPR values synchronized with each protocol's raw `NO_VIEWS`; do not copy the ETL8 136-view calibration into an ETL16/ETL32 or PE64 protocol. This derives the expected scale from manual semantics, source equations and historical acquisition records; it is not a fresh scanner calibration for the new protocol.

## Final plan supersedes prototype observations
The sealed final PPRs and final_validation reports supersede any earlier prototype-control observations above. Final T8 controls have explicit Delta/delta entries 30/4, 35/4 and 35/5 ms at the matched global TE49. The final EOF-array workaround preserves their reconstructed timing metadata. Current final traversals report active-matrix and multislice-assumption notices, but no active-SetList or matrix-readiness violations. Those remaining matrix notices still require vendor resolution. See LOCAL_VALIDATION.md for exact counts and actual source-model duration.

