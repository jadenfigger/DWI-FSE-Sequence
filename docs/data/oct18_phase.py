"""T4 phase-on/off validation. Read-only experiments; navigator corrections disabled.

All primary T4 files come from common.TAGS, explicitly excluding the aborted extra MRD.
The fitted echo model is phi=a+s*(echo-1)+h*(-1)**echo in degrees.
Both the standard minimum-|h| alias and a minimum-|s| alias are preserved.
"""
from pathlib import Path
import csv
import json
import math
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oct18_common as c


def plain(x):
    if isinstance(x, dict): return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [plain(v) for v in x]
    if isinstance(x, np.ndarray): return x.tolist()
    if isinstance(x, np.generic): return x.item()
    return x


def branch(f):
    """Continuous, low-ramp representation; physically motivated by vendor mode 0.

    Neither representation can rescue a failing joint criterion: the other changes
    the ramp by180 and alternation by90. This choice facilitates Oct16 comparison.
    """
    if abs(f['alias_s']) < abs(f['s']): return float(f['alias_s']), float(f['alias_h'])
    return float(f['s']), float(f['h'])


def polish(f):
    """Independent exact LS on circular residuals, to verify the 0.1deg h grid fit."""
    s, h = branch(f)
    phi = np.asarray(f['ip_deg'])
    e = np.arange(len(phi), dtype=float)
    x = np.stack([np.ones(len(e)), e, (-1.) ** (e+1)], axis=1)
    ref = s*e+h*x[:, 2]
    # Initial intercept from circular residual mean, then assign closest wrap.
    a = np.degrees(np.angle(np.mean(np.exp(1j*np.radians(phi-ref)))))
    pred = a+ref
    target = pred + (phi-pred+180)%360-180
    coef = np.linalg.lstsq(x, target, rcond=None)[0]
    residual = (phi-x@coef+180)%360-180
    return dict(s=float(coef[1]), h=float(coef[2]), rms=float(np.sqrt(np.mean(residual**2))),
                residual_deg=residual.tolist(), a=float(coef[0]))


def source_law(tag):
    """Source arithmetic for 2D RF1 frequency, including integer truncation.

    Models intended source arithmetic, not independently measured scanner firmware.
    The code sets bw_override=71 for 2D before rescaling the PARSETUP gradient.
    """
    import re
    p = c.protocol(tag)
    text = c.header(tag)
    gs = int(re.search(r':SLICE_THICKNESS\s+gs_var,\s*(-?\d+)', text)[1])
    dac = math.trunc(gs * 2130 / 1070)
    ratio = math.trunc(dac * 1070 / gs)
    fov = int(c.parr(tag, 'fov_slice_off')[0]) if len(c.parr(tag, 'fov_slice_off')) else None
    if fov is None:
        fov = int(re.search(r':FOV_SLICE_OFF\s+fov_slice_off,\s*\d+,\s*(-?\d+)', text)[1])
    freq = math.trunc(fov*ratio/400)
    product = p['v184_phase_slope']*freq
    correction = p['phcor0'] + (p['v184_phase_bias'] + math.trunc((product + (5000 if product>=0 else -5000))/10000)
                                   if p['v184_phase_on'] else 0)
    return dict(source_frequency_hz=freq, source_correction_units=correction,
                source_first180_phase_change_deg=-correction*.225)


def main():
    tags = [t for t in c.TAGS if t.startswith('test4_')]
    import offcentre_phase_cal as opc
    g=c.geometry()
    ro=np.arange(128)*35/128-17.5
    # Unencoded PE projection: outside the shifted oil footprint in RO, inside
    # the water tube, with0.55mm margins. This remains a water-dominant diagnostic,
    # not a chemical-species separation or spatially resolved water phase map.
    watercols=(np.abs(ro-g['ox'])>g['ro']+.55)&(np.abs(ro-g['cx'])<g['R']-.55)
    rows=[]
    for tag in tags:
        assert not c.SCANS[tag]['aborted']
        p=c.protocol(tag)
        for v in range(p['volumes']):
            m=c.scan_metrics(tag, v)
            base=dict(z_mm=p['slice_offsets_mm'][0], phase_on=p['v184_phase_on'],
                      b=p['b_per_volume'][v], raw_mrd=str(c.SCANS[tag]['mrd']), **source_law(tag), **m)
            for n in [8, p['etl']]:
                f=c.echo_phase_fit(tag,v,n_echoes=n)
                s,h=branch(f)
                exact=polish(f)
                assert abs(exact['s']-s) < .02 and abs(exact['h']-h) <= .051
                nav=c.volume_nav(tag,v)[:n]
                proj=np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(nav,axes=1),axis=1),axes=1)[:,watercols]
                wip=np.angle(np.sum(proj*np.conj(proj[0:1]),axis=1))
                wf=opc.fit_ramp(wip)
                ws,wh=branch(wf)
                wf.update(low_ramp_s=ws,low_ramp_h=wh)
                rows.append(dict(base,n_echoes=n,ramp=s,alternation=h,rms=f['rms'],canonical_ramp=f['s'],
                                 canonical_alternation=f['h'],alias_ramp=f['alias_s'],alias_alternation=f['alias_h'],
                                 pass_phase=abs(s)<=5 and abs(h)<=5, ip_deg=f['ip_deg'],amp=f['amp'],exact=exact,
                                 water_projection_fit=wf))
    summary=[]
    for z in [-2.8,-1.2,0,1.2,2.8]:
        for n in [8,16]:
            off=[r for r in rows if r['b']==10 and r['z_mm']==z and r['n_echoes']==n and r['phase_on']==0]
            on=[r for r in rows if r['b']==10 and r['z_mm']==z and r['n_echoes']==n and r['phase_on']==1]
            avg=lambda rr,k:float(np.mean([r[k] for r in rr]))
            q=dict(z_mm=z,n_echoes=n)
            for state,rr in [('off',off),('on',on)]:
                q[state]={k:avg(rr,k) for k in ['ramp','alternation','rms','water','oil','ghost','ghost_corr','snr_water']}
                q[state]['repeat_alternation_range']=float(np.ptp([r['alternation'] for r in rr]))
                q[state]['all_repeats_pass']=all(r['pass_phase'] for r in rr)
            q['water_on_off']=q['on']['water']/q['off']['water']
            q['ghost_on_off']=q['on']['ghost']/q['off']['ghost']
            applied=on[0]['source_correction_units']
            q['applied_units']=applied
            q['secant_h_deg_per_unit']=(q['on']['alternation']-q['off']['alternation'])/applied
            q['secant_zero_units']=-q['off']['alternation']/q['secant_h_deg_per_unit'] if abs(q['secant_h_deg_per_unit'])>1e-8 else None
            summary.append(q)
    previous=json.loads((c.ROOT/'docs/data/oct16_results.json').read_text())
    descriptive=[]
    for n in [8,16]:
        for state in ['off','on']:
            rr=[r for r in summary if r['n_echoes']==n]
            z=np.array([r['z_mm'] for r in rr]); h=np.array([r[state]['alternation'] for r in rr])
            slope,bias=np.polyfit(z,h,1)
            descriptive.append(dict(n_echoes=n,state=state,intercept_deg=float(bias),slope_deg_per_mm=float(slope),
                                    rms_residual_deg=float(np.sqrt(np.mean((h-bias-slope*z)**2)))))
    result=dict(method='volume navigator inner-product versus echo1; corrections off in reconstruction; repeated b10 volumes; fixed physical ROIs',
                exclusions=[c.ABORTED_TAG],source_law_note='2D bw_override71 gives2130Hz/mm nominal; integer frequency/correction modeled from source, not instrument telemetry',
                water_projection_columns=np.where(watercols)[0],
                prior_oct16_model=previous['alternation_model'],rows=rows,summary=summary,descriptive_h_laws=descriptive,
                caveats=['Whole-projection navigator combines water and unsuppressed oil; high-b phase becomes increasingly oil weighted.',
                         'Large residuals and first8/all16 dependence invalidate a single constant alternation as a complete phase description.',
                         'No manual phcor0 sweep today: on/off secants cannot establish a reliable zero or validate new scanner coefficients.'])
    out=c.ROOT/'docs/data'
    (out/'oct18_phase.json').write_text(json.dumps(plain(result),indent=2))
    flat=[{k:plain(v) for k,v in r.items() if k not in ['amp','ip_deg','exact','water_projection_fit']} for r in rows]
    with (out/'oct18_phase.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)
    figures(rows,summary)
    report(rows,summary,descriptive)
    print(json.dumps(plain(dict(summary=summary,descriptive_h_laws=descriptive)),indent=1))


def figures(rows,summary):
    c.FIG.mkdir(parents=True,exist_ok=True)
    fig,axes=plt.subplots(2,3,figsize=(15,8))
    for ax,z in zip(axes.flat,[-2.8,-1.2,0,1.2,2.8]):
        for r in rows:
            if r['z_mm']!=z or r['n_echoes']!=16 or r['b']!=10: continue
            ax.plot(np.arange(1,17),r['ip_deg'],'o-' if r['phase_on'] else 's--',ms=3,
                    color='C0' if r['phase_on'] else 'C1',alpha=.65,label=('on' if r['phase_on'] else 'off')+f" repeat{r['volume']+1}")
        ax.set(title=f'z={z:+g} mm',xlabel='Echo',ylabel='Wrapped phase vs echo1 (deg)',ylim=(-185,185))
        ax.grid(alpha=.2)
    axes.flat[-1].axis('off');axes.flat[-1].legend(*axes.flat[0].get_legend_handles_labels(),loc='center')
    fig.suptitle('T4: phase correction leaves an echo-dependent alternating transient')
    fig.tight_layout();fig.savefig(c.FIG/'phase_echo_trains.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(15,4.3))
    for n,ls in [(8,'--'),(16,'-')]:
        for state,col in [('off','C1'),('on','C0')]:
            rr=[r for r in summary if r['n_echoes']==n]
            axes[0].plot([r['z_mm'] for r in rr],[r[state]['alternation'] for r in rr],ls+'o',color=col,label=f'{state}; first{n}')
    axes[0].axhspan(-5,5,color='green',alpha=.12)
    axes[0].set(xlabel='Slice z (mm)',ylabel='Alternation h (deg), low-ramp alias');axes[0].legend(fontsize=8)
    for state,col in [('off','C1'),('on','C0')]:
        rr=[r for r in summary if r['n_echoes']==16]
        axes[1].plot([r['z_mm'] for r in rr],[r[state]['ghost'] for r in rr],'o-',color=col,label=state)
        axes[2].plot([r['z_mm'] for r in rr],[r[state]['water'] for r in rr],'o-',color=col,label=state)
    axes[1].set(xlabel='Slice z (mm)',ylabel='Mean ghost / mean water');axes[1].legend()
    axes[2].set(xlabel='Slice z (mm)',ylabel='Mean water signal (scanner units)');axes[2].legend()
    fig.suptitle('T4: center passes; no off-center position passes either echo window')
    fig.tight_layout();fig.savefig(c.FIG/'phase_summary.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(2,5,figsize=(15,6.2))
    maxv=max(r['water'] for r in rows if r['b']==10)*1.25
    for j,z in enumerate([-2.8,-1.2,0,1.2,2.8]):
        for i,state in enumerate([0,1]):
            r=next(r for r in rows if r['b']==10 and r['z_mm']==z and r['phase_on']==state)
            im=c.images(r['tag']).mean(axis=0)[0]
            axes[i,j].imshow(im,cmap='gray',vmin=0,vmax=maxv);axes[i,j].axis('off')
            rr=[x for x in rows if x['tag']==r['tag'] and x['n_echoes']==16]
            ghostmean=np.mean([x['ghost'] for x in rr])
            axes[i,j].set_title(f'z={z:+g}, phase={state}\nG/W={ghostmean:.3f}',fontsize=9)
    fig.suptitle('T4 magnitude, repeat averages; common display scale; phase encode vertical')
    fig.tight_layout();fig.savefig(c.FIG/'phase_magnitude.png',dpi=160);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(12,4))
    for j,z in enumerate([-2.8,2.8]):
        r=next(r for r in rows if r['b']==1000 and r['z_mm']==z and r['n_echoes']==16)
        axes[j].imshow(c.images(r['tag'])[0,0],cmap='gray',vmin=0,vmax=.35)
        axes[j].set_title(f'b1000z; z={z:+g} mm\nwater={r["water"]:.3f}, oil={r["oil"]:.3f}',fontsize=9)
        axes[j].axis('off')
        axes[2].plot(np.arange(1,17),r['ip_deg'],'o-',label=f'{z:+g} mm')
    axes[2].set(xlabel='Echo',ylabel='Navigator phase vs echo1 (deg)',ylim=(-185,185));axes[2].legend()
    fig.suptitle('T4 high b: outer ghosts and unsuppressed oil; global phase fit cannot certify water')
    fig.tight_layout();fig.savefig(c.FIG/'phase_highb.png',dpi=160);plt.close(fig)


def report(rows,summary,laws):
    lines=['# T4: first-refocusing phase correction','',
           'Purpose: test the Oct16-derived bias12/slope−210 correction at0, ±1.2 and±2.8mm, matched phase off/on, with two b10 repeats and high-b1000z outer checks. All use stock RF, 1mm thickness, ETL16, TE43, TR2000, CHESS off, navigator1. The aborted short-name extra MRD was excluded.','',
           'Result: the center passes. Every off-center position fails the prescribed joint |ramp|≤5°/echo and |alternation|≤5° limits in both repeats, both phase states, and both first8/all16 windows. The law gives a small improvement at negative offsets, no clear improvement at+1.2mm, and worsens+2.8mm. It is not validated for off-center quantitative imaging.','',
           '|z mm|h off→on, all16 °|h off→on, first8 °|RMS on all16 °|water on/off|ghost off→on|',
           '|---:|---:|---:|---:|---:|---:|']
    for z in [-2.8,-1.2,0,1.2,2.8]:
        q=next(r for r in summary if r['z_mm']==z and r['n_echoes']==16)
        p=next(r for r in summary if r['z_mm']==z and r['n_echoes']==8)
        lines.append(f'|{z:+.1f}|{q["off"]["alternation"]:.1f}→{q["on"]["alternation"]:.1f}|{p["off"]["alternation"]:.1f}→{p["on"]["alternation"]:.1f}|{q["on"]["rms"]:.1f}|{q["water_on_off"]:.3f}|{q["off"]["ghost"]:.3f}→{q["on"]["ghost"]:.3f}|')
    lines += ['',
              'The model is descriptive, not a complete phase correction: phase-on off-center all16 RMS residuals are10–40°, and fitted alternation decreases substantially between first8 and all16. This is an echo-dependent transient. Low-b ramps in the continuous near-zero-ramp branch remain below1°/echo; ramp alone would miss the failure. The alternate (s±180,h±90) representation exactly reproduces the phases, so the minimum-|h| alias may misleadingly report a nearly180° ramp in first8 outer fits. We preserve both branches and use the near-zero-ramp branch only for continuity with the vendor-mode Oct16 analysis. Neither branch passes. An independent circular-residual least-squares refinement agrees with the grid fit to0.051° in h and0.02°/echo in s.','',
              'The on/off water-signal changes are only−1.0% to+1.3%. Mean ghost/water is about0.04 at center,0.11–0.13 at±1.2mm and0.20–0.23 at±2.8mm. The law reduces the negative-offset ghost modestly and slightly worsens the positive-offset ghost. These are fixed-mask, navigator-correction-off images; the separate noise-corrected RMS ghost values are in the CSV. The ghost metric differs from the Oct16 implementation, so phase values can be directly window-matched but cross-date ghost ratios should not be numerically equated.','',
              'High-b1000z, phase-on:']
    for r in rows:
        if r['b']==1000 and r['n_echoes']==16:
            p=next(x for x in rows if x['tag']==r['tag'] and x['n_echoes']==8)
            lines.append(f'- z={r["z_mm"]:+.1f}mm: full16 low-ramp-branch s={r["ramp"]:.1f}°/echo,h={r["alternation"]:.1f}°,RMS={r["rms"]:.1f}°; first8 s={p["ramp"]:.1f},h={p["alternation"]:.1f},RMS={p["rms"]:.1f}. Water={r["water"]:.3f}, oil={r["oil"]:.3f}, ghost/water={r["ghost"]:.3f}, corner SNRwater={r["snr_water"]:.1f}. FAIL.')
    lines += ['',
              'CHESS is off; the oil remains about0.79 while water drops to0.12–0.14. The global navigator phase at high b is consequently strongly oil weighted and cannot certify water phase. The large RMS and window dependence at+2.8mm also preclude interpreting its canonical fitted163.6°/echo as a single physical water phase ramp.','',
              'An additional water-dominant navigator diagnostic limits the unencoded readout projection to columns12–34 and90–102, outside the fitted shifted-oil footprint with0.55mm margins and inside the water tube. The high-b full16 fits then have near-zero ramp (−0.28/+0.06° per echo), alternation−28.0/+18.1° and residual RMS30.9/28.2° at−2.8/+2.8mm. Both still fail. This supports an off-center water phase problem while showing that the extreme global high-b+2.8 ramp fit was species/projection dependent. The projection selection is not a full chemical-species separation; all fits are saved in the JSON.','',
              'Source/units check: the 2D source explicitly multiplies RF bandwidth by0.71 before the slice gradient conversion, yielding nominal2130Hz/mm, not3000Hz/mm. With the actual stored gs_var−1377 the intended integer frequencies are−5961,−2554,0,+2554,+5961Hz and the enabled corrections are+137,+66,+12,−42,−113 units. One unit is0.225°; phase_180−correction is applied only to the first180. The subtraction sign matches the prior phcor0 convention. These are modeled source commands, not scanner RF telemetry. We found no source-frequency sign mismatch that explains the scan failure.','',
              'Refit: Oct16 used a true manual phcor0 sweep, giving0.411 and0.363° alternation/unit at−1.2/+1.2mm and zero-correction units+63.8/−43.5; its fitted bias11.58 and slope−44.70units/mm led to the current law. Today the matched first8 off-state h is broadly comparable (values above), but on/off secant responses vary with position and can approach zero or reverse sign. A single zero extrapolated from two phase settings is unstable, and the marked echo-dependent transient makes a global scalar h an incomplete target. No defensible replacement bias/slope is established. Any new law is untested and requires a manual phase sweep plus repeat low/high-b validation at every intended slice location.','',
              'A descriptive empirical fit to the five off-state positions is h≈−0.47+19.70z degrees for first8 (spatial-fit RMS1.96°), or h≈−1.83+9.19z for all16 (RMS1.15°), z in mm. With phase on, the corresponding slopes remain19.72 and9.31°/mm: the correction did not flatten the positional dependence. These are observed phase trends, not proposed scanner correction coefficients. First8 on/off secant sensitivities at−2.8,−1.2,0,+1.2,+2.8mm are0.060,0.080,0.242,0.036,−0.100°/unit. Their disagreement with the Oct16 ±1.2 sensitivities, their positional variation, and the negative outer positive-z secant prohibit a validated two-parameter law refit.','',
              'Recommendation: retain a centered slice as the established phase-passing pilot geometry. For multislice coverage, acquire a short low-b/high-b navigator and ghost check at every intended position; a nonzero gap addresses cross-talk but does not establish off-center phase validity. Do not treat phase_on1 as a proven cure or deploy an inferred coefficient change for quantitative imaging. At center phase_on1 is acceptable; its signal benefit is below1% and both phase settings pass.','']
    (c.ROOT/'docs/data/oct18_phase.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__=='__main__': main()
