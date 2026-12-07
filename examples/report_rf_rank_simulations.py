"""Summarize the research RF screen without changing scanner assets."""
from pathlib import Path
import json
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/rf_simulations_2026-10-17'
KEYS=('etl','phcor','initial_phase_deg','b1','b0_hz','t2_s')


def main():
    trains=json.loads((OUT/'trains.json').read_text())
    controls=json.loads((OUT/'controls.json').read_text())
    bank=json.loads((OUT/'candidates.json').read_text())
    control={tuple(r[k] for k in KEYS):r for r in controls['matched_stock_control_rows']}
    baseline={tuple(r[k] for k in KEYS):r for r in trains['cases'] if r['id']=='stock_3lobe_1332us'}
    summaries=[]
    for c in bank['candidates']:
        rows=[r for r in trains['cases'] if r['id']==c['id']]
        matched=[]
        for r in rows:
            ref=control[tuple(r[k] for k in KEYS)] if c['duration_us']==2000 else baseline[tuple(r[k] for k in KEYS)]
            matched.append(r['late_mean']/ref['late_mean'])
        original=[r['late_mean_over_stock'] for r in rows]
        floorrows=[r for r in rows if baseline[tuple(r[k] for k in KEYS)]['late_mean']>=.01]
        original_floor=[r['late_mean_over_stock'] for r in floorrows]
        ex=c['profile_details']['excitation']['profiles_by_b1']['1.0']
        rf=c['profile_details']['refocusing']['profiles_by_b1']['1.0']
        worst=min(rows,key=lambda r:r['late_mean_over_stock'])
        nc=[r for r in rows if r['phcor']==200]
        summaries.append(dict(id=c['id'],duration_us=c['duration_us'],
            estimated_mul90=c['estimated_mul90'],estimated_mul180=c['estimated_mul180'],
            within_source_multiplier_bound=bool(c['ex_within_multiplier_bound'] and c['ref_within_multiplier_bound']),
            ref_peakB1_relative_stock=c['ref_peakB1_relative_stock'],ref_energy_relative_stock=c['ref_energy_relative_stock'],
            excitation_fwhm_mm=ex['central_fwhm_mm_at_2130_hz_per_mm'],refocus_transfer_fwhm_mm=rf['central_fwhm_mm_at_2130_hz_per_mm'],
            case_count=len(rows),late_ratio_min=float(min(original)),late_ratio_median=float(np.median(original)),late_ratio_max=float(max(original)),
            floor_case_count=len(floorrows),late_ratio_min_stock_late_above_001=float(min(original_floor)),
            matched_esp_late_ratio_min=float(min(matched)),matched_esp_late_ratio_median=float(np.median(matched)),matched_esp_late_ratio_max=float(max(matched)),
            ncpmg_late_ratio_min=float(min(r['late_mean_over_stock'] for r in nc)),
            ncpmg_late_ratio_median=float(np.median([r['late_mean_over_stock'] for r in nc])),
            max_extra_neighbor_loss=float(max(r['max_extra_neighbor_loss'] for r in rows)),
            worst_case={k:worst[k] for k in (*KEYS,'late_mean','late_mean_over_stock')},
            max_abs_late_signal_loss=float(max(baseline[tuple(r[k] for k in KEYS)]['late_mean']-r['late_mean'] for r in rows))))
    convergence=[]
    for cid in sorted({r['id'] for r in controls['convergence']}):
        rs=[r for r in controls['convergence'] if r['id']==cid]
        values={r['phase_voxel_points']:r['final_three_mean'] for r in rs}
        convergence.append(dict(id=cid,late_mean_by_y_points=values,relative_8_to_64=values[8]/values[64]-1))
    result=dict(validation_status='NOT CONVERGED: 65-point slice and 17-point neighbor quadrature alias rapidly varying coherence pathways. Exploratory values cannot establish ranking.',scope=trains['scope'],total_cases=len(trains['cases']),summaries=summaries,
        convergence=convergence,parity=trains['parity'],
        interpretation='Ratios use stock ESP11 for protocol effect; matched-ESP ratios separately use stock ESP12 for 2-ms pulses. Neither implies equivalent spatial slice profiles or calibrated scanner performance.')
    (OUT/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    selected=[('current_paired_1332us','Current pair (ESP 11 ms)','#228833'),
        ('vendor_5lobe_2000us','Vendor five-lobe (ESP 12 ms)','#4477AA'),
        ('slr_tbw2.60000_1332us','SLR TBW 2.6 (ESP 11 ms)','#CC6677')]
    fig,axes=plt.subplots(1,2,figsize=(12,5),sharey=True)
    for ax,phcor,title in zip(axes,(0,200),('phcor0 = 0 reference','phcor0 = 200 reference')):
        for j,(cid,label,color) in enumerate(selected):
            for i,etl in enumerate((8,16,32)):
                rs=[r for r in trains['cases'] if r['id']==cid and r['etl']==etl and r['phcor']==phcor]
                values=[r['late_mean_over_stock'] for r in rs]
                x=i+(j-1)*.18
                ax.plot([x,x],[min(values),max(values)],color=color,lw=2)
                ax.scatter([x],[np.median(values)],color=color,s=35,label=label if i==0 else None,zorder=3)
        ax.axhline(1,color='#777777',ls='--');ax.set_xticks(range(3),['ETL 8','ETL 16','ETL 32'])
        ax.set_yscale('log');ax.set_yticks([.25,.5,1,2,4,8],['0.25','0.5','1','2','4','8'])
        ax.set_title(title);ax.grid(axis='y',alpha=.25)
    axes[0].set_ylabel('Final-three-echo coherent signal / stock ESP 11 ms')
    axes[1].legend(fontsize=8,loc='best')
    fig.suptitle('UNCONVERGED exploratory grid — do not use these ranges to rank pulses\n65 slice points alias spatially oscillating echoes; dense checks are separate',fontsize=11,color='#AA3333')
    fig.tight_layout();fig.savefig(OUT/'comparison.png',dpi=170);plt.close(fig)
    lines=['# RF simulation screening — 17 October 2026','',
        '**UNCONVERGED EXPLORATORY RESULTS. The 65-point slice and 17-point neighbor grids alias rapidly varying coherence pathways. The table and ranges below must not be used as performance rankings. See the separate dense/convergence results for credible comparisons.**','',
        'Research comparison only. Scanner PPL/PPR/RF assets and the frozen v1.84 package were not changed.','',
        f"The screen contains {len(trains['cases'])} candidate/condition cases (11 pairs × 324), plus 324 stock ESP-12 controls, 12 phase-grid convergence runs, 11 independent EventBloch parity cases, and 18 vendor timing mappings.",'',
        '## Findings','',
        'Coarse-grid numerical rankings were withdrawn after independent convergence checks changed several apparent gains and losses. Agreement with another Bloch integrator verifies the pointwise equations, not spatial integration. Neither solver can compensate for an undersampled slice grid.','',
        'Timing and waveform-energy findings are independent of this integration issue: vendor five-lobe requires ESP12 rather than ESP11, and its independently calibrated modeled RF energy is 0.729 times stock. Actual peak-B1/power headroom remains unmeasured.','',
        'Basic SLR parameter choices still require a joint geometry/amplitude search: several select a thinner slice at the unchanged gradient, and some exceed the present source multiplier bound. These construction facts do not establish their coherent train performance.','',
        'Development priority is convergence-verified coherent train modeling, followed by joint pulse/profile/gradient/amplitude optimization. The coarse screen does not establish DIVERSE, adiabatic, composite or variable-angle performance.','',
        'Each quantized real-AM pulse role is independently area-calibrated to 90/180 degrees in the model. Physical RF headroom is unmeasured. Source multipliers are a software feasibility screen. Actual stock 11-ms and 2-ms-pulse 12-ms schedules are used; the latter need the longer echo spacing to pass the PPL guard.','',
        '| Pair | Ref peak / stock | Ref energy / stock | Excitation / refocusing FWHM (mm) | Late signal: minimum / median / maximum vs stock ESP11 | Maximum extra neighbor depletion | Source amplitude bound |',
        '|---|---:|---:|---:|---:|---:|---|']
    for s in summaries:
        lines.append(f"| {s['id']} | {s['ref_peakB1_relative_stock']:.3f} | {s['ref_energy_relative_stock']:.3f} | {s['excitation_fwhm_mm']:.3f} / {s['refocus_transfer_fwhm_mm']:.3f} | {s['late_ratio_min']:.3f} / {s['late_ratio_median']:.3f} / {s['late_ratio_max']:.3f} | {100*s['max_extra_neighbor_loss']:.3f} percentage points | {'within' if s['within_source_multiplier_bound'] else 'exceeds'} |")
    lines+=['','## Timing-matched controls','',
        'For 2-ms pulses, ratios below compare against the stock 1.332-ms pulse at ESP12, separating much of the timing cost from pulse-shape effects. Full timing is still waveform-dependent; these are matched ESP controls, not identical event schedules.','',
        '| Pair | Late signal minimum / median / maximum vs stock at ESP12 |','|---|---:|']
    for s in summaries:
        if s['duration_us']==2000:
            lines.append(f"| {s['id']} | {s['matched_esp_late_ratio_min']:.3f} / {s['matched_esp_late_ratio_median']:.3f} / {s['matched_esp_late_ratio_max']:.3f} |")
    lines+=['','## Numerical checks and limits','',
        f"The largest complex-signal disagreement between the reduced model and independent EventBloch was {max(p['max_complex_error'] for p in trains['parity']):.3g}; the largest final-Mz disagreement was {max(p['max_final_mz_error'] for p in trains['parity']):.3g}. Each family was checked at ETL32, non-CPMG reference, initial phase45, T2=80ms, and central/neighbor positions.",'',
        'Phase-grid convergence is reported for the stock, vendor five-lobe and short TBW2.6 SLR at a challenging ETL32 condition. Eight-point and 64-point absolute signals differ slightly; compare candidate/stock ratios as well. This does not establish spatial-grid convergence for every condition.','',
        'This is the first centered imaging train from equilibrium, with a modeled 60-us gradient latency, generic T1=3s, CHESS off and the empirical slice phase correction off. The two source reference settings are phcor0=0/200; at this centered geometry their mapped train phases are constant after the first refocuser (270 degrees), with first refocuser 270/225 degrees respectively. These are the existing protocol reference settings, not a newly implemented literature quadratic nCPMG cycle. Initial excitation-phase sweeps intentionally stress dependence on transverse phase. It does not propagate the preceding navigator, repeated slice stack/TR history, measured B1/B0 maps, RF chain response, stochastic diffusion or motion. Neighbor depletion is an isolated-band proxy at the last ADC, not measured cross-talk. Source-mapped gradients are retained, but no diffusion attenuation or quantitative ADC-bias claim is made.','',
        'The nominal 1-mm central signal metric must be read alongside profile widths: a wider profile can collect more tissue, and a narrower profile can lose signal by selecting less tissue. FWHM excitation and refocusing-transfer widths measure different responses and do not by themselves define the image slice.','',
        'DIVERSE, complex/adiabatic/composite waveforms and variable-angle trains were not simulated here. The numerical ranking applies only to the explicit constant-gradient real-AM bank; literature-based rankings for the other families remain conditional.','',
        '## Reproduction','',
        'Run `simulate_rf_rank_profiles.py`, `audit_rf_rank_vendor_timing.py`, `simulate_rf_rank_trains.py`, `simulate_rf_rank_controls.py`, then `report_rf_rank_simulations.py` from `examples/`. Outputs and input hashes are recorded in the adjacent JSON files.','']
    (OUT/'README.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
