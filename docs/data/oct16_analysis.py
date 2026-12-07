"""2026-10-16 water-phantom calibration: every table and figure of the report.

Run from the repository root:  python docs/data/oct16_analysis.py
Reads the MRDs read-only (experiments/FSE-DWI_10-16-2026_v183_cal*). Writes
  docs/data/oct16_results.json, docs/data/oct16_*.csv
  docs/figures/physical_scanner_2026-10-16/*.png
Images: plain centric-reordered FFT magnitude, navigator corrections off (tools/b1_dam_map.reconstruct).
Navigator analyses use the first ETL raw views (nav_on 1) of the b10 volume.
Orientation: image[row, col]; row = phase encode (logical y), col = readout (logical x).
"""
from contextlib import redirect_stdout
from pathlib import Path
import csv
import importlib.util
import io
import json
import re
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))
import b1_dam_map as b1  # noqa: E402
import offcentre_phase_cal as opc  # noqa: E402

_spec = importlib.util.spec_from_file_location("plan", ROOT/"experiments/2026-10-16_water_calibration_plan/analyse.py")
plan = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(plan)

DATA, FIG = ROOT/"docs/data", ROOT/"docs/figures/physical_scanner_2026-10-16"
FIG.mkdir(parents=True, exist_ok=True)
CACHE = ROOT/"runs/oct16_cache"
TAGS = ["B1", "B2", "B3", "B4", "B5", "B6", "C1", "C2", "S0", "S1", "K0", "K1", "Km", "Kp", "X1", "K0i", "X7"]
TIER = dict(B1="1B", B2="1B", B3="1B", B4="1B", B5="1B", B6="1B (added)", C1="1C", C2="1C", S0="2A", S1="2A",
            K0="2A/2B", K1="2A", Km="2B", Kp="2B", X1="2C", K0i="2C", X7="2C")
T1_S = 3.0          # assumed water T1 at 9.4 T for the DAM recovery correction (also reported without it)
PHASE_UNIT_DEG = 0.225


def mrd(tag):
    return ROOT/f"experiments/FSE-DWI_10-16-2026_v183_cal{tag}/FSE-DWI_10-16-2026_v183_cal{tag}.MRD"


def header(tag):
    return plan.header(mrd(tag))


def var(text, name, default=None):
    v = opc._var(text, name, default)
    return v


def info(tag):
    t = header(tag)
    g = lambda k: int(re.search(rf":_Observe{k}Gain\s+(-?\d+)", t)[1])
    return dict(tag=tag, tier=TIER[tag], start=int(re.search(r":AcquisitionStartTime\s+(\d+)", t)[1]),
                slices=[float(z) for z in opc.read_slice_offsets(t)], mode=int(var(t, "v183_phmode", 0)),
                phcal=int(var(t, "v183_phcal", 0)), phcor0=int(var(t, "phcor0", 0)), p180=int(var(t, "p180_scale")),
                alpha=int(var(t, "alpha")), interleave=int(var(t, "slice_interleave", 1)), tr=int(var(t, "tr")),
                dummies=int(var(t, "no_disacq")), rx=g("Receiver"), tx=g("Transmit"), rfcal=int(var(t, "rfcal")))


def image(tag):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE/f"{tag}.npy"
    if not f.exists():
        with redirect_stdout(io.StringIO()):
            img, _ = b1.reconstruct(mrd(tag), CACHE/f"recon_{tag}")
        np.save(f, img[..., 0].astype(np.float32))
    return np.load(f)


def nav_amp(tag):
    nav, z, _ = plan.navigator(mrd(tag))
    return np.sqrt(np.sum(np.abs(nav)**2, axis=-1)), z          # (slices, ETL)


def phase_fit(tag):
    """Per-slice (s, h) using the smaller-|s| representation: mode 0 has no ramp (unambiguous at +/-1.2 mm)."""
    sc = opc.analyse_scan(opc.read_scan(mrd(tag)))
    out = []
    for s in sc["slices"]:
        if sc["phmode"] == 0 and abs(s["alias_s"]) < abs(s["s"]):
            s = dict(s, s=s["alias_s"], h=s["alias_h"], alias_s=s["s"], alias_h=s["h"])
        out.append(s)
    return out


def ghost_ratio(img):
    """Ghost energy along phase encode, inside the object's readout extent, relative to the object mean."""
    obj = ndimage.binary_fill_holes(img > 0.3*np.percentile(img, 99))
    big = ndimage.binary_dilation(obj, iterations=4)
    cols = np.where(obj.any(axis=0))[0]
    if cols.size == 0:
        return float("nan")
    incol = np.zeros_like(obj); incol[:, cols.min():cols.max()+1] = True
    outcol = ~ndimage.binary_dilation(incol, iterations=4)
    ghost = img[incol & ~big]; noise = img[outcol]
    return float(np.sqrt(max(np.mean(ghost**2) - np.mean(noise**2), 0))/img[obj].mean())


def write_csv(name, rows):
    with (DATA/name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


# ------------------------------------------------------------------------------------------- analyses
def acquisitions():
    rows = [info(t) for t in TAGS]
    t0 = min(r["start"] for r in rows)
    for r in rows:
        r["t_min"] = round((r["start"] - t0)/1e7/60, 2)
    rows.sort(key=lambda r: r["start"])
    return rows


def refocus_sweep(acq):
    by = {r["tag"]: r for r in acq}
    rows = []
    for tag in ["B1", "B2", "B6", "B3", "B4", "B5", "X1"]:
        amp, z = nav_amp(tag)
        c = int(np.argmin(np.abs(z)))
        a = amp[c]
        gain = 10**((by[tag]["rx"] - 30)/200)            # RX gain in 0.1 dB: normalise echo 1 to RX 30
        rows.append(dict(tag=tag, p180=by[tag]["p180"], phcor0=by[tag]["phcor0"], rx=by[tag]["rx"],
                         echo1_rx30=float(a[0]/gain), rel=[float(x) for x in a/a[0]],
                         mean_2_8=float(np.mean(a[1:]/a[0])), echo8=float(a[-1]/a[0])))
    sweep = [r for r in rows if r["phcor0"] == 200]
    fits = {}
    for label, sel in (("B1-B6", sweep), ("B1-B5 (RX 120 only)", [r for r in sweep if r["tag"] != "B6"])):
        for metric in ("mean_2_8", "echo8"):
            x = np.array([r["p180"] for r in sel], float); y = np.array([r[metric] for r in sel])
            c = np.polyfit(x, y, 2)
            # leave-one-out spread of the peak as a crude uncertainty
            loo = []
            for i in range(len(x)):
                ci = np.polyfit(np.delete(x, i), np.delete(y, i), 2)
                loo.append(-ci[1]/(2*ci[0]))
            fits[f"{label}: {metric}"] = dict(peak=float(-c[1]/(2*c[0])), loo_min=float(min(loo)), loo_max=float(max(loo)),
                                              coef=c.tolist())
    return rows, fits


def b1_map():
    lo, hi = image("C1"), image("C2")
    t = header("C1")
    refocus = 90*var(t, "p180_scale")/100
    tables = {"lookup_T1_3s": b1.lookup(60, 120, refocus, T1_S, var(t, "tr")/1000),
              "lookup_no_T1": b1.lookup(60, 120, refocus), "naive": None}
    z = opc.read_slice_offsets(t)
    res, maps = [], {}
    for name, tab in tables.items():
        k = np.full(lo.shape, np.nan)
        for s in range(lo.shape[2]):
            ks, m, sig = b1.map_kappa(lo[:, :, s], hi[:, :, s], 60, tab, 20)
            k[:, :, s] = ks
            st = b1.summarise(ks, m)
            res.append(dict(estimator=name, z_mm=z[s], median=st["median"], centre_median=st["centre_median"],
                            p5=st["p5"], p95=st["p95"], voxels=st["voxels"], noise_sigma=sig,
                            ghost_ratio_low=ghost_ratio(lo[:, :, s])))
        maps[name] = k
    np.save(CACHE/"kappa_lookup_T1_3s.npy", maps["lookup_T1_3s"])
    return res, maps, lo, z, tables


def phase_tables(acq):
    by = {r["tag"]: r for r in acq}
    rows = []
    for tag in ["K0", "K1", "Km", "Kp", "K0i", "S0", "S1", "X7", "C1", "C2"]:
        for s in phase_fit(tag):
            if s["centre"] and tag not in ("K0", "Km", "Kp"):
                pass
            rows.append(dict(tag=tag, mode=by[tag]["mode"], phcal=by[tag]["phcal"], phcor0=by[tag]["phcor0"],
                             alpha=by[tag]["alpha"], z_mm=s["z_mm"], f_hz=round(s["f_hz"]), ramp=round(s["s"], 1),
                             alternation=round(s["h"], 1), alias_ramp=round(s["alias_s"], 1),
                             alias_alt=round(s["alias_h"], 1), rms=round(s["rms_deg"], 1),
                             verdict=s["verdict"], echo_phase=s["ip_deg"]))
    return rows


def alternation_model(prows):
    """h(z, phcor0) = h0(z) + g(z)*phcor0 from Km/K0/Kp; zeros; linear zero-vs-z model."""
    out = {}
    for z in (-1.2, 0.0, 1.2):
        pts = sorted((r["phcor0"], r["alternation"]) for r in prows if r["tag"] in ("Km", "K0", "Kp") and abs(r["z_mm"] - z) < 1e-3)
        x, y = np.array(pts).T
        g, h0 = np.polyfit(x, y, 1)
        out[z] = dict(h=[float(v) for v in y], phcor0=[float(v) for v in x], slope=float(g), h0=float(h0),
                      zero_units=float(-h0/g), zero_deg=float(-h0/g*PHASE_UNIT_DEG))
    zz = np.array(list(out)); zero = np.array([out[z]["zero_deg"] for z in zz])
    a1, a0 = np.polyfit(zz, zero, 1)
    gbar = float(np.mean([out[z]["slope"] for z in (-1.2, 1.2)]))
    model = dict(zero_deg_intercept=float(a0), zero_deg_per_mm=float(a1),
                 zero_units_per_mm=float(a1/PHASE_UNIT_DEG), zero_units_intercept=float(a0/PHASE_UNIT_DEG),
                 slope_deg_per_unit_offcentre=gbar,
                 equivalent_tau_us=float(-2*a1/(360*2130)*1e6))
    # prediction of the uncorrected (phcor0 = 0) alternation at any z: h = -g * zero_units(z)
    pred = lambda z: -gbar*(a0 + a1*z)/PHASE_UNIT_DEG
    return out, model, pred


def crosstalk(acq):
    by = {r["tag"]: r for r in acq}
    rows = []
    ref_nav = ref_img = None
    for tag in ["X1", "S0", "S1", "K0", "K0i", "K1", "Km", "Kp", "X7"]:
        amp, z = nav_amp(tag)
        c = int(np.argmin(np.abs(z)))
        img = image(tag)[:, :, c]
        obj = ndimage.binary_erosion(ndimage.binary_fill_holes(img > 0.3*np.percentile(img, 99)), iterations=6)
        mean = float(img[obj].mean())
        ref_nav = ref_nav or float(amp[c, 0]); ref_img = ref_img or mean
        z_sorted = sorted(by[tag]["slices"])
        spacing = min(np.diff(z_sorted)) if len(z_sorted) > 1 else None
        rows.append(dict(tag=tag, slices=len(z), spacing_mm=spacing, interleave=by[tag]["interleave"],
                         mode=by[tag]["mode"], rx=by[tag]["rx"], centre_nav_echo1=float(amp[c, 0]),
                         rel_nav=float(amp[c, 0]/ref_nav), centre_image_mean=mean, rel_image=mean/ref_img))
    return rows


def ghosts():
    rows = []
    for tag in ["X1", "K0", "Km", "Kp", "K0i", "K1", "S0", "S1", "X7"]:
        img = image(tag); z = opc.read_slice_offsets(header(tag))
        for s, zz in enumerate(z):
            rows.append(dict(tag=tag, z_mm=zz, ghost_ratio=round(ghost_ratio(img[:, :, s]), 4)))
    return rows


# -------------------------------------------------------------------------------------------- figures
def fig_b1(maps, lo, z):
    k = maps["lookup_T1_3s"]
    fig, ax = plt.subplots(2, 4, figsize=(17, 8.4), gridspec_kw=dict(width_ratios=[1, 1, 1, 1.25]),
                           layout="constrained")
    for s in range(3):
        ax[0, s].imshow(lo[:, :, s], cmap="gray"); ax[0, s].set_title(f"alpha 60, z = {z[s]:+g} mm", fontsize=10)
        im = ax[1, s].imshow(k[:, :, s], cmap="RdBu_r", vmin=0.7, vmax=1.3)
        med = np.nanmedian(k[:, :, s])
        ax[1, s].set_title(f"kappa, median {med:.3f}", fontsize=10)
        for a in (ax[0, s], ax[1, s]):
            a.set_xticks([]); a.set_yticks([])
    fig.colorbar(im, ax=ax[1, 2], fraction=0.046, label="kappa = actual / nominal flip")
    c = 1
    rows, cols = k.shape[:2]
    obj = ndimage.binary_erosion(ndimage.binary_fill_holes(lo[:, :, c] > 0.3*np.percentile(lo[:, :, c], 99)), iterations=3)
    for name, ls in (("lookup_T1_3s", "-"), ("lookup_no_T1", "--"), ("naive", ":")):
        kk = np.where(obj, maps[name][:, :, c], np.nan)
        ax[0, 3].plot(np.arange(cols)*35/cols - 17.5, np.nanmedian(kk[rows//2-3:rows//2+4, :], axis=0), ls, label=f"{name}: readout")
        ax[1, 3].hist(kk[np.isfinite(kk)], bins=80, range=(0.6, 1.4), histtype="step", lw=1.5, label=name)
    pe = np.nanmedian(np.where(obj, k[:, :, c], np.nan)[:, cols//2-3:cols//2+4], axis=1)
    pos = np.arange(rows)*35/rows - 17.5
    ax[0, 3].plot(pos, pe, "-", color="k", label="lookup_T1_3s: phase encode (object only)")
    ax[0, 3].axhline(1, color="0.6", lw=0.8); ax[0, 3].set_ylim(0.6, 1.3)
    ax[0, 3].set_xlabel("position (mm)"); ax[0, 3].set_ylabel("kappa"); ax[0, 3].set_title("centre slice profiles (7-px band)", fontsize=10)
    ax[0, 3].legend(fontsize=7)
    ax[1, 3].axvline(1, color="0.6", lw=0.8); ax[1, 3].set_xlabel("kappa"); ax[1, 3].set_ylabel("voxels"); ax[1, 3].set_title("centre slice, three estimators", fontsize=10)
    ax[1, 3].legend(fontsize=7)
    fig.suptitle("Double-angle B1 map (C1 alpha 60 / C2 alpha 120, TR 10 s, Bloch lookup with T1 3 s). "
                 "Off-centre slices are corrupted by ghosting")
    fig.savefig(FIG/"b1_map.png", dpi=140); plt.close(fig)


def fig_refocus(rows, fits):
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.3))
    cmap = plt.get_cmap("viridis")
    sweep = sorted([r for r in rows if r["phcor0"] == 200], key=lambda r: r["p180"])
    for i, r in enumerate(sweep):
        ax[0].plot(range(1, 9), r["rel"], "o-", color=cmap(i/(len(sweep)-1)), label=f"{r['p180']} ({r['tag']})")
    ref = [r for r in rows if r["tag"] == "X1"][0]
    ax[0].plot(range(1, 9), ref["rel"], "k--", label="200, CPMG (X1)")
    ax[0].set_xlabel("echo"); ax[0].set_ylabel("navigator amplitude / echo 1"); ax[0].set_title("train held 90 deg off CPMG")
    ax[0].legend(fontsize=7, title="p180_scale")
    x = np.array([r["p180"] for r in sweep]); xx = np.linspace(175, 225, 200)
    for metric, mk in (("mean_2_8", "o"), ("echo8", "s")):
        y = [r[metric] for r in sweep]
        f = fits[f"B1-B6: {metric}"]
        ax[1].plot(x, y, mk, label=f"{metric}: peak {f['peak']:.1f} (LOO {f['loo_min']:.0f}-{f['loo_max']:.0f})")
        ax[1].plot(xx, np.polyval(f["coef"], xx), "-", color="0.5", lw=0.8)
    ax[1].axvline(200, color="r", lw=0.8); ax[1].set_xlabel("p180_scale"); ax[1].set_title("non-CPMG train survival")
    ax[1].legend(fontsize=7)
    ax[2].plot(x, [r["echo1_rx30"] for r in sweep], "o-")
    ax[2].set_xlabel("p180_scale"); ax[2].set_ylabel("echo 1 (normalised to RX 30)")
    ax[2].set_title("echo 1 amplitude (slice-integrated)")
    fig.tight_layout(); fig.savefig(FIG/"refocus_sweep.png", dpi=140); plt.close(fig)


def absolute_refocus(rows):
    """Echo amplitudes in RX-30 units (no per-scan echo-1 normalisation) and quadratic peaks of the sweep."""
    sweep = sorted([r for r in rows if r["phcor0"] == 200], key=lambda r: r["p180"])
    for r in rows:
        r["abs"] = [v*r["echo1_rx30"] for v in r["rel"]]
    x = np.array([r["p180"] for r in sweep], float)
    metrics = {"echo 1": lambda r: r["abs"][0], "mean echoes 2-8": lambda r: np.mean(r["abs"][1:]),
               "echo 8": lambda r: r["abs"][-1], "mean echoes 1-8": lambda r: np.mean(r["abs"])}
    fits = {}
    for name, f in metrics.items():
        y = np.array([f(r) for r in sweep])
        c = np.polyfit(x, y, 2)
        loo = [(lambda ci: -ci[1]/(2*ci[0]))(np.polyfit(np.delete(x, i), np.delete(y, i), 2)) for i in range(len(x))]
        fits[name] = dict(values=y.tolist(), coef=c.tolist(), peak=float(-c[1]/(2*c[0])) if c[0] < 0 else None,
                          loo_min=float(min(loo)), loo_max=float(max(loo)))
    return sweep, fits


def fig_refocus_absolute(rows, sweep, fits):
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), layout="constrained")
    cmap = plt.get_cmap("viridis")
    for i, r in enumerate(sweep):
        ax[0].plot(range(1, 9), r["abs"], "o-", color=cmap(i/(len(sweep)-1)), label=f"{r['p180']} ({r['tag']})")
    ref = [r for r in rows if r["tag"] == "X1"][0]
    ax[0].plot(range(1, 9), ref["abs"], "k--", label="200, CPMG (X1)")
    ax[0].set_xlabel("echo"); ax[0].set_ylabel("navigator amplitude (RX-30 units)")
    ax[0].set_title("train held 90 deg off CPMG, not normalised"); ax[0].set_ylim(0, None)
    ax[0].legend(fontsize=7, title="p180_scale")
    x = np.array([r["p180"] for r in sweep]); xx = np.linspace(175, 225, 200)
    for (name, mk) in (("mean echoes 1-8", "D"), ("mean echoes 2-8", "o"), ("echo 8", "s")):
        f = fits[name]
        ax[1].plot(x, f["values"], mk, label=f"{name}: peak {f['peak']:.1f} (LOO {f['loo_min']:.0f}-{f['loo_max']:.0f})")
        ax[1].plot(xx, np.polyval(f["coef"], xx), "-", color="0.5", lw=0.8)
    ax[1].axvline(200, color="r", lw=0.8); ax[1].set_ylim(0, None)
    ax[1].set_xlabel("p180_scale"); ax[1].set_ylabel("amplitude (RX-30 units)")
    ax[1].set_title("absolute train signal vs refocusing scale"); ax[1].legend(fontsize=7)
    fig.savefig(FIG/"refocus_sweep_absolute.png", dpi=140); plt.close(fig)


def fig_alternation(prows, alt, model, pred):
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
    for tag, ls in (("Km", ":"), ("K0", "-"), ("Kp", "--")):
        for r in prows:
            if r["tag"] == tag and not abs(r["z_mm"]) < 1e-3:
                col = "C0" if r["z_mm"] < 0 else "C3"
                ax[0].plot(range(1, 9), r["echo_phase"], ls, marker="o", ms=3, color=col,
                           label=f"{tag} (phcor0 {r['phcor0']:+d}), z {r['z_mm']:+g}")
    ax[0].set_xlabel("echo"); ax[0].set_ylabel("navigator echo phase vs echo 1 (deg)"); ax[0].legend(fontsize=6)
    ax[0].set_title("odd/even alternation at +/-1.2 mm")
    for z, col in ((-1.2, "C0"), (0.0, "0.4"), (1.2, "C3")):
        d = alt[z]
        ax[1].plot(d["phcor0"], d["h"], "o", color=col)
        xx = np.linspace(-80, 80, 2)
        ax[1].plot(xx, d["h0"] + d["slope"]*xx, "-", color=col,
                   label=f"z {z:+g}: {d['slope']:.2f} deg/unit, zero {d['zero_units']:+.0f}")
    ax[1].axhline(0, color="0.7", lw=0.8); ax[1].set_xlabel("phcor0 (units of 0.225 deg)")
    ax[1].set_ylabel("alternation h (deg)"); ax[1].legend(fontsize=7); ax[1].set_title("phcor0 sweep (Km / K0 / Kp)")
    for tag, mk in (("K0", "o"), ("S0", "s"), ("X7", "^")):
        pts = [(r["z_mm"], r["alternation"]) for r in prows if r["tag"] == tag]
        ax[2].plot(*zip(*pts), mk, label=f"{tag} measured (mode 0)")
    zz = np.linspace(-3.8, 3.8, 50)
    ax[2].plot(zz, pred(zz), "k-", lw=1, label="model from the +/-1.2 mm phcor0 sweep")
    ax[2].axhline(0, color="0.7", lw=0.8); ax[2].set_xlabel("slice offset z (mm)"); ax[2].set_ylabel("alternation h (deg)")
    ax[2].set_ylim(-100, 100); ax[2].legend(fontsize=7)
    ax[2].set_title(f"mode 0: zero needs {model['zero_units_per_mm']:+.0f} phcor0 units/mm")
    fig.tight_layout(); fig.savefig(FIG/"alternation_phcor0.png", dpi=140); plt.close(fig)


def fig_strips(grows):
    gr = {(r["tag"], r["z_mm"]): r["ghost_ratio"] for r in grows}
    sets = [("+/-1.2 mm", ["K0", "Km", "Kp", "K1", "K0i"], (-1.2, 1.2)), ("+/-2.8 mm", ["S0", "S1"], (-2.8, 2.8))]
    fig, ax = plt.subplots(2, 7, figsize=(19, 6.2))
    col = 0
    labels = dict(K0="K0 mode 0", Km="Km mode 0, phcor0 -40", Kp="Kp mode 0, phcor0 +40", K1="K1 mode 1 +540",
                  K0i="K0i interleave 2", S0="S0 mode 0", S1="S1 mode 1 +540")
    for _, tags, zs in sets:
        for tag in tags:
            img = image(tag); z = opc.read_slice_offsets(header(tag))
            vmax = np.percentile(img, 99.5)
            for row, zz in enumerate(zs):
                s = int(np.argmin(np.abs(np.array(z) - zz)))
                ax[row, col].imshow(img[:, :, s], cmap="gray", vmin=0, vmax=vmax)
                ax[row, col].set_title(f"{labels[tag]}\nz {zz:+g} mm, ghost {gr[(tag, z[s])]:.3f}", fontsize=8)
                ax[row, col].set_xticks([]); ax[row, col].set_yticks([])
            col += 1
    fig.suptitle("Off-centre slices (phase encode vertical). Ghost = phase-direction ghost RMS / object mean")
    fig.tight_layout(); fig.savefig(FIG/"offcentre_image_strips.png", dpi=130); plt.close(fig)


def fig_crosstalk(xrows):
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    labels = [f"{r['tag']}\n{r['slices']} sl" + (f" @{r['spacing_mm']:g}" if r["spacing_mm"] else "")
              + (" il2" if r["interleave"] == 2 else "") for r in xrows]
    x = np.arange(len(xrows))
    ax.bar(x - 0.18, [r["rel_nav"] for r in xrows], 0.36, label="navigator echo 1 (whole slice)")
    ax.bar(x + 0.18, [r["rel_image"] for r in xrows], 0.36, label="image mean (eroded object)")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8); ax.set_ylim(0.7, 1.1); ax.axhline(1, color="0.5", lw=0.8)
    ax.set_ylabel("centre slice signal / single-slice X1"); ax.legend(fontsize=8)
    ax.set_title("Cross-talk: centre-slice signal vs neighbouring slices (RX 30 throughout)")
    fig.tight_layout(); fig.savefig(FIG/"crosstalk.png", dpi=140); plt.close(fig)


def main():
    acq = acquisitions()
    write_csv("oct16_acquisitions.csv", [{k: (" ".join(f"{v:g}" for v in r[k]) if k == "slices" else r[k])
                                          for k in r} for r in acq])
    rrows, rfits = refocus_sweep(acq)
    asweep, afits = absolute_refocus(rrows)
    write_csv("oct16_refocus_sweep.csv", [dict(r, rel=" ".join(f"{v:.4f}" for v in r["rel"])) for r in rrows])
    bres, maps, lo, z, _ = b1_map()
    write_csv("oct16_b1_map.csv", bres)
    prows = phase_tables(acq)
    write_csv("oct16_phase.csv", [dict(r, echo_phase=" ".join(f"{v:.1f}" for v in r["echo_phase"])) for r in prows])
    alt, model, pred = alternation_model(prows)
    xrows = crosstalk(acq)
    write_csv("oct16_crosstalk.csv", xrows)
    grows = ghosts()
    write_csv("oct16_ghosts.csv", grows)
    pred_rows = [dict(tag=r["tag"], z_mm=r["z_mm"], measured=r["alternation"], predicted=round(float(pred(r["z_mm"])), 1))
                 for r in prows if r["tag"] in ("K0", "S0", "X7")]
    (DATA/"oct16_results.json").write_text(json.dumps(dict(
        acquisitions=acq, refocus=rrows, refocus_fits=rfits, refocus_absolute_fits=afits, b1=bres, phase=prows,
        alternation={str(k): v for k, v in alt.items()}, alternation_model=model, alternation_prediction=pred_rows,
        crosstalk=xrows, ghosts=grows, assumptions=dict(T1_s=T1_S, phase_unit_deg=PHASE_UNIT_DEG,
                                                        hz_per_mm=2130)), indent=1))
    fig_b1(maps, lo, z); fig_refocus(rrows, rfits); fig_refocus_absolute(rrows, asweep, afits); fig_alternation(prows, alt, model, pred)
    fig_strips(grows); fig_crosstalk(xrows)
    print(json.dumps(dict(refocus_fits={k: round(v["peak"], 1) for k, v in rfits.items()}, model=model), indent=1))
    print("wrote", FIG)


if __name__ == "__main__":
    main()
