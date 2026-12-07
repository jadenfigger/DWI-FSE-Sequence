"""Checks for the 2026-10-16 PPRs (run from the repository root after make_pprs.py).

Per protocol: NO_VIEWS % VIEWS_PER_SEGMENT == 0; every PPL :VAR present in PPL order; the event model maps
the protocol without error/minimum messages and emits ADCs; the RF events carry the intended amplitudes
(90 = rfcal*alpha/90, 180 = rfcal*p180_scale/100) and, for phcor0 != 0, a first-180 phase offset.
Writes validation.json. Source model only: it cannot certify console acceptance.
"""
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from dwfse.ppl.run import map_events  # noqa: E402

PPL = ROOT/"scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl"
BAD = re.compile(r"error|minimum|too short|increase|reduce|not supported|must|invalid|overflow", re.I)


def declared(ppl):
    t = ppl.read_text(encoding="latin-1")
    return [m.split(",")[-1].strip(" ;\r").lower() for m in re.findall(r"^(?:EDITTEXT|SCROLLBAR)[^\n]*", t, re.M)]


def var(text, name):
    return int(re.search(rf":VAR {name}, (-?\d+)", text)[1])


def main():
    man = json.loads((OUT/"manifest.json").read_text())
    decl = declared(PPL)
    results, fails = [], 0
    for p in man["protocols"]:
        text = (OUT/p["ppr"]).read_text(encoding="latin-1")
        nv = int(re.search(r":NO_VIEWS no_views, (\d+)", text)[1])
        vps = int(re.search(r":VIEWS_PER_SEGMENT views_per_seg, (\d+)", text)[1])
        vars_ = [v.lower() for v in re.findall(r"^:VAR (\w+),", text, re.M)]
        order_ok = [v for v in vars_ if v in decl] == [d for d in decl if d in vars_] and all(d in vars_ for d in decl)
        it = map_events(PPL, OUT/p["ppr"], overrides={}, max_shots=len(p["offsets"])+1, rf_latency_us=3.0)
        msgs = [m.strip() for _, m in it.out if BAD.search(m)]
        shaped = [e for e in it.rf.events if e.get("frame") == "3lobe_sinc_3kHz"]
        mults = sorted({e["mul"] for e in shaped})
        rf, alpha, p180, ph0 = var(text, "rfcal"), var(text, "alpha"), var(text, "p180_scale"), var(text, "phcor0")
        want = sorted({rf*alpha//90, rf*p180//100})
        # centre slice (no per-echo off-centre increment): first 180 minus second 180 of the first shot
        # must equal phcor0 * 0.225 deg (mod 360)
        refoc = [e for e in shaped if e["mul"] == rf*p180//100 and e["vars"].get("pos_index") == p["offsets"].index(0)]
        first_off = (refoc[1]["phase_deg"] - refoc[0]["phase_deg"]) % 360 if len(refoc) > 1 else None
        phase_ok = first_off is not None and abs((first_off - ph0*0.225 + 180) % 360 - 180) < 1e-6
        ok = nv % vps == 0 and order_ok and not msgs and len(it.adc) > 0 and mults == want and phase_ok
        results.append(dict(test=p["tag"], divisor_ok=nv % vps == 0, var_order_ok=order_ok, model_messages=msgs,
                            adc=len(it.adc), rf_multipliers=mults, expected_multipliers=want,
                            first_180_offset_deg=first_off, pass_=ok))
        fails += not ok
        print(f"{p['tag']:4s} views {nv}/{vps} order={order_ok} adc={len(it.adc)} mult={mults} want={want} "
              f"first-180 offset={first_off} msgs={msgs[:2]} -> {'PASS' if ok else 'FAIL'}")
    (OUT/"validation.json").write_text(json.dumps(dict(pass_=not fails, results=results), indent=1)+"\n")
    print("ALL PASS" if not fails else f"{fails} FAIL")


if __name__ == "__main__":
    main()
