"""Automatic phase correction for multi-shot DW-FSE.

Two errors, both characterised on the 20 October in-vivo data
(docs/physical_scanner_experiments_2026-10-20.md):

* Per-echo, deterministic: the off-centre slice phase. The volume navigator
  measures it; subtracting its per-echo phase (relative to echo 1) took
  off-centre b0 ghosting from 0.14-0.20 to 0.03-0.07 GEF.
* Per-shot, random: tissue motion during the diffusion gradients. One
  constant + readout-linear phase per shot took the median ghosted b6000 GEF
  from 0.47 to 0.12. nav_on 2 measures it (shot_navigator.py); the
  image-based estimate here works for any multi-shot scan, and also refines
  what the navigator leaves.

GEF (ghost energy fraction) = fraction of the object's signal energy found
outside the head support, in the object's readout columns.
"""
import numpy as np
from scipy import ndimage


# --- per-echo phase from the volume navigator ---------------------------------

def echo_inner_products(volume_nav):
    """sum_x nav_e conj(nav_1) for every echo; the angle is echo e's phase vs echo 1."""
    return np.sum(volume_nav * np.conj(volume_nav[:1]), axis=1)


def apply_echo_phase(k_img, phase, etl):
    """Remove a per-echo constant phase from k-space rows in acquisition order."""
    echo = np.arange(len(k_img)) % etl
    return k_img * np.exp(-1j * phase[echo])[:, None]


def volume_echo_phase(k_img, k_ref, etl, noise_sigma, snr_min=5.0):
    """Residual per-echo phase of one volume against a reference, from its own imaging echoes.

    Both inputs are imaging rows in acquisition order (shot-major, ETL echoes per
    shot) after the b0 echo phase. Per row, c = sum_x k conj(k_ref); each shot's
    echo-1 phase (k-space centre) is removed as that shot's constant, and the
    result is summed over shots per echo. Centric order puts half the shots at
    -ky and half at +ky with the same echo, so a real diffusion attenuation adds
    conjugate phases that cancel in the sum, leaving the phase common to the echo.

    This is the diffusion-gradient-dependent CPMG phase of 3 Nov testE: up to
    ~90 deg on echo 2 for +y-heavy Delta15 rows, the same sign at -ky and +ky (not
    a ky shift), absent at b0. The b0-pooled navigator phase cannot see it.

    Echoes whose sum is below snr_min x its noise hold the last reliable value.
    Returns (phase rad relative to echo 1, per-echo SNR).
    """
    c = np.sum(k_img * np.conj(k_ref), axis=1).reshape(-1, etl)
    s = (c * np.exp(-1j * np.angle(c[:, :1]))).sum(0)
    noise = noise_sigma * np.sqrt((np.linalg.norm(k_ref, axis=1) ** 2).reshape(-1, etl).sum(0))
    snr = np.abs(s) / np.maximum(noise, 1e-30)
    phase = np.angle(s * np.conj(s[0]))
    for e in range(1, etl):
        if snr[e] < snr_min:
            phase[e] = phase[e - 1]
    return phase, snr


# --- support and ghost metric -------------------------------------------------

def _otsu(v):
    hist, edges = np.histogram(v[np.isfinite(v)], 256)
    c = (edges[:-1] + edges[1:]) / 2
    w0 = np.cumsum(hist)
    w1 = w0[-1] - w0
    m0 = np.cumsum(hist * c) / np.maximum(w0, 1)
    m1 = (np.sum(hist * c) - np.cumsum(hist * c)) / np.maximum(w1, 1)
    return c[np.argmax(w0 * w1 * (m0 - m1) ** 2)]


def support_mask(ref, dilate=3):
    """Head support from a low-b magnitude image (row = PE, col = readout).

    Otsu threshold of the smoothed image, largest component, holes filled,
    dilated. Returns None when no object is found.
    """
    sm = ndimage.gaussian_filter(np.asarray(ref, float), 1.0)
    m = sm > _otsu(sm)
    lab, n = ndimage.label(m)
    if n == 0:
        return None
    m = lab == 1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1)))
    m = ndimage.binary_fill_holes(m)
    return ndimage.binary_dilation(m, iterations=dilate) if dilate else m


def _regions(support, col_margin=2, noise_gap=8, edge=4):
    ny, nx = support.shape
    cols = np.flatnonzero(support.any(0))
    c0, c1 = cols.min(), cols.max()
    obj = np.zeros(nx, bool)
    obj[max(c0 - col_margin, 0):c1 + col_margin + 1] = True
    noise_cols = np.zeros(nx, bool)
    noise_cols[edge:max(c0 - noise_gap, edge)] = True
    noise_cols[min(c1 + noise_gap + 1, nx - edge):nx - edge] = True
    noise = np.zeros_like(support)
    noise[edge:ny - edge, noise_cols] = True
    return obj[None, :] & ~support, noise


def ghost_fraction(img, support):
    """GEF with the Rayleigh noise floor removed; NaN when undefined."""
    ghost, noise = _regions(support)
    mag = np.abs(img)
    sigma = np.median(mag[noise]) / np.sqrt(2 * np.log(2)) if noise.any() else 0.0
    e_sup = max(float(np.sum(mag[support] ** 2 - 2 * sigma ** 2)), 0.0)
    e_gh = max(float(np.sum(mag[ghost] ** 2 - 2 * sigma ** 2)), 0.0)
    return e_gh / (e_gh + e_sup) if e_gh + e_sup > 0 else float("nan")


# --- image-based per-shot phase -----------------------------------------------

def _hybrid(k):
    return np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(k, axes=1), axis=1), axes=1)


def image_from_kspace(k):
    return np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(k, axes=(0, 1)), axes=(0, 1)), axes=(0, 1))


def image_shot_phase(k_sorted, shot_of_row, support, n_iter=60,
                     b_grid=np.linspace(-12, 12, 241)):
    """Support-constrained per-shot constant + readout-linear phase.

    Alternates between zeroing the image outside the support and fitting, per
    shot, the a + b*xn (xn = readout position in FOV units) that best maps the
    measured hybrid rows onto that model. Same method as
    docs/data/oct20_ghost.pocs_phase, which agreed with a ghost-energy
    autofocus within 0.01 GEF. Returns the corrected k-space and the phases
    (a, b) that were applied as exp(+i (a + b xn)).
    """
    h0 = _hybrid(k_sorted)
    nx = h0.shape[1]
    xn = (np.arange(nx) - nx // 2) / nx
    basis = np.exp(-1j * b_grid[:, None] * xn[None, :])
    shots = np.unique(shot_of_row)
    rows = [np.flatnonzero(shot_of_row == s) for s in shots]
    a = np.zeros(len(shots))
    b = np.zeros(len(shots))

    def corrected():
        ph = np.zeros(h0.shape)
        for i, r in enumerate(rows):
            ph[r] = a[i] + b[i] * xn
        return h0 * np.exp(1j * ph)

    for _ in range(n_iter):
        img = np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(corrected(), axes=0), axis=0), axes=0)
        model = np.fft.fftshift(np.fft.fft(np.fft.ifftshift(img * support, axes=0), axis=0), axes=0)
        cross = model * np.conj(h0)
        for i, r in enumerate(rows):
            s = basis @ cross[r].sum(0)
            j = int(np.argmax(np.abs(s)))
            b[i], a[i] = b_grid[j], np.angle(s[j])
    h = corrected()
    k = np.fft.fftshift(np.fft.fft(np.fft.ifftshift(h, axes=1), axis=1), axes=1)
    return k.astype(k_sorted.dtype), a, b


def circular_sd_deg(x):
    r = np.abs(np.mean(np.exp(1j * np.asarray(x))))
    return float(np.degrees(np.sqrt(-2 * np.log(max(r, 1e-12)))))


def navigator_agreement(nav_constants, image_a):
    """Circular SD (deg) of navigator minus image-based shot phase.

    The image-based phase is applied with the opposite sign to the
    navigator's measurement, and both have an arbitrary common offset, so a
    small spread of (nav + image) means the navigator measured the same
    per-shot phase as the image did; compare it with the spread of the
    image-based phases alone (how much motion phase there was to measure).
    """
    return dict(nav_minus_image_sd_deg=circular_sd_deg(np.asarray(nav_constants) + np.asarray(image_a)),
                image_shot_phase_sd_deg=circular_sd_deg(image_a))
