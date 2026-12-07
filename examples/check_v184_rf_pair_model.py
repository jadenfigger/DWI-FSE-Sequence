"""Compare the reduced native-666 RF-pair model with EventBloch.

The check covers stock RF, the model-only integer SLR seed, and the selected
quantized pair over ETL 8/32 and the two phase-reference settings. The seed is
used only for numerical comparison and is never treated as an exportable RF
asset.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from examples import design_v184_rf_pair as design  # noqa: E402
from dwfse.ppl.bloch import EventBloch, Grid, SimConfig, rf_calibration_hz_per_unit  # noqa: E402
from dwfse.ppl.ledger import adc_middle_times, build_ledger  # noqa: E402
from dwfse.ppl.run import map_events  # noqa: E402
from dwfse.vendor_seq import decode  # noqa: E402


NY = 8
Z_M = np.array([-0.43e-3, 0.0, 0.43e-3])
Y_M = ((np.arange(NY) + 0.5) / NY - 0.5) * (35e-3 / 128.0)
CASE_SETTINGS = ((8, 0), (8, 200), (32, 200))
NEIGHBOR_ETLS = (8, 32)
NEIGHBOR_PHASES = (0, 200)
NEIGHBOR_B1 = (0.8, 1.0, 1.2)
NEIGHBOR_Z_M = np.concatenate((
    np.linspace(-3.3e-3, -2.3e-3, 17),
    np.linspace(2.3e-3, 3.3e-3, 17),
))
NEIGHBOR_LOSS_LIMIT = 0.01
ERROR_LIMIT = 1e-6
DESIGN_PATH = ROOT / "docs/v184/rf_pair_design.npz"
SEED_PATH = ROOT / "docs/v184/pair_research/optimizer_seed.npz"
DEFAULT_OUTPUT = ROOT / "docs/v184/rf_pair_model_parity.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _map_train(etl: int, phcor: int):
    overrides = dict(
        nav_on=1, no_disacq=0, no_views=128 + etl, views_per_seg=etl,
        no_slices=1, fov_slice_off=[0, 0, 0], no_diff_acq=1,
        no_experiments=1, chess_on=0, p180_scale=200, phcor0=phcor,
        v183_phmode=0, v184_phase_on=0,
    )
    it = map_events(
        design.PPL, design.PPR, overrides=overrides, max_shots=2,
        stmt_cost_us=0.0, expr_costs=True, expr_scale=0.8,
    )
    ledger = build_ledger(it, shot_index=2)
    if len(ledger["rf"]) != etl + 1 or len(ledger["adc"]) != etl:
        raise AssertionError(f"ETL {etl}: mapped RF/ADC counts are inconsistent")
    return it, ledger


def _eventbloch_signal(it, ledger, stock_frame, ex, ref) -> np.ndarray:
    ledger = copy.deepcopy(ledger)
    for index, pulse in enumerate(ledger["rf"]):
        active = ex if index == 0 else ref
        stored = np.concatenate(([0], active, [0]))
        pulse["samples"] = stored
        pulse["amp"] = stored * pulse["mul"] / 2047.0
    calibration = rf_calibration_hz_per_unit(
        stock_frame.samples, stock_frame.wait_ticks / 10.0,
        float(it.vars["rfcal"].value),
    )
    simulator = EventBloch(
        ledger, Grid(Z_M, Y_M), calibration,
        SimConfig(t1_s=3.0, t2_s=0.2, grad_latency_us=60.0),
    )
    adc_times = adc_middle_times(it, ledger)
    _, states = simulator.run(ledger["rf"], {}, adc_times)
    return np.stack([states[name][0].mean(axis=0) for name, _ in adc_times])


def _eventbloch_final_mz(it, ledger, stock_frame, ex, ref, b1_scale: float) -> np.ndarray:
    ledger = copy.deepcopy(ledger)
    for index, pulse in enumerate(ledger["rf"]):
        active = ex if index == 0 else ref
        stored = np.concatenate(([0], active, [0]))
        pulse["samples"] = stored
        pulse["amp"] = stored * pulse["mul"] / 2047.0
    calibration = rf_calibration_hz_per_unit(
        stock_frame.samples, stock_frame.wait_ticks / 10.0,
        float(it.vars["rfcal"].value),
    )
    simulator = EventBloch(
        ledger, Grid(NEIGHBOR_Z_M, Y_M), calibration,
        SimConfig(b1_scale=b1_scale, t1_s=3.0, t2_s=0.2, grad_latency_us=60.0),
    )
    last_pulse = ledger["rf"][-1]
    final_time = float(last_pulse["t"][1] + 1332.0)
    snapshots, _ = simulator.run(ledger["rf"], {"final": final_time})
    return snapshots["final"][1]


def run_neighbor_checks(selected_ex: np.ndarray, selected_ref: np.ndarray) -> list[dict]:
    """Compare final neighbor-band Mz loss to stock using EventBloch directly."""
    stock_frame = decode(design.STOCK).frame("3lobe_sinc_3kHz")
    stock = stock_frame.samples[1:-1].astype(float)
    band_masks = {
        "negative_2.3_to_3.3mm": (NEIGHBOR_Z_M >= -3.3e-3) & (NEIGHBOR_Z_M <= -2.3e-3),
        "positive_2.3_to_3.3mm": (NEIGHBOR_Z_M >= 2.3e-3) & (NEIGHBOR_Z_M <= 3.3e-3),
    }
    out = []
    for etl in NEIGHBOR_ETLS:
        for phcor in NEIGHBOR_PHASES:
            it, ledger = _map_train(etl, phcor)
            for b1_scale in NEIGHBOR_B1:
                stock_mz = _eventbloch_final_mz(
                    it, ledger, stock_frame, stock, stock, b1_scale,
                ).mean(axis=0)
                candidate_mz = _eventbloch_final_mz(
                    it, ledger, stock_frame, selected_ex, selected_ref, b1_scale,
                ).mean(axis=0)
                for band_name, mask in band_masks.items():
                    stock_mean = float(stock_mz[mask].mean())
                    candidate_mean = float(candidate_mz[mask].mean())
                    stock_loss = 1.0 - stock_mean
                    candidate_loss = 1.0 - candidate_mean
                    out.append({
                        "etl": etl,
                        "phcor_deg": phcor,
                        "b1_scale": b1_scale,
                        "z_band": band_name,
                        "z_count": int(mask.sum()),
                        "stock_mean_final_mz": stock_mean,
                        "selected_mean_final_mz": candidate_mean,
                        "stock_neighbor_loss": stock_loss,
                        "selected_neighbor_loss": candidate_loss,
                        "extra_loss_vs_stock": candidate_loss - stock_loss,
                        "passes_limit": candidate_loss <= stock_loss + NEIGHBOR_LOSS_LIMIT,
                    })
    return out


def run_parity() -> dict:
    missing = [path for path in (DESIGN_PATH, SEED_PATH) if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing parity input(s): " + ", ".join(map(str, missing)))

    stock_frame = decode(design.STOCK).frame("3lobe_sinc_3kHz")
    stock = stock_frame.samples[1:-1].astype(np.int16)
    with np.load(SEED_PATH, allow_pickle=False) as seed:
        seed_ex = np.asarray(seed["excitation_samples"], dtype=np.int32)
        seed_ref = np.asarray(seed["refocusing_samples"], dtype=np.int32)
    with np.load(DESIGN_PATH, allow_pickle=False) as selected:
        required = ("excitation_samples", "refocusing_samples")
        if any(name not in selected.files for name in required):
            raise ValueError("Selected design archive is missing excitation/refocusing samples")
        selected_ex = np.asarray(selected["excitation_samples"])
        selected_ref = np.asarray(selected["refocusing_samples"])
    for label, ex, ref in (
        ("stock", stock, stock),
        ("distinct_seed_int32_model_only", seed_ex, seed_ref),
        ("selected_pair", selected_ex, selected_ref),
    ):
        if ex.shape != (666,) or ref.shape != (666,):
            raise ValueError(f"{label} samples must each contain exactly 666 values")
        if not np.issubdtype(ex.dtype, np.integer) or not np.issubdtype(ref.dtype, np.integer):
            raise ValueError(f"{label} samples must be integer arrays")
        if int(ex.astype(np.int64).sum()) != 307705 or int(ref.astype(np.int64).sum()) != 307705:
            raise ValueError(f"{label} pulses must each have signed area 307705")

    pulse_sets = (
        ("stock", stock, stock),
        ("distinct_seed_int32_model_only", seed_ex.astype(float), seed_ref.astype(float)),
        ("selected_pair", selected_ex.astype(float), selected_ref.astype(float)),
    )
    cases = []
    for etl, phcor in CASE_SETTINGS:
        it, ledger = _map_train(etl, phcor)
        model = design.source_model(
            etl, phcor, Z_M, np.ones(len(Z_M)), np.zeros(len(Z_M)), ny=NY,
        )
        for label, ex, ref in pulse_sets:
            reduced = design.evaluate(ex, ref, model)
            full = _eventbloch_signal(it, ledger, stock_frame, ex, ref)
            error = np.abs(reduced - full)
            peak = float(np.max(np.abs(full)))
            max_error = float(np.max(error))
            cases.append({
                "etl": etl,
                "phcor_deg": phcor,
                "pulse_set": label,
                "max_complex_mxy_abs_error": max_error,
                "max_eventbloch_signal_abs": peak,
                "relative_to_peak_eventbloch": max_error / peak if peak else 0.0,
                "error_by_echo_max_abs": error.max(axis=1).tolist(),
            })

    neighbor_cases = run_neighbor_checks(selected_ex.astype(float), selected_ref.astype(float))

    paths = (
        ROOT / "examples/design_v184_rf_pair.py",
        ROOT / "dwfse/ppl/bloch.py",
        ROOT / "dwfse/ppl/run.py",
        ROOT / "dwfse/ppl/ledger.py",
        design.PPL,
        design.PPR,
        design.STOCK,
        DESIGN_PATH,
        SEED_PATH,
    )
    report = {
        "status": "Native-666 reduced-model comparison against EventBloch; model-only seed is not an exportable RF asset.",
        "settings": {
            "active_samples": 666,
            "sample_dwell_us": 2.0,
            "active_duration_us": 1332.0,
            "etl_phcor_cases": [list(case) for case in CASE_SETTINGS],
            "z_m": Z_M.tolist(),
            "phase_voxel_width_m": 35e-3 / 128.0,
            "y_points": NY,
            "rfcal_source": "stock RFstd44 area-derived rfcal from the mapped PPL",
            "t1_s": 3.0,
            "t2_s": 0.2,
            "gradient_latency_us": 60.0,
            "seed_sample_dtype": str(seed_ex.dtype),
            "seed_signed_areas_dac_samples": [int(seed_ex.sum()), int(seed_ref.sum())],
            "selected_sample_dtype": str(selected_ex.dtype),
            "selected_signed_areas_dac_samples": [
                int(selected_ex.astype(np.int64).sum()),
                int(selected_ref.astype(np.int64).sum()),
            ],
        },
        "sha256": {
            str(path.relative_to(ROOT)).replace("\\", "/"): sha256(path)
            for path in paths
        },
        "max_absolute_error_limit": ERROR_LIMIT,
        "cases": cases,
        "neighbor_acceptance_criterion": "In each ±2.3..3.3 mm band, candidate mean final-Mz loss must be no more than stock loss + 0.01 absolute.",
        "neighbor_loss_limit_absolute": NEIGHBOR_LOSS_LIMIT,
        "neighbor_cases": neighbor_cases,
        "all_parity_cases_passed": all(case["max_complex_mxy_abs_error"] < ERROR_LIMIT for case in cases),
        "all_neighbor_cases_passed": all(case["passes_limit"] for case in neighbor_cases),
        "all_cases_passed": (
            all(case["max_complex_mxy_abs_error"] < ERROR_LIMIT for case in cases)
            and all(case["passes_limit"] for case in neighbor_cases)
        ),
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = run_parity()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    worst = max(case["max_complex_mxy_abs_error"] for case in report["cases"])
    print(json.dumps({
        "output": str(args.output),
        "case_count": len(report["cases"]),
        "neighbor_case_count": len(report["neighbor_cases"]),
        "all_cases_passed": report["all_cases_passed"],
        "all_neighbor_cases_passed": report["all_neighbor_cases_passed"],
        "worst_max_complex_mxy_abs_error": worst,
        "worst_extra_neighbor_loss": max(case["extra_loss_vs_stock"] for case in report["neighbor_cases"]),
        "design_sha256": report["sha256"]["docs/v184/rf_pair_design.npz"],
    }, indent=2))
    if not report["all_cases_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
