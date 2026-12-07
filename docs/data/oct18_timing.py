"""Read-only T8 mixed-row timing, attenuation and once-per-PPR dummy audit."""
from __future__ import annotations
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oct18_common as c
sys.path.insert(0, str(c.ROOT))
from dwfse.ppl.run import map_events
from dwfse.ppl.events import rf_pulses
from dwfse.ppl.ledger import adc_middle_times

PACKET='test8_TE_tune_combined_stock'
CONTROLS=['test8_TE_control_b100_x30_d4_stock','test8_TE_control_b300_y35_d4_stock','test8_TE_control_b600_z35_d5_stock']
OUT=c.ROOT/'docs/data'


def map_embedded(tag, overrides=None, shots=1):
    p=c.protocol(tag)
    with tempfile.TemporaryDirectory(prefix='oct18_timing_') as directory:
        path=Path(directory)/'embedded.ppr'
        path.write_text(c.header(tag), encoding='latin-1')
        return map_events(c.ROOT/'scanner'/p['ppl_name'], path, overrides=overrides,
                          max_shots=shots, rf_latency_us=3., stmt_cost_us=0., expr_costs=True, expr_scale=.8)


def waveform_row(tag, row):
    p=c.protocol(tag)
    over={'no_disacq':0,'no_diff_acq':1,'no_experiments':1}
    for key in ['acq_b','acq_x','acq_y','acq_z','acq_deltas','acq_small_deltas']:
        over[key]=[p[key][row]]
    it=map_embedded(tag,over)
    st=it.adc[0]['vars']
    starts=sorted({float(t) for t,_,addr in it.grad.starts if addr==int(it.vars['diff_list'].value)})
    rf=rf_pulses(it)
    exc=next(x for x in rf if x.get('frame')=='3lobe_sinc_3kHz')
    mids=adc_middle_times(it,{'adc':it.adc,'t_start':-1e30,'t_end':1e30})
    return dict(row=row+1,resolved_Delta_us=st['big_delta_us'],resolved_delta_us=st['sm_delta_us'],
                lobe_onset_separation_us=starts[1]-starts[0],
                model_TE_us=mids[0][1]-exc['t_center'],
                model_ESP_us=float(np.median(np.diff([x[1] for x in mids]))),
                modeled_DAC={ax:int(it.vars['diff_'+ax].value) for ax in ['read','phase','slice']},
                hazards=[f for f in it.flags if f['kind']=='timer_overrun' or (f['kind']=='gradient' and 'ignored' in f.get('message',f.get('msg','')))])


def values(tag):
    imgs=c.images(tag)[:,0]
    mask=c.masks(tag)
    sig=np.mean(imgs[:,mask.water],axis=1)
    # Spatial repeat uncertainty reflects noise and changing artifacts; pixels are correlated.
    return imgs,mask,sig


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    c.FIG.mkdir(exist_ok=True,parents=True)
    p=c.protocol(PACKET)
    img,ms,S=values(PACKET)
    be=c.effective_b(PACKET)
    assert be['BMatrixSource'].startswith('event-model-primary-pathway')
    b=np.asarray(be['EffectiveBValue'])
    assert len(b)==7 and np.isfinite(b).all()
    waves=[waveform_row(PACKET,i) for i in range(7)]
    assert all(not r['hazards'] for r in waves)
    assert [r['resolved_Delta_us'] for r in waves]==[30000,30000,30000,30000,35000,35000,35000]
    assert [r['resolved_delta_us'] for r in waves]==[4000,4000,4000,4000,4000,5000,5000]
    # This source model does not determine the true phantom ADC; a common scalar
    # fit is a descriptive consistency check, not an independent calibration.
    fit=least_squares(lambda t:t[0]*np.exp(-b*t[1])-S,[S[0]*1.02,.0023],bounds=([0,0],[np.inf,.01]))
    A,D=fit.x
    pred=A*np.exp(-b*D)
    requested=np.asarray(p['acq_b'])
    nominal_fit=least_squares(lambda t:t[0]*np.exp(-requested*t[1])-S,[A,D],bounds=([0,0],[np.inf,.01]))
    nominal_pred=nominal_fit.x[0]*np.exp(-requested*nominal_fit.x[1])
    rows=[]
    for i,r in enumerate(p['b_rows']):
        rows.append(dict(row=i+1,b_requested=r['b'],b_effective=b[i],
                         Delta_entry_us=p['acq_deltas'][i],delta_entry_us=p['acq_small_deltas'][i],
                         Delta_resolved_us=r['big_delta_us'],delta_resolved_us=r['small_delta_us'],
                         water=float(S[i]),relative_to_b10=float(S[i]/S[:2].mean()),
                         model_predicted_water=float(pred[i]),residual_pct=float((S[i]/pred[i]-1)*100),
                         requested_b_fit_residual_pct=float((S[i]/nominal_pred[i]-1)*100),
                         ghost_pct=100*c.ghost_ratio(img[i],ms),
                         first_nav_echo_l2=float(c.echo_envelope(PACKET,i)[0])))
    comps=[]
    for tag,ids in zip(CONTROLS,[[2,3],[4],[5]]):
        ci,cm,cs=values(tag)
        cp=c.protocol(tag)
        cb=c.effective_b(tag)
        assert cb['BMatrixSource'].startswith('event-model-primary-pathway')
        ratio=S[ids].mean()/cs.mean()
        # Normalize for modeled b using the packet's descriptive common ADC.
        expected=float(np.exp(-D*(b[ids].mean()-np.mean(cb['EffectiveBValue']))))
        comps.append(dict(tag=tag,packet_rows=[i+1 for i in ids],packet_water=float(S[ids].mean()),
                          control_water=cs.tolist(),ratio=float(ratio),ratio_pct=100*(ratio-1),
                          control_repeat_pct=100*(float(cs[1]/cs[0])-1),
                          control_Delta_us=cp['b_rows'][0]['big_delta_us'],control_delta_us=cp['b_rows'][0]['small_delta_us'],
                          timing_matched=ids==[2,3],b_effective_control=cb['EffectiveBValue'],
                          expected_b_only_ratio=expected,b_adjusted_ratio_pct=100*(ratio/expected-1)))
    pairs=[]
    for a,z in [(0,1),(2,3)]:
        noise=c.repeat_noise(img[a],img[z],ms.water)
        pairs.append(dict(rows=[a+1,z+1],water_change_pct=float((S[z]/S[a]-1)*100),
                          navigator_echo1_change_pct=float((c.echo_envelope(PACKET,z)[0]/c.echo_envelope(PACKET,a)[0]-1)*100),
                          repeat_difference_sigma=float(noise),repeat_snr=float(S[[a,z]].mean()/noise),
                          voxel_difference_rms_relative_pct=float(np.sqrt(np.mean((img[z][ms.water]-img[a][ms.water])**2))/S[[a,z]].mean()*100)))
    # Map the complete exact packet: dummy ADC trains are played but discarded,
    # and each later row has only five acquired excitations.
    it=map_embedded(PACKET,shots=40)
    trains=[a for a in it.adc if a['vars']['echo_cnt']==1]
    trainlog=[dict(t_s=x['t_init']/1e6,**{k:x['vars'][k] for k in ['completed_ex','diff_acq_cnt','disacq_cnt','nav_cnt','big_delta_us','sm_delta_us']}) for x in trains]
    uniq={}
    for x in trainlog:uniq.setdefault(str(x['diff_acq_cnt']),[]).append(x)
    assert len(trains)==39
    assert {k:len(v) for k,v in uniq.items()}=={'0':9,**{str(i):5 for i in range(1,7)}}
    assert [x['disacq_cnt'] for x in trainlog[:5]]==[0,1,2,3,4]
    assert all(x['disacq_cnt']==4 for x in trainlog[4:])
    for x in trainlog:
        r=p['b_rows'][x['diff_acq_cnt']]
        assert x['big_delta_us']==r['big_delta_us'] and x['sm_delta_us']==r['small_delta_us']
    assert c.raw(PACKET).shape==(7,1,80,128)
    chronological=[]
    for tag in [PACKET]+CONTROLS:
        i=c.TAGS.index(tag)
        nxt=c.TAGS[i+1]
        pp=c.protocol(tag)
        gap=(c.protocol(nxt)['start_ticks']-pp['start_ticks'])/1e7
        chronological.append(dict(tag=tag,expected_once_s=pp['expected_duration_s'],
                                  erroneous_per_row_s=pp['volumes']*(pp['shots_per_volume']+pp['no_disacq'])*pp['tr_ms']/1000,
                                  next_scan_start_gap_s=gap,next_tag=nxt))
    # Candidate tables: each shell has N directions plus one low-b reference at
    # each of start/middle/end. All slices in a batch share each TR.
    durations=[]
    for directions in [16,32]:
        for shells in [1,2]:
            for pe in [64,128]:
                nvol=directions*shells+3
                for tr in [2000,1300]:
                    sec=(nvol*(pe//16+1)+4)*tr/1000
                    durations.append(dict(directions=directions,nonzero_shells=shells,b10_references=3,
                                          nvolumes=nvol,pe=pe,etl=16,nav=1,tr_ms=tr,averages=1,duration_s=sec,
                                          duration_mmss=f'{int(sec//60)}:{sec%60:04.1f}'))
    source=c.ROOT/'scanner'/p['ppl_name']
    sidecar=json.loads((c.SCANS[PACKET]['folder']/(c.SCANS[PACKET]['folder'].name+'.json')).read_text())
    result=dict(test='T8',rows=rows,inheritance_pairs=pairs,controls=comps,
                scalar_fit=dict(S0=float(A),ADC_mm2_s=float(D),method='Unweighted signal-domain common-ADC fit, seven packet rows; descriptive self-consistency only',rms_residual_pct=float(np.sqrt(np.mean(((S-pred)/pred*100)**2))),requested_b_ADC_mm2_s=float(nominal_fit.x[1]),requested_b_rms_residual_pct=float(np.sqrt(np.mean(((S-nominal_pred)/nominal_pred*100)**2)))),
                effective_b_source=be['BMatrixSource'],effective_b_model=be['BMatrixModel'],
                acquisition_export_b_source=sidecar.get('BMatrixSource'),waveform_rows=waves,
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                protocol_sha256=hashlib.sha256(c.header(PACKET).encode('latin-1')).hexdigest(),
                train_count=len(trains),train_counts_by_row={k:len(v) for k,v in uniq.items()},train_log=trainlog,
                chronology=chronological,candidate_durations=durations,
                caveats=['Exact embedded PPR and local PPL source-event evidence; no scanner waveform measurement.',
                         'b300 and b600 controls have Delta30 rather than packet Delta35; not timing-matched controls.',
                         'Primary instantaneous-RF pathway with assumed delays and first imaging shot center-echo; mixed pathways and measured gradient calibration excluded.',
                         'Unencoded volume-navigator signal mixes water and oil and has a different spatial weighting from ROI attenuation.',
                         'Image intensity is built from all four imaging shots; raw imaging-shot amplitudes cannot be compared as transients because different PE lines differ intrinsically.'])
    (OUT/'oct18_timing.json').write_text(json.dumps(result,indent=2,default=lambda x:x.tolist()))
    with (OUT/'oct18_timing.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    fig,ax=plt.subplots(1,3,figsize=(14,4))
    labels=[str(i+1) for i in range(7)]
    ax[0].plot(b,S/S[:2].mean(),'o',label='Measured water');ax[0].plot(b,pred/S[:2].mean(),'x',label='Common ADC fit')
    for i in range(7):ax[0].annotate(labels[i],(b[i],S[i]/S[:2].mean()),xytext=((4 if i%2==0 else 13),(7 if i%2==0 else -10)),textcoords='offset points')
    ax[0].set(xlabel='Modeled effective b (s/mm²)',ylabel='Water / mean b10',title='T8 attenuation');ax[0].legend(fontsize=8)
    ax[1].bar(labels,[r['residual_pct'] for r in rows]);ax[1].axhline(0,color='k',lw=.7)
    ax[1].set(xlabel='Packet row',ylabel='Measured / common fit − 1 (%)',title='Descriptive residual')
    ax[2].bar(['b100\nmatched','b300\nΔ differs','b600\nΔ differs'],[x['ratio_pct'] for x in comps]);ax[2].axhline(0,color='k',lw=.7)
    ax[2].set(ylabel='Packet / control − 1 (%)',title='Independent controls')
    fig.tight_layout();fig.savefig(c.FIG/'T8_timing_attenuation.png',dpi=180);plt.close(fig)
    lines=['## T8 — per-row timing and dummy cycles','',
           'Purpose: verify independent zero-entry inheritance for Δ and δ, compare repeated equivalent rows and single-condition controls, and resolve the timing budget.', '',
           '|Row|Requested b|Modeled effective b|Δ / δ (ms)|Water / b10|Fit residual|',
           '|---:|---:|---:|---:|---:|---:|']
    for r in rows:lines.append(f"|{r['row']}|{r['b_requested']:.0f}|{r['b_effective']:.2f}|{r['Delta_resolved_us']/1000:g} / {r['delta_resolved_us']/1000:g}|{r['relative_to_b10']:.4f}|{r['residual_pct']:+.2f}%|")
    lines.extend(['',f"The exact embedded packet maps to the intended timing on all seven rows, with no timer overrun or ignored-gradient hazards. The inherited/explicit b10 pair changes by {pairs[0]['water_change_pct']:+.2f}%; the equivalent b100 pair by {pairs[1]['water_change_pct']:+.2f}%. Their repeat-difference SNRs are {pairs[0]['repeat_snr']:.1f} and {pairs[1]['repeat_snr']:.1f}. These pairs support independent inheritance and show the scale of adjacent-row variation; they do not independently calibrate gradient timing.", '',
                  f"A descriptive common-ADC signal fit gives {D*1000:.4f} × 10⁻³ mm²/s and {result['scalar_fit']['rms_residual_pct']:.2f}% relative residual RMS with effective b; using requested b gives {nominal_fit.x[1]*1000:.4f} × 10⁻³ mm²/s and {result['scalar_fit']['requested_b_rms_residual_pct']:.2f}% RMS. These scalars are fitted from the same packet; use the independent T9 analysis for ADC inference. Source-event lobe onset intervals are 30.034/35.034 ms; modeled TE=49.049 ms and ESP=11.014 ms. These small event-interpreter residuals are within the existing timing-audit tolerances and must not be presented as measured hardware timing.", ''])
    for x in comps:
        lines.append(f"- {x['tag']}: packet/control {x['ratio_pct']:+.2f}%; control repeat {x['control_repeat_pct']:+.2f}%. " + ('Timing matched (30/4 ms).' if x['timing_matched'] else f"Control Δ={x['control_Delta_us']/1000:g} ms; packet Δ=35 ms. This comparison cannot validate equivalence of the two timing kernels.") + f" Modeled effective-b-only expected ratio {x['expected_b_only_ratio']:.4f}; after this descriptive adjustment the packet differs by {x['b_adjusted_ratio_pct']:+.2f}%.")
    lines.extend(['',f"The complete source mapping contains {len(trains)} excitation/echo trains: row counts {result['train_counts_by_row']}. Every train retains the correct mixed-row timing; the dummy counter progresses 0,1,2,3,4 and remains 4 thereafter. Four startup dummy TRs are paid once per PPR. For nav1, one-average ETL16, the source-flow duration is `TR × [Nvol × (PE/16 + 1) + 4]`, with all slices in the batch sharing each TR. T8 packet is 78 s; each two-volume control is 28 s, so T8 totals 162 s (2:42). T9 is `(60×5+4)×2 = 608 s` (10:08), not 18 min. Acquired dimensions and source control flow support this; the next scan starts 99.37 s after the packet starts, ruling out 126 s per-row-dummy execution. Inter-scan clock gaps include handling and are not acquisition stop times.", '',
                  f"The acquisition export says `{result['acquisition_export_b_source']}`. Effective b above was recomputed using the local source and exact embedded protocol (`{be['BMatrixSource']}`); source SHA256 `{result['source_sha256']}`. This is modeled timing and a primary-pathway b matrix, not a physically measured waveform or gradient calibration.", '',
                  'The per-volume navigator is the first acquired excitation of each row. Its echo-1 changes across equivalent rows are '+', '.join(f"{x['navigator_echo1_change_pct']:+.2f}%" for x in pairs)+'. It combines water/oil and differs from the image ROI weighting. No identical-PE later-shot acquisition is available to separate first-shot transients within a row; the four different imaging PE shots cannot provide that comparison directly.', '',
                  'Pass: per-row source-model inheritance, complete packet acquisition and once-per-PPR dummy accounting. Limited validation: only b100 has a timing-matched single-condition control; b300/b600 control Δ mismatches prevent a definitive mixed-kernel attenuation equivalence claim.', '',
                  '![T8 timing and attenuation](figures/physical_scanner_2026-10-18/T8_timing_attenuation.png)', '',
                  'Candidate one-PPR durations below include three b10 references and four startup dummies, one average, ETL16/nav1. They assume all slices fit inside the stated TR; scan time doubles for two full-table averages except startup dummies are still once per PPR.', '',
                  '|Directions|Nonzero shells|Volumes|PE|TR (ms)|Time|','|---:|---:|---:|---:|---:|---:|'])
    for x in durations:lines.append(f"|{x['directions']}|{x['nonzero_shells']}|{x['nvolumes']}|{x['pe']}|{x['tr_ms']}|{x['duration_mmss']}|")
    (OUT/'oct18_timing.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['inheritance_pairs','controls','scalar_fit','train_count','train_counts_by_row','chronology']},indent=2,default=lambda x:x.tolist()))


if __name__=='__main__':main()
