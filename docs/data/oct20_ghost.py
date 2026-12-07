"""Ghost metrics and per-shot phase autofocus for the 2026-10-20 in-vivo session.

Conventions (image[row, col]; row = phase encode, col = readout):
* support      head support from a low-b reference magnitude: Otsu-type threshold on the smoothed image,
               largest component, hole-filled, dilated by `dil` px. Ghosts are counted outside it.
* sigma        robust Rayleigh noise from readout-side background columns (median / sqrt(2 ln 2)); robust to
               isolated PE streaks that occupy a few columns.
* GEF          ghost energy fraction = E_ghost / (E_ghost + E_support), where E_R = sum_R (I^2 - 2 sigma^2).
               Ghost region = object columns (support columns +/- 2 px) outside the support. Phase-only errors
               redistribute energy without changing the total (Parseval), so GEF is the fraction of the
               object's signal energy displaced along PE.
* autofocus    per-shot phase correction applied in hybrid (x, ky) space: rows of shot s are multiplied by
               exp(-i (a_s + b_s * xn)), xn = readout coordinate in [-0.5, 0.5); shot 0 is the reference.
               Parameters minimise ghost-region energy (equivalently maximise support energy).
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage, optimize


def _otsu(v):
    v = v[np.isfinite(v)]
    hist, edges = np.histogram(v, 256)
    c = (edges[:-1] + edges[1:]) / 2
    w0 = np.cumsum(hist)
    w1 = w0[-1] - w0
    m0 = np.cumsum(hist * c) / np.maximum(w0, 1)
    m1 = (np.sum(hist * c) - np.cumsum(hist * c)) / np.maximum(w1, 1)
    return c[np.argmax(w0 * w1 * (m0 - m1) ** 2)]


def support_mask(ref, dil=3, level=None):
    """Head support from a low-b magnitude image."""
    sm = ndimage.gaussian_filter(np.asarray(ref, float), 1.0)
    thr = _otsu(sm) if level is None else level * np.percentile(sm, 99.5)
    m = sm > thr
    lab, n = ndimage.label(m)
    if n == 0:
        raise ValueError("empty support")
    m = lab == (1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    m = ndimage.binary_fill_holes(m)
    return ndimage.binary_dilation(m, iterations=dil) if dil else m


def regions(support, col_margin=2, noise_gap=8, edge=4):
    """(support, ghost, noise) boolean masks. Noise = readout-side background columns >= noise_gap px from the
    object columns, excluding `edge` px at the image border."""
    ny, nx = support.shape
    cols = np.flatnonzero(support.any(0))
    c0, c1 = cols.min(), cols.max()
    obj_cols = np.zeros(nx, bool)
    obj_cols[max(c0 - col_margin, 0):c1 + col_margin + 1] = True
    ghost = obj_cols[None, :] & ~support
    noise_cols = np.zeros(nx, bool)
    noise_cols[edge:max(c0 - noise_gap, edge)] = True
    noise_cols[min(c1 + noise_gap + 1, nx - edge):nx - edge] = True
    noise = np.zeros_like(support)
    noise[edge:ny - edge, noise_cols] = True
    return support, ghost, noise


def sigma_robust(img, noise):
    return float(np.median(np.abs(img[noise])) / np.sqrt(2 * np.log(2)))


def ghost_metrics(img, support, sigma=None):
    sup, gh, nz = regions(support)
    I = np.abs(img)
    s = sigma_robust(I, nz) if sigma is None else sigma
    e_sup = float(np.sum(I[sup] ** 2 - 2 * s ** 2))
    e_gh = float(np.sum(I[gh] ** 2 - 2 * s ** 2))
    e_sup_c, e_gh_c = max(e_sup, 0.0), max(e_gh, 0.0)
    rms_sup = np.sqrt(max(np.mean(I[sup] ** 2) - 2 * s ** 2, 0.0))
    rms_gh = np.sqrt(max(np.mean(I[gh] ** 2) - 2 * s ** 2, 0.0))
    return dict(sigma=s, gef=e_gh_c / (e_gh_c + e_sup_c) if (e_gh_c + e_sup_c) > 0 else np.nan,
                ghost_to_signal_rms=rms_gh / rms_sup if rms_sup > 0 else np.nan,
                snr_support_rms=rms_sup / s, e_support=e_sup, e_ghost=e_gh,
                n_support=int(sup.sum()), n_ghost=int(gh.sum()))


# ------------------------------------------------------------------------------------------- autofocus
def _hybrid(k):
    """k-space (PE, RO) -> hybrid (ky, x) with centred FFT conventions of the recon."""
    return np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(k, axes=1), axis=1), axes=1)


def _image_from_hybrid(h):
    return np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(h, axes=0), axis=0), axes=0)


def apply_shot_phase(k, group, a, b):
    """Apply per-group phase exp(-i (a_g + b_g xn)) to k-space rows; returns the complex image."""
    h = _hybrid(k)
    nx = h.shape[1]
    xn = (np.arange(nx) - nx // 2) / nx
    ph = a[group][:, None] + b[group][:, None] * xn[None, :]
    return _image_from_hybrid(h * np.exp(-1j * ph))


def pocs_phase(k, support, group=None, n_iter=60, b_grid=np.linspace(-12, 12, 241)):
    """Support-constrained alternating projection estimate of per-group constant + readout-linear phase.

    Each iteration forms the image from the corrected hybrid data, zeros it outside `support`, transforms back to
    hybrid (ky, x) space and, for every group (default: every k-space row), finds the a + b*xn that best aligns the
    measured rows with that model (b by grid search maximising |sum c(x) exp(-i b xn)|, then a). Group phases are
    absolute (no reference group). Returns dict(a, b, groups, img_after, before, after, line_a, line_b)."""
    if group is None:
        group = np.arange(k.shape[0])
    groups = np.unique(group)
    h0 = _hybrid(k)
    nx = h0.shape[1]
    xn = (np.arange(nx) - nx // 2) / nx
    E = np.exp(-1j * b_grid[:, None] * xn[None, :])            # (nb, nx)
    a = np.zeros(len(groups))
    b = np.zeros(len(groups))
    idx = [np.flatnonzero(group == gval) for gval in groups]
    sup_f = support.astype(float)

    def corrected(a, b):
        ph = np.zeros(h0.shape)
        for i, rows in enumerate(idx):
            ph[rows] = a[i] + b[i] * xn[None, :]
        return h0 * np.exp(1j * ph)

    for _ in range(n_iter):
        img = _image_from_hybrid(corrected(a, b))
        model = np.fft.fftshift(np.fft.fft(np.fft.ifftshift(img * sup_f, axes=0), axis=0), axes=0)
        cprod = model * np.conj(h0)                               # (ky, x): phase that maps measured -> model
        for i, rows in enumerate(idx):
            cx = cprod[rows].sum(0)
            s = E @ cx
            j = int(np.argmax(np.abs(s)))
            b[i] = b_grid[j]
            a[i] = np.angle(s[j])
    img0 = _image_from_hybrid(h0)
    img1 = _image_from_hybrid(corrected(a, b))
    return dict(a=a, b=b, groups=groups, img_before=img0, img_after=img1,
                before=ghost_metrics(img0, support), after=ghost_metrics(img1, support))


def autofocus_kyshift(k, group, support, init=None, max_shift=1.5):
    """Per-group constant + readout-linear phase + phase-encode-linear phase (a fractional ky displacement d_g of
    that group's rows, in rows). A linear phase along y in a group's object image displaces its samples in ky, which
    the constant/readout-linear model cannot represent. The image is the adjoint (direct, non-uniform) transform
    along ky with rows at r - N/2 + d_g; with d = 0 it equals the ordinary FFT reconstruction. `init` = result of
    pocs_phase/autofocus for (a, b). Group 0 is the reference for a and d. Returns dict like autofocus plus d."""
    groups = np.unique(group)
    G = len(groups)
    gidx = np.searchsorted(groups, group)
    sup, gh, nz = regions(support)
    h = _hybrid(k)
    N, nx = h.shape
    xn = (np.arange(nx) - nx // 2) / nx
    y = np.arange(N) - N // 2
    r = np.arange(N) - N // 2

    def image(a, b, d):
        hc = h * np.exp(-1j * (a[gidx][:, None] + b[gidx][:, None] * xn[None, :]))
        E = np.exp(2j * np.pi * np.outer(y, r + d[gidx]) / N) / N
        return E @ hc

    a0 = np.zeros(G) if init is None else np.asarray(init["a"], float) - init["a"][0]
    b0 = np.zeros(G) if init is None else np.asarray(init["b"], float) - init["b"][0]

    def unpack(p):
        a = np.concatenate([[0.0], p[:G - 1]])
        b = np.concatenate([[0.0], p[G - 1:2 * G - 2]])
        d = np.concatenate([[0.0], np.clip(p[2 * G - 2:], -max_shift, max_shift)])
        return a, b, d

    def cost(p):
        return float(np.sum(np.abs(image(*unpack(p))[gh]) ** 2))

    p0 = np.concatenate([a0[1:], b0[1:], np.zeros(G - 1)])
    best = optimize.minimize(cost, p0, method="Powell", options=dict(maxiter=40000, xtol=1e-3, ftol=1e-8))
    a, b, d = unpack(best.x)
    img0 = image(np.zeros(G), np.zeros(G), np.zeros(G))
    img1 = image(a, b, d)
    return dict(a=a, b=b, d=d, groups=groups, img_before=img0, img_after=img1,
                before=ghost_metrics(img0, support), after=ghost_metrics(img1, support), cost=best.fun)


def autofocus(k, group, support, linear=True, n_starts=6, seed=0):
    """Per-group constant (+ readout-linear) phase minimising ghost energy. group: (PE,) int labels per k-space row
    (rows with label < 0 are left unchanged). Returns dict(a, b, img, before, after)."""
    groups = np.unique(group[group >= 0])
    G = len(groups)
    gmap = np.full(group.shape, G, int)            # extra label G = untouched rows
    for i, g in enumerate(groups):
        gmap[group == g] = i
    sup, gh, nz = regions(support)
    h = _hybrid(k)
    nx = h.shape[1]
    xn = (np.arange(nx) - nx // 2) / nx

    def unpack(p):
        a = np.zeros(G + 1)
        b = np.zeros(G + 1)
        a[1:G] = p[:G - 1]
        if linear:
            b[1:G] = p[G - 1:]
        return a, b

    def cost(p):
        a, b = unpack(p)
        img = _image_from_hybrid(h * np.exp(-1j * (a[gmap][:, None] + b[gmap][:, None] * xn[None, :])))
        return float(np.sum(np.abs(img[gh]) ** 2))

    npar = (G - 1) * (2 if linear else 1)
    rng = np.random.default_rng(seed)
    best = None
    starts = [np.zeros(npar)] + [np.concatenate([rng.uniform(-np.pi, np.pi, G - 1),
                                                 np.zeros(npar - (G - 1))]) for _ in range(n_starts - 1)]
    for p0 in starts:
        r = optimize.minimize(cost, p0, method="Powell", options=dict(maxiter=20000, xtol=1e-3, ftol=1e-7))
        if best is None or r.fun < best.fun:
            best = r
    a, b = unpack(best.x)
    img0 = _image_from_hybrid(h)
    img1 = _image_from_hybrid(h * np.exp(-1j * (a[gmap][:, None] + b[gmap][:, None] * xn[None, :])))
    return dict(a=a[:G], b=b[:G], groups=groups, img_before=img0, img_after=img1,
                before=ghost_metrics(img0, support), after=ghost_metrics(img1, support), cost=best.fun)
