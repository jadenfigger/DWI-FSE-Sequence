"""Build and check the 3 November PPRs (testA-testC water phantom, testD-testE in vivo).

All five use v1.84, ETL 16 and nav_on 1 (VIEWS_PER_SEGMENT 16, NO_VIEWS 144:
one volume-navigator train + 8 imaging shots). nav_on 2 is not used: its
in-place header rewrite is what produced the 16-readout tm4 data on 29 October.
Per-shot motion correction is image based in reconstruction.

Templates are the console-saved 29 October PPRs, so every untouched record is
what the console accepted that day:
  testA  <- 29 Oct phantom test0 (3 x 1.5 mm at -3.5/0/+3.5 mm, ESP 13)
  testB-E <- 29 Oct in-vivo tm4 (1 x 1.5 mm at 0, ESP 11)
Both: TR 2500, TE 54, 50 kHz, 128 x 128, FOV 40, delta 5 ms, CHESS on.
Changes: nav_on 1 (views and the phase-encode DAC rescaled as the console does,
gp_init_var -927 / SMY 0.028295, as saved for 10-20 test0), the diffusion table,
and the PPL path (G:\\J_Figger copy).

Run from the repository root:
  python experiments/2026-11-03_scan_plan/build_ppr.py
"""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scanner/recon"),
                str(ROOT / "experiments/2026-10-18_v184_scan_plan"),
                str(ROOT / "experiments/2026-10-20_invivo_full_scan")]
from fix_console_order import ordered_bytes
from build_pprs import replace_record, set_scalar
from make_dirs import order_rows, patch_ppr
from dwfse.ppl.run import map_events
from dwfse.ppl.ppr import read_ppr
from examples.validate_v182_v1912 import NOMINAL

SOURCE = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
PPL_RECORD = r":PPL G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
OCT29 = ROOT / "experiments/10-29-2026"
PHANTOM_TEMPLATE = OCT29 / "FSE-DWI_10-29-2026_v184_test0/FSE-DWI_10-29-2026_v184_test0.ppr"
INVIVO_TEMPLATE = OCT29 / "tm4/FSE/FSE-DWI_tm4.ppr"
DATE = "11-03-2026"
SMALL_DELTA_MS = 5
TR_MS = 2500
ETL, N_PE, FOV_MM, G0 = 16, 128, 40, 25447
RAW_VIEWS = N_PE + ETL                  # nav_on 1: volume navigator + imaging
SHOTS = N_PE // ETL + 1
DUMMIES = 4

# Directions are unit vectors x1000 in logical axes (x read, y phase, z slice).
OCT20_MAIN = (-774, -191, 604)          # 10-20 test0/c/d/e/f/test1 b6000; also one of tm4's 24
TEST0_DIRS = [(-868, -428, 250), (-422, 694, 583), (-129, -649, 750),
              (322, 237, 917), (361, 929, 83), (873, -254, 417)]   # 10-29 test0
AXES = [(1000, 0, 0), (0, 1000, 0), (0, 0, 1000)]


def tm4_directions():
    """The 24 b>0 directions of 29 Oct tm4 (identical for every shell and Delta)."""
    p, _ = read_ppr(INVIVO_TEMPLATE)
    n = p["no_diff_acq"]
    t = np.column_stack([p[k][:n] for k in ("acq_b", "acq_x", "acq_y", "acq_z")])
    return sorted({tuple(int(v) for v in r[1:]) for r in t if r[0] > 0})


def design(dirs):
    v = np.asarray(dirs, float) / 1000
    return np.column_stack((v[:, 0]**2, v[:, 1]**2, v[:, 2]**2,
                            2*v[:, 0]*v[:, 1], 2*v[:, 0]*v[:, 2], 2*v[:, 1]*v[:, 2]))


def best_six(candidates, must=OCT20_MAIN):
    """Six of tm4's 24 directions, including `must`, with the best-conditioned tensor design."""
    others = [d for d in candidates if d != must]
    best = min(combinations(others, 5), key=lambda c: np.linalg.cond(design((must, *c))))
    return [must, *best]


def rows_of(entries):
    """entries: (b, (x, y, z), Delta_ms) -> int array (b, x, y, z, Delta_us)."""
    return np.array([[b, *d, int(delta * 1000)] for b, d, delta in entries], dtype=int)


def neg(d):
    return tuple(-v for v in d)


def protocols():
    six = best_six(tm4_directions())
    b0 = ("b0", (1000, 0, 0))
    # testA: direction-dependent ADC in water. +-x/y/z plus test0's six and their
    # negatives at b1000/Delta40 (test0 protocol) and 3 interleaved b0.
    a = [(1000, d, 40) for d in AXES + [neg(x) for x in AXES] + TEST0_DIRS + [neg(x) for x in TEST0_DIRS]]
    a += [(0, b0[1], 40)] * 3
    # testB: Delta15 vs Delta40 at equal b along x, y, z (in-vivo protocol).
    b = [(bb, d, delta) for bb in (1000, 2500) for d in AXES for delta in (15, 40)] + [(0, b0[1], 40)] * 2
    # testC: very low b along x (sweep), two points repeated along y and z, b0 at start/middle/end.
    c_sweep = [(bb, AXES[0], 40) for bb in (5, 10, 20, 50, 100, 250, 1000)]
    c_axes = [(bb, d, 40) for d in AXES[1:] for bb in (10, 50)]
    c = [(0, b0[1], 40)] + c_sweep[:4] + [(0, b0[1], 40)] + c_sweep[4:] + c_axes + [(0, b0[1], 40)]
    # testD: in-vivo b0 + b6000/Delta40 along the 10-20 main direction (exact tm4 vector).
    d = [(0, b0[1], 40), (6000, OCT20_MAIN, 40)]
    # testE: ~20-min in-vivo, Delta 15 and 40, b1000/2500/4000/6000 x 6 of tm4's directions, 4 b0.
    e = [(bb, dd, delta) for delta in (15, 40) for bb in (1000, 2500, 4000, 6000) for dd in six]
    e += [(0, b0[1], 40)] * 4
    order = lambda r: order_rows(r, "interleave", small_delta_ms=SMALL_DELTA_MS, seed=0)
    return [
        ("testA", PHANTOM_TEMPLATE, order(rows_of(a)), "water: direction-dependent ADC, b1000 Delta40, 18 directions incl. signs"),
        ("testB", INVIVO_TEMPLATE, order(rows_of(b)), "water: Delta15 vs Delta40 at b1000/2500 along x, y, z"),
        ("testC", INVIVO_TEMPLATE, rows_of(c), "water: low-b sweep b5-b1000 along x, b10/b50 along y, z"),
        ("testD", INVIVO_TEMPLATE, rows_of(d), "in vivo: b0 + b6000 Delta40 along 10-20 main direction"),
        ("testE", INVIVO_TEMPLATE, order(rows_of(e)), "in vivo: Delta15/40 x b1000-6000 x 6 directions + 4 b0"),
    ], six


def build(stem, template, rows):
    text = template.read_bytes().decode("latin1").replace("\r\n", "\n")
    text = replace_record(text, ":PPL ", PPL_RECORD)
    text = patch_ppr(text, rows, SMALL_DELTA_MS)
    phase = -(RAW_VIEWS / 2) / (FOV_MM * 2.5e-3 * G0)
    for name, value in {"nav_on": 1, "no_views": RAW_VIEWS, "views_per_seg": ETL,
                        "gp_init_var": int(phase * 32767)}.items():
        text = set_scalar(text, name, value)
    text = replace_record(text, ":SMY ", f":SMY {abs(phase):.6g}")
    data = ordered_bytes(text.replace("\n", "\r\n").encode("latin1"), SOURCE)
    folder = HERE / stem
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stem}.ppr"
    path.write_bytes(data)
    with (folder / "acquisition_rows.csv").open("w", encoding="utf8") as fh:
        fh.write("row_1based,acq_b,acq_x,acq_y,acq_z,acq_deltas_us\n")
        fh.writelines(",".join(map(str, (i, *r))) + "\n" for i, r in enumerate(rows.tolist(), 1))
    return path


def validate(path, template, rows):
    raw = path.read_bytes()
    p, _ = read_ppr(path)
    t, _ = read_ppr(template)
    n = len(rows)
    table = np.column_stack([p[k][:n] for k in ("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas")])
    changed = {k for k in set(p) | set(t) if p.get(k) != t.get(k)}
    allowed = {"nav_on", "no_views", "views_per_seg", "gp_init_var", "no_experiments", "no_diff_acq",
               "acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas", "acq_small_deltas", "acq_grad", "sm_delta",
               "b_input_mode"}
    checks = {
        "latin1_CRLF": b"\n" not in raw.replace(b"\r\n", b""),
        "console_record_order": ordered_bytes(raw, SOURCE) == raw,
        "only_intended_records_changed": changed <= allowed,
        "table_matches": np.array_equal(table, rows),
        "counts": p["no_experiments"] == p["no_diff_acq"] == n,
        "unit_directions": bool(np.all(np.abs((table[:, 1:4] ** 2).sum(1) - 1e6) <= 3e3)),
        "small_deltas_inherit_5ms": not any(p["acq_small_deltas"]) and p["sm_delta"] == SMALL_DELTA_MS * 1000,
        "nav1_layout": (p["nav_on"], p["no_views"], p["views_per_seg"], p["gp_init_var"]) == (1, 144, 16, -927),
        "timing_as_template": all(p[k] == t[k] for k in ("tr", "te", "esp", "sample_period", "no_slices")),
    }
    it = map_events(SOURCE, path, max_shots=0, rf_latency_us=3, **NOMINAL)
    snaps = [e[2] for e in it.misc_events if e[0] == "preflight"]
    checks["PPL_preflight_all_rows"] = [s["diff_acq_cnt"] for s in snaps] == list(range(n))
    checks["PPL_preflight_Delta"] = [s["big_delta_us"] for s in snaps] == table[:, 4].tolist()
    checks["PPL_no_messages"] = not it.out
    # One full volume at the largest gradient (largest b, then shortest Delta).
    top = table[table[:, 0] == table[:, 0].max()]
    row = top[np.argmin(top[:, 4])]
    over = {"no_diff_acq": 1, "no_experiments": 1, "no_disacq": 0}
    for k, v in zip(("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas"), row):
        over[k] = [int(v)] + [0] * 511
    vol = map_events(SOURCE, path, overrides=over, max_shots=p["no_slices"] * SHOTS, rf_latency_us=3, **NOMINAL)
    per_slice = defaultdict(list)
    for a in vol.adc:
        per_slice[a["vars"]["current_slice"]].append(a["vars"]["gp_mul"])
    checks["volume_completed"] = vol.vars["completed_ex"].value == 1 and not vol.out
    checks["volume_144_ADC_per_slice"] = (len(per_slice) == p["no_slices"]
                                          and all(len(v) == RAW_VIEWS for v in per_slice.values()))
    checks["volume_128_unique_PE"] = all(set(range(-64, 64)) <= set(v) for v in per_slice.values())
    checks["no_timer_overrun"] = not any(f["kind"] == "timer_overrun" for f in vol.flags)
    return checks, [m for _, m in it.out]


def main():
    plans, six = protocols()
    out = []
    for name, template, rows, what in plans:
        stem = f"FSE-DWI_{DATE}_v184_{name}"
        path = build(stem, template, rows)
        checks, messages = validate(path, template, rows)
        secs = (len(rows) * SHOTS + DUMMIES) * TR_MS / 1000
        out.append(dict(scan=name, ppr=path.relative_to(ROOT).as_posix(), purpose=what,
                        template=template.relative_to(ROOT).as_posix(), volumes=len(rows),
                        duration=f"{int(secs // 60)}:{int(secs % 60):02d}", duration_s=secs,
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                        ppl_messages=messages, checks=checks, all_pass=all(checks.values())))
        bad = [k for k, v in checks.items() if not v]
        print(f"{name}: {len(rows)} vols, {out[-1]['duration']}, all pass: {not bad} {bad or ''} {messages or ''}")
    summary = dict(source_ppl_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                   testE_directions=[list(d) for d in six],
                   testE_design_condition=float(np.linalg.cond(design(six))),
                   protocols=out)
    (HERE / "validation.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
