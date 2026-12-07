# T4: first-refocusing phase correction

Purpose: test the Oct16-derived bias12/slope−210 correction at0, ±1.2 and±2.8mm, matched phase off/on, with two b10 repeats and high-b1000z outer checks. All use stock RF, 1mm thickness, ETL16, TE43, TR2000, CHESS off, navigator1. The aborted short-name extra MRD was excluded.

Result: the center passes. Every off-center position fails the prescribed joint |ramp|≤5°/echo and |alternation|≤5° limits in both repeats, both phase states, and both first8/all16 windows. The law gives a small improvement at negative offsets, no clear improvement at+1.2mm, and worsens+2.8mm. It is not validated for off-center quantitative imaging.

|z mm|h off→on, all16 °|h off→on, first8 °|RMS on all16 °|water on/off|ghost off→on|
|---:|---:|---:|---:|---:|---:|
|-2.8|-28.1→-22.7|-55.8→-47.6|28.5|1.011|0.214→0.204|
|-1.2|-11.5→-8.1|-22.0→-16.8|10.7|1.013|0.130→0.116|
|+0.0|-1.8→0.1|-1.4→1.5|2.9|1.005|0.040→0.041|
|+1.2|7.3→7.2|20.0→18.5|15.1|0.995|0.111→0.114|
|+2.8|24.8→32.4|56.7→68.0|39.5|0.990|0.217→0.226|

The model is descriptive, not a complete phase correction: phase-on off-center all16 RMS residuals are10–40°, and fitted alternation decreases substantially between first8 and all16. This is an echo-dependent transient. Low-b ramps in the continuous near-zero-ramp branch remain below1°/echo; ramp alone would miss the failure. The alternate (s±180,h±90) representation exactly reproduces the phases, so the minimum-|h| alias may misleadingly report a nearly180° ramp in first8 outer fits. We preserve both branches and use the near-zero-ramp branch only for continuity with the vendor-mode Oct16 analysis. Neither branch passes. An independent circular-residual least-squares refinement agrees with the grid fit to0.051° in h and0.02°/echo in s.

The on/off water-signal changes are only−1.0% to+1.3%. Mean ghost/water is about0.04 at center,0.11–0.13 at±1.2mm and0.20–0.23 at±2.8mm. The law reduces the negative-offset ghost modestly and slightly worsens the positive-offset ghost. These are fixed-mask, navigator-correction-off images; the separate noise-corrected RMS ghost values are in the CSV. The ghost metric differs from the Oct16 implementation, so phase values can be directly window-matched but cross-date ghost ratios should not be numerically equated.

High-b1000z, phase-on:
- z=-2.8mm: full16 low-ramp-branch s=-0.4°/echo,h=-5.8°,RMS=24.0°; first8 s=-0.5,h=-24.9,RMS=19.5. Water=0.120, oil=0.796, ghost/water=0.291, corner SNRwater=19.6. FAIL.
- z=+2.8mm: full16 low-ramp-branch s=-16.4°/echo,h=-78.4°,RMS=55.7°; first8 s=-0.7,h=-89.9,RMS=12.7. Water=0.137, oil=0.786, ghost/water=0.266, corner SNRwater=22.7. FAIL.

CHESS is off; the oil remains about0.79 while water drops to0.12–0.14. The global navigator phase at high b is consequently strongly oil weighted and cannot certify water phase. The large RMS and window dependence at+2.8mm also preclude interpreting its canonical fitted163.6°/echo as a single physical water phase ramp.

An additional water-dominant navigator diagnostic limits the unencoded readout projection to columns12–34 and90–102, outside the fitted shifted-oil footprint with0.55mm margins and inside the water tube. The high-b full16 fits then have near-zero ramp (−0.28/+0.06° per echo), alternation−28.0/+18.1° and residual RMS30.9/28.2° at−2.8/+2.8mm. Both still fail. This supports an off-center water phase problem while showing that the extreme global high-b+2.8 ramp fit was species/projection dependent. The projection selection is not a full chemical-species separation; all fits are saved in the JSON.

Source/units check: the 2D source explicitly multiplies RF bandwidth by0.71 before the slice gradient conversion, yielding nominal2130Hz/mm, not3000Hz/mm. With the actual stored gs_var−1377 the intended integer frequencies are−5961,−2554,0,+2554,+5961Hz and the enabled corrections are+137,+66,+12,−42,−113 units. One unit is0.225°; phase_180−correction is applied only to the first180. The subtraction sign matches the prior phcor0 convention. These are modeled source commands, not scanner RF telemetry. We found no source-frequency sign mismatch that explains the scan failure.

Refit: Oct16 used a true manual phcor0 sweep, giving0.411 and0.363° alternation/unit at−1.2/+1.2mm and zero-correction units+63.8/−43.5; its fitted bias11.58 and slope−44.70units/mm led to the current law. Today the matched first8 off-state h is broadly comparable (values above), but on/off secant responses vary with position and can approach zero or reverse sign. A single zero extrapolated from two phase settings is unstable, and the marked echo-dependent transient makes a global scalar h an incomplete target. No defensible replacement bias/slope is established. Any new law is untested and requires a manual phase sweep plus repeat low/high-b validation at every intended slice location.

A descriptive empirical fit to the five off-state positions is h≈−0.47+19.70z degrees for first8 (spatial-fit RMS1.96°), or h≈−1.83+9.19z for all16 (RMS1.15°), z in mm. With phase on, the corresponding slopes remain19.72 and9.31°/mm: the correction did not flatten the positional dependence. These are observed phase trends, not proposed scanner correction coefficients. First8 on/off secant sensitivities at−2.8,−1.2,0,+1.2,+2.8mm are0.060,0.080,0.242,0.036,−0.100°/unit. Their disagreement with the Oct16 ±1.2 sensitivities, their positional variation, and the negative outer positive-z secant prohibit a validated two-parameter law refit.

Recommendation: retain a centered slice as the established phase-passing pilot geometry. For multislice coverage, acquire a short low-b/high-b navigator and ghost check at every intended position; a nonzero gap addresses cross-talk but does not establish off-center phase validity. Do not treat phase_on1 as a proven cure or deploy an inferred coefficient change for quantitative imaging. At center phase_on1 is acceptable; its signal benefit is below1% and both phase settings pass.
