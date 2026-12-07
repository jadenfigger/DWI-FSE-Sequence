"""Generate five aligned, padded acquisition arrays for the v1.84 PPR.

Edit DELTA_SHELLS below, or run e.g.:
  python scanner/recon/make_dirs.py --delta "30:0=2,500=12,1000=24"
      --delta "40:0=2,1500=24" --b0-placement interleave --out table.txt

or write the table straight into a copy of an existing PPR:
  python scanner/recon/make_dirs.py --delta "40:0=4,1000=24,6000=24"
      --into old.ppr --out new.ppr

  python scanner/recon/make_dirs.py --delta "15:0=1,250=6,500=6,1000=6" --delta "25:0=1,250=6,500=6,1000=6" --delta "45:0=1,250=6,500=6,1000=6" --into C:\Miscellaneous\Coding_Projects\Python\mri_processing\processing\DWI-FSE-Sequence\experiments\2026-10-29_invivo_scan\FSE-DWI_10-29-2026_v184_vA\FSE-DWI_10-29-2026_v184_vA.ppr --out C:\Miscellaneous\Coding_Projects\Python\mri_processing\processing\DWI-FSE-Sequence\experiments\2026-10-29_invivo_scan\FSE-DWI_10-29-2026_v184_vA\FSE-DWI_10-29-2026_v184_vA2.ppr

Delta is entered in ms; acq_deltas is written in integer us. Counts for b=0
mean repeated baseline acquisitions. Other counts mean diffusion directions.
stdout (or --out) contains PPR records only; diagnostics go to stderr.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
import re
import sys

import numpy as np
from scipy.signal import lfilter


# Delta in milliseconds: [(b in s/mm^2, direction count), ...].
# Add another Delta key to acquire another set of shells at that separation.
DELTA_SHELLS = {
    30: [(0, 1), (500, 12), (1000, 12), (1500, 12), (2000, 12),
         (2500, 12), (3000, 12), (3500, 12), (4000, 12), (4500, 12),
         (5000, 12), (5500, 12), (6000, 12)],
    # 40: [(0, 2), (1000, 12), (3000, 24)],
}
B0_PLACEMENT = "interleave"  # "start" or "interleave", across ALL Deltas
SMALL_DELTA_MS = 4  # common small delta; acq_small_deltas must inherit this
SEED = 0  # reproducible ordering
SIZE = 512
SCALE = 1000
ARRAY_NAMES = ("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas")


def milliseconds_to_us(value):
    """Reject fractional-us times instead of silently rounding the request."""
    try:
        us = Decimal(str(value)) * 1000
        if not us.is_finite() or us != us.to_integral_value():
            raise ValueError("timing must be finite and a whole number of microseconds")
        return int(us)
    except InvalidOperation as exc:
        raise ValueError(f"invalid timing in milliseconds: {value!r}") from exc


def parse_delta(text):
    """Parse DELTA_MS:B=COUNT,B=COUNT without evaluating Python expressions."""
    try:
        delta, shells = text.split(":", 1)
        delta_us = milliseconds_to_us(delta)
        pairs = []
        for shell in shells.split(","):
            b, count = shell.split("=")
            pairs.append((int(b), int(count)))
        return Decimal(delta_us) / 1000, pairs
    except (ValueError, InvalidOperation) as exc:
        raise argparse.ArgumentTypeError(
            f"invalid --delta {text!r}; use e.g. 30:0=2,1000=12,3000=24"
        ) from exc


@lru_cache(maxsize=SIZE)
def directions(count):
    """Deterministic unit vectors, shared by shells with the same count.

    Small sets use orthogonal axes. Larger sets use a Fibonacci hemisphere:
    antipodal directions describe the same diffusion orientation.
    """
    if count <= 3:
        return np.eye(3, dtype=int)[:count] * SCALE
    i = np.arange(count) + 0.5
    z = i / count
    r = np.sqrt(1 - z * z)
    phi = np.pi * (3 - np.sqrt(5)) * i
    return np.rint(np.column_stack((r * np.cos(phi), r * np.sin(phi), z))
                   * SCALE).astype(int)


def build_rows(scheme, small_delta_ms=SMALL_DELTA_MS):
    """Return rows [b, x, y, z, Delta_us] in the requested grouped order."""
    small_us = milliseconds_to_us(small_delta_ms)
    if not 200 <= small_us <= 10000:
        raise ValueError("small delta must be 0.2 to 10 ms (PPL b-factor limit)")
    if not scheme:
        raise ValueError("specify at least one Delta and b-value")
    groups = []
    total = 0
    for delta, shells in scheme.items():
        delta_us = milliseconds_to_us(delta)
        if not small_us < delta_us <= 65535:
            raise ValueError("each Delta must exceed small delta and be <= 65.535 ms")
        if not shells:
            raise ValueError(f"Delta {delta} has no b-values")
        for b, count in shells:
            if type(b) is not int or not 0 <= b <= 13000:
                raise ValueError("b-values must be integers from 0 to 13000 s/mm^2")
            if type(count) is not int or not 1 <= count <= SIZE:
                raise ValueError("each direction/repeat count must be an integer from 1 to 512")
            total += count
            groups.append((delta_us, b, count))
    if total > SIZE:
        raise ValueError(f"requested {total} acquisitions; the PPR supports at most {SIZE}")
    rows = []
    for delta_us, b, count in groups:
        # The PPL checks unit length even for b=0; zero vectors are invalid.
        vectors = np.tile([SCALE, 0, 0], (count, 1)) if b == 0 else directions(count)
        rows.extend((b, int(x), int(y), int(z), delta_us) for x, y, z in vectors)
    return np.asarray(rows, dtype=int)


def relative_axis_load(rows, small_delta_ms=SMALL_DELTA_MS):
    """Relative diffusion-lobe heating, for one common small delta.

    PGSE b ~ G^2 * delta^2 * (Delta-delta/3); energy ~ G_axis^2 * delta.
    Common factors cancel, so load ~ b/(Delta-delta/3) * direction_axis^2.
    This omits imaging gradients, ramps, coil calibration and the PPL's tiny
    nonzero b=0 gradient. It is an ordering heuristic, not a hardware limit.
    """
    small_us = milliseconds_to_us(small_delta_ms)
    scalar = rows[:, 0] / (rows[:, 4] - small_us / 3)
    return scalar[:, None] * (rows[:, 1:4] / SCALE) ** 2


def thermal_score(load):
    """Peak and variation of cyclic per-axis load at three decay scales.

    Decay constants are in acquisition rows, not seconds. Cyclic steady state
    includes the end-to-start boundary when no_experiments repeats the table.
    """
    mean = load.sum() / (3 * len(load))
    if mean == 0:
        return 0.0
    score = 0.0
    for time_constant in (2, 8, 32):
        decay = np.exp(-1 / time_constant)
        heat = lfilter([1 - decay], [1, -decay], load, axis=0)
        initial = heat[-1] / (-np.expm1(-len(load) / time_constant))
        heat += np.exp(-np.arange(1, len(load) + 1) / time_constant)[:, None] * initial
        heat /= mean
        score += float(heat.max() + 0.05 * np.mean(heat ** 2))
    return score


def order_rows(rows, b0_placement=B0_PLACEMENT, small_delta_ms=SMALL_DELTA_MS, seed=SEED):
    """Fix baseline slots, then balance axis load and refine by row swaps.

    All five values move together. Swaps never move the requested b0 slots.
    The final score cannot be worse than the grouped nonzero-shell order with
    the same baseline slots, under this relative-load model.
    """
    if b0_placement not in ("start", "interleave"):
        raise ValueError("b0 placement must be 'start' or 'interleave'")
    n = len(rows)
    baselines = np.flatnonzero(rows[:, 0] == 0)
    weighted = np.flatnonzero(rows[:, 0] != 0)
    if b0_placement == "start":
        b0_slots = np.arange(len(baselines))
    else:
        # Start with a reference, then use evenly spaced cyclic baseline slots.
        b0_slots = np.arange(len(baselines)) * n // max(1, len(baselines))
    slots = np.setdiff1d(np.arange(n), b0_slots)
    grouped = np.empty(n, dtype=int)
    grouped[b0_slots] = baselines
    grouped[slots] = weighted
    if len(weighted) < 2:
        return rows[grouped]

    load = relative_axis_load(rows, small_delta_ms)
    mean = load.mean(axis=0)
    cumulative = np.zeros(3)
    heat = np.zeros(3)
    decay = np.exp(-1 / 8)
    remaining = list(weighted)
    greedy = grouped.copy()
    baseline_at = dict(zip(b0_slots, baselines))
    for pos in range(n):
        if pos in baseline_at:
            chosen = baseline_at[pos]
        else:
            candidates = np.asarray(remaining)
            error = cumulative + load[candidates] - (pos + 1) * mean
            next_heat = decay * heat + load[candidates]
            costs = (error ** 2).sum(axis=1) + 0.5 * (next_heat ** 2).sum(axis=1)
            choice = int(np.argmin(costs))
            chosen = remaining.pop(choice)
        greedy[pos] = chosen
        cumulative += load[chosen]
        heat = decay * heat + load[chosen]

    grouped_score = thermal_score(load[grouped])
    greedy_score = thermal_score(load[greedy])
    order = greedy if greedy_score < grouped_score else grouped
    ordered_load = load[order].copy()
    best = min(grouped_score, greedy_score)
    rng = np.random.default_rng(seed)
    for _ in range(min(12000, 32 * n)):
        a, b = rng.choice(slots, 2, replace=False)
        ordered_load[[a, b]] = ordered_load[[b, a]]
        candidate = thermal_score(ordered_load)
        if candidate < best:
            order[[a, b]] = order[[b, a]]
            best = candidate
        else:
            ordered_load[[a, b]] = ordered_load[[b, a]]
    return rows[order]


def format_ppr(rows, small_delta_ms=SMALL_DELTA_MS):
    """Use the actual PPR record syntax and zero-pad all five arrays to 512."""
    lines = [f":EXPERIMENT_ARRAY no_experiments, {len(rows)}",
             f":VAR no_diff_acq, {len(rows)}", ":VAR b_input_mode, 1",
             f":VAR sm_delta, {milliseconds_to_us(small_delta_ms)}"]
    for col, name in enumerate(ARRAY_NAMES):
        vals = np.zeros(SIZE, dtype=int)
        vals[:len(rows)] = rows[:, col]
        lines.append(f":VAR_ARRAY {name}, {SIZE}, {vals[0]}")
        for k in range(1, SIZE, 8):
            lines.append(", " + ", ".join(str(a) for a in vals[k:k + 8]))
    return "\n".join(lines) + "\n"


def _replace_record(body, record):
    """Swap one complete record (header line plus comma-led continuations)."""
    head = record.split(",", 1)[0] + ","
    pattern = rf"(?m)^{re.escape(head)}[^\n]*(?:\n,[^\n]*)*"
    body, count = re.subn(pattern, lambda _: record, body)
    if count != 1:
        raise ValueError(f"expected one {head[:-1]} record in the PPR, found {count}")
    return body


def patch_ppr(text, rows, small_delta_ms=SMALL_DELTA_MS):
    """Return the PPR text with the generated records replaced in place.

    Everything else (geometry, timing, record order, line endings) is kept.
    acq_small_deltas and acq_grad are zeroed: rows then inherit sm_delta, and
    b_input_mode 1 recomputes the gradient DACs from acq_b.
    """
    newline = "\r\n" if "\r\n" in text else "\n"
    body = text.replace("\r\n", "\n")
    for record in re.split(r"(?m)^(?=:)", format_ppr(rows, small_delta_ms)):
        if record.strip():
            body = _replace_record(body, record.rstrip("\n"))
    for name in ("acq_small_deltas", "acq_grad"):
        m = re.search(rf"(?m)^:VAR_ARRAY {name}, (\d+),", body)
        if m:
            size = int(m[1])
            lines = [f":VAR_ARRAY {name}, {size}, 0"]
            lines += [", " + ", ".join(["0"] * len(range(k, min(k + 8, size))))
                      for k in range(1, size, 8)]
            body = _replace_record(body, "\n".join(lines))
    return body.replace("\n", newline)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--delta", action="append", type=parse_delta, metavar="MS:B=N,B=N",
                        help="repeat for each Delta; replaces DELTA_SHELLS defaults")
    parser.add_argument("--b0-placement", choices=("start", "interleave"), default=B0_PLACEMENT,
                        help="put all b=0 rows first or evenly space them across all Deltas")
    parser.add_argument("--small-delta-ms", default=SMALL_DELTA_MS, type=str,
                        help="common small delta in ms, also written as sm_delta (default: 4)")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--out", type=Path, help="save pasteable PPR records here instead of stdout")
    parser.add_argument("--into", type=Path, metavar="PPR",
                        help="patch the table into a copy of this PPR; the full PPR goes to --out")
    args = parser.parse_args(argv)
    try:
        scheme = DELTA_SHELLS
        if args.delta is not None:
            scheme = dict(args.delta)
            if len(scheme) != len(args.delta):
                raise ValueError("combine all b-values for a Delta in one --delta option")
        grouped = build_rows(scheme, args.small_delta_ms)
        rows = order_rows(grouped, args.b0_placement, args.small_delta_ms, args.seed)
        if args.into:
            if not args.out or args.out.resolve() == args.into.resolve():
                raise ValueError("--into needs --out naming a new PPR file")
            output = patch_ppr(args.into.read_bytes().decode("latin-1"), rows, args.small_delta_ms)
        else:
            output = format_ppr(rows, args.small_delta_ms)
    except ValueError as exc:
        parser.error(str(exc))
    if args.into:
        args.out.write_bytes(output.encode("latin-1"))
    elif args.out:
        args.out.write_text(output, encoding="ascii")
    else:
        sys.stdout.write(output)
    print(f"{len(rows)} acquisitions, {len(scheme)} Delta group(s), "
          f"{np.count_nonzero(rows[:, 0] == 0)} b0 rows ({args.b0_placement}). "
          "Arrays: acq_b, acq_x, acq_y, acq_z, acq_deltas (us).",
          file=sys.stderr)
    if args.into:
        print(f"Wrote {args.out}: {args.into.name} with this table; every other record unchanged.",
              file=sys.stderr)
    else:
        print("Replace the matching PPR records; keep acq_small_deltas all zero to inherit "
              "sm_delta.", file=sys.stderr)
    print("Ordering balances relative diffusion load; check TE/TR, achievable b and "
          "gradient limits with the PPL/scanner.", file=sys.stderr)


if __name__ == "__main__":
    main()
