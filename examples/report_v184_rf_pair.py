"""Report isolated full-rotation slice profiles for the v1.84 RF pair.

This is a finite-duration single-pulse/paired-transfer model, not a scanner
qualification or an echo-train/cross-talk measurement. The selection-gradient
frequency is mapped with the measured source model's 2130 Hz/mm value.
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

OUT = ROOT / "docs/v184"
STOCK_SEQ = ROOT / "scanner/utilities/rfstd44.seq"
PAIR_NPZ = OUT / "rf_pair_design.npz"
GRADIENT_HZ_PER_MM = 2130.0
NOMINAL_BW_HZ = 2130.0
DT_S = 2e-6
FLIPS_DEG = {"ex": 90.0, "ref": 180.0}
B1_VALUES = (0.8, 1.0, 1.2)


def rotation_matrices(samples: np.ndarray, offsets_hz: np.ndarray, b1: float,
                      flip_deg: float) -> np.ndarray:
    """Exact samplewise SO(3) rotations, with on-axis area calibrated to flip."""
    w = np.asarray(samples, dtype=np.float64)
    area = float(w.sum())
    if abs(area) < 1e-12:
        raise ValueError("RF signed area is zero")
    gain_hz_per_dac = flip_deg / 360.0 / (area * DT_S)
    rotations = np.broadcast_to(np.eye(3), (len(offsets_hz), 3, 3)).copy()
    for value in w:
        bx = value * gain_hz_per_dac * b1
        bz = np.asarray(offsets_hz, dtype=np.float64)
        norm = np.sqrt(bx * bx + bz * bz)
        safe = np.where(norm > 0, norm, 1.0)
        nx, nz = bx / safe, bz / safe
        angle = -2 * np.pi * norm * DT_S
        c, s = np.cos(angle), np.sin(angle)
        one = 1.0 - c
        q = np.zeros_like(rotations)
        q[:, 0, 0] = c + nx * nx * one
        q[:, 0, 1] = -nz * s
        q[:, 0, 2] = nx * nz * one
        q[:, 1, 0] = nz * s
        q[:, 1, 1] = c
        q[:, 1, 2] = -nx * s
        q[:, 2, 0] = nx * nz * one
        q[:, 2, 1] = nx * s
        q[:, 2, 2] = c + nz * nz * one
        rotations = np.einsum("nij,njk->nik", q, rotations)
    return rotations


def excitation_profile(rot: np.ndarray) -> np.ndarray:
    """Magnitude of transverse magnetization after +Mz excitation."""
    return np.hypot(rot[:, 0, 2], rot[:, 1, 2])


def refocus_profile(rot: np.ndarray) -> np.ndarray:
    """Magnitude of the transverse-to-conjugate transfer coefficient."""
    mx = rot[:, 0, 0] + 1j * rot[:, 1, 0]
    my = rot[:, 0, 1] + 1j * rot[:, 1, 1]
    return (mx + 1j * my) / 2.0


def fwhm_hz(offsets: np.ndarray, magnitude: np.ndarray) -> float:
    """Central-lobe width at half the on-axis response, linearly interpolated."""
    mid = int(np.argmin(np.abs(offsets)))
    level = float(magnitude[mid]) / 2
    after = np.flatnonzero(magnitude[mid + 1:] <= level)
    if not len(after):
        return float("nan")
    j = mid + 1 + int(after[0])
    x0, x1 = offsets[j - 1], offsets[j]
    y0, y1 = magnitude[j - 1], magnitude[j]
    cross = x0 + (level - y0) * (x1 - x0) / (y1 - y0)
    return float(2 * abs(cross))


def shape_metrics(samples: np.ndarray) -> dict:
    q = np.asarray(samples, dtype=np.int64)
    return {
        "count": int(q.size),
        "signed_area_dac": int(q.sum()),
        "peak_abs_dac": int(np.abs(q).max()),
        "fits_signed_12bit": bool(np.abs(q).max() <= 2047),
        "energy_dac2_samples": int(np.sum(q * q)),
    }


def main() -> dict:
    if not PAIR_NPZ.exists():
        raise FileNotFoundError(f"RF pair design is not ready: {PAIR_NPZ}")
    package = np.load(PAIR_NPZ)
    pair_ex = package["excitation_samples"].astype(np.float64)
    pair_ref = package["refocusing_samples"].astype(np.float64)
    stock_frame = decode(STOCK_SEQ).frame("3lobe_sinc_3kHz")
    stock = np.asarray(stock_frame.samples[1:-1], dtype=np.float64)
    if len(pair_ex) != 666 or len(pair_ref) != 666 or len(stock) != 666:
        raise AssertionError("Expected 666 active RF samples for all compared pulses")
    if not np.isclose(pair_ex.sum(), stock.sum(), atol=0.5) or not np.isclose(
            pair_ref.sum(), stock.sum(), atol=0.5):
        raise AssertionError("Area calibration requires stock-matched signed RF area")

    offsets = np.linspace(-3500.0, 3500.0, 1401)
    z_mm = offsets / GRADIENT_HZ_PER_MM
    waveforms = {
        "stock 3-lobe (90)": (stock, "ex"),
        "stock 3-lobe (180)": (stock, "ref"),
        "paired optimized excitation": (pair_ex, "ex"),
        "paired optimized refocusing": (pair_ref, "ref"),
    }
    profiles: dict[str, dict[str, np.ndarray]] = {}
    summary = {}
    for label, (wave, role) in waveforms.items():
        flip = FLIPS_DEG[role]
        profiles[label] = {}
        widths = {}
        for b1 in B1_VALUES:
            rot = rotation_matrices(wave, offsets, b1, flip)
            response = excitation_profile(rot) if role == "ex" else np.abs(refocus_profile(rot))
            profiles[label][str(b1)] = response
            widths[str(b1)] = {
                "effective_fwhm_hz": fwhm_hz(offsets, response),
                "effective_fwhm_mm_at_2130_hz_per_mm": fwhm_hz(offsets, response) / GRADIENT_HZ_PER_MM,
                "on_axis_response": float(response[np.argmin(abs(offsets))]),
            }
        summary[label] = {
            "role": role,
            "area_calibration_target_flip_deg_at_b1_1": flip,
            "waveform": shape_metrics(wave),
            "profile_by_b1": widths,
        }

    # For ideal spin echo, the refocusing pulse transfers the conjugate of the
    # excitation coherence. The excitation's half-RF selection-gradient moment
    # is rewound by exp(-i*2*pi*df*T_RF/2) before coherent slice averaging.
    # This paired-transfer profile is not an event-timing simulation.
    nominal_slice = np.abs(z_mm) <= 0.5
    i1 = int(np.where(nominal_slice)[0][0])
    i2 = int(np.where(nominal_slice)[0][-1] + 1)
    combined = {}
    for b1 in B1_VALUES:
        ex_stock = rotation_matrices(stock, offsets, b1, 90.0)
        rf_stock = rotation_matrices(stock, offsets, b1, 180.0)
        ex_pair = rotation_matrices(pair_ex, offsets, b1, 90.0)
        rf_pair = rotation_matrices(pair_ref, offsets, b1, 180.0)
        cases = {
            "stock_pair": (ex_stock, rf_stock),
            "separate_pair": (ex_pair, rf_pair),
        }
        combined[str(b1)] = {}
        for name, (rex, rref) in cases.items():
            excitation = rex[:, 0, 2] + 1j * rex[:, 1, 2]
            conjugate_transfer = refocus_profile(rref)
            echo = conjugate_transfer * np.conj(excitation)
            echo *= np.exp(-2j * np.pi * offsets * (666e-6))
            local = echo[nominal_slice]
            coherent = complex(np.mean(local))
            combined[str(b1)][name] = {
                "nominal_1mm_coherent_complex": [coherent.real, coherent.imag],
                "nominal_1mm_coherent_magnitude": float(abs(coherent)),
                "nominal_1mm_mean_local_magnitude": float(np.mean(np.abs(local))),
                "coherence_ratio": float(abs(coherent) / np.mean(np.abs(local))),
            }
        base = combined[str(b1)]["stock_pair"]["nominal_1mm_coherent_magnitude"]
        cand = combined[str(b1)]["separate_pair"]["nominal_1mm_coherent_magnitude"]
        combined[str(b1)]["separate_to_stock_coherent_magnitude_ratio"] = cand / base

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
    colors = {0.8: "#4477AA", 1.0: "#222222", 1.2: "#CC6677"}
    panel_roles = [("ex", "Excitation: |Mxy| from +Mz"),
                   ("ref", "Refocusing: |transverse conjugate transfer|")]
    for row, (role, title) in enumerate(panel_roles):
        ax = axes[row, 0]
        names = [name for name, (_, r) in waveforms.items() if r == role]
        for name in names:
            ls = "-" if "stock" in name else "--"
            for b1 in B1_VALUES:
                ax.plot(z_mm, profiles[name][str(b1)], color=colors[b1], ls=ls,
                        label=f"{name}, B1={b1:g}")
        ax.axvspan(-0.5, 0.5, color="#999999", alpha=0.12, label="nominal 1-mm slice")
        ax.set_title(title)
        ax.set_ylabel("Response magnitude")
        ax.set_xlim(-1.65, 1.65)
        ax.grid(alpha=0.25)
        if row == 0:
            ax.legend(fontsize=7, ncol=2)

    # Show the combined echo magnitude and phase in the right column. Phase is
    # only interpreted in the nominal slice where the transfer is appreciable.
    combined_echo = {}
    for ex_w, ref_w, label, color in (
            (stock, stock, "stock pair", "#4477AA"),
            (pair_ex, pair_ref, "separate pair", "#228833")):
        rex = rotation_matrices(ex_w, offsets, 1.0, 90)
        rref = rotation_matrices(ref_w, offsets, 1.0, 180)
        m_ex = rex[:, 0, 2] + 1j * rex[:, 1, 2]
        echo = refocus_profile(rref) * np.conj(m_ex)
        echo *= np.exp(-2j * np.pi * offsets * (666e-6))
        combined_echo[label] = echo
        axes[0, 1].plot(z_mm, np.abs(echo), color=color, label=label)
        axes[1, 1].plot(z_mm, np.unwrap(np.angle(echo)), color=color, label=label)
    for ax in (axes[0, 1], axes[1, 1]):
        ax.axvspan(-0.5, 0.5, color="#999999", alpha=0.12)
        ax.grid(alpha=0.25)
    axes[0, 1].set_title("B1=1: combined echo magnitude")
    axes[0, 1].set_ylabel("Response magnitude")
    axes[0, 1].set_xlim(-1.65, 1.65)
    axes[0, 1].legend(fontsize=8)
    axes[1, 1].set_title("B1=1: corrected paired phase in slice")
    axes[1, 1].set_ylabel("Phase (rad)")
    axes[1, 1].set_xlim(-0.55, 0.55)
    axes[1, 1].legend(fontsize=8)
    for ax in axes[-1, :]:
        ax.set_xlabel("Slice position (mm), 2130 Hz/mm")
    fig.suptitle("v1.84 isolated RF profiles | finite 666-sample rotations, area-calibrated")
    fig.tight_layout()
    fig_path = OUT / "rf_pair_profiles.png"
    fig.savefig(fig_path, dpi=180)
    plt.close(fig)

    waveform_fig, waveform_axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    time_us = (np.arange(666) + 0.5) * 2.0
    waveform_axes[0].plot(time_us, stock, color="#4477AA", lw=1.0, label="stock 90")
    waveform_axes[0].plot(time_us, pair_ex, color="#228833", lw=1.0, label="paired excitation")
    waveform_axes[1].plot(time_us, stock, color="#4477AA", lw=1.0, label="stock 180")
    waveform_axes[1].plot(time_us, pair_ref, color="#CC6677", lw=1.0, label="paired refocusing")
    for ax, title in zip(waveform_axes, ("Excitation waveform", "Refocusing waveform")):
        ax.axhline(2047, color="#777777", ls=":", lw=.8)
        ax.axhline(-2047, color="#777777", ls=":", lw=.8)
        ax.set_ylabel("Signed RF amplitude (DAC)")
        ax.set_title(title)
        ax.grid(alpha=.25)
        ax.legend()
    waveform_axes[-1].set_xlabel("Pulse time (µs)")
    waveform_fig.suptitle("v1.84 RF waveforms | stock and final separate AM pair")
    waveform_fig.tight_layout()
    waveform_path = OUT / "rf_pair_waveforms.png"
    waveform_fig.savefig(waveform_path, dpi=180)
    plt.close(waveform_fig)

    result = {
        "scope": "Isolated finite-duration RF rotations and paired transverse-transfer profile; not scanner performance or a full echo-train/cross-talk simulation.",
        "inputs": {
            "pair_npz": str(PAIR_NPZ.relative_to(ROOT)),
            "pair_npz_sha256": hashlib.sha256(PAIR_NPZ.read_bytes()).hexdigest(),
            "stock_seq": str(STOCK_SEQ.relative_to(ROOT)),
            "stock_seq_sha256": hashlib.sha256(STOCK_SEQ.read_bytes()).hexdigest(),
            "active_samples": 666,
            "dwell_us": 2,
            "pulse_duration_us": 1332,
            "gradient_bandwidth_hz_per_mm": GRADIENT_HZ_PER_MM,
            "nominal_1mm_bandwidth_hz": NOMINAL_BW_HZ,
            "on_axis_calibration": "Each waveform is calibrated independently by signed RF area to exactly 90/180 degrees at B1=1, df=0. This is a model normalization, not measured scanner B1 calibration.",
            "b1_values": list(B1_VALUES),
            "frequency_offsets_hz": [float(offsets[0]), float(offsets[-1])],
            "rotation_method": "Exact piecewise-constant SO(3) rotations with RF and slice-gradient/off-resonance fields simultaneous during each dwell.",
            "refocusing_response": "Magnitude of transverse-to-conjugate transfer recovered from the full 3x3 rotation matrix using initial x and y basis states.",
        },
        "waveform_metrics": summary,
        "paired_echo": {
            "method": "At each position, combine excitation Mxy with the refocusing transverse conjugate-transfer coefficient, then apply exp(-i*2*pi*df*T_RF/2) for the half-RF slice-selection-gradient rephase before coherent averaging within -0.5..+0.5 mm. No inter-pulse timing, crushers, relaxation, phase-encode history, or motion are simulated.",
            "by_b1": combined,
        },
        "limits": [
            "The response is an isolated pulse profile, not a full train and not adjacent-slice cross-talk validation.",
            "B1 calibration is an area-based model normalization; hardware transmit calibration and vendor RF phase response are not measured here.",
            "The combined echo is a two-pulse coherent-transfer proxy after ideal slice-gradient rephasing, not an actual PPL-mapped echo acquisition.",
        ],
        "figure": str(fig_path.relative_to(ROOT)),
        "waveform_figure": str(waveform_path.relative_to(ROOT)),
    }
    (OUT / "rf_pair_profiles.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
