# v1.84 first-refocusing phase calibration

## Purpose and fitted correction

On 2026-10-16, v1.83 mode 0 had little echo-phase ramp but an odd/even phase offset that changed with slice position. A first-refocusing phase sweep showed that the offset moves approximately 0.36–0.41° per `phcor0` unit. The fitted zero was about +64 units at −1.2 mm and −43 units at +1.2 mm. The candidate correction law is therefore `bias=12` units plus `slope=-210` units per 10,000 Hz of signed slice frequency. For the nominal 2,130 Hz/mm scale, this is about −44.7 phase units/mm, or −10.1°/mm on the first refocusing pulse.

v1.84 adds the calculated correction to the manually entered `phcor0` for the **first 180° pulse only**. Later refocusing pulses keep the original phase cycle. The final phase wraps modulo 1,600 units (one full turn). The phase-correction enable switch defaults to on; set it off to obtain v1.83 phase behavior for a matched comparison.

## Scanner check

Use the same phantom or subject, coil, RF calibration, bandwidth, TR, slice geometry, and shim for a paired comparison. Keep the manual `phcor0` constant. Acquire mode-on and mode-off datasets at 0, ±1.2, ±2.8 and ±3.6 mm, then measure navigator echo phase using the existing phase-fit tool. Record TX/RX gain, center frequency, linewidth, temperature, and slice offsets. The fitted law is not reliable at ±3.6 mm in the original data; this outer check tests its limit rather than assuming a linear extrapolation works.

Pass criteria for each off-center slice are absolute odd/even alternation ≤5° and absolute echo-phase ramp ≤5°/echo. The center receives the 12-unit bias correction too: a 2.7° change on its first 180°, intended to remove its small measured alternation. Inspect its signal and phase as well. If the fitted alternation is reduced at ±1.2 mm but rises at ±2.8 mm, do not use the linear correction for that geometry; report the data and refit the position-to-frequency relationship. This correction addresses the measured phase offset only and does not correct the separate off-center ramp from the gated phase scheme.

The fit was obtained on one water phantom and scanner configuration. Recheck it after changes to RF calibration, coil, slice-select pulse, or scanner frequency calibration, and before relying on it for quantitative in-vivo imaging.
