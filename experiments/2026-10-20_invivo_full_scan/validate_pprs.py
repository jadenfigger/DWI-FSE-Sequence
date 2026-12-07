"""Check final bytes, all-row PPL preflight, and a complete sampled volume.

This is source-model validation, not vendor-console or measured image QA.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments/2026-10-18_v184_scan_plan"))
sys.path.insert(0, str(ROOT / "scanner/recon"))
# Reuse the existing validation's equivalent current-time history lookup fast
# paths, so a volume does not repeatedly scan all previous gradient events.
from validate_plan import gradient_audit
from fix_console_order import ordered_bytes
from dwfse.ppl.run import map_events
from dwfse.ppl.ppr import read_ppr
from examples.validate_v182_v1912 import NOMINAL
from bare_bones_recon_fse import read_diffusion, diffusion_timing_sidecar, pe_rows
from effective_b import navigator_policy
from build_pprs import SOURCE, OFFSETS_MM, sha


def flag_summary(it):
    return {"counts": dict(Counter(f["kind"] for f in it.flags)),
            "first_examples": it.flags[:5]}


def check_file(item):
    path = HERE / item["ppr"]
    raw = path.read_bytes()
    text = raw.decode("latin1")
    p, _ = read_ppr(path)
    n = p["no_diff_acq"]
    checks = {
        "manifest_hash": sha(path) == item["sha256"],
        "latin1_CRLF": b"\n" not in raw.replace(b"\r\n", b""),
        "full_console_record_order": ordered_bytes(raw, SOURCE) == raw,
        "acquisition_array_sizes": all(len(p[k]) == 512 for k in
            ("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas", "acq_small_deltas", "acq_grad")),
        "counts": n == p["no_experiments"] == item["volumes"],
        "five_arrays_tail_zero": all(not any(p[k][n:]) for k in
            ("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas")),
        "global_small_delta5": p["sm_delta"] == 5000 and not any(p["acq_small_deltas"]),
        "timing": p["te"] == 59 and p["esp"] == 11 and p["tr"] == 2000,
        "matrix": p["no_samples"] == 128 and p["no_views"] == 144 and p["views_per_seg"] == 16,
        "nav1_one_average": p["nav_on"] == 1 and p["no_averages"] == 1,
        "geometry": p["no_slices"] == 7 and p["fov_slice_off"] == [400*z for z in OFFSETS_MM],
        "orientation_array_sizes": all(len(p[k]) == 7 for k in
            ("r_angle_var", "p_angle_var", "s_angle_var", "fov_read_off", "fov_phase_off")),
        "phase_controls": p["v183_phmode"] == 0 and p["v183_phcal"] == 0 and
                          p["phcor0"] == 0 and p["v184_phase_on"] == item["phase_on"],
        "FOV40": ":FOV 40\r\n" in text and p["gr_var"] == -1287 and p["gp_init_var"] == -927,
    }
    rows = np.column_stack([p[k][:n] for k in ("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas")])
    norm2 = (rows[:, 1:4] ** 2).sum(axis=1)
    checks["PPL_direction_norms"] = bool(np.all((norm2 >= 902500) & (norm2 <= 1102500)))
    counts = {f"Delta{d//1000}_b{b}": int(np.count_nonzero((rows[:, 4] == d) & (rows[:, 0] == b)))
              for d, b in sorted(set(zip(rows[:, 4], rows[:, 0])))}
    checks["all_shell_counts"] = counts == item["rows_per_b_and_delta"]
    if n == 400:
        checks["b0_spacing"] = np.flatnonzero(rows[:, 0] == 0).tolist() == list(range(0, 400, 25))
        checks["full_requested_grid"] = len(counts) == 20 and all(
            counts[f"Delta{d}_b{b}"] == (4 if b == 0 else 24)
            for d in (15, 25, 35, 45) for b in (0, 1000, 2500, 4000, 6000))
        v = rows[rows[:, 0] == 1000][:24, 1:4] / 1000
        design = np.column_stack((v[:, 0]**2, v[:, 1]**2, v[:, 2]**2,
                                  2*v[:, 0]*v[:, 1], 2*v[:, 0]*v[:, 2], 2*v[:, 1]*v[:, 2]))
        checks["tensor_design_rank6"] = int(np.linalg.matrix_rank(design)) == 6
    diff = read_diffusion(text)
    timing = diffusion_timing_sidecar(diff, n)
    checks["recon_timing"] = (timing["SmallDeltaByVolume_ms"] == [5.0]*n and
                              timing["BigDeltaByVolume_ms"] == (rows[:, 4]/1000).tolist())
    checks["recon_correction_off"] = navigator_policy(text) == ("off", "off")
    checks["128_PE_permutation"] = set(pe_rows(128, 16, 1)) == set(range(128))
    # Exact final PPR, no parameter overrides: execute all row guards before
    # stopping at the first playback shot. This is not a full 400-volume run.
    it = map_events(SOURCE, path, max_shots=0, rf_latency_us=3, **NOMINAL)
    preflight = [e[2]["diff_acq_cnt"] for e in it.misc_events if e[0] == "preflight"]
    checks["all_rows_actual_PPL_preflight"] = preflight == list(range(n))
    snapshots = [e[2] for e in it.misc_events if e[0] == "preflight"]
    checks["PPL_unsigned_Deltas_unwrapped"] = [e["big_delta_us"] for e in snapshots] == rows[:, 4].tolist()
    checks["PPL_small_delta5_each_row"] = [e["sm_delta_us"] for e in snapshots] == [5000]*n
    checks["preflight_no_abort_message"] = not it.out
    result = {"ppr": item["ppr"], "sha256": sha(path), "checks": checks,
              "preflight_rows": len(preflight), "preflight_messages": it.out,
              "preflight_flags": flag_summary(it)}
    print(f"Preflight {path.name}: {len(preflight)}/{n} rows", flush=True)
    return result, rows, p


def sampled_volume(path, row):
    # Preserve the full geometry/timing and exact sampled b/Delta/direction;
    # reduce only table/experiment counts and startup dummies for this probe.
    overrides = {"no_diff_acq": 1, "no_experiments": 1, "no_disacq": 0}
    for k, v in zip(("acq_b", "acq_x", "acq_y", "acq_z", "acq_deltas"), row):
        overrides[k] = [int(v)] + [0]*511
    it = map_events(SOURCE, path, overrides=overrides, max_shots=64, rf_latency_us=3, **NOMINAL)
    groups = defaultdict(list)
    for a in it.adc:
        groups[a["vars"]["current_slice"]].append(a["vars"])
    checks = {"normal_completion": it.vars["completed_ex"].value == 1,
              "all_63_slice_shots": it.shots == 63,
              "all_7_slices": set(groups) == set(range(1, 8)),
              "no_abort_message": not it.out,
              "no_timer_overrun": not any(f["kind"] == "timer_overrun" for f in it.flags)}
    coverage = []
    for s in range(1, 8):
        adc = groups[s]
        pe = [a["gp_mul"] for a in adc if a["nav_cnt"] != 0]
        checks[f"slice{s}_144_raw_128_unique_PE"] = len(adc) == 144 and len(pe) == 128 and set(pe) == set(range(-64, 64))
        # The interpreter explicitly does not implement vendor slice ordering.
        # This confirms stored offset coverage under its sequential fallback,
        # not physical odd/even interleave order on the scanner.
        checks[f"slice{s}_stored_offset_coverage_in_model"] = all(a["pos_index"] == s-1 for a in adc)
        coverage.append({"slice": s, "z_mm": OFFSETS_MM[s-1], "raw_ADC": len(adc),
                         "imaging_ADC": len(pe), "distinct_PE": len(set(pe))})
    peaks, ready = gradient_audit(it)
    checks["combined_logical_DAC_in_range"] = all(v <= 32767+1e-6 for v in peaks.values())
    checks["no_RF_ADC_DAC_range_flags"] = not any(
        f["kind"] == "adc" or (f["kind"] == "gradient" and "outside DAC range" in f["msg"])
        or (f["kind"] == "rf" and "differ from frame dwell" not in f["msg"]) for f in it.flags)
    return {"scope": "complete one-volume traversal with explicit reduced-count overrides",
            "row_b_xyz_Delta": row.tolist(),
            "overrides_active_values": {k: v[:1] if isinstance(v, list) else v for k,v in overrides.items()},
            "override_array_padding": "all sampled arrays zero-padded to 512 entries",
            "slice_order_limitation": "interpreter uses sequential positions; vendor slice_interleave=2 not modeled",
            "checks": checks, "coverage": coverage, "messages": it.out,
            "flags": flag_summary(it), "combined_DAC_peaks": peaks,
            "gradient_matrix_readiness": ready,
            "modeled_duration_seconds": it.t / 1e6}


def small_delta_limit(path):
    """Reproduce the positive-integer source b_max kernel; probe its boundary."""
    p, _ = read_ppr(path)
    g = 30000 * p["grad_var"][0] // 32767
    def bmax(small, big):
        t = (small*small + 500) // 1000
        t = t * ((big - small//3 + 50) // 100)
        t = (t + 500) // 1000
        t = t*63 // 10
        t = t*63 // 10
        k = (t + 50) // 100
        return (((g*g + 5000)//10000) * k + 5000) // 10000
    minimum = next(s for s in range(200, 10001) if bmax(s, 15000) >= 6000)
    probes = []
    for small in (minimum-1, minimum):
        it = map_events(SOURCE, path, overrides={
            "no_diff_acq": 1, "no_experiments": 1, "no_disacq": 0,
            "sm_delta": small, "acq_b": [6000], "acq_x": [1000],
            "acq_y": [0], "acq_z": [0], "acq_deltas": [15000],
            "acq_small_deltas": [0],
        }, max_shots=1, rf_latency_us=3, **NOMINAL)
        probes.append({"small_delta_us": small, "ADCs": len(it.adc), "messages": it.out})
    assert probes[0]["ADCs"] == 0 and probes[1]["ADCs"] > 0
    return {"scope": "nominal PPL limit at Delta15, b6000, current calibration and DAC ceiling",
            "grad_var0": p["grad_var"][0], "maximum_diffusion_DAC": 30000,
            "minimum_small_delta_us": minimum,
            "bmax_at_delta4": bmax(4000, 15000), "bmax_at_delta5": bmax(5000, 15000),
            "actual_PPL_boundary_probes": probes,
            "minimum_small_delta_us_by_big_Delta_us": {
                str(big): next(s for s in range(200,10001) if bmax(s,big) >= 6000)
                for big in (15000,25000,35000,45000)}}


def main():
    started = time.monotonic()
    manifest = json.loads((HERE / "manifest.json").read_text())
    report = {"scope": "all-row source preflight plus one sampled complete 7-slice volume",
              "source_sha256": sha(SOURCE), "vendor_console_acceptance": "NOT_PERFORMED",
              "image_quality_at_offsets": "NOT_MEASURED", "files": []}
    for item in manifest["protocols"]:
        result, rows, p = check_file(item)
        report["files"].append(result)
        if len(rows) == 400:
            indices = np.flatnonzero((rows[:, 0] == 6000) & (rows[:, 4] == 15000))
            row = rows[indices[np.argmax(np.abs(rows[indices, 3]))]]
            full_path = HERE / item["ppr"]
            probe_row = row
    print("Mapping complete sampled high-load volume at all seven slice positions", flush=True)
    report["sampled_volume"] = sampled_volume(full_path, probe_row)
    report["small_delta_limit"] = small_delta_limit(full_path)
    failures = [f"{r['ppr']}: {k}" for r in report["files"] for k,v in r["checks"].items() if not v]
    failures += [f"sampled volume: {k}" for k,v in report["sampled_volume"]["checks"].items() if not v]
    report["failures"] = failures
    report["status"] = "SOURCE_CHECKS_PASS_WITH_PLAYBACK_WARNINGS" if not failures else "FAIL"
    report["duration_s"] = time.monotonic() - started
    (HERE / "validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps({"status": report["status"], "failures": failures,
                      "flags": report["sampled_volume"]["flags"]["counts"],
                      "duration_s": report["duration_s"]}, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
