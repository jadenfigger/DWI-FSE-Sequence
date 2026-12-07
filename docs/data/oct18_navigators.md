## T7: navigator acquisition and explicit correction

Purpose: reproduce the previous mode2 abort challenge, verify complete physical raw volumes and image geometry, then evaluate correction on/off consistently. All automatic/primary comparisons use volume and shot correction OFF.

Binary MRD dimensions independently confirm nav0 = 128 raw views / segment 16, nav1 = 144 / 16, and nav2 = 153 / 17. Both centered nav2 repeats and all six wide low/high-b slice-volumes contain every expected nonzero raw echo. Mode2 splits as a leading 17-view volume train plus eight 17-view imaging blocks; each imaging block contributes 16 PE lines and one shot navigator. The reconstruction has 128 imaging rows, assigns each PE row 0–127 exactly once, and retains the final shot and both outer PE edges. All cases reconstruct 128×128 at 35×35 mm (0.27344 mm pixels); wide slices are −2.8,0,+2.8 mm.

**Operational result: PASS for stored raw completeness, split contract and geometry.** This establishes successful physical acquisition where v1.83 aborted. MRD lacks measured per-echo PE labels and console playback/status evidence; nonzero raw lines plus the intended PE map cannot independently certify analog gradient playback or clear active-matrix/channel warnings. Motion-correction effectiveness remains untested in this stationary phantom.

| Centered b10 mode (correction off) | Water mean | Corner SNR | Repeat SNR | Mean ghost/water | Excess RMS ghost/water |
|---|---:|---:|---:|---:|---:|
| nav0 | 1.15 | 142.1 | 50.4 | 2.86% | 3.44% |
| nav1 | 1.16 | 105.2 | 43.4 | 4.84% | 5.47% |
| nav2 | 1.14 | 97.0 | 37.0 | 5.47% | 6.13% |

Each centered mode has two sequential repeats. Corner SNR includes any background artifacts; repeat SNR includes drift/misalignment and is only a two-repeat estimate. The fixed water annulus excludes walls and the shifted oil crescent.

| Centered b10 dataset | Explicit correction | Water change vs same raw OFF | Mean ghost/water | Excess RMS ghost/water | Repeat SNR | Shot masks (1=applied) |
|---|---|---:|---:|---:|---:|---|
| nav1 | off | +0.00% | 4.84% | 5.47% | 43.4 | n/a,n/a |
| nav1 | volume_deramp_amp | -0.21% | 4.75% | 5.32% | 43.3 | n/a,n/a |
| nav1 | volume_deramp_phase | -0.52% | 6.46% | 7.48% | 44.4 | n/a,n/a |
| nav1 | volume_flatten_phase | +0.51% | 6.72% | 7.86% | 40.9 | n/a,n/a |
| nav2 | off | +0.00% | 5.47% | 6.13% | 37.0 | 00000000,00000000 |
| nav2 | volume_deramp_amp | -0.20% | 5.40% | 6.12% | 37.7 | 00000000,00000000 |
| nav2 | volume_deramp_phase | -0.44% | 6.81% | 8.07% | 34.2 | 00000000,00000000 |
| nav2 | volume_flatten_phase | +0.54% | 7.24% | 8.63% | 32.2 | 00000000,00000000 |
| nav2 | shot_constant | -0.54% | 6.34% | 7.04% | 32.3 | 11111111,11111111 |
| nav2 | shot_linear | -0.54% | 6.42% | 7.16% | 31.9 | 11111111,11111111 |
| nav2 | combined_deramp_shot | -0.91% | 7.59% | 8.95% | 29.9 | 11111111,11111111 |

Centered acquisitions preserve water signal to about 2%, but nav0 has the lowest ghost ratio in this acquisition order. Volume phase correction increases centered ghosting (nav1 mean 4.84→6.46%; nav2 5.47→6.81%); shot constant+linear also increases nav2 ghosting 5.47→6.42%. Amplitude-only deramp makes little difference. These data support keeping corrections OFF for the primary analysis.

| Wide nav2 row | Slice (mm) | OFF water | Volume phase water | OFF mean ghost/water | Volume phase ghost/water | Shot linear ghost/water |
|---|---:|---:|---:|---:|---:|---:|
| b10 | -2.8 | 1.050 | 1.116 | 19.00% | 6.14% | 19.97% |
| b10 | +0 | 1.147 | 1.141 | 3.61% | 5.42% | 4.87% |
| b10 | +2.8 | 1.061 | 1.125 | 19.10% | 6.31% | 18.99% |
| b1000 | -2.8 | 0.123 | 0.133 | 27.78% | 16.45% | 29.10% |
| b1000 | +0 | 0.140 | 0.134 | 16.26% | 14.96% | 16.69% |
| b1000 | +2.8 | 0.146 | 0.140 | 25.57% | 14.11% | 27.06% |

The wide challenge shows a separate phase problem: b10 offcenter ghosts are about 19% while the center is 3.61%. Explicit volume phase correction reduces the offcenter b10 ghosts to 6.14–6.31% and raises their water signal about6%; it worsens the centered b10 ghost ratio to 5.42%. At b1000, the oil stays bright while water attenuates, so ghost/water ratios increase partly because the denominator falls. Volume phase correction helps those ratios but does not validate ADC or correct a hardware phase law. Shot correction gives no consistent image-quality benefit.

All 64 mode2 imaging shots pass the constant+linear eligibility criteria (16 centered,48 wide): no rejected shots, minimum projection SNR 34.25, minimum coherence 0.99568; masks are 11111111 for every slice-volume. Maximum fitted relative constant is 10.37° and maximum absolute slope 0.00198 rad/readout voxel. High navigator SNR at b1000 can be supported by the oil signal and does not establish water-specific accuracy.


Algorithms: volume correction uses the leading volume train’s L2 envelope normalized to echo 1, interpolates a smooth target over |ky| for deramp, applies Wiener regularization eps 0.01, and optionally conjugates the per-echo DC-sum phase. Flatten fully divides the envelope and is a noise-amplifying diagnostic. Per-shot correction fits each appended navigator’s 1D readout projection to the strongest-SNR shot using a 15% peak mask; constant-only uses a weighted circular phase, and constant+linear uses weighted unwrapped least squares. It applies only with navigator SNR ≥ 3, coherence ≥ 0.65 and ≥ 8 retained pixels. Rejected shots remain unchanged. Complete per-shot estimates and rejection reasons are in oct18_navigators.json. All explicit settings reproduce the public run_recon entry point to the numerical precision recorded there.

Recommendation: mode2 is operationally available for a controlled pilot, but retain nav1 with correction OFF as the conservative primary protocol until moving-subject validation supports a navigator correction setting. Differences among nav0/1/2 acquisitions can include the extra navigator excitation and acquisition order. A stationary image-quality comparison does not establish a motion benefit.

![Navigator off/on comparison](figures/physical_scanner_2026-10-18/oct18_navigators_off_on.png)

![Wide navigator challenge](figures/physical_scanner_2026-10-18/oct18_navigators_wide.png)

![Navigator diagnostics](figures/physical_scanner_2026-10-18/oct18_navigators_diagnostics.png)
