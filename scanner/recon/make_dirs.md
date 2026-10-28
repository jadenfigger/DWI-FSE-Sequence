# Diffusion acquisition table generator

Run `python scanner/recon/make_dirs.py` from the repository root. The script
prints PPR records for five arrays: `acq_b`, `acq_x`, `acq_y`, `acq_z`, and
`acq_deltas`. Each array has 512 entries; unused entries are zero-padded.
Diagnostics go to stderr, so stdout can also be redirected to a file.

Edit `DELTA_SHELLS` near the top of `make_dirs.py`:

```python
DELTA_SHELLS = {
    30: [(0, 2), (500, 12), (1000, 24)],
    40: [(0, 2), (1500, 24)],
}
B0_PLACEMENT = "interleave"  # or "start"
```

Each key is **big Delta in milliseconds**. Each pair is **(b-value in s/mm²,
number of directions)**. For b=0, the count means repeated baseline images.
This example requests 64 acquisitions, including four baselines. The maximum
is 512 acquisitions across all Delta groups. Defaults retain the original
one baseline and twelve directions at each of b500, b1000, ..., b6000, with an
explicit Delta of 30 ms.

Command-line options replace these defaults:

```powershell
python scanner/recon/make_dirs.py --delta "30:0=2,500=12,1000=24" --delta "40:0=2,1500=24" --b0-placement interleave --out table.txt
```

- `--b0-placement start`: all b=0 acquisitions, across all Delta groups, come
  before diffusion-weighted rows.
- `--b0-placement interleave`: the first row is b=0 and remaining baselines
  are spaced evenly across the complete table. With one baseline it remains
  first; with no baselines no extra rows are added. Delta labels stay attached.
- `--small-delta-ms 4`: common small delta, used for ordering and written as
  `sm_delta` in microseconds. Default is 4 ms.
- `--seed 0`: reproducible refinement of acquisition order.
- `--out table.txt`: save the records directly to a file; omit to print them.

## Write straight into a PPR (no copy/paste)

```powershell
python scanner/recon/make_dirs.py --delta "40:0=4,1000=24,2500=24,4000=24,6000=24" --small-delta-ms 4 --into old.ppr --out new.ppr
```

`--into` reads an existing v1.84 PPR, replaces `no_experiments`, `no_diff_acq`,
`b_input_mode`, `sm_delta` and the five arrays in place, zeroes
`acq_small_deltas` and `acq_grad`, and writes the complete PPR to `--out`
(which must be a new file). Geometry, timing, record order and CRLF line
endings are untouched. Scan time is `(volumes × shots + 4) × TR`, with
shots = 128/ETL + 1 (9 for ETL 16).

## Copy into a PPR by hand

Use a **v1.84 PPR/PPL pair**, which supports per-row `acq_deltas`. Replace the
matching five complete `:VAR_ARRAY` records, including every comma-led
continuation line. Also replace the emitted `no_diff_acq`, `no_experiments`,
`b_input_mode`, and `sm_delta` records in their existing locations. Do not
replace the entire PPR with this fragment or leave duplicate records behind.

The format matches the existing PPR:

```text
:EXPERIMENT_ARRAY no_experiments, 64
:VAR no_diff_acq, 64
:VAR b_input_mode, 1
:VAR sm_delta, 4000
:VAR_ARRAY acq_b, 512, 0
, ... continuation values ...
```

The script writes all actual continuation values, with no ellipses or Python
list brackets. Direction components are integers normalized to **1000**;
`acq_deltas` is **integer microseconds**, so 30 ms becomes 30000. Even b=0
rows carry a unit direction because the PPL rejects a zero vector. All five
arrays use exactly the same acquisition order.

Leave `acq_small_deltas` all zero to inherit the emitted common `sm_delta`.
Keep one global TE/ESP/TR that accommodates every row. The generator checks
table size, integer counts, UI b-value range (0–13000), timing precision and
Delta's unsigned 16-bit range (up to 65.535 ms). The PPL still checks actual
timing and achievable b-values. To repeat the whole ordered table, set
`no_experiments` to an integer multiple of `no_diff_acq` after pasting.

## Acquisition ordering

Nonzero directions use orthogonal axes for counts 1–3 and a Fibonacci
hemisphere for larger counts. Equal direction counts reuse the same vectors
across b-values and Deltas. Baseline placement is fixed first; diffusion rows
are then reordered together to balance recent per-axis diffusion loading,
interleaving demanding and lighter rows where that improves the score.

The relative diffusion-lobe energy estimate is proportional to
`b / (Delta - small_delta/3) * direction_axis²` for common small delta. The
optimizer scores decaying load over 2, 8 and 32 acquisition rows, including
the end-to-start boundary for repeated tables. These are heuristic time
scales in rows, not measured scanner cooling constants. Sign reversals do
not reduce squared gradient load. The estimate excludes imaging gradients,
ramps, physical coil factors and the tiny nonzero baseline gradient. It
does not establish scanner temperature, slew or duty-cycle compliance;
ordering cannot reduce the energy required by the requested acquisitions.

The physical basis for squared-gradient heating and interleaved acquisition
ordering is described in [Hutter et al., *Time-efficient and flexible design
of optimized multishell HARDI diffusion*](https://pmc.ncbi.nlm.nih.gov/articles/PMC5811841/).
The implementation here is a deterministic greedy schedule plus improving
row swaps, rather than a reproduction of that paper's optimizer.
