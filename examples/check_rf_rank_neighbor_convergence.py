"""Dense-grid convergence check for modeled neighbor-band magnetization.

Reuses the actual source-map/model/matrix routines from the RF train screen.
This writes only docs/rf_simulations_2026-10-17/neighbor_convergence.json.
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
from examples import simulate_rf_rank_trains as train  # noqa: E402

OUTDIR = ROOT / "docs/rf_simulations_2026-10-17"
TRAIN_JSON = OUTDIR / "trains.json"
CANDIDATE_JSON = OUTDIR / "candidates.json"
CANDIDATE_NPZ = OUTDIR / "candidates.npz"
STOCK_RF = ROOT / "scanner/utilities/rfstd44.seq"
GRIDS = (17, 65, 129, 257)
HIGH_GRIDS = (2048, 4096)
TARGET_IDS = (
    "current_paired_1332us",
    "vendor_5lobe_2000us",
    "slr_tbw2.60000_1332us",
    "slr_tbw3.55000_1332us",
)
CONDITION_KEYS = ("etl", "phcor", "initial_phase_deg", "b1", "b0_hz", "t2_s")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_candidate(records, candidate_id):
    found = [c for c in records if c["id"] == candidate_id]
    if len(found) != 1:
        raise ValueError(f"Expected one candidate {candidate_id}, found {len(found)}")
    return found[0]


def grid_positions(n: int, *, midpoint: bool = False) -> tuple[np.ndarray, np.ndarray]:
    if midpoint:
        f = (np.arange(n, dtype=np.float64) + 0.5) / n
        minus = -3.3 + f * 1.0
        plus = 2.3 + f * 1.0
    else:
        minus = np.linspace(-3.3, -2.3, n)
        plus = np.linspace(2.3, 3.3, n)
    return minus * 1e-3, plus * 1e-3


def state_mz(state: np.ndarray, n: int) -> tuple[float, float]:
    mz = state[:, :, 2].mean(axis=1)
    return float(np.mean(mz[:n])), float(np.mean(mz[n:]))


def calculate_condition(condition: dict, candidates: dict, bank, grid_n: int, *, midpoint: bool = False) -> dict:
    zminus, zplus = grid_positions(grid_n, midpoint=midpoint)
    z = np.concatenate((zminus, zplus))
    b1 = np.full(len(z), float(condition["b1"]))
    df = np.full(len(z), float(condition["b0_hz"]))
    etl = int(condition["etl"])
    phcor = int(condition["phcor"])
    t2 = float(condition["t2_s"])

    # Map once per duration. The 1.332 ms reference uses the stock 11 ms
    # schedule; the 2 ms vendor pulse uses its minimum mapped 12 ms ESP.
    models = {}
    for duration in (1332, 2000):
        it, led = train.mapped(etl, phcor, duration,
                               esp_ms=(11 if duration == 1332 else 12))
        model = train.make_model(it, led, z, b1, df, t2, ny=8)
        models[duration] = (model, it, led)

    results = {}
    stock = find_candidate(list(candidates.values()), "stock_3lobe_1332us")
    stock_duration = int(stock["duration_us"])
    stock_model = models[stock_duration][0]
    stock_ex = np.asarray(bank[stock["ex_key"]], dtype=np.float64)
    stock_ref = np.asarray(bank[stock["ref_key"]], dtype=np.float64)
    stock_state = train.run_matrices(
        train.matrices(stock_ex, stock_ref, stock_duration * 1e-6, stock_model),
        stock_model,
        float(condition["initial_phase_deg"]),
    )[1]
    stock_minus, stock_plus = state_mz(stock_state, grid_n)
    results[stock["id"]] = {
        "duration_us": stock_duration,
        "mapped_esp_ms": 11,
        "mean_mz_minus": stock_minus,
        "mean_mz_plus": stock_plus,
        "depletion_minus": 1.0 - stock_minus,
        "depletion_plus": 1.0 - stock_plus,
        "extra_loss_minus_vs_stock": 0.0,
        "extra_loss_plus_vs_stock": 0.0,
    }

    for candidate_id in TARGET_IDS:
        candidate = candidates[candidate_id]
        duration = int(candidate["duration_us"])
        model = models[duration][0]
        ex = np.asarray(bank[candidate["ex_key"]], dtype=np.float64)
        ref = np.asarray(bank[candidate["ref_key"]], dtype=np.float64)
        _, state = train.run_matrices(
            train.matrices(ex, ref, duration * 1e-6, model),
            model,
            float(condition["initial_phase_deg"]),
        )
        mzminus, mzplus = state_mz(state, grid_n)
        lossminus = 1.0 - mzminus
        lossplus = 1.0 - mzplus
        results[candidate_id] = {
            "duration_us": duration,
            "mapped_esp_ms": 11 if duration == 1332 else 12,
            "mean_mz_minus": mzminus,
            "mean_mz_plus": mzplus,
            "depletion_minus": lossminus,
            "depletion_plus": lossplus,
            "extra_loss_minus_vs_stock": lossminus - (1.0 - stock_minus),
            "extra_loss_plus_vs_stock": lossplus - (1.0 - stock_plus),
        }
    return results


def main() -> None:
    trains = json.loads(TRAIN_JSON.read_text(encoding="utf-8"))
    candidate_meta = json.loads(CANDIDATE_JSON.read_text(encoding="utf-8"))
    records = candidate_meta["candidates"]
    if isinstance(records, dict):
        records = [dict(id=k, **v) for k, v in records.items()]
    candidates = {c["id"]: c for c in records}
    for required in ("stock_3lobe_1332us",) + TARGET_IDS:
        if required not in candidates:
            raise KeyError(f"Candidate bank lacks {required}")
    train_cases = [c for c in trains["cases"] if c["id"] in TARGET_IDS]
    if not train_cases:
        raise ValueError("No requested candidate rows in trains.json")
    worst = max(train_cases, key=lambda c: float(c["max_extra_neighbor_loss"]))
    worst_condition = {k: worst[k] for k in CONDITION_KEYS}
    nominal_condition = {
        "etl": 32,
        "phcor": 200,
        "initial_phase_deg": 0.0,
        "b1": 1.0,
        "b0_hz": 0.0,
        "t2_s": 0.2,
    }
    conditions = [
        {"name": "worst_reported_17_point_extra_neighbor_loss", **worst_condition},
        {"name": "nominal_etl32_non_cpmg_b1_1_t2_200ms", **nominal_condition},
    ]
    bank = np.load(CANDIDATE_NPZ)
    current_train_helper = ROOT / "examples/simulate_rf_rank_trains.py"
    source_hash_comparison = {}
    for rel, path in {
        "scanner\\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl": ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl",
        "scanner\\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr": ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr",
        "scanner\\utilities\\rfstd44.seq": STOCK_RF,
        "docs\\rf_simulations_2026-10-17\\candidates.npz": CANDIDATE_NPZ,
        "docs\\rf_simulations_2026-10-17\\candidates.json": CANDIDATE_JSON,
        "examples\\simulate_rf_rank_trains.py": current_train_helper,
    }.items():
        recorded = trains["source_hashes"].get(rel)
        actual = sha(path)
        source_hash_comparison[rel.replace("\\", "/")] = {
            "train_report_sha256": recorded,
            "current_sha256": actual,
            "matches": recorded == actual,
        }
    core_hash_mismatches = [
        name for name, value in source_hash_comparison.items()
        if not name.endswith("simulate_rf_rank_trains.py") and not value["matches"]
    ]
    if core_hash_mismatches:
        raise RuntimeError(f"Inputs differ from trains.json provenance: {core_hash_mismatches}")
    rows = []
    high_resolution_rows = []
    all_extra = []
    max_grid_refinement_delta = 0.0
    for condition in conditions:
        previous = None
        for n in GRIDS:
            print(json.dumps({"condition": condition["name"], "points_per_band": n, "stage": "start"}), flush=True)
            values = calculate_condition(condition, candidates, bank, n)
            rows.append({"condition": condition, "points_per_band": n, "results": values})
            extras = [
                abs(v[key])
                for candidate_id, v in values.items() if candidate_id != "stock_3lobe_1332us"
                for key in ("extra_loss_minus_vs_stock", "extra_loss_plus_vs_stock")
            ]
            all_extra.extend(extras)
            if previous is not None:
                for candidate_id, value in values.items():
                    old = previous[candidate_id]
                    for key in ("mean_mz_minus", "mean_mz_plus", "extra_loss_minus_vs_stock", "extra_loss_plus_vs_stock"):
                        max_grid_refinement_delta = max(max_grid_refinement_delta, abs(value[key] - old[key]))
            previous = values
            print(json.dumps({"condition": condition["name"], "points_per_band": n, "stage": "done"}), flush=True)

    for condition in conditions:
        previous = None
        for n in HIGH_GRIDS:
            print(json.dumps({"condition": condition["name"], "points_per_band": n,
                              "grid_type": "cell_midpoint", "stage": "start"}), flush=True)
            values = calculate_condition(condition, candidates, bank, n, midpoint=True)
            high_resolution_rows.append({"condition": condition, "points_per_band": n,
                                         "grid_type": "cell_midpoint", "results": values})
            if previous is not None:
                high_resolution_rows[-1]["max_abs_change_vs_previous_midpoint_grid"] = max(
                    abs(values[candidate_id][key] - previous[candidate_id][key])
                    for candidate_id in values
                    for key in ("mean_mz_minus", "mean_mz_plus", "extra_loss_minus_vs_stock", "extra_loss_plus_vs_stock")
                    if not (candidate_id == "stock_3lobe_1332us" and key.startswith("extra_loss"))
                )
            previous = values
            print(json.dumps({"condition": condition["name"], "points_per_band": n,
                              "grid_type": "cell_midpoint", "stage": "done"}), flush=True)

    grid_convergence = []
    for condition in conditions:
        selected_rows = [r for r in rows if r["condition"]["name"] == condition["name"]]
        selected_rows.sort(key=lambda r: r["points_per_band"])
        for candidate_id in ["stock_3lobe_1332us", *TARGET_IDS]:
            metrics = ("mean_mz_minus", "mean_mz_plus", "extra_loss_minus_vs_stock", "extra_loss_plus_vs_stock")
            curves = {
                metric: [float(r["results"][candidate_id][metric]) for r in selected_rows]
                for metric in metrics
            }
            adjacent = {
                metric: [float(b - a) for a, b in zip(values[:-1], values[1:])]
                for metric, values in curves.items()
            }
            high_grid_delta = max(
                abs(curves[metric][-1] - curves[metric][-2])
                for metric in metrics
                if not metric.startswith("extra_loss") or candidate_id != "stock_3lobe_1332us"
            )
            grid_convergence.append({
                "condition_name": condition["name"],
                "candidate_id": candidate_id,
                "points_per_band": [r["points_per_band"] for r in selected_rows],
                "curves": curves,
                "adjacent_grid_deltas": adjacent,
                "max_abs_129_to_257_delta": float(high_grid_delta),
                "max_abs_17_to_257_mz_delta": float(max(
                    abs(curves[metric][-1] - curves[metric][0])
                    for metric in ("mean_mz_minus", "mean_mz_plus")
                )),
                "high_grid_converged_to_0.001_mean_mz_or_loss": bool(high_grid_delta < 0.001),
            })
    max_129_to_257_delta = max(r["max_abs_129_to_257_delta"] for r in grid_convergence)
    high_midpoint_delta = max(
        abs(high_resolution_rows[i + 1]["results"][candidate_id][key]
            - high_resolution_rows[i]["results"][candidate_id][key])
        for i in (0, 2)
        for candidate_id in high_resolution_rows[i]["results"]
        for key in ("mean_mz_minus", "mean_mz_plus", "extra_loss_minus_vs_stock", "extra_loss_plus_vs_stock")
        if not (candidate_id == "stock_3lobe_1332us" and key.startswith("extra_loss"))
    )

    report = {
        "status": "source-model numerical convergence check; not scanner qualification",
        "method": "Recomputed final-ADC mean Mz in two isolated neighbor bands using the actual mapped PPL schedules and RF matrices. Same ETL/phase/B1/B0/T2 for candidates and stock baseline; each run starts from equilibrium.",
        "inputs": {
            "train_report": str(TRAIN_JSON.relative_to(ROOT)).replace("\\", "/"),
            "train_report_sha256": sha(TRAIN_JSON),
            "candidate_manifest": str(CANDIDATE_JSON.relative_to(ROOT)).replace("\\", "/"),
            "candidate_manifest_sha256": sha(CANDIDATE_JSON),
            "candidate_samples": str(CANDIDATE_NPZ.relative_to(ROOT)).replace("\\", "/"),
            "candidate_samples_sha256": sha(CANDIDATE_NPZ),
            "stock_rf_library": str(STOCK_RF.relative_to(ROOT)).replace("\\", "/"),
            "stock_rf_library_sha256": sha(STOCK_RF),
            "candidate_source_hashes": trains["source_hashes"],
            "candidate_ids": ["stock_3lobe_1332us", *TARGET_IDS],
            "grid_points_per_band": list(GRIDS),
            "neighbor_bands_mm": [[-3.3, -2.3], [2.3, 3.3]],
            "phase_voxel_points": 8,
            "gradient_latency_us": 60,
            "generic_t1_s": 3.0,
            "schedule": {"stock_1332_us_esp_ms": 11, "vendor_2000_us_esp_ms": 12},
            "model_functions": [
                "examples/simulate_rf_rank_trains.py:mapped",
                "examples/simulate_rf_rank_trains.py:make_model",
                "examples/simulate_rf_rank_trains.py:matrices",
                "examples/simulate_rf_rank_trains.py:run_matrices",
            ],
            "current_train_helper_sha256": sha(current_train_helper),
            "train_report_source_hash_comparison": source_hash_comparison,
            "non_helper_source_hashes_match_train_report": not bool(core_hash_mismatches),
        },
        "condition_selection": {
            "source": "max(max(extra-loss minus, extra-loss plus)) among the requested four candidates in trains.json at its original 17 points/band",
            "candidate_id": worst["id"],
            "source_report_row": worst,
            "selected_worst_condition": worst_condition,
            "nominal_condition": nominal_condition,
        },
        "rows": rows,
        "high_resolution_midpoint_rows": high_resolution_rows,
        "convergence_summary": {
            "maximum_adjacent_grid_change_in_any_mean_mz_or_extra_loss": max_grid_refinement_delta,
            "maximum_129_to_257_change_in_any_mean_mz_or_extra_loss": max_129_to_257_delta,
            "maximum_absolute_candidate_extra_loss_across_conditions_grids_bands": max(all_extra),
            "maximum_positive_candidate_extra_loss_across_conditions_grids_bands": max(
                max(0.0, v[key])
                for row in rows for cid, v in row["results"].items() if cid != "stock_3lobe_1332us"
                for key in ("extra_loss_minus_vs_stock", "extra_loss_plus_vs_stock")
            ),
            "maximum_candidate_mz_change_between_17_and_257_points_per_band": max(
                abs(rows[i + 3]["results"][cid][key] - rows[i]["results"][cid][key])
                for i in (0, 4)
                for cid in rows[i]["results"]
                for key in ("mean_mz_minus", "mean_mz_plus")
            ),
            "all_candidates_within_0.001_on_129_to_257_refinement": all(
                r["high_grid_converged_to_0.001_mean_mz_or_loss"] for r in grid_convergence
            ),
            "maximum_2048_to_4096_midpoint_change_in_any_mean_mz_or_extra_loss": high_midpoint_delta,
            "all_candidates_within_0.001_on_2048_to_4096_midpoint_refinement": bool(high_midpoint_delta < 0.001),
        },
        "grid_convergence_by_candidate": grid_convergence,
        "limitations": [
            "Two neighbor bands are simulated separately as spatial samples in one mapped single-slice train; there is no simultaneous multi-slice RF-history or slice-stack propagation.",
            "The 2 ms vendor candidate uses its source-valid 12 ms ESP, while stock and short candidates use 11 ms; differences include the schedule/T2 effect.",
            "RF waveforms use each candidate's independently area-normalized real-AM model calibration; hardware transmit gain and actual flip angle are unmeasured.",
            "Generic T1/T2, no measured B0/B1 maps, CHESS, diffusion attenuation, motion, or scanner RF-chain response.",
        ],
    }
    out = OUTDIR / "neighbor_convergence.json"
    out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"wrote": str(out.relative_to(ROOT)), "rows": len(rows), "summary": report["convergence_summary"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
