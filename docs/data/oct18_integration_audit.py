"""Independent integration checks and overview for the Oct 18 report (read-only raw data)."""
from pathlib import Path
import csv
import json
import hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import oct18_common as c


def main():
    out = Path(__file__).parent
    c.FIG.mkdir(parents=True, exist_ok=True)
    rows = []
    for tag in c.TAGS:
        p, a = c.protocol(tag), c.images(tag)
        assert a.shape == (p['volumes'], p['n_slices'], p['pe_lines'], p['no_samples'])
        for v in range(p['volumes']):
            for s in range(p['n_slices']):
                # Calculate the water mean independently from the convenience metrics.
                ms = c.masks(tag, s)
                water = float(np.mean(a[v, s][ms.water], dtype=np.float64))
                q = c.scan_metrics(tag, v, s)
                assert np.isclose(water, q['water'], rtol=1e-6)
                rows.append(dict(tag=tag, volume=v, slice=s, z_mm=p['slice_offsets_mm'][s],
                                 b=p['b_per_volume'][v], water=water, oil=q['oil'],
                                 ghost=q['ghost'], ghost_corrected=q['ghost_corr'],
                                 snr_corner=q['snr_water'], water_cv=q['water_cv']))
    with (out/'oct18_all_metrics.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    tags = ['test02_stock_E16', 'test4_phase_-2.8mm_ph0_stock',
            'test4_phase_-2.8mm_ph1_stock', 'test4_phase_+2.8mm_ph0_stock',
            'test4_phase_+2.8mm_ph1_stock', 'test5_stack_outer28_stock',
            'test6_CHESS_off_stock', 'test6_CHESS_rect710_mul256_stock',
            'test6_CHESS_gauss7ms_mul51_stock', 'test7_nav2_wide_lowhigh_stock',
            'test9_directional_60_stock', 'test11_ETL32_stock']
    fig, axes = plt.subplots(4,3,figsize=(14,18), constrained_layout=True)
    for ax, tag in zip(axes.flat,tags):
        p = c.protocol(tag); si = int(np.argmin(np.abs(p['slice_offsets_mm'])))
        if tag == 'test5_stack_outer28_stock' or tag == 'test7_nav2_wide_lowhigh_stock': si=0
        a = c.images(tag)[0, si]; ms = c.masks(tag, si)
        ax.imshow(a, cmap='gray', vmin=0, vmax=float(np.percentile(a[ms.water],95))*1.3,
                  extent=(-17.5,17.5,17.5,-17.5))
        ax.contour(ms.water,levels=[.5],colors=['cyan'],linewidths=.5,
                   extent=(-17.5,17.5,17.5,-17.5),origin='upper')
        ax.contour(ms.oil,levels=[.5],colors=['orange'],linewidths=.5,
                   extent=(-17.5,17.5,17.5,-17.5),origin='upper')
        ax.set_title(tag.replace('test','T',1).replace('_stock','')+'\nz='+str(p['slice_offsets_mm'][si])+' mm',fontsize=10)
        ax.set_xlabel('read (mm)'); ax.set_ylabel('phase encode (mm)')
    fig.savefig(c.FIG/'session_overview_audit.png',dpi=150); plt.close(fig)
    # A single center line b10 reference is not a repeat of later diffusion conditions.
    assert len(c.TAGS)==48
    raw_paths={str(c.SCANS[t]['mrd']) for t in c.TAGS}
    assert len(raw_paths)==48
    hashes={str(p.relative_to(c.ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [c.ROOT/'scanner/recon/bare_bones_recon_fse.py',
                      c.ROOT/'scanner/recon/effective_b.py',
                      c.ROOT/'scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl',
                      c.ROOT/'scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl']}
    result=dict(valid_scans=48, volume_slice_observations=len(rows),
                raw_paths_unique=48, reconstruction_shapes_pass=True,roi_mean_checks_pass=True,
                source_sha256=hashes)
    (out/'oct18_integration_audit.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
