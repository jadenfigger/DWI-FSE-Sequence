## T5: slice cross-talk and minimum tested gap

**Purpose.** Compare each slice with an isolated acquisition at the same physical position, separating saturation from repeat scatter and time drift. All tested T5 scans used stock RF, 1.0-mm slices, ETL16, TE43/TR2000, b10, phase correction enabled and two volumes. Narrow-stack center slices have matching isolated references; their outer slices are not used to infer profile widths.

| Pitch / gap (mm) | z (mm) | Water stack / refresh | Stack / earlier T4 | Drift-interpolated sensitivity | Echo-1 stack / refresh | All-repeat ratio range |
|---|---:|---:|---:|---:|---:|---:|
| 2.8 / 1.8 | -2.8 | 0.9691 | 1.0074 | 0.9754 | 0.9853 | 0.9656–0.9726 |
| 2.8 / 1.8 | +0 | 0.9921 | 1.0011 | 0.9966 | 0.9756 | 0.9906–0.9936 |
| 2.8 / 1.8 | +2.8 | 0.9920 | 0.9996 | 0.9944 | 1.0017 | 0.9864–0.9976 |
| 1.2 / 0.2 | +0 | 0.7225 | 0.7290 | 0.7251 | 0.7789 | 0.7199–0.7252 |
| 1.0 / 0.0 | +0 | 0.6237 | 0.6293 | 0.6254 | 0.6858 | 0.6222–0.6252 |

Repeat range combines minimum/maximum of the two stack volumes and two refreshed single volumes; it is descriptive, not a confidence interval. Interpolation assumes linear drift between T4 and T5 singles and is shown only as sensitivity. Whole-slice navigator echo 1 includes oil and therefore is not a water-specific ROI measurement.

| Same-position refresh / earlier reference | Elapsed (min) | Water change | Whole-slice echo-1 change |
|---|---:|---:|---:|
| z=-2.8 mm | 18.7 | +3.96% | +2.61% |
| z=+0 mm | 11.1 | +0.90% | +0.69% |
| z=+2.8 mm | 14.6 | +0.76% | +1.26% |

| Same-slice comparison | Stack h / refreshed-single h (degrees) | Stack / single phase RMS (degrees, worst repeat) | Stack / single corrected ghosts |
|---|---:|---:|---:|
| pitch 2.8, z=-2.8 | -25.7 / -10.1 | 29.8 / 24.0 | 26.0% / 23.8% |
| pitch 2.8, z=+0 | -0.0 / +1.4 | 4.2 / 4.6 | 4.6% / 4.1% |
| pitch 2.8, z=+2.8 | +30.6 / +30.2 | 37.6 / 38.4 | 29.2% / 27.9% |
| pitch 1.2, z=+0 | +1.8 / +1.4 | 5.7 / 4.6 | 4.8% / 4.1% |
| pitch 1.0, z=+0 | +1.0 / +1.4 | 5.6 / 4.6 | 5.9% / 4.1% |

The first-16-echo navigator phase fit uses the small-ramp alias. Wide outer slices fail the 5-degree alternation criterion, with substantial non-constant residuals in both isolated and stacked acquisitions. The center remains near zero alternation. T5 center mean-signal changes between repeated volumes are 0.13–0.57%; among all corresponding earlier/refreshed singles the largest change is 2.49%. These repeats cannot exclude systematic drift, which is bounded descriptively by the reference table above.

**Result / decision.** Center-slice water loss is 0.8% at the 1.8-mm gap, 27.7% at the 0.2-mm gap and 37.6% with touching nominal slices. The wide stack passes the planned 5% cross-talk-loss threshold at all three matched positions. The narrow stack losses are far larger than the paired-repeat ranges or observed reference drift. The 0.2-mm loss exceeds the October 16 center water loss of 18.6–20.9% (navigator loss 16–18%); corrected phase and ROI conventions differ, so this is not an RF-profile-width measurement or a controlled temporal change.

**Recommendation.** Retain a 1.8-mm nominal gap (2.8-mm pitch for 1-mm slices): it is the smallest tested gap that meets the signal criterion. No gap between 0.2 and 1.8 mm was tested. Cross-talk passing does not certify the off-center phase/ghost behavior; the wide outer slices have substantial ghosts and must also pass T4 image/phase review. These stock-only data cannot compare new-RF excess cross-talk.

![T5 cross-talk](../figures/physical_scanner_2026-10-18/crosstalk_oct18.png)

## T11/T12: stress limits

**Purpose.** Change one factor at a time from the three-slice wide control, then combine demanding settings. Every stress PPR contains one b10+x and one b1000+z volume; these are different acquisitions, not repeat measurements. Ratios below use the central physical slice at z=0. Outer narrow/combined slices move relative to control and their signal ratios cannot isolate a single factor.

| Setting | Center water b10 / control | Center water b1000 / control | Center ghost b10 / b1000 | Max outer ghost b10 / b1000 |
|---|---:|---:|---:|---:|
| Control | 1.000 | 1.000 | 5.7% / 20.4% | 26.8% / 37.7% |
| ETL32 | 0.908 | 1.060 | 6.2% / 39.1% | 55.2% / 63.4% |
| TE60 | 0.962 | 0.975 | 6.4% / 12.0% | 29.9% / 32.7% |
| TR1000 | 0.519 | 0.562 | 5.0% / 22.5% | 27.4% / 49.6% |
| Thin 0.8 / wide | 0.801 | 0.765 | 5.4% / 33.6% | 27.2% / 38.6% |
| 1.0 / gap 0.2 | 0.729 | 0.756 | 8.0% / 24.2% | 17.1% / 43.0% |
| Combined | 0.193 | 0.247 | 8.9% / 55.8% | 27.2% / 47.0% |

**Raw completeness: PASS.** All seven PPRs have exactly two volumes × three slices × 128 readout samples; each contains all 128 imaging PE lines plus the complete navigator train (144 raw views for ETL16, 160 for ETL32). All raw values are finite, no raw line is identically zero, and no missing-line/early-abort evidence appears. Acquisition completeness is distinct from image-quality qualification.

**TE60: expected-loss behavior; no additional implementation failure demonstrated.** Central low-b retention is 96.2% versus TE43. The conditional two-point expression −17/ln(S60/S43) gives 441 ms, but this is an apparent sequence-dependent attenuation scale, not a measured intrinsic water T2. Outer ghosts remain substantial, similar to control. No relaxation constant was measured independently.

**TR1000: recovery-limited and poor for the pilot.** Central b10 retention is 51.9%. This is consistent with incomplete longitudinal recovery at shorter TR; unknown T1, stimulated-echo history and single low-b measurements prohibit a unique T1 interpretation. Similar high-b retention supports a broad signal penalty rather than missing PE lines. Retain TR2000 until in-vivo recovery/SNR is measured.

**Thin-only: center signal scales with thickness.** At 0.8 mm and the same 2.8-mm pitch (a 2.0-mm gap), center b10 retention is 80.1%: thickness-normalized retention 1.001. This agrees closely with the expected 20% voxel-volume penalty. The historical filename says gap02, but this is a wide stack. Outer phases/ghosts remain unsuitable for unconditional approval; thinning increases slice-select frequency offset at fixed physical z.

**ETL32: complete acquisition, FAIL as a drop-in wide-stack quality setting.** It reduces central signal modestly but increases maximum outer ghosts to roughly half of water signal. A small global phase-ramp/alternation fit over a long train does not certify it: large first-16-echo fit residuals and image ghosts expose non-constant phase history. Keep ETL16 for the pilot and assess ETL32 only after solving off-center quality. The b10 echo envelope is not an intrinsic T2 measurement.

**Narrow 0.2-mm gap: cross-talk penalty confirmed.** Center loss is similar to T5, including at b1000. This is a coverage/SNR tradeoff, not evidence for an implementation abort. It fails a ≤5% cross-talk-loss criterion; use wide spacing or independently acquired passes for coverage.

**Combined: complete acquisition, FAIL for routine use.** The actual settings are 0.8-mm slices at centers [−0.8,0,+0.8] (zero nominal gap), ETL32, TE60 and TR1300. This was not a TR1000 test. Center signal falls to the fraction shown above and outer ghosts remain pronounced. The b1000 center corner-noise SNR is only about 7; its 55.8% ghost ratio reflects artifact plus the small water denominator and should not be read as a pure ghost amplitude increase. Thickness, short-TR recovery, longer TE and interslice saturation all plausibly contribute; no factor-matched combination controls permit a quantitative decomposition. Do not interpret the surviving low signal as validation of the combined setting.

**Operational recommendation.** Start from ETL16/TE43/TR2000, 1.0-mm thickness and 2.8-mm pitch, with phase and ghost qualification addressed separately. TE60 and thin slices have understandable center penalties, but their off-center quality still needs review. Neither ETL32, touching slices nor TR1000 has earned routine in-vivo use from this phantom session.

Ghost values are the noise-floor-corrected RMS metric, sqrt(max(mean(ghost²)−mean(noise²),0))/mean(water), using fixed geometry. Large off-center residuals mean the phase pass/fail scalar alone is inadequate; all raw per-volume/slice phase fits (first 16 echoes, small-ramp alias) are retained in the CSV/JSON. No stress repeat was acquired, so small percentage differences have no matched-repeat confidence intervals.

![Stress metrics](../figures/physical_scanner_2026-10-18/stress_oct18.png)

![b10 stress images](../figures/physical_scanner_2026-10-18/stress_images_oct18.png)

Reproduce with `python docs/data/oct18_crosstalk_stress.py`. Source measurements are in `oct18_crosstalk_stress.json` and `oct18_crosstalk_stress.csv`.
