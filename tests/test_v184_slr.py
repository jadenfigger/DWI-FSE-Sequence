"""Regression checks for the isolated Pauly SLR Python baseline port."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from examples import v184_rf_tools as slr  # noqa: E402


def _bloch_profile(rf: np.ndarray, offsets_hz: np.ndarray, dwell_s: float,
                   initial=(0.0, 0.0, 1.0)) -> np.ndarray:
    """Independent exact piecewise-constant Bloch rotations from +Mz.

    RF samples are interpreted as radians of on-resonance rotation per sample,
    matching the Pauly inverse-SLR convention. The offset is held constant
    during each sample. Only final |Mxy| is returned.
    """
    x = np.full(offsets_hz.shape, initial[0], dtype=np.float64)
    y = np.full(offsets_hz.shape, initial[1], dtype=np.float64)
    z = np.full(offsets_hz.shape, initial[2], dtype=np.float64)
    for sample in np.asarray(rf, dtype=np.complex128):
        bx = sample.real
        by = sample.imag
        bz = 2 * np.pi * offsets_hz * dwell_s
        norm = np.sqrt(bx * bx + by * by + bz * bz)
        angle = -norm
        safe = np.where(norm > 0, norm, 1.0)
        nx, ny, nz = bx / safe, by / safe, bz / safe
        c, s = np.cos(angle), np.sin(angle)
        dot = nx * x + ny * y + nz * z
        cx, cy, cz = ny * z - nz * y, nz * x - nx * z, nx * y - ny * x
        x, y, z = (x * c + cx * s + nx * dot * (1 - c),
                   y * c + cy * s + ny * dot * (1 - c),
                   z * c + cz * s + nz * dot * (1 - c))
    return x + 1j * y


def _profile_targets(n: int, tbw: float, ptype: str, offsets_hz: np.ndarray) -> np.ndarray:
    if ptype == "ex":
        scale, d1, d2 = np.sqrt(0.5), np.sqrt(slr.RIPPLE90 / 2), slr.RIPPLE180 / np.sqrt(2)
    else:
        scale, d1, d2 = 1.0, slr.RIPPLE90 / 4, np.sqrt(slr.RIPPLE180)
    beta = scale * slr._dzlp_beta(n, tbw, d1, d2)
    # Polynomial response evaluated at the physical normalized frequency.
    phase = np.exp(-2j * np.pi * offsets_hz[:, None] * slr.DT_US * 1e-6
                   * np.arange(n)[None, :])
    b = phase @ beta
    a = slr._b2a(beta)
    aa = phase @ a
    if ptype == "ex":
        return np.abs(2 * np.conj(aa) * b)
    return np.abs(b) ** 2


def test_inverse_slr_matches_c_complex_recursion():
    """A complex fixture catches an accidental conjugation in alpha update."""
    beta = np.array([0.12 + 0.03j, 0.31 - 0.07j, -0.09 + 0.04j, 0.2 + 0.01j])
    a0 = slr._b2a(beta)
    a, b = a0.copy(), beta.copy()
    expected = np.zeros(len(beta), dtype=np.complex128)
    for j in range(len(beta) - 1, -1, -1):
        aj, bj = a[j], b[j]
        cj = np.sqrt(1 / (1 + abs(bj) ** 2 / abs(aj) ** 2))
        sj = np.conj(bj / aj) * cj
        expected[j] = 2 * np.arctan2(abs(sj), cj) * np.exp(1j * np.angle(sj))
        aa = cj * a[:j + 1] + sj * b[:j + 1]
        bb = -sj * np.conj(a[:j + 1]) + cj * b[:j + 1]
        if j:
            a[:j], b[:j] = aa[1:], bb[:j]
    np.testing.assert_allclose(slr._b2rf(beta), expected, rtol=2e-13, atol=2e-13)


def test_native_float_pulse_matches_slr_target_profiles():
    """The unscaled native output should realize its filter-designed profile."""
    tbw = 2.6
    offsets = np.linspace(-1800, 1800, 361)
    for ptype in ("ex", "se"):
        rf = slr._dzrf(128, tbw, ptype)
        if ptype == "ex":
            actual = np.abs(_bloch_profile(rf, offsets, slr.DT_US * 1e-6))
        else:
            # A refocusing pulse transfers transverse magnetization to its
            # conjugate. Probe x and y basis states and recover that coefficient.
            mx = _bloch_profile(rf, offsets, slr.DT_US * 1e-6, (1, 0, 0))
            my = _bloch_profile(rf, offsets, slr.DT_US * 1e-6, (0, 1, 0))
            actual = np.abs((mx + 1j * my) / 2)
        target = _profile_targets(len(rf), tbw, ptype, offsets)
        # Bloch and SLR transform conventions can differ by a global phase,
        # but their transverse magnitudes should agree over the design band.
        inband = np.abs(offsets) <= (tbw - slr._dinf(
            np.sqrt(slr.RIPPLE90 / 2) if ptype == "ex" else slr.RIPPLE90 / 4,
            slr.RIPPLE180 / np.sqrt(2) if ptype == "ex" else np.sqrt(slr.RIPPLE180),
        )) / (2 * len(rf) * slr.DT_US * 1e-6)
        err = np.sqrt(np.mean((actual[inband] - target[inband]) ** 2))
        assert err < 0.04, (ptype, err, actual[inband].mean(), target[inband].mean())
        assert np.isfinite(actual).all()

