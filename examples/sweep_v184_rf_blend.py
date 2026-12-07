"""In-memory area-matched stock/candidate RF blend sweep through v1.84 train.

This does not modify RF design, PPL, or scanner library files. Run:
    python examples/sweep_v184_rf_blend.py
"""
from __future__ import annotations

import copy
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
from examples import validate_v184_rf_train as train  # noqa: E402

LAMBDAS = (0.0, 0.05, 0.1, 0.2, 0.35, 0.5)
B1S = (0.8, 1.0, 1.2)
PHASES = {"CPMG_phcor0_0": 0, "nonCPMG_phcor0_200": 200}
HOLDOUTS = ((0.9, 0.0), (1.1, 0.0), (1.0, -100.0), (1.0, 100.0),
            (1.0, -200.0), (1.0, 200.0))
OUT = ROOT / "docs/v184/rf_blend_sweep.json"
DESIGN_NPZ = ROOT / "docs/v184/rf_design.npz"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def blend_samples(stock_active: np.ndarray, candidate_active: np.ndarray, lam: float) -> np.ndarray:
    """Symmetrize, blend, area-match to stock, then quantize as signed DAC."""
    stock_symmetric = (np.asarray(stock_active, dtype=float) + np.asarray(stock_active[::-1], dtype=float)) / 2.0
    candidate_symmetric = (np.asarray(candidate_active, dtype=float) + np.asarray(candidate_active[::-1], dtype=float)) / 2.0
    stock_area = float(stock_symmetric.sum())
    mixed = (1.0 - lam) * stock_symmetric + lam * candidate_symmetric
    area = float(mixed.sum())
    if abs(area) < 1e-9:
        raise ValueError(f"Blend λ={lam} has zero signed area")
    quantized = np.rint(mixed * (stock_area / area)).astype(np.int16)
    if np.any(quantized < -2047) or np.any(quantized > 2047):
        raise ValueError(f"Blend λ={lam} exceeds signed RF DAC range")
    if not np.array_equal(quantized, quantized[::-1]):
        raise AssertionError("Quantized blend is not palindromic")
    return quantized


def make_in_memory_ledger(base_led: dict, samples: np.ndarray) -> dict:
    """Copy the mapped candidate train and replace only gated RF amplitudes."""
    led = dict(base_led)
    led["rf"] = copy.deepcopy(base_led["rf"])
    full = np.r_[0, samples, 0].astype(np.int16)
    for pulse in led["rf"]:
        if pulse["frame"] != "3lobe_sinc_3kHz":
            continue
        if len(pulse["samples"]) != len(full) or pulse["gated_samples"] != len(full):
            raise AssertionError("Expected the full 668-record frame to be RF-gated")
        pulse["samples"] = full.copy()
        pulse["amp"] = full.astype(float) * float(pulse["mul"]) / 2047.0
    return led


def run_signal(it, led, stock_frame, b1, df=0.0):
    cal = rf_calibration_hz_per_unit(stock_frame.samples, stock_frame.wait_ticks / 10.0,
                                     float(it.vars["rfcal"].value))
    cfg = SimConfig(b1_scale=b1, df_hz=df, t1_s=3.0, t2_s=0.2, grad_latency_us=60.0)
    sim = EventBloch(led, Grid(train.Z_M, train.Y_M), cal, cfg)
    times = adc_middle_times(it, led)
    _, adc = sim.run(led["rf"], {}, times)
    value = train.signal_metrics(adc, times)["echo_inside_slice_complex_voxel_mean"]
    return np.asarray(value, dtype=float)


def build() -> dict:
    needed = (train.STOCK_PPL, train.NEW_PPL, train.PPR, train.STOCK_RF, train.NEW_RF, DESIGN_NPZ)
    missing = [str(p.relative_to(ROOT)) for p in needed if not p.is_file()]
    if missing:
        raise FileNotFoundError("Missing train comparison input(s): " + ", ".join(missing))
    stock_frame = decode(train.STOCK_RF).frame("3lobe_sinc_3kHz")
    candidate_frame = decode(train.NEW_RF).frame("3lobe_sinc_3kHz")
    stock_active = stock_frame.samples[1:-1].astype(np.int16)
    with np.load(DESIGN_NPZ, allow_pickle=False) as design:
        if "prototype_samples" not in design.files or "samples" not in design.files or "metrics_json" not in design.files:
            raise ValueError("RF design archive must include prototype_samples, final samples, and metrics_json")
        candidate_active = np.asarray(design["prototype_samples"])
        final_samples = np.asarray(design["samples"])
        raw_metrics = np.asarray(design["metrics_json"])
        if raw_metrics.shape != ():
            raise ValueError("RF design metrics_json must be scalar")
        raw_metrics = raw_metrics.item()
        if isinstance(raw_metrics, bytes):
            raw_metrics = raw_metrics.decode("utf-8")
        design_metrics = json.loads(raw_metrics)
        final_blend_fraction = float(design_metrics["prototype_blend_fraction"])
        if candidate_active.shape != (666,) or not np.issubdtype(candidate_active.dtype, np.integer):
            raise ValueError("prototype_samples must be 666 integer DAC samples")
        if final_samples.shape != (666,) or not np.issubdtype(final_samples.dtype, np.integer):
            raise ValueError("final samples must be 666 integer DAC samples")
        candidate_active = candidate_active.astype(np.int16, copy=True)
        final_samples = final_samples.astype(np.int16, copy=True)
    if len(stock_active) != 666 or len(candidate_active) != 666:
        raise AssertionError("RF frame active sample count changed")
    if not np.array_equal(candidate_active, candidate_active[::-1]):
        raise AssertionError("Stored prototype is no longer palindromic")
    if not np.array_equal(final_samples, candidate_frame.samples[1:-1]):
        raise AssertionError("Installed RF frame does not match final rf_design.npz samples")
    if not np.array_equal(blend_samples(stock_active, candidate_active, final_blend_fraction), final_samples):
        raise AssertionError("Recomputed selected blend does not reproduce final rf_design.npz samples")

    result = {
        "scope": "Historical reduced-PE screening sweep: in-memory area-matched stock/prototype blends through a 16-view v1.84 map; EventBloch only, not the exact 136-view experiment geometry.",
        "inputs": {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in needed},
        "candidate_waveform_source": "docs/v184/rf_design.npz:prototype_samples, symmetrized stock blend",
        "prototype_samples_sha256_i16_le": hashlib.sha256(candidate_active.astype("<i2").tobytes()).hexdigest(),
        "final_selected_blend_fraction": final_blend_fraction,
        "final_selected_blend_reproduces_npz_and_library": True,
        "design_metrics": design_metrics,
        "settings": {
            "lambda_values": list(LAMBDAS),
            "blend_definition": "w=round(palindrome((1-λ)*stock+λ*candidate) * stock_signed_area / mixed_signed_area)",
            "active_points": 666, "guard_points": 2, "dwell_us": 2,
            "phase_cases": PHASES, "b1_scales": list(B1S), "df_hz": 0,
            "spatial_grid": "Historical reduced-PE screening map: 401 z points from -2.5 to +2.5 mm; 8 y midpoints across one 35/136-mm phase voxel; not the exact raw-136-view protocol geometry.",
            "rf_calibration": "Shared stock-derived calibration, rfcal=594; no candidate-specific renormalization.",
            "relaxation": "T1=3 s, T2=0.2 s, generic water model assumptions; not measured.",
            "physical_gradient_lag_us": 60,
            "gating": "The mapped candidate train reports all 668 records gated; each in-memory replacement preserves event timing, gate span, multiplier, phase and all non-amplitude events.",
            "signal_metric": "Complex coherent mean over y and nominal |z|<=0.5 mm, divided by 1-mm slice width; ratios use the same unmodified stock train at matching phase/B1.",
            "training_vs_selection_checks": "All six λ values use training B1 x0.8/1.0/1.2 at df=0. The B1 x0.9/1.1 and df=±100/±200 comparisons informed final λ selection; they are selection evidence, not independent validation.",
        },
        "blend_waveforms": {},
        "conditions": {},
        "heldout_checks_for_lambda_0p1_and_0p2": {},
        "limitations": [
            "Generic T1/T2 and linear RF calibration; no scanner RF-chain or transmit-map validation.",
            "No diffusion-driven molecular motion, spatial B1 map, or inter-slice RF cross-talk.",
            "v184_phase_on=0; this evaluates pulse shape only, not the v1.84 phase law.",
            "A selected blend remains an unvalidated research waveform and is not installed by this script.",
        ],
    }
    waveforms = {lam: blend_samples(stock_active, candidate_active, lam) for lam in LAMBDAS}
    for lam, wav in waveforms.items():
        result["blend_waveforms"][str(lam)] = {
            "sha256_i16_le": hashlib.sha256(wav.astype("<i2").tobytes()).hexdigest(),
            "peak_dac": int(np.max(np.abs(wav))),
            "signed_area_dac": int(wav.sum()),
            "matches_stock_exactly": bool(np.array_equal(wav, stock_active)),
        }

    stock_leds, candidate_leds, mapped = {}, {}, {}
    for phase_name, phcor in PHASES.items():
        common = {
            "nav_on": 0, "no_disacq": 0, "no_views": 16, "views_per_seg": 8,
            "no_slices": 1, "fov_slice_off": [0, 0, 0], "no_diff_acq": 1,
            "no_experiments": 1, "chess_on": 0, "p180_scale": 200,
            "phcor0": phcor, "v183_phmode": 0, "v184_phase_on": 0,
        }
        old_it = map_events(train.STOCK_PPL, train.PPR, overrides=common, max_shots=1, **train.NOMINAL_MODEL)
        new_it = map_events(train.NEW_PPL, train.PPR, overrides=common, max_shots=1, **train.NOMINAL_MODEL)
        old_led, new_led = build_ledger(old_it), build_ledger(new_it)
        for old, new in zip(old_led["G"].values(), new_led["G"].values()):
            if not (np.array_equal(old.t, new.t) and np.array_equal(old.v, new.v)):
                raise AssertionError("Stock and candidate PPL variants differ in gradient events")
        for old, new in zip(old_led["rf"], new_led["rf"]):
            if (old["t_go"], old["dt"], old["mul"], old["phase_deg"]) != (
                new["t_go"], new["dt"], new["mul"], new["phase_deg"]
            ):
                raise AssertionError("Stock and candidate PPL variants differ in RF event controls")
        if len(old_led["adc"]) != 8 or len(new_led["adc"]) != 8:
            raise AssertionError("Expected eight actual ADC echo events")
        stock_leds[phase_name], candidate_leds[phase_name] = (old_it, old_led), (new_it, new_led)
        mapped[phase_name] = {"rf_events": len(old_led["rf"]), "adc_events": len(old_led["adc"]),
                              "gradient_mapper_issues": {k: len(v) for k, v in old_led["issues"].items()},
                              "center_slice_frequency_hz": int(old_it.vars["slice_freq_long"].value)}
    result["event_checks"] = mapped

    stock_signals = {}
    stock_heldout_signals = {}
    for phase_name, (old_it, old_led) in stock_leds.items():
        for b1 in B1S:
            stock_signals[(phase_name, b1)] = run_signal(old_it, old_led, stock_frame, b1)
        for b1, df in HOLDOUTS:
            stock_heldout_signals[(phase_name, b1, df)] = run_signal(old_it, old_led, stock_frame, b1, df)
    for lam, waveform in waveforms.items():
        lambda_rows = {}
        for phase_name, (new_it, new_base) in candidate_leds.items():
            in_mem_led = make_in_memory_ledger(new_base, waveform)
            for b1 in B1S:
                candidate_signal = run_signal(new_it, in_mem_led, stock_frame, b1)
                stock_signal = stock_signals[(phase_name, b1)]
                ratios = np.divide(candidate_signal, stock_signal, out=np.full(8, np.nan), where=stock_signal > 1e-12)
                key = f"{phase_name}_b1_{b1:.1f}"
                lambda_rows[key] = {
                    "b1_scale": b1,
                    "candidate_echoes_common_stock_units": candidate_signal.tolist(),
                    "stock_echoes_common_stock_units": stock_signal.tolist(),
                    "candidate_to_stock_echo_ratios": ratios.tolist(),
                    "all8_mean_signal_ratio": float(candidate_signal.mean() / stock_signal.mean()),
                    "late_echoes_6_8_mean_signal_ratio": float(candidate_signal[5:8].mean() / stock_signal[5:8].mean()),
                    "mean_of_echo_wise_ratios_all8": float(np.nanmean(ratios)),
                    "mean_of_echo_wise_ratios_late6_8": float(np.nanmean(ratios[5:8])),
                }
        result["conditions"][str(lam)] = lambda_rows

        if lam in (0.1, 0.2):
            heldout_rows = {}
            for phase_name, (new_it, new_base) in candidate_leds.items():
                in_mem_led = make_in_memory_ledger(new_base, waveform)
                phase_rows = {}
                for b1, df in HOLDOUTS:
                    candidate_signal = run_signal(new_it, in_mem_led, stock_frame, b1, df)
                    stock_signal = stock_heldout_signals[(phase_name, b1, df)]
                    ratios = np.divide(candidate_signal, stock_signal, out=np.full(8, np.nan), where=stock_signal > 1e-12)
                    phase_rows[f"b1_{b1:.1f}_df_{df:+.0f}"] = {
                        "b1_scale": b1, "df_hz": df,
                        "candidate_to_stock_echo_ratios": ratios.tolist(),
                        "all8_mean_signal_ratio": float(candidate_signal.mean() / stock_signal.mean()),
                        "late_echoes_6_8_mean_signal_ratio": float(candidate_signal[5:8].mean() / stock_signal[5:8].mean()),
                    }
                heldout_rows[phase_name] = phase_rows
            result["heldout_checks_for_lambda_0p1_and_0p2"][str(lam)] = heldout_rows

    summary = []
    for lam in LAMBDAS:
        rows = result["conditions"][str(lam)]
        cpmg = [v["late_echoes_6_8_mean_signal_ratio"] for k, v in rows.items() if k.startswith("CPMG")]
        noncpmg = [v["late_echoes_6_8_mean_signal_ratio"] for k, v in rows.items() if k.startswith("nonCPMG")]
        all8 = [v["all8_mean_signal_ratio"] for v in rows.values()]
        row = {
            "lambda": lam,
            "minimum_CPMG_late_ratio_over_B1": min(cpmg),
            "minimum_nonCPMG_late_ratio_over_B1": min(noncpmg),
            "mean_nonCPMG_late_ratio_over_B1": float(np.mean(noncpmg)),
            "minimum_all8_mean_ratio_over_all_phase_B1": min(all8),
            "mean_all8_mean_ratio_over_all_phase_B1": float(np.mean(all8)),
        }
        summary.append(row)
    result["summary_by_lambda"] = summary
    result["blend_nomination"] = {
        "rule": "Final selected blend fraction is read from rf_design.npz; performance is mixed and stock remains protocol default.",
        "eligible_lambdas": [r["lambda"] for r in summary if r["minimum_CPMG_late_ratio_over_B1"] >= 0.95],
        "note": "Earlier λ=.2 checks informed the change to λ=.1 and are selection evidence, not independent validation. No waveform or library is written.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    data = build()
    print("lambda  min CPMG late  min non-CPMG late  mean non-CPMG late  min all-8")
    for r in data["summary_by_lambda"]:
        print(f"{r['lambda']:.2f}  {r['minimum_CPMG_late_ratio_over_B1']:.4f}  "
              f"{r['minimum_nonCPMG_late_ratio_over_B1']:.4f}  "
              f"{r['mean_nonCPMG_late_ratio_over_B1']:.4f}  "
              f"{r['minimum_all8_mean_ratio_over_all_phase_B1']:.4f}")
    print("eligible lambda:", data["blend_nomination"]["eligible_lambdas"])
