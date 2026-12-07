# v1.84 CHESS source and spectral-model check

The event audit confirms that the v1.84 source routes the CHESS pulse to the signed `-1400 Hz` carrier, gates the configured 710 µs rectangular or 7 ms Gaussian pulse, restores the imaging carrier, and plays the configured slice-axis spoiler. Those checks verify source wiring and timing. The isolated spectral calculation in `examples/validate_v184_chess.py` adds a numerical selectivity estimate, but it does not certify scanner RF gain or the sample's actual fat frequency.

## Inferred RF gain model

The calculation uses the stock `rfstd44.seq` `3lobe_sinc_3kHz` frame (sample sum 307,705; 2 µs dwell) and its PPR `rfcal=594` to infer 1.39993 Hz per multiplier unit. The model assigns that stock pulse a 90° rotation, following `dwfse.ppl.bloch.rf_calibration_hz_per_unit`. It then integrates the rectangular hard pulse as a constant full-scale waveform and the Gaussian pulse from the actual 1,000 samples in the mapped `pf15` frame at 7 µs dwell.

For the configured `-1400 Hz` shift, the model treats fat as on-resonance with CHESS and water as +1400 Hz off-resonance. A spoiler removes transverse coherence after the RF pulse, so the predicted longitudinal magnetization `Mz` is a useful idealized measure of remaining signal. It is not a prediction of actual scanner saturation.

| Pulse | Multiplier | On-resonance flip at B1=1 | Fat `Mz` at B1 0.8 / 1.0 / 1.2 | Water `Mz` at +1400 Hz, B1 0.8 / 1.0 / 1.2 |
|---|---:|---:|---|---|
| Rectangular, 710 µs | 256 | 91.60° | 0.288 / -0.028 / -0.341 | 0.99983 / 0.99918 / 0.99731 |
| Rectangular, 710 µs | 294 | 105.20° | 0.102 / -0.262 / -0.591 | 0.99954 / 0.99797 / 0.99368 |
| Gaussian, 7 ms (comparison) | 256 | 455.39° | 0.997 / -0.094 / -0.994 | 0.99992 / 0.99992 / 0.99994 |
| Gaussian, 7 ms (comparison) | 294 | 522.99° | 0.524 / -0.956 / -0.042 | 0.99992 / 0.99993 / 0.99997 |
| Gaussian, 7 ms | 51 | 90.72° | 0.299 / -0.013 / -0.323 | 1.00000 / 0.99999 / 0.99999 |

Within this inferred model, **256 is the better nominal starting multiplier for the rectangular pulse**: it is closer to 90° at nominal B1 and leaves lower average absolute fat `Mz` across the 0.8–1.2 B1 sweep than 294. The v1.84 source/PPR now use `chess_mul=256` for rectangular RF.

The same multiplier is not suitable for both shapes in this model. The 7 ms Gaussian frame has a much larger integrated sample area: its first area-matched 90° multiplier is about 50.59, or 51 rounded. At multiplier 51, modeled fat `Mz` ranges from +0.299 at B1 0.8 to -0.323 at B1 1.2, while the predicted water `Mz` remains above 0.99998. The source/PPR now expose an independent `chess_gauss_mul=51` setting and use it for Gaussian RF instead of the rectangular control. These are nominal model-based seeds; each pulse duration, coil, scanner, and sample still requires its own calibration.

## Limits and scanner check

The model assumes a linear relationship between the stock RF area and physical B1, a flat full-scale rectangular pulse, a nominal 1400 Hz fat-water offset, and uniform B1. It excludes the scanner transmit chain, RF amplifier compression, sample-dependent spectral width, relaxation, B0 variation, gradients during RF, and slice cross-talk. Measure the actual fat-water offset and calibrate pulse amplitude for each pulse duration and coil on the target scanner/sample before using these multipliers for acquisition.
