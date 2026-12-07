"""Read-only T5 / T11 / T12 analysis. Run from repository root with Python.

Uses fixed conservative water/oil geometry and navigator-correction-off images
from oct18_common. Two T5 b10 volumes are repeats; stress volumes are b10,b1000
and must never be treated as repeats. Raw and frozen sequence files are untouched.
"""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import oct18_common as c

OUT = Path(__file__).parent
FIG = c.FIG
STACKS = ['test5_stack_outer28_stock', 'test5_stack_inner12_stock', 'test5_stack_inner10_stock']
STRESS = ['test11_control_stock', 'test11_ETL32_stock', 'test11_TE60_stock',
          'test11_TR1000_stock', 'test11_thin08_gap02_stock',
          'test11_narrowgap02_at1mm_stock', 'test12_combined_thin08_zero_gap_c-08_stock']
LABELS = ['Control', 'ETL32', 'TE60', 'TR1000', 'Thin 0.8 / wide', '1.0 / gap 0.2', 'Combined']


def serial(o):
    if isinstance(o, np.ndarray): return o.tolist()
    if isinstance(o, np.generic): return o.item()
    raise TypeError(type(o).__name__)


def phase(tag, volume, sl, n=16):
    f = c.echo_phase_fit(tag, volume, sl, n_echoes=n)
    # Show the small-ramp alias; report ambiguity instead of treating +/-180 as a distinct failure.
    if abs(f['alias_s']) < abs(f['s']):
        f['s'], f['h'] = f['alias_s'], f['alias_h']
    return dict(phase_s=f['s'], phase_h=f['h'], phase_rms=f['rms'], phase_n=f['L'],
                phase_pass=abs(f['s']) <= 5 and abs(f['h']) <= 5)


def repeat(tag, sl=0):
    imgs = c.images(tag)[:, sl]
    wm = c.water_mask(tag, sl)
    vals = np.asarray([c.roi_mean(im, wm) for im in imgs])
    nav = np.asarray([c.echo_envelope(tag, v, sl)[0] for v in range(len(imgs))])
    sigma = c.repeat_noise(imgs[0], imgs[1], wm)
    fits = [phase(tag, v, sl) for v in range(2)]
    return dict(tag=tag, slice=sl, z=c.protocol(tag)['slice_offsets_mm'][sl],
                water=vals.mean(), water_repeats=vals, nav_echo1=nav.mean(), nav_repeats=nav,
                mean_repeat_change_pct=100 * (vals[1]/vals[0]-1),
                repeat_sigma_water=sigma, repeat_snr=vals.mean()/sigma,
                water_mean_se_noise=sigma / np.sqrt(wm.sum()),
                phase_h_mean=np.mean([f['phase_h'] for f in fits]),
                phase_s_mean=np.mean([f['phase_s'] for f in fits]),
                phase_rms_max=max(f['phase_rms'] for f in fits),
                ghost_corr_mean=np.mean([c.scan_metrics(tag, v, sl)['ghost_corr'] for v in range(2)]))


def csvwrite(name, rows):
    keys = sorted(set().union(*(r.keys() for r in rows)))
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    reps, ratios, drifts, stresses, completeness = [], [], [], [], []
    repcache = {}
    def rep(t, s=0):
        if (t,s) not in repcache:
            repcache[t,s] = repeat(t,s); reps.append(repcache[t,s])
        return repcache[t,s]
    for t in STACKS:
        p = c.protocol(t)
        for sl, z in enumerate(p['slice_offsets_mm']):
            a = rep(t, sl)
            # Narrow-stack outer positions do not have matching isolated reference at +/-1.0.
            if t != STACKS[0] and z != 0: continue
            zstr = f'{z:+g}'
            early = f'test4_phase_{zstr}mm_ph1_stock'
            late = f'test5_single_{zstr}mm_stock'
            e, l = rep(early), rep(late)
            ta, te, tl = (c.SCANS[x]['minutes_from_first'] for x in (t,early,late))
            w = (ta-te)/(tl-te)
            baseline = (1-w)*e['water'] + w*l['water']
            r = dict(stack=t, slice=sl, z_mm=z, pitch_mm=p['slice_separation_mm'], gap_mm=p['slice_separation_mm']-p['thickness_mm'],
                     early_single=early, refresh_single=late, water_ratio_early=a['water']/e['water'],
                     water_ratio_refresh=a['water']/l['water'], water_ratio_interpolated=a['water']/baseline,
                     nav_ratio_refresh=a['nav_echo1']/l['nav_echo1'],
                     paired_ratio_0=a['water_repeats'][0]/l['water_repeats'][0],
                     paired_ratio_1=a['water_repeats'][1]/l['water_repeats'][1],
                     all_repeat_ratio_min=float(a['water_repeats'].min()/l['water_repeats'].max()),
                     all_repeat_ratio_max=float(a['water_repeats'].max()/l['water_repeats'].min()),
                     phase_h_stack=a['phase_h_mean'], phase_h_refresh=l['phase_h_mean'],
                     phase_rms_stack=a['phase_rms_max'], phase_rms_refresh=l['phase_rms_max'],
                     ghost_corr_stack=a['ghost_corr_mean'], ghost_corr_refresh=l['ghost_corr_mean'])
            ratios.append(r)
            if t == STACKS[0]:
                drifts.append(dict(z_mm=z, early=early, refresh=late, elapsed_min=tl-te,
                                   water_change_pct=100*(l['water']/e['water']-1),
                                   nav_echo1_change_pct=100*(l['nav_echo1']/e['nav_echo1']-1)))
    for t in STRESS:
        p = c.protocol(t)
        contract = c.view_contract_report(t)
        assert contract['ok'], contract
        raw = c.raw(t)
        assert np.isfinite(raw).all()
        zeros = int(np.count_nonzero(np.linalg.norm(raw,axis=-1)==0))
        complete = dict(contract, volumes=int(raw.shape[0]), slices=int(raw.shape[1]), samples=int(raw.shape[-1]),
                        allzero_raw_lines=zeros, finite=True, expected_shape=[2,3,p['raw_views_expected'],128])
        assert list(raw.shape) == complete['expected_shape'] and zeros == 0
        completeness.append(complete)
        for v,b in enumerate(p['b_per_volume']):
            for s,z in enumerate(p['slice_offsets_mm']):
                m = c.scan_metrics(t,v,s)
                ctrl = c.scan_metrics(STRESS[0],v,s)
                row = dict(m, z_mm=z, nominal_b=b, te_ms=p['te_ms'], tr_ms=p['tr_ms'], etl=p['etl'],
                           thickness_mm=p['thickness_mm'], pitch_mm=p['slice_separation_mm'],
                           gap_mm=p['slice_separation_mm']-p['thickness_mm'],
                           water_ratio_control=m['water']/ctrl['water'],
                           snr_ratio_control=m['snr_water']/ctrl['snr_water'],
                           control_slice_z_mm=c.protocol(STRESS[0])['slice_offsets_mm'][s],
                           same_position_as_control=z==c.protocol(STRESS[0])['slice_offsets_mm'][s])
                row.update(phase(t,v,s,n=16))
                row['echo1'] = c.echo_envelope(t,v,s)[0]
                row['echo16_over_echo1'] = c.echo_envelope(t,v,s)[15]/row['echo1']
                stresses.append(row)
    result = dict(method='Fixed reference-mask water means; centric FFT; navigator correction off. Ratios of repeat means. T5 interpolation is only a drift sensitivity model, not a validated correction.',
                  repeats=reps, crosstalk=ratios, reference_drift=drifts, stress=stresses, completeness=completeness,
                  caveats=['Two repeats do not establish a confidence interval.',
                           'Outer narrow/combined stress slices change physical position relative to control.',
                           'No single 0.8-mm isolated-slice reference or combined-factor control exists.',
                           'T1/T2 and temperature unmeasured; do not assign intrinsic relaxation constants.',
                           'Phase single-ramp/alternation fits have large outer-slice residuals.'])
    (OUT/'oct18_crosstalk_stress.json').write_text(json.dumps(result,indent=2,default=serial),encoding='utf-8')
    csvwrite('oct18_crosstalk_stress.csv', [dict(kind='crosstalk',**r) for r in ratios]+[dict(kind='stress',**r) for r in stresses])
    figures(ratios,stresses)
    report(ratios,drifts,stresses,completeness,reps)
    print(json.dumps(dict(crosstalk=ratios,drift=drifts,central_stress=[r for r in stresses if r['slice']==1],completeness=completeness),default=serial,indent=2))


def figures(ratios,stress):
    centers = [r for r in ratios if r['z_mm']==0]
    fig,ax=plt.subplots(1,2,figsize=(11,4.1))
    for i,r in enumerate(centers):
        ax[0].plot([i,i],[r['all_repeat_ratio_min'],r['all_repeat_ratio_max']],color='black',lw=3)
        ax[0].scatter(i,r['water_ratio_refresh'],c='#087f8c',s=70,zorder=3)
        ax[0].scatter(i,r['water_ratio_early'],marker='x',c='#d9573f',s=60,zorder=3)
    ax[0].axhline(.95,ls='--',c='gray',label='5% loss threshold')
    ax[0].set_xticks(range(3),['2.8 / 1.8','1.2 / 0.2','1.0 / 0.0'])
    ax[0].set(xlabel='Slice pitch / gap (mm), 1-mm slices',ylabel='Central water stack / single',ylim=(.55,1.05),title='T5: center-slice cross-talk')
    ax[0].plot([],[],color='#087f8c',marker='o',ls='',label='T5 refreshed single')
    ax[0].plot([],[],color='#d9573f',marker='x',ls='',label='T4 earlier single')
    ax[0].legend(fontsize=8,loc='lower left')
    off=[r for r in ratios if r['pitch_mm']==2.8]
    x=np.arange(3)
    ax[1].bar(x-.18,[r['water_ratio_refresh'] for r in off],.35,label='Water image ratio')
    ax[1].bar(x+.18,[r['nav_ratio_refresh'] for r in off],.35,label='Whole-slice echo 1 ratio')
    ax[1].axhline(.95,ls='--',c='gray')
    ax[1].set_xticks(x,[f"{r['z_mm']:+g}" for r in off]);ax[1].set(xlabel='Wide-stack slice position (mm)',ylabel='Stack / refreshed single',ylim=(.8,1.1),title='Wide stack: same physical slice')
    ax[1].legend(fontsize=8)
    fig.tight_layout();fig.savefig(FIG/'crosstalk_oct18.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(1,2,figsize=(12,4.2))
    x=np.arange(len(STRESS))
    for v,col in [(0,'#087f8c'),(1,'#db7240')]:
        rows=[next(r for r in stress if r['tag']==t and r['volume']==v and r['slice']==1) for t in STRESS]
        ax[0].plot(x,[r['water_ratio_control'] for r in rows],marker='o',color=col,label=f"b{10 if v==0 else 1000}")
        ax[1].plot(x,[100*r['ghost_corr'] for r in rows],marker='o',color=col,label=f"b{10 if v==0 else 1000} center")
        rows2=[[r for r in stress if r['tag']==t and r['volume']==v and r['slice']!=1] for t in STRESS]
        ax[1].plot(x,[100*max(r['ghost_corr'] for r in rows) for rows in rows2],marker='x',ls=':',color=col,label=f"b{10 if v==0 else 1000} max outer")
    for a in ax: a.set_xticks(x,LABELS,rotation=25,ha='right');a.legend(fontsize=8);a.grid(axis='y',alpha=.2)
    ax[0].set(ylabel='Central water / T11 control',title='T11/T12: factor stresses',ylim=(0,1.15))
    ax[1].set(ylabel='Noise-corrected ghost / water (%)',title='Off-center ghosts penalize ETL32')
    fig.tight_layout();fig.savefig(FIG/'stress_oct18.png',dpi=180);plt.close(fig)
    fig,axes=plt.subplots(7,3,figsize=(8,16))
    for i,t in enumerate(STRESS):
        im=c.images(t)[0]
        for sl in range(3):
            axes[i,sl].imshow(im[sl],cmap='gray',vmin=0,vmax=1.8)
            axes[i,sl].set_title(f"{LABELS[i]}, z={c.protocol(t)['slice_offsets_mm'][sl]:+g}",fontsize=9)
            axes[i,sl].axis('off')
    fig.suptitle('b10 stress images, common magnitude scale; navigator correction off')
    fig.tight_layout();fig.savefig(FIG/'stress_images_oct18.png',dpi=150);plt.close(fig)


def report(ratios,drifts,stress,complete,reps):
    lines=['## T5: slice cross-talk and minimum tested gap','',
           '**Purpose.** Compare each slice with an isolated acquisition at the same physical position, separating saturation from repeat scatter and time drift. All tested T5 scans used stock RF, 1.0-mm slices, ETL16, TE43/TR2000, b10, phase correction enabled and two volumes. Narrow-stack center slices have matching isolated references; their outer slices are not used to infer profile widths.','',
           '| Pitch / gap (mm) | z (mm) | Water stack / refresh | Stack / earlier T4 | Drift-interpolated sensitivity | Echo-1 stack / refresh | All-repeat ratio range |',
           '|---|---:|---:|---:|---:|---:|---:|']
    for r in ratios:
        lines.append(f"| {r['pitch_mm']:.1f} / {r['gap_mm']:.1f} | {r['z_mm']:+g} | {r['water_ratio_refresh']:.4f} | {r['water_ratio_early']:.4f} | {r['water_ratio_interpolated']:.4f} | {r['nav_ratio_refresh']:.4f} | {r['all_repeat_ratio_min']:.4f}–{r['all_repeat_ratio_max']:.4f} |")
    lines += ['', 'Repeat range combines minimum/maximum of the two stack volumes and two refreshed single volumes; it is descriptive, not a confidence interval. Interpolation assumes linear drift between T4 and T5 singles and is shown only as sensitivity. Whole-slice navigator echo 1 includes oil and therefore is not a water-specific ROI measurement.','',
              '| Same-position refresh / earlier reference | Elapsed (min) | Water change | Whole-slice echo-1 change |',
              '|---|---:|---:|---:|']
    for d in drifts:
        lines.append(f"| z={d['z_mm']:+g} mm | {d['elapsed_min']:.1f} | {d['water_change_pct']:+.2f}% | {d['nav_echo1_change_pct']:+.2f}% |")
    centers=[r for r in ratios if r['z_mm']==0]
    lines += ['', '| Same-slice comparison | Stack h / refreshed-single h (degrees) | Stack / single phase RMS (degrees, worst repeat) | Stack / single corrected ghosts |',
              '|---|---:|---:|---:|']
    for r in ratios:
        lines.append(f"| pitch {r['pitch_mm']:.1f}, z={r['z_mm']:+g} | {r['phase_h_stack']:+.1f} / {r['phase_h_refresh']:+.1f} | {r['phase_rms_stack']:.1f} / {r['phase_rms_refresh']:.1f} | {100*r['ghost_corr_stack']:.1f}% / {100*r['ghost_corr_refresh']:.1f}% |")
    lines += ['', 'The first-16-echo navigator phase fit uses the small-ramp alias. Wide outer slices fail the 5-degree alternation criterion, with substantial non-constant residuals in both isolated and stacked acquisitions. The center remains near zero alternation. T5 center mean-signal changes between repeated volumes are 0.13–0.57%; among all corresponding earlier/refreshed singles the largest change is 2.49%. These repeats cannot exclude systematic drift, which is bounded descriptively by the reference table above.']
    lines += ['',f"**Result / decision.** Center-slice water loss is {100*(1-centers[0]['water_ratio_refresh']):.1f}% at the 1.8-mm gap, {100*(1-centers[1]['water_ratio_refresh']):.1f}% at the 0.2-mm gap and {100*(1-centers[2]['water_ratio_refresh']):.1f}% with touching nominal slices. The wide stack passes the planned 5% cross-talk-loss threshold at all three matched positions. The narrow stack losses are far larger than the paired-repeat ranges or observed reference drift. The 0.2-mm loss exceeds the October 16 center water loss of 18.6–20.9% (navigator loss 16–18%); corrected phase and ROI conventions differ, so this is not an RF-profile-width measurement or a controlled temporal change.",
              '', '**Recommendation.** Retain a 1.8-mm nominal gap (2.8-mm pitch for 1-mm slices): it is the smallest tested gap that meets the signal criterion. No gap between 0.2 and 1.8 mm was tested. Cross-talk passing does not certify the off-center phase/ghost behavior; the wide outer slices have substantial ghosts and must also pass T4 image/phase review. These stock-only data cannot compare new-RF excess cross-talk.',
              '', '![T5 cross-talk](../figures/physical_scanner_2026-10-18/crosstalk_oct18.png)', '',
              '## T11/T12: stress limits','',
              '**Purpose.** Change one factor at a time from the three-slice wide control, then combine demanding settings. Every stress PPR contains one b10+x and one b1000+z volume; these are different acquisitions, not repeat measurements. Ratios below use the central physical slice at z=0. Outer narrow/combined slices move relative to control and their signal ratios cannot isolate a single factor.','',
              '| Setting | Center water b10 / control | Center water b1000 / control | Center ghost b10 / b1000 | Max outer ghost b10 / b1000 |',
              '|---|---:|---:|---:|---:|']
    for t,label in zip(STRESS,LABELS):
        a=[next(r for r in stress if r['tag']==t and r['volume']==v and r['slice']==1) for v in (0,1)]
        og=[max(r['ghost_corr'] for r in stress if r['tag']==t and r['volume']==v and r['slice']!=1) for v in (0,1)]
        lines.append(f"| {label} | {a[0]['water_ratio_control']:.3f} | {a[1]['water_ratio_control']:.3f} | {100*a[0]['ghost_corr']:.1f}% / {100*a[1]['ghost_corr']:.1f}% | {100*og[0]:.1f}% / {100*og[1]:.1f}% |")
    def center(t,v=0): return next(r for r in stress if r['tag']==t and r['volume']==v and r['slice']==1)
    te=center(STRESS[2])['water_ratio_control'];tr=center(STRESS[3])['water_ratio_control'];thin=center(STRESS[4])['water_ratio_control']
    # Approximation is empirical and conditional, not an intrinsic material T2.
    appar=-17/np.log(te)
    lines += ['',f"**Raw completeness: PASS.** All seven PPRs have exactly two volumes × three slices × 128 readout samples; each contains all 128 imaging PE lines plus the complete navigator train (144 raw views for ETL16, 160 for ETL32). All raw values are finite, no raw line is identically zero, and no missing-line/early-abort evidence appears. Acquisition completeness is distinct from image-quality qualification.",
              '',f"**TE60: expected-loss behavior; no additional implementation failure demonstrated.** Central low-b retention is {100*te:.1f}% versus TE43. The conditional two-point expression −17/ln(S60/S43) gives {appar:.0f} ms, but this is an apparent sequence-dependent attenuation scale, not a measured intrinsic water T2. Outer ghosts remain substantial, similar to control. No relaxation constant was measured independently.",
              '',f"**TR1000: recovery-limited and poor for the pilot.** Central b10 retention is {100*tr:.1f}%. This is consistent with incomplete longitudinal recovery at shorter TR; unknown T1, stimulated-echo history and single low-b measurements prohibit a unique T1 interpretation. Similar high-b retention supports a broad signal penalty rather than missing PE lines. Retain TR2000 until in-vivo recovery/SNR is measured.",
              '',f"**Thin-only: center signal scales with thickness.** At 0.8 mm and the same 2.8-mm pitch (a 2.0-mm gap), center b10 retention is {100*thin:.1f}%: thickness-normalized retention {thin/.8:.3f}. This agrees closely with the expected 20% voxel-volume penalty. The historical filename says gap02, but this is a wide stack. Outer phases/ghosts remain unsuitable for unconditional approval; thinning increases slice-select frequency offset at fixed physical z.",
              '', '**ETL32: complete acquisition, FAIL as a drop-in wide-stack quality setting.** It reduces central signal modestly but increases maximum outer ghosts to roughly half of water signal. A small global phase-ramp/alternation fit over a long train does not certify it: large first-16-echo fit residuals and image ghosts expose non-constant phase history. Keep ETL16 for the pilot and assess ETL32 only after solving off-center quality. The b10 echo envelope is not an intrinsic T2 measurement.',
              '', '**Narrow 0.2-mm gap: cross-talk penalty confirmed.** Center loss is similar to T5, including at b1000. This is a coverage/SNR tradeoff, not evidence for an implementation abort. It fails a ≤5% cross-talk-loss criterion; use wide spacing or independently acquired passes for coverage.',
              '', '**Combined: complete acquisition, FAIL for routine use.** The actual settings are 0.8-mm slices at centers [−0.8,0,+0.8] (zero nominal gap), ETL32, TE60 and TR1300. This was not a TR1000 test. Center signal falls to the fraction shown above and outer ghosts remain pronounced. The b1000 center corner-noise SNR is only about 7; its 55.8% ghost ratio reflects artifact plus the small water denominator and should not be read as a pure ghost amplitude increase. Thickness, short-TR recovery, longer TE and interslice saturation all plausibly contribute; no factor-matched combination controls permit a quantitative decomposition. Do not interpret the surviving low signal as validation of the combined setting.',
              '', '**Operational recommendation.** Start from ETL16/TE43/TR2000, 1.0-mm thickness and 2.8-mm pitch, with phase and ghost qualification addressed separately. TE60 and thin slices have understandable center penalties, but their off-center quality still needs review. Neither ETL32, touching slices nor TR1000 has earned routine in-vivo use from this phantom session.',
              '', 'Ghost values are the noise-floor-corrected RMS metric, sqrt(max(mean(ghost²)−mean(noise²),0))/mean(water), using fixed geometry. Large off-center residuals mean the phase pass/fail scalar alone is inadequate; all raw per-volume/slice phase fits (first 16 echoes, small-ramp alias) are retained in the CSV/JSON. No stress repeat was acquired, so small percentage differences have no matched-repeat confidence intervals.',
              '', '![Stress metrics](../figures/physical_scanner_2026-10-18/stress_oct18.png)',
              '', '![b10 stress images](../figures/physical_scanner_2026-10-18/stress_images_oct18.png)',
              '', 'Reproduce with `python docs/data/oct18_crosstalk_stress.py`. Source measurements are in `oct18_crosstalk_stress.json` and `oct18_crosstalk_stress.csv`.']
    (OUT/'oct18_crosstalk_stress.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__': main()
