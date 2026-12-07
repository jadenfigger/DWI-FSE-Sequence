# Final local validation record

Date: 18 October 2026. No vendor compiler, WavEd/controller, console, physical phantom or acquired scanner data was accessed for this preparation.

## Exact final PPR checks

`final_validation/summary.json` contains **100 final PPR records**, sealed only after matching each PPR SHA256, current source SHA256, intended stock/new-RF branch and paired libraries. Every record is `CONTROL_FLOW_PASS_PLAYBACK_WARNINGS`; **none is a warning-free hardware qualification**. Development results in `validation/` are superseded by these sealed records and are not release evidence. Use manifest links to the sealed records.

All 100 final PPRs completed actual-PPL traversal with the requested row/volume/slice/shot counts, all table rows checked before RF/ADC, complete PE coverage in every volume and slice, raw ADC/header agreement, Latin-1/CRLF and 512-element tables, exact requested row/timing/phase/geometry/calibration fields, source b inversion, and combined logical-axis gradient limits. All scalar/table comparisons and synthetic reconstruction timing/PE/nav-split contracts passed. The model traversed dummies, volume navigators, all imaging shots, slice batches and final TR; it did not stop after the first shot or halfway through a volume.

Both primary ADC PPRs finished all60 rows,60 volumes,3 slices, raw80/VPS16,912 slice-shot events, and180 volume/slice coverage groups with64 distinct imaging PE values each. Complete modeled elapsed time was **609.253099 s stock / 609.253107 s paired**. The simple `(60*5+4)*2` estimate is608 s; source initialization/preflight/setup contributes about1.253 s. Neither number is a measured scanner duration. The conservative printed formula remains1080 s until console/runtime and physical stored dimensions resolve the discrepancy.

The stock selected route has42 PPR acquisitions. Their complete modeled elapsed times total2413.499082 s, compared with2410.2 s from the simple formula. The plan's10-s source-initialization allowance covers this3.299-s modeled excess. Add300 s setup/RF calibration acquisition cap and120 s CHESS calibration acquisition cap: arithmetic plan2840.2 s (47:20.2; round up47:21); conservative3737.4 s (62:17.4; round up62:18). Full600-s contingency yields4337.4 s (72:17.4; round up72:18), under4500 s. Manual loading, adjustments and analysis are recorded separately; scans made during those tasks still count as acquisitions. Vendor setup/calibration protocols are not available here, so these are explicit caps rather than validated scanner durations.

## Warnings retained, not concealed

Across100 final traversals:178,912 `matrix_active` notices,4,224 multislice-order `assumption` notices,248 `rf` dwell-mismatch notices in Gaussian CHESS cases, and6 `narrowing` notices. There were **zero timer-overrun, gradient-channel/range, RF amplitude-range or ADC state errors** in these final traversals, and zero modeled undefined/unready matrix-use intervals. Maximum combined logical-axis peak across the bundle was9540 DAC, below32767; this does not certify installed gradient calibration/slew/thermal limits or playback under the unresolved matrix semantics.

The matrix notices remain a scanner-release hold: manual restrictions on active matrices cannot be dismissed because local control flow completed. Multislice time-to-position order is modeled sequentially and cannot validate the installed controller's storage/order behavior. Gaussian CHESS explicitly programs waits70 (7 us) against a library seed dwell200 (20 us); the model reports that difference. It is the intended existing7-ms alternative, but programmed dwell, frame loading and physical calibration still require vendor/WavEd acceptance. T8's35000-us Delta entries narrow to signed16-bit representation in the interpreter; the source decodes the unsigned timing back to35 ms, and both acquired-event timing and reconstructed metadata were checked. No out-of-range timing was silently clipped.

## Timing and reconstruction issues resolved in the plan files

Fresh nav1 stock/paired ETL8/16 boundary checks acceptedTE43/ESP11 in the source model, rejectedTE41/42 andESP10, despite the printed40.332-ms TE minimum. The complete seven-row mixed packet first acceptedTE49; matched controls use the sameTE49. Vendor acceptance of these minima remains pending.

The combined ETL32/TE60/three0.8-mm-slice stress rejectsTR1000 (modeled minimum about1263 ms). Final combined PPRs useTR1300 and symmetric[-0.8,0,+0.8]-mm centers and complete normally. The single-factor short-TR control remainsTR1000 with ETL16, isolating recovery.

Exact reconstruction checks exposed a final-array-at-EOF parser defect: the real distributed PPR can acquire delta5 but export inherited delta4. New plan PPRs move an existing scalar record after the final timing array; all final mixed timing exports now match playback. A minimal separate proposed parser fix and regression are in`PROPOSED_FIXES.md`; no frozen sequence or historical data was changed. The current v1.84 automatic navigator policy is off/off. Synthetic header/PE splitting and timing sidecars were checked for each final PPR; no physical MRD reconstruction or image quality is claimed.

## Existing regression and package evidence

Focused existing regression: **39 tests and10 subtests passed**, zero failures, recorded in`regression.xml` (source events, build/static, CHESS, reconstruction, stock RF library and paired RF libraries). These regressions are additional bounded checks; the per-PPR full traversals are the final plan evidence.

The current package's read-only `validate_final_evidence()` check passed against the current frozen bytes. Current paired design SHA256:2603034c31b9d80537052fb2d6752d176c68e005d1fd72acedbbadd78933d326; paired PPL SHA256:cb97fb4ff16aaf7e0263209ce41dde54852c77bd1badd423baff4a0c09abd5cb. This verifies provenance/declared model gates, not the convergence of every earlier simulation or scanner performance. The converged focused report, not coarse rankings, controls scientific interpretation.

The plan validator uses indexed gradient histories and an equivalent present-time lookup fast path so full tables can be traversed practically; it does not change PPL instructions, RF libraries, model timing or warning logic. Clock-history lookup parity was checked including duplicate timestamps/historical queries. Model engine hashes and assumptions are recorded in the manifest/individual reports. The preexisting modified workspace files were preserved; only the new scan-plan directory was created/edited for this task.

## Remaining acceptance stages

| Stage | Status |
|---|---|
| Exact PPR/source/header/row/PE/gradient/timing model traversal | Complete,100 records with playback warnings |
| Independent lowest-tier scientific/source/header/budget review | See final`REVIEW.md` |
| Vendor compilation and actual IK/image limits | Not performed |
| WavEd and controller library/dwell loading | Not performed |
| Matrix/channel playback warning resolution | Pending; release hold |
| Console minimum TE/ESP, calibrated geometry/FOV, accepted acquisition durations/dimensions | Not performed |
| Source-specific physical RF calibration and CHESS calibration | Not performed; seeds only |
| Physical phase/profile/cross-talk/CHESS/nav/ADC/temperature/drift results | Not acquired; true profile deferred for stated phantom |

Primary scientific sign-off: the preparation is ready for vendor/operator review with stock as the default/tie fallback. Scanner-release sign-off is withheld until the listed physical/vendor gates are documented.
