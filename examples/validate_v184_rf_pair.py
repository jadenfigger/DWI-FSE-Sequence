"""Validate the separate v1.84 AM 90/180 pair through mapped FSE trains.

This is a source-level EventBloch comparison, not scanner qualification. It
retains the mapped phase-encode gradients and eight points across one voxel.
Run ``python examples/validate_v184_rf_pair.py`` after building the RF pair.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dwfse.ppl.bloch import EventBloch, Grid, SimConfig, rf_calibration_hz_per_unit  # noqa: E402
from dwfse.ppl.ledger import adc_middle_times, build_ledger  # noqa: E402
from dwfse.ppl.run import map_events  # noqa: E402
from dwfse.vendor_seq import decode  # noqa: E402
from examples import validate_v181_v1911 as prior_validation  # noqa: E402
from examples import v19_validate_events as prior_events  # noqa: E402

STOCK_PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
PAIR_PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl"
PPR = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppr"
STOCK_RF = ROOT / "scanner/utilities/rfstd44.seq"
EXC_RF = ROOT / "scanner/rf/v184_exc90.seq"
REF_RF = ROOT / "scanner/rf/v184_ref180.seq"

ETLS = (8, 16, 32)
B1_SCALES = (0.8, 0.9, 1.0, 1.1, 1.2)
CONDITIONS = tuple((b1, 0.0, "B1_grid") for b1 in B1_SCALES) + tuple(
    (1.0, df, "B0_sensitivity") for df in (-200.0, -100.0, 100.0, 200.0)
)
PHASE_MODES = {"CPMG_reference": 0, "nonCPMG_reference": 200}
NOMINAL_MODEL = {"stmt_cost_us": 0.0, "expr_costs": True, "expr_scale": 0.8}

# The 161-point slice grid resolves the profile well enough for the train
# comparison without making the 32-echo case needlessly expensive. Eight y
# points span the actual 35/128-mm phase-encode voxel used by the protocol.
Z_M = np.linspace(-2.5e-3, 2.5e-3, 161)
VOXEL_Y_M = 35e-3 / 128.0
Y_M = ((np.arange(8) + 0.5) / 8.0 - 0.5) * VOXEL_Y_M
INSIDE_SLICE = np.abs(Z_M) <= 0.5e-3


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mapping_overrides(etl: int, phcor0: int, phase_fix: bool = False) -> dict:
    """Build a one-slice, navigator-enabled full-ETL protocol override.

    `gp_on` is intentionally left at the PPR value: the full phase-encode
    gradient is part of the physical train and is averaged over Y_M.
    """
    if etl not in ETLS:
        raise ValueError(f"ETL must be one of {ETLS}")
    if phcor0 not in (0, 200):
        raise ValueError("phase reference must be 0 (CPMG) or 200 (non-CPMG)")
    return {
        "nav_on": 1,
        "no_disacq": 0,
        "no_views": 128 + etl,
        "views_per_seg": etl,
        "no_slices": 1,
        "fov_slice_off": [0, 0, 0],
        "no_diff_acq": 1,
        "no_experiments": 1,
        "chess_on": 0,
        "p180_scale": 200,
        "phcor0": phcor0,
        "v183_phmode": 0,
        "v184_phase_on": int(phase_fix),
    }


def map_train(ppl: Path, etl: int, phcor0: int, phase_fix: bool = False,
              model: dict | None = None):
    overrides = mapping_overrides(etl, phcor0, phase_fix)
    it = map_events(ppl, PPR, overrides=overrides, max_shots=2,
                    rf_latency_us=3.0, **(model or NOMINAL_MODEL))
    # Shot 1 is the navigator, shot 2 the first imaging train.
    led = build_ledger(it, shot_index=2)
    if len(led["adc"]) != etl or len(led["rf"]) != etl + 1:
        raise AssertionError(
            f"ETL {etl}: expected {etl} ADCs/{etl+1} RFs, "
            f"got {len(led['adc'])}/{len(led['rf'])}"
        )
    if int(it.vars["current_slice"].value) != 1 or int(it.vars["slice_freq_long"].value) != 0:
        raise AssertionError("Requested centered single-slice geometry was not mapped")
    if not np.all(np.asarray(it.vars["acq_b"].value)[:1] == 10):
        raise AssertionError("First selected acquisition is not the low-b control row")
    for axis, issues in led["issues"].items():
        if issues:
            raise AssertionError(f"Gradient {axis} mapper issues: {issues[:2]}")
    if not np.any(np.abs(led["G"]["P"].v) > 0):
        raise AssertionError("Actual phase-encode gradient was unexpectedly absent")
    return it, led


def check_rf_pair_events(stock_led: dict, pair_led: dict, etl: int, *, phase_fix: bool) -> None:
    """Require RF-only replacement after normalizing each shot's start time."""
    stock_start, pair_start = stock_led["t_start"], pair_led["t_start"]
    stock_end, pair_end = stock_led["t_end"], pair_led["t_end"]
    for axis in ("S", "P", "R"):
        a, b = stock_led["G"][axis], pair_led["G"][axis]
        a_t, a_v = _relative_waveform(a, stock_start, stock_end)
        b_t, b_v = _relative_waveform(b, pair_start, pair_end)
        if not (np.allclose(a_t, b_t, rtol=0, atol=1e-6) and
                np.allclose(a_v, b_v, rtol=0, atol=1e-9)):
            raise AssertionError(f"RF pair changed mapped {axis}-gradient events")
    old = stock_led["rf"]
    new = pair_led["rf"]
    if len(old) != etl + 1 or len(new) != etl + 1:
        raise AssertionError("RF train length changed")
    if [p["frame"] for p in new] != ["v184_exc90"] + ["v184_ref180"] * etl:
        raise AssertionError("Candidate train did not use the separate 90/180 frames")
    for idx, (a, b) in enumerate(zip(old, new)):
        if (abs((a["t_go"] - stock_start) - (b["t_go"] - pair_start)) > 1e-6 or
                a["dt"] != b["dt"] or a["mul"] != b["mul"]):
            raise AssertionError(f"RF pair changed event timing or scale at pulse {idx}")
        if not phase_fix and a["phase_deg"] != b["phase_deg"]:
            raise AssertionError(f"RF-only candidate changed pulse phase at pulse {idx}")
    if len(stock_led["adc"]) != len(pair_led["adc"]):
        raise AssertionError("RF pair changed ADC event count")
    for idx, (a, b) in enumerate(zip(stock_led["adc"], pair_led["adc"])):
        if (abs((a["t_init"] - stock_start) - (b["t_init"] - pair_start)) > 1e-6 or
                a["sample_period_ticks"] != b["sample_period_ticks"] or
                a["rx_phase_deg"] != b["rx_phase_deg"]):
            raise AssertionError(f"RF pair changed shot-relative ADC timing/phase at echo {idx+1}")


def _relative_waveform(wave, start: float, end: float) -> tuple[np.ndarray, np.ndarray]:
    cuts = np.unique(np.r_[start, wave.t[(wave.t > start) & (wave.t < end)], end])
    vals = np.asarray([wave.value_at((a+b)/2) for a, b in zip(cuts[:-1], cuts[1:])])
    return cuts - start, vals


def check_phase_fix_effect(off_led: dict, on_led: dict) -> None:
    """Ensure phase compensation changes only first-refocus phase, not timing."""
    off, on = off_led["rf"], on_led["rf"]
    if len(off) != len(on) or len(off) < 2:
        raise AssertionError("Cannot compare phase-fix trains with different lengths")
    for idx, (a, b) in enumerate(zip(off, on)):
        if (abs(a["t_go"] - b["t_go"]) > 1e-6 or
                a["dt"] != b["dt"] or a["mul"] != b["mul"] or a["frame"] != b["frame"]):
            raise AssertionError(f"Phase correction changed RF event structure at pulse {idx}")
        if idx != 1 and a["phase_deg"] != b["phase_deg"]:
            raise AssertionError(f"Phase correction changed non-first-refocus phase at pulse {idx}")
    if off[1]["phase_deg"] == on[1]["phase_deg"]:
        raise AssertionError("Phase correction was enabled but first-refocus phase did not change")
    if len(off_led["adc"]) != len(on_led["adc"]):
        raise AssertionError("Phase correction changed ADC event count")
    for idx, (a, b) in enumerate(zip(off_led["adc"], on_led["adc"])):
        if (abs(a["t_init"] - b["t_init"]) > 1e-6 or
                a["sample_period_ticks"] != b["sample_period_ticks"] or
                a["rx_phase_deg"] != b["rx_phase_deg"]):
            raise AssertionError(f"Phase correction changed absolute ADC timing/phase at echo {idx+1}")
    start = off[0]["t_go"]
    end = max(off_led["adc"][-1]["t_complete"], on_led["adc"][-1]["t_complete"])
    for axis in ("S", "P", "R"):
        a_t, a_v = _relative_waveform(off_led["G"][axis], start, end)
        b_t, b_v = _relative_waveform(on_led["G"][axis], start, end)
        if not (np.allclose(a_t, b_t, rtol=0, atol=1e-6) and
                np.allclose(a_v, b_v, rtol=0, atol=1e-9)):
            raise AssertionError(f"Phase correction changed {axis}-gradient timing/area in the RF train")


def _signal_for_echo(adc_state, rx_phase_deg: float) -> dict:
    m = adc_state[0]
    demodulated = m * np.exp(-1j * np.deg2rad(rx_phase_deg))
    inside = demodulated[:, INSIDE_SLICE]
    raw_inside = m[:, INSIDE_SLICE]
    mean_abs = float(np.mean(np.abs(inside)))
    return {
        "raw_complex_voxel_mean": [float(np.mean(raw_inside).real), float(np.mean(raw_inside).imag)],
        "receiver_demodulated_complex_voxel_mean": [float(np.mean(inside).real), float(np.mean(inside).imag)],
        "receiver_demodulated_coherent_abs": float(abs(np.mean(inside))),
        "receiver_demodulated_mean_abs": mean_abs,
        "receiver_demodulated_coherence": float(abs(np.mean(inside)) / mean_abs) if mean_abs > 1e-12 else 0.0,
    }


def simulate(it, led, cal_hz_per_unit: float, b1: float, df_hz: float) -> list[dict]:
    adc_times = adc_middle_times(it, led)
    sim = EventBloch(
        led, Grid(Z_M, Y_M), cal_hz_per_unit,
        SimConfig(b1_scale=b1, df_hz=df_hz, t1_s=3.0, t2_s=0.2,
                  grad_latency_us=60.0),
    )
    _, adc_states = sim.run(led["rf"], {}, adc_times)
    out = []
    for (name, _), a in zip(adc_times, led["adc"]):
        out.append({
            "echo": len(out) + 1,
            "rx_phase_deg": float(a.get("rx_phase_deg", 0.0)),
            **_signal_for_echo(adc_states[name], float(a.get("rx_phase_deg", 0.0))),
        })
    return out


def _paired_metrics(stock: list[dict], pair: list[dict]) -> dict:
    def values(rows, key):
        return np.asarray([r[key] for r in rows], dtype=float)
    s = values(stock, "receiver_demodulated_coherent_abs")
    p = values(pair, "receiver_demodulated_coherent_abs")
    ratio = np.divide(p, s, out=np.full_like(p, np.nan), where=s > 1e-12)
    return {
        "stock_coherent_abs": s.tolist(),
        "pair_coherent_abs": p.tolist(),
        "pair_to_stock_ratio": ratio.tolist(),
        "pair_to_stock_mean_ratio": float(np.nanmean(ratio)),
        "pair_to_stock_late_echo_ratio": float(np.nanmean(ratio[max(0, len(ratio)-3):])),
    }


def timing_model_audit() -> dict:
    """Map both sources under all established interpreter-cost assumptions."""
    results = {}
    for etl in ETLS:
        results[str(etl)] = {}
        for name, model in prior_events.COST_MODELS.items():
            old_it, old_led = map_train(STOCK_PPL, etl, 200, False, model)
            new_it, new_led = map_train(PAIR_PPL, etl, 200, False, model)
            drift_error = None
            try:
                check_rf_pair_events(old_led, new_led, etl, phase_fix=False)
            except AssertionError as exc:
                drift_error = str(exc)
            old_hazards = prior_validation.hazards(old_it, old_led["issues"])
            new_hazards = prior_validation.hazards(new_it, new_led["issues"])
            results[str(etl)][name] = {
                "stock": {
                    "shot_duration_us": old_led["t_end"] - old_led["t_start"],
                    "hazards": old_hazards,
                },
                "pair": {
                    "shot_duration_us": new_led["t_end"] - new_led["t_start"],
                    "hazards": new_hazards,
                },
                "relative_event_drift": drift_error,
            }
    return results


def timing_report() -> dict:
    inputs = (STOCK_PPL, PAIR_PPL, PPR, STOCK_RF, EXC_RF, REF_RF)
    cases = timing_model_audit()
    failures = []
    for etl, models in cases.items():
        for model, row in models.items():
            for source in ("stock", "pair"):
                h = row[source]["hazards"]
                if h["timer_overruns"] or h["ignored_lists"] or h["premature_matrix_use"]:
                    failures.append({"etl": int(etl), "model": model, "source": source,
                                     "timer_overruns": len(h["timer_overruns"]),
                                     "ignored_lists": len(h["ignored_lists"]),
                                     "premature_matrix_use": len(h["premature_matrix_use"])})
            if row["relative_event_drift"]:
                failures.append({"etl": int(etl), "model": model,
                                 "relative_event_drift": row["relative_event_drift"]})
    return {
        "scope": "24 source-mapped stock/pair timing checks; not vendor compiler or scanner timing.",
        "input_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): sha256(p) for p in inputs},
        "configuration": {
            "etl_values": list(ETLS), "no_views": "128 + ETL", "views_per_seg": "ETL",
            "nav_on": 1, "no_disacq": 0, "rf_latency_us": 3.0,
            "phase_encode": "PPR phase encoding retained",
            "phase_reference": "non-CPMG phcor0=200", "v184_phase_on": 0,
            "cost_models": list(prior_events.COST_MODELS),
            "comparison": "all RF, ADC, and S/P/R gradient timing is compared after each imaging shot start is subtracted; waveform amplitudes and event count remain exact; source raw matrix_active notices are informational unless matrix use precedes ready.",
        },
        "cases": cases,
        "summary": {
            "case_count": sum(len(models) for models in cases.values()),
            "failed_hazard_or_relative_drift_cases": failures,
            "passed": not failures,
            "absolute_clock_offset_note": "Pair PPL has an 8us global setup-time offset versus stock; shot-relative RF/ADC/gradient events match.",
        },
    }


def run() -> dict:
    inputs = (STOCK_PPL, PAIR_PPL, PPR, STOCK_RF, EXC_RF, REF_RF)
    missing = [p for p in inputs if not p.is_file()]
    if missing:
        raise FileNotFoundError("RF-pair validator inputs missing: " + ", ".join(str(p) for p in missing))

    stock_library = decode(STOCK_RF)
    stock_frame = stock_library.frame("3lobe_sinc_3kHz")
    # Both research frames use the stock calibration convention, but independent
    # samples. Decode them up front so malformed/missing frames fail clearly.
    decode(EXC_RF).frame("v184_exc90")
    decode(REF_RF).frame("v184_ref180")

    # The shared stock 90-degree pulse calibration maps the two shapes to the
    # same nominal RF scale; this remains inferred until measured on scanner.
    rfcal = float(map_events(STOCK_PPL, PPR, max_shots=1, **NOMINAL_MODEL).vars["rfcal"].value)
    cal = rf_calibration_hz_per_unit(stock_frame.samples, stock_frame.wait_ticks / 10.0, rfcal)
    report = {
        "scope": "Mapped finite RF trains with actual phase encoding and EventBloch; not scanner qualification.",
        "input_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): sha256(p) for p in inputs},
        "settings": {
            "etl_values": list(ETLS), "raw_no_views": "128 + ETL", "views_per_segment": "ETL",
            "navigator": 1, "shots": "navigator shot then first imaging shot", "phase_encode": "actual PPL/PPR phase encoding retained",
            "within_voxel_y_points": 8, "voxel_width_mm": VOXEL_Y_M * 1e3,
            "z_points": len(Z_M), "z_range_mm": [float(Z_M[0]*1e3), float(Z_M[-1]*1e3)],
            "rf_latency_us": 3.0, "gradient_latency_us": 60.0,
            "mapper_cost_model": NOMINAL_MODEL, "b1_scales": list(B1_SCALES),
            "b0_sensitivity_hz": [-200, -100, 0, 100, 200],
            "phase_reference_modes": PHASE_MODES,
            "relaxation_s": {"T1": 3.0, "T2": 0.2, "note": "generic water assumptions"},
            "rf_calibration": "inferred from stock RFstd44 90-degree area and shared PPR rfcal; scanner measured calibration required",
        },
        "conditions": {},
        "phase_fix_check": {},
        "timing_model_audit": timing_model_audit(),
        "limitations": [
            "Bloch RF amplitude calibration is inferred from stock pulse area, not measured transmit B1.",
            "T1/T2 are generic assumptions, not measured sample constants.",
            "Single slice only; no inter-slice RF spillover, scanner RF-chain, receive chain, diffusion phase dispersion, or SAR model.",
            "The navigator train is mapped but only the first imaging train is propagated from equilibrium.",
            "B0 offsets are uniform across the simulated voxel; no measured B0 or B1 maps are applied.",
        ],
    }

    mapped = {}
    for etl in ETLS:
        for phase_name, phcor0 in PHASE_MODES.items():
            stock_it, stock_led = map_train(STOCK_PPL, etl, phcor0, False)
            pair_it, pair_led = map_train(PAIR_PPL, etl, phcor0, False)
            check_rf_pair_events(stock_led, pair_led, etl, phase_fix=False)
            mapped[(etl, phase_name, False)] = (stock_it, stock_led, pair_it, pair_led)

    for etl in ETLS:
        report["conditions"][str(etl)] = {}
        for phase_name, _ in PHASE_MODES.items():
            stock_it, stock_led, pair_it, pair_led = mapped[(etl, phase_name, False)]
            phase_results = {}
            for b1, df_hz, partition in CONDITIONS:
                key = f"b1_{b1:.1f}_df_{df_hz:+.0f}"
                stock_sig = simulate(stock_it, stock_led, cal, b1, df_hz)
                pair_sig = simulate(pair_it, pair_led, cal, b1, df_hz)
                phase_results[key] = {
                    "b1_scale": b1, "df_hz": df_hz, "partition": partition,
                    "stock": stock_sig, "pair": pair_sig,
                    "paired": _paired_metrics(stock_sig, pair_sig),
                }
            report["conditions"][str(etl)][phase_name] = phase_results

        # Isolate the v1.84 first-refocus phase correction effect at nominal B1/B0
        # in both phase schedules. RF shape and gradients otherwise stay fixed.
        for phase_name, phcor0 in PHASE_MODES.items():
            off_it, off_led = map_train(PAIR_PPL, etl, phcor0, False)
            on_it, on_led = map_train(PAIR_PPL, etl, phcor0, True)
            check_phase_fix_effect(off_led, on_led)
            off_sig = simulate(off_it, off_led, cal, 1.0, 0.0)
            on_sig = simulate(on_it, on_led, cal, 1.0, 0.0)
            report["phase_fix_check"][f"etl_{etl}_{phase_name}"] = {
                "shot_label_shift_us": on_led["t_start"] - off_led["t_start"],
                "absolute_first_rf_shift_us": on_led["rf"][0]["t_go"] - off_led["rf"][0]["t_go"],
                "v184_phase_on_0": off_sig,
                "v184_phase_on_1": on_sig,
                "on_off_coherent_abs_ratio": [
                    (b["receiver_demodulated_coherent_abs"] /
                     a["receiver_demodulated_coherent_abs"])
                    if a["receiver_demodulated_coherent_abs"] > 1e-12 else None
                    for a, b in zip(off_sig, on_sig)
                ],
            }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-out", type=Path, help="optional path for the full JSON result")
    parser.add_argument("--timing-only", action="store_true", help="run the 24-case mapper timing matrix, skipping Bloch")
    args = parser.parse_args()
    if args.timing_only:
        report = timing_report()
        out_path = args.json_out or ROOT / "docs/v184/validation/rf_pair_timing.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report["summary"], indent=2))
        print(f"Wrote {out_path}")
        return
    report = run()
    if args.json_out:
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {args.json_out}")
    summary = {}
    for etl, modes in report["conditions"].items():
        summary[etl] = {}
        for mode, cases in modes.items():
            summary[etl][mode] = {
                name: cases[name]["paired"]["pair_to_stock_late_echo_ratio"]
                for name in ("b1_0.8_df_+0", "b1_1.0_df_+0", "b1_1.2_df_+0")
            }
    print(json.dumps({"summary_late_echo_ratios": summary,
                      "phase_fix_cases": list(report["phase_fix_check"])}, indent=2))


if __name__ == "__main__":
    main()
