"""Map the vendor RF-shape timing choices through the v1.84 DWI-FSE source.

This is a read-only source-model audit, not a scanner/compiler qualification.
It writes docs/rf_simulations_2026-10-17/vendor_timing.json.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dwfse.ppl.events import rf_pulses  # noqa: E402
from dwfse.ppl.ledger import adc_middle_times, build_ledger  # noqa: E402
from dwfse.ppl.run import map_events  # noqa: E402
from dwfse.rf_pulses import RF_TABLE  # noqa: E402
from dwfse.vendor_seq import decode  # noqa: E402

PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
RF_LIB = ROOT / "scanner/utilities/rfstd44.seq"
OUT = ROOT / "docs/rf_simulations_2026-10-17/vendor_timing.json"
PPRS = {
    8: ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr",
    16: ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_etl16.ppr",
    32: ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_etl32.ppr",
}
SHAPES = (1, 4, 6)
# Longer vendor pulses require more echo spacing under the existing PPL timing
# checks. Keep each choice at its minimum passing integer-ms ESP, and record that
# difference so shape-profile comparisons are not mistaken for matched timing.
TIMING = {1: {"esp": 11, "te": 44}, 4: {"esp": 12, "te": 44}, 6: {"esp": 18, "te": 50}}
MAP_MODEL = {"stmt_cost_us": 0.0, "expr_costs": True, "expr_scale": 0.8}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plain(v):
    if isinstance(v, np.ndarray):
        return v.tolist()
    if isinstance(v, (np.integer, np.floating)):
        return v.item()
    return v


def frame_summary(lib, rfnum: int, stock_area_time: float, rfcal: int, p180_scale: int) -> dict:
    frame_name, ppl_duration_us, nominal_bw_hz = RF_TABLE[rfnum]
    frame = lib.frame(frame_name)
    samples = frame.samples.astype(np.int64)
    dt_us = frame.wait_ticks / 10.0
    nz = np.flatnonzero(samples)
    area_time = float(samples.sum()) * dt_us
    ratio = stock_area_time / area_time
    return {
        "rfnum": rfnum,
        "frame": frame.name,
        "ppl_metadata": {"duration_us": ppl_duration_us, "nominal_bandwidth_hz": nominal_bw_hz},
        "decoded_frame": {
            "sample_count_including_guard_records": int(samples.size),
            "dwell_ticks": int(frame.wait_ticks),
            "dwell_us": dt_us,
            "playback_duration_us": float(samples.size * dt_us),
            "signed_area_dac_samples": int(samples.sum()),
            "signed_area_dac_us": area_time,
            "peak_abs_dac": int(np.abs(samples).max()),
            "energy_dac2_samples": int(np.sum(samples * samples)),
            "leading_zero_records": int(nz[0]) if len(nz) else int(samples.size),
            "trailing_zero_records": int(samples.size - 1 - nz[-1]) if len(nz) else int(samples.size),
            "first_nonzero_sample_index": int(nz[0]) if len(nz) else None,
            "last_nonzero_sample_index": int(nz[-1]) if len(nz) else None,
        },
        "area_matching_to_rfnum1": {
            "assumption": "linear DAC multiplier; match signed integrated RF area at B1=1; inferred only, not scanner calibration",
            "area_ratio_stock_over_candidate": ratio,
            "recommended_rfcal_90_from_594": rfcal * ratio,
            "recommended_p180_multiplier_from_1188": rfcal * (p180_scale / 100.0) * ratio,
            "current_ppr_rfcal_90": rfcal,
            "current_ppr_p180_multiplier": rfcal * p180_scale / 100.0,
            "current_integrated_area_ratio_vs_stock": 1.0 / ratio,
            "area_match_integer_rfcal_90": int(round(rfcal * ratio)),
            "area_match_integer_p180_multiplier": 2 * int(round(rfcal * ratio)),
        },
    }


def map_case(etl: int, phcor0: int, rfnum: int, ppr: Path, lib) -> dict:
    timing = TIMING[rfnum]
    stock_frame = lib.frame(RF_TABLE[1][0])
    candidate_frame = lib.frame(RF_TABLE[rfnum][0])
    stock_area_time = float(stock_frame.samples.astype(np.int64).sum()) * (stock_frame.wait_ticks / 10.0)
    candidate_area_time = float(candidate_frame.samples.astype(np.int64).sum()) * (candidate_frame.wait_ticks / 10.0)
    stock_rfcal = 594
    matched_rfcal = int(round(stock_rfcal * stock_area_time / candidate_area_time))
    overrides = {
        "rfnum": rfnum,
        # Match modeled flip area to the stock RF using the decoded samples and
        # dwell; this is an inferred model calibration, not scanner calibration.
        "rfcal": matched_rfcal,
        "nav_on": 1,
        "no_diff_acq": 1,
        "no_experiments": 1,
        "no_slices": 1,
        "fov_slice_off": [0, 0, 0],
        "chess_on": 0,
        "p180_scale": 200,
        "phcor0": phcor0,
        "v183_phmode": 0,
        "v184_phase_on": 0,
        **timing,
    }
    result = {
        "etl": etl,
        "phcor0": phcor0,
        "rfnum": rfnum,
        "ppr": str(ppr.relative_to(ROOT)).replace("\\", "/"),
        "ppr_sha256": sha(ppr),
        "overrides": overrides,
        "calibration": {
            "source_ppr_rfcal_90": stock_rfcal,
            "source_ppr_p180_scale_percent": 200,
            "source_ppr_derived_90_multiplier": stock_rfcal,
            "source_ppr_derived_180_multiplier": stock_rfcal * 2,
            "mapped_area_matched_rfcal": matched_rfcal,
            "mapped_90_multiplier": matched_rfcal,
            "mapped_180_multiplier": matched_rfcal * 2,
            "area_integral_ratio_after_integer_match_vs_stock": (matched_rfcal / stock_rfcal) * (candidate_area_time / stock_area_time),
            "calibration_method": "nearest-integer rfcal matching signed RF area multiplied by dwell to rfnum1 at 594; p180_scale held at 200%; model assumption only",
        },
        "map_model": MAP_MODEL,
    }
    try:
        it = map_events(PPL, ppr, overrides=overrides, max_shots=2, **MAP_MODEL)
        led = build_ledger(it, shot_index=2)
        msgs = [s for _, s in it.out]
        ends = [e for e in it.misc_events if e[0] == "end"]
        errors = [m for m in msgs if any(x in m.lower() for x in ("error", "too short", "illegal", "must be", "v184 e"))]
        issues = {axis: values for axis, values in led["issues"].items() if values}
        rf = led["rf"]
        adcs = led["adc"]
        expected_rf = etl + 1  # excitation plus ETL refocusing pulses
        expected_frames = [RF_TABLE[rfnum][0]] * expected_rf
        pulse_meta = []
        mismatches = []
        for i, p in enumerate(rf):
            source = lib.frame(p["frame"])
            if not np.array_equal(np.asarray(p["samples"], dtype=np.int64), source.samples.astype(np.int64)):
                mismatches.append({"pulse_index": i, "frame": p["frame"], "reason": "mapped samples differ from decoded source frame"})
            active = np.asarray(p["amp"]) != 0
            sample_times = np.asarray(p["t"])[active] + p["dt"] / 2.0
            grad_s = led["G"]["S"].sample(sample_times)
            grad_hz_per_mm = np.asarray(grad_s, dtype=float) * led["H"] / 32767.0
            vv = p.get("vars", {})
            pulse_meta.append({
                "role": "excitation90" if i == 0 else "refocusing180",
                "index_in_imaging_shot": i,
                "frame": p["frame"],
                "sample_count": int(p["n"]),
                "dwell_ticks": int(p["waits"]),
                "dwell_us": float(p["dt"]),
                "playback_duration_us": float(p["duration_us"]),
                "transmitted_nonzero_sample_count": int(np.count_nonzero(active)),
                "transmitted_active_span_us": float(np.count_nonzero(active) * p["dt"]),
                "rf_multiplier": float(p["mul"]),
                "t_go_us": float(p["t_go"]),
                "t_center_us": float(p["t_center"]),
                "pulse_bwdth_hz_from_ppl": plain(vv.get("pulse_bwdth")),
                "slice_freq_long_hz_from_ppl": plain(vv.get("slice_freq_long")),
                "scale_slice_off": plain(vv.get("scale_slice_off")),
                "slice_gradient_hz_per_mm": {
                    "min_during_nonzero_rf": float(np.min(grad_hz_per_mm)),
                    "median_during_nonzero_rf": float(np.median(grad_hz_per_mm)),
                    "max_during_nonzero_rf": float(np.max(grad_hz_per_mm)),
                    "abs_median_bandwidth_over_1mm_hz": float(abs(np.median(grad_hz_per_mm))),
                },
            })
        adc_times = adc_middle_times(it, led)
        centers = [float(t) for _, t in adc_times]
        t90 = float(rf[0]["t_center"]) if rf else None
        echo_spacing = [float(b - a) for a, b in zip(centers[:-1], centers[1:])]
        end_ref = None
        if ends:
            end_ref = {"source": ends[-1][2][0], "line": int(ends[-1][2][1])}
        result.update({
            "status": "mapped" if (len(rf) == expected_rf and len(adcs) == etl and not errors and not issues and not mismatches) else "mapping_failed_or_incomplete",
            "actual_counts": {"imaging_rf": len(rf), "expected_imaging_rf": expected_rf, "adc": len(adcs), "expected_adc": etl},
            "shot_count_recorded": len([e for e in it.misc_events if e[0] == "shot"]),
            "messages": msgs,
            "gradient_issues": issues,
            "source_frame_mismatches": mismatches,
            "first_echo_and_spacing": {
                "first_excitation_center_us": t90,
                "first_adc_center_us": centers[0] if centers else None,
                "first_echo_center_from_90_center_us": centers[0] - t90 if centers and t90 is not None else None,
                "adc_center_spacings_us": echo_spacing,
                "rf90_center_to_each_adc_center_us": [x - t90 for x in centers] if t90 is not None else [],
            },
            "rf_pulses": pulse_meta,
            "early_end_location": end_ref,
            "timing_guard_check": {
                "no_reported_ppl_errors": not errors,
                "no_gradient_ledger_issues": not bool(issues),
                "expected_rf_and_adc_counts": len(rf) == expected_rf and len(adcs) == etl,
                "mapped_source_samples_match": not mismatches,
                "completed_imaging_shot": len([e for e in it.misc_events if e[0] == "shot"]) >= 2,
            },
        })
        if result["status"] != "mapped":
            result["status"] = "mapping_failed_or_incomplete"
    except Exception as exc:  # preserve explicit map failures in the report
        result.update({"status": "mapping_exception", "exception": f"{type(exc).__name__}: {exc}"})
    return result


def main() -> None:
    lib = decode(RF_LIB)
    stock = lib.frame(RF_TABLE[1][0])
    dt_stock = stock.wait_ticks / 10.0
    stock_area_time = float(stock.samples.astype(np.int64).sum()) * dt_stock
    # The global RF calibration is the 90-degree multiplier; the PPL applies
    # p180_scale=200% to obtain the 180-degree multiplier.
    rfcal, p180_scale = 594, 200
    shapes = {str(n): frame_summary(lib, n, stock_area_time, rfcal, p180_scale) for n in SHAPES}
    cases = []
    for etl, ppr in PPRS.items():
        for rfnum in SHAPES:
            for phcor0 in (0, 200):
                cases.append(map_case(etl, phcor0, rfnum, ppr, lib))
    result = {
        "status": "source-model audit; scanner qualification pending",
        "method": "Decode RFstd44 vendor samples and map actual v1.84 PPL/PPR echo trains; no sequence or data files modified.",
        "inputs": {
            "ppl": str(PPL.relative_to(ROOT)).replace("\\", "/"),
            "ppl_sha256": sha(PPL),
            "rf_library": str(RF_LIB.relative_to(ROOT)).replace("\\", "/"),
            "rf_library_sha256": sha(RF_LIB),
            "ppr_hashes": {str(etl): sha(ppr) for etl, ppr in PPRS.items()},
            "decoder": "dwfse/vendor_seq.py:decode",
            "mapper": "dwfse/ppl/run.py:map_events",
            "ledger": "dwfse/ppl/ledger.py:build_ledger",
            "rfcal_90": rfcal,
            "p180_scale_percent": p180_scale,
            "current_180_multiplier": rfcal * p180_scale / 100.0,
            "stock_area_dac_us": stock_area_time,
            "selected_slice_geometry": "single centered slice (no_slices=1, fov_slice_off=[0,0,0]); source PPR nominal gs_var=1 mm and slice offsets 2.8 mm",
            "map_model": MAP_MODEL,
        },
        "vendor_shapes": shapes,
        "mapped_cases": cases,
        "limitations": [
            "The mapper validates source-level event timing and loaded RF samples, not the scanner compiler, RF chain, or transmit calibration.",
            "The 594/1188 multipliers are PPR settings. The area-matched values are linear-DAC model estimates, not measured flip-angle calibrations.",
            "Longer pulse choices require the reported longer ESP/TE settings; echo-train signal differences at these settings would not isolate RF shape alone.",
            "The RF slice gradient is measured from the mapped source model; the 1 mm bandwidth calculation is nominal and does not assert the physical slice profile.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({sum(c['status'] == 'mapped' for c in cases)}/{len(cases)} mapped cases)")
    failed = [c for c in cases if c["status"] != "mapped"]
    for c in failed:
        print(f"FAIL ETL{c['etl']} phcor={c['phcor0']} rfnum={c['rfnum']}: {c.get('messages') or c.get('exception')}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
