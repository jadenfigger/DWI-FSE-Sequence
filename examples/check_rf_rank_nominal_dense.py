"""Dense nominal-slice convergence check for selected RF train candidates.

Uses the mapped 1.332-ms/ESP11 and 2-ms/ESP12 v1.84 schedules. It does not
modify any scanner or candidate waveform asset.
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

from examples import simulate_rf_rank_trains as train  # noqa: E402

OUTDIR = ROOT / "docs/rf_simulations_2026-10-17"
OUTPUT = OUTDIR / "nominal_dense.json"
CANDIDATE_JSON = OUTDIR / "candidates.json"
CANDIDATE_NPZ = OUTDIR / "candidates.npz"
PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
PPR = PPL.with_suffix(".ppr")
STOCK_RF = ROOT / "scanner/utilities/rfstd44.seq"
ETLS = (8, 16, 32)
T2_VALUES = (0.08, 0.2)
B1_VALUES = (0.8, 1.0, 1.2)
CANDIDATE_IDS = (
    "stock_3lobe_1332us",
    "current_paired_1332us",
    "vendor_5lobe_2000us",
    "slr_tbw2.60000_1332us",
)
PHCOR = 200
INITIAL_PHASE_DEG = 0.0
NY = 8
NOMINAL_Z_MM = (-0.5, 0.5)
GRID_SIZES = (1024, 2048, 4096)
RELATIVE_CHANGE_THRESHOLD = 0.01
ABSOLUTE_CHANGE_THRESHOLD = 1e-5


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def midpoint_grid(n: int) -> np.ndarray:
    # Midpoint quadrature on the nominal 1-mm slice, in metres.
    width_m = (NOMINAL_Z_MM[1] - NOMINAL_Z_MM[0]) * 1e-3
    return (NOMINAL_Z_MM[0] * 1e-3
            + (np.arange(n, dtype=np.float64) + 0.5) * width_m / n)


def make_model_for_grid(etl: int, duration_us: int, t2_s: float, n: int):
    it, led = train.mapped(etl, PHCOR, duration_us,
                           esp_ms=11 if duration_us == 1332 else 12)
    z = midpoint_grid(n)
    # Three B1 conditions are concatenated into a single vectorized Bloch call.
    z_all = np.tile(z, len(B1_VALUES))
    b1_all = np.repeat(np.asarray(B1_VALUES, dtype=np.float64), n)
    df_all = np.zeros_like(b1_all)
    model = train.make_model(it, led, z_all, b1_all, df_all, t2_s, ny=NY)
    return it, led, model


def evaluate_candidate(candidate: dict, bank, model: dict, n: int,
                       rotations=None) -> dict:
    duration_us = int(candidate["duration_us"])
    ex = np.asarray(bank[candidate["ex_key"]], dtype=np.float64)
    ref = np.asarray(bank[candidate["ref_key"]], dtype=np.float64)
    rots = (train.matrices(ex, ref, duration_us * 1e-6, model)
            if rotations is None else rotations)
    adc, _ = train.run_matrices(rots, model, INITIAL_PHASE_DEG)
    rows = []
    for i, b1 in enumerate(B1_VALUES):
        signal = np.mean(adc[:, i * n:(i + 1) * n], axis=1)
        mag = np.abs(signal)
        early = float(np.mean(mag[:min(8, len(mag))]))
        late = float(np.mean(mag[-3:]))
        row = {
            "b1_scale": b1,
            "echo_coherent_complex": [[float(v.real), float(v.imag)] for v in signal],
            "echo_coherent_magnitude": [float(v) for v in mag],
            "early_echoes_1_through_8_mean": early,
            "late_final_3_echoes_mean": late,
        }
        rows.append(row)
    return {
        "id": candidate["id"],
        "duration_us": duration_us,
        "mapped_esp_ms": 11 if duration_us == 1332 else 12,
        "grid_n": n,
        "by_b1": rows,
    }


def convergence_delta(coarse: dict, fine: dict) -> dict:
    def flatten(data):
        found = {}
        for row in data["cases"]:
            for candidate in [row["stock_baseline"], *row["candidates"]]:
                key = (row["etl"], row["t2_s"], candidate["id"])
                found[key] = candidate
        return found

    cands = flatten(coarse)
    fands = flatten(fine)
    checks = []
    for key in sorted(cands):
        if key not in fands:
            raise AssertionError(f"Convergence grids have unmatched case {key}")
        cid = key[2]
        c_by = {r["b1_scale"]: r for r in cands[key]["by_b1"]}
        f_by = {r["b1_scale"]: r for r in fands[key]["by_b1"]}
        for b1 in B1_VALUES:
            for metric in ("early_echoes_1_through_8_mean", "late_final_3_echoes_mean"):
                a = float(c_by[b1][metric]); b = float(f_by[b1][metric])
                absolute = abs(b - a)
                relative = absolute / max(abs(b), 1e-15)
                checks.append({
                    "candidate": cid, "b1_scale": b1, "metric": metric,
                    "coarse": a, "fine": b,
                    "absolute_change": absolute,
                    "relative_change": relative,
                    "exceeds_absolute_threshold": absolute > ABSOLUTE_CHANGE_THRESHOLD,
                    "exceeds_relative_threshold": relative > RELATIVE_CHANGE_THRESHOLD,
                    "requires_4096_by_both_thresholds": (
                        absolute > ABSOLUTE_CHANGE_THRESHOLD and
                        relative > RELATIVE_CHANGE_THRESHOLD
                    ),
                })
    return {
        "from_n": coarse["grid_n"], "to_n": fine["grid_n"],
        "relative_threshold": RELATIVE_CHANGE_THRESHOLD,
        "absolute_threshold": ABSOLUTE_CHANGE_THRESHOLD,
        "maximum_absolute_change": max(r["absolute_change"] for r in checks),
        "maximum_relative_change": max(r["relative_change"] for r in checks),
        "checks_requiring_finer_grid": [r for r in checks if r["requires_4096_by_both_thresholds"]],
        "checks": checks,
    }


def run_grid(n: int, metadata: dict, bank) -> list[dict]:
    candidates = {c["id"]: c for c in metadata["candidates"]}
    rows = []
    for t2 in T2_VALUES:
        for etl in ETLS:
            stock_row = None
            for duration in (1332, 2000):
                _, _, model = make_model_for_grid(etl, duration, t2, n)
                present = [candidates[cid] for cid in CANDIDATE_IDS
                           if int(candidates[cid]["duration_us"]) == duration]
                evaluated = {}
                for candidate in present:
                    cid = candidate["id"]
                    evaluated[cid] = evaluate_candidate(
                        candidate, bank, model, n,
                    )
                if duration == 2000:
                    # Ratios are always against the mapped stock baseline on
                    # the 1332-us/ESP11 schedule, with the same ETL/T2/B1.
                    if stock_row is None:
                        raise AssertionError("Stock baseline must be evaluated on the 1332-us schedule first")
                    stock_for_ratio = stock_row
                else:
                    stock_row = evaluated["stock_3lobe_1332us"]
                    stock_for_ratio = stock_row
                for cid, row in evaluated.items():
                    stock_by_b1 = {r["b1_scale"]: r for r in stock_for_ratio["by_b1"]}
                    for point in row["by_b1"]:
                        base = stock_by_b1[point["b1_scale"]]
                        point["early_ratio_to_stock"] = (
                            point["early_echoes_1_through_8_mean"] /
                            base["early_echoes_1_through_8_mean"]
                        )
                        point["late_ratio_to_stock"] = (
                            point["late_final_3_echoes_mean"] /
                            base["late_final_3_echoes_mean"]
                        )
                rows.append({
                    "etl": etl, "phcor0": PHCOR, "initial_excitation_phase_deg": INITIAL_PHASE_DEG,
                    "t2_s": t2, "duration_us": duration,
                    "mapped_esp_ms": 11 if duration == 1332 else 12,
                    "grid_n": n,
                    "stock_baseline": stock_for_ratio,
                    "candidates": [evaluated[cid] for cid in CANDIDATE_IDS
                                   if cid in evaluated and cid != "stock_3lobe_1332us"],
                })
            print(json.dumps({"grid_n": n, "t2_s": t2, "etl": etl, "done": True}), flush=True)
    return rows


def main() -> dict:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    metadata = json.loads(CANDIDATE_JSON.read_text(encoding="utf-8"))
    bank = np.load(CANDIDATE_NPZ)
    absent = set(CANDIDATE_IDS) - {c["id"] for c in metadata["candidates"]}
    if absent:
        raise ValueError(f"Missing expected candidate IDs: {sorted(absent)}")

    grids = {}
    for n in GRID_SIZES[:2]:
        grids[n] = run_grid(n, metadata, bank)
    coarse = {"grid_n": GRID_SIZES[0], "cases": grids[GRID_SIZES[0]]}
    fine = {"grid_n": GRID_SIZES[1], "cases": grids[GRID_SIZES[1]]}
    deltas = convergence_delta(coarse, fine)
    # Always evaluate 4096: the source-mapped ETL32 phase budget approaches
    # 600 cycles, so 1024/2048 alone is not a conservative aliasing check.
    grids[GRID_SIZES[2]] = run_grid(GRID_SIZES[2], metadata, bank)
    selected_n = GRID_SIZES[2]
    finer = {"grid_n": GRID_SIZES[2], "cases": grids[GRID_SIZES[2]]}
    deltas["n2048_to_4096"] = convergence_delta(fine, finer)

    chosen_rows = grids[selected_n]
    result = {
        "scope": "Dense midpoint quadrature on the nominal 1-mm slice; first imaging train with source-mapped timing, not scanner qualification.",
        "inputs": {
            "candidate_json_sha256": sha(CANDIDATE_JSON),
            "candidate_npz_sha256": sha(CANDIDATE_NPZ),
            "ppl_sha256": sha(PPL), "ppr_sha256": sha(PPR),
            "stock_library_sha256": sha(STOCK_RF),
            "simulator_sha256": sha(Path(__file__)),
        },
        "conditions": {
            "candidate_ids": list(CANDIDATE_IDS),
            "etl": list(ETLS), "phcor0": PHCOR,
            "initial_excitation_phase_deg": INITIAL_PHASE_DEG,
            "b1_scales": list(B1_VALUES), "b0_hz": 0,
            "t1_s": 3.0, "t2_s": list(T2_VALUES), "phase_voxel_points": NY,
            "z_interval_mm": list(NOMINAL_Z_MM), "quadrature": "equally spaced midpoint grid",
            "grid_sizes_attempted": list(grids.keys()),
            "selected_grid_n": selected_n,
            "timing": {"stock_current_pair_slr_short": "rfnum1 / 1332 us / ESP 11 ms",
                       "vendor_five_lobe": "rfnum4 / 2000 us / ESP 12 ms"},
            "mapped_protocol": "actual PPL/PPR source schedules via map_events, shot 2 first imaging train, phase encoding retained, gradient latency 60 us",
        },
        "metric": "For each echo, coherent complex average across z in [-0.5,+0.5] mm (with 8-point phase-axis voxel integration); take magnitude; average echoes 1-8 and the final three echoes.",
        "convergence": deltas,
        "cases": chosen_rows,
        "limitations": [
            "The 2000-us vendor five-lobe option uses the actual ESP12 schedule; its comparison with the ESP11 stock baseline therefore includes the timing change.",
            "No adjacent-slice propagation, navigator history, measured B1/B0 maps, transmit-chain response, or SAR model.",
            "RF calibration is the stock-area-inferred model calibration, not a measured scanner calibration.",
        ],
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT), "selected_grid_n": selected_n,
                      "convergence": {k: v for k, v in deltas.items() if k != "checks"},
                      "case_count": len(chosen_rows)}, indent=2), flush=True)
    return result


if __name__ == "__main__":
    main()
