"""Matched-ESP stock controls and spatial convergence checks for RF ranking.

This is a separate artifact from simulate_rf_rank_trains.py: it runs the
1332-us stock pulse at ESP=12 ms so longer-pulse candidates can be compared
against a timing-matched baseline, and checks phase-voxel quadrature.
"""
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
from dwfse.ppl.ledger import adc_middle_times

OUT_FILE = OUT / "controls.json"


def get_bank():
    metadata = json.loads((OUT / "candidates.json").read_text())
    candidates = metadata["candidates"]
    if isinstance(candidates, dict):
        candidates = [dict(id=k, **v) for k, v in candidates.items()]
    bank = np.load(OUT / "candidates.npz")
    by_id = {item["id"]: item for item in candidates}
    return candidates, bank, by_id


def metrics_row(candidate_id, etl, phcor, initial, b1, b0, t2, signal, state):
    amps = np.abs(signal)
    row = dict(
        id=candidate_id, etl=etl, phcor=phcor,
        initial_phase_deg=initial, b1=b1, b0_hz=b0, t2_s=t2,
        early_mean=float(amps[:min(8, etl)].mean()),
        late_mean=float(amps[-3:].mean()),
        train_rms=float(np.sqrt(np.mean(amps**2))),
        signal_complex=[[float(v.real), float(v.imag)] for v in signal],
        neighbor_loss_minus=float(np.mean(1-state[65:82,:,2].mean(axis=1))),
        neighbor_loss_plus=float(np.mean(1-state[82:,:,2].mean(axis=1))),
    )
    return row


def run_matched_control(candidates, bank):
    base = candidates["stock_3lobe_1332us"]
    ex = bank[base["ex_key"]].astype(float)
    ref = bank[base["ref_key"]].astype(float)
    z0 = np.r_[np.linspace(-.5, .5, 65),
               np.linspace(-3.3, -2.3, 17),
               np.linspace(2.3, 3.3, 17)] * 1e-3
    conds = [(b, d) for b in (.8, 1., 1.2) for d in (-200., 0., 200.)]
    z = np.tile(z0, len(conds))
    b1v = np.repeat([c[0] for c in conds], len(z0))
    dfv = np.repeat([c[1] for c in conds], len(z0))
    rows, timing = [], []
    for t2 in (.08, .2):
        for etl in (8, 16, 32):
            for phcor in (0, 200):
                it, led = mapped(etl, phcor, 1332, esp_ms=12)
                model = make_model(it, led, z, b1v, dfv, t2)
                rots = matrices(ex, ref, 1332e-6, model)
                if t2 == .08:
                    adc_t = np.array([t for _, t in adc_middle_times(it, led)])
                    timing.append(dict(etl=etl, phcor=phcor,
                                       echo_spacing_us=np.diff(adc_t).tolist(),
                                       esp_ms=12))
                for initial in (0., 45., 90.):
                    adc, state = run_matrices(rots, model, initial)
                    for ci, (b, d) in enumerate(conds):
                        sl = slice(ci * len(z0), (ci + 1) * len(z0))
                        signal = adc[:, sl][:, :65].mean(axis=1)
                        rows.append(metrics_row(
                            "stock_3lobe_1332us_esp12", etl, phcor,
                            initial, b, d, t2, signal, state[sl]
                        ))
    return rows, timing


def convergence(candidates, bank):
    # One deliberately difficult crossed condition. Compare each grid to ny=64
    # using the full complex echo vector and final-three-echo magnitude mean.
    ids = ["stock_3lobe_1332us", "vendor_5lobe_2000us",
           "slr_tbw2.60000_1332us"]
    z = np.linspace(-.5, .5, 65) * 1e-3
    output = []
    for cid in ids:
        candidate = candidates[cid]
        duration = int(candidate["duration_us"])
        for ny in (8, 16, 32, 64):
            it, led = mapped(32, 200, duration,
                             esp_ms=12 if duration == 2000 else 11)
            model = make_model(it, led, z, np.full(len(z), .8),
                                np.full(len(z), 200.), .08, ny=ny)
            ex = bank[candidate["ex_key"]].astype(float)
            ref = bank[candidate["ref_key"]].astype(float)
            adc, _ = run_matrices(matrices(ex, ref, duration * 1e-6, model),
                                  model, 45.)
            signal = adc.mean(axis=1)
            output.append(dict(id=cid, duration_us=duration, esp_ms=12 if duration == 2000 else 11,
                               etl=32, phcor=200, initial_phase_deg=45,
                               b1=.8, b0_hz=200, t2_s=.08, phase_voxel_points=ny,
                               echo_complex=[[float(v.real), float(v.imag)] for v in signal],
                               final_three_mean=float(np.abs(signal[-3:]).mean())))
    refs = {cid: next(row for row in output if row["id"] == cid and
                      row["phase_voxel_points"] == 64) for cid in ids}
    for row in output:
        ref = refs[row["id"]]
        a = np.array([complex(*v) for v in row["echo_complex"]])
        b = np.array([complex(*v) for v in ref["echo_complex"]])
        row["max_abs_complex_echo_error_vs_ny64"] = float(np.max(np.abs(a-b)))
        row["late_mean_abs_error_vs_ny64"] = abs(row["final_three_mean"] - ref["final_three_mean"])
        row["late_mean_relative_error_vs_ny64"] = (
            row["late_mean_abs_error_vs_ny64"] / ref["final_three_mean"]
            if ref["final_three_mean"] > 1e-12 else None
        )
    return output


def main():
    candidates, bank, by_id = get_bank()
    rows, timing = run_matched_control(by_id, bank)
    result = dict(
        scope=("Matched ESP=12 ms stock 3-lobe control for 2-ms RF candidates, "
               "plus a phase-voxel convergence check. Source-model screening only."),
        conditions=dict(etls=[8, 16, 32], phcor0=[0, 200],
                        initial_phase_deg=[0, 45, 90], b1=[.8, 1., 1.2],
                        b0_hz=[-200, 0, 200], t1_s=3., t2_s=[.08, .2],
                        z_in_slice_points=65, neighbor_points_each=17,
                        matched_control_esp_ms=12, grad_latency_us=60),
        source_hashes={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in (PPL, PPR, STOCK, OUT/'candidates.npz',
                                 OUT/'candidates.json', Path(__file__))},
        timing=timing, matched_stock_control_rows=rows,
        convergence=convergence(by_id, bank),
        limitations=[
            "Each pulse role is independently area-calibrated in the model; physical transmitter headroom is unmeasured.",
            "No scanner qualification, diffusion-induced phase dispersion, or full repeated multislice history.",
            "Matched ESP controls isolate RF differences at ESP=12 ms; separate 11-ms stock comparisons remain protocol-level comparisons.",
        ])
    OUT.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(path=str(OUT_FILE), rows=len(rows),
                          convergence=len(result['convergence'])), indent=2))


if __name__ == "__main__":
    main()
