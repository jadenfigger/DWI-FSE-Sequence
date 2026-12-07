"""Read-only T2/T3 RF screen and T13 drift analysis; run from any directory.

Outputs JSON, per-volume CSV, markdown fragment, and PNG figures. Shared loader
provides fixed physical masks and navigator-off, unscaled complex FFT images.
"""
from pathlib import Path
import csv
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import oct18_common as c

OUT = Path(__file__).resolve().parent
FIG = c.FIG
RF_TAGS = [t for t in c.TAGS if c.SCANS[t]['group'] in ('T2', 'T3', 'T13') and 'ADC' not in t]


def serialize(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, np.generic):
        return o.item()
    raise TypeError(type(o).__name__)


def block_ratio(a, b, mask, seed=184, n=3000, block=8):
    """Paired spatial-block bootstrap of ratio of ROI means, 8x8 pixels.

    Conditional spatial sampling interval, NOT independent scan/session CI.
    Blocks are resampled together in both images and every repeat.
    """
    a, b = np.asarray(a), np.asarray(b)
    if a.ndim == 3:
        a, b = a.mean(0), b.mean(0)
    cells = []
    for y in range(0, mask.shape[0], block):
        for x in range(0, mask.shape[1], block):
            m = mask[y:y+block, x:x+block]
            if m.sum() >= 8:
                cells.append((a[y:y+block, x:x+block][m].sum(), b[y:y+block, x:x+block][m].sum(), m.sum()))
    cells = np.array(cells)
    rng = np.random.default_rng(seed)
    sel = rng.integers(0, len(cells), (n, len(cells)))
    sums = cells[sel].sum(1)
    ratios = sums[:, 0] / sums[:, 1]
    return dict(ratio=float(a[mask].mean() / b[mask].mean()), conditional_spatial_ci95=np.percentile(ratios, [2.5, 97.5]).tolist(), block_pixels=block, blocks=len(cells), bootstrap=n)


def summary(tag):
    p, im = c.protocol(tag), c.images(tag)[:, 0]
    ms = c.masks(tag)
    sig = c.repeat_noise(im[0], im[1], ms.water)
    rows = []
    for v in range(len(im)):
        m = c.scan_metrics(tag, v)
        phase = c.echo_phase_fit(tag, v)
        env = c.echo_envelope(tag, v)
        m.update(rf=p['rf_source'], etl=p['etl'], minutes=c.SCANS[tag]['minutes_from_first'],
                 snr_difference=m['water']/sig, snr_mask=m['water']/m['sigma_mask'],
                 phase_ramp=phase['s'], phase_alternation=phase['h'], phase_rms=phase['rms'],
                 phase_pass=bool(abs(phase['s']) <= 5 and abs(phase['h']) <= 5),
                 echo_last_first=float(env[-1]/env[0]), envelope=env,
                 phase=phase)
        rows.append(m)
    return dict(tag=tag, protocol=p, rows=rows,
                water_mean=float(np.mean([r['water'] for r in rows])),
                repeat_change_pct=float(100*(rows[1]['water']/rows[0]['water']-1)),
                repeat_sigma_water=sig,
                snr_difference_mean=float(np.mean([r['snr_difference'] for r in rows])),
                snr_corners_mean=float(np.mean([r['snr_water'] for r in rows])),
                snr_mask_mean=float(np.mean([r['snr_mask'] for r in rows])),
                ghost_corrected_mean=float(np.mean([r['ghost_corr'] for r in rows])),
                mask_counts=ms.counts())


def compare(a, b, sa, sb):
    ia, ib = c.images(a)[:, 0], c.images(b)[:, 0]
    ms = c.masks(a)
    ea = np.array([r['envelope'] for r in sa['rows']])
    eb = np.array([r['envelope'] for r in sb['rows']])
    er = ea/eb
    return dict(numerator=a, denominator=b, water_ratio=block_ratio(ia, ib, ms.water),
                water_repeat_ratios=[x['water']/y['water'] for x,y in zip(sa['rows'],sb['rows'])],
                snr_difference_ratio=sa['snr_difference_mean']/sb['snr_difference_mean'],
                snr_corners_ratios=[x['snr_water']/y['snr_water'] for x,y in zip(sa['rows'],sb['rows'])],
                snr_mask_ratios=[x['snr_mask']/y['snr_mask'] for x,y in zip(sa['rows'],sb['rows'])],
                echo_ratios=er, echo_ratio_range=[float(er.min()),float(er.max())],
                echo_loss_over_5pct=bool(np.any(er<0.95)),
                ghost_corrected_difference_pp=100*(sa['ghost_corrected_mean']-sb['ghost_corrected_mean']),
                elapsed_minutes=(c.protocol(a)['start_ticks']-c.protocol(b)['start_ticks'])/6e8)


def main():
    FIG.mkdir(parents=True,exist_ok=True)
    s = {t: summary(t) for t in RF_TAGS}
    comparisons = {}
    for etl in (8,16):
        a,b=f'test03_pair_E{etl}',f'test02_stock_E{etl}'
        comparisons[f'newrf_stock_E{etl}']=compare(a,b,s[a],s[b])
    for rf in ('stock','newrf'):
        a=f'test13_selected_reference_{rf}'
        b='test02_stock_E16' if rf=='stock' else 'test03_pair_E16'
        comparisons[f'{rf}_closing_opening']=compare(a,b,s[a],s[b])

    fig,axs=plt.subplots(2,2,figsize=(11,8),layout='constrained')
    for j,etl in enumerate((8,16)):
        for rf,tag,color in [('stock',f'test02_stock_E{etl}','#246393'),('paired',f'test03_pair_E{etl}','#ce6a23')]:
            ee=np.array([r['envelope'] for r in s[tag]['rows']])
            xx=np.arange(1,etl+1)
            for e in ee: axs[0,j].plot(xx,e,color=color,alpha=.3,lw=1)
            axs[0,j].plot(xx,ee.mean(0),'o-',color=color,label=rf,lw=1.5,ms=3)
        rr=np.array(comparisons[f'newrf_stock_E{etl}']['echo_ratios'])
        for i,r in enumerate(rr): axs[1,j].plot(xx,100*(r-1),'o-',label=f'repeat {i+1}',ms=3)
        axs[0,j].set(title=f'ETL {etl}: absolute navigator envelope',ylabel='Raw line L2 amplitude',xlabel='Echo')
        axs[1,j].set(title='Paired / stock per echo',ylabel='Difference (%)',xlabel='Echo')
        axs[1,j].axhline(-5,color='r',ls='--',label='5% loss limit')
        axs[1,j].axhline(5,color='gray',ls='--')
        for ax in axs[:,j]: ax.grid(alpha=.2); ax.legend(fontsize=8)
    fig.savefig(FIG/'rf_echo_envelopes.png',dpi=180);plt.close(fig)

    fig,axs=plt.subplots(2,3,figsize=(11,7),layout='constrained')
    image_tags=['test02_stock_E8','test02_stock_E16','test13_selected_reference_stock',
                'test03_pair_E8','test03_pair_E16','test13_selected_reference_newrf']
    for ax,t in zip(axs.flat,image_tags):
        im=c.images(t).mean(0)[0]
        artist=ax.imshow(im,cmap='gray',vmin=0,vmax=1.45)
        ax.set_title(t.replace('test','').replace('selected_reference','closing').replace('_',' '),fontsize=9)
        ax.set_axis_off()
    fig.colorbar(artist,ax=axs,label='Unscaled FFT magnitude',shrink=.8)
    fig.savefig(FIG/'rf_opening_closing_images.png',dpi=180);plt.close(fig)

    result=dict(methods=dict(reconstruction='complex FFT; navigator and shot-navigator corrections off; no intensity normalization',
        masks='Fixed central CHESS-off geometry; eroded annulus excludes walls and displaced oil footprint',
        primary_snr='Mean water / (SD of aligned water repeat difference / sqrt(2))',
        alternative_snr='Corner Rayleigh sqrt(mean(magnitude^2)/2), plus fixed-corner-mask estimator',
        uncertainty='8x8 paired spatial-block bootstrap CI is conditional on these scans, excludes session/calibration/time confounding; two repeats cannot establish population confidence',
        envelope='L2 raw volume-navigator line amplitude, all retained imaging echoes; conservative all-echo loss gate',
        phase='Inner product against echo 1, ramp and odd/even coefficient fit'),scans=s,comparisons=comparisons)
    (OUT/'oct18_rf_drift.json').write_text(json.dumps(result,indent=2,default=serialize))
    flat=[]
    for x in s.values():
        flat.extend([{k:v for k,v in r.items() if k not in ('phase','envelope')} for r in x['rows']])
    with (OUT/'oct18_rf_drift.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)

    lines=['## Tests 2/3: RF screen', '',
      'Purpose: determine whether the paired excitation/refocusing RF produces a repeatable >5% useful signal/SNR gain at ETL8 and ETL16 without losing useful echoes or increasing ghosts/phase modulation. Both RF routes used TE43/ESP11/TR2000, 1-mm centered slice, PE128, b10 +x, nav1, CHESS off, RX30/TX−196 and identical rfcal594/p180_scale200. Independent physical RF calibration records are unavailable, so this is a comparison at the acquired settings.', '',
      '| RF / ETL | Water repeats | Repeat change | SNR difference | SNR corner Rayleigh (repeat 1 / 2) | Corrected ghosts (repeat 1 / 2) |',
      '|---|---:|---:|---:|---:|---:|']
    for t in RF_TAGS[:4]:
        q=s[t];r=q['rows']
        lines.append(f"| {q['protocol']['rf_source']} / {q['protocol']['etl']} | {r[0]['water']:.4f} / {r[1]['water']:.4f} | {q['repeat_change_pct']:+.2f}% | {q['snr_difference_mean']:.1f} | {r[0]['snr_water']:.1f} / {r[1]['snr_water']:.1f} | {100*r[0]['ghost_corr']:.2f}% / {100*r[1]['ghost_corr']:.2f}% |")
    lines+=['','Paired/stock results:', '', '| ETL | Mean water change | Water change per repeat | Spatial block 95% interval | Difference-SNR change | Raw echo amplitude ratio range |', '|---|---:|---:|---:|---:|---:|']
    for etl in (8,16):
        q=comparisons[f'newrf_stock_E{etl}'];ci=q['water_ratio']['conditional_spatial_ci95'];er=q['echo_ratio_range'];wr=q['water_repeat_ratios']
        lines.append(f"| {etl} | {100*(q['water_ratio']['ratio']-1):+.2f}% | {100*(wr[0]-1):+.2f}% / {100*(wr[1]-1):+.2f}% | {100*(ci[0]-1):+.2f}% to {100*(ci[1]-1):+.2f}% | {100*(q['snr_difference_ratio']-1):+.1f}% | {er[0]:.4f}–{er[1]:.4f} |")
    lines+=['', '**Decision: paired RF does not pass the >5% win rule; retain stock.** Water gains are small and repeatable in sign, but below the predefined threshold at both ETLs. Difference-SNR and corner-SNR do not establish a consistent improvement; corner estimates fluctuate with structured background, so they cannot substitute for the useful-signal result. Paired ETL16 corrected ghosts are higher in both repeats. No retained navigator echo loses >5% absolute amplitude. Centered phase coefficients meet the 5-degree limits, but ~4–6-degree fit residuals mean a two-parameter phase model is not exact. The result provides no evidence for a paired RF advantage in cross-talk or in-vivo B1 behavior.', '',
      '![RF echo envelopes](../figures/physical_scanner_2026-10-18/rf_echo_envelopes.png)', '',
      '## Test 13: same-RF opening/closing drift', '',
      'Purpose: separate within-session change from the RF comparison by comparing each closing E16 reference only with its own E16 opening RF reference. Settings, gain, matrix, centered geometry and b10 direction match.', '',
      '| RF | Elapsed opening to closing | Opening / closing water mean | Drift | Repeat-specific drift | Conditional spatial 95% interval | Plan >5% flag |',
      '|---|---:|---:|---:|---:|---:|---|']
    for rf in ('stock','newrf'):
        q=comparisons[f'{rf}_closing_opening'];ci=q['water_ratio']['conditional_spatial_ci95'];wr=q['water_repeat_ratios'];a=s[q['numerator']];b=s[q['denominator']]
        lines.append(f"| {rf} | {q['elapsed_minutes']:.2f} min | {b['water_mean']:.4f} / {a['water_mean']:.4f} | {100*(q['water_ratio']['ratio']-1):+.2f}% | {100*(wr[0]-1):+.2f}% / {100*(wr[1]-1):+.2f}% | {100*(ci[0]-1):+.2f}% to {100*(ci[1]-1):+.2f}% | {'flag' if q['water_ratio']['ratio']>1.05 else 'below threshold'} |")
    lines+=['', 'Stock remains below the 5% signal-drift flag; newrf is at the decision boundary and the mean exceeds 5%. The two repeat-specific ratios and conditional interval must be retained: a boundary crossing is a comparability flag, not proof of instrument failure. Opening/closing scans share no measured temperature, centre-frequency or linewidth record, so warming, spectral/field changes and RF stability cannot be distinguished. The same gain settings rule out a documented gain adjustment, not all scanner drift. Closing stock/newrf differences also combine RF with acquisition time and cannot be called drift.', '',
      '![Matched opening and closing magnitude images](../figures/physical_scanner_2026-10-18/rf_opening_closing_images.png)', '',
      'ADC closing comparison is handled with the T9 directional analysis: compare stock closing with stock T9 using matching geometry and direction rows. No opening newrf ADC exists; newrf closing versus stock T9 confounds RF source with time and is not an ADC drift test.', '',
      'Uncertainty and SNR caveats: water mask has '+str(c.masks(RF_TAGS[0]).counts()['water'])+' pixels. Spatial intervals resample 8×8 blocks, jointly across both images and repeats, with 3000 deterministic samples; they express conditional spatial uncertainty and omit calibration/session variability. Difference noise includes any repeat-dependent structure. Rayleigh estimates assume background noise but observed ghosts contaminate some regions; corner and mask estimates are retained in JSON/CSV for sensitivity checks. The useful-signal threshold and same-direction repeats dominate the RF decision. Raw data and existing reconstructions were untouched.']
    (OUT/'oct18_rf_drift.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(comparisons,default=serialize,indent=1))


if __name__=='__main__':
    main()
