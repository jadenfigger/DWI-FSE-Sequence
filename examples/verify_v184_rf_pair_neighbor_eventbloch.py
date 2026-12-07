"""Direct EventBloch check of a frozen v1.84 pair's off-slice Mz proxy.

The RF pair is inserted into stock-mapped RF event arrays in memory. Event
timing, phase, gradients, ADCs, PPL/PPR, and stock calibration are retained.
This remains two independent single-slice trajectories, not simultaneous
multi-slice cross-talk.
"""
from __future__ import annotations

import bisect
import copy
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from dwfse.ppl.bloch import EventBloch, Grid, SimConfig, rf_calibration_hz_per_unit  # noqa: E402
from dwfse.ppl.ledger import adc_middle_times, build_ledger  # noqa: E402
from dwfse.ppl.run import map_events  # noqa: E402
from dwfse.vendor_seq import decode  # noqa: E402

PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
PPR = PPL.with_suffix(".ppr")
STOCK_RF = ROOT / "scanner/utilities/rfstd44.seq"
PAIR_NPZ = ROOT / "docs/v184/rf_pair_design.npz"
OUT = ROOT / "docs/v184/rf_pair_neighbor_eventbloch_verification.json"
ETLS = (8, 32)
CENTERS_MM = (-2.8, 2.8)
Y_M = ((np.arange(8) + 0.5) / 8.0 - 0.5) * (35e-3 / 128)
N_Z_PER_BAND = 65


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def map_train(etl: int):
    it = map_events(
        PPL,
        PPR,
        overrides=dict(
            nav_on=1,
            no_disacq=0,
            no_views=128 + etl,
            views_per_seg=etl,
            no_slices=1,
            fov_slice_off=[0, 0, 0],
            no_diff_acq=1,
            no_experiments=1,
            chess_on=0,
            p180_scale=200,
            phcor0=200,
            v183_phmode=0,
            v184_phase_on=0,
        ),
        max_shots=2,
        rf_latency_us=3.0,
        stmt_cost_us=0.0,
        expr_costs=True,
        expr_scale=0.8,
    )
    led = build_ledger(it, shot_index=2)
    if len(led["rf"]) != etl + 1 or len(led["adc"]) != etl:
        raise AssertionError(f"Expected {etl+1} RFs and {etl} ADCs")
    return it, led


def apply_pair_samples(it, led, excitation: np.ndarray, refocusing: np.ndarray) -> dict:
    """Replace only in-memory RF sample vectors while preserving gate/timing."""
    result = copy.deepcopy(led)
    hist = it.rf.level_hist
    ht = [row[0] for row in hist]
    roles = [excitation, *([refocusing] * (len(result["rf"]) - 1))]
    for pulse, candidate in zip(result["rf"], roles):
        old = np.asarray(pulse["samples"], dtype=np.float64)
        if len(old) != len(candidate) + 2:
            raise AssertionError(f"Unexpected stock frame length {len(old)} for {len(candidate)} samples")
        samples = np.zeros_like(old)
        samples[1:-1] = candidate
        dt = float(pulse["dt"])
        levels = np.asarray([
            hist[max(0, bisect.bisect_right(ht, t + dt / 2) - 1)][1]
            for t in pulse["t"]
        ])
        gated = levels > 0
        pulse["samples"] = samples
        pulse["amp"] = samples * float(pulse["mul"]) / 2047.0 * gated
        pulse["gated_samples"] = int(np.count_nonzero(gated))
    return result


def simulate(it, led, cal, z_m):
    adc_times = adc_middle_times(it, led)
    sim = EventBloch(
        led,
        Grid(np.asarray(z_m, dtype=np.float64), Y_M),
        cal,
        SimConfig(b1_scale=1.0, df_hz=0.0, t1_s=3.0, t2_s=0.2,
                  grad_latency_us=60.0),
    )
    _, states = sim.run(led["rf"], {}, adc_times)
    last_name = adc_times[-1][0]
    m, mz = states[last_name]
    return m, mz, sim


def band_stats(mz: np.ndarray, centers: np.ndarray, z_m: np.ndarray) -> dict:
    # EventBloch Grid shape is (y, z), so average the voxel axis first.
    means = mz.mean(axis=0)
    result = {}
    for center in centers:
        center_m = center * 1e-3
        mask = np.abs(z_m - center_m) <= 0.5e-3 + 1e-12
        result[f"center_{center:+.1f}_mm"] = {
            "z_samples": int(mask.sum()),
            "mean_mz_at_final_adc_center": float(np.mean(means[mask])),
            "mean_one_minus_mz_at_final_adc_center": float(np.mean(1.0 - means[mask])),
            "min_mz": float(np.min(means[mask])),
            "max_mz": float(np.max(means[mask])),
        }
    return result


def main() -> dict:
    pair = np.load(PAIR_NPZ)
    ex = np.asarray(pair["excitation_samples"], dtype=np.float64)
    ref = np.asarray(pair["refocusing_samples"], dtype=np.float64)
    stock_frame = decode(STOCK_RF).frame("3lobe_sinc_3kHz")
    stock = np.asarray(stock_frame.samples[1:-1], dtype=np.float64)
    if not (len(ex) == len(ref) == len(stock) == 666):
        raise AssertionError("Expected 666 active samples in stock and final pair")
    if int(ex.sum()) != int(stock.sum()) or int(ref.sum()) != int(stock.sum()):
        raise AssertionError("Pair samples do not preserve stock signed area")

    records = []
    for etl in ETLS:
        it, stock_led = map_train(etl)
        pair_led = apply_pair_samples(it, stock_led, ex, ref)
        # Compare exact mapped structures before Bloch propagation.
        for axis in ("S", "P", "R"):
            old, new = stock_led["G"][axis], pair_led["G"][axis]
            if not np.array_equal(old.t, new.t) or not np.array_equal(old.v, new.v):
                raise AssertionError(f"RF replacement modified {axis} gradient events")
        for idx, (old, new) in enumerate(zip(stock_led["rf"], pair_led["rf"])):
            for key in ("t_go", "dt", "mul", "phase_deg"):
                if old[key] != new[key]:
                    raise AssertionError(f"RF replacement modified {key} at pulse {idx}")
        for idx, (old, new) in enumerate(zip(stock_led["adc"], pair_led["adc"])):
            for key in ("t_init", "sample_period_ticks", "rx_phase_deg"):
                if old.get(key) != new.get(key):
                    raise AssertionError(f"RF replacement modified ADC {key} at echo {idx+1}")

        rfcal = float(it.vars["rfcal"].value)
        cal = rf_calibration_hz_per_unit(
            stock_frame.samples, stock_frame.wait_ticks / 10.0, rfcal,
        )
        k_hz_per_m_per_dac = float(stock_led["H"]) * 1000.0 / 32767.0
        z_m = np.concatenate([
            np.linspace((center - 0.5) * 1e-3, (center + 0.5) * 1e-3, N_Z_PER_BAND)
            for center in CENTERS_MM
        ])
        _, stock_mz, stock_sim = simulate(it, stock_led, cal, z_m)
        _, pair_mz, pair_sim = simulate(it, pair_led, cal, z_m)
        # Verify frequency mapping at slice-select RF midpoints from the actual
        # mapped waveform and compare to the reported field scale.
        sample_rf = stock_led["rf"][1]
        tm = sample_rf["t"][0] + len(sample_rf["t"]) * sample_rf["dt"] / 2 - 60.0
        gs = stock_led["G"]["S"].value_at(tm)
        freq_offsets = gs * k_hz_per_m_per_dac * z_m
        measured_bw_per_mm = float(abs(gs * k_hz_per_m_per_dac) * 1e-3)
        stock_bands = band_stats(stock_mz, CENTERS_MM, z_m)
        candidate_bands = band_stats(pair_mz, CENTERS_MM, z_m)
        records.append({
            "etl": etl,
            "phase_reference_phcor0": 200,
            "b1_scale": 1.0,
            "t1_s": 3.0,
            "t2_s": 0.2,
            "z_bands_mm": [[-3.3, -2.3], [2.3, 3.3]],
            "y_grid_points": int(len(Y_M)),
            "y_voxel_width_mm": float((35e-3 / 128) * 1e3),
            "rf_selection_gradient_hz_per_mm_from_mapping": measured_bw_per_mm,
            "rf_midpoint_frequency_offsets_hz": {
                "minus_band_min_max": [float(np.min(freq_offsets[:N_Z_PER_BAND])), float(np.max(freq_offsets[:N_Z_PER_BAND]))],
                "plus_band_min_max": [float(np.min(freq_offsets[N_Z_PER_BAND:])), float(np.max(freq_offsets[N_Z_PER_BAND:]))],
            },
            "stock": stock_bands,
            "candidate": candidate_bands,
            "candidate_minus_stock_one_minus_mz": {
                key: candidate_bands[key]["mean_one_minus_mz_at_final_adc_center"]
                     - stock_bands[key]["mean_one_minus_mz_at_final_adc_center"]
                for key in ("center_-2.8_mm", "center_+2.8_mm")
            },
            "rf_pulse_count": len(stock_led["rf"]),
            "adc_count": len(stock_led["adc"]),
            "last_adc_event": adc_middle_times(it, stock_led)[-1][0],
            "eventbloch_stats": {
                "stock_gradient_changes_inside_rf": int(getattr(stock_sim, "gradient_change_in_rf", 0)),
                "candidate_gradient_changes_inside_rf": int(getattr(pair_sim, "gradient_change_in_rf", 0)),
            },
        })

    return {
        "scope": "Independent direct EventBloch verification of the frozen replacement pair's isolated-neighbor Mz result. Each band starts from equilibrium and is propagated separately through one mapped train; this is not simultaneous multi-slice cross-talk.",
        "input_hashes": {
            "candidate_pair_npz": sha256(PAIR_NPZ),
            "stock_rf_library": sha256(STOCK_RF),
            "ppl": sha256(PPL),
            "ppr": sha256(PPR),
        },
        "candidate_hash_expected": "2603034c31b9d80537052fb2d6752d176c68e005d1fd72acedbbadd78933d326",
        "method": {
            "simulator": "dwfse.ppl.bloch.EventBloch, direct per-sample Bloch integration on mapped PPL events",
            "candidate_application": "Pad each 666-sample pair vector with two zeros to match the 668-sample stock event frame; replace only in-memory gated RF amplitudes using the same event multiplier and stock-calibrated transmit gain.",
            "gradient_and_phase_sign": "Use unmodified PPL/PPR-derived ledger gradients and RF phases with 60-us gradient latency; z enters EventBloch's actual signed Gs*z+df term and free-precession phase. phcor0=200 non-CPMG, B1=1, df=0.",
            "calibration": "Shared PPR rfcal and stock 90-degree signed-area calibration; not a measured scanner transmit calibration.",
            "neighbor_bands_mm": [[-3.3, -2.3], [2.3, 3.3]],
            "position_samples_each_band": N_Z_PER_BAND,
            "phase_encode_y_points": len(Y_M),
            "relaxation_s": {"t1": 3.0, "t2": 0.2},
            "state_sample": "M and Mz at the center of the final acquired ADC window of the first imaging train.",
            "checks": ["RF t_go/dwell/multiplier/phase unchanged", "ADC event timing/phase unchanged", "all three mapped gradient events bit-identical", "candidate signed areas equal stock"],
        },
        "conditions": records,
        "limitations": [
            "Each band is simulated independently from equilibrium. Navigator and previous-slice histories are excluded.",
            "No simultaneous three-slice evolution or scanner cross-talk path is included.",
            "A large ratio of 1-Mz can be inflated by stock values near zero; absolute pair-minus-stock difference and Mz are included.",
        ],
    }
if __name__ == "__main__":
    result = main()
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
