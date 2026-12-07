# Water-phantom RF and multi-slice calibration, 16 October 2026

**Results report.** This session ran the v1.83 calibration plan in [experiments/2026-10-16_water_calibration_plan](../experiments/2026-10-16_water_calibration_plan/README.md): 16 planned scans plus one added scan (B6). They covered the refocusing angle (1B), a double-angle B1 map (1C), the off-centre phase mode (2A), the cause of the odd/even alternation (2B) and slice cross-talk (2C). Every number below comes from [oct16_analysis.py](data/oct16_analysis.py), which reads the MRDs read-only.

## Principal findings

1. **The 180° is where it should be.** With the echo train held 90° off the CPMG axis, train survival peaks at `p180_scale` **197.9** (mean of echoes 2–8; range 198–199 across the leave-one-out fits). Echo 8 alone peaks at **200.7** (200–204). For non-CPMG signal (diffusion-weighted shots with motion or eddy-current phase), the vendor default of 200 is correct and 185 under-refocuses. For a pure CPMG train (b ≈ 0, static sample), a slice-profile model predicts the opposite: 160–185 gives about 5% more signal than 200. No CPMG sweep was acquired, so that part is model-only.
2. **The transmit field is close to calibrated, but not uniform.**
   * At the centre of the centre slice, κ (actual ÷ nominal flip) is **0.96**, with a slice median of **0.93**. These use the slice-profile-corrected estimator and T1 = 3 s.
   * Towards the edge of the phantom κ falls to about 0.85–0.90.
   * The uncorrected double-angle formula would read 1.07–1.10 instead. The difference comes from the pulse itself: the unwindowed 3-lobe sinc delivers up to ~20% more flip across most of the slice than at its centre.
3. **The mode-0 odd/even alternation is a phase offset proportional to slice position, and it can be cancelled.**
   * The first-180° phase sweep moves the alternation by 0.36–0.41° per `phcor0` unit; about 0.45 is predicted. The zero falls at **+64 units at −1.2 mm** and **−43 units at +1.2 mm**.
   * A linear law, **zero at +12 − 45·z(mm) units** (+2.6° − 10.1°/mm), predicts the uncorrected alternation at ±1.2, ±2.4 and ±2.8 mm to within 2–12°. It underestimates it at ±3.6 mm.
   * Km's +1.2-mm slice, which happens to sit near its zero, is the first off-centre mode-0 slice to pass both phase criteria (ramp 0.7°/echo, alternation 2.1°). It also has the lowest ghosting of any off-centre slice.
4. **Mode 1 (v1.82 gated, `phcal` +540) should be dropped.**
   * At ±1.2 mm it zeroes the ramp, as on 10-12, but leaves an alternation of −5° and −26° and visible banding.
   * At ±2.8 mm it leaves a ±120°/echo ramp, so it does not follow a single time constant.
5. **Slices 1.2 mm apart (0.2-mm gaps) lose 16–20% of the centre-slice signal to cross-talk,** relative to a single slice. Interleave 2 does not help, and seven slices cost no more than three. At 2.8-mm spacing (1.8-mm gaps) there is no measurable loss (−0.4 to +4%).

## Session record

* **Phantom:** water.
* **Gains:** TX −20.2 dB for every scan. RX was **120** for B1–B5 and **30** for everything after; the change is not in the plan.
* **B6:** not planned (`p180_scale` 195). It was run last, at RX 30.
* **`FSE-DWI_10-16-2026_v183_calK01`** is an empty folder.
* **Protocols:** each embedded protocol equals its planned PPR in every field, apart from the scanner's own timing and delay records.
* **Not recorded in the MRDs:** temperature, phantom T1, centre frequency and linewidth. The frequency line is the `1H 0.0` placeholder.

| Order | Scan | Tier | t (min) | Slices (mm) | Mode / `phcal` | `phcor0` | `p180_scale` | α | Interleave | TR (ms) | RX |
|---:|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1 | B1 | 1B | 0.0 | 0 | 0 / 0 | 200 | 180 | 90 | 1 | 2000 | 120 |
| 2 | B2 | 1B | 1.0 | 0 | 0 / 0 | 200 | 190 | 90 | 1 | 2000 | 120 |
| 3 | B3 | 1B | 2.3 | 0 | 0 / 0 | 200 | 200 | 90 | 1 | 2000 | 120 |
| 4 | B4 | 1B | 3.4 | 0 | 0 / 0 | 200 | 210 | 90 | 1 | 2000 | 120 |
| 5 | B5 | 1B | 4.3 | 0 | 0 / 0 | 200 | 220 | 90 | 1 | 2000 | 120 |
| 6 | C1 | 1C | 12.6 | −2.8, 0, 2.8 | 0 / 0 | 0 | 200 | 60 | 1 | 10000 | 30 |
| 7 | C2 | 1C | 15.9 | −2.8, 0, 2.8 | 0 / 0 | 0 | 200 | 120 | 1 | 10000 | 30 |
| 8 | S0 | 2A | 19.3 | −2.8, 0, 2.8 | 0 / 0 | 0 | 200 | 90 | 1 | 2000 | 30 |
| 9 | S1 | 2A | 20.7 | −2.8, 0, 2.8 | 1 / 540 | 0 | 200 | 90 | 1 | 2000 | 30 |
| 10 | K0 | 2A/2B | 21.9 | −1.2, 0, 1.2 | 0 / 0 | 0 | 200 | 90 | 1 | 2000 | 30 |
| 11 | K1 | 2A | 22.8 | −1.2, 0, 1.2 | 1 / 540 | 0 | 200 | 90 | 1 | 2000 | 30 |
| 12 | Km | 2B | 23.9 | −1.2, 0, 1.2 | 0 / 0 | −40 | 200 | 90 | 1 | 2000 | 30 |
| 13 | Kp | 2B | 24.9 | −1.2, 0, 1.2 | 0 / 0 | +40 | 200 | 90 | 1 | 2000 | 30 |
| 14 | X1 | 2C | 26.1 | 0 | 0 / 0 | 0 | 200 | 90 | 1 | 2000 | 30 |
| 15 | K0i | 2C | 27.2 | −1.2, 0, 1.2 | 0 / 0 | 0 | 200 | 90 | **2** | 2000 | 30 |
| 16 | X7 | 2C | 28.2 | −3.6 … 3.6, every 1.2 | 0 / 0 | 0 | 200 | 90 | 1 | 2000 | 30 |
| 17 | B6 | 1B (added) | 29.5 | 0 | 0 / 0 | 200 | 195 | 90 | 1 | 2000 | 30 |

All scans used v1.83, b10, navigator mode 1, ETL 8, 128 × 128, 35 mm FOV, 1-mm slices, ESP 11 / TE 44 ms, `rfcal` 594 and CHESS off. Times are minutes from the start of B1.

**Gain linearity check.** The RX change from 120 to 30 is 9.0 dB, which predicts a 2.82× echo-1 ratio. B6 at RX 30 and the B2/B3 bracket at RX 120 imply 2.83×. After normalising to RX 30, B6's echo 1 (10 129) falls between B2 (10 227) and B3 (9 941), 25 minutes later. The receive chain was linear and stable over the session.

## 1B: refocusing angle

With `phcor0` = 200, the first refocusing pulse is rotated 45°, so echo 1 lies 90° from the train's refocusing axis. In this regime, refocusing errors accumulate instead of cancelling, so the train survives longest when the refocusing angle is right. X1 is the CPMG reference at the same `p180_scale` 200.

| Scan | `p180_scale` | `phcor0` | RX | Echo 1 (RX-30 units) | Echoes 2–8 ÷ echo 1 | Mean 2–8 | Echo 8 |
|---|---:|---:|---:|---:|---|---:|---:|
| B1 | 180 | 200 | 120 | 10 352 | 0.887 0.627 0.469 0.350 0.266 0.189 0.154 | 0.420 | 0.154 |
| B2 | 190 | 200 | 120 | 10 227 | 0.886 0.644 0.503 0.411 0.341 0.275 0.229 | 0.470 | 0.229 |
| B6 | 195 | 200 | 30 | 10 129 | 0.882 0.644 0.507 0.422 0.358 0.298 0.254 | 0.481 | 0.254 |
| B3 | 200 | 200 | 120 | 9 941 | 0.882 0.636 0.504 0.424 0.369 0.317 0.283 | **0.488** | **0.283** |
| B4 | 210 | 200 | 120 | 9 683 | 0.860 0.607 0.467 0.390 0.340 0.294 0.263 | 0.460 | 0.263 |
| B5 | 220 | 200 | 120 | 8 993 | 0.850 0.557 0.395 0.294 0.233 0.179 0.156 | 0.381 | 0.156 |
| X1 (CPMG) | 200 | 0 | 30 | 9 833 | 0.889 0.930 0.877 0.861 0.834 0.814 0.784 | 0.856 | 0.784 |

The peak comes from a quadratic fit; the range is the leave-one-out spread.

| Fit | Mean of echoes 2–8: peak | Echo 8: peak |
|---|---:|---:|
| B1–B6 | 197.9 (197.7–199.0) | 200.7 (200.4–203.5) |
| B1–B5 only (RX 120) | 197.9 (197.8–198.9) | 200.6 (200.2–202.9) |

![Refocusing sweep](figures/physical_scanner_2026-10-16/refocus_sweep.png)

Normalising to each scan's echo 1 divides by a quantity that itself changes with `p180_scale` (−13% from 180 to 220). The same data without normalisation, in RX-30 units, give:

| Metric (not normalised) | 180 | 190 | 195 | 200 | 210 | 220 | Quadratic peak (LOO range) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Echo 1 | 10 352 | 10 227 | 10 129 | 9 941 | 9 683 | 8 993 | 179 (167–185) |
| Mean of echoes 1–8 | 5 101 | 5 483 | **5 527** | 5 484 | 5 107 | 4 118 | 194.7 (194–196) |
| Mean of echoes 2–8 | 4 351 | 4 805 | **4 869** | 4 847 | 4 454 | 3 422 | 195.4 (195–197) |
| Echo 8 | 1 596 | 2 345 | 2 574 | **2 810** | 2 542 | 1 404 | 199.8 (199–202) |

![Refocusing sweep, absolute amplitudes](figures/physical_scanner_2026-10-16/refocus_sweep_absolute.png)

Without normalisation the optimum moves only slightly lower, to 195–200, because echo 1's fall at high `p180_scale` is now kept. Over the train, 195 and 200 are within 1%. The later the echo, the closer its optimum sits to 200.

**Interpretation.**
* The optimum agrees with the vendor rule that the 180° is twice the calibrated 90° amplitude (`p180_scale` 200). This also means the RF amplifier is linear between the 90° (29% DAC) and the 180° (58%).
* At 185, the fitted curves give 7% less mean late-echo signal and 27% less echo 8 than at 200 in this non-CPMG test. CPMG trains (b ≈ 0) are much less sensitive, as the X1 trace shows. But diffusion-weighted shots carry random phase, so they behave partly like the non-CPMG trains here.
* **CPMG trains behave differently (model only).** A slice-profile EPG model of this pulse at κ 0.95 reproduces both measured trends: non-CPMG survival peaks at 200, and echo 1 falls above about 170. The same model predicts that a normal CPMG train's mean signal over all 8 echoes is flat from 150 to 185 and about 6% lower at 200. That is probably why the original v1.0 protocol used 185. Stimulated echoes refill the CPMG train, so the over-rotated parts of the slice still contribute, while the non-CPMG train loses them. Use 200 for diffusion work; a CPMG sweep (`phcor0` 0 at 170/185/200/215) would confirm the CPMG side directly.
* Echo 1 keeps falling as `p180_scale` rises above 180, by 13% at 220. That is expected for this pulse: most of the slice receives more flip than the centre, so the slice-integrated single echo peaks below the nominal 180°. Echo 1 alone is therefore the wrong criterion for setting `p180_scale`.

## 1C: transmit B1 map

C1 (α 60°) and C2 (α 120°) were acquired at TR 10 s and are identical apart from α. κ is computed with [tools/b1_dam_map.py](../tools/b1_dam_map.py). The default estimator inverts a Bloch-simulated slice-integrated lookup of the real `3lobe_sinc_3kHz` excitation and refocusing pulses. The "naive" estimator is the textbook formula arccos(S₁₂₀/2S₆₀)/60°, which assumes a uniform flip through the slice. The mask threshold is low-angle SNR ≥ 20.

| Estimator | z (mm) | Median κ | Central-disk median | 5th–95th percentile | Voxels |
|---|---:|---:|---:|---|---:|
| Lookup, T1 = 3 s | −2.8 | 0.933 | 0.968 | 0.80–1.00 | 8 744 |
| Lookup, T1 = 3 s | **0** | **0.926** | **0.956** | 0.84–0.99 | 7 629 |
| Lookup, T1 = 3 s | +2.8 | 0.893 | 0.913 | 0.79–0.94 | 8 921 |
| Lookup, no T1 correction | 0 | 0.941 | 0.970 | 0.85–1.00 | 7 629 |
| Naive arccos | 0 | 1.069 | 1.100 | 0.98–1.14 | 7 629 |

![B1 map](figures/physical_scanner_2026-10-16/b1_map.png)

**Interpretation.**
* **Centre slice:** κ is about 0.96 at the centre of the phantom and falls smoothly to about 0.85–0.90 at the rim, along both the readout and the phase-encode direction. A dark band at the top (phase-encode) edge drops lower.
* **Pattern:** a 10–15% centre-to-edge B1 fall-off in a water phantom at 400 MHz is consistent with volume-coil and dielectric effects. A tissue-like (conductive) phantom or a brain will have a different pattern, so this map does not transfer to in-vivo scans.
* **Why the centre reads below 1:** κ < 1 at the centre does not mean the Tx calibration is wrong. The manual calibration (`RFCal_manual`, spin echo = stimulated echo) uses the same pulse. It balances the slice-integrated signal, which with this pulse puts the slice-centre flip near 0.94 of nominal. That figure is a magnitude-only estimate from the same pulse model, not a full simulation of the calibration sequence. The measured 0.93–0.96 matches that prediction. Combined with 1B, **no change to Tx attenuation is indicated.**
* **Off-centre slices:** their medians (0.93 and 0.89) are unreliable. Both images carry strong phase-encode ghosts (ghost ratio 0.11–0.12 against 0.05 at the centre), which enter both angles differently.
* **T1:** the phantom T1 was not measured. Removing the 3-s recovery correction raises κ by about 1.5%.

## 2A: off-centre phase mode

Navigator echo phases are fitted as `c + s·(e−1) + h·(−1)^e`, where s is the ramp (°/echo) and h the odd/even alternation. Pass means |s| ≤ 5 and |h| ≤ 5 on every off-centre slice.

For mode 0, the representation with s ≈ 0 is shown, since mode 0 has no ramp; this is unambiguous at ±1.2 mm. The pair (s ± 180, h ± 90) fits identically, and so does h ± 180.

| Scan | Mode / `phcal` | z = −1.2 or −2.8 mm: ramp / alt | z = 0: alt | z = +1.2 or +2.8 mm: ramp / alt | Result |
|---|---|---:|---:|---:|---|
| K0 | 0 | −0.1 / **−22.6** | −3.7 | +0.5 / **+14.1** | ramp OK, alternation fails |
| K1 | 1 / +540 | +0.4 / −5.2 | −2.2 | −0.4 / **−25.5** | ramp OK, alternation fails, banding |
| S0 | 0 | −0.2 / **−65.1** | −4.2 | +0.7 / **+48.1** | ramp OK, alternation fails |
| S1 | 1 / +540 | **+120.8** / −32.4 | −0.7 | **−120.2** / −3.4 | ramp not corrected at 2.8 mm |
| K0i | 0, interleave 2 | −0.2 / −23.2 | −4.9 | +0.6 / +14.5 | same as K0 |
| C1 (α 60) | 0 | 0.0 / −82.4 | −9.4 | +0.6 / +37.7 | |
| C2 (α 120) | 0 | −0.2 / −69.9 | +4.2 | +0.1 / +77.9 | |

The fit residual (rms) is 9–20° off-centre and 1–4° at the centre ([oct16_phase.csv](data/oct16_phase.csv)).

* **Mode 0** reproduces 10-12 D at ±1.2 mm (then −12.6/+14.8°, now −22.6/+14.1°). The alternation grows with |z|.
* **Mode 1 with `phcal` +540** reproduces the 10-12 ramp correction at ±1.2 mm. At ±2.8 mm, however, the single-scan candidates are +1103/−23 ticks instead of 540, so the gated scheme's error is not one timing constant. Its images show dark banding at both offsets (figure below).
* **C1/C2 have the same geometry as S0** but a different excitation angle, and their alternation differs. So the alternation also depends on α. All phase calibrations should be made at α = 90.

## 2B: what causes the alternation

K0, Km and Kp differ only in the first refocusing pulse's phase (`phcor0` 0, −40, +40; one unit = 0.225°).

| z (mm) | h at `phcor0` −40 | h at 0 | h at +40 | Slope (° per unit) | Zero (`phcor0` units) | Zero (° on the first 180°) |
|---:|---:|---:|---:|---:|---:|---:|
| −1.2 | −44.5 | −22.6 | −11.6 | 0.41 | **+64** | +14.4 |
| 0 | −15.8 | −3.7 | +7.1 | 0.29 | +14 | +3.2 |
| +1.2 | **+2.1** | +14.1 | +31.1 | 0.36 | **−43** | −9.8 |

* **What the sweep shows:** a rotation δ of the first refocusing pulse should change h by 2δ, which is 0.45° per unit. The measured 0.36–0.41° per unit off-centre confirms that `phcor0` acts on this alternation.
* **The zeros have opposite signs at ±1.2 mm,** so the alternation comes from a phase offset between the excitation and the refocusing train that is proportional to slice frequency. A small constant offset sits on top of it.
* **Fitted zero law:** zero(z) = +2.6° − 10.06°/mm × z, i.e. **+11.6 − 44.7·z(mm) `phcor0` units**.
* **What it means physically:** at the tool's 2130 Hz/mm, this equals the phase of about **26 µs** of timing mismatch between the excitation's and the refocusing pulses' phase reference. This is an equivalent value, not a measured delay.

The model is fitted at ±1.2 mm only. Its prediction of the uncorrected alternation, −g·zero(z), at other offsets:

| Scan | z (mm) | Measured h | Predicted h |
|---|---:|---:|---:|
| X7 | −3.6 | +70.5 (≡ −109.5) | −66.7 |
| S0 | −2.8 | −65.1 | −52.9 |
| X7 | −2.4 | −52.6 | −46.0 |
| K0 / X7 | −1.2 | −22.6 / −27.4 | −25.2 |
| K0 / S0 / X7 | 0 | −3.7 / −4.2 / −4.4 | −4.5 |
| K0 / X7 | +1.2 | +14.1 / +14.0 | +16.3 |
| X7 | +2.4 | +40.9 | +37.0 |
| S0 | +2.8 | +48.1 | +43.9 |
| X7 | +3.6 | +88.4 | +57.8 |

![Alternation and phcor0](figures/physical_scanner_2026-10-16/alternation_phcor0.png)

* **Range of the model:** it holds to within 2–12° out to ±2.8 mm. At ±3.6 mm the measured alternation is 30–45° larger, so the dependence is steeper than linear at large offsets, or the fit is near its ±90° ambiguity there.
* **Why the phase sweep is accepted as the cause:** Km's +1.2-mm slice passes both criteria and is the cleanest off-centre image of the session (ghost ratio 0.070; table below).
* **Implication for the sequence:** a single global `phcor0` cannot correct slices of both signs. The correction needs a first-180° (or excitation) phase term that grows with slice frequency, about −10°/mm (−4.7 × 10⁻³ ° per Hz of slice offset), plus about +2.6° for the centre-slice offset. This is a v1.84 source change, to be validated at ±1.2, ±2.8 and ±3.6 mm.

## Image quality off-centre

The ghost ratio is the phase-encode ghost RMS inside the object's readout extent, minus noise, divided by the object mean. The centre-slice reference is 0.036–0.088 (X1: 0.054).

| Scan | −2.8 / −1.2 mm | +1.2 / +2.8 mm | Note |
|---|---:|---:|---|
| K0 (mode 0) | 0.111 | 0.107 | |
| Km (`phcor0` −40) | 0.108 | **0.070** | +1.2 mm is the slice at its alternation zero |
| Kp (`phcor0` +40) | **0.082** | 0.093 | −1.2 mm moves halfway toward its zero |
| K1 (mode 1 +540) | 0.080 | 0.129 | banding |
| K0i (interleave 2) | 0.094 | 0.071 | lower than K0 although the alternation is unchanged; single acquisition, not explained |
| S0 (mode 0, ±2.8) | 0.122 | 0.119 | |
| S1 (mode 1, ±2.8) | 0.084 | 0.102 | ±120°/echo ramp, heavy banding |
| X7 (±2.4 / ±3.6) | 0.117 / 0.110 | 0.115 / 0.114 | |

![Off-centre image strips](figures/physical_scanner_2026-10-16/offcentre_image_strips.png)

## 2C: slice cross-talk

Centre-slice signal is shown relative to the single-slice X1, all at RX 30. "Navigator" is the whole-slice echo-1 projection; "image" is the mean over the eroded object.

| Scan | Slices | Spacing (gap) | Interleave | Navigator | Image |
|---|---:|---|---:|---:|---:|
| X1 | 1 | — | 1 | 1.000 | 1.000 |
| S0 | 3 | 2.8 mm (1.8) | 1 | 1.007 | 0.996 |
| S1 | 3 | 2.8 mm (1.8) | 1 | 1.040 | 1.022 |
| K0 | 3 | 1.2 mm (0.2) | 1 | 0.827 | 0.802 |
| K0i | 3 | 1.2 mm (0.2) | **2** | 0.828 | 0.792 |
| K1 | 3 | 1.2 mm (0.2) | 1 | 0.838 | 0.814 |
| Km | 3 | 1.2 mm (0.2) | 1 | 0.837 | 0.814 |
| Kp | 3 | 1.2 mm (0.2) | 1 | 0.834 | 0.791 |
| X7 | 7 | 1.2 mm (0.2) | 1 | 0.818 | 0.814 |

![Cross-talk](figures/physical_scanner_2026-10-16/crosstalk.png)

* **With 0.2-mm gaps, the centre slice loses 16–21% of its signal.** Interleave 2 makes no difference. Within one 2-s TR every slice still sees its neighbours' pulses, and water's T1 of about 3 s lets the saturation persist.
* **Only the nearest neighbours matter:** seven slices cost about 1% more than three.
* **1.8-mm gaps show no measurable loss.** Scan-to-scan repeatability at the centre slice is about ±2–4% (S0 against S1, and the five K scans).
* **The cause is the pulse profile:** this sinc's excitation and refocusing extend well past 1 mm. That is consistent with the profile model (excitation FWHM ≈ 1.4 mm at the FSE's slice gradient). The 10-12 ex-vivo observation that ADC and SNR change with slice count fits this mechanism.

## Recommendations

| Item | Action | Basis |
|---|---|---|
| Refocusing amplitude | Use **`p180_scale` 200** for diffusion protocols. 185 is about 5% better only for pure CPMG (b ≈ 0, static) signal (model). | 1B peak 198–201; slice-profile model |
| Tx attenuation | Keep the manual spin echo = stimulated echo calibration; no offset needed. | κ at the centre 0.96, matching the pulse model of that calibration |
| Off-centre phase | Use **mode 0**; drop mode 1. | 2A |
| Alternation | Add a slice-frequency-proportional first-180° phase (≈ +11.6 − 44.7·z `phcor0` units) as a v1.84 change, then validate it at ±1.2, ±2.8 and ±3.6 mm with the same K/S/X7 geometries. Until then, `phcor0` ≈ +12 removes the centre-slice offset only. | 2B; Km +1.2 mm passes |
| Slice spacing | Use **gaps ≥ 1.8 mm** (spacing ≥ 2.8 mm). For contiguous coverage, acquire two interleaved passes in separate TRs rather than relying on the interleave setting. | 2C |
| Excitation angle for calibration | Keep α = 90 for phase calibrations. | C1/C2 alternation differs from S0 |
| Session logging | Record temperature, centre frequency, linewidth and phantom composition/T1. Keep RX fixed for the whole session. | Missing today |

## Limitations

* One water phantom, one acquisition per setting, no repeats except where noted. The phantom's T1, temperature and conductivity are unknown.
* **B1 map:**
  * κ depends on the Bloch lookup, which models ideal slice rephasing, echo 1 at the k-space centre and an even number of near-180° inversions for the recovery correction. The naive estimate is shown for comparison.
  * Off-centre κ is ghost-contaminated.
* **Phase fits:**
  * The navigator phase fits have 9–20° residuals off-centre.
  * Large alternations are near the fit's ±90°/mod-180 ambiguity.
  * The s ≈ 0 representation is chosen for mode 0.
  * The alternation model is fitted at ±1.2 mm only.
* **Ghost metric:** it is a single-number summary; it does not separate alternation ghosts from other modulation.

## Reproducibility

```bash
python docs/data/oct16_analysis.py
```

This writes the tables [oct16_acquisitions.csv](data/oct16_acquisitions.csv), [oct16_refocus_sweep.csv](data/oct16_refocus_sweep.csv), [oct16_b1_map.csv](data/oct16_b1_map.csv), [oct16_phase.csv](data/oct16_phase.csv), [oct16_crosstalk.csv](data/oct16_crosstalk.csv) and [oct16_ghosts.csv](data/oct16_ghosts.csv), all values plus the alternation model in [oct16_results.json](data/oct16_results.json), and the figures in [figures/physical_scanner_2026-10-16](figures/physical_scanner_2026-10-16). Image reconstruction is a plain centric FFT with navigator correction off; the cache is in `runs/oct16_cache`.

The per-tier tools are also available directly:

```bash
python experiments/2026-10-16_water_calibration_plan/analyse.py refocus|alternation|crosstalk ...
python tools/offcentre_phase_cal.py ...
python tools/b1_dam_map.py ...
```
