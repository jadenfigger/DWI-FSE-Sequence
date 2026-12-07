"""High-density midpoint quadrature for worst-case RF-train comparisons."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.simulate_rf_rank_trains import (
    OUT, PPL, PPR, STOCK, mapped, make_model, matrices, run_matrices,
)

TRAIN_PATH = OUT / "trains.json"
OUT_PATH = OUT / "slice_convergence.json"
IDS = ["current_paired_1332us", "vendor_5lobe_2000us",
       "slr_tbw2.60000_1332us", "slr_tbw3.55000_1332us"]
INITIAL_Z_COUNTS = (512, 1024, 2048, 4096)
MAX_Z_COUNT = 8192


def complex_records(values):
    return [[float(v.real), float(v.imag)] for v in values]


def run_one(ex, ref, etl, phcor, duration, esp_ms, initial, b1, b0, t2, z):
    n = len(z)
    it, led = mapped(etl, phcor, duration, esp_ms=esp_ms)
    model = make_model(it, led, z, np.full(n, b1), np.full(n, b0), t2, ny=8)
    adc, _ = run_matrices(matrices(ex, ref, duration * 1e-6, model),
                          model, initial)
    signal = adc.mean(axis=1)
    return dict(late_mean=float(np.abs(signal[-3:]).mean()),
                echo_complex=complex_records(signal))


def ratios_for(candidate, stock11, stock12):
    values = dict(candidate_late_mean=candidate["late_mean"],
                  stock_esp11_late_mean=stock11["late_mean"],
                  ratio_vs_stock_esp11=candidate["late_mean"] / stock11["late_mean"]
                  if stock11["late_mean"] > 1e-12 else None,
                  candidate_echo_complex=candidate["echo_complex"],
                  stock_esp11_echo_complex=stock11["echo_complex"])
    if stock12 is not None:
        values.update(stock_esp12_late_mean=stock12["late_mean"],
                      ratio_vs_stock_esp12=candidate["late_mean"] / stock12["late_mean"]
                      if stock12["late_mean"] > 1e-12 else None,
                      stock_esp12_echo_complex=stock12["echo_complex"])
    else:
        values.update(stock_esp12_late_mean=None, ratio_vs_stock_esp12=None,
                      stock_esp12_echo_complex=None)
    return values


def converged(a, b, signal_keys, ratio_keys):
    """Signal means meet abs+relative criteria; dimensionless ratios meet relative criteria."""
    for key in signal_keys:
        x, y = a[key], b[key]
        if x is None or y is None:
            continue
        diff = abs(y - x)
        if diff >= 1e-5 or diff / max(abs(y), 1e-12) >= .01:
            return False
    for key in ratio_keys:
        x, y = a[key], b[key]
        if x is None or y is None:
            continue
        if abs(y - x) / max(abs(y), 1e-12) >= .01:
            return False
    return True


def main():
    trains = json.loads(TRAIN_PATH.read_text())
    metadata = json.loads((OUT / "candidates.json").read_text())
    candidates = metadata["candidates"]
    if isinstance(candidates, dict):
        candidates = [dict(id=k, **v) for k, v in candidates.items()]
    by_id = {c["id"]: c for c in candidates}
    bank = np.load(OUT / "candidates.npz")
    stock = by_id["stock_3lobe_1332us"]
    stock_ex = bank[stock["ex_key"]].astype(float)
    stock_ref = bank[stock["ref_key"]].astype(float)
    rows = []
    for cid in IDS:
        matching = [r for r in trains["cases"] if r["id"] == cid]
        if not matching:
            raise ValueError(f"No train rows for {cid}")
        worst = min(matching, key=lambda r: r["late_mean_over_stock"])
        cand = by_id[cid]
        duration = int(cand["duration_us"])
        candidate_esp = 12 if duration == 2000 else 11
        cex = bank[cand["ex_key"]].astype(float)
        cref = bank[cand["ref_key"]].astype(float)
        condition = dict(etl=worst["etl"], phcor0=worst["phcor"],
                         initial_phase_deg=worst["initial_phase_deg"],
                         b1=worst["b1"], b0_hz=worst["b0_hz"], t2_s=worst["t2_s"])
        grids = []
        counts = list(INITIAL_Z_COUNTS)
        done = False
        for n_z in counts:
            # Midpoint quadrature avoids endpoint weighting and reduces coherent
            # spatial aliasing relative to the original 65-point endpoint grid.
            z = (((np.arange(n_z) + .5) / n_z) - .5) * 1e-3
            candidate_result = run_one(cex, cref, condition["etl"], condition["phcor0"],
                                       duration, candidate_esp, condition["initial_phase_deg"],
                                       condition["b1"], condition["b0_hz"], condition["t2_s"], z)
            stock11 = run_one(stock_ex, stock_ref, condition["etl"], condition["phcor0"],
                              1332, 11, condition["initial_phase_deg"], condition["b1"],
                              condition["b0_hz"], condition["t2_s"], z)
            stock12 = None
            if duration == 2000:
                stock12 = run_one(stock_ex, stock_ref, condition["etl"], condition["phcor0"],
                                  1332, 12, condition["initial_phase_deg"], condition["b1"],
                                  condition["b0_hz"], condition["t2_s"], z)
            values = ratios_for(candidate_result, stock11, stock12)
            grid_row = dict(z_points=n_z, quadrature="uniform midpoint on [-0.5, +0.5] mm",
                            **values)
            if grids:
                prev = grids[-1]
                for metric in ("candidate_late_mean", "stock_esp11_late_mean",
                               "ratio_vs_stock_esp11", "stock_esp12_late_mean",
                               "ratio_vs_stock_esp12"):
                    x, y = prev.get(metric), grid_row.get(metric)
                    grid_row[metric + "_abs_delta_vs_previous"] = (
                        abs(y-x) if x is not None and y is not None else None)
                    grid_row[metric + "_relative_delta_vs_previous"] = (
                        abs(y-x)/max(abs(y), 1e-12)
                        if x is not None and y is not None else None)
                signal_keys = ["candidate_late_mean", "stock_esp11_late_mean"]
                ratio_keys = ["ratio_vs_stock_esp11"]
                if duration == 2000:
                    signal_keys.append("stock_esp12_late_mean")
                    ratio_keys.append("ratio_vs_stock_esp12")
                pair_ok = converged(prev, grid_row, signal_keys, ratio_keys)
                grid_row["doubling_meets_tolerance"] = pair_ok
                # The independent phase-budget bound is ~600 cycles, so the
                # required high-resolution check is specifically 2048→4096.
                if n_z == 4096:
                    done = pair_ok
            else:
                grid_row["doubling_meets_tolerance"] = None
                grid_row["consecutive_doublings_meeting_tolerance"] = 0
            grids.append(grid_row)
        if not done:
            n_z = MAX_Z_COUNT
            z = (((np.arange(n_z) + .5) / n_z) - .5) * 1e-3
            candidate_result = run_one(cex, cref, condition["etl"], condition["phcor0"],
                                       duration, candidate_esp, condition["initial_phase_deg"],
                                       condition["b1"], condition["b0_hz"], condition["t2_s"], z)
            stock11 = run_one(stock_ex, stock_ref, condition["etl"], condition["phcor0"],
                              1332, 11, condition["initial_phase_deg"], condition["b1"],
                              condition["b0_hz"], condition["t2_s"], z)
            stock12 = None
            if duration == 2000:
                stock12 = run_one(stock_ex, stock_ref, condition["etl"], condition["phcor0"],
                                  1332, 12, condition["initial_phase_deg"], condition["b1"],
                                  condition["b0_hz"], condition["t2_s"], z)
            values = ratios_for(candidate_result, stock11, stock12)
            prev = grids[-1]
            grid_row = dict(z_points=n_z, quadrature="uniform midpoint on [-0.5, +0.5] mm",
                            **values)
            for metric in ("candidate_late_mean", "stock_esp11_late_mean",
                           "ratio_vs_stock_esp11", "stock_esp12_late_mean",
                           "ratio_vs_stock_esp12"):
                x, y = prev.get(metric), grid_row.get(metric)
                grid_row[metric + "_abs_delta_vs_previous"] = (
                    abs(y-x) if x is not None and y is not None else None)
                grid_row[metric + "_relative_delta_vs_previous"] = (
                    abs(y-x)/max(abs(y), 1e-12)
                    if x is not None and y is not None else None)
            signal_keys = ["candidate_late_mean", "stock_esp11_late_mean"]
            ratio_keys = ["ratio_vs_stock_esp11"]
            if duration == 2000:
                signal_keys.append("stock_esp12_late_mean")
                ratio_keys.append("ratio_vs_stock_esp12")
            pair_ok = converged(prev, grid_row, signal_keys, ratio_keys)
            grid_row["doubling_meets_tolerance"] = pair_ok
            grids.append(grid_row)
            done = pair_ok
        rows.append(dict(
            id=cid,
            selected_worst_train_condition={**condition,
                "duration_us": duration, "candidate_esp_ms": candidate_esp,
                "train_report_late_ratio_vs_native_stock": worst["late_mean_over_stock"]},
            convergence_tolerance={"signal_mean_absolute_delta": "<1e-5",
                                   "signal_mean_relative_delta": "<1%",
                                   "dimensionless_ratio_relative_delta": "<1%",
            "required_final_doubling": "2048 to 4096, because conservative phase-budget bound is approximately 600 cycles"},
            converged_within_8192=done, grids=grids))
        print(json.dumps(dict(id=cid, grids=[(g["z_points"],
            g["candidate_late_mean"], g["ratio_vs_stock_esp11"],
            g["ratio_vs_stock_esp12"], g["doubling_meets_tolerance"])
            for g in grids])), flush=True)

    result = dict(
        scope=("Worst candidate late-ratio condition selected from trains.json; "
               "recomputed using uniform midpoint quadrature through the 1-mm slice. "
               "Stock baselines are evaluated at ESP 11 ms (protocol comparison) and, "
               "for the 2-ms candidate, ESP 12 ms (pulse-matched comparison)."),
        convergence_method={"z_counts": INITIAL_Z_COUNTS + (MAX_Z_COUNT,),
            "quadrature": "uniform midpoint; no endpoint samples",
            "stopping_rule": "refine at least through 2048→4096; signal means require <1e-5 absolute and <1% relative change, dimensionless ratios require <1% relative change; use 8192 if this fails"},
        input_hashes={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in (TRAIN_PATH, OUT/'candidates.json', OUT/'candidates.npz',
                                PPL, PPR, STOCK, Path(__file__))},
        rows=rows,
        limitations=[
            "This is the same source-mapped reduced Bloch model, not scanner data.",
            "Only each candidate's worst train-report condition is refined; this does not establish convergence for all conditions.",
            "The original train report uses a 65-point endpoint grid; the reported high-density midpoint results supersede its spatial averages at these cases.",
        ])
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"output": str(OUT_PATH), "rows": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
