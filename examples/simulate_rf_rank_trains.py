"""Research RF comparison on actual v1.84 1332/2000-us source schedules.

Does not change scanner assets. Each real AM role is independently area
calibrated in the model; physical transmitter headroom remains unmeasured.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.design_v184_rf_pair import affine_rotations, propagate_state
from dwfse.ppl.run import map_events
from dwfse.ppl.ledger import build_ledger, adc_middle_times
from dwfse.ppl.bloch import EventBloch, Grid, SimConfig, rf_calibration_hz_per_unit
from dwfse.vendor_seq import decode

OUT = ROOT/'docs/rf_simulations_2026-10-17'
PPL = ROOT/'scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl'
PPR = PPL.with_suffix('.ppr')
STOCK = ROOT/'scanner/utilities/rfstd44.seq'
STOCK_ID = 'stock_3lobe_1332us'


def mapped(etl, phcor, duration_us, esp_ms=None):
    rfnum = {1332: 1, 2000: 4}[int(duration_us)]
    it = map_events(PPL, PPR, overrides=dict(
        nav_on=1, no_disacq=0, no_views=128+etl, views_per_seg=etl,
        no_slices=1, fov_slice_off=[0,0,0], no_diff_acq=1,
        no_experiments=1, chess_on=0, p180_scale=200, phcor0=phcor,
        v183_phmode=0, v184_phase_on=0, rfnum=rfnum,
        esp=esp_ms if esp_ms is not None else (11 if duration_us==1332 else 12)), max_shots=2,
        stmt_cost_us=0., expr_costs=True, expr_scale=.8)
    led = build_ledger(it, shot_index=2)
    assert len(led['rf']) == etl+1 and len(led['adc']) == etl
    assert all(not issues for issues in led['issues'].values())
    for pulse in led['rf']:
        expected=668 if duration_us==1332 else 1000
        assert len(pulse['t'])==expected
    return it, led


def pulse_bounds(pulse):
    # Stock three-lobe has two zero guards; vendor five-lobe has 1000 samples
    # without the two-guard layout. Preserve each actual playback contract.
    if pulse['frame']=='3lobe_sinc_3kHz':
        return float(pulse['t'][1]),float(pulse['t'][-1]),True
    assert pulse['frame']=='5lobe_sinc_3kHz'
    return float(pulse['t'][0]),float(pulse['t'][0]+len(pulse['t'])*pulse['dt']),False


def make_model(it, led, z, b1, df, t2, ny=8):
    k = led['H']*1000/32767
    ys = ((np.arange(ny)+.5)/ny-.5)*(35e-3/128)
    events=[]; phases=[]; offsets=[]
    for pulse in led['rf']:
        a,b,_=pulse_bounds(pulse)
        gs=led['G']['S'].value_at((a+b)/2-60)*k
        cuts=led['G']['S'].t
        inside=cuts[(cuts > a-60+1e-6)&(cuts < b-60-1e-6)]
        assert all(abs(led['G']['S'].value_at(t+1e-6)*k-gs)<1e-8 for t in inside), 'Gz change within RF'
        assert abs(led['G']['P'].integral(a-60,b-60)) < 1e-6, 'PE gradient within RF'
        offsets.append(gs*z+df)
        phases.append(np.deg2rad(pulse['phase_deg']))
        events.append((a,1,b))
    assert all(np.allclose(off,offsets[0]) for off in offsets)
    for _,t in adc_middle_times(it,led): events.append((t,2,t))
    events.sort()
    prev=events[0][0]; free=[]; kinds=[];e1=[];e2=[]
    for t,kind,end in events:
        dt=(t-prev)*1e-6
        assert dt >= -1e-10, 'Overlapping RF/ADC intervals'
        ga=led['G']['S'].integral(prev-60,t-60)*1e-6*k
        gb=led['G']['P'].integral(prev-60,t-60)*1e-6*k
        free.append(-2*np.pi*(ga*z[:,None]+gb*ys[None,:]+df[:,None]*dt))
        e1.append(np.exp(-dt/3.));e2.append(np.exp(-dt/t2))
        kinds.append(kind);prev=end
    return dict(offsets=offsets[0],b1=b1,phases=np.array(phases),
                kinds=np.array(kinds),free=np.array(free),e1=np.array(e1),
                e2=np.array(e2),ny=ny,t2=t2,
                rx=np.deg2rad([p['rx_phase_deg'] for p in led['adc']]))


def matrices(ex,ref,duration,model):
    return (affine_rotations(ex,model['offsets'],model['b1'],90.,duration,3.,model['t2']),
            affine_rotations(ref,model['offsets'],model['b1'],180.,duration,3.,model['t2']))


def run_matrices(rots, model, initial_phase_deg=0):
    phases=model['phases'].copy()
    phases[0]+=np.deg2rad(initial_phase_deg)
    adc,state=propagate_state(*rots,phases,model['kinds'],model['free'],
                              model['e1'],model['e2'],model['ny'])
    return adc*np.exp(-1j*model['rx'][:,None]),state


def verify_eventbloch(candidate, ex, ref, etl=32, phcor=200, t2=.08, ny=8):
    duration=candidate['duration_us'];dt=duration/len(ex)
    it,led=mapped(etl,phcor,duration)
    z=np.array([-3.1,-2.8,-.43,0,.43,2.8,3.1])*1e-3
    model=make_model(it,led,z,np.ones(len(z)),np.zeros(len(z)),t2,ny)
    reduced,state=run_matrices(matrices(ex,ref,duration*1e-6,model),model,45.)
    led=copy.deepcopy(led)
    stock=decode(STOCK).frame('3lobe_sinc_3kHz')
    cal=rf_calibration_hz_per_unit(stock.samples,stock.wait_ticks/10,
                                    float(it.vars['rfcal'].value))
    for i,pulse in enumerate(led['rf']):
        wave=ex if i==0 else ref
        _,_,guards=pulse_bounds(pulse)
        assert len(wave)==len(pulse['t'])-(2 if guards else 0)
        target_cycles=.25 if i==0 else .5
        active_amp=wave*(target_cycles/(np.sum(wave)*dt*1e-6*cal))
        pulse['amp']=np.r_[0.,active_amp,0.] if guards else active_amp
        if i==0: pulse['phase_deg']+=45.
    ys=((np.arange(ny)+.5)/ny-.5)*(35e-3/128)
    sim=EventBloch(led,Grid(z,ys),cal,SimConfig(t1_s=3.,t2_s=t2,grad_latency_us=60.))
    times=adc_middle_times(it,led)
    _,states=sim.run(led['rf'],{},times)
    direct=np.stack([states[name][0].mean(axis=0) for name,_ in times])
    direct*=np.exp(-1j*model['rx'][:,None])
    return dict(id=candidate['id'],etl=etl,phcor=phcor,initial_phase_deg=45,
                t2_s=t2,max_complex_error=float(np.max(np.abs(direct-reduced))),
                max_final_mz_error=float(np.max(np.abs(states[times[-1][0]][1].mean(axis=0)-state[:,:,2].mean(axis=1)))))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--ids',nargs='*')
    parser.add_argument('--output-prefix',default='trains')
    args=parser.parse_args()
    metadata=json.loads((OUT/'candidates.json').read_text())
    bank=np.load(OUT/'candidates.npz')
    candidates=metadata['candidates']
    if isinstance(candidates,dict): candidates=[dict(id=k,**v) for k,v in candidates.items()]
    if args.ids: candidates=[c for c in candidates if c['id'] in args.ids]
    z0=np.r_[np.linspace(-.5,.5,65),np.linspace(-3.3,-2.3,17),np.linspace(2.3,3.3,17)]*1e-3
    conds=[(b,d) for b in (.8,1.,1.2) for d in (-200.,0.,200.)]
    z=np.tile(z0,len(conds));b1=np.repeat([c[0] for c in conds],len(z0))
    df=np.repeat([c[1] for c in conds],len(z0))
    rows=[];timings=[];parity=[]
    assert any(c['id']==STOCK_ID for c in candidates), 'Stock baseline required'
    comparisons={}
    # Reuse the actual source schedules and RF matrices where possible.
    for t2 in (.08,.2):
        for etl in (8,16,32):
            for phcor in (0,200):
                models={};rots={}
                for candidate in candidates:
                    duration=int(candidate['duration_us'])
                    if duration not in models:
                        it,led=mapped(etl,phcor,duration)
                        models[duration]=make_model(it,led,z,b1,df,t2)
                        if t2==.08:
                            adc_t=np.array([t for _,t in adc_middle_times(it,led)])
                            timings.append(dict(duration_us=duration,etl=etl,phcor=phcor,
                                echo_spacing_us=np.diff(adc_t).tolist(),
                                first_echo_from_excitation_center_us=float(adc_t[0]-(pulse_bounds(led['rf'][0])[0]+duration/2)),
                                selection_hz_per_mm=float(led['G']['S'].value_at(pulse_bounds(led['rf'][0])[0]+duration/2-60)*led['H']/32767)))
                    m=models[duration]
                    ex=bank[candidate['ex_key']].astype(float);ref=bank[candidate['ref_key']].astype(float)
                    rots[candidate['id']]=matrices(ex,ref,duration*1e-6,m)
                for initial in (0.,45.,90.):
                    for candidate in candidates:
                        m=models[int(candidate['duration_us'])]
                        adc,state=run_matrices(rots[candidate['id']],m,initial)
                        for ci,(b,d) in enumerate(conds):
                            sl=slice(ci*len(z0),(ci+1)*len(z0))
                            signal=adc[:,sl][:,:65].mean(axis=1)
                            amps=np.abs(signal)
                            mz=state[sl,:,2].mean(axis=1)
                            row=dict(id=candidate['id'],etl=etl,phcor=phcor,
                                initial_phase_deg=initial,b1=b,b0_hz=d,t2_s=t2,
                                early_mean=float(amps[:min(8,etl)].mean()),
                                late_mean=float(amps[-3:].mean()),
                                train_rms=float(np.sqrt(np.mean(amps**2))),
                                signal_complex=[[float(v.real),float(v.imag)] for v in signal],
                                neighbor_loss_minus=float(np.mean(1-mz[65:82])),
                                neighbor_loss_plus=float(np.mean(1-mz[82:])))
                            key=(etl,phcor,initial,b,d,t2)
                            if candidate['id']==STOCK_ID:comparisons[key]=row
                            rows.append(row)
                print(json.dumps(dict(completed_t2=t2,etl=etl,phcor=phcor,rows=len(rows))),flush=True)
    for row in rows:
        key=tuple(row[k] for k in ('etl','phcor','initial_phase_deg','b1','b0_hz','t2_s'))
        base=comparisons[key]
        for metric in ('early_mean','late_mean','train_rms'):
            row[metric+'_over_stock']=row[metric]/base[metric] if base[metric]>1e-10 else None
        row['max_extra_neighbor_loss']=max(row['neighbor_loss_minus']-base['neighbor_loss_minus'],row['neighbor_loss_plus']-base['neighbor_loss_plus'])
        signal=np.array([complex(*v) for v in row['signal_complex']]);bs=np.array([complex(*v) for v in base['signal_complex']])
        phase=np.angle(signal*np.conj(bs))
        valid=(np.abs(signal)>.01)&(np.abs(bs)>.01)
        row['phase_difference_vs_stock_deg']=np.rad2deg(phase).tolist()
        row['max_phase_difference_deg_above_signal_floor']=float(np.max(np.abs(np.rad2deg(phase[valid])))) if np.any(valid) else None
        row['odd_even_phase_difference_vs_stock_deg']=float(np.rad2deg(np.angle(np.mean(np.exp(1j*phase[::2]))*np.conj(np.mean(np.exp(1j*phase[1::2]))))))
    summary=[]
    for candidate in candidates:
        cr=[r for r in rows if r['id']==candidate['id']]
        summary.append(dict(id=candidate['id'],case_count=len(cr),
            late_ratio_min=float(min(r['late_mean_over_stock'] for r in cr)),
            late_ratio_median=float(np.median([r['late_mean_over_stock'] for r in cr])),
            late_ratio_max=float(max(r['late_mean_over_stock'] for r in cr)),
            rms_ratio_min=float(min(r['train_rms_over_stock'] for r in cr)),
            rms_ratio_median=float(np.median([r['train_rms_over_stock'] for r in cr])),
            max_extra_neighbor_loss=float(max(r['max_extra_neighbor_loss'] for r in cr)),
            max_phase_difference_deg=float(max(r['max_phase_difference_deg_above_signal_floor'] or 0 for r in cr))))
    # Independent finite-RF EventBloch parity for every waveform family.
    for candidate in candidates:
        parity.append(verify_eventbloch(candidate,bank[candidate['ex_key']].astype(float),bank[candidate['ref_key']].astype(float)))
        assert parity[-1]['max_complex_error']<1e-6,parity[-1]
        assert parity[-1]['max_final_mz_error']<1e-6,parity[-1]
    result=dict(scope='Centered first imaging train, actual 1332/2000-us source schedules; independently calibrated quantized real AM pulses. Not scanner qualification or full multislice history.',
        conditions=dict(etls=[8,16,32],phcor0=[0,200],initial_excitation_phase_deg=[0,45,90],
            b1=[.8,1,1.2],b0_hz=[-200,0,200],t1_s=3,t2_s=[.08,.2],
            z_in_slice_points=65,neighbor_points_each=17,phase_voxel_points=8,
            grad_latency_us=60,phase_fix=False,chess=False,diffusion_attenuation=False),
        source_hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (PPL,PPR,STOCK,OUT/'candidates.npz',OUT/'candidates.json',Path(__file__))},
        candidate_summary=summary,timing=timings,parity=parity,cases=rows)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/(args.output_prefix+'.json')).write_text(json.dumps(result,indent=2)+'\n')
    fig,ax=plt.subplots(figsize=(11,6))
    for i,s in enumerate(summary):
        ax.plot([s['late_ratio_min'],s['late_ratio_max']],[i,i],color='#4477AA',lw=2)
        ax.scatter([s['late_ratio_median']],[i],color='#222222',zorder=3)
    ax.axvline(1,color='#999999',ls='--');ax.set_yticks(range(len(summary)),[s['id'] for s in summary])
    ax.invert_yaxis();ax.set_xlabel('Final-three-echo coherent signal / stock (range and median)')
    ax.set_title('Research screening: crossed B1/B0, initial phase, ETL and T2\nEach pulse role independently calibrated; physical RF headroom unmeasured')
    ax.grid(axis='x',alpha=.25);fig.tight_layout();fig.savefig(OUT/(args.output_prefix+'.png'),dpi=160)
    plt.close(fig)
    print(json.dumps(dict(summary=summary,parity=parity)),flush=True)


if __name__=='__main__':main()
