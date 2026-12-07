"""Complete actual-PPL traversal of each plan PPR. Never qualifies hardware.

The bounded gradient audit below uses the same primary+secondary matrix sum
as dwfse.ppl.events.gradient_pwc, with indexed history lookups to make complete
60-row traversals practical. It does not repair or suppress interpreter flags.
"""
from __future__ import annotations
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from dwfse.ppl.run import map_events, load_program
from dwfse.ppl.ppr import read_ppr
from examples.validate_v182_v1912 import NOMINAL

# Equivalent fast path for queries at the present playback time. Full table
# traversal otherwise repeatedly walks every past matrix-selection event.
# Historical queries retain the original implementation and warning behavior.
from dwfse.ppl.interp import GradHW
_selected_at=GradHW.selected_at
_matrix_at=GradHW.matrix_at
_clock_at=GradHW.clock_at
def _current_selected(self,t):
    if self.sel_hist and self.sel_hist[-1][0]<=t+1e-9: return self.sel_hist[-1][1]
    return _selected_at(self,t)
def _current_matrix(self,mid,t):
    ds=self.mats.get(mid)
    if ds and ds[-1][0]<=t+1e-9: return ds[-1]
    return _matrix_at(self,mid,t)
GradHW.selected_at=_current_selected
GradHW.matrix_at=_current_matrix
def _indexed_clock(self,t):
    n=bisect_right(self.clock_hist,t+1e-9,key=lambda row:row[0])-1
    return self.clock_hist[max(n,0)][1]
GradHW.clock_at=_indexed_clock

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def gradient_audit(it):
    g = it.grad
    sel_t = [x[0] for x in g.sel_hist]
    sel_v = [x[1] for x in g.sel_hist]
    mt = {m: [d[0] for d in ds] for m, ds in g.mats.items()}
    peaks, readiness = {}, {}
    for axis, k in zip('SPR', (2, 3, 4)):
        peak, count, samples = 0.0, 0, []
        for t0, t1, prim, sec in g.ch[axis].segments:
            if t1 <= t0 or (not prim and not sec): continue
            lo, hi = bisect_right(sel_t, t0), bisect_left(sel_t, t1)
            cuts = {t0, t1, *sel_t[lo:hi]}
            mids = {m for v in sel_v[max(0,lo-1):hi+1] for m in (v,v+256)}
            for m in mids:
                ts = mt.get(m, [])
                cuts.update(ts[bisect_right(ts,t0):bisect_left(ts,t1)])
            cuts = sorted(cuts)
            for a, b in zip(cuts, cuts[1:]):
                n = bisect_right(sel_t, a+1e-9)-1
                mid = sel_v[n] if n >= 0 else 0
                val = 0.0
                for m, sample in ((mid,prim),(mid+256,sec)):
                    if not sample: continue
                    j = bisect_right(mt.get(m,[]),a+1e-9)-1
                    d = g.mats[m][j] if j >= 0 else None
                    issue = ('undefined' if d is None else
                             ('unready' if a < d[1]-1e-9 else None))
                    if issue:
                        count += 1
                        if len(samples)<3: samples.append({'t_us':a,'matrix':m,'kind':issue})
                    if d is not None: val += sample/32767.0*d[k]
                peak = max(peak,abs(val))
        peaks[axis] = peak
        readiness[axis] = {'count':count,'first_examples':samples}
    return peaks, readiness

def validate(item):
    t0=time.monotonic()
    path=ROOT/item['ppr_path']
    p,meta=read_ppr(path)
    ppl=ROOT/'scanner'/meta['ppl'].replace('\\','/').split('/')[-1]
    etl=int(p['views_per_seg'])-(p['nav_on']==2)
    nav=p['nav_on']; raw=p['no_views']; slices=p['no_slices']
    imaging=raw if nav==0 else ((raw//(etl+1)-1)*etl if nav==2 else raw-etl)
    shots_per_volume=imaging//etl+(nav>0)
    volumes=p['no_experiments']; rows=p['no_diff_acq']
    expected_shots=(shots_per_volume*volumes+p['no_disacq'])*slices
    errors=[]
    checks={'latin1_crlf': b'\n' not in path.read_bytes().replace(b'\r\n',b''),
            'rows_divide_volumes':volumes%rows==0,
            'header_raw_divisible':raw%p['views_per_seg']==0,
            'declared_imaging_pe':imaging==item['pe'],
            'slice_offset_count':len(p['fov_slice_off'])==slices,
            'all_table_lengths':all(len(p[k])==512 for k in
                ('acq_b','acq_grad','acq_x','acq_y','acq_z','acq_deltas','acq_small_deltas'))}
    editable=[line.split(',')[-1].strip(' ;\r').lower() for line in
              re.findall(r'^(?:EDITTEXT|SCROLLBAR)[^\n]*',ppl.read_text(encoding='latin1'),re.M)]
    actual=[name.lower() for name in re.findall(r'^:VAR\s+(\w+),',path.read_text(encoding='latin1'),re.M)]
    checks['scanner_editable_variable_order']=[v for v in actual if v in editable]==editable
    from fix_console_order import ordered_bytes
    checks['scanner_complete_parameter_record_order']=ordered_bytes(path.read_bytes(),ppl)==path.read_bytes()
    for name,expected in {'te':item['te_ms'],'esp':11,'tr':item['tr_ms'],
        'no_experiments':item['volumes'],'no_diff_acq':len(item['rows']),
        'nav_on':item['nav'],'v183_phmode':0,'phcor0':0,'alpha':90,
        'v184_phase_on':item['v184_phase_on'],'no_disacq':4,'no_discard':0,
        'no_samples':128,'sample_period':250,'no_averages':1,
        'slice_mm_10':0,'big_delta':30000,'sm_delta':4000}.items():
        checks['exact_'+name]=p[name]==expected
    thickness=item.get('thin_mm') or 1
    checks['exact_slice_offsets']=p['fov_slice_off']==[round(z*400/thickness) for z in item['slices']]
    checks['exact_slice_gradient']=p['gs_var']==round(-1377/thickness)
    checks['matched_phase_calibration']=p['gp_init_var']==-round(1000*raw/136)
    for key,name in [('acq_b','b'),('acq_x','x'),('acq_y','y'),('acq_z','z'),
                     ('acq_deltas','big_delta_us'),('acq_small_deltas','small_delta_us')]:
        checks['exact_'+key]=p[key][:rows]==[r[name] for r in item['rows']]
    for name,value in zip(('chess_on','chess_gauss','chess_mul','t_chess','t_chess_gauss','chess_gauss_mul'),item['chess']):
        checks['exact_'+name]=p[name]==value
    sys.path.insert(0,str(ROOT/'scanner/recon'))
    import numpy as np
    from bare_bones_recon_fse import read_diffusion,diffusion_timing_sidecar,pe_rows
    from effective_b import navigator_policy
    from shot_navigator import split_mode2
    txt=path.read_bytes().decode('latin1')
    diff=read_diffusion(txt)
    timing=diffusion_timing_sidecar(diff,volumes)
    checks['recon_timing_by_volume']=all(
        timing['BigDeltaByVolume_ms'][v]==(item['rows'][v%rows]['big_delta_us'] or 30000)/1000 and
        timing['SmallDeltaByVolume_ms'][v]==(item['rows'][v%rows]['small_delta_us'] or 4000)/1000
        for v in range(volumes))
    checks['recon_auto_navigator_off']=navigator_policy(txt)==('off','off')
    checks['recon_pe_permutation']=set(pe_rows(imaging,etl,1))==set(range(imaging))
    if nav==2:
        _,image,shotnav=split_mode2(np.zeros((raw,128),np.complex64),etl,imaging)
        checks['recon_nav2_split']=image.shape==(imaging,128) and len(shotnav)==imaging//etl
    it=map_events(ppl,path,max_shots=expected_shots+2,rf_latency_us=3.0,**NOMINAL)
    checks['normal_completion']=it.vars['completed_ex'].value==volumes and it.shots==expected_shots
    preflight=[e[2]['diff_acq_cnt'] for e in it.misc_events if e[0]=='preflight']
    checks['all_rows_preflight']=set(preflight)==set(range(rows))
    groups=defaultdict(list); stored=Counter(); dummies=Counter()
    for a in it.adc:
        v=a['vars']; key=(v['completed_ex'],v['current_slice'])
        if a['dummy_cycles']:
            dummies[v['current_slice']]+=1
            continue
        stored[key]+=1
        if nav and v['nav_cnt']==0: continue
        if nav==2 and v['echo_cnt']>etl: continue
        groups[key].append(v)
    coverage=[]
    for volume in range(volumes):
        for z in range(1,slices+1):
            v=groups[(volume,z)]; pe=[a['gp_mul'] for a in v]
            ok=(len(pe)==imaging and set(pe)==set(range(-imaging//2,imaging//2)))
            checks[f'coverage_v{volume+1}_s{z}']=ok
            checks[f'stored_v{volume+1}_s{z}']=stored[(volume,z)]==raw
            coverage.append({'volume':volume+1,'row':volume%rows+1,'slice':z,
                             'imaging_adc':len(pe),'distinct_pe':len(set(pe)),
                             'pe_min':min(pe) if pe else None,'pe_max':max(pe) if pe else None,
                             'stored_adc':stored[(volume,z)],
                             'first_last_gp_var':[v[0]['gp_var'],v[-1]['gp_var']] if v else [],
                             'max_abs_gp_var':max((abs(a['gp_var']) for a in v),default=0),
                             'big_delta_us':v[0]['big_delta_us'] if v else None,
                             'small_delta_us':v[0]['sm_delta_us'] if v else None})
    peaks,ready=gradient_audit(it)
    flags=Counter(f['kind'] for f in it.flags)
    checks['combined_logical_gradient_dac']=all(x<=32767+1e-6 for x in peaks.values())
    checks['no_timer_overrun']=flags['timer_overrun']==0
    checks['no_rf_adc_or_dac_range_flags']=not any(f['kind']=='adc' or
          (f['kind']=='rf' and 'differ from frame dwell' not in f['msg']) or
          (f['kind']=='gradient' and 'outside DAC range' in f['msg']) for f in it.flags)
    for k,ok in checks.items():
        if not ok: errors.append(k)
    row_dac=[]
    for n in range(rows):
        row_dac.append({'row':n+1,'requested_b':p['acq_b'][n],
                        'direction_int':[p[k][n] for k in ('acq_x','acq_y','acq_z')],
                        'inverted_diffusion_dac':it.vars['acq_grad'].value[n],
                        'big_delta_entry_us':p['acq_deltas'][n],
                        'small_delta_entry_us':p['acq_small_deltas'][n]})
    warnings=bool(flags or any(x['count'] for x in ready.values()))
    return dict(id=item['id'],ppr=item['ppr_path'],ppr_sha256=sha(path),
                source=ppl.relative_to(ROOT).as_posix(),source_sha256=sha(ppl),
                inputs=it.inputs,header={'raw_views':raw,'vps':p['views_per_seg'],
                'etl':etl,'imaging_pe':imaging,'rows':rows,'volumes':volumes,'slices':slices},
                shots=it.shots,expected_slice_shots=expected_shots,
                executed_model_seconds=it.t/1e6,
                discard_once_estimate_seconds=(volumes*shots_per_volume+p['no_disacq'])*p['tr']/1000,
                printed_formula_seconds=volumes*(shots_per_volume+p['no_disacq'])*p['tr']/1000,
                preflight_rows_0based=preflight,coverage=coverage,row_dac=row_dac,
                flag_counts=dict(flags),first_flags=it.flags[:5],last_flags=it.flags[-3:],
                combined_logical_gradient_peaks_dac=peaks,matrix_readiness=ready,
                console_output=it.out,checks=checks,errors=errors,
                reconstruction={'timing':timing,'auto_nav_correction':'off','auto_shot_correction':'off',
                    'synthetic_geometry_checked':True,'physical_raw_data_checked':False},
                status='REJECTED' if errors else ('CONTROL_FLOW_PASS_PLAYBACK_WARNINGS' if warnings else 'MODEL_PASS'),
                vendor_compile='NOT_PERFORMED',console_acceptance='NOT_PERFORMED',
                physical_measurement='NOT_PERFORMED',wall_seconds=time.monotonic()-t0)

def freeze_inputs(results):
    files=set()
    for r in results:
        files.add(r['source'])
        files.update(r['inputs']['includes'])
        files.update(v['file'] for v in r['inputs']['libraries'].values())
    records=[]
    for f in sorted(files):
        src=ROOT/f; dst=HERE/'frozen_inputs'/f
        dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
        records.append({'original':f,'frozen_copy':dst.relative_to(HERE).as_posix(),'sha256':sha(src)})
    return records

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--match',default='');ap.add_argument('--workers',type=int,default=4)
    args=ap.parse_args()
    items=json.loads((HERE/'protocol_index.json').read_text())['protocols']
    items=[x for x in items if args.match in x['id']]
    out=HERE/'validation';out.mkdir(exist_ok=True)
    results=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futures={pool.submit(validate,x):x for x in items}
        for fut in as_completed(futures):
            x=futures[fut]
            try: r=fut.result()
            except Exception as e: r={'id':x['id'],'status':'EXCEPTION','error':repr(e)}
            (out/(x['id']+'.json')).write_text(json.dumps(r,indent=2)+'\n')
            results.append(r)
            print(x['id'],r['status'],r.get('errors',r.get('error','')),flush=True)
    all_results=[json.loads(p.read_text()) for p in out.glob('*.json') if p.name!='summary.json']
    good=[r for r in all_results if 'inputs' in r]
    summary={'scope':'complete actual-PPL source traversal; no vendor or scanner qualification',
             'status_counts':dict(Counter(r['status'] for r in all_results)),
             'protocols':[{'id':r['id'],'status':r['status'],'errors':r.get('errors',[])} for r in all_results],
             'frozen_inputs':freeze_inputs(good)}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return int(any(r['status'] in ('REJECTED','EXCEPTION') for r in results))

if __name__=='__main__': raise SystemExit(main())
