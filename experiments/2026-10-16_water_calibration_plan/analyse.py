"""Quick analysis for the 2026-10-16 calibration scans (run from the repository root).

  python experiments/2026-10-16_water_calibration_plan/analyse.py refocus  B1.MRD B2.MRD ... B5.MRD
      Tier 1B. Centre-slice navigator echo amplitudes vs p180_scale with the train held off the CPMG axis.
      The best p180_scale keeps echoes 2-8 highest (least non-CPMG decay); a quadratic fit gives the peak.

  python experiments/2026-10-16_water_calibration_plan/analyse.py alternation  Km.MRD K0.MRD Kp.MRD
      Tier 2B. Odd/even alternation h (deg) per slice vs phcor0, linear fit and the phcor0 that zeroes it.
      Zeros of opposite sign at +z/-z (and none needed at z=0) mean the alternation is a slice-frequency-
      proportional phase offset between excitation and train: a fixed first-180 phase cannot cancel both.

  python experiments/2026-10-16_water_calibration_plan/analyse.py crosstalk  X1.MRD K0.MRD K0i.MRD X7.MRD S0.MRD
      Tier 2C. Centre-slice navigator echo-1 amplitude (whole-slice projection) relative to the first scan,
      plus the centre-slice alternation. Water has no MT, so a drop means RF cross-talk / saturation.

Phase-mode decisions (tier 2A) use tools/offcentre_phase_cal.py directly (see README).
"""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"tools"))
import offcentre_phase_cal as opc  # noqa: E402


def header(path):
    blob = Path(path).read_bytes()
    return blob[blob.find(b":PPL"):].decode("latin1")


def navigator(path):
    """(slices, ETL, samples) navigator train of the first volume, and the slice offsets (mm)."""
    raw, dims, params = opc.get_mrd_3d4(Path(path))
    text = header(path)
    L = int(opc._var(text, "views_per_seg", 8))
    offsets = np.asarray(opc.read_slice_offsets(text), float)
    return raw[0, 0, :, 0, :L, :] if raw.ndim == 6 else raw[0, 0][:, :L, :], offsets, text


def refocus(paths):
    rows = []
    for p in paths:
        nav, z, text = navigator(p)
        c = int(np.argmin(np.abs(z)))
        amp = np.sqrt(np.sum(np.abs(nav[c])**2, axis=-1))
        rows.append((opc._var(text, "p180_scale"), opc._var(text, "phcor0"), amp/amp[0], amp[0]))
    rows.sort(key=lambda r: r[0])
    print(f"{'p180':>5} {'phcor0':>6} {'echo1':>9}  echoes 2-8 / echo 1                         mean2-8")
    for p180, ph0, rel, e1 in rows:
        print(f"{p180:5.0f} {ph0:6.0f} {e1:9.3g}  " + " ".join(f"{x:.3f}" for x in rel[1:]) + f"   {rel[1:].mean():.3f}")
    if any(r[1] == 0 for r in rows):
        print("NOTE: phcor0 = 0 rows are CPMG references and are excluded from the fit")
    fit = [(r[0], r[2][1:].mean()) for r in rows if r[1] != 0]
    if len(fit) >= 3:
        x, y = np.array(fit).T
        c = np.polyfit(x, y, 2)
        peak = -c[1]/(2*c[0]) if c[0] < 0 else None
        inside = peak is not None and x.min() <= peak <= x.max()
        print(f"quadratic peak of mean(echo 2-8): p180_scale = {peak:.1f}" if inside else
              "no interior maximum: extend the sweep toward the larger values")
        if inside:
            print(f"=> set p180_scale ~ {round(peak)} (nominal 200 = 2 x the calibrated 90 amplitude)")


def alternation(paths):
    res = []
    for p in paths:
        sc = opc.analyse_scan(opc.read_scan(p))
        ph0 = opc._var(header(p), "phcor0")
        res.append((ph0, sc))
    res.sort(key=lambda r: r[0])
    zs = [s["z_mm"] for s in res[0][1]["slices"]]
    if any([s["z_mm"] for s in r[1]["slices"]] != zs for r in res):
        sys.exit("alternation: all scans must share the same slice offsets")
    if len({r[0] for r in res}) < 2:
        sys.exit("alternation: need at least two different phcor0 values")
    print(f"{'phcor0':>6} " + " ".join(f"{'h@'+format(z, '+g')+'mm':>11}" for z in zs))
    for ph0, sc in res:
        print(f"{ph0:6.0f} " + " ".join(f"{s['h']:11.1f}" for s in sc["slices"]))
    x = np.array([r[0] for r in res])
    for i, z in enumerate(zs):
        y = np.array([r[1]["slices"][i]["h"] for r in res])
        g, h0 = np.polyfit(x, y, 1)
        zero = -h0/g if abs(g) > 1e-6 else float("nan")
        print(f"z {z:+5.1f} mm: h = {h0:+.1f} {g:+.3f}*phcor0 deg; zero at phcor0 {zero:+.0f} "
              f"({zero*0.225:+.1f} deg on the first 180)")
    print("Expected slope magnitude ~0.45 deg per unit if the alternation is a first-180/train phase offset.")


def crosstalk(paths):
    ref = None
    print(f"{'scan':>34} {'slices':>6} {'intlv':>5} {'centre echo1':>12} {'rel':>6} {'h centre':>9}")
    for p in paths:
        nav, z, text = navigator(p)
        c = int(np.argmin(np.abs(z)))
        e1 = float(np.sqrt(np.sum(np.abs(nav[c, 0])**2)))
        ref = ref or e1
        sc = opc.analyse_scan(opc.read_scan(p))
        h = sc["slices"][c]["h"]
        print(f"{Path(p).stem[-34:]:>34} {len(z):6d} {opc._var(text, 'slice_interleave', 1):5.0f} "
              f"{e1:12.4g} {e1/ref:6.3f} {h:9.1f}")
    print("Same RX gain required. A centre-slice drop with more/closer slices = cross-talk or saturation.")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("refocus", "alternation", "crosstalk"):
        sys.exit(__doc__)
    {"refocus": refocus, "alternation": alternation, "crosstalk": crosstalk}[sys.argv[1]](sys.argv[2:])
