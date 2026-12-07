"""Generate isolated Pauly-style SLR pair baselines with SciPy.

Only ``docs/v184/pair_research`` is written. The packaged v1.84 RF waveform,
RF library, and PPL are not read for modification or changed by this script.
The local MATLAB installation cannot start in this environment, so the
least-squares filter routine is not ported here; SciPy's Remez routine supplies
the Parks-McClellan equiripple beta filter. The following minimum-phase alpha
spectral factor and inverse-SLR recursion are a Python translation of Pauly's
``b2a`` / ``cabc2rf`` algorithms in the repository's Stanford RF tools.

Copyright (c) 1992-2015, Board of Trustees, Leland Stanford Junior University
and The Regents of the University of California. Redistribution conditions
and disclaimer are in
``docs/v19/reference_rf/toolbox/Spectral-Spatial-RF-Pulse-Design-master/LICENSE``.
This implementation is supplied under those same terms; see that license.

The output is a baseline pulse pair, not a train-optimized or scanner-ready
design. At 666 points x 2 us the duration is 1332 us. The actual 1-mm slice
bandwidth is about 2130 Hz, giving TBW=2.836; the existing frame's nominal
metadata remains 3000 Hz. Each shape's quantized signed area is normalized to
the stock frame's area so existing p90/p180 relative multiplier units can be
compared. Separate aliases and independent calibration are still required.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.signal import remez

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs/v184/pair_research"
STOCK_RF = ROOT / "scanner/utilities/rfstd44.seq"
N = 666
DT_US = 2
ACTUAL_BW_HZ = 2130.0
TBW_ACTUAL = ACTUAL_BW_HZ * N * DT_US * 1e-6
TBW_GRID = (1.8, 2.2, 2.6, TBW_ACTUAL, 3.2, 3.8, 4.5)
RIPPLE90, RIPPLE180 = 0.005, 0.01
DAC_MAX = 2047


def _dinf(d1: float, d2: float) -> float:
    """Pauly's empirical Kaiser transition-width estimate for FIR design."""
    l1, l2 = np.log10(d1), np.log10(d2)
    return float(
        (5.309e-3 * l1 * l1 + 7.114e-2 * l1 - 4.761e-1) * l2
        + (-2.66e-3 * l1 * l1 - 5.941e-1 * l1 - 4.278e-1)
    )


def _dzlp_beta(n: int, tbw: float, d1: float, d2: float) -> np.ndarray:
    """Pauly dzlp frequency specification, using SciPy Remez (firpm)."""
    transition = _dinf(d1, d2) / tbw
    # MATLAB's dzlp normalizes 0..1 to Nyquist; SciPy uses 0..fs/2.
    # The exact Nyquist endpoint is excluded by SciPy's native Remez wrapper.
    bands = [0.0, (1 - transition) * tbw / n,
             (1 + transition) * tbw / n, np.nextafter(1.0, 0.0)]
    if not (0 < bands[1] < bands[2] < 1):
        raise ValueError(f"Invalid SLR transition bands for TBW={tbw}: {bands}")
    return remez(n, bands, [1.0, 0.0], weight=[1.0, d1 / d2], fs=2.0,
                 maxiter=100, grid_density=32)


def _b2a(beta: np.ndarray) -> np.ndarray:
    """Minimum-phase spectral factor from Pauly's b2a algorithm."""
    beta = np.asarray(beta, dtype=np.complex128).reshape(-1)
    n = len(beta)
    nn = 1
    while nn <= n:
        nn *= 2
    nn *= 2
    nfft = nn * 16

    beta_f = np.fft.fft(np.pad(beta, (0, nfft - n)))
    peak_power = float(np.max(np.abs(beta_f) ** 2))
    if peak_power >= 1.0:
        beta_f /= np.sqrt(peak_power) + 1e-7

    alpha_mag = np.sqrt(np.maximum(1.0 - np.abs(beta_f) ** 2, 0.0))
    log_alpha = np.fft.fft(np.log(np.maximum(alpha_mag, 1e-15)))
    # Analytic-signal construction/Hilbert transform from b2a.code.c.
    log_alpha[1:nfft // 2 - 1] *= 2.0
    log_alpha[nfft // 2 + 1:] = 0.0
    log_alpha = np.fft.ifft(log_alpha)
    alpha_f = alpha_mag * np.exp(-1j * log_alpha.imag)
    return np.fft.ifft(alpha_f)[:n][::-1].copy()


def _b2rf(beta: np.ndarray) -> np.ndarray:
    """Inverse SLR transform from Pauly's b2a/cabc2rf recursion."""
    a = _b2a(beta)
    b = np.asarray(beta, dtype=np.complex128).reshape(-1).copy()
    n = len(b)
    rf = np.zeros(n, dtype=np.complex128)
    for j in range(n - 1, -1, -1):
        aj, bj = a[j], b[j]
        if abs(aj) < 1e-15:
            raise FloatingPointError(f"SLR alpha polynomial underflow at coefficient {j}")
        cj = np.sqrt(1.0 / (1.0 + abs(bj) ** 2 / abs(aj) ** 2))
        sj = np.conj(bj / aj) * cj
        phi = 2.0 * np.arctan2(abs(sj), cj)
        rf[j] = phi * np.exp(1j * np.angle(sj))

        # Match cabc2rf.code.c exactly: s is used directly in the alpha
        # recursion (the conjugation is not applied here).
        aa = cj * a[:j + 1] + sj * b[:j + 1]
        bb = -sj * np.conj(a[:j + 1]) + cj * b[:j + 1]
        if j:
            a[:j] = aa[1:]
            b[:j] = bb[:j]
    return rf


def _dzrf(n: int, tbw: float, ptype: str, d1=RIPPLE90, d2=RIPPLE180) -> np.ndarray:
    """Pauly dzrf's ex/se parameter transform around the Remez beta filter."""
    if ptype == "ex":
        scale = np.sqrt(0.5)
        d1f, d2f = np.sqrt(d1 / 2.0), d2 / np.sqrt(2.0)
    elif ptype == "se":
        scale = 1.0
        d1f, d2f = d1 / 4.0, np.sqrt(d2)
    else:
        raise ValueError("Only Pauly dzrf excitation ('ex') and spin-echo ('se') are supported")
    beta = scale * _dzlp_beta(n, tbw, d1f, d2f)
    return _b2rf(beta)


def _symmetrize_real(rf: np.ndarray) -> tuple[np.ndarray, float, float]:
    peak = float(np.max(np.abs(rf)))
    imag_ratio = float(np.max(np.abs(rf.imag)) / peak)
    real = rf.real
    asymmetry = float(np.max(np.abs(real - real[::-1])) / max(np.max(np.abs(real)), 1e-30))
    return (real + real[::-1]) / 2.0, imag_ratio, asymmetry


def _round_to_area(samples: np.ndarray, target_area: int) -> np.ndarray:
    q = np.rint(samples * (target_area / float(samples.sum()))).astype(np.int32)
    # Even length plus exact palindrome makes integer area necessarily even.
    # Put a 1-LSB residual at the center edge sample to match the requested
    # stock area exactly while keeping the shape symmetric to within 1 LSB.
    residual = target_area - int(q.sum())
    if residual:
        q[len(q) // 2] += residual
    if int(q.sum()) != target_area:
        raise AssertionError("Could not match requested signed area")
    return q


def _stock_area() -> int:
    from dwfse.vendor_seq import decode
    frame = decode(STOCK_RF).frame("3lobe_sinc_3kHz")
    return int(np.asarray(frame.samples, dtype=np.int64).sum())


def build() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    area = _stock_area()
    arrays: dict[str, np.ndarray] = {}
    candidates = {}
    for tbw in dict.fromkeys((*TBW_GRID, round(TBW_ACTUAL, 6))):
        tbw_key = f"tbw_{tbw:.6f}"
        for ptype, target_flip in (("ex", 90), ("se", 180)):
            try:
                rf = _dzrf(N, tbw, ptype)
            except ValueError as exc:
                candidates[f"{tbw_key}_{ptype}"] = {
                    "flip_target_deg_at_stock_multiplier": target_flip,
                    "TBW_actual_geometry": float(tbw),
                    "design_feasible": False,
                    "reason": str(exc),
                }
                continue
            projected, imag_ratio, asymmetry = _symmetrize_real(rf)
            if abs(float(projected.sum())) < 1e-12:
                raise ValueError(f"{ptype} at TBW={tbw} has near-zero real signed area")
            q = _round_to_area(projected, area)
            peak = int(np.max(np.abs(q)))
            key = f"{tbw_key}_{ptype}"
            arrays[f"{key}_samples_int32"] = q
            arrays[f"{key}_rf_radians"] = rf
            candidates[key] = {
                "flip_target_deg_at_stock_multiplier": target_flip,
                "TBW_actual_geometry": float(tbw),
                "design_feasible": True,
                "filter": "Parks-McClellan equiripple (SciPy Remez), Pauly dzrf ex/se transforms",
                "max_imaginary_over_peak_before_real_projection": imag_ratio,
                "real_amplitude_compatible": imag_ratio <= 1e-6,
                "real_waveform_relative_asymmetry_before_projection": asymmetry,
                "quantized_signed_area_dac": int(q.sum()),
                "stock_signed_area_dac": area,
                "quantized_peak_abs_dac": peak,
                "fits_signed_12bit_frame": peak <= DAC_MAX,
                "peak_margin_dac": DAC_MAX - peak,
                "symmetry_note": "Real part symmetrized before quantization; a possible 1-LSB central adjustment matches the odd stock area exactly.",
                "rf_peak_before_area_normalization": float(np.max(np.abs(rf))),
                "rf_signed_real_area_before_normalization": float(rf.real.sum()),
            }

    npz_path = OUT / "pauly_slr_pair.npz"
    np.savez_compressed(npz_path, **arrays)
    metadata = {
        "status": "isolated SLR research baseline; not installed or train-optimized",
        "attribution": "John Pauly, Stanford RF tools dzrf/dzlp/dinf; inverse SLR b2a/cabc2rf algorithm translated from local toolbox source",
        "license": "Stanford/BSD conditions and disclaimer retained by reference to docs/v19/reference_rf/toolbox/Spectral-Spatial-RF-Pulse-Design-master/LICENSE",
        "source_sha256": {
            "dzrf.m": hashlib.sha256((ROOT / "docs/v19/reference_rf/toolbox/Spectral-Spatial-RF-Pulse-Design-master/rf_tools/dzrf.m").read_bytes()).hexdigest(),
            "dzlp.m": hashlib.sha256((ROOT / "docs/v19/reference_rf/toolbox/Spectral-Spatial-RF-Pulse-Design-master/rf_tools/dzlp.m").read_bytes()).hexdigest(),
            "dinf.m": hashlib.sha256((ROOT / "docs/v19/reference_rf/toolbox/Spectral-Spatial-RF-Pulse-Design-master/rf_tools/dinf.m").read_bytes()).hexdigest(),
            "b2a.code.c": hashlib.sha256((ROOT / "docs/v19/reference_rf/toolbox/Spectral-Spatial-RF-Pulse-Design-master/rf_tools/mex_files/b2a.code.c").read_bytes()).hexdigest(),
            "cabc2rf.code.c": hashlib.sha256((ROOT / "docs/v19/reference_rf/toolbox/Spectral-Spatial-RF-Pulse-Design-master/rf_tools/mex_files/cabc2rf.code.c").read_bytes()).hexdigest(),
        },
        "samples": {"active_count": N, "dwell_us": DT_US, "duration_us": N * DT_US,
                    "actual_1mm_bandwidth_hz": ACTUAL_BW_HZ, "actual_TBW": TBW_ACTUAL,
                    "nominal_frame_bandwidth_hz": 3000, "stock_signed_area_dac": area,
                    "signed_dac_range": [-DAC_MAX, DAC_MAX]},
        "filter_ripples": {"requested_ex_d1": RIPPLE90, "requested_se_d2": RIPPLE180},
        "candidates": candidates,
        "limitations": [
            "The original MATLAB least-squares dzls branch is not ported; these are Parks-McClellan baselines only.",
            "SciPy Remez is used for Pauly's dzlp frequency specification; results are a Python baseline, not bit-identical MATLAB output.",
            "The SLR design is a single-pulse target profile and has not been optimized over the nCPMG echo train, B1 range, or off-resonance.",
            "Samples are area-matched to stock for a common linear calibration comparison; center flip still needs finite-pulse Bloch and console calibration.",
            "Any sample exceeding signed 12-bit range is marked unrepresentable at this direct area match; it is not clipped.",
            "Separate excitation/refocusing frame selection and phase control are not implemented in PPL here.",
        ],
    }
    metadata["archive_sha256"] = hashlib.sha256(npz_path.read_bytes()).hexdigest()
    (OUT / "pauly_slr_pair.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
