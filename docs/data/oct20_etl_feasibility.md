# Navigator decay and ETL24/32 feasibility — October 20

The saved FSE navigators support an **apparent spin-echo-train decay**, not
an identifiable tissue T2*. Across-echo refocusing removes static dephasing;
within each single echo the readout gradient spatially encodes the object, so
fitting its temporal magnitude envelope would confound relaxation with object
shape. These data do not provide a localized gradient-echo/FID T2* measurement.
RF pathways, B1, slice profiles, diffusion and mixed tissues also prevent calling
the following simple fits quantitative intrinsic tissue T2. See [Lankford and
Does, 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4469336/) for stimulated-echo
effects in spin-echo-train relaxometry.

## Measured raw navigator results

Fresh read-only MRD reconstruction uses the most recent stock v1.83 ex-vivo
scan Q1 (Oct12 acquisition order16) and latest in-vivo scan iF (order24), central
slice, first b10 navigator. Complex k-space noise power is estimated from outer
corners. The whole-line amplitude is sqrt(sum|navigator|² − N×noise_power).
A signal-domain monoexponential A exp[−(echo−1)ESP/Tapp] is fitted to echoes2…L,
excluding the first-echo transient. ESP is11 ms. Model choice/fit-window effects
are much larger than nominal thermal fit error; no tissue-T2 confidence interval
is claimed from one navigator train.

| Sample / signal | Apparent decay time | Observed echoes | Predicted echo24 / echo1 | Predicted echo32 / echo1 |
|---|---:|---:|---:|---:|
| In vivo iF, whole-head navigator projection | 57.6 ms | 1–16 | 0.91% | 0.20% |
| Ex vivo Q1, template-separated brain contribution | 79.5 ms | 1–8 | 3.89% | 1.29% |

The in-vivo baseline echo16/echo1 is **5.14% measured**, versus4.21% under the
monoexponential fit. Late measured echoes curve above that fit; the 24/32 values
are extrapolations, not acquired signals. Fitting only part of the train changes
the apparent decay. The result does not predict each voxel's high-b SNR.

Ex vivo, PBS strongly contaminates the unencoded projection. A whole-tube fit
would give300 ms (echoes2–8), which must not be called brain T2. Reusing the
existing complex brain/PBS projection-template method gives a brain decay of
79.5 ms and PBS decay454.6 ms; template residual energy is1.39%, condition
number6.11. The separation assumes fixed spatial templates from encoded images
and is not independent tissue localization. The Q1 b3000 x/y/z whole-projection
decays are shorter and direction-dependent (about68/64/36 ms), emphasizing that
the low-b extrapolation is not a validated high-b relaxation model.

iF used TE54/TR3000, ETL16 and2-mm slices; Q1 used TE44/TR2000, ETL8 and1-mm
slices. Both used p180_scale185. Today's proposed v1.84 PPR uses200. Differences
in geometry, coil loading, B1 and refocusing mean these are feasibility diagnostics,
not a matched prediction of today's scan.

![Measured decay and extrapolation](../figures/etl_feasibility_2026-10-20/navigator_decay.png)

## Actual PPL probes at today's settings

Read the current full-scan PPR and override only the relevant ETL/raw count,
phase calibration, TR and one b6000+x/Delta45/delta5 acquisition. TE59, ESP11,
seven1-mm slices, CHESS and other settings remain from the candidate. This is
a first-shot probe, not full modified-protocol or hardware qualification.

| ETL | Imaging PE lines | Seven-slice timing result |
|---:|---:|---|
|16|128|TR2000 accepted|
|24|128 or120|Rejected by centric PE divisibility guard before timing|
|24|96 or144|Timing guard requires TR≥2339 ms;144/TR2339 reaches ADC|
|32|128|Timing guard requires TR≥2955 ms;TR2955 reaches ADC|

Current centric ordering requires imaging_PE modulo(2×ETL)=0. Therefore ETL24
needs96/144/192… imaging lines, not128. With nav1, raw header counts are imaging
PE+ETL:120 for96/ETL24,168 for144/ETL24,160 for128/ETL32.
At TR2000 the source suggests at most five slices per batch for ETL24 or four
for ETL32; using multiple batches changes total duration and recovery.

With400 volumes,128 imaging PE and nav1, ETL32/TR3000 takes approximately
**1:40:12**, versus ETL16/TR2000 **2:00:08** (including four startup dummy TRs).
The speed gain is only about17% once TR increases. The weak predicted later
echoes imply heavy high-spatial-frequency attenuation/blur. More directions
reduce random error but do not restore that lost resolution or remove systematic
off-center ghosts. The October18 physical ETL32 stress test also worsened
off-center ghosting; see `oct18_crosstalk_stress.md`.

The in-vivo recommendation is to retain ETL16 for the main quantitative candidate
and allocate extra measurements to high b. Treat24/32 as short controlled tests
if a changed matrix/TR and lower effective resolution are acceptable.

## Delta16 ms / b6000 addendum

With current grad_var0=25447 and maximum diffusion DAC30000, the exact smallest
integer-us small delta accepted by the PPL is **4383 us**.4382 us gives bmax5998
and is rejected;4383 us gives bmax6003 and reaches ADC. Rounded settings:

| Small delta | Required scalar diffusion DAC | Current PPL |
|---:|---:|---|
|3 ms|43083 equivalent|Rejected|
|4 ms|32656 equivalent|Rejected above30000 cap|
|4.383 ms|29993|Accepted boundary|
|4.4 ms|29885|Accepted, little headroom|
|4.5 ms|29224|Accepted|
|5 ms|26479|Accepted|

Out-of-range numbers are mathematical equivalents, not valid settings. These
are nominal source/calibration-dependent acceptance limits, not independently
measured gradient amplitudes. Boundary probes and rounded cases reached ADC at
TE59/TR2000 with the seven-slice candidate. Results are also saved in
`tmp/oct20_Delta16_limits.json`; no protocol was changed.

Reproduce navigator fits/ETL probes:
`python docs/data/oct20_etl_feasibility.py`. Full fit data and source/PPR hashes
are in `oct20_etl_feasibility.json`.
