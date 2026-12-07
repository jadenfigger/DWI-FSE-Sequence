# 3 November scan plan: water phantom (testA–testC) and in vivo (testD–testE)

Five PPRs for `G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl`, built by `build_ppr.py` (checks in `validation.json`). All use **ETL 16 with nav_on 1** (`VIEWS_PER_SEGMENT` 16, `NO_VIEWS` 144): a volume-navigator train plus 8 imaging shots. nav_on 2 is not used. Per-shot motion correction is image based in reconstruction.

Every PPR is a copy of a console-saved 29 October PPR with only these records changed: nav_on / views / phase-encode DAC (`gp_init_var` −927, SMY 0.028295, as saved by the console for 10-20 test0 at FOV 40 and 144 views), the diffusion table, and the `:PPL` path.

| | testA | testB–testE |
|---|---|---|
| Template | 10-29 phantom `test0` | 10-29 in-vivo `tm4` |
| Slices | 3 × 1.5 mm at −3.5 / 0 / +3.5 mm | 1 × 1.5 mm at 0 |
| ESP | 13 ms | 11 ms |
| Common | TR 2500, TE 54, 50 kHz, 128 × 128, FOV 40, δ 5 ms, CHESS on, 4 dummies | same |

## Scans

| Scan | Sample | Purpose | Volumes | Time | Compare with |
|---|---|---|---|---|---|
| **testA** | water | Direction-dependent ADC: b1000, Δ40, ±x, ±y, ±z and 10-29 test0's 6 directions **and their negatives** (18), + 3 b0 | 21 | 8:02 | 10-29 test0 b1000 Δ40 rows (same 6 vectors, same protocol except nav_on) |
| **testB** | water | Δ15 vs Δ40 at equal b: b1000 and b2500 along x, y, z at each Δ (12), + 2 b0 | 14 | 5:25 | Same-scan pairs; tm4 in-vivo Δ15 echo-train loss |
| **testC** | water | Very low b: b5, 10, 20, 50, 100, 250, 1000 along x; b10 and b50 along y and z; b0 at start, middle, end | 14 | 5:25 | Echo-2/echo-1 step seen between b0 and b250 on 10-29 |
| **testD** | in vivo | b0 + b6000 Δ40 along (−0.774, −0.191, 0.604) | 2 | 0:55 | **Exact** tm4 b6000/Δ40 vector (same protocol); 10-20 test0/c/d/e/f/test1 (same vector, Δ45, TE59); 10-20 test0g/h (11° away, Δ40, TE54) |
| **testE** | in vivo | Δ15 and Δ40 × b1000/2500/4000/6000 × 6 directions (48), + 4 b0 interleaved | 52 | 19:40 | tm4: identical protocol, same 6 vectors (a subset of tm4's 24) at the same b and Δ |

Totals: phantom 18:52, in vivo 20:35 (sequence time only).

**testE directions** (×1000, x read, y phase, z slice): (−774, −191, 604), (−514, 846, 146), (104, 432, 896), (251, −455, 854), (362, 932, 21), (897, 60, 438). They are the best-conditioned 6 of tm4's 24 that include the 10-20 main direction (design condition number 1.72); the same 6 are used at every b and Δ, as tm4 did.

**Effective b at low b** (local v1.84 model, `event-model-primary-pathway`): imaging gradients alone give b ≈ 3.6 s/mm² at b0. testC's nominal b5 / b10 / b20 / b50 along x are effectively 9.1 / 14.0 / 23.9 / 53.9; along z, b10 → 17.7 and b50 → 62.0 (slice-axis crusher cross-terms). testB's Δ15 rows run up to 4% above nominal (b2500 x: 2602).

## Running order and console notes

1. **Phantom: testA, testB, testC.** Record the phantom temperature (water ADC depends on it).
2. **In vivo, before anything long:** record centre frequency, TX gain and how it was calibrated, coil tune/match, coil position. Set **RX gain 180** (the PPR does not carry gains).
3. **testD first.** Its first volume is a b0 and doubles as the SNR pilot. Check the dorsal-cortex box (rows 49–53 × cols 67–76; noise rows 49–53 × cols 113–122) before starting testE: on 10-29 it was 27; a normal setup should give roughly 100–125 at these settings. If it is low, run the setup checks (CHESS off, frequency check, TX ±3 dB, coil reseat) before testE.
4. **testE.**
5. Load each PPR fresh. If a scan is stopped or a setup pass is run, reload the PPR before restarting.

If the reworded-message PPL (3 November rebuild) has been copied to `G:\J_Figger` and recompiled, rejections now print plain messages; the protocols are the same either way.

## Validation (`validation.json`)

For every PPR: CRLF/Latin-1, console record order, only intended records changed from the template, table equals the generator, unit directions, δ inherited (5 ms), nav_on 1 layout, timing identical to the template, the PPL's preflight of every row with its own Δ (no messages), and one full simulated volume at the largest gradient (largest b, shortest Δ) completing with 144 ADCs per slice, all 128 phase-encode lines and no timer overrun. All pass. Not covered: console acceptance, hardware, the subject.
