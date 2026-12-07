# v1.84 paired excitation/refocusing RF research

**Status: the original ba68 stock-seed pair is rejected and archived. The replacement has hash-matched profile, sensitivity, direct-neighbor, parity, full-train, timing, and regression evidence, but remains unqualified research; the stock RF PPL remains the default.** The replacement optimizer explicitly includes neighbor-Mz penalties and a full ±4 mm stopband objective. Across full-train cases spanning ETL 8/16/32, B1 0.8–1.2, B0 −200…+200 Hz, and CPMG/non-CPMG modes, late-echo paired/stock ratios range from 0.9635 to 1.0525. At nominal B1/B0, non-CPMG late-echo ratios are 1.00098, 1.00175, and 0.99847 for ETL 8/16/32; CPMG is about 1.007–1.010. These are modest and mixed modeled changes, not a compelling overall RF winner. The independent-neighbor sensitivity proxy's largest additional `1−Mz` versus stock is 0.000218 across 18 bands; a separate direct EventBloch ETL-32 check gives 0.000246 and 0.000240 in the two neighbor bands. The full-train model propagates only the first imaging train from equilibrium using generic T1/T2 values and inferred stock-area RF calibration. Neighbor bands are simulated independently; neither report models measured scanner B1/B0 maps, prior navigator/slice history, simultaneous three-slice evolution, or physical cross-talk. The ba68 archive is under [`pair_research/rejected_stock_seed`](pair_research/rejected_stock_seed/REJECTED.md), and its artifacts are included recursively in the source package.

## Current paired-frame contract

The candidate PPL is a separate source variant because the stock source must retain the vendor library and its original RF selections. `scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl` declares two RF1 files:

```text
#use RF1 "g:\J_Figger\seqlib\v184_exc90.seq" pf18
#use RF1 "g:\J_Figger\seqlib\v184_ref180.seq" pf19
```

`NEWSHAPE` 18 (`v184_exc90`) is selected for all 90° excitation events. `NEWSHAPE` 19 (`v184_ref180`) is selected for the diffusion-preparation refocuser and every echo-train refocuser. Both frames contain 666 active samples at 2 µs (1332 µs) with two zero guards. Their signed area is 307705 DAC-count samples, matching the stock pulse area; the current 90° and 180° amplitude multipliers therefore remain starting values. Area matching does not calibrate flip angle, slice profile, peak B1, or SAR.

The frame libraries are distinct one-frame libraries with matching stems/names. Install both files and preserve the stock library. Confirm each path and frame name in WavEd, then compile the paired PPL. The stock PPL and its PPRs remain available as the comparison baseline. Use the `*_newrf_*.ppr` protocol paired with the candidate PPL; do not substitute the paired PPR into the stock source.

All 12 paired-source PPR presets are included: ETL 8, 16, and 32, each with in-vivo and phantom variants. `examples/validate_v184_rf_pair.py` checks source-mapped roles and train behavior. Train optimization uses one shared refocusing waveform across the complete echo train, rather than an independently optimized shape or frame index for each echo. Confirm the validation manifest and its source hashes before treating any model result as current.

## Design constraints and literature context

The replacement is a smooth, stock-initialized, jointly optimized real-AM pair, with one shared refocusing waveform across ETL 8, 16, and 32. Its objective includes nominal-slice train behavior, neighbor-Mz constraints in bands spanning ±2.3–3.3 mm, and stopband response over ±4 mm. The selected JSON records excitation peak 2039 DAC at 0.9874× stock waveform energy and refocuser peak 2040 DAC at 1.0004× stock waveform energy; each has signed area 307705 DAC-count samples. These are construction metrics, not measured flip angles. The soft 0.98 relative-signal target is not a guaranteed floor. Profile, sensitivity, direct-neighbor, full-train, timing, and parity reports identify the current design/source hashes. The timing report finds an 8-µs global setup offset; after subtracting imaging-shot start, RF/ADC/gradient timing matches across 24 modeled cases. This is a source-model result, not vendor timing validation.

The earlier ba68 stock-seed pair is explicitly rejected: it had excitation/refocuser peaks 2007/2041 DAC and a large off-slice depletion proxy. Its complete reports and hashes remain under [`pair_research/rejected_stock_seed`](pair_research/rejected_stock_seed/REJECTED.md); those results do not describe the replacement.

The independent SLR seeds are retained as feasibility references and rejected initialization history, not as the installed pulse pair. At the actual 1-mm slice-select bandwidth of 2130 Hz, the TBW≈2.837 refocusing seed peaks at 5285 DAC and exceeds the signed 12-bit frame limit; the TBW 2.6 refocusing seed peaks at 2289 DAC, also above the 2047 limit, when normalized to the current common-area convention. This is a conservative common-area encoding constraint for these seed settings, not proof that all SLR pulses or hardware implementations are infeasible; alternative scaling, duration, bandwidth, or RF-gradient designs need their own peak, SAR, selectivity, and timing checks. The translated Pauly RF toolbox routines are distributed under the Stanford/UC BSD license; the license is included at [`docs/v19/reference_rf/toolbox/Spectral-Spatial-RF-Pulse-Design-master/LICENSE`](../../v19/reference_rf/toolbox/Spectral-Spatial-RF-Pulse-Design-master/LICENSE). The seed provenance and input hashes are in `pair_research/pauly_slr_pair.json`.

Gibbons et al. used separate conventional SLR excitation and diffusion-preparation refocusing pulses, then DIVERSE SLR refocusers in the nCPMG train. Their train pulses were nominally 160°, TBW 3.55, and about 1.1 ms; they reported 23% higher RF power integral than a low-TBW m-sinc pulse, while a conventional constant-gradient SLR pulse with comparable selectivity was longer and increased echo spacing. Those results depended on time-varying slice gradients and a specific nCPMG phase/reconstruction scheme, so they do not directly predict performance for this constant-gradient 1-mm, three-slice protocol. [Gibbons et al., *Body diffusion weighted imaging using non-CPMG fast spin echo*](https://pmc.ncbi.nlm.nih.gov/articles/PMC5492898/); [Gibbons et al., *Slice profile effects on nCPMG SS-FSE*](https://doi.org/10.1002/mrm.26694).

The 2026 differentiable-EPG TSE study optimized a pulse train jointly for a target echo signal and slice profile, but reported 32.1% higher total SAR than its SLR comparison in the tested configuration. It is a useful design direction, not a drop-in recipe; the current scanner’s measured B1 range, tight 2.8-mm inter-slice spacing, and DAC peak limit must be included in the objective and qualification. [Augelli et al., *Optimizing Selective RF Pulses for Enhanced Signal Stability in Turbo Spin Echo Using a Differentiable Extended Phase Graph Model*](https://doi.org/10.1002/mrm.70340).

DIVERSE/DV-SLR is a later option only if changing the slice-select gradient waveform is allowed. Its defining RF-gradient product and slew constraints make it a joint RF/gradient design with added delay calibration and hardware checks, not a constant-gradient waveform replacement. The current research direction is the separate constant-gradient real-AM excitation/refocusing pair with one shared, train-optimized refocuser. Compare profile stability, B1 robustness, peak DAC, integrated power, TE/ESP, and three-slice cross-talk before considering a gradient-modulated design.

## Calibration and scanner checks

The reported signed area match preserves the present multiplier as a reasonable initialization only. Recalibrate excitation and refocusing on the actual transmit chain, then measure slice profiles and refocusing efficiency over the expected B1 range. The surface-coil measurements have shown B1 variation around 0.8–1.2×, so include that range rather than optimizing only on resonance at nominal B1. The current first-refocusing phase-bias law (offset 12, slope −210) was fitted using the stock pulse; treat it only as a starting seed for the paired source and remeasure/refit it with the new refocuser. Measure slice cross-talk for the actual 1-mm / 2.8-mm-center-spacing stack, RF power/SAR limits, frequency-offset sensitivity, and the full echo train at ETL 8, 16, and 32. Compare stock and paired sources with identical timing, PE order, CHESS setting, geometry, and receiver scaling.

The RF-aware effective-b report labels its instantaneous primary-pathway flips as ideal model events. The exported RF event metadata identifies excitation/refocusing frames, durations, and PPL multipliers, but nominal flip targets are not measured calibration values. Source and Bloch/EPG simulations cannot establish scanner output or image quality.

## Historical appendix: single-frame λ=0.1 blend

The following measurements belong to the earlier `v184_profile_rf.seq` single-frame experiment only. That waveform is not the current paired RF source, and its selection results must not be transferred to the two-frame design. The old builder and files are retained as historical research artifacts and are not used to reproduce the current sequence.

The old candidate was a 10% blend of a symmetric optimized prototype into the stock sinc, signed-area normalized and quantized to 666 samples. It kept the stock `3lobe_sinc_3kHz` frame and changed both pulse roles through one shared shape.

| Metric | Stock RFstd44 | Historical λ=0.1 blend | Change |
|---|---:|---:|---:|
| Excitation FWHM | 1.413 mm | 1.427 mm | +1.0% |
| Refocusing FWHM | 0.826 mm | 0.840 mm | +1.7% |
| Inner-slice excitation flip RMS error | 12.69° | 11.57° | −8.8% |
| Mean inner-slice refocusing efficiency | 0.890 | 0.897 | +0.8% |
| Outside-slice excitation energy | 27.67 | 28.04 | +1.4% |
| Normalized RF energy | 0.007000 | 0.006908 | −1.3% |
| Peak DAC | 2047 | 2011 | −1.8% |
| Signed area (DAC counts) | 307705 | 307694 | −0.004% |

In the mapped ETL-8 train, its modeled candidate/stock coherent signal ratio averaged 1.019 for CPMG and 1.027 for non-CPMG over the nominal slice; the non-CPMG late-echo ratio varied from 0.962 at B1×0.9 to 0.906 at B1×1.1. These mixed B1 results were why the old candidate remained optional. The model used `rfcal=594`, a 60-µs gradient lag, idealized water relaxation, and did not include inter-slice RF cross-talk, scanner RF-chain behavior, or physical validation. Details and hashes are retained in [`rf_train.json`](rf_train.json), [`rf_design.json`](rf_design.json), and [`rf_train.png`](rf_train.png).
