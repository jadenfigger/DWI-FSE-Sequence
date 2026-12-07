"""Publish the converged focused RF comparison, keeping coarse results separate."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/rf_simulations_2026-10-17'
LABELS={'stock_3lobe_1332us':'Stock three-lobe',
    'current_paired_1332us':'Current research pair',
    'vendor_5lobe_2000us':'Vendor five-lobe',
    'slr_tbw2.60000_1332us':'Basic SLR TBW 2.6'}


def main():
    nominal=json.loads((OUT/'nominal_dense.json').read_text())
    neighbors=json.loads((OUT/'neighbor_convergence.json').read_text())
    assert nominal['conditions']['selected_grid_n']>=4096,'Require explicit dense-grid check'
    delta=nominal['convergence']['n2048_to_4096']
    assert not delta['checks_requiring_finer_grid'],'Dense grid has unresolved convergence'
    assert delta['maximum_absolute_change']<1e-5,'Absolute mean-signal convergence unresolved'
    assert delta['maximum_relative_change']<.01,'Relative mean-signal convergence unresolved'
    flat={}
    for group in nominal['cases']:
        for c in [group['stock_baseline'],*group['candidates']]:
            for b in c['by_b1']:
                key=(c['id'],group['etl'],group['t2_s'],b['b1_scale'])
                flat[key]=dict(id=c['id'],etl=group['etl'],t2_s=group['t2_s'],**b)
    summaries=[]
    for cid,label in LABELS.items():
        rs=[r for r in flat.values() if r['id']==cid]
        vals=[1. if cid=='stock_3lobe_1332us' else r['late_ratio_to_stock'] for r in rs]
        summaries.append(dict(id=cid,label=label,cases=len(rs),
            minimum_late_ratio=float(min(vals)),median_late_ratio=float(np.median(vals)),maximum_late_ratio=float(max(vals))))
    (OUT/'dense_summary.json').write_text(json.dumps(dict(scope=nominal['scope'],conditions=nominal['conditions'],
        convergence={k:v for k,v in delta.items() if k!='checks'},summaries=summaries),indent=2)+'\n')
    fig,axes=plt.subplots(2,3,figsize=(12,7),sharex=True,sharey=True)
    style=[('current_paired_1332us','#228833'),('vendor_5lobe_2000us','#4477AA'),('slr_tbw2.60000_1332us','#CC6677')]
    for row,t2 in enumerate((.08,.2)):
        for col,etl in enumerate((8,16,32)):
            ax=axes[row,col]
            for cid,color in style:
                ax.plot([.8,1,1.2],[flat[(cid,etl,t2,b)]['late_ratio_to_stock'] for b in (.8,1,1.2)],
                    marker='o',color=color,label=LABELS[cid])
            ax.axhline(1,color='#777777',ls='--');ax.set_title(f'ETL {etl}, T2 {int(t2*1000)} ms')
            ax.set_xticks([.8,1,1.2]);ax.grid(alpha=.2)
            if col==0:ax.set_ylabel('Late coherent signal / stock')
            if row==1:ax.set_xlabel('B1 scale')
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='lower center',ncol=3,bbox_to_anchor=(.5,.005),fontsize=9)
    fig.suptitle('Focused source-model comparison: 4096-point midpoint slice integration\nB0 = 0; initial phase = 0; phcor0 = 200; stock/short ESP 11 ms, five-lobe ESP 12 ms',fontsize=11)
    fig.tight_layout(rect=(0,.05,1,.94));fig.savefig(OUT/'dense_comparison.png',dpi=170);plt.close(fig)
    lines=['# RF simulations: converged focused results','',
        '**The current research pair remains close to stock; neither the vendor five-lobe nor the tested basic SLR pair is a reliable replacement across the focused conditions.** This is a source-model conclusion, not scanner qualification.','',
        '## Correction to earlier numerical claims','',
        'The broad 3564-case exploratory sweep used an inadequate 65-point through-slice grid. Independent checks showed spatial aliasing of rapidly varying coherence pathways. Some apparent gains/losses changed sign as resolution increased. The same issue means earlier coarse-grid RF train and neighboring-slice estimates need reassessment. Agreement between two pointwise Bloch solvers did not establish accurate spatial averaging. Those coarse results are retained and marked unconverged; they are not ranking evidence.','',
        '## Focused comparison','',
        'Four pairs were recomputed at 1024, 2048 and 4096 equally spaced midpoint samples across the nominal 1-mm slice: stock, the exact frozen current pair, vendor five-lobe 3-kHz/2-ms, and independent-calibrated SLR TBW2.6/1.332-ms. Each has 18 focused conditions: ETL8/16/32, B1=0.8/1/1.2, T2=80/200ms. B0=0, initial excitation phase0 and phcor0=200 are held fixed. RF shapes are quantized; each real-AM role is independently area-calibrated to nominal 90/180 degrees.','',
        'Ratios summarize the coherent complex average over the nominal 1-mm slice, then the mean magnitude of the final three echoes. Each value is compared with stock in the same field/relaxation condition. The vendor five-lobe uses its actual source-valid ESP12; short pulses use ESP11. Therefore ratios include the practical timing cost. Slice profiles also differ, so this is not a comparison at identical effective image-slice width.','',
        '| Pair | Lowest / median / highest late signal relative to stock | Interpretation |','|---|---:|---|']
    interpretations={'stock_3lobe_1332us':'Comparison baseline',
        'current_paired_1332us':'Small mixed changes; preserve optional research status',
        'vendor_5lobe_2000us':'Useful benchmark; strong B1/ETL dependence prevents a general replacement claim',
        'slr_tbw2.60000_1332us':'Tested seed needs joint profile/phase/train redesign'}
    for s in summaries:
        lines.append(f"| {s['label']} | {s['minimum_late_ratio']:.3f} / {s['median_late_ratio']:.3f} / {s['maximum_late_ratio']:.3f} | {interpretations[s['id']]} |")
    lines+=['',f"On refinement from 2048 to 4096 slice points, the maximum tested mean-signal change was {delta['maximum_absolute_change']:.3g} M0, and the maximum relative change was {100*delta['maximum_relative_change']:.3g}%. No tested mean-signal change exceeded either the 1e-5 M0 absolute threshold or the 1% relative threshold.",'',
        'The separate phase-axis quadrature check found about 0.4% changes in absolute late signal between 8 and 64 points for three cases; corresponding ratios were much more stable. This does not demonstrate convergence of every possible field/phase condition. Eleven independent finite-RF EventBloch comparisons agree pointwise with the reduced model to better than 3e-14 in complex signal.','',
        '## Construction and timing findings','',
        '- Vendor five-lobe requires ESP at least 12 ms under this PPL; stock uses 11 ms. After independent calibration, modeled RF energy is about 0.729 times stock and peak RF about 0.846 times stock. These relative waveform quantities do not establish absolute SAR or hardware headroom.',
        '- Stock excitation/refocusing-transfer FWHM is about 1.416/0.828 mm; vendor five-lobe is 1.395/1.045 mm; short TBW 2.6 SLR is 0.882/0.872 mm. These are isolated response widths, not directly interchangeable with effective image-slice thickness.',
        '- The short TBW2.6 seed fits the existing software multiplier range under the inferred calibration. Several higher-TBW seeds exceed that range; they remain hypothetical constructions requiring a different scaling/hardware assessment, not deployable alternatives.','',
        '## Dense neighboring-band checks','',
        'Two selected conditions were recomputed at 2048 and 4096 midpoint samples per neighboring 1-mm band: nominal ETL 32/phcor0=200/B1=1/T2=200 ms and the strongest coarse-screen challenge (ETL 32/phcor0=0/B1=1.2/T2=80 ms; initial phase 0 and B0=0). These are spot checks, not a complete worst-case search. Differences are candidate minus stock depletion at the final ADC; negative means less depletion.','',
        '| Pair | Nominal extra depletion, worst of two bands (percentage points) | Challenge extra depletion, worst of two bands (percentage points) |','|---|---:|---:|']
    nr=[r for r in neighbors['high_resolution_midpoint_rows'] if r['points_per_band']==4096]
    nominal_neighbor=next(r for r in nr if r['condition']['name'].startswith('nominal'))
    challenge_neighbor=next(r for r in nr if r['condition']['name'].startswith('worst'))
    for cid in ('current_paired_1332us','vendor_5lobe_2000us','slr_tbw2.60000_1332us','slr_tbw3.55000_1332us'):
        def extra(row):
            v=row['results'][cid]
            return 100*max(v['extra_loss_minus_vs_stock'],v['extra_loss_plus_vs_stock'])
        lines.append(f"| {LABELS.get(cid,'Higher-TBW3.55 SLR seed')} | {extra(nominal_neighbor):+.4f} | {extra(challenge_neighbor):+.4f} |")
    lines += ['',f"The maximum 2048-to-4096 change in mean Mz or excess depletion is {neighbors['convergence_summary']['maximum_2048_to_4096_midpoint_change_in_any_mean_mz_or_extra_loss']:.3g}. Vendor comparisons include its longer ESP 12 schedule. This remains an isolated-neighbor proxy, not full multislice cross-talk.",'',
        '## Updated development priorities','',
        '1. Use spatially converged full-train objectives and validate RF phase preparation. Coarse-grid optimization can fit aliases rather than the desired integrated echo.',
        '2. Jointly optimize role-specific excitation/refocusing bandwidth, slice gradient, amplitude and phase response; use SLR as a starting point rather than treating an isolated SLR design as the answer.',
        '3. Retain the vendor five-lobe as a benchmark, with calibration and actual timing accounted for. Its improved isolated profile does not guarantee robust coherent train signal.',
        '4. Investigate DIVERSE-SLR after RF/gradient timing and physical limits are established. This family was not simulated here; its priority remains literature-based.',
        '5. Keep variable-angle/echo-specific, complex robust-control, adiabatic and composite options conditional on the remaining failure mode and calibrated hardware constraints. No numerical ranking among those untested families is claimed.','',
        '## Scope and files','',
        'The model retains source-mapped phase-encode gradients, finite RF, T1/T2 and an assumed 60-us gradient latency. It starts the first imaging train at equilibrium and does not propagate prior navigator, full slice stack or repeated TR history. It includes no measured field maps, RF-chain response, stochastic diffusion, motion or scanner SAR measurement. At this centered geometry the phcor0 references change the first refocuser; subsequent refocusing phases are constant. This is not a new implementation of a literature quadratic nCPMG phase cycle.','',
        'Quantitative neighboring-slice conclusions require the separate dense neighbor checks and remain isolated-band proxies, not physical cross-talk measurements. The broad crossed B0/initial-phase grid has not been rerun fully at dense resolution. The current stock fallback and v1.84 source package were left unchanged.','',
        'Data: [focused nominal results](nominal_dense.json), [dense summary](dense_summary.json), [selected-case slice convergence](slice_convergence.json), [neighbor convergence](neighbor_convergence.json), [vendor timing](vendor_timing.json), [isolated profiles](profiles.json), and [unconverged exploratory archive](README.md).','']
    (OUT/'RESULTS.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(summaries,indent=2))


if __name__=='__main__':main()
