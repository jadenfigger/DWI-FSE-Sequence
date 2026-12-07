"""Generate the 2026-10-16 water-phantom calibration protocols (v1.83).

Run from the repository root:  python experiments/2026-10-16_water_calibration_plan/make_pprs.py
Reuses build() of the 10-12 generator (console-accepted record format, PPL :VAR order), then applies the
per-test edits below. Every protocol is b10, navigator mode 1, ETL 8, 128 x 128, 35 mm, 1-mm slices,
40 kHz, ESP 11, TE 44, Delta 30 ms. No PPL, raw data or earlier protocol is modified.

  Tier 1B  B1-B5  refocusing-angle sweep with the train held 90 deg off the CPMG axis (phcor0 = 200 = 45 deg)
  Tier 1C  C1-C2  double-angle B1 map (alpha 60 / 120), TR 10 s
  Tier 2   S0..X7 multi-slice phase mode, alternation (phcor0) and cross-talk, 9 scans, ~6.5 min
"""
from pathlib import Path
import csv
import hashlib
import importlib.util
import json
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
DATE = "10-16-2026"

_spec = importlib.util.spec_from_file_location(
    "plan1012", ROOT/"experiments/2026-10-12_exvivo_invivo_plan/make_pprs.py")
plan1012 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(plan1012)

B10 = plan1012.B10
CENTRE, OFF_12, OFF_28 = [0], plan1012.OFF_12, plan1012.OFF_28      # fov_slice_off units: 400 = 1 mm
OFF_7x12 = [-1440, -960, -480, 0, 480, 960, 1440]                  # 7 slices, 1.2-mm spacing

# Edits applied on top of build(); anything not listed keeps the 10-12 value (TR 2000, 4 dummy trains).
COMMON = dict(p180_scale=200, phcor0=0, alpha=90, slice_interleave=1)


def test(tag, tier, purpose, offsets=CENTRE, phmode=0, phcal=0, **edits):
    return dict(tag=tag, tier=tier, purpose=purpose, offsets=offsets, phmode=phmode, phcal=phcal,
                edits=dict(COMMON, **edits))


TESTS = (
    [test(f"B{i+1}", "1B", f"Refocusing sweep, train 90 deg off CPMG (phcor0 200 = 45 deg): p180_scale {p}",
          phcor0=200, p180_scale=p) for i, p in enumerate((180, 190, 200, 210, 220))]
    + [test("C1", "1C", "Double-angle B1 map, low angle: alpha 60, TR 10 s, 3 slices +/-2.8 mm",
            OFF_28, alpha=60, tr=10000, no_disacq=1),
       test("C2", "1C", "Double-angle B1 map, high angle: alpha 120 (else identical to C1)",
            OFF_28, alpha=120, tr=10000, no_disacq=1)]
    + [test("S0", "2A", "Phase mode 0 (vendor), 3 slices +/-2.8 mm", OFF_28),
       test("S1", "2A", "Phase mode 1, phcal +540, 3 slices +/-2.8 mm", OFF_28, phmode=1, phcal=540),
       test("K0", "2A", "Phase mode 0, 3 slices +/-1.2 mm (as 10-12 D); also the phcor0 = 0 point of 2B", OFF_12),
       test("K1", "2A", "Phase mode 1, phcal +540, 3 slices +/-1.2 mm", OFF_12, phmode=1, phcal=540),
       test("Km", "2B", "Alternation sweep: K0 with phcor0 -40 (-9 deg on the first 180)", OFF_12, phcor0=-40),
       test("Kp", "2B", "Alternation sweep: K0 with phcor0 +40 (+9 deg on the first 180)", OFF_12, phcor0=40),
       test("X1", "2C", "Cross-talk reference: single centre slice, mode 0", CENTRE),
       test("K0i", "2C", "Cross-talk: K0 with slice interleave 2", OFF_12, slice_interleave=2),
       test("X7", "2C", "Cross-talk: 7 slices at 1.2-mm spacing (0.2-mm gaps), mode 0", OFF_7x12)]
)


def build(t):
    item = plan1012.base(t["tag"], "v183", t["tier"], t["purpose"], [B10], nav_on=1, offsets=t["offsets"],
                         phmode=t["phmode"], phcal=t["phcal"], sample="water/PBS phantom")
    data, raw, vps = plan1012.build(item)
    lines = data.decode("latin-1").split("\r\n")
    for name, value in t["edits"].items():
        plan1012.replace_record(lines, name, value)
    return "\r\n".join(lines).encode("latin-1"), raw, vps


def main():
    manifest, rows = [], []
    for t in TESTS:
        stem = f"FSE-DWI_{DATE}_v183_cal{t['tag']}"
        folder = OUT/stem
        folder.mkdir(exist_ok=True)
        data, raw, vps = build(t)
        (folder/f"{stem}.ppr").write_bytes(data)
        text = data.decode("latin-1")
        tr = int(re.search(r":VAR tr, (\d+)", text)[1])
        dummies = int(re.search(r":VAR no_disacq, (\d+)", text)[1])
        seconds = (raw//vps + dummies)*tr/1000
        record = dict(t, stem=stem, ppr=f"{stem}/{stem}.ppr", ppr_sha256=hashlib.sha256(data).hexdigest(),
                      raw_views=raw, views_per_segment=vps, tr_ms=tr, dummies=dummies, nominal_duration_s=seconds,
                      slice_offsets_mm=[z/400 for z in t["offsets"]])
        manifest.append(record)
        (folder/"protocol_notes.json").write_text(json.dumps(record, indent=2)+"\n")
        e = t["edits"]
        rows.append([t["tag"], t["tier"], t["purpose"], " ".join(f"{z/400:g}" for z in t["offsets"]),
                     t["phmode"], t["phcal"], e["phcor0"], e["p180_scale"], e["alpha"], e["slice_interleave"],
                     tr, dummies, round(seconds/60, 2), record["ppr"]])
    ppl = ROOT/"scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl"
    (OUT/"manifest.json").write_text(json.dumps(dict(
        date="2026-10-16", ppl_sha256=hashlib.sha256(ppl.read_bytes()).hexdigest(), protocols=manifest), indent=2)+"\n")
    with (OUT/"run_order.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["test", "tier", "purpose", "slices_mm", "v183_phmode", "v183_phcal", "phcor0", "p180_scale",
                    "alpha", "slice_interleave", "TR_ms", "dummies", "scan_minutes", "PPR"])
        w.writerows(rows)
    for tier in ("1B", "1C", "2A", "2B", "2C"):
        print(f"tier {tier}: {sum(m['nominal_duration_s'] for m in manifest if m['tier'] == tier)/60:.1f} min")
    print(f"tier 2 total: {sum(m['nominal_duration_s'] for m in manifest if m['tier'].startswith('2'))/60:.1f} min")


if __name__ == "__main__":
    main()
