"""Build and check the 29 October multi-Delta in-vivo PPR.

Same protocol as the 28 October PPR (v1.84, nav_on 2, 3 x 1.5 mm at
-3.5/0/+3.5 mm, TR 2500, TE 54, 25 kHz / ESP 13, ETL 16) with the table:
b1000/2500/4000/6000 at 12/24/24/32 directions for each Delta 15, 25 and
40 ms, plus 4 b0 per Delta interleaved through the scan (288 rows).

small delta is common to every row. 4 ms cannot reach b6000 at Delta 15
(PPL b_max 4722); the PPL's boundary there is 4.543 ms, so 4.6 ms is used.
TE 54 covers Delta 40 at delta 4.6 (PPL minimum 52.85 ms).

Run from the repository root:
  python experiments/2026-10-29_invivo_scan/build_ppr.py
"""
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = spec_from_file_location("oct28_build", ROOT / "experiments/2026-10-28_invivo_scan/build_ppr.py")
base = module_from_spec(spec)
sys.modules["oct28_build"] = base
spec.loader.exec_module(base)

SMALL_DELTA_MS = 4.6
SHELLS = [(0, 4), (1000, 12), (2500, 24), (4000, 24), (6000, 32)]
SCHEME = {delta: SHELLS for delta in (15, 25, 40)}
STEM = "FSE-DWI_10-29-2026_v184_D15-25-40_d4p6_TE54_4shell_3sl_nav2"
# Pre-scan ETL comparison: full-scan settings, Delta 40 only, 4 b0 + the
# same 32 b6000 directions as the full scan.
ETL_SCHEME = {40: [(0, 4), (6000, 32)]}
ETL_STEMS = {etl: f"FSE-DWI_10-29-2026_v184_ETL{etl}_D40_d4p6_TE54_b0-b6000_N32_3sl_nav2"
             for etl in (8, 16)}


def boundary(small_us):
    """Does the actual PPL accept b6000 at Delta 15 with this small delta?"""
    over = {"no_diff_acq": 1, "no_experiments": 1, "no_disacq": 0, "report_on": 1,
            "sm_delta": small_us, "acq_b": [6000] + [0] * 511, "acq_x": [1000] + [0] * 511,
            "acq_y": [0] * 512, "acq_z": [0] * 512, "acq_deltas": [15000] + [0] * 511}
    path = HERE / STEM / f"{STEM}.ppr"
    it = base.map_events(base.SOURCE, path, overrides=over, max_shots=1, rf_latency_us=3, **base.NOMINAL)
    return len(it.adc) > 0


def main():
    rows = base.order_rows(base.build_rows(SCHEME, SMALL_DELTA_MS), "interleave",
                           small_delta_ms=SMALL_DELTA_MS, seed=0)
    n_b0 = 4 * len(SCHEME)
    shells = {b: n * len(SCHEME) for b, n in SHELLS}
    slots = [i * len(rows) // n_b0 for i in range(n_b0)]
    result = base.check(STEM, rows, shells, slots, SMALL_DELTA_MS, HERE)
    result["small_delta_boundary_at_Delta15_b6000"] = {
        "4542 us accepted": boundary(4542), "4543 us accepted": boundary(4543),
        "4000 us accepted": boundary(4000)}
    etl_rows = base.order_rows(base.build_rows(ETL_SCHEME, SMALL_DELTA_MS), "interleave",
                               small_delta_ms=SMALL_DELTA_MS, seed=0)
    etl_results = [base.check(stem, etl_rows, {0: 4, 6000: 32}, [0, 9, 18, 27],
                              SMALL_DELTA_MS, HERE, etl) for etl, stem in ETL_STEMS.items()]
    summary = dict(template=base.TEMPLATE.relative_to(ROOT).as_posix(),
                   source_ppl_sha256=base.sha(base.SOURCE),
                   generator_sha256=base.sha(ROOT / "scanner/recon/make_dirs.py"),
                   geometry=base.geometry(), protocols=[result, *etl_results])
    (HERE / "validation.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    print(json.dumps(result["small_delta_boundary_at_Delta15_b6000"]))


if __name__ == "__main__":
    main()
