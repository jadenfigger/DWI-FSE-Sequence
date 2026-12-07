"""Reproducible v1.84 source/protocol build from immutable v1.83 bytes.

Keep added code in plain PPL, short literals, explicit numeric conditionals,
and native arrays. Source size estimates are not vendor compilation.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BASE = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl"
SEED = ROOT / "docs/v184/protocol_seed_v183.ppr"
OUT = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
BASE_SHA = "591163d14d8bbd73ede352eceb51117a16568aae3c62b570046b657da499b29e"
SEED_SHA = "00f81c757d3a60916e54943e724ba033aed367b7759b63f03d64f224ff851741"


def generate_ppl(*, small_array=True):
    raw = BASE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != BASE_SHA:
        raise RuntimeError("v1.83 source changed; review base provenance")
    s = raw.decode("latin-1").replace("\r\n", "\n")

    def replace(old, new, count=1):
        nonlocal s
        if s.count(old) != count:
            raise RuntimeError(f"Expected {count} anchors, got {s.count(old)}: {old[:90]}")
        s = s.replace(old, new)

    replace("v1.83 candidate, 12 October 2026; source model only.",
            "v1.84 candidate, 17 October 2026; vendor/scanner validation pending.\n"
            "Generated from hash-checked v1.83 by examples/build_v184_ppl.py.\n"
            "Per-row Delta/delta, first-refocus phase, navigator and CHESS fixes.\n\nv1.83 candidate, 12 October 2026; source model only.")
    replace('EDITTEXT  "Off-centre RF phase cal","0.1 us per RF pulse (mode 1)","%d",-2000,2000,0,1,v183_phcal;',
            'EDITTEXT  "Off-centre RF phase cal","0.1 us per RF pulse (mode 1)","%d",-2000,2000,0,1,v183_phcal;\n'
            'SCROLLBAR "First-refocus slice phase","off/on","%d",0,1,1,1,v184_phase_on;\n'
            'EDITTEXT "First-refocus phase bias","0.225 deg","%d",-1600,1600,12,1,v184_phase_bias;\n'
            'EDITTEXT "First-refocus phase slope","units / 10000 Hz","%d",-2000,2000,-210,1,v184_phase_slope;')
    replace('VAR_ARRAY "CEST offset frequencies", "Hz","%d",-32767,32767,1,mtc_freq_array, 1000;', '')
    replace("\tint mtc_freq_array[1000];", "")
    # MTC is already rejected; remove the only dead array access as well.
    replace("\t\t\t\tmtc_freq = mtc_freq_array[completed_ex];", "\t\t\t\tmtc_freq = mtc_freq_max;")
    array_ui = 'VAR_ARRAY "Acq table: Delta (0=global)","us","%u",0,65535,0,acq_deltas,512;\n'
    if small_array:
        array_ui += 'VAR_ARRAY "Acq table: delta (0=global)","us","%u",0,10000,0,acq_small_deltas,512;\n'
    replace('VAR_ARRAY "Acq table: direction X",', array_ui + 'VAR_ARRAY "Acq table: direction X",')
    replace("\tint sm_delta, big_delta;", "\tint sm_delta, big_delta;\n"
            "\tint acq_deltas[MAX_DIFF_ACQ];\n" +
            ("\tint acq_small_deltas[MAX_DIFF_ACQ];\n" if small_array else "") +
            "\tint v184_row, v184_return, v184_preflight;\n"
            "\tint v184_phase_on, v184_phase_bias, v184_phase_slope, v184_phcor;\n"
            "\tint v184_raw_views;")
    replace("\tint chess_rfnum;", "\tint chess_rfnum, chess_gauss_mul;")
    replace('SCROLLBAR "Fat Sat RF calibration value","%","%.2f",0,2047,256,20.48,chess_mul;',
            'SCROLLBAR "Fat Sat rect RF calibration","%","%.2f",0,2047,256,20.48,chess_mul;\n'
            'SCROLLBAR "Fat Sat gauss RF calibration","%","%.2f",0,2047,51,20.48,chess_gauss_mul;')
    replace("NEWSHAPE_SETUP(chess_rfnum, chess_mul)", "NEWSHAPE_SETUP(chess_rfnum, chess_gauss_mul)")
    # Both raw view count and phase gradient come from console PARSETUP.
    replace("\t\tviews_per_seg=views_per_seg-1;\n\t\tno_views=(no_views/(views_per_seg+1))*views_per_seg;",
            "\t\tv184_raw_views=no_views;\n"
            "\t\tviews_per_seg=views_per_seg-1;\n"
            "\t\tno_views=(no_views/(views_per_seg+1))*views_per_seg;\n"
            "\t\tgp_init_var=scale(gp_init_var,no_views,v184_raw_views);")
    replace("\tcrusher_etl = views_per_seg+(nav_on==2);",
            "\tcrusher_etl = views_per_seg;\n\tif (nav_on==2) crusher_etl=crusher_etl+1;")
    replace("\tif (((no_experiments)%(no_diff_acq))!=0)",
            '\tif ((no_diff_acq<1)||(no_diff_acq>MAX_DIFF_ACQ))\n'
            '\t{ printf("no_diff_acq %d must be 1..512\\n", no_diff_acq); goto end; }\n'
            '\tif (((no_experiments)%(no_diff_acq))!=0)')
    # A shared untimed kernel avoids duplicating costly long expressions.
    start = s.index("#ifdef DELTAS_IN_MILLISECONDS\n\tbig_delta_us")
    stop = s.index("\n\t\n\t/* The newshape macro", start)
    old_kernel = s[start:stop]
    arithmetic_start = old_kernel.index("\tb_kfac = 0;")
    arithmetic = old_kernel[arithmetic_start:]
    kernel = """\tv184_return=0;
\tv184_row=0;
v184_kernel:
\tbig_delta_us=IntToLong(big_delta);
\tif (acq_deltas[v184_row]!=0)
\t\tbig_delta_us=IntToLong(acq_deltas[v184_row]);
\tif (big_delta_us<0L) big_delta_us=big_delta_us+65536L;
\tsm_delta_us=IntToLong(sm_delta);
"""
    if small_array:
        kernel += "\tif (acq_small_deltas[v184_row]!=0) sm_delta_us=IntToLong(acq_small_deltas[v184_row]);\n"
    kernel += """\tif ((sm_delta_us<200L)||(sm_delta_us>10000L)||(big_delta_us<=sm_delta_us))
\t{ printf("Row %d: need 200<=delta<=10000 us, Delta>delta\\n",v184_row); goto end; }
""" + arithmetic + """
\tif (v184_return==1) goto v184_b_return;
\tif (v184_return==2) goto v184_row_return;
"""
    s = s[:start] + kernel + s[stop:]
    # Move max-b and inversion into each row, preserving separate b/DAC tables.
    first = s.index("\t\tmax_diff_grad = 30000;", s.index("b_value_direction_done:"))
    end = s.index("\t\tb_target = IntToLong(acq_b[b_calc_cnt]);", first)
    maxb = s[first:end]
    maxb = maxb.replace("\t\tb_calc_cnt = 0;\nb_value_entry_loop:\n", "")
    s = s[:first] + """\t\tb_calc_cnt=0;
b_value_entry_loop:
\t\tv184_row=b_calc_cnt;
\t\tv184_return=1;
\t\tgoto v184_kernel;
v184_b_return:
""" + maxb + s[end:]
    replace("diff_acq_loop:\n", """diff_acq_loop:
\tv184_row=diff_acq_cnt;
\tv184_return=2;
\tgoto v184_kernel;
v184_row_return:
""")
    # Reuse the real timing/gradient guards for ALL rows before the first RF.
    replace("\tcompleted_ex = 0;\n\tdisacq_cnt = 0;", "\tv184_preflight=1;\n\tcompleted_ex = 0;\n\tdisacq_cnt = 0;")
    first_validator = s.index("#ifdef VALIDATOR\n\tif (validate==1)")
    validator_end = s.index("#endif", first_validator) + len("#endif")
    s = s[:first_validator] + s[validator_end:]
    replace("#ifdef VALIDATOR\n\tif (validate==1)\n\t{\n\t\ttempl1 = IntToLong(no_views/views_per_seg)", """\tif (v184_preflight==1)
\t{
\t\tdiff_acq_cnt=diff_acq_cnt+1;
\t\tstarttimer();
\t\tif (diff_acq_cnt<no_diff_acq) goto diff_acq_loop;
\t\tv184_preflight=0;
\t\tdiff_acq_cnt=0;
\t\tif (validate!=1) goto diff_acq_loop;
\t}
#ifdef VALIDATOR
\tif (validate==1)
\t{
\t\ttempl1 = IntToLong(no_views/views_per_seg)""")
    # Compute outside the tight first-refocus timer, after signed slice Hz exist.
    phase = """\tv184_phcor=phcor0;
\tif (v184_phase_on!=0)
\t{
\t\tif ((v183_phmode!=0)||(v184_phase_on!=1)||(v184_phase_bias<-1600)||(v184_phase_bias>1600)||
\t\t    (v184_phase_slope<-2000)||(v184_phase_slope>2000)||(slice_freq_long<-100000L)||(slice_freq_long>100000L))
\t\t{ printf("v184_phase_on: need v183_phmode 0, <=100 kHz\\n"); goto end; }
\t\ttempl1=IntToLong(v184_phase_slope)*slice_freq_long;
\t\tif (templ1<0L) templ1=templ1-5000L;
\t\telse templ1=templ1+5000L;
\t\tv184_phcor=scale(templ1,1,10000);
\t\tv184_phcor=(phcor0%1600+v184_phase_bias+v184_phcor)%1600;
\t}
"""
    replace("\tslice_freq_var = 0;\n\tv183_f=0L;", phase + "\tslice_freq_var = 0;\n\tv183_f=0L;")
    replace("v182_rfp=phase_180-phcor0-v182_pacc/6250L;", "v182_rfp=phase_180-v184_phcor-v182_pacc/6250L;")
    replace("phase(phase_180-phcor0);", "phase(phase_180-v184_phcor);")
    # Match actual PPR values; keep CHESS UI safe when building a fresh protocol.
    for old, new in (('-32000,32000,0,1,chem_shift_freq', '-32000,32000,-1400,1,chem_shift_freq'),
                     ('100,5000,4500,1,t_chess', '100,5000,710,1,t_chess'),
                     ('2,30,2,1,t_chess_gauss', '2,30,7,1,t_chess_gauss'),
                     ('100,30000,3000,1,tcrush_chess', '100,30000,1000,1,tcrush_chess'),
                     ('-32767,32767,0,1,gs_chess_amp', '-32767,32767,6000,1,gs_chess_amp')):
        replace(old, new)
    replace("templ2 = 30+2*tramp+tcrush_chess;", "templ2 = 90+2*tramp+tcrush_chess;")
    replace("\t\t\tfrequency_buffer(4);\n\t\t\treset_frequency();\n\t\twaittimer(300);",
            "\t\t\tfrequency_buffer(4);\n\t\t\treset_frequency();\n\t\twaittimer(500);")
    # Inherited terse messages: same statements, plain-language text only.
    for old, new in INHERITED_MESSAGES:
        replace(old, new)
    # Preserve checks/control flow, compact only long printed literals. Each
    # long literal keeps its historical occurrence code; REWORDED replaces it
    # with a <=48-character message naming the failed check. Unlisted codes
    # (comments, and prints inside timed windows) still print the bare code.
    errors = {}
    def short_literal(m):
        text, args = m.group(1), m.group(2)
        if len(text) <= 48:
            return m.group(0)
        code = f"V184 E{len(errors)+1:03d}"
        if code in REWORDED:
            short, new_args = REWORDED[code]
            if new_args is not None:
                args = new_args
        else:
            formats = [v for v in re.findall(CONVERSION, text) if v != "%%"]
            short = code + (" " + " ".join(formats) if formats else "") + r"\n"
        _check_message(short, args)
        errors[code] = {"original": text, "printed": short}
        return 'printf("' + short + '"' + args + ');'
    count = len(re.findall(PRINTF_LITERAL, s))
    s = re.sub(PRINTF_LITERAL + r'([^\n]*?)\);', short_literal, s)
    if len(errors) != 46 or len(re.findall(PRINTF_LITERAL + r'[^\n]*?\);', s)) != count:
        raise RuntimeError("printf literal set changed; review diagnostic codes")
    if set(REWORDED) - set(errors):
        raise RuntimeError("REWORDED names a code that is not generated")
    for m in re.finditer(PRINTF_LITERAL + r'([^\n]*?)\);', s):
        _check_message(m.group(1), m.group(2))
    return s, errors


PRINTF_LITERAL = r'printf\("([^"\n]*(?:\\.[^"\n]*)*)"'
CONVERSION = r"%(?:[-+0 #]*\d*(?:\.\d+)?[hlL]?[diuoxXfFeEgGcs%])"


def _check_message(literal, args):
    """Console literals stay <=48 source characters; one argument per conversion."""
    if len(literal) > 48:
        raise RuntimeError(f"printf literal over 48 characters: {literal}")
    conversions = [v for v in re.findall(CONVERSION, literal) if v != "%%"]
    depth, count = 0, 0
    for char in args:
        depth += char in "(["
        depth -= char in ")]"
        count += char == "," and depth == 0
    if count != len(conversions):
        raise RuntimeError(f"printf argument count mismatch: {literal}{args}")


# Message-only rewording of inherited v1.81-v1.83 literals (no control-flow change).
INHERITED_MESSAGES = (
    ('printf("V182 raw views\\n");',
     'printf("nav_on 2: no_views %d must be N*%d, N>=2\\n", no_views, views_per_seg);'),
    ('printf("V182 off-centre RF timer window invalid\\n");',
     'printf("Off-centre slice: raise tramp/cut diff_tcrush\\n");'),
    ('printf("V182 off-centre RF phase product overflow\\n");',
     'printf("Slice offset %ld Hz too big for RF phase\\n", slice_freq_long);'),
    ('printf("V181 ESP leaves no train read balance\\n");',
     'printf("esp too short for echo train; raise esp\\n");'),
    ('printf("Crusher E2\\n");',
     'printf("crusher_custom_count %d must equal ETL %d\\n", crusher_custom_count, crusher_etl);'),
    ('printf("Crusher E3\\n");', 'printf("crusher_custom_pct[%d] -32768 not allowed\\n", crusher_i);'),
    ('printf("Crusher E7\\n");',
     'printf("Crusher pulse %d: %ld DAC > crusher_max_dac\\n", crusher_i+1, crusher_result);'),
    ('printf("Crusher E8\\n");',
     'printf("Crusher pulse %d: %ld DAC > slew; raise tramp\\n", crusher_i+1, crusher_result);'),
)

# Historical code -> (replacement literal, replacement arguments or None to keep).
# Not listed: E004/E032/E035/E036 (inside comments); E033, E041, E042, E044, E045
# and E046 print inside timed windows (row setup or echo train), so their text
# and printf duration are left exactly as compiled before. To keep the paired
# (_newrf) image estimate within the v1.8 relative budget, these also stay coded:
# E006/E018 (DE is rejected earlier), E011-E013 (PE 0/2, diffusion off),
# E024-E027 (FOVf, TR array, crusher benchmark) and gating reports E028-E031.
REWORDED = {
    "V184 E001": (r"no_experiments %d not a multiple of rows %d\n", ", no_experiments, no_diff_acq"),
    "V184 E002": (r"Row %d: b mode needs larger delta, Delta<=80ms\n", ", b_calc_cnt"),
    "V184 E003": (r"Need 1<=views_per_seg<=no_views<=%d\n", None),
    "V184 E005": (r"esp must be >0 when diff_on is 0\n", None),
    "V184 E007": (r"PE 6/7 needs diff_on 1 and ETL>1\n", None),
    "V184 E008": (r"PE 6/7 needs PF_echoes 0 or ETL\n", None),
    "V184 E009": (r"Imaging views %d not a multiple of 2*ETL %d\n", ", no_views_eff, 2*views_per_seg"),
    "V184 E010": (r"PE 7: imaging views %d not multiple of ETL %d\n", ", no_views_eff, views_per_seg"),
    "V184 E014": (r"PE order 5 needs nav_on 0\n", None),
    "V184 E015": (r"Indep. crushers: tramp %d not 100..1000, x10\n", ", tramp"),
    "V184 E016": (r"tcrush %d: need 1..5000 us, k*tramp/50\n", ", tcrush"),
    "V184 E017": (r"diff_tcrush %d: need 1..10000 us, k*tramp/50\n", ", diff_tcrush"),
    "V184 E019": (r"Crusher schedule needs indep. crushers\n", None),
    "V184 E020": (r"Crusher schedule: ADC too short, add samples\n", None),
    "V184 E021": (r"Crusher DAC train %d, first DWI %d\n", None),
    "V184 E022": (r"Crusher extra %d us; RF flat %d us\n", None),
    "V184 E023": (r"no_slices %d not a multiple of batch %d\n", ", no_slices, batch_slices"),
    "V184 E034": (r"diff_tramp %d must equal tramp %d\n", None),
    "V184 E037": (r"Row %d: Delta %ld > max %ld us for this TE\n",
                  ", diff_acq_cnt, big_delta_us, big_delta_max_4_given_TE"),
    "V184 E038": (r"Lower Delta or raise TE\n", None),
    "V184 E039": (r"Row %d: Delta %ld < min %ld us; raise Delta\n",
                  ", diff_acq_cnt, big_delta_us, big_delta_min"),
    "V184 E040": (r"Diffusion timing:\n", None),
    "V184 E043": (r"TE %d ms < min %ld us; raise TE\n", ", te, min_te"),
}


def set_record(lines, name, value):
    from examples.validate_v182_v1912 import set_record as setter
    setter(lines, name, value)


def generate_ppr(*, phantom=False, small_array=True, etl=8):
    from examples.validate_v182_v1912 import set_array
    if hashlib.sha256(SEED.read_bytes()).hexdigest() != SEED_SHA:
        raise RuntimeError('Accepted protocol seed changed; review provenance')
    lines = SEED.read_bytes().decode("latin-1").replace("\r\n", "\n").split("\n")
    lines[0] = r":PPL G:\J_Figger\FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
    if etl not in (8, 16, 32):
        raise ValueError('Packaged ETL presets are 8, 16, and 32')
    changes = dict(no_experiments=10, no_diff_acq=10, no_disacq=4,
                   p180_scale=200, big_delta=30000, sm_delta=4000,
                   tr=2000, te=44, esp=11, nav_on=1, chess_on=0 if phantom else 1,
                   v183_phmode=0, v183_phcal=0, phcor0=0, chess_mul=256)
    for name, value in changes.items():
        set_record(lines, name, value)
    if etl != 8:
        # Mode 1 stores one ETL-long navigator plus 128 imaging lines.
        set_record(lines, 'no_views', 128 + etl)
        set_record(lines, 'views_per_seg', etl)
    set_array(lines, "acq_b", [10]+[1000]*3+[3000]*3+[6000]*3)
    set_array(lines, "acq_x", [1000,1000,0,0,1000,0,0,1000,0,0])
    set_array(lines, "acq_y", [0,0,1000,0,0,1000,0,0,1000,0])
    set_array(lines, "acq_z", [0,0,0,1000,0,0,1000,0,0,1000])
    # Remove unsupported MTC array record while preserving every other record.
    text = "\n".join(lines)
    text = re.sub(r"(?m)^:VAR_ARRAY mtc_freq_array,[^\n]*(?:\n,[^\n]*)*\n?", "", text)
    additions = [":VAR v184_phase_on, 1", ":VAR v184_phase_bias, 12", ":VAR v184_phase_slope, -210",
                 ":VAR chess_gauss_mul, 51"]
    for name in (["acq_deltas", "acq_small_deltas"] if small_array else ["acq_deltas"]):
        additions += [f":VAR_ARRAY {name}, 512, 0"] + [", " + ", ".join(["0"]*8)]*63 + [", " + ", ".join(["0"]*7)]
    return text.rstrip("\n") + "\n" + "\n".join(additions) + "\n"


def generate_newrf_ppl(source):
    """Separate real AM excitation/refocusing, retaining the stock timing path.

    Deliberately a second PPL: changing one library cannot select two pulse
    roles in the stock source. No added branch is placed in the timed RF path.
    """
    anchor = '#use RF1 "c:\\smis\\seqlib\\RFstd44.seq" pf1'
    if source.count(anchor) != 1:
        raise RuntimeError('Stock RF #use anchor missing')
    paired = source.replace(anchor, anchor + '\n' +
        '#use RF1 "g:\\J_Figger\\seqlib\\v184_exc90.seq" pf18\n' +
        '#use RF1 "g:\\J_Figger\\seqlib\\v184_ref180.seq" pf19')
    paired = paired.replace('\tint v184_raw_views;',
        '\tint v184_raw_views;\n\tint v184_rf90, v184_rf180;')
    paired = paired.replace(
        'EDITTEXT  "RF pulse shape ","1-16","%d",1,16,2,1,rfnum;',
        'EDITTEXT  "RF pulse shape (paired)","fixed 1","%d",1,1,1,1,rfnum;')
    anchor = '\tNEWSHAPE_MAC(17, pf15,"gauss" , 20000, 10)'
    if paired.count(anchor) != 1:
        raise RuntimeError('RF shape map anchor missing')
    # Insert before the existing line, whose trailing vendor comment is kept.
    paired = paired.replace(anchor,
        '\tNEWSHAPE_MAC(18, pf18,"v184_exc90", 1332, 3000)\n' +
        '\tNEWSHAPE_MAC(19, pf19,"v184_ref180", 1332, 3000)\n' + anchor)
    anchor = '\ttsel90 = rf_length[rfnum];'
    paired = paired.replace(anchor,
        '\tif (rfnum!=1) { printf("V184 pair requires rfnum 1\\n"); goto end; }\n'
        '\tv184_rf90=18;\n\tv184_rf180=19;\n' + anchor)
    for multiplier, shape, expected in [('p90_mul', 18, 3), ('p180_mul', 19, 2)]:
        old = f'NEWSHAPE_SETUP(rfnum, {multiplier})'
        if paired.count(old) != expected:
            raise RuntimeError(f'Unexpected {multiplier} role count')
        # Retain variable-index lookups in the tight RF setup path. Literal
        # indices saved modeled instructions and advanced RF starts by 2.56 us.
        role = 'v184_rf90' if shape == 18 else 'v184_rf180'
        paired = paired.replace(old, f'NEWSHAPE_SETUP({role}, {multiplier})')
    return paired.replace('Per-row Delta/delta, first-refocus phase, navigator and CHESS fixes.',
        'Per-row Delta/delta, first-refocus phase, navigator and CHESS fixes.\n'
        'Experimental separate AM excitation/refocusing; ETL 8/16/32 evaluation.\n'
        'Same pulse duration/bandwidth/area; independent scanner RF calibration required.')


def build():
    source, errors = generate_ppl(small_array=True)
    OUT.write_bytes(source.replace("\n", "\r\n").encode("latin-1"))
    new_rf = generate_newrf_ppl(source)
    OUT.with_name(OUT.stem+'_newrf.ppl').write_bytes(new_rf.replace("\n", "\r\n").encode("latin-1"))
    for etl in (8, 16, 32):
        suffix = '' if etl == 8 else f'_etl{etl}'
        for phantom in (False, True):
            name = OUT.stem + suffix + ("_phantom" if phantom else "") + ".ppr"
            protocol=generate_ppr(phantom=phantom, etl=etl)
            (OUT.parent/name).write_bytes(protocol.replace("\n", "\r\n").encode("latin-1"))
            new_name=OUT.stem+'_newrf'+suffix+('_phantom' if phantom else '')+'.ppr'
            (OUT.parent/new_name).write_bytes(protocol.replace(OUT.name,OUT.stem+'_newrf.ppl').replace("\n", "\r\n").encode("latin-1"))
    docs = ROOT/"docs/v184"
    docs.mkdir(parents=True, exist_ok=True)
    (docs/"diagnostics.json").write_text(json.dumps(errors, indent=2)+"\n")
    print(OUT, hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == "__main__":
    build()
