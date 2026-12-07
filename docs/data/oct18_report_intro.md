# v1.84 water/oil phantom qualification, 18 October 2026

**Results report and recommendations for the rat pilot on Monday 19 October and the full session on Tuesday 20 October 2026.** All 48 valid acquisitions were analyzed from raw complex data. The [existing catalog](../experiments/scan_catalog_2026-10-18.md) supplies acquisition chronology and protocol-versus-plan comparisons; this report adds reconstruction validation, quantitative results and scientific decisions. No raw acquisition, frozen sequence, or existing reconstruction implementation was modified.

## Principal findings and decision

**Use stock RF and rectangular CHESS as the starting candidates. The off-center phase problem remains unresolved, so today's data support a centered-slice FSE pilot, not unconditional approval of a whole-brain multislice FSE protocol.** ETL8 is the conservative anatomy/quantification starting point; ETL16 is a useful speed comparison. Retain TE43/ESP11/TR2000 ms, 1-mm thickness, navigator mode 1 and four startup dummy TRs. Recalibrate with the animal and its coil before using the phantom settings.

| Question | Answer from this session | Decision against the plan |
|---|---|---|
| RF winner | Paired RF adds only 0.59% water signal at ETL8 and 0.91% at ETL16; no consistent SNR benefit, higher ETL16 ghosts | Paired candidate fails the >5% improvement rule; retain stock under the predefined rule |
| First-refocusing phase law | Center passes; all four tested nonzero offsets fail in both repeats, even with correction enabled | Off-center qualification FAIL; no validated replacement coefficients |
| Cross-talk / minimum gap | Center losses 0.8%, 27.7%, 37.6% for gaps 1.8, 0.2, 0 mm | 1.8 mm is the smallest **tested** gap meeting the signal criterion; phase qualification is a separate failure |
| CHESS shape | Rectangular oil reduction 72.9%, water retained 99.3%; Gaussian oil reduction 35.6%, water retained 98.9% | Rectangle PASS; Gaussian seed FAIL |
| Navigator 2 | Both centered repeats and the wide low/high-b scan are complete, correctly split and reconstructed | Stored-volume/layout PASS; no motion benefit established |
| Per-row timing | Explicit/inherited equivalent rows agree within about 1%; source events use the intended independent timings | Model/metadata inheritance PASS; only b100 has a timing-matched isolated control |
| Dummy-cycle timing | Four startup dummy TRs occur once for the whole PPR; all slices in one batch share the TR | T9 acquisition estimate is 10:08, rather than 18:00 |
| Water ADC and z bias | Central ADC is about 1.86-1.90 x10^-3 mm2/s across weighting choices; effective b explains most signed z contrast, leaving a 0.7-2.0% z/xy difference depending on weights | Central slice is the primary water benchmark; absolute calibration lacks measured temperature and gradient telemetry |
| b0 versus b10 | b0 image/echo-1 behavior is still anomalous and row history is incompletely controlled | Retain b10 for the reference; do not silently replace it with b0 |
| Drift | Matched stock reference +4.20%; matched paired reference +5.03% over about 65 min | Stock below the practical 5% flag; paired marginally exceeds it |
| Stresses | No missing volumes/lines; ETL32 increases ghosts; short TR, narrow gaps and combined settings lose substantial signal | Complete playback is not image-quality qualification; avoid ETL32, TR1000 and touching slices for routine pilot use |

ADC numbers, conditional uncertainty intervals, drift sensitivity, polarity pairs and the matched closing comparison are reported in T9 below. This separation matters: a nominal-b z discrepancy alone does not prove a gradient-axis calibration fault, and an inferred water temperature is not a temperature measurement.

![Session overview with fixed water and oil masks](figures/physical_scanner_2026-10-18/session_overview_audit.png)

Each panel uses a water-referenced display scale for visual assessment. Cross-panel brightness is not a quantitative comparison across PE128 and PE64: inverse-FFT scaling changes with matrix size. Cyan marks the eroded water annulus; orange marks the eroded oil core. The obvious off-center distortion is present with phase correction both bypassed and enabled.

## Session record and analysis validation

The water annulus surrounds a central oil tube. Common acquired settings were 35-mm FOV, 128 read samples at 25 microseconds (40 kHz), stock or paired v1.84, centric ordering, one average, four startup dummy TRs, receiver gain 30, transmit gain -196, rfcal 594, p180_scale 200 and alpha 90 degrees. TE43/ESP11/TR2000 ms was accepted except for the specified timing/stress tests. Temperature, center frequency, linewidth, independent per-RF calibration and the RF/CHESS decision notes were not recorded. Equal RF settings do not prove independently matched physical flip angles.

The source-flow acquisition estimates sum to **44:38.2** for all 48 scans. From the first recorded start to the modeled end of the last scan is about **69:54.7**; the difference includes inter-scan loading, initialization, handling and other delays. Actual per-scan stop times were not saved, so the latter is a start-time-plus-duration estimate, not a measured session stopwatch total. The catalog preserves the full start-time ledger.

Tests 0 and 1 leave no saved calibration scan or hardware compile/playback log in this dataset. They cannot be retrospectively marked passed. All 42 core stock-route acquisitions are present, plus the three single-slice refreshes, extra CHESS OFF, and both stock/newrf closing routes. Missing optional scans are listed in the catalog: no Gaussian T10 ADC, no settled b1000 extra control, and no optional +/-3.6-mm boundary test. These omissions limit specific conclusions; they do not make the 48 valid acquisitions incomplete.

The shared loader was reviewed and completed before interpreting results. It uses explicit MRD choices, checks binary dimensions against embedded protocols and reconstructs by raw splitting, intended PE reordering and a complex FFT with navigator correction OFF. The short-name all-zero aborted file inside the -2.8-mm phase-on folder is rejected; the complete named primary is used. The valid truncated filename in the +2.8-mm high-b folder is handled explicitly.

| Imaging PE / ETL / navigator | Raw views | Validation |
|---|---:|---|
| 128 / 8 / 1 | 136 | PASS |
| 128 / 16 / 1 | 144 | PASS |
| 128 / 32 / 1 | 160 | PASS |
| 64 / 16 / 1 | 80 | PASS |
| 128 / 16 / 0 | 128 | PASS |
| 128 / 16 / 2 | 153, 17 per block | PASS |

All 48 primary scans contain finite data, every expected stored imaging line is nonzero, and each intended PE row is assigned exactly once. All previous image caches exactly match fresh reconstruction; invalidation now includes provenance. Synthetic ETL8/16/32 phase tests recover known ramp/alternation. Fresh uncached effective-b models reproduce cached results and verify the exact embedded protocol, local PPL and RF-library hashes. These are checks of stored data and the source model; MRD does not contain independent analog gradient or RF telemetry.

**ROIs and noise.** Masks are fixed in physical coordinates across scans and projected onto PE128 or PE64 grids. The water mask excludes the inner wall, outer wall and the shifted oil footprint with a 2-reference-pixel margin. The oil mask is the eroded overlap of the oil footprint and inner tube. The fitted oil shift is about 5.1 read pixels, consistent in scale with the 4.48-pixel shift from -1400 Hz and 312.5 Hz/pixel. No measured spectrum was saved, so this is not a measured carrier calibration. Separate fixed ghost and corner/noise masks are retained. Difference SNR uses SD(image1-image2)/sqrt(2) only for genuinely matching rows; Rayleigh corner sigma uses sqrt(mean(magnitude squared)/2). Both are reported because structured artifacts and two-repeat variability can distort noise estimates.

Two ghost conventions appear below and are labeled: **mean ghost/water**, and **excess RMS ghost/water**, defined as sqrt(max(mean(ghost squared)-mean(noise squared),0))/mean(water). Neither is a percentage of all signal displaced outside the object. Compare like metrics. High-b ratios can rise partly because water attenuates while ghosts or oil remain.

**Uncertainty.** Spatial block intervals preserve paired observations and shared references; they describe spatial variability conditional on these acquisitions. They omit between-scan systematic error, model uncertainty, unknown temperature and actual gradient calibration. T11/T12 low/high-b volumes are not repeats. Navigator phase at high b with CHESS OFF may be oil dominated, so a global navigator fit cannot certify water phase. Fits must be judged with their residuals, echo-window dependence and images.

**Effective b.** The acquired automatic sidecars used nominal fallback. All effective-b conclusions here use the exact embedded protocol and local PPL event model with verified hashes. The model uses instantaneous RF and a primary coherence pathway at the k-space-center echo of a representative imaging shot, includes imaging-gradient cross terms and assumes RF/gradient timing. It is not a measured gradient calibration, a mixed-pathway FSE model, or a full-volume mean. For isotropic water use its trace; for tissue tensor work retain the full six-component matrix and actual orientation metadata.

Validation evidence: [loader audit](../runs/oct18_loader_validation.json), [effective-b provenance audit](../runs/oct18_provenance_validation.json), [independent integration checks](data/oct18_integration_audit.json), [all 373 volume/slice measurements](data/oct18_all_metrics.csv), and [loader API/methods](data/oct18_common_USAGE.md).
