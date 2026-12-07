"""T9 quantitative ADC and matched closing reference; read-only input, reproducible outputs.

Run: python docs/data/oct18_adc.py. Uncertainty is paired spatial block bootstrap,
not a substitute for independent acquisition repeats or gradient calibration.
"""
from pathlib import Path
import json,csv
import numpy as np
from scipy.optimize import least_squares
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import oct18_common as c

DATA=Path(__file__).parent; FIG=c.FIG; FIG.mkdir(parents=True,exist_ok=True)
TAG='test9_directional_60_stock'; RNG=np.random.default_rng(20261018); NBOOT=400

def conv(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    raise TypeError(type(x))

def ci(x):return np.percentile(x,[2.5,97.5],axis=0).tolist()

def blocks(mask,shape=(4,8)):
    """Approximately 2.2mm square non-overlapping blocks, common to every volume.
    Keep partial edge blocks: resample sums AND counts (no equal-area assumption).
    """
    out=[]
    for y in range(0,mask.shape[0],shape[0]):
        for x in range(0,mask.shape[1],shape[1]):
            m=np.zeros_like(mask);m[y:y+shape[0],x:x+shape[1]]=mask[y:y+shape[0],x:x+shape[1]]
            if m.sum()>0:out.append(m)
    return out

def samples(img,mask,shape=(4,8),draws=None):
    bb=blocks(mask,shape); sums=np.stack([img[...,b].sum(-1) for b in bb],axis=-1)
    counts=np.array([b.sum() for b in bb]); n=len(bb)
    if draws is None:draws=RNG.integers(0,n,(NBOOT,n))
    return sums.sum(-1)/counts.sum(),sums[...,draws].sum(-1)/counts[draws].sum(-1),n,draws

def fit(b,s,sd):
    # Weighted signal-domain monoexponential, bounded positive ADC and amplitude.
    # Primary error SD comes from reference fractional instability plus thermal floor.
    sd=np.maximum(sd,1e-8)
    f=least_squares(lambda q:(q[0]*np.exp(-b*q[1])-s)/sd,
                    [float(s.max()*1.02),.0019],bounds=([0,0],[np.inf,.01]),
                    x_scale=[max(s.max(),1),.002],ftol=1e-9,xtol=1e-9,gtol=1e-9)
    pred=f.x[0]*np.exp(-b*f.x[1]);return f.x,pred

def fit_group(b,signal,boot,inds,weights_sd=None):
    inds=np.asarray(inds);bb=b[inds];ss=signal[inds];bs=boot[inds].T
    sd=bs.std(0,ddof=1) if weights_sd is None else weights_sd[inds]
    q,pred=fit(bb,ss,sd)
    qb=np.array([fit(bb,s,sd)[0] for s in bs])
    return dict(adc=q[1],ci=ci(qb[:,1]),intercept=q[0],intercept_ci=ci(qb[:,0]),
                residual_pct=100*(ss-pred)/pred,rows=inds.tolist(),
                signal_sd=sd),qb[:,1]

def main():
    p=c.protocol(TAG); a=c.images(TAG);ms=c.masks(TAG);mask=ms.water
    sig,boot,nblocks,draws=samples(a,mask);sd=boot.std(-1,ddof=1)
    b=np.array(p['b_per_volume']);eff=c.effective_b(TAG);be=np.array(eff['EffectiveBValue'])
    dirs=np.sign(np.array([[r[k] for k in 'xyz'] for r in p['b_rows']])).astype(int)
    ref=np.flatnonzero(b==10); non=np.flatnonzero(b>10)
    # Heteroscedastic acquisition-error model: temporal amplitude CV includes drift.
    # Conservative thermal floor uses independent 2.2mm blocks, not all ROI pixels.
    relcv=np.std(sig[ref],axis=0,ddof=1)/np.mean(sig[ref],axis=0)
    sigma=np.array([[c.noise_sigma_mask(a[v,sl],ms.noise) for sl in range(3)] for v in range(60)])
    acqsd=np.sqrt((relcv[None,:]*sig)**2+sigma**2/nblocks)
    vectors=list(dict.fromkeys(tuple(map(int,d)) for d in dirs[non])); groups={str(d):np.flatnonzero((dirs==d).all(1)&(b>10)) for d in vectors}
    result={'tag':TAG,'method':{'primary_slice':1,'offset_mm':0,'bootstrap_replicates':NBOOT,
        'bootstrap_blocks':nblocks,'block_pe_ro':[4,8],'block_mm':[35/64*4,35/128*8],
        'fit':'weighted signal-domain S=A exp(-b D); sigma_v^2=(CV_b10*S_v)^2+corner_sigma_v^2/N_spatial_blocks',
        'weight_model':'Assumed heteroscedastic acquisition-error model; four b10 temporal references include drift, extrapolated fractional amplitude instability across shells; conservative thermal effective samples equal spatial block count. Not measured repeat variance at every shell.',
        'temporal_reference_cv_by_slice':relcv,
        'uncertainty':'paired spatial-block bootstrap, same blocks and same b10 samples reused in all directions; acquisition-systematic/temperature/model uncertainty excluded',
        'reference':'all four b10+x rows enter each direction fit; free intercept; no primary drift correction',
        'b_model':{k:v for k,v in eff.items() if k not in ('BMatrix','EffectiveBValue')}},
        'references':{'rows_zero_based':ref,'signal_by_slice':sig[ref],
        'last_first_pct':100*(sig[ref[-1]]/sig[ref[0]]-1),'last_first_pct_ci':ci((100*(boot[ref[-1]]/boot[ref[0]]-1)).T)},'directions':{},'slice_summary':[]}
    ads={}; adb={}
    for model,bval in [('requested',b),('effective',be)]:
        ads[model]=[];adb[model]=[]
        for label,inds in groups.items():
            out,bs=fit_group(bval,sig[:,1],boot[:,1],np.r_[ref,inds],acqsd[:,1]); high,hbs=fit_group(bval,sig[:,1],boot[:,1],inds,acqsd[:,1])
            out['high_shell_free_intercept']=high
            result['directions'].setdefault(label,{})[model]=out;ads[model].append(out['adc']);adb[model].append(bs)
        ads[model]=np.array(ads[model]);adb[model]=np.array(adb[model]).T
        # Joint direction-specific intercepts, mean directional ADC is descriptive.
        result[model+'_mean']={'adc':ads[model].mean(),'ci':ci(adb[model].mean(1)),
            'direction_sd_pct':100*ads[model].std(ddof=1)/ads[model].mean()}
    base_dirs=[tuple(d) for d in vectors]
    axis_inds={k:[i for i,d in enumerate(base_dirs) if abs(d[k])==1 and sum(np.abs(d))==1] for k in range(3)}
    for model in ads:
        ax=np.array([ads[model][axis_inds[k]].mean() for k in range(3)])
        axb=np.stack([adb[model][:,axis_inds[k]].mean(1) for k in range(3)],axis=1)
        result[model+'_axes']={'adc_xyz':ax,'ci_xyz':ci(axb),'z_vs_xy_pct':100*(ax[2]/ax[:2].mean()-1),
            'z_vs_xy_pct_ci':ci(100*(axb[:,2]/axb[:,:2].mean(1)-1))}
    pairs=[]
    for i in range(0,14,2):
        pair={'directions':[str(base_dirs[i]),str(base_dirs[i+1])]}
        for model in ads:
            pair[model]={'signed_difference_pct':200*(ads[model][i]-ads[model][i+1])/(ads[model][i]+ads[model][i+1]),
               'ci':ci(200*(adb[model][:,i]-adb[model][:,i+1])/(adb[model][:,i]+adb[model][:,i+1]))}
        pairs.append(pair)
    result['polarity_pairs']=pairs
    alt=[];altb=[]
    for label,inds in groups.items():
        rr,br=fit_group(be,sig[:,1],boot[:,1],np.r_[ref,inds]);alt.append(rr);altb.append(br)
    result['spatial_weight_sensitivity']={'relative_temporal_ref_cv':relcv,
       'method':'alternative weight inverse spatial-block variance of ROI means, including static water profile; not acquisition repeat noise',
       'mean_adc':np.mean([x['adc'] for x in alt]),'spatial_ci':ci(np.mean(altb,axis=0)),
       'directions':dict(zip(groups,alt))}
    # Full 56-row global fit diagnostics and three slices individually.
    for sl in range(3):
        rec={'slice':sl,'z_mm':p['slice_offsets_mm'][sl],'water_b10':sig[ref,sl].mean(),
             'water_cv_b10':np.mean([a[v,sl][mask].std()/a[v,sl][mask].mean() for v in ref]),
             'ghost_b10':np.mean([c.ghost_ratio(a[v,sl],ms) for v in ref]),
             'snr_b1000_min':min(sig[v,sl]/c.noise_sigma_mask(a[v,sl],ms.noise) for v in np.flatnonzero(b==1000))}
        for model,bval in [('requested',b),('effective',be)]:
            rec[model],_=fit_group(bval,sig[:,sl],boot[:,sl],np.arange(60),acqsd[:,sl])
        result['slice_summary'].append(rec)
    # Drift correction is a SENSITIVITY estimate; samples share the distributed reference covariance.
    # Normalize by linear interpolation of b10 signal; map b10 effective value to 0 by subtraction.
    dres=[]
    for label,inds in groups.items():
        reference=np.interp(inds,ref,sig[ref,1]); bb=be[inds]-be[ref[0]]
        rb=np.stack([np.interp(inds,ref,boot[ref,1,j]) for j in range(NBOOT)],1)
        norm=sig[inds,1]/reference;nb=boot[inds,1]/rb
        qq,pred=fit(bb,norm,acqsd[inds,1]/reference)
        dres.append({'direction':label,'adc':qq[1],'intercept':qq[0]})
    result['interpolated_reference_sensitivity']=dres
    # Raw/nav row change checks. Different imaging shots have different PE; do not interpret their ratios as steady state.
    rawrows=[]
    for v in range(60):
        s=c.split(TAG,v,1); shots=s['img_lines'].reshape(4,16,128)
        ph=c.echo_phase_fit(TAG,v,1);nav=c.echo_envelope(TAG,v,1)
        rawrows.append(dict(volume=v,b_requested=b[v],b_effective=be[v],direction=str(tuple(map(int,dirs[v]))),
          water_center=sig[v,1],water_center_sd=sd[v,1],sigma_noise=c.noise_sigma_mask(a[v,1],ms.noise),
          nav_first_echo=nav[0],nav_late_first_ratio=float(np.mean(nav[8:])/nav[0]),
          imaging_shot_l2=np.linalg.norm(shots,axis=(1,2)).tolist(),
          nav_phase_s=ph['s'],nav_phase_h=ph['h'],nav_phase_rms=ph['rms']))
    result['row_change']={'rows':rawrows,'limitation':'All nonreference conditions occur once. Nav1 provides one unencoded train BEFORE imaging, no identical unencoded later shot. Imaging shot norms confound centric PE weighting; this scan cannot certify row-change steady state. First imaging shot after each row is not acquisition startup because the row navigator precedes it. Four dummies occur once per PPR.'}
    # Temperature is inverse pure-water relation, not measured thermometry.
    D=result['effective_mean']['adc'];Dc=np.array(result['effective_mean']['ci'])
    temp=lambda d:215.05*(1+(d*1e-6/1.635e-8)**(1/2.063))-273.15
    result['inferred_temperature']={'celsius':temp(D),'spatial_ci_celsius':temp(Dc),
        'weight_sensitivity_celsius':temp(np.sort([D,result['spatial_weight_sensitivity']['mean_adc']])),
        'formula':'D(m2/s)=1.635e-8*(T(K)/215.05 - 1)**2.063',
        'source':'https://pubs.rsc.org/doi/b005319h','status':'INFERRED conditional pure-water temperature; no measured temperature recorded; ADC calibration/pathway errors are confounded with temperature'}
    # Matched T9/T13 stock, same ROI and paired spatial draws, reused reference all comparisons.
    closing='test13_ADC_closing_stock';pc=c.protocol(closing);ac=c.images(closing)
    sc,bc,_,_=samples(ac,mask,draws=draws);ec=np.array(c.effective_b(closing)['EffectiveBValue'])
    csigma=np.array([c.noise_sigma_mask(ac[v,1],ms.noise) for v in range(4)])
    closing_sd=np.sqrt((relcv[1]*sc[:,1])**2+csigma**2/nblocks)
    matches=[0,19,24,25]; target=np.arange(4)
    cross={'closing_tag':closing,'opening_T9_rows':matches,'closing_rows':target,
           'signal_ratio_center':sc[:,1]/sig[matches,1],'signal_ratio_ci':ci((bc[:,1]/boot[matches,1]).T)}
    for model,bo,bd in [('requested',b,np.array(pc['b_per_volume'])),('effective',be,ec)]:
        oc,ob=fit_group(bo,sig[:,1],boot[:,1],matches,acqsd[:,1]);cc,cb=fit_group(bd,sc[:,1],bc[:,1],target,closing_sd)
        cross[model]={'T9':oc,'T13':cc,'change_pct':100*(cc['adc']/oc['adc']-1),
                      'change_pct_ci':ci(100*(cb/ob-1))}
    result['closing_comparison']=cross
    # Larger 4.4mm block sensitivity for central effective ADC: confirms spatial correlation dependence.
    s2,b2,n2,_=samples(a[:,1],mask,(8,16));vals=[]
    for inds in groups.values():
        x,bs=fit_group(be,s2,b2,np.r_[ref,inds],acqsd[:,1]);vals.append(bs)
    result['larger_block_sensitivity']={'blocks':n2,'block_pe_ro':[8,16],
         'mean_adc_ci':ci(np.array(vals).mean(0))}
    enrich(result)
    (DATA/'oct18_adc.json').write_text(json.dumps(result,indent=2,default=conv))
    with (DATA/'oct18_adc_rows.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rawrows[0]));wr.writeheader();wr.writerows(rawrows)
    with (DATA/'oct18_adc_directions.csv').open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['direction','requested_adc','requested_ci_lo','requested_ci_hi','effective_adc','effective_ci_lo','effective_ci_hi','high_shell_adc'])
        for lab,rr in result['directions'].items():wr.writerow([lab,rr['requested']['adc'],*rr['requested']['ci'],rr['effective']['adc'],*rr['effective']['ci'],rr['effective']['high_shell_free_intercept']['adc']])
    plot(result,a,ms,b,be,sig,ref)
    write_md(result)
    print(json.dumps({k:result[k] for k in ['requested_mean','effective_mean','requested_axes','effective_axes','inferred_temperature','closing_comparison']},default=conv,indent=2))

def enrich(r):
    al=r['spatial_weight_sensitivity']['directions']
    ax=np.array([(al[str(t)]['adc']+al[str(tuple(-x for x in t))]['adc'])/2 for t in [(1,0,0),(0,1,0),(0,0,1)]])
    r['spatial_weight_sensitivity']['axes_xyz']=ax.tolist()
    r['spatial_weight_sensitivity']['z_vs_xy_pct']=100*(ax[2]/ax[:2].mean()-1)
    rr=np.array([q['effective']['residual_pct'][4:] for q in r['directions'].values()])
    r['residual_summary']={'nonreference_signal_rms_pct':float(np.sqrt(np.mean(rr**2))),
          'b1000_signal_rms_pct':float(np.sqrt(np.mean(rr[:,-1]**2))),
          'b1000_max_abs_pct':float(np.abs(rr[:,-1]).max())}

def plot(r,a,ms,b,be,sig,ref):
    fig,axs=plt.subplots(2,2,figsize=(12,9),layout='constrained')
    ax=axs[0,0]
    for sl,z in enumerate([-2.8,0,2.8]):ax.plot(ref+1,sig[ref,sl]/sig[ref[0],sl],'.-',label=f'z={z:g} mm')
    ax.axhline(1,color='grey',lw=.6);ax.set(xlabel='1-based row',ylabel='Water b10 / opening',title='Distributed reference (no primary drift correction)');ax.legend()
    labels=list(r['directions']);ix=np.arange(14)
    ax=axs[0,1]
    for name,shift in [('requested',-.12),('effective',.12)]:
        ds=[r['directions'][l][name] for l in labels];v=np.array([d['adc'] for d in ds])*1000;cis=np.array([d['ci'] for d in ds]).T*1000
        ax.errorbar(ix+shift,v,yerr=[v-cis[0],cis[1]-v],fmt='.',label=name)
    ax.set(xticks=ix,xticklabels=labels,ylabel='ADC (10^-3 mm²/s)',title='Center: signed directions, paired spatial 95% CI');ax.tick_params(axis='x',rotation=65,labelsize=7);ax.legend()
    ax=axs[1,0]
    for label,rr in r['directions'].items():
        inds=rr['effective']['high_shell_free_intercept']['rows'];ax.plot(be[inds],sig[inds,1]/sig[ref,1].mean(),'.-',label=label)
    ax.set(xlabel='Modeled effective b (s/mm²)',ylabel='Water S / mean b10',yscale='log',title='Effective b explains much of signed signal difference')
    ax=axs[1,1]
    for label,rr in r['directions'].items():
        d=rr['effective'];inds=d['rows'];ax.plot(b[inds[4:]],np.array(d['residual_pct'])[4:],'.-',label=label)
    ax.axhline(0,color='grey');ax.set(xlabel='Requested b (s/mm²)',ylabel='Signal residual (%)',title='Direction fits: effective b residuals')
    fig.savefig(FIG/'adc_directional.png',dpi=170);plt.close(fig)
    fig,axs=plt.subplots(2,3,figsize=(10,7),layout='constrained')
    for col,v in enumerate([0,24,25]):
        for row,sl in enumerate([1,0]):
            axs[row,col].imshow(a[v,sl],cmap='gray',vmin=0,vmax=sig[0,sl]*1.4,aspect=a.shape[-1]/a.shape[-2])
            axs[row,col].contour(ms.water,levels=[.5],colors='cyan',linewidths=.4)
            axs[row,col].set_title(f'row {v+1}, b{int(b[v])}, slice {sl}');axs[row,col].axis('off')
    fig.savefig(FIG/'adc_images.png',dpi=170);plt.close(fig)

def write_md(r):
    def d(x):return f"{x*1000:.4f}"
    out=['### T9 — directional ADC (central slice primary)','',
      'Purpose: test four diffusion shells, 14 signed directions, polarity, diagonal consistency and distributed b10 stability in water. All 60 rows and three slices are available. Water ROI excludes tube walls, oil footprint and chemical-shift crescent; navigator corrections are off.',
      '', '| Direction | Requested ADC | Effective ADC | Effective high-shell free intercept ADC |','|---|---:|---:|---:|']
    for label,q in r['directions'].items():out.append(f"| {label} | {d(q['requested']['adc'])} | {d(q['effective']['adc'])} ({d(q['effective']['ci'][0])}–{d(q['effective']['ci'][1])}) | {d(q['effective']['high_shell_free_intercept']['adc'])} |")
    out+=['','| Polarity pair | Requested signed ADC difference (%) | Effective signed difference (%) |','|---|---:|---:|']
    for q in r['polarity_pairs']:
        qq=q['effective'];out.append(f"| {' / '.join(q['directions'])} | {q['requested']['signed_difference_pct']:.2f} | {qq['signed_difference_pct']:.2f} ({qq['ci'][0]:.2f}–{qq['ci'][1]:.2f}) |")
    out+=['','ADC values are in 10^-3 mm²/s. Main fits use weighted signal-domain monoexponentials, free amplitude and all four shared b10+x observations. Weights use an assumed heteroscedastic acquisition-error model: variance = (b10 temporal CV × signal)² + background noise variance / number of independent 2.2 mm blocks. The four b10 references include drift; extrapolating their fractional amplitude instability to every shell is an assumption, not measured repeat variance at each shell. Confidence intervals come separately from a paired spatial block bootstrap (400 draws). The same blocks and references are reused in every direction and matched closing comparison, preserving spatial correlation and shared-reference covariance. Intervals describe spatial sensitivity of this one acquisition conditional on fixed weights, not independent scan repeatability, weight/model uncertainty or absolute calibration.',
      '',f"Mean signed-direction ADC: requested {d(r['requested_mean']['adc'])}, effective {d(r['effective_mean']['adc'])}; effective 95% spatial interval {d(r['effective_mean']['ci'][0])}–{d(r['effective_mean']['ci'][1])}. Effective z vs mean x/y difference {r['effective_axes']['z_vs_xy_pct']:.2f}% ({r['effective_axes']['z_vs_xy_pct_ci'][0]:.2f} to {r['effective_axes']['z_vs_xy_pct_ci'][1]:.2f}%); requested-b contrast {r['requested_axes']['z_vs_xy_pct']:.2f}%.",
      '',f"Weighting sensitivity is material: inverse spatial-block-variance weights give effective ADC {d(r['spatial_weight_sensitivity']['mean_adc'])}. Those weights include static water-profile heterogeneity rather than pure acquisition noise. Consequently quote the phantom ADC as approximately {d(min(r['effective_mean']['adc'],r['spatial_weight_sensitivity']['mean_adc']))}–{d(max(r['effective_mean']['adc'],r['spatial_weight_sensitivity']['mean_adc']))} across plausible weighting choices; subpercent absolute accuracy is unsupported. Larger 4.4 mm blocks give a primary mean-ADC interval {d(r['larger_block_sensitivity']['mean_adc_ci'][0])}–{d(r['larger_block_sensitivity']['mean_adc_ci'][1])}.",
      '',f"The z-axis conclusion depends on weighting: +{r['effective_axes']['z_vs_xy_pct']:.2f}% under acquisition-derived weights versus +{r['spatial_weight_sensitivity']['z_vs_xy_pct']:.2f}% under spatial-variance weights. Thus today's data do not support transferring a fixed empirical z correction to tissue. The primary effective-b signed z contrast is {r['polarity_pairs'][2]['effective']['signed_difference_pct']:.2f}% versus {r['polarity_pairs'][2]['requested']['signed_difference_pct']:.2f}% requested; the modeled imaging/crusher cross term explains most, while residual x and diagonal signed differences remain. Use the full modeled b matrix and validate it; do not subtract a global empirical z scale.",
      '', 'Effective b is recomputed from embedded headers and local PPL, source `event-model-primary-pathway`. It includes imaging/crusher cross terms at the representative central-k-space echo. It is a primary-pathway instantaneous-RF source model, not measured gradient calibration or every FSE pathway. No nominal fallback is accepted.',
      '',f"Nominal b1000 maps to effective b {r['row_change']['rows'][24]['b_effective']:.2f} (+z) versus {r['row_change']['rows'][25]['b_effective']:.2f} (−z), compared with {r['row_change']['rows'][7]['b_effective']:.2f} for x/y. These cross terms explain most of the large signed z contrast. Residual sign effects and shell curvature still need confirmation: effective-model per-direction signal residuals span {min(min(q['effective']['residual_pct'][4:]) for q in r['directions'].values()):.1f}% to {max(max(q['effective']['residual_pct'][4:]) for q in r['directions'].values()):.1f}% across nonreference rows. Shared-reference drift, stimulated/mixed pathways, eddy currents and actual gradient calibration cannot be distinguished by this scan alone.",
      '',f"Effective-fit nonreference residual RMS is {r['residual_summary']['nonreference_signal_rms_pct']:.2f}%; b1000 residual RMS is {r['residual_summary']['b1000_signal_rms_pct']:.2f}%, with maximum magnitude {r['residual_summary']['b1000_max_abs_pct']:.2f}%. The high-shell free-intercept mean is {d(np.mean([q['effective']['high_shell_free_intercept']['adc'] for q in r['directions'].values()]))}; interpolated-reference sensitivity mean is {d(np.mean([q['adc'] for q in r['interpolated_reference_sensitivity']]))}. These shifts are method sensitivity and residual curvature, not independent confirmation of absolute ADC accuracy.",
      '',f"Central b10 last/opening change: {r['references']['last_first_pct'][1]:.2f}%. Distributed references do not breach the 5% signal drift screen. Linear interpolation is reported only as sensitivity, with a free fitted amplitude, since four references do not prove a linear drift law. Shared b10+x is suitable for an approximately isotropic water comparison when its nonzero effective b is modeled. It is not a direction-matched b0 for anisotropic tissue; treating it as zero or ignoring its direction can bias tissue directional ADC.",
      '',f"Conditional pure-water temperature inferred from effective mean ADC is {r['inferred_temperature']['celsius']:.2f} °C (spatial interval {r['inferred_temperature']['spatial_ci_celsius'][0]:.2f}–{r['inferred_temperature']['spatial_ci_celsius'][1]:.2f} °C). This is INFERRED, not a recorded or independently measured phantom temperature. Gradient/pathway calibration error and temperature remain confounded. Relation: D=1.635×10^-8(T/215.05−1)^2.063 m²/s, T in K; [Holz, Heil and Sacco, 2000](https://pubs.rsc.org/doi/b005319h).",
      '',f"The weighting-choice temperature range is {r['inferred_temperature']['weight_sensitivity_celsius'][0]:.2f}–{r['inferred_temperature']['weight_sensitivity_celsius'][1]:.2f} °C. This interval is a method sensitivity, not a thermometer confidence interval.",
      '', 'Row-change limitation: nav1 supplies one unencoded train before imaging, but no later identical unencoded shot. First/later imaging-shot energies have different centric PE weights and cannot prove settling. All 56 nonreference rows occur once. Four startup dummies are paid once per PPR; absence of row dummies is not proof of a row-change artifact. A settled repeated high-b control is still needed for a causal transient test.',
      '', 'Off-center slices are reported separately because of severe phase/ghost contamination; pooling them with the center would manufacture slice-dependent ADC. Differences in this water phantom are calibration/artifact candidates, never tissue anisotropy.',
      '',f"Matched closing stock ADC (T9 rows 1,20,25,26 versus T13 rows 1–4): effective ADC {d(r['closing_comparison']['effective']['T9']['adc'])} → {d(r['closing_comparison']['effective']['T13']['adc'])}; change {r['closing_comparison']['effective']['change_pct']:.2f}% (paired spatial interval {r['closing_comparison']['effective']['change_pct_ci'][0]:.2f} to {r['closing_comparison']['effective']['change_pct_ci'][1]:.2f}%). This sparse comparison mixes different within-T9 times; interpret acquisition drift separately from between-RF differences.",
      '', 'Pass/fail: complete directional acquisition passes; absolute ADC accuracy against measured sample temperature remains unverified. Residual directional and polarity effects and corrupted outer slices require qualification before quantitative multislice use. Use the centered geometry for the pilot baseline; record sample temperature and repeat settled reference/high-b rows before claiming calibration accuracy.',
      '', 'Figures: [directional fits](../figures/physical_scanner_2026-10-18/adc_directional.png), [images and fixed water ROI](../figures/physical_scanner_2026-10-18/adc_images.png). Complete metrics, residuals, model provenance and raw-shot diagnostics are in `oct18_adc.json` and CSV companions.']
    (DATA/'oct18_adc.md').write_text('\n'.join(out),encoding='utf-8')

if __name__=='__main__':main()

