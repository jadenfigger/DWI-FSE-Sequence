"""Build the October 20 in-vivo PPRs using scanner/recon/make_dirs.py.

The user revised small delta from 4 to 5 ms after the PPL rejected
b6000/Delta15/delta4. The full requested b/Delta grid is retained at delta5.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments/2026-10-18_v184_scan_plan"))
from fix_console_order import ordered_bytes
from scanner.recon.make_dirs import ARRAY_NAMES, build_rows, order_rows
from dwfse.ppl.ppr import read_ppr

SOURCE = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
TEMPLATE = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_etl16.ppr"
OFFSETS_MM = [-6, -4, -2, 0, 2, 4, 6]
DIRECTIONS = 24
B0_PER_DELTA = 4
SMALL_DELTA_MS = 5


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_record(text, directive, body):
    pattern = rf"(?m)^{re.escape(directive)}[^\n]*(?:\n,[^\n]*)*\n?"
    text, count = re.subn(pattern, lambda _: body.rstrip("\n") + "\n", text)
    if count != 1:
        raise ValueError(f"expected one record {directive}, got {count}")
    return text


def set_scalar(text, name, value):
    pattern = rf"(?m)^(:[A-Z0-9_]+ {re.escape(name)}, )[^,\n]+"
    text, count = re.subn(pattern, lambda m: m[1] + str(value), text)
    if count != 1:
        raise ValueError(f"expected one scalar {name}, got {count}")
    return text


def set_array(text, name, values, capacity=512, kind="VAR_ARRAY"):
    values = [int(x) for x in values]
    if len(values) > capacity:
        raise ValueError(f"{name} too long")
    values += [0] * (capacity - len(values))
    lines = [f":{kind} {name}, {capacity}, {values[0]}"]
    lines += [", " + ", ".join(map(str, values[k:k+8])) for k in range(1, capacity, 8)]
    return replace_record(text, f":{kind} {name},", "\n".join(lines))


def protocol(rows, phase_on=0):
    """Complete Latin-1/CRLF PPR, with all geometry records kept consistent."""
    text = TEMPLATE.read_bytes().decode("latin1").replace("\r\n", "\n")
    params, _ = read_ppr(TEMPLATE)
    settings = {
        "no_samples": 128, "no_views": 144, "views_per_seg": 16,
        "no_views_2": 1, "nav_on": 1, "no_slices": 7, "batch_slices": 0,
        "batch_interleave": 1, "slice_interleave": 2,
        "no_experiments": len(rows), "no_diff_acq": len(rows),
        "no_averages": 1, "no_disacq": 4, "no_discard": 0,
        "te": 59, "esp": 11, "tr": 2000, "sm_delta": SMALL_DELTA_MS * 1000,
        "big_delta": 30000, "b_input_mode": 1, "diff_on": 1,
        "v183_phmode": 0, "v183_phcal": 0, "phcor0": 0,
        "v184_phase_on": phase_on, "v184_phase_bias": 12, "v184_phase_slope": -210,
        "slice_mm_10": 0, "gating": 0, "mains_gating": 0,
        "alpha": 90, "p180_scale": 200,
        "chess_on": 1, "chess_gauss": 0, "chess_mul": 256,
        "chem_shift_freq": -1400, "t_chess": 710,
    }
    for name, value in settings.items():
        text = set_scalar(text, name, value)
    # Same inferred PARSETUP equations as dwfse.generate.parsetup; truncate
    # integer DACs. Use RAW view count in gp_init_var, including navigator.
    g0 = params["grad_var"][0]
    read_normalized = -1 / (40 * params["sample_period"] * 1e-7 * g0)
    phase_normalized = -(144 / 2) / (40 * 2.5e-3 * g0)
    text = replace_record(text, ":FOV ", ":FOV 40")
    text = replace_record(text, ":READ_VAR ", f":READ_VAR gr_var, {int(read_normalized * 32767)}")
    text = replace_record(text, ":PHASE_VAR ", f":PHASE_VAR gp_init_var, {int(phase_normalized * 32767)}")
    text = replace_record(text, ":SMX ", f":SMX {abs(read_normalized):.10g}")
    text = replace_record(text, ":SMY ", f":SMY {abs(phase_normalized):.10g}")
    text = replace_record(text, ":SLICE_THICKNESS ", ":SLICE_THICKNESS gs_var, -1377, 1")
    text = replace_record(text, ":SLICE_SEPARATION ", ":SLICE_SEPARATION slice_offset, 2140, 2")
    text = replace_record(text, ":MULTI_ORIENTATION ", ":MULTI_ORIENTATION 7\n, 0, 0, 0, 0, 0, 0, 0")
    for kind, name in (("X_ANGLE", "r_angle_var"), ("Y_ANGLE", "p_angle_var"),
                       ("Z_ANGLE", "s_angle_var"), ("FOV_READ_OFF", "fov_read_off"),
                       ("FOV_PHASE_OFF", "fov_phase_off")):
        text = set_array(text, name, [0] * 7, capacity=7, kind=kind)
    text = set_array(text, "fov_slice_off", [400*z for z in OFFSETS_MM], capacity=7, kind="FOV_SLICE_OFF")
    text = replace_record(text, ":FOV_OFFSETS ", ":FOV_OFFSETS 7\n" +
                          "\n".join(f", 0, 0, {z}" for z in OFFSETS_MM))
    for col, name in enumerate(ARRAY_NAMES):
        text = set_array(text, name, rows[:, col])
    text = set_array(text, "acq_small_deltas", [0] * 512)
    # acq_grad is recomputed by b_input_mode=1; clear stale template entries.
    text = set_array(text, "acq_grad", [0] * 512)
    return ordered_bytes(text.encode("latin1"), SOURCE)


def save(stem, rows, phase_on=0):
    folder = HERE / stem
    folder.mkdir(exist_ok=True)
    path = folder / (stem + ".ppr")
    path.write_bytes(protocol(rows, phase_on))
    with (folder / "acquisition_rows.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(["row_1based", *ARRAY_NAMES])
        writer.writerows((i, *row) for i, row in enumerate(rows.tolist(), 1))
    counts = {f"Delta{d//1000}_b{b}": int(np.count_nonzero((rows[:, 4] == d) & (rows[:, 0] == b)))
              for d, b in sorted(set(zip(rows[:, 4], rows[:, 0])))}
    return {
        "ppr": path.relative_to(HERE).as_posix(), "sha256": sha(path),
        "volumes": len(rows), "slices": OFFSETS_MM,
        "rows_per_b_and_delta": counts, "phase_on": phase_on,
        "duration_seconds": (len(rows) * 9 + 4) * 2,
        "physical_image_quality": "NOT_ESTABLISHED_AT_REQUESTED_OFFSETS",
        "console_acceptance": "NOT_PERFORMED",
    }


def main():
    scheme = {d: [(0, B0_PER_DELTA), *[(b, DIRECTIONS) for b in (1000, 2500, 4000, 6000)]]
              for d in (15, 25, 35, 45)}
    rows = order_rows(build_rows(scheme, SMALL_DELTA_MS), "interleave",
                      small_delta_ms=SMALL_DELTA_MS, seed=0)
    main_stem = "FSE-DWI_10-20-2026_v184_full_D15-45_d5_N24_7sl_pitch2p0"
    items = [save(main_stem, rows)]
    checks = build_rows({d: [(0, 1), (1000, 1)] for d in scheme}, SMALL_DELTA_MS)
    # Use +z at b1000 for sensitivity to diffusion/imaging cross terms.
    checks[checks[:, 0] > 0, 1:4] = [0, 0, 1000]
    for phase in (0, 1):
        items.append(save(f"FSE-DWI_10-20-2026_v184_offset_check_ph{phase}", checks, phase))
    manifest = {
        "date": "2026-10-20", "small_delta_ms": SMALL_DELTA_MS,
        "original_request_adjustment": "small delta 4 -> 5 ms following user's delta5 question; retain all b/Delta combinations",
        "generator": "scanner/recon/make_dirs.py", "generator_sha256": sha(ROOT / "scanner/recon/make_dirs.py"),
        "source": SOURCE.relative_to(ROOT).as_posix(), "source_sha256": sha(SOURCE),
        "template": TEMPLATE.relative_to(ROOT).as_posix(), "template_sha256": sha(TEMPLATE),
        "assumptions": {"directions_per_nonzero_shell": DIRECTIONS, "b0_per_Delta": B0_PER_DELTA,
                        "slice_thickness_mm": 1, "slice_pitch_mm": 2, "nominal_gap_mm": 1,
                        "orientation": "template orientation; all angles zero; adjust at console",
                        "rfcal_inherited_seed": 594, "rfcal_status": "REPLACE_WITH_ACTUAL_COIL_LOAD_CALIBRATION",
                        "CHESS": "rectangle 710 us/mul256/-1400 Hz; verify on subject",
                        "phase": "mode0/phcal0/phcor0=0; full scan first-180 law OFF pending offset check",
                        "reconstruction": "volume/shot navigator corrections OFF baseline",
                        "FOV_DAC": "inferred PARSETUP formulas; verify console geometry",
                        "timing": "delta5; TE59/ESP11/TR2000 ms; nav1; 128 imaging PE +16 volume-navigator views"},
        "protocols": items,
    }
    (HERE / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    print(json.dumps({"small_delta_ms": SMALL_DELTA_MS, "protocols": items}, indent=2))


if __name__ == "__main__":
    main()
