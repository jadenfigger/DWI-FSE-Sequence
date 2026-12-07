"""Compare stock and v1.84 research RF through the actual mapped echo train.

This is an EventBloch source-model comparison, not scanner qualification. Run:
    python examples/validate_v184_rf_train.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dwfse.ppl.bloch import EventBloch, Grid, SimConfig, rf_calibration_hz_per_unit  # noqa: E402
from dwfse.ppl.ledger import adc_middle_times, build_ledger  # noqa: E402
from dwfse.ppl.run import map_events  # noqa: E402
from dwfse.vendor_seq import decode  # noqa: E402

STOCK_PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
NEW_PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl"
PPR = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppr"
STOCK_RF = ROOT / "scanner/utilities/rfstd44.seq"
NEW_RF = ROOT / "scanner/rf/v184_profile_rf.seq"
OUT = ROOT / "docs/v184"

Z_M = np.linspace(-2.5e-3, 2.5e-3, 401)
VOXEL_Y_M = 35e-3 / 128.0
Y_M = ((np.arange(8) + 0.5) / 8.0 - 0.5) * VOXEL_Y_M
CONDITIONS = [
    (0.8, 0.0, "design_grid_B1"), (1.0, 0.0, "design_grid_B1"), (1.2, 0.0, "design_grid_B1"),
    (0.9, 0.0, "selection_B1_interpolation"), (1.1, 0.0, "selection_B1_interpolation"),
    (1.0, -100.0, "additional_B0_sensitivity"), (1.0, 100.0, "additional_B0_sensitivity"),
    (1.0, -200.0, "additional_B0_sensitivity"), (1.0, 200.0, "additional_B0_sensitivity"),
]
PHASE_MODES = {"CPMG_phcor0_0": 0, "nonCPMG_phcor0_200": 200}
NOMINAL_MODEL = {"stmt_cost_us": 0.0, "expr_costs": True, "expr_scale": 0.8}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def map_train(ppl: Path, phcor0: int):
    overrides = {
        "nav_on": 1,
        "no_disacq": 0,
        "no_views": 136,
        "views_per_seg": 8,
        "no_slices": 1,
        "fov_slice_off": [0, 0, 0],
        "no_diff_acq": 1,
        "no_experiments": 1,
        "chess_on": 0,
        "p180_scale": 200,
        "phcor0": phcor0,
        "v183_phmode": 0,
        "v184_phase_on": 0,
    }
    it = map_events(ppl, PPR, overrides=overrides, max_shots=2, **NOMINAL_MODEL)
    # Shot 1 is the navigator train; shot 2 is the first imaging train. Model
    # the latter from equilibrium so the comparison isolates imaging RF shape.
    led = build_ledger(it, shot_index=2)
    if len(led["adc"]) != 8 or len(led["rf"]) != 9:
        raise AssertionError(f"Expected 8 ADCs and 9 RF pulses, got {len(led['adc'])}/{len(led['rf'])}")
    if int(it.vars["current_slice"].value) != 1 or int(it.vars["slice_freq_long"].value) != 0:
        raise AssertionError("Requested centered single-slice geometry was not mapped")
    for axis, issues in led["issues"].items():
        if issues:
            raise AssertionError(f"Gradient {axis} has mapper issues: {issues[:2]}")
    if not np.all(np.asarray(it.vars["acq_b"].value)[:1] == 10):
        raise AssertionError("The first selected diffusion row is not b=10")
    return it, led


def signal_metrics(adc, adc_times):
    z_mm = Z_M * 1e3
    inside = np.abs(Z_M) <= 0.5e-3
    inside_profile, full_profile = [], []
    inside_integral, full_integral = [], []
    for name, _ in adc_times:
        m = adc[name][0].mean(axis=0)  # coherent average over the 8-point phase voxel
        inside_profile.append(np.abs(m[inside]))
        full_profile.append(np.abs(m))
        # Complex spatial integrals preserve cancellation; divide by support
        # width to report voxel-average signal in the same RF calibration unit.
        inside_integral.append(abs(np.trapezoid(m[inside], Z_M[inside])) / 1.0e-3)
        full_integral.append(abs(np.trapezoid(m, Z_M)) / 5.0e-3)
    return {
        "echo_inside_slice_mean_abs_Mxy": [float(np.mean(x)) for x in inside_profile],
        "echo_inside_slice_complex_voxel_mean": [float(x) for x in inside_integral],
        "echo_full_5mm_complex_voxel_mean": [float(x) for x in full_integral],
    }


def run_case(it, led, rfcal, stock, b1, df):
    cal = rf_calibration_hz_per_unit(stock.samples, stock.wait_ticks / 10.0, rfcal)
    adc_times = adc_middle_times(it, led)
    cfg = SimConfig(b1_scale=b1, df_hz=df, t1_s=3.0, t2_s=0.2, grad_latency_us=60.0)
    sim = EventBloch(led, Grid(Z_M, Y_M), cal, cfg)
    _, adc = sim.run(led["rf"], {}, adc_times)
    return signal_metrics(adc, adc_times), cal, adc_times


def _paired_summary(old: dict, new: dict) -> dict:
    out = {}
    for measure in ("echo_inside_slice_complex_voxel_mean", "echo_full_5mm_complex_voxel_mean"):
        a, b = np.asarray(old[measure]), np.asarray(new[measure])
        ratio = np.divide(b, a, out=np.full_like(b, np.nan), where=a > 1e-12)
        out[measure] = {
            "stock_echoes": a.tolist(),
            "candidate_echoes": b.tolist(),
            "candidate_to_stock_echo_ratios": ratio.tolist(),
            "candidate_to_stock_mean_echo_ratio": float(np.nanmean(ratio)),
            "candidate_to_stock_late_echoes_6_8_mean_ratio": float(np.nanmean(ratio[5:8])),
        }
    return out


def run() -> dict:
    required = (STOCK_PPL, NEW_PPL, PPR, STOCK_RF, NEW_RF)
    missing = [str(p.relative_to(ROOT)) for p in required if not p.is_file()]
    if missing:
        raise FileNotFoundError("Missing RF-train input(s): " + ", ".join(missing))
    stock_frame = decode(STOCK_RF).frame("3lobe_sinc_3kHz")
    stock_it, stock_led = map_train(STOCK_PPL, 0)
    new_it_for_cpmg, new_led_for_cpmg = map_train(NEW_PPL, 0)
    if len(stock_it.adc) != len(new_it_for_cpmg.adc):
        raise AssertionError("Stock and candidate PPL ADC event counts differ")
    # The RF library swap must not alter acquisition timing or gradients.
    for key in ("S", "P", "R"):
        a, b = stock_led["G"][key], new_led_for_cpmg["G"][key]
        if not (np.array_equal(a.t, b.t) and np.array_equal(a.v, b.v)):
            raise AssertionError(f"RF-only PPL variant changed {key}-gradient events")
    old_rf = stock_led["rf"]
    new_rf = new_led_for_cpmg["rf"]
    if [(p["frame"], p["t_go"], p["dt"], p["mul"], p["phase_deg"]) for p in old_rf] != [
        (p["frame"], p["t_go"], p["dt"], p["mul"], p["phase_deg"]) for p in new_rf
    ]:
        raise AssertionError("Stock and candidate RF event trains do not match except amplitude samples")
    if not all(p["library"] for p in new_rf):
        raise AssertionError("Candidate train contains non-library RF events")

    rfcal = float(stock_it.vars["rfcal"].value)
    if int(stock_it.vars["p180_scale"].value) != 200:
        raise AssertionError("Mapped protocol p180_scale is not 200")
    out = {
        "scope": "Source-mapped finite RF echo train, EventBloch only; not scanner performance or cross-talk proof.",
        "inputs": {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in required},
        "settings": {
            "geometry": "exact protocol raw NO_VIEWS=136, VIEWS_PER_SEGMENT=8, navigator enabled; first imaging train (shot 2), one centered slice; z=-2.5..+2.5 mm, 401 points; y voxel width=35/128 mm, 8 midpoint samples",
            "overrides": {"nav_on": 1, "no_disacq": 0, "no_views": 136, "views_per_seg": 8,
                          "no_slices": 1, "fov_slice_off": [0, 0, 0], "no_diff_acq": 1,
                          "no_experiments": 1, "b_value": 10, "chess_on": 0,
                          "p180_scale": 200, "v183_phmode": 0, "v184_phase_on": 0},
            "phase_modes": PHASE_MODES,
            "design_grid_conditions": "B1 x0.8/1.0/1.2 at df=0.",
            "selection_conditions": "B1 x0.9/1.1 at df=0 informed the final λ=.1 choice after λ=.2 showed non-CPMG losses.",
            "additional_sensitivity_conditions": "df=±100/±200 Hz at B1 x1.0; not an independent success claim.",
            "b0_hz": {"design_grid": [0], "additional_sensitivity_at_b1_1": [-200, -100, 100, 200]},
            "rf_calibration": f"Shared stock RFstd44 calibration at rfcal={rfcal:g}; candidate and stock use same physical unit.",
            "rfcal_hz_per_unit": float(rf_calibration_hz_per_unit(stock_frame.samples, stock_frame.wait_ticks / 10.0, rfcal)),
            "relaxation": {"T1_s": 3.0, "T2_s": 0.2, "description": "Generic modeled water values; not measured sample constants."},
            "physical_gradient_lag_us": 60.0,
            "adc": "Eight center samples from the first imaging shot's actual PPL event list; navigator shot is mapped but not propagated, and imaging starts from equilibrium.",
            "normalization": "Stock and candidate share the same stock-derived RF calibration; report absolute voxel means in common model units and candidate/stock ratios.",
        },
        "event_checks": {
            "rf_events": len(old_rf), "adc_events": len(stock_it.adc),
            "rf_event_times_and_multipliers_equal": True,
            "gradient_events_equal": True,
            "stock_gradient_mapper_issues": {k: len(v) for k, v in stock_led["issues"].items()},
            "center_slice_frequency_hz": int(stock_it.vars["slice_freq_long"].value),
            "stock_library_sha256": sha(STOCK_RF), "candidate_library_sha256": sha(NEW_RF),
        },
        "conditions": {},
        "limitations": [
            "Bloch model uses inferred linear RF scaling from the stock 90-degree calibration, not measured transmit B1.",
            "T1/T2 values are generic water assumptions, not measured sample values.",
            "The navigator train is mapped but not propagated into the imaging train; this isolates the first imaging train from equilibrium.",
            "Single-slice acquisition; inter-slice RF spillover and cross-talk are not simulated.",
            "No scanner RF-chain, receiver, diffusion-induced phase dispersion, or hardware validation is represented.",
            "With v184_phase_on=0 this does not validate the new phase correction.",
            "B1 interpolation checks informed final λ selection and are selection evidence, not an independent held-out success claim.",
            "No external B0 map or spatially varying B1 is included; held-out frequency checks use uniform offsets only.",
        ],
    }
    profile_curves = {}
    for mode_name, phcor in PHASE_MODES.items():
        old_it, old_led = map_train(STOCK_PPL, phcor)
        new_it, new_led = map_train(NEW_PPL, phcor)
        condition_results = {}
        for b1, df, partition in CONDITIONS:
            label = f"b1_{b1:.1f}_df_{df:+.0f}"
            old, cal_old, _ = run_case(old_it, old_led, rfcal, stock_frame, b1, df)
            new, cal_new, _ = run_case(new_it, new_led, rfcal, stock_frame, b1, df)
            if cal_old != cal_new:
                raise AssertionError("Calibration differs between paired pulse models")
            condition_results[label] = {
                "b1_scale": b1, "df_hz": df, "validation_partition": partition,
                "stock": old, "candidate": new,
                "paired": _paired_summary(old, new),
            }
            if df == 0 and b1 in (0.8, 1.0, 1.2):
                profile_curves[(mode_name, b1)] = (old["echo_inside_slice_mean_abs_Mxy"],
                                                    new["echo_inside_slice_mean_abs_Mxy"])
        out["conditions"][mode_name] = condition_results
    plot_path = OUT / "rf_train.png"
    fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    echoes = np.arange(1, 9)
    for ax, mode_name in zip(axs, PHASE_MODES):
        for b1 in (0.8, 1.0, 1.2):
            old, new = profile_curves[(mode_name, b1)]
            ax.plot(echoes, old, "--", marker="o", label=f"stock B1×{b1:.1f}")
            ax.plot(echoes, new, "-", marker="s", label=f"candidate B1×{b1:.1f}")
        ax.set_title(mode_name.replace("_", " "))
        ax.set_xlabel("Echo")
        ax.grid(True, alpha=0.25)
    axs[0].set_ylabel("Mean |Mxy| inside nominal 1-mm slice")
    axs[1].legend(fontsize=7, ncol=2)
    fig.suptitle("Actual mapped v1.84 RF train, EventBloch model")
    fig.tight_layout()
    fig.savefig(plot_path, dpi=150)
    plt.close(fig)
    out["plot"] = str(plot_path.relative_to(ROOT)).replace("\\", "/")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rf_train.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    result = run()
    for mode, cases in result["conditions"].items():
        key = "b1_1.0_df_+0"
        paired = cases[key]["paired"]
        print(mode, "inside mean ratio", paired["echo_inside_slice_complex_voxel_mean"]["candidate_to_stock_mean_echo_ratio"],
              "inside late ratio", paired["echo_inside_slice_complex_voxel_mean"]["candidate_to_stock_late_echoes_6_8_mean_ratio"],
              "whole late ratio", paired["echo_full_5mm_complex_voxel_mean"]["candidate_to_stock_late_echoes_6_8_mean_ratio"])
