#!/usr/bin/env python
"""Double-angle (DAM) transmit-B1 map from two v1.83 FSE scans that differ only in the excitation angle.

    kappa = actual flip / nominal flip      (1.0 = the console RF calibration is exact at that voxel)

Naive DAM: S(2a)/S(a) = 2 cos(kappa*a), so kappa = arccos(r/2)/a. That assumes a uniform flip across the
slice. The FSE excites with a 3-lobe sinc, so the flip varies through the slice and the naive estimate is
biased. The default estimator therefore inverts a lookup r(kappa) built by Bloch-simulating the actual
`3lobe_sinc_3kHz` frame (scanner/utilities/rfstd44.seq) through the slice: excitation at kappa*alpha,
refocusing at kappa*90*p180_scale/100, echo-1 signal = slice integral of (rephased Mxy) x |beta|^2.
Echo 1 is the centre of k-space for the centric (PE_order 1) protocols. The refocusing weighting is the
same in both scans, so it changes the lookup shape but not the cancellation of receive sensitivity, T2
and proton density.

Range: the slice-integrated high-angle signal reaches its minimum near kappa 1.35 (60/120), so the lookup
stops there; voxels beyond it are reported as NaN ('outside lookup').

kappa is defined against the nominal flip, which the pulse area sets at the slice centre. This unwindowed
sinc's passband is up to ~20% stronger than its centre, so the uniform-flip estimate (--naive) reads
kappa ~1.14 for a perfectly calibrated pulse; the lookup removes that bias.
--t1 adds a steady-state correction for incomplete recovery (TR is read from the scans).

Usage:
  python tools/b1_dam_map.py LOW.MRD HIGH.MRD [--out DIR] [--t1 3.0] [--snr-min 20] [--naive]
  python tools/b1_dam_map.py --selftest
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RF_LIBRARY = ROOT/"scanner/utilities/rfstd44.seq"
RF_FRAME = "3lobe_sinc_3kHz"


# ----------------------------------------------------------------------------------------------- model
def pulse_waveform():
    """Normalised amplitude samples (area 1) and dwell (s) of the FSE excitation/refocusing frame."""
    sys.path.insert(0, str(ROOT))
    from dwfse.vendor_seq import decode
    frame = decode(RF_LIBRARY).frame(RF_FRAME)
    w = frame.samples.astype(float)
    return w/w.sum(), frame.wait_ticks*1e-7


def cayley_klein(w, dwell, flips_rad, offsets_hz):
    """Spinor parameters (a, b) after the pulse, for every flip (rows) and off-resonance (columns)."""
    flips = np.asarray(flips_rad, float)[:, None]
    dz = 2*np.pi*np.asarray(offsets_hz, float)[None, :]*dwell          # precession per sample (rad)
    a = np.ones((flips.shape[0], dz.shape[1]), complex)
    b = np.zeros_like(a)
    for wk in w:
        dx = flips*wk                                                    # nutation per sample (rad)
        phi = np.sqrt(dx**2 + dz**2)
        safe = np.where(phi > 0, phi, 1.0)
        s = np.sin(phi/2)
        ca, cb = np.cos(phi/2) - 1j*(dz/safe)*s, -1j*(dx/safe)*s
        a, b = ca*a - np.conj(cb)*b, cb*a + np.conj(ca)*b
    return a, b


def echo1_signal(kappas, alpha_deg, refocus_deg, t1_s=None, tr_s=None, n_offsets=241):
    """Slice-integrated echo-1 signal for each kappa, excitation alpha_deg, refocusing refocus_deg."""
    w, dwell = pulse_waveform()
    duration = len(w)*dwell
    f = np.linspace(-4.0, 4.0, n_offsets)/duration*4                     # +/-16/T covers the side lobes
    k = np.asarray(kappas, float)
    a, b = cayley_klein(w, dwell, np.deg2rad(alpha_deg)*k, f)
    mxy = 2*np.conj(a)*b
    mz = np.abs(a)**2 - np.abs(b)**2
    # rephase to the isodelay (pulse centre); choose the sign convention that refocuses a small tip
    cand = [np.exp(s*1j*np.pi*f*duration) for s in (1, -1)]
    small_a, small_b = cayley_klein(w, dwell, [np.deg2rad(10)], f)
    small = 2*np.conj(small_a)*small_b
    rephase = max(cand, key=lambda c: abs(np.sum(small*c)))
    mxy = mxy*rephase[None, :]
    _, br = cayley_klein(w, dwell, np.deg2rad(refocus_deg)*k, f)
    sig = mxy*np.abs(br)**2
    if t1_s and tr_s:
        e1 = np.exp(-tr_s/t1_s)
        sig = sig*(1 - e1)/(1 - e1*mz)                                   # even number of near-180 inversions
    return np.abs(sig.sum(axis=1))


def lookup(alpha_low, alpha_high, refocus_deg, t1_s=None, tr_s=None):
    """kappa grid and r(kappa) = S_high/S_low, restricted to the monotonic branch."""
    kap = np.arange(0.2, 1.6001, 0.01)
    r = echo1_signal(kap, alpha_high, refocus_deg, t1_s, tr_s)/echo1_signal(kap, alpha_low, refocus_deg, t1_s, tr_s)
    stop = np.argmax(np.diff(r) >= 0) if np.any(np.diff(r) >= 0) else len(r) - 1
    return kap[:stop+1], r[:stop+1]


def invert(ratio, kap, r):
    """kappa for each measured ratio (NaN outside the tabulated, monotonic range)."""
    out = np.interp(ratio, r[::-1], kap[::-1], left=np.nan, right=np.nan)
    return np.where(np.isfinite(ratio), out, np.nan)


def naive_kappa(ratio, alpha_low):
    return np.degrees(np.arccos(np.clip(ratio/2, -1, 1)))/alpha_low


# ------------------------------------------------------------------------------------------------- data
def ppr_var(text, name):
    m = re.search(rf"^:\w+\s+{name},\s*(-?[\d.]+)", text, re.M | re.I)
    return float(m[1]) if m else None


def reconstruct(mrd, out_dir):
    """Magnitude images (N, samples, slices, experiments) and embedded header, navigator corrections off."""
    import matplotlib
    matplotlib.use("Agg")
    sys.path.insert(0, str(ROOT/"scanner/recon"))
    import bare_bones_recon_fse as recon
    recon.save_images_mode, recon.save_nifti = None, False
    recon.nav_mode, recon.shot_nav_mode, recon.nav_report = "off", "off", False
    res = recon.run_recon(str(mrd), str(out_dir))
    return res["image"], res["header"]


def scan_info(header):
    keys = ("alpha", "p180_scale", "rfcal", "tr", "no_slices", "nav_on", "PE_order")
    info = {k: ppr_var(header, k) for k in keys}
    for tag in ("_ObserveReceiverGain", "_ObserveTransmitGain"):
        m = re.search(rf":{tag}\s+(-?\d+)", header)
        info[tag] = int(m[1]) if m else None
    off = re.search(r":FOV_OFFSETS\s+\d+((?:\s*,[^\n]*)+)", header)
    info["slice_offsets_mm"] = [float(r.split(",")[-1]) for r in off[1].strip().splitlines()] if off else None
    return info


def noise_sigma(img, frac=0.12):
    """Rayleigh sigma from the four corners of a magnitude image: sqrt(mean(I^2)/2)."""
    n0, n1 = img.shape
    c0, c1 = max(4, int(n0*frac)), max(4, int(n1*frac))
    corners = np.concatenate([img[:c0, :c1].ravel(), img[:c0, -c1:].ravel(),
                              img[-c0:, :c1].ravel(), img[-c0:, -c1:].ravel()])
    return float(np.sqrt(np.mean(corners**2)/2))


def map_kappa(low, high, alpha_low, table, snr_min):
    """table = (kap, r) from lookup(), or None for the naive uniform-flip estimator."""
    sig = noise_sigma(low)
    mask = (low > snr_min*sig) & (high > 3*sig)
    ratio = np.where(mask, high/np.where(low > 0, low, 1), np.nan)
    kappa = naive_kappa(ratio, alpha_low) if table is None else invert(ratio, *table)
    return np.where(mask, kappa, np.nan), mask, sig


def summarise(kappa, mask):
    v = kappa[np.isfinite(kappa)]
    n0, n1 = kappa.shape
    yy, xx = np.mgrid[:n0, :n1]
    centre = ((yy - n0/2)**2 + (xx - n1/2)**2) < (0.15*min(n0, n1))**2
    vc = kappa[centre & np.isfinite(kappa)]
    pct = lambda x, q: float(np.percentile(x, q)) if x.size else None
    return dict(voxels=int(v.size), mask_voxels=int(mask.sum()), median=pct(v, 50), p5=pct(v, 5), p95=pct(v, 95),
                centre_median=pct(vc, 50), centre_voxels=int(vc.size),
                outside_lookup=int(mask.sum() - v.size))


def plot(low, kappa, stats, offsets, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ns = low.shape[2]
    fig, ax = plt.subplots(ns, 3, figsize=(11, 3.4*ns), squeeze=False)
    for s in range(ns):
        z = f"z = {offsets[s]:+g} mm" if offsets and s < len(offsets) else f"slice {s+1}"
        ax[s, 0].imshow(low[:, :, s], cmap="gray"); ax[s, 0].set_title(f"low-angle image, {z}")
        im = ax[s, 1].imshow(kappa[:, :, s], cmap="RdBu_r", vmin=0.7, vmax=1.3)
        ax[s, 1].set_title(f"kappa, median {stats[s]['median']:.3f}" if stats[s]["median"] else "kappa")
        fig.colorbar(im, ax=ax[s, 1], fraction=0.046)
        v = kappa[:, :, s][np.isfinite(kappa[:, :, s])]
        ax[s, 2].hist(v, bins=60, range=(0.5, 1.5), color="0.3"); ax[s, 2].axvline(1, color="r", lw=0.8)
        ax[s, 2].set_xlabel("kappa (actual / nominal flip)")
        for a in ax[s, :2]:
            a.set_xticks([]); a.set_yticks([])
    fig.tight_layout(); fig.savefig(out, dpi=130); plt.close(fig)


# ------------------------------------------------------------------------------------------------- main
def run(low_mrd, high_mrd, out, snr_min, naive, t1):
    out.mkdir(parents=True, exist_ok=True)
    low, h_low = reconstruct(low_mrd, out/"recon_low")
    high, h_high = reconstruct(high_mrd, out/"recon_high")
    i_low, i_high = scan_info(h_low), scan_info(h_high)
    for key in ("p180_scale", "rfcal", "tr", "no_slices", "_ObserveReceiverGain", "_ObserveTransmitGain"):
        if i_low[key] != i_high[key]:
            print(f"WARNING: {key} differs between scans: {i_low[key]} vs {i_high[key]}")
    if i_low["slice_offsets_mm"] != i_high["slice_offsets_mm"]:
        print("WARNING: slice offsets differ between scans")
    a_lo, a_hi = i_low["alpha"], i_high["alpha"]
    if not (a_lo and a_hi and abs(a_hi - 2*a_lo) < 1e-6):
        sys.exit(f"alpha must double between scans (got {a_lo} and {a_hi}); pass LOW first, then HIGH")
    refocus = 90*i_low["p180_scale"]/100
    tr_s = i_low["tr"]/1000 if t1 else None
    if t1 is None and i_low["tr"] < 5000*3:
        print(f"NOTE: TR {i_low['tr']:.0f} ms < 5 x 3 s; pass --t1 <seconds> to correct incomplete recovery")
    lo, hi = low[..., 0], high[..., 0]                                  # first experiment (b10)
    table = None if naive else lookup(a_lo, a_hi, refocus, t1, tr_s)
    if table is not None:
        print(f"lookup: r(kappa=1) = {np.interp(1.0, *table):.3f} (uniform-flip DAM would be "
              f"{2*np.cos(np.radians(a_lo)):.3f}); valid for kappa {table[0][0]:.2f}-{table[0][-1]:.2f}")
    kappa = np.full(lo.shape, np.nan)
    stats = []
    for s in range(lo.shape[2]):
        k, m, sig = map_kappa(lo[:, :, s], hi[:, :, s], a_lo, table, snr_min)
        kappa[:, :, s] = k
        st = summarise(k, m); st.update(noise_sigma=sig, slice_mm=(i_low["slice_offsets_mm"] or [None]*99)[s])
        stats.append(st)
        print(f"slice {s+1}: median kappa {st['median']}, centre {st['centre_median']}, "
              f"5-95% {st['p5']}-{st['p95']}, voxels {st['voxels']} (outside lookup {st['outside_lookup']})")
    np.save(out/"kappa.npy", kappa)
    try:
        import nibabel as nib
        nib.save(nib.Nifti1Image(np.transpose(kappa, (1, 0, 2)).astype(np.float32), np.eye(4)), out/"kappa.nii.gz")
    except ImportError:
        pass
    plot(lo, kappa, stats, i_low["slice_offsets_mm"], out/"kappa.png")
    summary = dict(low=str(low_mrd), high=str(high_mrd), alpha=[a_lo, a_hi], refocus_deg=refocus,
                   estimator="naive arccos" if naive else f"Bloch lookup ({RF_FRAME}, echo 1)",
                   t1_correction_s=t1, snr_min=snr_min, scans=dict(low=i_low, high=i_high), slices=stats)
    (out/"kappa_summary.json").write_text(json.dumps(summary, indent=2))
    print(f"wrote {out/'kappa.png'}, kappa.npy, kappa_summary.json")
    print("Scale the console RF by 1/kappa (centre median) only if it is uniform; kappa maps B1 non-uniformity.")


def selftest():
    w, dwell = pulse_waveform()
    assert len(w) == 668 and abs(dwell - 2e-6) < 1e-12
    # on resonance, a hard-scaled spinor must give the nominal flip
    a, b = cayley_klein(w, dwell, [np.pi/2], [0.0])
    assert abs(np.degrees(np.arccos(np.abs(a[0, 0])**2 - np.abs(b[0, 0])**2)) - 90) < 1e-6
    kap, r = lookup(60, 120, 180)
    assert kap[0] == 0.2 and kap[-1] > 1.3 and np.all(np.diff(r) < 0), "lookup must be monotonic to kappa 1.3"
    naive_at_1 = naive_kappa(np.interp(1.0, kap, r), 60)
    print(f"lookup r(1.0) = {np.interp(1.0, kap, r):.4f} (uniform-flip DAM: 1.0000); "
          f"naive arccos would report kappa {naive_at_1:.3f} for a perfect calibration")
    # synthetic phantom: kappa ramp 0.7..1.3 over a disk, Rician noise at SNR 60 (low image)
    rng = np.random.default_rng(1)
    n = 96
    yy, xx = np.mgrid[:n, :n]
    disk = (yy - n/2)**2 + (xx - n/2)**2 < (0.4*n)**2
    truth = 0.7 + 0.6*xx/(n - 1)
    s_lo = np.interp(truth, kap, echo1_signal(kap, 60, 180))
    s_hi = np.interp(truth, kap, echo1_signal(kap, 120, 180))
    scale = 60/np.median(s_lo[disk])
    def rician(s):
        return np.abs(s*scale*disk + rng.normal(size=s.shape) + 1j*rng.normal(size=s.shape))
    k, m, _ = map_kappa(rician(s_lo), rician(s_hi), 60, (kap, r), snr_min=10)
    err = (k - truth)[np.isfinite(k)]
    print(f"synthetic: {err.size} voxels, median error {np.median(err):+.4f}, 95% |error| {np.percentile(np.abs(err), 95):.4f}")
    assert abs(np.median(err)) < 0.005 and np.percentile(np.abs(err), 95) < 0.05
    print("SELFTEST PASS")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mrd", nargs="*", type=Path, help="LOW-angle MRD, then HIGH-angle MRD")
    ap.add_argument("--out", type=Path, default=None, help="output folder (default: <LOW folder>/b1_map)")
    ap.add_argument("--snr-min", type=float, default=20.0, help="mask: low-angle SNR threshold")
    ap.add_argument("--t1", type=float, default=None, help="phantom T1 (s) for the incomplete-recovery correction")
    ap.add_argument("--naive", action="store_true", help="uniform-flip arccos estimator instead of the Bloch lookup")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if len(a.mrd) != 2:
        ap.error("give exactly two MRDs: LOW then HIGH")
    run(a.mrd[0], a.mrd[1], a.out or a.mrd[0].parent/"b1_map", a.snr_min, a.naive, a.t1)


if __name__ == "__main__":
    main()
