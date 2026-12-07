"""Held-out T2 and isolated-neighbor proxy checks for the paired v1.84 RF.

Run only after the final pair artifact has been selected. This compares the
full native 666-sample pair against stock using the optimizer's mapped-train
model; it does not model a simultaneous three-slice acquisition.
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
from dwfse.vendor_seq import decode  # noqa: E402
from examples.design_v184_rf_pair import (  # noqa: E402
    DURATION, PPL, PPR, STOCK, evaluate_final, source_model,
)

OUT = ROOT / "docs/v184/rf_pair_sensitivity.json"
PAIR = ROOT / "docs/v184/rf_pair_design.npz"
ETLS = (8, 16, 32)
B1_VALUES = (0.8, 1.0, 1.2)
PHCOR_VALUES = (0, 200)
T2_HELD_OUT_S = (0.06, 0.08)
NY = 8
N_SLICE = 65
Z_SLICE_M = np.linspace(-0.5e-3, 0.5e-3, N_SLICE)
NEIGHBOR_CENTERS_MM = (-2.8, 0.0, 2.8)
T1_S = 3.0


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def band_indices(z_m: np.ndarray, center_mm: float) -> np.ndarray:
    center = center_mm * 1e-3
    return np.abs(z_m - center) <= 0.5e-3 + 1e-12


def coherent_metrics(adc: np.ndarray) -> dict:
    """Coherently average z at each echo, then summarize early and late train."""
    complex_mean = np.mean(adc, axis=1)
    amplitudes = np.abs(complex_mean)
    n_early = min(8, len(amplitudes))
    return {
        "echo_coherent_mean_complex": [[float(v.real), float(v.imag)] for v in complex_mean],
        "echo_coherent_mean_magnitude": [float(v) for v in amplitudes],
        "early_echoes": list(range(1, n_early + 1)),
        "early_mean_coherent_magnitude": float(np.mean(amplitudes[:n_early])),
        "late_echoes": list(range(max(1, len(amplitudes) - 2), len(amplitudes) + 1)),
        "late_mean_coherent_magnitude": float(np.mean(amplitudes[-3:])),
    }


def simulate_pair(stock: np.ndarray, ex: np.ndarray, ref: np.ndarray,
                  etl: int, phcor: int, z: np.ndarray, b1: float,
                  t2: float):
    z = np.asarray(z, dtype=np.float64)
    b1s = np.full(z.shape, b1, dtype=np.float64)
    df = np.zeros(z.shape, dtype=np.float64)
    model = source_model(etl, phcor, z, b1s, df, ny=NY, t1=T1_S, t2=t2)
    old_adc, old_state = evaluate_final(stock, stock, model)
    new_adc, new_state = evaluate_final(ex, ref, model)
    return (old_adc, old_state), (new_adc, new_state)


def main() -> dict:
    if not PAIR.exists():
        raise FileNotFoundError(f"Final RF-pair NPZ is not present: {PAIR}")
    pair = np.load(PAIR)
    ex = np.asarray(pair["excitation_samples"], dtype=np.float64)
    ref = np.asarray(pair["refocusing_samples"], dtype=np.float64)
    stock = np.asarray(decode(STOCK).frame("3lobe_sinc_3kHz").samples[1:-1], dtype=np.float64)
    if ex.shape != (666,) or ref.shape != (666,) or stock.shape != (666,):
        raise AssertionError("Expected 666 active samples in stock and both final pair frames")
    if int(ex.sum()) != int(stock.sum()) or int(ref.sum()) != int(stock.sum()):
        raise AssertionError("Candidate pulse signed areas must match stock before comparison")

    heldout = []
    for t2 in T2_HELD_OUT_S:
        for etl in ETLS:
            for phcor in PHCOR_VALUES:
                for b1 in B1_VALUES:
                    (old_adc, _), (new_adc, _) = simulate_pair(
                        stock, ex, ref, etl, phcor, Z_SLICE_M, b1, t2,
                    )
                    old = coherent_metrics(old_adc)
                    new = coherent_metrics(new_adc)
                    heldout.append({
                        "t2_s": t2,
                        "t1_s": T1_S,
                        "etl": etl,
                        "phcor0": phcor,
                        "b1_scale": b1,
                        "z_grid_mm": [float(Z_SLICE_M[0] * 1e3), float(Z_SLICE_M[-1] * 1e3)],
                        "z_grid_count": int(len(Z_SLICE_M)),
                        "old_stock": old,
                        "new_pair": new,
                        "new_over_stock_early_ratio": new["early_mean_coherent_magnitude"] / old["early_mean_coherent_magnitude"],
                        "new_over_stock_late_ratio": new["late_mean_coherent_magnitude"] / old["late_mean_coherent_magnitude"],
                    })

    # Isolated-neighbor saturation proxy: each band independently starts at
    # equilibrium and experiences one first imaging train. This is not three
    # simultaneously evolving slices and does not establish cross-talk.
    neighbor_z = np.concatenate([
        np.linspace((center - 0.5) * 1e-3, (center + 0.5) * 1e-3, N_SLICE)
        for center in NEIGHBOR_CENTERS_MM
    ])
    neighbors = []
    for etl in ETLS:
        for b1 in B1_VALUES:
            (old_adc, old_state), (new_adc, new_state) = simulate_pair(
                stock, ex, ref, etl, 200, neighbor_z, b1, 0.2,
            )
            old_mz = old_state[:, :, 2].mean(axis=1)
            new_mz = new_state[:, :, 2].mean(axis=1)
            bands = {}
            for center in NEIGHBOR_CENTERS_MM:
                mask = band_indices(neighbor_z, center)
                old_deficit = float(np.mean(1.0 - old_mz[mask]))
                new_deficit = float(np.mean(1.0 - new_mz[mask]))
                bands[f"center_{center:+.1f}_mm"] = {
                    "stock_mean_mz_at_final_adc_center": float(np.mean(old_mz[mask])),
                    "pair_mean_mz_at_final_adc_center": float(np.mean(new_mz[mask])),
                    "stock_mean_one_minus_mz": old_deficit,
                    "pair_mean_one_minus_mz": new_deficit,
                    "pair_over_stock_one_minus_mz_ratio": (
                        new_deficit / old_deficit if abs(old_deficit) > 1e-12 else None
                    ),
                }
            neighbors.append({
                "etl": etl,
                "b1_scale": b1,
                "phcor0": 200,
                "t1_s": T1_S,
                "t2_s": 0.2,
                "isolated_first_train_only": True,
                "bands": bands,
            })

    result = {
        "scope": "Full native 666-sample source-mapped finite-RF model; held-out T2 and independent-neighbor saturation proxy. No scanner performance claim or simultaneous multi-slice cross-talk proof.",
        "inputs": {
            "pair_npz": str(PAIR.relative_to(ROOT)),
            "pair_npz_sha256": sha256(PAIR),
            "stock_seq": str(STOCK.relative_to(ROOT)),
            "stock_seq_sha256": sha256(STOCK),
            "ppl": str(PPL.relative_to(ROOT)),
            "ppl_sha256": sha256(PPL),
            "ppr": str(PPR.relative_to(ROOT)),
            "ppr_sha256": sha256(PPR),
            "optimizer_source_sha256": sha256(Path(__file__).with_name("design_v184_rf_pair.py")),
            "rf_samples": 666,
            "rf_dwell_us": 2,
            "rf_duration_us": DURATION * 1e6,
            "phase_encode_y_points": NY,
            "phase_encode_voxel_mm": 35 / 128,
            "first_imaging_train_from_equilibrium": True,
        },
        "heldout_t2": {
            "design_t2_s": 0.2,
            "heldout_t2_s": list(T2_HELD_OUT_S),
            "t1_s": T1_S,
            "b1_scales": list(B1_VALUES),
            "etl_values": list(ETLS),
            "phcor0_values": list(PHCOR_VALUES),
            "slice_z_grid_mm": [float(Z_SLICE_M[0] * 1e3), float(Z_SLICE_M[-1] * 1e3)],
            "slice_z_grid_count": N_SLICE,
            "metric": "At each echo, average complex signal over z in the nominal 1-mm slice (after Event geometry's mapped phase-gradient integration); take magnitude; report mean echoes 1-8 and mean final 3 echoes, then new/stock ratios.",
            "conditions": heldout,
        },
        "isolated_neighbor_mz_proxy": {
            "scope": "Each z band independently starts at equilibrium and receives one mapped imaging train; state is sampled at the final ADC center. It excludes navigator/preceding-slice history, simultaneous three-slice evolution, slice-profile overlap interactions, and scanner cross-talk.",
            "neighbor_centers_mm": [-2.8, 2.8],
            "band_half_width_mm": 0.5,
            "center_band_included_for_reference": True,
            "b1_scales": list(B1_VALUES),
            "etl_values": list(ETLS),
            "phcor0": 200,
            "t1_s": T1_S,
            "t2_s": 0.2,
            "metric": "Per-band mean Mz and mean (1-Mz) at final ADC center, after T1/T2 relaxation during the one train.",
            "conditions": neighbors,
        },
        "limits": [
            "The held-out T2 conditions were not used in RF-pair optimization, but the RF shape itself is selected/trained against B1, ETL, and phase settings; this is not an independent hardware validation.",
            "The neighbor calculation is a per-band single-train proxy. The slice bands do not share a history and are not evolved simultaneously.",
            "RF gain is area-normalized to stock as in the model; transmit B1 calibration remains inferred, not measured.",
        ],
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
