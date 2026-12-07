# v1.84: row-specific diffusion timing and paired imaging RF

**Status: v1.84 source candidate is locally validated. Hash-matched profile, sensitivity, direct-neighbor, parity, full-train, timing, and regression evidence is present. The replacement shows modest, mixed modeled signal changes and no compelling overall RF advantage; stock RF remains the default. Vendor compilation, WavEd loading, and scanner qualification remain pending.**

v1.84 extends the v1.83 diffusion acquisition table with row-specific timing and an optional paired excitation/refocusing RF candidate. Each row can request its own big Δ (the separation between diffusion lobes) and small δ (the duration of each diffusion lobe). A zero row entry inherits the scan-wide scalar `big_delta` or `sm_delta`, preserving the existing protocol default.

The v1.84 first-refocusing phase correction compensates the slice-position-dependent odd/even phase offset measured on the scanner on 2026-10-16 with the stock RF pulse. It applies only to the first 180° pulse. Set `v184_phase_on=0` to bypass the correction and preserve v1.83 played RF phases and phase-command values. For the paired RF source, these coefficients are an empirical starting seed only: the new refocuser may change the measured phase bias and slope, which must be rechecked and potentially refit on the scanner. The event model reports a 0.64 μs shift in one command timestamp; RF, ADC, and gradient events remain identical in the matched-source comparison. With correction enabled, the candidate law is:

```text
effective phcor0 = manual phcor0 + 12 + round(-210 × signed slice frequency / 10000)
```

Phase values wrap in the existing 1600-unit cycle. The coefficients are an empirical scanner fit, not a universal RF calibration; see [CALIBRATION.md](CALIBRATION.md). The source event model checks arithmetic and event placement, but cannot establish that the correction improves images on a different scanner, coil, RF calibration, or slice geometry.

The acquisition table retains 512 rows and the existing b-value and DAC inputs. `acq_deltas[512]` stores big Δ values in microseconds; `acq_small_deltas[512]` stores δ values in microseconds. Zero entries inherit the matching global scalar. The static audit estimates 55,347 bytes for stock and 55,590 bytes for the paired-RF source against a 56,664-byte modeled limit, leaving 1,074 bytes for the pair. This is a source-model estimate, not a vendor compiler result.

MTC is unsupported in this sequence and continues to be rejected when enabled. Its unused frequency array is removed to make room for the diffusion timing table.

## Validation status

`examples/validate_v184.py` maps the actual v1.84 PPL and PPR into RF, gradient, ADC, phase, and timing events. `tests/test_v184.py` protects those event-level behaviors. These checks are source-model checks; vendor compilation and scanner qualification remain required before acquisition.

## Files and defaults

`scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl` uses the stock vendor RF library and remains the default. The separate `..._newrf.ppl` selects two RF1 libraries: `v184_exc90.seq` for every excitation and `v184_ref180.seq` for the diffusion-preparation and echo-train refocusing pulses. The PPL maps these to `NEWSHAPE` 18 and 19; each frame has 666 active samples at 2 µs (1332 µs) plus two zero guards. Their signed area is matched to 307705, so the existing 90°/180° amplitude multipliers are retained as starting values, not as a substitute for scanner calibration. ETL 8, 16, and 32 protocol seeds are included. The previously selected ba68 stock-seed pair was rejected and archived at [rejected_stock_seed](pair_research/rejected_stock_seed/REJECTED.md). The current replacement is a smooth stock-initialized real-AM pair optimized with neighbor-Mz and full ±4 mm stopband penalties. Hash-matched model reports show modest, mixed signal changes and small isolated-neighbor depletion, with no compelling overall RF advantage. The stock RF remains the default pending scanner qualification. See [RF design and installation](rf_install.md).

| Setting | Default |
|---|---|
| Acquisition | 128 samples, 128 imaging PE lines, centric ordering, ETL 8 |
| Navigator | Mode 1; 136 raw views including the volume navigator |
| Timing | TE 44 ms, ESP 11 ms, TR 2000 ms |
| Diffusion timing | δ 4000 us, Δ 30000 us; per-row zero inherits these |
| Diffusion table | b10 +x, then +x/+y/+z at b1000, b3000, b6000; 10 volumes |
| RF (stock default) | rfnum 1, alpha 90, rfcal 594, p180_scale 200 |
| Slices | Three 1-mm slices at -2.8, 0, +2.8 mm; 35-mm FOV |
| Phase | Mode 0, first-180 correction on, manual phcor0 0 |
| CHESS | Rectangular, -1400 Hz, 710 us, multiplier 256, 1-ms spoiler at 6000 DAC; calibration required |

The 594 calibration is inherited from the actual scanner protocol, not a transferable universal value. Keep manual transmit calibration. The wide slice spacing reduces the observed cross-talk but leaves coverage gaps; contiguous coverage needs separate passes. Changing slice interleave within one TR did not remove the measured cross-talk.

## Per-row timing

Enter Δ and δ in the same row as that row's `acq_b`/`acq_x`/`acq_y`/`acq_z`. The rows need not share shells, directions, or timing. `no_diff_acq` counts rows; `no_experiments` is that count or an integer multiple to repeat the entire table. The source preserves separate DAC and requested-b tables.

Big Δ supports unsigned 16-bit microseconds up to 65535; small δ is limited to 10000 us by the existing 32-bit b-factor kernel. Zero means inherit, not zero physical duration. Physical feasibility further limits each row: Δ must exceed δ and fit the RF/crusher/TE budget, and the requested b must fit the available gradient. One global TE/ESP/TR is used. Raise TE for longer separations; v1.84 rejects an infeasible row rather than silently changing TE or b.

All diffusion rows pass the real timing calculations in a setup-only dry run before the first RF or ADC. B-value inversion uses each row's own timing. The mapper labels those visits `preflight`, not acquired shots. Reconstruction exports timing by row and by volume and keys effective-b results to both source and RF-library hashes. The instantaneous-RF effective-b model excludes CHESS preparation from the imaging RF history.

## Navigator and CHESS changes

Mode 2 explicitly adds one echo instead of adding a Boolean, whose scanner TRUE value is -1. Its encoded header remains raw views=153 / views per segment=9 for a 128-line ETL-8 acquisition: one nine-echo volume navigator and sixteen nine-echo imaging shots. The phase-gradient setup is rescaled from the raw header to preserve the same imaging FOV as mode 1. A full-volume regression checks all 128 played PE values. Mode 1 remains the default. Reconstruction's automatic policy disables navigator corrections for v1.84; explicit correction requests remain possible and legacy defaults are preserved.

CHESS uses its chemical-shift carrier independently of slice carrier, restores the imaging carrier, and spoils after RF. Rectangular and Gaussian pulses now have independent amplitude controls: nominal seeds `chess_mul=256` for the 710-us rectangle and `chess_gauss_mul=51` for the 7-ms Gaussian. Sharing the old 294 setting would over-rotate them in the inferred gain model, particularly the Gaussian. The event and spectral checks, B1 dependence and calibration limits are in [chess.md](chess.md).

The frequency-settle window is increased from 30 to 50 us, and minimum TR includes the settle window and conservative 40-us overhead. The first-180 phase calculation uses the bounded fast `scale` operation and 16-bit modulo instead of costly long division/modulo inside the setup window. The eight timing-cost models reproduce v1.83 TE/ESP; all 87 smoke cases have no timer overruns or ignored/unready gradients. Absolute microsecond discrepancies from typed TE/ESP remain interpreter assumptions, not hardware timing measurements.

## Previous development lessons retained

The builder hash-checks the v1.83 PPL and the copied console-accepted October 16 PPR seed. It preserves CRLF/Latin-1 scanner text, uses native integer arrays, retains PE scratch-page protection and crusher capacity, and emits plain PPL rather than new function macros. Printed literals are at most 48 source characters. Most setup rejections now print a short plain message naming the failed parameter check (with values); the rest still print a `V184 Exxx` code. `diagnostics.json` maps every code to its original long text and to what is printed now, so it also decodes logs from earlier builds. Prints inside timed windows (E033, E041, E042, E044 to E046) are unchanged; the successful `Duration=` report is preserved. Branch spans are checked against the previously compiling lineage, and instruction-cost checks protect RF/ADC deadlines.

**Message-only rebuild (3 November 2026).** The setup error messages were reworded; no condition, timing or waveform changed, and the PPL interpreter gives identical events for the 29 October protocols. Current SHA-256: stock PPL `d4f910fbb9ca355c34f1f8c9bd582c4e98c6fc1ec19987361400bfd4d9ffef90`, `_newrf` PPL `bb8db0022b99dd23418af8ce50ba8cfd829c17dd963d0c3253f8ad411fa2eb84`. The package manifest and the validation/RF evidence records deliberately still cite the hashes of the files they were run on (stock `4e101368…`, `_newrf` `cb97fb4f…`); those results apply to the reworded files because only print text differs. Estimated image size and local library round trips do not replace vendor compilation or WavEd loading.

## Reproduce and qualify

Run the following commands from the repository checkout root. They rebuild and check the current neighbor-constrained replacement. The reports are tied to hashes of the frozen source, protocol, design archive, and RF libraries. These source-model checks do not qualify the waveform on a scanner.

```powershell
python examples/build_v184_rf_pair_library.py
python examples/build_v184_ppl.py
python examples/validate_v184_rf_pair.py --json-out docs/v184/validation/rf_pair_train.json
python examples/validate_v184_rf_pair.py --timing-only --json-out docs/v184/validation/rf_pair_timing.json
python examples/check_v184_rf_pair_model.py
python examples/check_v184_rf_pair_sensitivity.py
python examples/report_v184_rf_pair.py
python examples/audit_v184_timing.py
```

The historical one-frame experiment scripts (`design_v184_rf.py`, `build_v184_rf_library.py`, and `validate_v184_rf_train.py`) reproduce the earlier `v184_profile_rf.seq` study only; they are not part of current paired-source reproduction. The old `dw.py gen` hand translation supports v1.6/1.7 only; it now explicitly rejects v1.84 rather than silently generating incorrect row timing, CHESS or RF. Use the actual-PPL event mapper and source-driven checks above for v1.84.

No vendor compiler, WavEd installation, or physical scanner is available on this host. Compile the frozen PPL bytes and inspect the RF library in WavEd before scanner checks. First check the stock-RF phantom protocol, both phase signs and the outer offsets in [CALIBRATION.md](CALIBRATION.md), heterogeneous timing rows, and the 153-view mode-2 contract. Then compare CHESS on/off on a fat/water sample and repeat RF calibration/profile/cross-talk tests for the new waveform. Neither pulse simulation nor the original water-only experiments establish measured fat suppression or the new phase calibration's physical success.

The source-model regression is recorded in [`validation/regression.xml`](validation/regression.xml). Its result covers the checked-in source snapshot; it does not establish vendor compilation or scanner qualification. See the package manifest for the hash list and model-evidence summary included with the release archive.
