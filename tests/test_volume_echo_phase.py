"""Per-volume echo phase (phase_correction.volume_echo_phase) recovers a ky-even per-echo phase."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scanner/recon'))
import bare_bones_recon_fse as recon
import phase_correction as pc

ETL, N = 16, 128


def _image(seed=0):
    """Real, textured object (signal at every ky), rows = PE."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[:N, :N]
    inside = (((y - 60) / 18.0) ** 2 + ((x - 64) / 24.0) ** 2) < 1
    return inside * (1 + 0.5 * rng.random((N, N)))


def _rows(img):
    """Centric acquisition-order k-space rows (shot-major) of an image."""
    k = np.fft.fftshift(np.fft.fft2(np.fft.ifftshift(img)))
    return k[recon.pe_rows(N, ETL, 1)]


def _distorted(k, truth, seed=1):
    rng = np.random.default_rng(seed)
    shot = np.repeat(rng.uniform(-np.pi, np.pi, N // ETL), ETL)
    return k * np.exp(1j * (truth[np.arange(N) % ETL] + shot))[:, None]


TRUTH = np.r_[0.0, -1.5, 0.1, -1.2, np.linspace(-0.8, -0.4, ETL - 4)]


def test_recovers_echo_phase_with_shot_phases_and_uniform_attenuation():
    img = _image()
    phase, snr = pc.volume_echo_phase(_distorted(0.5 * _rows(img), TRUTH), _rows(img), ETL, noise_sigma=1e-3)
    np.testing.assert_allclose(np.angle(np.exp(1j * (phase - TRUTH))), 0, atol=1e-6)
    assert np.all(snr > 5)


def test_spatially_varying_real_attenuation_cancels_between_ky_halves():
    img = _image()
    y = np.arange(N)[:, None] * np.ones((1, N))
    atten = 0.3 + 0.4 * (y - 40) / 40                         # real, varies along PE like a diffusion map
    phase, _ = pc.volume_echo_phase(_distorted(_rows(atten * img), TRUTH), _rows(img), ETL, noise_sigma=1e-3)
    err = np.degrees(np.abs(np.angle(np.exp(1j * (phase - TRUTH)))))
    assert err[:6].max() < 5


def test_reference_itself_gives_zero_and_low_snr_echoes_hold():
    ref = _rows(_image())
    phase, _ = pc.volume_echo_phase(ref, ref, ETL, noise_sigma=1e-3)
    np.testing.assert_allclose(phase, 0, atol=1e-9)
    vol = ref * np.exp(1j * np.r_[0.0, 0.7, np.zeros(ETL - 2)][np.arange(N) % ETL])[:, None]
    vol[np.arange(N) % ETL >= 2] *= 1e-6                     # echoes 3+ carry no signal
    phase, snr = pc.volume_echo_phase(vol, ref, ETL, noise_sigma=1.0, snr_min=5.0)
    assert phase[1] == phase[2] == phase[-1] and abs(phase[1] - 0.7) < 1e-6


def test_default_mode_is_b0_only():
    assert recon.echo_phase_mode == "b0" and recon.output_suffix == ""
