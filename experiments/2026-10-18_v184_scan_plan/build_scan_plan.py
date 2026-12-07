#!/usr/bin/env python3
"""Rebuild the 2026-10-18 v1.84 phantom scan-plan PPRs and index.

The scanner PPRs are Latin-1 text with CRLF line endings. This builder starts
from the checked-in vendor templates and changes only named scalar/array fields.
Acquisition seeds are provisional until accepted on the scanner console.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TEMPLATES = {
    "stock": ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_etl16_phantom.ppr",
    "newrf": ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf_etl16_phantom.ppr",
}

def row(b=10, x=1000, y=0, z=0, big=30000, small=4000):
    return {"b": b, "x": x, "y": y, "z": z, "big_delta_us": big, "small_delta_us": small}

def expanded(rows, repeats=1):
    return [dict(r) for r in rows for _ in range(repeats)]

def protocol(pid, test, rows, *, pe=128, etl=16, nav=1, te=43, tr=2000,
             slices=None, chess=(0, 0, 256, 710, 7, 51), phase=0,
             phase_on=1, mode=0, avg=1, repeats=1, views_per_seg=None, optional=False,
             notes="", thin_mm=None):
    return {"id": pid, "test": test, "rows": rows, "pe": pe, "etl": etl,
            "nav": nav, "te_ms": te, "tr_ms": tr,
            "slices": slices or [0], "chess": chess, "phase_center_mm": phase,
            "phase_on": phase_on, "nav_mode": mode, "averages": avg, "repeats": repeats,
            "views_per_segment": views_per_seg or (etl+1 if nav==2 else etl),
            "optional": optional, "notes": notes, "thin_mm": thin_mm}

def dup_row(r, n=2): return expanded([r], n)

P = []
# RF screen: exactly two runs per RF design, one b=10 +x acquisition each.
for tag, etl in (("02_stock", 8), ("02_stock", 16), ("03_pair", 8), ("03_pair", 16)):
    rf = "stock" if tag == "02_stock" else "newrf"
    P.append(protocol(f"{tag}_E{etl}", "RF screen", [row()], etl=etl,
                      slices=[0], nav=1, repeats=2, notes=f"RF design {rf}; one b=10 +x row, two acquisitions."))

# T4: phase-center offsets, with phase cycling bypassed/on; selected high-b follow-up.
for off in (0, 1.2, -1.2, 2.8, -2.8):
    for ph in (0, 1):
        P.append(protocol(f"T4_phase_{off:+g}mm_ph{ph}", "T4 phase-center sweep",
                          [row()], phase=off, phase_on=ph, slices=[off], repeats=2,
                          notes="b=10 +x; v1.84 off-centre phase correction bypass (0) or on (1); two acquisitions."))
for off in (2.8, -2.8):
    P.append(protocol(f"T4_highb_{off:+g}mm", "T4 selected high-b phase offset",
                      [row(1000, 0, 0, 1000)], phase=off, slices=[off],
                      notes="Optional single-volume b=1000 +z at phase offset."))

# T5: single-slice offsets and three-slice stacks at the requested center positions.
for off in (-2.8, 0, 2.8):
    P.append(protocol(f"T5_single_{off:+g}mm", "T5 single-slice position", [row()],
                      slices=[off], repeats=2, notes="Single slice, two acquisitions."))
for name, offsets in (("outer28",[-2.8,0,2.8]),("inner12",[-1.2,0,1.2]),("inner10",[-1,0,1])):
    P.append(protocol(f"T5_stack_{name}", "T5 three-slice stack", [row()], repeats=2,
                      slices=offsets, phase=0,
                      notes=f"Three slice positions {offsets}; two acquisitions."))

# T6: CHESS off, rectangular and Gaussian; optional extra off repeat.
for name, chess in (("off", (0,0,256,710,7,51)),
                    ("rect710_mul256", (1,0,256,710,7,51)),
                    ("gauss7ms_mul51", (1,1,51,710,7,51))):
    P.append(protocol(f"T6_CHESS_{name}", "T6 CHESS comparison", [row()], repeats=2, chess=chess,
                      notes="Centered PE128; two acquisitions."))
P.append(protocol("T6_CHESS_off_extra", "T6 optional CHESS-off repeat", [row()], repeats=2,
                  chess=(0,0,256,710,7,51), optional=True,
                  notes="Optional additional CHESS-off two acquisitions."))

# T7: navigator comparison plus the wide low/high b mode-2 check.
for nav in (0, 1, 2):
    P.append(protocol(f"T7_nav{nav}", "T7 navigator comparison", [row()], repeats=2, nav=nav,
                      notes="Centered b=10 +x; two acquisitions."))
P.append(protocol("T7_nav2_wide_lowhigh", "T7 navigator mode-2 wide low/high", 
                  [row(10), row(1000,0,0,1000)], nav=2,
                  slices=[-2.8,0,2.8], notes="Two rows, one pass; intended three-slice wide low/high check."))

# T8: TE tuning packet (seven-row combined condition plus single-condition controls).
t8rows = [row(10,1000,0,0,0,0), row(10,1000,0,0,30000,4000), row(100,1000,0,0,0,4000),
          row(100,1000,0,0,30000,0), row(300,0,1000,0,35000,4000),
          row(600,0,0,1000,35000,5000), row(1000,577,577,577,35000,5000)]
P.append(protocol("T8_TE_tune_combined", "T8 TE tuning combined seven-row packet", t8rows,
                  pe=64, te=49, notes="PE64, centered slice; TE49 source-model boundary, console acceptance pending.",
                  slices=[0], views_per_seg=16))
for name, r in (("b100_x30_d4", row(100,1000,0,0,30000,4000)),
                ("b300_y35_d4", row(300,0,1000,0,30000,4000)),
                ("b600_z35_d5", row(600,0,0,1000,30000,5000))):
    P.append(protocol(f"T8_TE_control_{name}", "T8 TE single-condition control", [r], repeats=2,
                      pe=64, te=49, slices=[0], notes="Single condition, two acquisitions; centered slice and global TE49 matched to packet."))

# T9: 60 rows, four b=10 +x anchors and balanced signed directions / shells.
dirs = [(1000,0,0),(-1000,0,0),(0,1000,0),(0,-1000,0),(0,0,1000),(0,0,-1000),
        (577,577,577),(-577,-577,-577),(577,577,-577),(-577,-577,577),
        (577,-577,577),(-577,577,-577),(-577,577,577),(577,-577,-577)]
t9rows = [None]*60
for i in (0,20,40,59): t9rows[i] = row(10)
shells = [100,300,600,1000]
slots = [i for i,x in enumerate(t9rows) if x is None]
# Interleave shells, cycle through each antipodal direction pair before advancing.
vals=[]
for pair in range(7):
    for shell in shells:
        for d in (dirs[pair*2], dirs[pair*2+1]):
            vals.append(row(shell,*d))
for idx, r in zip(slots, vals): t9rows[idx]=r
P.append(protocol("T9_directional_60", "T9 directional shell and sign order", t9rows,
                  pe=64, te=43, slices=[-2.8,0,2.8], notes="60 acquisitions; b=10 +x at rows 1,21,41,60; signed directions and shells interleaved."))

# T10: low ADC subset with CHESS off and two selected on variants.
t10rows=[row(0),row(10),row(100,0,0,1000),row(300,0,0,1000),row(600,0,0,1000),row(1000,0,0,1000)]
for name,chess in (("off",(0,0,256,710,7,51)),("rect710_mul256",(1,0,256,710,7,51)),
                   ("gauss7ms_mul51",(1,1,51,710,7,51))):
    P.append(protocol(f"T10_ADC_{name}", "T10 low-b ADC subset", t10rows, pe=64,
                      slices=[-2.8,0,2.8], chess=chess,
                      optional=name!="off",
                      notes="Six rows, one pass; PE64 three 1 mm slices. Run CHESS off plus one selected on variant."))
P.append(protocol("T10_ADC_b1000z_off_extra", "T10 optional b1000 off repeat", [row(1000,0,0,1000)], repeats=2,
                  pe=64, slices=[-2.8,0,2.8], optional=True, notes="Optional b=1000 +z CHESS-off two acquisitions."))

# T11/T12 paired settings: baseline and single-factor controls, then combined thin/gap check.
for pid, label, kwargs in (("T11_control", "T11 control", {}),
                           ("T11_ETL32", "T11 ETL32", {"etl":32}),
                           ("T11_TE60", "T11 TE60", {"te":60}),
                           ("T11_TR1000", "T11 TR1000", {"tr":1000}),
                           ("T11_narrowgap02_at1mm", "T11 narrow gap 0.2 mm at 1 mm thickness", {"slices":[-1.2,0,1.2]}),
                           ("T11_thin08_gap02", "T11 thin 0.8 mm, wide spacing", {"thin_mm":0.8}),
                           ("T12_combined_thin08_zero_gap_c-08", "T12 combined ETL32 TE60 TR1300 thin 0.8 zero gap", {"etl":32,"te":60,"tr":1300,"thin_mm":0.8,"slices":[-0.8,0,0.8]})):
    opts={"slices":[-2.8,0,2.8],**kwargs}
    opts["notes"]="Two rows; three wide slices. Thin-slice gradient fields require primary source/console adjustment." if kwargs.get("thin_mm") else "Two rows; three wide slices."
    P.append(protocol(pid,label,[row(10),row(1000,0,0,1000)],**opts))

# T13 selected reference and ADC closing packet.
P.append(protocol("T13_selected_reference", "T13 selected reference", [row()], repeats=2,
                  slices=[0], notes="Selected centered one-slice PE128 b=10 +x reference, two acquisitions."))
P.append(protocol("T13_ADC_closing", "T13 ADC closing packet",
                  [row(10),row(300,0,0,1000),row(1000,0,0,1000),row(1000,0,0,-1000)],
                  pe=64, slices=[-2.8,0,2.8], notes="One pass, three wide slices; includes negative-z b=1000."))
for off in (-3.6,3.6):
    for ph in (0,1):
        P.append(protocol(f"T13_optional_boundary_{off:+g}_ph{ph}", "T13 optional boundary phase offset",
                          [row()], phase=off, phase_on=ph, slices=[off], repeats=2, optional=True,
                          notes="Optional phase boundary at ±3.6 mm; two acquisitions."))

def set_scalar(text, name, value):
    patterns = [rf"(?m)^:VAR {re.escape(name)}, [^\r\n]*",
                rf"(?m)^:DISCARD {re.escape(name)}, [^\r\n]*",
                rf"(?m)^:NO_SAMPLES {re.escape(name)}, [^\r\n]*",
                rf"(?m)^:NO_VIEWS {re.escape(name)}, [^\r\n]*",
                rf"(?m)^:VIEWS_PER_SEGMENT {re.escape(name)}, [^\r\n]*",
                rf"(?m)^:EXPERIMENT_ARRAY {re.escape(name)}, [^\r\n]*",
                rf"(?m)^:NO_AVERAGES {re.escape(name)}, [^\r\n]*",
                rf"(?m)^:NO_SLICES {re.escape(name)}, [^\r\n]*",
                rf"(?m)^:SLICE_SEPARATION {re.escape(name)}, [^\r\n]*"]
    for pat in patterns:
        if re.search(pat,text):
            return re.sub(pat, lambda m: re.sub(r", [^,\r\n]+$", f", {value}", m.group()), text, count=1)
    raise KeyError(name)

def set_array(text, name, values, capacity=512, default=0):
    pat=rf"(?ms)^:VAR_ARRAY {re.escape(name)},\s*{capacity},[^\r\n]*\r\n.*?(?=^:|\Z)"
    vals=list(values)+[default]*(capacity-len(values))
    if len(values)>capacity: raise ValueError(f"{name} has {len(values)} rows > {capacity}")
    lines=[f":VAR_ARRAY {name}, {capacity}, {vals[0] if vals else default}"]
    for i in range(1,capacity,8): lines.append(", "+", ".join(str(x) for x in vals[i:i+8]))
    repl="\r\n".join(lines)+"\r\n"
    result,n=re.subn(pat,repl,text,count=1)
    if n!=1: raise KeyError(f"array {name} not found")
    return result

def nviews(pe,etl,nav):
    if nav == 0: return pe
    if nav == 1: return pe+etl
    # nav_on=2 records raw shots including one navigator echo per shot.
    # Add one imaging shot to cover the center line: (PE/ETL + 1)*(ETL+1).
    table={(128,8,2):153,(128,16,2):153,(128,32,2):165,
           (64,8,2):81,(64,16,2):85,(64,32,2):99}
    if (pe,etl,nav) in table: return table[(pe,etl,nav)]
    return ((pe//etl)+1)*(etl+1)

def build(plan, variant):
    raw=TEMPLATES[variant].read_bytes()
    text=raw.decode("latin1")
    if "\r\n" not in text or text.count("\n") != text.count("\r\n"):
        raise ValueError(f"Template line endings are not CRLF: {TEMPLATES[variant]}")
    rows=plan["rows"]
    for key,val in (("no_samples",128),("no_views",nviews(plan["pe"],plan["etl"],plan["nav"])),
                    ("views_per_seg",plan["views_per_segment"]),("no_experiments",len(rows)*plan["repeats"]),
                    ("no_averages",plan["averages"]),("no_slices",len(plan["slices"])),
                    ("nav_on",plan["nav"]),("no_discard",0),("alpha",90),("tr",plan["tr_ms"]),
                    ("te",plan["te_ms"]),("phcor0",0),("v184_phase_on",plan["phase_on"]),
                    ("b_input_mode",1),("v183_phmode",plan["nav_mode"]),
                    ("chess_on",plan["chess"][0]),("chess_gauss",plan["chess"][1]),
                    ("chess_mul",plan["chess"][2]),("t_chess",plan["chess"][3]),
                    ("t_chess_gauss",plan["chess"][4]),("chess_gauss_mul",plan["chess"][5]),
                    ("no_diff_acq",len(rows)),("sm_delta",4000),
                    ("big_delta",30000)):
        text=set_scalar(text,key,val)
    # Geometry is encoded in both slice selector values and linked FOV offset list.
    thickness=plan["thin_mm"] or 1
    offsets=[int(round(v*400/thickness)) for v in plan["slices"]]
    # Acquired nav1/ETL8 calibration: -1000 at raw136 (oct12_nav_FINAL).
    # PARSETUP encodes the RAW header count; v1.84 then rescales mode2.
    raw_views=nviews(plan['pe'],plan['etl'],plan['nav'])
    gp_init=-round(1000*raw_views/136)
    text=re.sub(r"(?m)^:PHASE_VAR gp_init_var, [^\r\n]*",f":PHASE_VAR gp_init_var, {gp_init}",text)
    text=re.sub(r"(?m)^:SMY [^\r\n]*",f":SMY {0.0305406*raw_views/136:.9g}",text)
    gs_value=round(-1377/thickness)
    text=re.sub(r"(?m)^:SLICE_THICKNESS gs_var, [^\r\n]*", f":SLICE_THICKNESS gs_var, {gs_value}, {thickness:g}", text)
    spacing=plan['slices'][1]-plan['slices'][0] if len(offsets)>1 else 0
    text=re.sub(r"(?m)^:SLICE_SEPARATION slice_offset, [^\r\n]*", f":SLICE_SEPARATION slice_offset, {round(1070*spacing/thickness)}, {spacing:g}", text)
    def block(name, vals, directive, header, formatter=None):
        nonlocal text
        pat=rf"(?ms)^{re.escape(directive)}[^\r\n]*\r\n.*?(?=^:|\Z)"
        lines=[header]
        for v in vals: lines.append(formatter(v) if formatter else ", "+str(v))
        text,n=re.subn(pat,"\r\n".join(lines)+"\r\n",text,count=1)
        if n!=1: raise KeyError(directive)
    block("slice",offsets[1:], ":FOV_SLICE_OFF", f":FOV_SLICE_OFF fov_slice_off, {len(offsets)}, {offsets[0] if offsets else 0}")
    block("fov",plan["slices"], ":FOV_OFFSETS",f":FOV_OFFSETS {len(offsets)}",
          lambda v: f", 0, 0, {v:g}")
    # The first slice of each geometry is the nominal phase/position center.
    text=set_scalar(text,"slice_mm_10",0)
    for nm,key in (("acq_b","b"),("acq_x","x"),("acq_y","y"),("acq_z","z"),
                   ("acq_deltas","big_delta_us"),("acq_small_deltas","small_delta_us")):
        text=set_array(text,nm,[r[key] for r in rows])
    # Existing recon ppr_array requires a following colon record (no EOF arm).
    # Move a real scalar record after the final array; no invented scanner tag.
    terminal=re.search(r"(?m)^:VAR chess_gauss_mul, [^\r\n]*\r\n",text).group()
    text=text.replace(terminal,"",1).rstrip("\r\n")+"\r\n"+terminal
    # Keep gradient placeholders generated by scanner PPL from b-input; do not synthesize gradients.
    if "\r\n" not in text or text.count("\n") != text.count("\r\n"):
        raise ValueError("CRLF preservation failed")
    from fix_console_order import ordered_bytes
    source=ROOT/'scanner'/('FSE_dwi_CPMG_non_CPMG_twoTE-1.84'+('_newrf' if variant=='newrf' else '')+'.ppl')
    return ordered_bytes(text.encode("latin1"),source)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for variant in ("stock","newrf"):
        directory=OUT/variant
        directory.mkdir(exist_ok=True)
        for stale in directory.glob("*.ppr"):
            stale.unlink()
    index={"title":"v1.84 phantom scan plan","created":"2026-10-18",
           "bundle_type":"model-only scan plan; scanner validation remains pending",
           "scanner_validated":False,"console_acceptance_required":True,
           "template_paths":{k:str(v.relative_to(ROOT)).replace("\\","/") for k,v in TEMPLATES.items()},
           "global_settings":{"readout_bandwidth_khz":40,"fov_mm":35,"samples":128,
             "readout_sample_period_us":25,"te_start_ms":43,"tr_ms":2000,
             "echo_spacing_ms":11,"alpha_deg":90,
             "phase_encode_center":128,"sm_delta_us":4000,"big_delta_us":30000,
             "no_disacq":4,"averages":1,"chess_default":"off","b_input_mode":1,
             "phase_correction":0,"v184_phase_on":1,"rfcal":594,"p180_scale":200,
             "no_samples":128,"nav_mode_default":0,"views_per_segment_default":16,
             "no_disacq_field":"4","fov_read_mm":35,"slice_thickness_default_mm":1,
             "phase_center_offsets_mm":[0,1.2,-1.2,2.8,-2.8],
             "seed_status":"pending primary console acceptance",
             "direction_encoding":"axes use ±1000; diagonals use components ±577 (norm²=0.998787). Source scales components without renormalizing. CSV direction_scaling_proxy_b excludes integer inversion, ramps, imaging/crusher cross terms; it is NOT effective b."},
           "protocols":[]}
    roworder=[]
    for p in P:
        variants=("stock",) if p["id"].startswith("02_stock") else (("newrf",) if p["id"].startswith("03_pair") else ("stock","newrf"))
        for variant in variants:
            pid=p["id"] if p["id"].startswith(("02_stock","03_pair")) else f"{p['id']}_{variant}"
            directory=OUT/variant
            directory.mkdir(exist_ok=True)
            path=directory/f"{pid}.ppr"
            path.write_bytes(build(p,variant))
            item={k:v for k,v in p.items() if k!="rows"}
            item.update({"id":pid,"source_variant":variant,"ppr_path":str(path.relative_to(ROOT)).replace("\\","/"),
                         "volumes":len(p["rows"])*p["repeats"],"acquisition_rows":len(p["rows"]),
                         "repeats":p["repeats"],"no_experiments":len(p["rows"])*p["repeats"],
                         "no_diff_acq":len(p["rows"]),"rows":p["rows"],
                         "slice_count":len(p["slices"]),"optional":p["optional"],
                         "no_views":nviews(p["pe"],p["etl"],p["nav"]),
                         "no_disacq":4,"readout_bandwidth_khz":40,"fov_mm":35,
                         "samples":128,"echo_spacing_ms":11,"alpha_deg":90,
                         "phase_correction":0,"v184_phase_on":p["phase_on"],"b_input_mode":1})
            index["protocols"].append(item)
            if p["id"]=="T9_directional_60" and variant=="stock":
                for n,r in enumerate(p["rows"],1):
                    norm2=(r["x"]**2+r["y"]**2+r["z"]**2)/1_000_000
                    roworder.append({"row":n,**r,"direction_norm2":f"{norm2:.6f}",
                                     "direction_scaling_proxy_b":f"{r['b']*norm2:.6f}"})
    (OUT/"protocol_index.json").write_text(json.dumps(index,indent=2)+"\n",encoding="utf-8")
    with (OUT/"T9_row_order.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["row","b","x","y","z","big_delta_us","small_delta_us","direction_norm2","direction_scaling_proxy_b"])
        w.writeheader();w.writerows(roworder)
    print(f"Wrote {len(index['protocols'])} PPRs and protocol_index.json")

if __name__=="__main__": main()
