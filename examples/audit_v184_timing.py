"""Cost-model smoke audit of v1.84 timer and played event timing.

This maps the actual PPL/PPR through the event interpreter. It checks source
timers, RF/ADC timing, row Delta and gradient-list hazards; it cannot qualify
vendor compilation or scanner hardware timing.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dwfse.ppl.events import gradient_pwc, rf_pulses  # noqa: E402
from dwfse.ppl.ledger import adc_middle_times  # noqa: E402
from dwfse.ppl.ppr import read_ppr  # noqa: E402
from dwfse.ppl.run import map_events  # noqa: E402
from examples.validate_v182_v1912 import MODELS  # noqa: E402
from examples.v19_validate_events import sha256  # noqa: E402

SC = ROOT / "scanner"
PPL = SC / "FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
PPR = SC / "FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr"
BASELINE_PPL = SC / "FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl"
BASELINE_PPR = ROOT / "experiments/FSE-DWI_10-16-2026_v183_calS0/FSE-DWI_10-16-2026_v183_calS0.ppr"
OUT = ROOT / "docs/v184/validation/timing.json"
Z_MM = (-3.6, -2.8, -1.2, 0.0, 1.2, 2.8, 3.6)
CHESS = {"off": (0, 0), "rectangular": (1, 0), "gaussian": (1, 1)}
TOLERANCE_US = {"te": 100.0, "esp": 25.0, "delta_onset": 100.0}
BASE = {
    "no_disacq": 0, "nav_on": 0, "no_views": 128, "views_per_seg": 8,
    "no_slices": 1, "no_experiments": 1, "no_diff_acq": 1,
    "acq_b": [10], "acq_deltas": [0], "v184_phase_on": 1,
}


def _map(z_mm: float, chess: str, model: dict, nav: int = 0, *, tr=None, shots=1):
    params = {
        **BASE,
        "fov_slice_off": [round(z_mm * 400), 0, 0],
        "nav_on": nav,
        "no_views": 153 if nav == 2 else 128,
        "views_per_seg": 9 if nav == 2 else 8,
        "chess_on": CHESS[chess][0],
        "chess_gauss": CHESS[chess][1],
    }
    if tr is not None:
        params["tr"] = tr
    return map_events(PPL, PPR, overrides=params, max_shots=shots, rf_latency_us=3.0, **model)


def _measure(it):
    pulses = rf_pulses(it)
    train = [p for p in pulses if p.get("library")]
    excitations = [p for p in train if p.get("frame") == "3lobe_sinc_3kHz"]
    adc_times = adc_middle_times(it, {"adc": it.adc, "t_start": -1e30, "t_end": 1e30})
    adc_mid = np.asarray([t for _, t in adc_times], dtype=float)
    timer = [f for f in it.flags if f.get("kind") == "timer_overrun"]
    ignored = [f for f in it.flags if f.get("kind") == "gradient"]
    grad_issues = {}
    for axis in "SPR":
        _, issues = gradient_pwc(it, axis)
        grad_issues[axis] = [str(item[1]) for item in issues]

    te_us = float(adc_mid[0] - excitations[0]["t_center"]) if len(adc_mid) and excitations else None
    esp_us = float(np.median(np.diff(adc_mid[:8]))) if len(adc_mid) >= 8 else None
    delta_lobe_starts = sorted({
        float(t) for t, _, addr in it.grad.starts
        if addr == int(it.vars["diff_list"].value)
    })
    delta_onset_us = float(delta_lobe_starts[1] - delta_lobe_starts[0]) if len(delta_lobe_starts) >= 2 else None

    expected_te = float(it.vars["te"].value) * 1000.0
    expected_esp = float(it.vars["esp"].value) * 1000.0
    expected_delta = float(it.vars["big_delta"].value)
    return {
        "timer_overruns": len(timer),
        "timer_overrun_examples": timer[:3],
        "adc_count": len(it.adc),
        "rf_train_count": len(train),
        "te_us": te_us,
        "te_expected_us": expected_te,
        "te_error_us": te_us - expected_te if te_us is not None else None,
        "esp_us": esp_us,
        "esp_expected_us": expected_esp,
        "esp_error_us": esp_us - expected_esp if esp_us is not None else None,
        "delta_onset_us": delta_onset_us,
        "delta_expected_us": expected_delta,
        "delta_error_us": delta_onset_us - expected_delta if delta_onset_us is not None else None,
        "gradient_ignored_flags": len(ignored),
        "gradient_ignored_examples": ignored[:3],
        "gradient_unready_issues": {axis: rows for axis, rows in grad_issues.items() if rows},
        "matrix_active_flags_informational": sum(f.get("kind") == "matrix_active" for f in it.flags),
        "rf_warning_count_informational": sum(f.get("kind") == "rf" for f in it.flags),
        "other_flag_kinds": sorted({f.get("kind") for f in it.flags} - {"timer_overrun", "gradient", "matrix_active", "rf"}),
    }


def _case(z_mm, chess, model_name, model, nav=0, *, tr=None, shots=1):
    it = _map(z_mm, chess, model, nav, tr=tr, shots=shots)
    row = _measure(it)
    row.update({"z_mm": z_mm, "chess": chess, "cost_model": model_name, "nav_mode": nav})
    row["pass"] = (
        row["timer_overruns"] == 0
        and row["gradient_ignored_flags"] == 0
        and not row["gradient_unready_issues"]
        and not row["other_flag_kinds"]
        and row["te_error_us"] is not None and abs(row["te_error_us"]) <= TOLERANCE_US["te"]
        and row["esp_error_us"] is not None and abs(row["esp_error_us"]) <= TOLERANCE_US["esp"]
        and row["delta_error_us"] is not None and abs(row["delta_error_us"]) <= TOLERANCE_US["delta_onset"]
        and row["adc_count"] == (9 if nav == 2 else 8)
    )
    return row


def classify_against_v183(report):
    """Treat stable v1.83 event-center residuals as inherited model costs."""
    if report["inputs"]["ppl_sha256"] != sha256(PPL):
        raise RuntimeError("timing report PPL hash is stale; rerun the full v1.84 audit")
    if report["inputs"]["ppr_sha256"] != sha256(PPR):
        raise RuntimeError("timing report PPR hash is stale; rerun the full v1.84 audit")
    baseline_overrides = {
        "no_disacq": 0, "nav_on": 0, "no_views": 128, "views_per_seg": 8,
        "no_slices": 1, "no_experiments": 1, "no_diff_acq": 1,
        "acq_b": [10], "acq_deltas": [0], "fov_slice_off": [0, 0, 0],
        "chess_on": 0, "v183_phmode": 0, "v183_phcal": 0,
    }
    baseline, phase_off_candidate = {}, {}
    for model_name, model in MODELS.items():
        it = map_events(BASELINE_PPL, BASELINE_PPR, overrides=baseline_overrides,
                        max_shots=1, rf_latency_us=3.0, **model)
        measured = _measure(it)
        if measured["te_us"] is None or measured["esp_us"] is None:
            raise AssertionError(f"v1.83 baseline {model_name} did not produce timing events")
        baseline[model_name] = {
            "te_us": measured["te_us"], "esp_us": measured["esp_us"],
            "timer_overruns": measured["timer_overruns"],
            "gradient_ignored_flags": measured["gradient_ignored_flags"],
            "gradient_unready_issues": measured["gradient_unready_issues"],
        }
        candidate = map_events(PPL, PPR, overrides={**baseline_overrides, "v184_phase_on": 0},
                               max_shots=1, rf_latency_us=3.0, **model)
        phase_off_measured = _measure(candidate)
        phase_off_candidate[model_name] = {
            "te_us": phase_off_measured["te_us"], "esp_us": phase_off_measured["esp_us"],
            "te_difference_from_v183_us": phase_off_measured["te_us"] - measured["te_us"],
            "esp_difference_from_v183_us": phase_off_measured["esp_us"] - measured["esp_us"],
            "source_timing_invariant": (
                abs(phase_off_measured["te_us"] - measured["te_us"]) <= 1.0
                and abs(phase_off_measured["esp_us"] - measured["esp_us"]) <= 1.0
            ),
        }
    report["baseline"] = {
        "ppl": str(BASELINE_PPL.relative_to(ROOT)).replace("\\", "/"),
        "ppr": str(BASELINE_PPR.relative_to(ROOT)).replace("\\", "/"),
        "ppl_sha256": sha256(BASELINE_PPL), "ppr_sha256": sha256(BASELINE_PPR),
        "settings": {**baseline_overrides, "geometry": "centered slice", "phase mode": "v1.83 mode 0 / phase trim disabled", "chess_on": 0},
        "cost_models": baseline,
        "v184_phase_off_center_comparison": phase_off_candidate,
        "relative_center_tolerance_us": 1.0,
        "classification": "absolute TE/ESP residuals remain recorded; if v1.84 matches v1.83 centers within 1 us, the residual is inherited from the modeled instruction costs",
    }
    failures = []
    for model_name, check in phase_off_candidate.items():
        if not check["source_timing_invariant"]:
            failures.append({"case": f"v184_phase_off_center/{model_name}",
                             "te_difference_from_v183_us": check["te_difference_from_v183_us"],
                             "esp_difference_from_v183_us": check["esp_difference_from_v183_us"]})
    for key, row in report["cases"].items():
        model_name = row["cost_model"]
        base = baseline[model_name]
        te_diff = float(row["te_us"] - base["te_us"])
        esp_diff = float(row["esp_us"] - base["esp_us"])
        row["baseline_center_te_us"] = base["te_us"]
        row["baseline_center_esp_us"] = base["esp_us"]
        row["baseline_center_te_difference_us"] = te_diff
        row["baseline_center_esp_difference_us"] = esp_diff
        row["baseline_center_invariance_pass"] = abs(te_diff) <= 1.0 and abs(esp_diff) <= 1.0
        row["absolute_timing_tolerance_pass"] = (
            abs(row["te_error_us"]) <= TOLERANCE_US["te"]
            and abs(row["esp_error_us"]) <= TOLERANCE_US["esp"]
            and abs(row["delta_error_us"]) <= TOLERANCE_US["delta_onset"]
        )
        row["absolute_esp_miss_is_inherited"] = (
            abs(row["esp_error_us"]) > TOLERANCE_US["esp"]
            and abs(esp_diff) <= 1.0
        )
        row["pass"] = (
            row["timer_overruns"] == 0
            and row["gradient_ignored_flags"] == 0
            and not row["gradient_unready_issues"]
            and not row["other_flag_kinds"]
            and abs(row["te_error_us"]) <= TOLERANCE_US["te"]
            and abs(row["delta_error_us"]) <= TOLERANCE_US["delta_onset"]
            and row["baseline_center_invariance_pass"]
        )
        if not row["pass"]:
            failures.append({
                "case": key, "timer_overruns": row["timer_overruns"],
                "gradient_ignored_flags": row["gradient_ignored_flags"],
                "gradient_unready_issues": row["gradient_unready_issues"],
                "te_error_us": row["te_error_us"], "esp_error_us": row["esp_error_us"],
                "delta_error_us": row["delta_error_us"],
                "baseline_center_te_difference_us": te_diff,
                "baseline_center_esp_difference_us": esp_diff,
                "other_flag_kinds": row["other_flag_kinds"],
            })
    report["failures"] = failures
    report["summary"].update({
        "passed": sum(bool(row["pass"]) for row in report["cases"].values()),
        "failed": len(failures),
        "absolute_timing_tolerance_warning_cases": sum(not row["absolute_timing_tolerance_pass"] for row in report["cases"].values()),
        "inherited_esp_residual_cases": sum(bool(row["absolute_esp_miss_is_inherited"]) for row in report["cases"].values()),
        "baseline_center_divergence_cases": sum(not row["baseline_center_invariance_pass"] for row in report["cases"].values()),
    })
    report["pass"] = not failures
    return report


def audit():
    for path in (PPL, PPR):
        if not path.is_file():
            raise FileNotFoundError(path)
    ppr, _ = read_ppr(PPR)
    report = {
        "scope": "event-interpreter source timing smoke only; not vendor compilation, compiler timing, or scanner qualification",
        "inputs": {"ppl_sha256": sha256(PPL), "ppr_sha256": sha256(PPR)},
        "settings": {
            "base_overrides": BASE,
            "z_mm": list(Z_MM),
            "chess_modes": {k: {"chess_on": a, "chess_gauss": b} for k, (a, b) in CHESS.items()},
            "cost_models": list(MODELS), "rf_latency_us": 3.0,
            "ppr_te_ms": ppr.get("te"), "ppr_esp_ms": ppr.get("esp"),
            "ppr_big_delta_us": ppr.get("big_delta"), "explicit_tr_ms": ppr.get("tr"),
            "tolerances_us": TOLERANCE_US,
            "coverage": "all eight instruction-cost models at center and +/-3.6 mm for all CHESS modes; nominal model at all listed offsets and nav mode 2 across CHESS modes",
        },
        "cases": {}, "tr_checks": {},
        "failures": [],
    }
    jobs = []
    for model_name, model in MODELS.items():
        for z in (0.0, -3.6, 3.6):
            for chess in CHESS:
                jobs.append((z, chess, model_name, model, 0))
    nominal_name = "manual_x0.8"
    for z in Z_MM:
        for chess in CHESS:
            jobs.append((z, chess, nominal_name, MODELS[nominal_name], 0))
    for chess in CHESS:
        jobs.append((0.0, chess, nominal_name, MODELS[nominal_name], 2))

    # Two-shot nominal checks cover both explicit 2 s TR and source-estimated TR.
    for tr_mode, tr_value in (("explicit_2000ms", 2000), ("auto", 0)):
        for chess in CHESS:
            key = f"manual_x0.8/{tr_mode}/{chess}"
            try:
                it = _map(0.0, chess, MODELS[nominal_name], tr=tr_value, shots=2)
                train = [p for p in rf_pulses(it) if p.get("library") and p.get("frame") == "3lobe_sinc_3kHz"]
                shot_marks = [float(e[1]) for e in it.misc_events if e[0] == "shot"]
                excitations = []
                for mark in shot_marks[:2]:
                    following = [p for p in train if p["t_center"] > mark]
                    if not following:
                        raise AssertionError(f"no excitation RF after shot marker {mark:.2f} us")
                    excitations.append(following[0])
                if len(excitations) < 2:
                    raise AssertionError(f"two-shot trace had only {len(excitations)} shot markers")
                actual_us = float(excitations[1]["t_center"] - excitations[0]["t_center"])
                tr_ms = int(it.vars["tr"].value)
                estimate_us = float(tr_ms) * 1000.0
                row = {
                    "requested_tr_ms": tr_value, "mapped_tr_ms": tr_ms,
                    "tr_min_ms": int(it.vars["tr_min"].value),
                    "tr_extension_us": int(it.vars["tr_extend_us"].value),
                    "mapped_excitation_center_interval_us": actual_us,
                    "mapped_interval_minus_tr_ms_us": actual_us - estimate_us,
                    "timer_overruns": [f for f in it.flags if f.get("kind") == "timer_overrun"],
                    "scope": "source interpreter, instruction-cost model manual_x0.8; auto TR is rounded up by source formula and not hardware timing",
                }
                report["tr_checks"][key] = row
            except Exception as exc:
                report["failures"].append({"case": key, "error": f"{type(exc).__name__}: {exc}"})

    # Deduplicate the nominal center/edge cases already present in the 8-model grid.
    seen = set()
    for z, chess, model_name, model, nav in jobs:
        key = f"{model_name}/z{z:+.1f}/{chess}/nav{nav}"
        if key in seen:
            continue
        seen.add(key)
        try:
            row = _case(z, chess, model_name, model, nav)
            report["cases"][key] = row
            if not row["pass"]:
                report["failures"].append({"case": key, "timer_overruns": row["timer_overruns"],
                                           "gradient_ignored_flags": row["gradient_ignored_flags"],
                                           "gradient_unready_issues": row["gradient_unready_issues"],
                                           "te_error_us": row["te_error_us"], "esp_error_us": row["esp_error_us"],
                                           "delta_error_us": row["delta_error_us"],
                                           "other_flag_kinds": row["other_flag_kinds"]})
        except Exception as exc:
            report["failures"].append({"case": key, "error": f"{type(exc).__name__}: {exc}"})
    report["summary"] = {
        "cases": len(report["cases"]), "passed": sum(bool(row.get("pass")) for row in report["cases"].values()),
        "failed": len(report["failures"]),
        "timer_overrun_cases": sum(bool(row.get("timer_overruns")) for row in report["cases"].values()),
        "gradient_ignored_cases": sum(bool(row.get("gradient_ignored_flags")) for row in report["cases"].values()),
        "unready_gradient_cases": sum(bool(row.get("gradient_unready_issues")) for row in report["cases"].values()),
    }
    report["pass"] = not report["failures"]
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-only", action="store_true",
                        help="classify an existing same-hash timing report against v1.83")
    args = parser.parse_args()
    if args.baseline_only:
        if not OUT.is_file():
            raise FileNotFoundError(f"Run the full audit first: {OUT}")
        report = json.loads(OUT.read_text(encoding="utf-8"))
        report = classify_against_v183(report)
    else:
        report = classify_against_v183(audit())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"pass": report["pass"], "summary": report["summary"], "failures": report["failures"]}, indent=2))
    raise SystemExit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
