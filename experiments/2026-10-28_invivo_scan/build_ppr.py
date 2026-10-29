"""Build and check the 28 October in-vivo PPR (test1 protocol, revised).

Starts from the 20 October full-scan PPR, i.e. the protocol test1 was loaded
from (test1 differs from it only in the console-edited geometry). Changes:
TR 2500, TE 54, Delta 40 / delta 4 on every row, 25 kHz with ESP 13 (its
minimum), nav_on 2, three 1.5-mm slices at -3.5/0/+3.5 mm, and a
make_dirs.py table: 24 directions at b1000/2500/4000/6000 plus 4 b0.

Run from the repository root:
  python experiments/2026-10-28_invivo_scan/build_ppr.py
"""
from __future__ import annotations

from collections import Counter, defaultdict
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
from build_pprs import replace_record, set_scalar, set_array
from make_dirs import build_rows, order_rows, patch_ppr
from dwfse.ppl.run import map_events
from dwfse.ppl.ppr import read_ppr
from examples.validate_v182_v1912 import NOMINAL
from bare_bones_recon_fse import read_diffusion, pe_rows

SOURCE = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
TEMPLATE = (ROOT / "experiments/2026-10-20_invivo_full_scan"
            "/FSE-DWI_10-20-2026_v184_full_D15-45_d5_N24_7sl_pitch2p0/FSE-DWI_10-20-2026_v184_test0.ppr")
STEM = "FSE-DWI_10-28-2026_v184_D40_d4_4shell_N24_3sl_nav2"
# Quick pilot, same protocol: b0, then b6000 along the worst (y, phase encode,
# dorsoventral) and best (x, readout, left-right) axes for motion ghosting in
# the 12/20 October in-vivo data.
PILOT_STEM = "FSE-DWI_10-28-2026_v184_pilot_b0_b6000_y_x_3sl_nav2"
PILOT_ROWS = np.array([[0, 1000, 0, 0, 40000],
                       [6000, 0, 1000, 0, 40000],
                       [6000, 1000, 0, 0, 40000]])

DELTA_MS, SMALL_DELTA_MS = 40, 4
SCHEME = {DELTA_MS: [(0, 4), (1000, 24), (2500, 24), (4000, 24), (6000, 24)]}
TR, TE, ESP = 2500, 54, 13
SAMPLE_PERIOD = 400          # 0.1-us ticks: 40 us dwell = 25 kHz
SP_RECORD = ':SAMPLE_PERIOD sample_period, 400, 14, "25.0 KHz  40 \xb5s"'
FOV_MM, N_PE, N_READ, ETL = 40, 128, 128, 16
THICKNESS_MM, PITCH_MM = 1.5, 3.5
OFFSETS_MM = [-PITCH_MM, 0.0, PITCH_MM]
G0 = 25447                   # grad_var[0] of the template
SHOTS = N_PE // ETL + 1      # volume-navigator train + imaging shots
RAW_VIEWS = SHOTS * (ETL + 1)  # nav_on 2 appends one PE=0 echo to every shot


def layout(etl):
    """(shots, raw views) for nav_on 2: volume-navigator train + imaging shots, ETL+1 echoes each."""
    shots = N_PE // etl + 1
    return shots, shots * (etl + 1)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def geometry(raw_views=RAW_VIEWS):
    """Console PARSETUP values, same inferred equations as build_pprs.py."""
    # The PPL's offset table is 400 units per nominal slice thickness.
    dac = [int(round(400 * z / THICKNESS_MM)) for z in OFFSETS_MM]
    read = -1 / (FOV_MM * SAMPLE_PERIOD * 1e-7 * G0)
    phase = -(raw_views / 2) / (FOV_MM * 2.5e-3 * G0)       # raw views incl. navigators
    return dict(
        fov_slice_off=dac,
        offsets_mm=[d * THICKNESS_MM / 400 for d in dac],
        # SLICE_SEPARATION DAC follows 1070 * pitch / thickness on every saved scan.
        separation_dac=int(round(1070 * PITCH_MM / THICKNESS_MM)),
        gr_var=int(read * 32767), smx=abs(read),
        gp_init_var=int(phase * 32767), smy=abs(phase))


def build(stem, rows, small_delta_ms=SMALL_DELTA_MS, folder=HERE, etl=ETL):
    text = TEMPLATE.read_bytes().decode("latin1").replace("\r\n", "\n")
    _, raw_views = layout(etl)
    geo = geometry(raw_views)
    text = patch_ppr(text, rows, small_delta_ms)
    scalars = {
        "tr": TR, "te": TE, "esp": ESP, "sm_delta": int(round(small_delta_ms * 1000)),
        "nav_on": 2, "no_views": raw_views, "views_per_seg": etl + 1,
        "no_slices": len(OFFSETS_MM), "slice_interleave": 2,
        "v184_phase_on": 0, "v183_phmode": 0, "v183_phcal": 0, "phcor0": 0,
    }
    for name, value in scalars.items():
        text = set_scalar(text, name, value)
    text = replace_record(text, ":SAMPLE_PERIOD ", SP_RECORD)
    text = replace_record(text, ":READ_VAR ", f":READ_VAR gr_var, {geo['gr_var']}")
    text = replace_record(text, ":PHASE_VAR ", f":PHASE_VAR gp_init_var, {geo['gp_init_var']}")
    text = replace_record(text, ":SMX ", f":SMX {geo['smx']:.10g}")
    text = replace_record(text, ":SMY ", f":SMY {geo['smy']:.10g}")
    text = replace_record(text, ":SLICE_THICKNESS ", f":SLICE_THICKNESS gs_var, -918, {THICKNESS_MM:g}")
    text = replace_record(text, ":SLICE_SEPARATION ",
                          f":SLICE_SEPARATION slice_offset, {geo['separation_dac']}, {PITCH_MM:g}")
    n = len(OFFSETS_MM)
    text = replace_record(text, ":MULTI_ORIENTATION ", f":MULTI_ORIENTATION {n}\n" + ", 0" * n)
    for kind, name in (("X_ANGLE", "r_angle_var"), ("Y_ANGLE", "p_angle_var"),
                       ("Z_ANGLE", "s_angle_var"), ("FOV_READ_OFF", "fov_read_off"),
                       ("FOV_PHASE_OFF", "fov_phase_off")):
        text = set_array(text, name, [0] * n, capacity=n, kind=kind)
    text = set_array(text, "fov_slice_off", geo["fov_slice_off"], capacity=n, kind="FOV_SLICE_OFF")
    text = replace_record(text, ":FOV_OFFSETS ", f":FOV_OFFSETS {n}\n" +
                          "\n".join(f", 0, 0, {z:g}" for z in geo["offsets_mm"]))
    data = ordered_bytes(text.replace("\n", "\r\n").encode("latin1"), SOURCE)
    folder = folder / stem
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stem}.ppr"
    path.write_bytes(data)
    with (folder / "acquisition_rows.csv").open("w", encoding="utf8") as fh:
        fh.write("row_1based,acq_b,acq_x,acq_y,acq_z,acq_deltas_us\n")
        fh.writelines(",".join(map(str, (i, *r))) + "\n" for i, r in enumerate(rows.tolist(), 1))
    return path, geo


def validate(path, rows, geo, shells_expected, b0_slots, small_delta_ms=SMALL_DELTA_MS, etl=ETL):
    sd_us = int(round(small_delta_ms * 1000))
    shots, raw_views = layout(etl)
    raw = path.read_bytes()
    p, _ = read_ppr(path)
    n = len(rows)
    table = np.column_stack([p[k][:n] for k in ("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas")])
    norm2 = (table[:, 1:4] ** 2).sum(1)
    shells = Counter(int(b) for b in table[:, 0])
    v = table[table[:, 0] == 6000, 1:4] / 1000
    design = np.column_stack((v[:, 0]**2, v[:, 1]**2, v[:, 2]**2,
                              2*v[:, 0]*v[:, 1], 2*v[:, 0]*v[:, 2], 2*v[:, 1]*v[:, 2]))
    diff = read_diffusion(raw.decode("latin1"))
    checks = {
        "latin1_CRLF": b"\n" not in raw.replace(b"\r\n", b""),
        "console_record_order": ordered_bytes(raw, SOURCE) == raw,
        "table_matches_generator": np.array_equal(table, rows),
        "tails_zero": all(not any(p[k][n:]) for k in ("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas")),
        "small_deltas_inherit": not any(p["acq_small_deltas"]) and p["sm_delta"] == sd_us,
        "counts": p["no_experiments"] == p["no_diff_acq"] == n,
        "shells": shells == shells_expected,
        "b0_slots": np.flatnonzero(table[:, 0] == 0).tolist() == b0_slots,
        "unit_directions": bool(np.all(np.abs(norm2 - 1e6) <= 3e3)),
        "timing": (p["tr"], p["te"], p["esp"], p["sample_period"]) == (TR, TE, ESP, SAMPLE_PERIOD),
        "nav2_layout": (p["nav_on"], p["no_views"], p["views_per_seg"]) == (2, raw_views, etl + 1),
        "geometry": (p["no_slices"] == 3 and p["fov_slice_off"] == geo["fov_slice_off"]
                     and p["gs_var"] == -918),
        "orientation_arrays_3": all(len(p[k]) == 3 for k in
                                    ("r_angle_var", "p_angle_var", "s_angle_var",
                                     "fov_read_off", "fov_phase_off")),
        "read_phase_DAC": (p["gr_var"], p["gp_init_var"]) == (geo["gr_var"], geo["gp_init_var"]),
        "recon_reads_timing": (diff["big_deltas"].tolist() == (table[:, 4] / 1000).tolist()
                               and diff["small_deltas"].tolist() == [sd_us / 1000] * n),
        "recon_PE_permutation": set(pe_rows(N_PE, etl, 1)) == set(range(N_PE)),
    }
    if len(v) >= 6:
        checks["tensor_rank6_per_shell"] = int(np.linalg.matrix_rank(design)) == 6
    # Every row's PPL preflight on the exact file, no overrides.
    it = map_events(SOURCE, path, max_shots=0, rf_latency_us=3, **NOMINAL)
    snaps = [e[2] for e in it.misc_events if e[0] == "preflight"]
    checks["PPL_preflight_all_rows"] = [s["diff_acq_cnt"] for s in snaps] == list(range(n))
    checks["PPL_preflight_Delta_delta"] = ([s["big_delta_us"] for s in snaps] == table[:, 4].tolist()
                                           and [s["sm_delta_us"] for s in snaps] == [sd_us] * n)
    checks["PPL_no_abort_message"] = not it.out
    # One complete volume through all three slices, at the largest b and the
    # shortest Delta among those (the highest diffusion gradient).
    top = table[table[:, 0] == table[:, 0].max()]
    row = top[np.argmin(top[:, 4])]
    over = {"no_diff_acq": 1, "no_experiments": 1, "no_disacq": 0, "report_on": 1}
    for k, val in zip(("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas"), row):
        over[k] = [int(val)] + [0] * 511
    vol = map_events(SOURCE, path, overrides=over, max_shots=3 * shots, rf_latency_us=3, **NOMINAL)
    printed = [m.strip() for _, m in vol.out if m.strip()]
    errors = [m for m in printed if "too short" in m or "E043" in m or "abort" in m.lower()]
    per_slice = defaultdict(list)
    for a in vol.adc:
        per_slice[a["vars"]["current_slice"]].append(a["vars"]["gp_mul"])
    checks["volume_completed"] = vol.vars["completed_ex"].value == 1 and not errors
    checks["volume_3_slices_153_ADC"] = (sorted(per_slice) == [1, 2, 3]
                                         and all(len(v) == raw_views for v in per_slice.values()))
    checks["volume_128_unique_PE"] = all(set(range(-64, 64)) <= set(v) for v in per_slice.values())
    checks["no_timer_overrun"] = not any(f["kind"] == "timer_overrun" for f in vol.flags)
    reported = [m for m in printed if m.startswith(("Minimum", "Max achievable", "b[0]"))]
    return checks, reported, it.out, vol.t / 1e6


def check(stem, rows, shells_expected, b0_slots, small_delta_ms=SMALL_DELTA_MS, folder=HERE, etl=ETL):
    path, geo = build(stem, rows, small_delta_ms, folder, etl)
    checks, reported, preflight_msgs, volume_s = validate(path, rows, geo, shells_expected, b0_slots,
                                                          small_delta_ms, etl)
    seconds = (len(rows) * layout(etl)[0] + 4) * TR / 1000
    result = {
        "ppr": path.relative_to(ROOT).as_posix(), "sha256": sha(path), "volumes": len(rows),
        "duration_s": seconds, "duration": f"{int(seconds // 60)}:{seconds % 60:04.1f}",
        "ppl_reported": sorted(set(reported)), "preflight_messages": preflight_msgs,
        "modelled_one_volume_s": volume_s, "checks": checks,
        "all_checks_pass": all(checks.values()),
    }
    for k, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {k}")
    print(f"{result['ppr']}  duration {result['duration']}  all pass: {result['all_checks_pass']}\n")
    return result


def main():
    rows = order_rows(build_rows(SCHEME, SMALL_DELTA_MS), "interleave",
                      small_delta_ms=SMALL_DELTA_MS, seed=0)
    protocols = [
        check(STEM, rows, {0: 4, 1000: 24, 2500: 24, 4000: 24, 6000: 24}, [0, 25, 50, 75]),
        check(PILOT_STEM, PILOT_ROWS, {0: 1, 6000: 2}, [0]),
    ]
    result = {
        "template": TEMPLATE.relative_to(ROOT).as_posix(), "source_ppl_sha256": sha(SOURCE),
        "generator": "scanner/recon/make_dirs.py", "generator_sha256": sha(ROOT / "scanner/recon/make_dirs.py"),
        "geometry": geometry(), "protocols": protocols,
        "not_covered": ["vendor console acceptance", "slice_interleave ordering on hardware",
                        "RF calibration (rfcal 594 is an inherited seed)", "CHESS on this subject",
                        "full multi-volume playback"],
    }
    (HERE / "validation.json").write_text(json.dumps(result, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
