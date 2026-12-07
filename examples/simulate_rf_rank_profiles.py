"""Build isolated Bloch slice-profile bank for candidate RF designs.

This is a read-only comparison of shapes, not a full echo-train or scanner
qualification. Each waveform is independently calibrated by signed area to
its intended flip (90 or 180 degrees); required PPL multipliers are reported
separately using the stock calibration convention.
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
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dwfse.vendor_seq import decode  # noqa: E402
from dwfse.ppl.run import map_events  # noqa: E402
from examples.design_v184_rf_pair import rotations  # noqa: E402
from examples.v184_rf_tools import _dzrf, _symmetrize_real  # noqa: E402

OUT = ROOT / "docs/rf_simulations_2026-10-17"
STOCK_SEQ = ROOT / "scanner/utilities/rfstd44.seq"
PAIR_NPZ = ROOT / "docs/v184/rf_pair_design.npz"
PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
PPR = PPL.with_suffix(".ppr")
GRAD_HZ_PER_MM = 2130.0
DT_US = 2.0
DAC_MAX = 2047
B1_VALUES = (0.8, 1.0, 1.2)
Z_MM = np.linspace(-4.0, 4.0, 1601)
Z_M = Z_MM * 1e-3
OFFSETS_HZ = Z_MM * GRAD_HZ_PER_MM
NEIGHBOR = (np.abs(Z_MM) >= 2.3) & (np.abs(Z_MM) <= 3.3)
INSIDE = np.abs(Z_MM) <= 0.5


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref_transfer(rot: np.ndarray) -> np.ndarray:
    mx = rot[:, 0, 0] + 1j * rot[:, 1, 0]
    my = rot[:, 0, 1] + 1j * rot[:, 1, 1]
    return (mx + 1j * my) / 2.0


def fwhm(x: np.ndarray, y: np.ndarray) -> float | None:
    mid = int(np.argmin(np.abs(x)))
    level = float(y[mid]) / 2.0
    ix = np.flatnonzero(y[mid + 1:] <= level)
    if not len(ix):
        return None
    j = mid + 1 + int(ix[0])
    x0, x1, y0, y1 = x[j - 1], x[j], y[j - 1], y[j]
    cross = x0 + (level - y0) * (x1 - x0) / (y1 - y0)
    return float(2 * abs(cross))


def scale_peak(samples: np.ndarray) -> np.ndarray:
    w = np.asarray(samples, dtype=np.float64)
    peak = float(np.max(np.abs(w)))
    if not np.isfinite(peak) or peak <= 0:
        raise ValueError("candidate waveform has no nonzero peak")
    q = np.rint(w * (DAC_MAX / peak)).astype(np.int32)
    q = np.clip(q, -DAC_MAX, DAC_MAX)
    # Preserve a nonzero signed area while only changing an interior, low-level
    # sample by one LSB when rounding happens to cancel the total.
    if not np.any(q):
        raise ValueError("candidate quantized to zero")
    return q.astype(np.int16)


def fwhm_hz(x: np.ndarray, y: np.ndarray) -> float | None:
    return fwhm(x, y)


def profile_metrics(wave: np.ndarray, role: str, duration_us: float) -> dict:
    target_flip = 90.0 if role == "ex" else 180.0
    by_b1 = {}
    for b1 in B1_VALUES:
        rot = rotations(np.asarray(wave, np.float64), OFFSETS_HZ,
                        np.full(len(OFFSETS_HZ), b1), target_flip,
                        duration_us * 1e-6)
        response_complex = (rot[:, 0, 2] + 1j * rot[:, 1, 2]
                            if role == "ex" else ref_transfer(rot))
        response = (np.abs(response_complex) if role == "ex"
                    else np.abs(response_complex))
        local = response[INSIDE]
        by_b1[str(b1)] = {
            "on_axis_magnitude": float(response[np.argmin(np.abs(Z_MM))]),
            "nominal_1mm_passband_mean_magnitude": float(np.mean(local)),
            "nominal_1mm_passband_min_magnitude": float(np.min(local)),
            "nominal_1mm_passband_rms_error_from_one": float(np.sqrt(np.mean((local - 1.0) ** 2))),
            "nominal_1mm_phase_range_deg_unwrapped": [
                float(v) for v in np.rad2deg(np.unwrap(np.angle(response_complex[INSIDE])))[[0, -1]]
            ],
            "neighbor_band_mean_magnitude": float(np.mean(response[NEIGHBOR])),
            "neighbor_band_peak_magnitude": float(np.max(response[NEIGHBOR])),
            "central_fwhm_hz": fwhm_hz(OFFSETS_HZ, response),
            "central_fwhm_mm_at_2130_hz_per_mm": (
                None if fwhm_hz(OFFSETS_HZ, response) is None
                else fwhm_hz(OFFSETS_HZ, response) / GRAD_HZ_PER_MM
            ),
        }
    return by_b1


def candidate_record(name: str, role: str, raw: np.ndarray,
                     duration_us: float, dwell_us: float,
                     nominal_bw_hz: float | None, tbw: float | None,
                     stock_area: int, stock_rfcal: float,
                     *, quantize: bool = False) -> tuple[dict, np.ndarray]:
    q = scale_peak(raw) if quantize else np.asarray(raw, dtype=np.int16)
    area = int(np.sum(q.astype(np.int64)))
    if area == 0:
        raise ValueError(f"{name} {role}: signed area is zero")
    flip = 90.0 if role == "ex" else 180.0
    base_mul = stock_rfcal if role == "ex" else 2.0 * stock_rfcal
    required_mul = base_mul * stock_area / area
    peak = int(np.max(np.abs(q.astype(np.int32))))
    stock3 = np.asarray(decode(STOCK_SEQ).frame("3lobe_sinc_3kHz").samples[1:-1],
                        dtype=np.float64)
    stock3_area = float(stock3.sum())
    stock3_energy = float(np.sum(stock3 * stock3))
    sample_energy = float(np.sum(q.astype(np.float64) ** 2))
    metrics = profile_metrics(q, role, duration_us)
    record = {
        "candidate": name,
        "role": role,
        "intended_flip_deg": flip,
        "sample_count": int(len(q)),
        "dwell_us": dwell_us,
        "duration_us": duration_us,
        "nominal_bandwidth_hz": nominal_bw_hz,
        "actual_time_bandwidth_product": tbw,
        "equivalent_bandwidth_hz_for_slr_tbw": (None if tbw is None else tbw / (duration_us * 1e-6)),
        "gradient_bandwidth_hz_per_mm": GRAD_HZ_PER_MM,
        "equivalent_width_mm_from_slr_bw": (None if tbw is None else tbw / (duration_us * 1e-6) / GRAD_HZ_PER_MM),
        "sample_signed_area": area,
        "sample_peak_abs": peak,
        "fits_documented_signed_dac_range": bool(peak <= DAC_MAX),
        "energy_dac2_samples": int(np.sum(q.astype(np.int64) ** 2)),
        "stock_signed_area_reference": stock_area,
        "stock_rfcal_reference": stock_rfcal,
        "required_integer_ppl_multiplier_estimate": int(round(required_mul)),
        "required_multiplier_unrounded": float(required_mul),
        "within_ppl_multiplier_0_2047": bool(0 <= round(required_mul) <= 2047),
        "peakB1_relative_stock": float((peak / area) / (np.max(np.abs(stock3)) / stock3_area)),
        "energy_relative_stock": float((sample_energy / (area * area)) /
                                        (stock3_energy / (stock3_area * stock3_area))),
        "multiplier_note": "Software/source parameter bound only; installed RF peak-B1/power headroom is unknown.",
        "profile_calibration": "Each isolated pulse is independently signed-area-normalized by the Bloch rotation routine to its intended flip at B1=1, df=0; multiplier feasibility is reported separately.",
        "profiles_by_b1": metrics,
    }
    return record, q


def main() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    lib = decode(STOCK_SEQ)
    stock_full = np.asarray(lib.frame("3lobe_sinc_3kHz").samples, dtype=np.int16)
    stock5 = np.asarray(lib.frame("5lobe_sinc_3kHz").samples, dtype=np.int16)
    # Standard RFstd44 stock frame has one guard sample on both ends; WavEd's
    # intended active 3-lobe waveform is its middle 666 points.
    stock3 = stock_full[1:-1]
    if stock3.shape != (666,) or stock5.shape != (1000,):
        raise AssertionError(f"Unexpected RFstd44 shape lengths: {stock3.shape}, {stock5.shape}")
    pair = np.load(PAIR_NPZ)
    pair_ex = np.asarray(pair["excitation_samples"], dtype=np.int16)
    pair_ref = np.asarray(pair["refocusing_samples"], dtype=np.int16)
    if pair_ex.shape != (666,) or pair_ref.shape != (666,):
        raise AssertionError("Expected frozen pair arrays with 666 active samples")
    rfcal = float(map_events(PPL, PPR, max_shots=1, stmt_cost_us=0.0,
                             expr_costs=True, expr_scale=0.8).vars["rfcal"].value)
    stock_area = int(stock3.astype(np.int64).sum())

    candidates: dict[str, dict] = {}
    arrays: dict[str, np.ndarray] = {}

    def add_pair(name, ex, ref, duration_us, dwell_us, bw, tbw=None, quantize=False):
        er, eq = candidate_record(name, "ex", ex, duration_us, dwell_us, bw,
                                  tbw, stock_area, rfcal, quantize=quantize)
        rr, rq = candidate_record(name, "ref", ref, duration_us, dwell_us, bw,
                                  tbw, stock_area, rfcal, quantize=quantize)
        candidates[name] = {"excitation": er, "refocusing": rr}
        arrays[f"{name}_ex"] = eq
        arrays[f"{name}_ref"] = rq

    add_pair("stock_3lobe_1332us", stock3, stock3, 1332.0, 2.0, 3000.0)
    add_pair("current_paired_1332us", pair_ex, pair_ref, 1332.0, 2.0, 3000.0)
    # Keep the frozen research asset byte-for-byte at the sample-array level;
    # its 2039/2040 peaks are intentional and must not be peak-normalized.
    if (not np.array_equal(arrays["current_paired_1332us_ex"], pair_ex) or
            not np.array_equal(arrays["current_paired_1332us_ref"], pair_ref)):
        raise AssertionError("Current pair samples must exactly match the frozen design NPZ")
    add_pair("vendor_5lobe_2000us", stock5, stock5, 2000.0, 2.0, 3000.0)

    slr_build: dict[str, dict] = {}
    for duration_us, n in ((1332.0, 666), (2000.0, 1000)):
        for tbw in (2.6, 2.83716, 3.55, 4.0):
            name = f"slr_tbw{tbw:.5f}_{int(duration_us)}us"
            role_samples = {}
            role_metadata = {}
            feasible = True
            error_text = None
            for role, ptype in (("ex", "ex"), ("ref", "se")):
                try:
                    complex_rf = _dzrf(n, tbw, ptype)
                    real_rf, imag_ratio, asymmetry = _symmetrize_real(complex_rf)
                    q = scale_peak(real_rf)
                    role_samples[role] = q
                    role_metadata[role] = {
                        "complex_imag_over_peak_before_real_projection": float(imag_ratio),
                        "real_asymmetry_before_symmetrization": float(asymmetry),
                        "quantization": "real projection, symmetric average, peak-normalized, nearest integer; independent signed-area calibration used for profile only",
                    }
                except Exception as exc:
                    feasible = False
                    error_text = f"{type(exc).__name__}: {exc}"
                    break
            if not feasible:
                slr_build[name] = {"feasible": False, "reason": error_text}
                continue
            bw = tbw / (duration_us * 1e-6)
            add_pair(name, role_samples["ex"], role_samples["ref"], duration_us,
                     DT_US, bw, tbw, quantize=False)
            candidates[name]["slr_construction"] = role_metadata
            slr_build[name] = {"feasible": True}

    npz_path = OUT / "candidates.npz"
    np.savez_compressed(npz_path, **arrays)
    candidate_rows = []
    for name, row in candidates.items():
        ex = row["excitation"]
        ref = row["refocusing"]
        candidate_rows.append({
            "id": name,
            "duration_us": float(ex["duration_us"]),
            "n": int(ex["sample_count"]),
            "ex_key": f"{name}_ex",
            "ref_key": f"{name}_ref",
            "estimated_mul90": int(ex["required_integer_ppl_multiplier_estimate"]),
            "estimated_mul180": int(ref["required_integer_ppl_multiplier_estimate"]),
            "ex_peakB1_relative_stock": float(ex["peakB1_relative_stock"]),
            "ref_peakB1_relative_stock": float(ref["peakB1_relative_stock"]),
            "ex_energy_relative_stock": float(ex["energy_relative_stock"]),
            "ref_energy_relative_stock": float(ref["energy_relative_stock"]),
            "ex_area_dac_samples": int(ex["sample_signed_area"]),
            "ref_area_dac_samples": int(ref["sample_signed_area"]),
            "ex_peak_abs_dac": int(ex["sample_peak_abs"]),
            "ref_peak_abs_dac": int(ref["sample_peak_abs"]),
            "ex_within_multiplier_bound": bool(ex["within_ppl_multiplier_0_2047"]),
            "ref_within_multiplier_bound": bool(ref["within_ppl_multiplier_0_2047"]),
            "nominal_bandwidth_hz": ex["nominal_bandwidth_hz"],
            "actual_time_bandwidth_product": ex["actual_time_bandwidth_product"],
            "profile_details": row,
        })
    manifest = {
        "scope": "Isolated finite-duration Bloch profiles for a candidate RF bank; no ETL train or scanner performance claim.",
        "inputs": {
            "stock_rf_library": str(STOCK_SEQ.relative_to(ROOT)).replace("\\", "/"),
            "stock_rf_sha256": sha(STOCK_SEQ),
            "current_pair_npz": str(PAIR_NPZ.relative_to(ROOT)).replace("\\", "/"),
            "current_pair_sha256": sha(PAIR_NPZ),
        },
        "model": {
            "rotation": "Exact finite-duration SO(3) rotations with piecewise-constant real AM samples and simultaneous RF/off-resonance fields.",
            "gradient_hz_per_mm": GRAD_HZ_PER_MM,
            "position_range_mm": [float(Z_MM[0]), float(Z_MM[-1])],
            "position_count": int(len(Z_MM)),
            "b1_scales": list(B1_VALUES),
            "phase_modulation": "none; RF samples are real signed amplitude only",
            "pulse_calibration": "independent signed-area calibration to nominal 90 or 180 degrees at B1=1 and df=0; no measured scanner B1 calibration",
            "neighbor_band_mm": [[-3.3, -2.3], [2.3, 3.3]],
            "stock_rfcal_from_ppr": rfcal,
            "stock_area_dac_samples": stock_area,
            "ppl_multiplier_range_reference": [0, 2047],
            "hardware_limit_caveat": "The multiplier bound is a software/PPL feasibility check; it does not establish installed amplifier peak B1, SAR, or RF safety limits.",
            "bandwidth_note": "Actual profiles are evaluated under 2130 Hz/mm; SLR TBW divided by pulse duration is listed as its nominal design bandwidth and may differ from the actual gradient bandwidth.",
        },
        "slr_generation": {
            "api": "examples.v184_rf_tools._dzrf and _symmetrize_real (Pauly-style dzrf/dzlp inverse-SLR implementation)",
            "duration_sweep": slr_build,
        },
        "candidates": candidate_rows,
        "arrays_npz": {key: {"count": int(len(value)), "min": int(value.min()),
                             "max": int(value.max()), "sum": int(value.astype(np.int64).sum())}
                       for key, value in arrays.items()},
        "output_npz_sha256": sha(npz_path),
        "limitations": [
            "Profiles are isolated pulses; they do not predict a full CPMG/non-CPMG echo train.",
            "The vendor 5-lobe candidate is the existing 1000-point, 2-us RFstd44 frame and therefore lasts 2000 us; fitting it into the current 1332-us timing would require a separate design and remapping.",
            "No neighboring-slice history, inter-pulse gradients, relaxation, transmit-chain response, SAR, or physical amplifier calibration is included.",
            "A multiplier above 2047 is marked infeasible under the documented PPL multiplier parameter range, but peak-B1 hardware capacity remains unknown.",
        ],
        "figure": "docs/rf_simulations_2026-10-17/profiles.png",
    }
    json_path = OUT / "candidates.json"
    json_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(2, 2, figsize=(15, 9), sharex=True)
    colors = {0.8: "#4477AA", 1.0: "#222222", 1.2: "#CC6677"}
    for ax, role, title in ((axes[0, 0], "ex", "Excitation |Mxy|"),
                            (axes[0, 1], "ref", "Refocusing conjugate-transfer |c|")):
        for name, row in candidates.items():
            wave = arrays[f"{name}_{role}"]
            for b1 in B1_VALUES:
                rot = rotations(wave.astype(np.float64), OFFSETS_HZ,
                                np.full(len(OFFSETS_HZ), b1),
                                90.0 if role == "ex" else 180.0,
                                row["excitation"]["duration_us"] * 1e-6)
                response = (np.abs(rot[:, 0, 2] + 1j * rot[:, 1, 2]) if role == "ex"
                            else np.abs(ref_transfer(rot)))
                ax.plot(Z_MM, response, color=colors[b1],
                        ls="-" if name.startswith("stock") else "--",
                        alpha=0.85 if b1 == 1.0 else 0.45,
                        label=f"{name}, B1={b1:g}" if b1 == 1.0 else None)
        ax.axvspan(-0.5, 0.5, color="#999999", alpha=0.12)
        ax.axvspan(-3.3, -2.3, color="#CC6677", alpha=0.08)
        ax.axvspan(2.3, 3.3, color="#CC6677", alpha=0.08)
        ax.set_title(title)
        ax.set_ylabel("Response magnitude")
        ax.grid(alpha=0.25)
    axes[1, 0].set_title("B1=1, paired first-echo transfer magnitude")
    axes[1, 0].set_ylabel("Magnitude")
    axes[1, 0].set_xlabel("Position (mm)")
    axes[1, 0].grid(alpha=0.25)
    phase_floor = 0.05
    phase_limit_mm = 1.2
    for candidate_index, (name, row) in enumerate(candidates.items()):
        exw = arrays[f"{name}_ex"].astype(np.float64)
        refw = arrays[f"{name}_ref"].astype(np.float64)
        duration_s = row["excitation"]["duration_us"] * 1e-6
        rex = rotations(exw, OFFSETS_HZ, np.ones(len(OFFSETS_HZ)), 90.0, duration_s)
        rref = rotations(refw, OFFSETS_HZ, np.ones(len(OFFSETS_HZ)), 180.0, duration_s)
        m_ex = rex[:, 0, 2] + 1j * rex[:, 1, 2]
        echo = ref_transfer(rref) * np.conj(m_ex)
        echo *= np.exp(-2j * np.pi * OFFSETS_HZ * (duration_s / 2.0))
        color = axes[0, 0].lines[candidate_index * len(B1_VALUES) + 1].get_color()
        axes[1, 0].plot(Z_MM, np.abs(echo), color=color, label=name)

        # A phase is displayed only in the contiguous central region where
        # the paired response is meaningful. Unwrapping a near-zero stopband
        # response creates arbitrary branch jumps and large meaningless angles.
        center = int(np.argmin(np.abs(Z_MM)))
        usable = (np.abs(echo) >= max(phase_floor, 0.01 * float(np.max(np.abs(echo)))))
        usable &= np.abs(Z_MM) <= phase_limit_mm
        if usable[center]:
            lo = center
            hi = center + 1
            while lo > 0 and usable[lo - 1]:
                lo -= 1
            while hi < len(usable) and usable[hi]:
                hi += 1
            phase = np.unwrap(np.angle(echo[lo:hi]))
            center_local = center - lo
            phase = np.rad2deg(phase - phase[center_local])
            axes[1, 1].plot(Z_MM[lo:hi], phase, color=color, label=name)
    for ax in (axes[1, 0], axes[1, 1]):
        ax.axvspan(-0.5, 0.5, color="#999999", alpha=0.12)
        ax.set_xlabel("Position (mm)")
        ax.grid(alpha=0.25)
    axes[1, 1].set_xlim(-phase_limit_mm, phase_limit_mm)
    axes[1, 1].set_ylim(-180, 180)
    axes[1, 1].axhline(0, color="#777777", lw=0.8, alpha=0.6)
    axes[1, 1].set_title("Paired echo phase relative to center; shown only where |response| ≥ 0.05")
    axes[1, 1].set_ylabel("Relative phase (degrees)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.005),
               ncol=4, fontsize=6, frameon=False)
    fig.suptitle("Independent finite-RF pulse profiles at 2130 Hz/mm; exact flip-area calibration")
    fig.tight_layout(rect=(0, 0.11, 1, 0.95))
    fig_path = OUT / "profiles.png"
    fig.savefig(fig_path, dpi=160)
    plt.close(fig)
    manifest["figure_sha256"] = sha(fig_path)
    manifest["phase_display"] = {
        "quantity": "paired first-echo transfer phase after excitation-gradient half-RF rephase",
        "reference": "phase at z=0 subtracted independently for each candidate",
        "usable_response_floor": phase_floor,
        "relative_peak_floor": 0.01,
        "central_display_range_mm": [-phase_limit_mm, phase_limit_mm],
        "unwrapping": "only the contiguous central above-floor band; stopband phase omitted",
    }
    json_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"json": str(json_path), "npz": str(npz_path),
                      "figure": str(fig_path), "candidate_count": len(candidates),
                      "slr_feasible": sum(v.get("feasible", False) for v in slr_build.values())}, indent=2))
    return manifest


if __name__ == "__main__":
    main()
