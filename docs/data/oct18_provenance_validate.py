"""Independent strict effective-b provenance checks and protected-source hash comparison."""
import hashlib
import json
from pathlib import Path
import numpy as np
import oct18_common as c
from bare_bones_recon_fse import read_diffusion
from effective_b import effective_b as build


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    baseline=json.loads((c.ROOT/'docs/data/oct18_integration_audit.json').read_text())['source_sha256']
    protected={name:dict(baseline=digest,current=sha(c.ROOT/name)) for name,digest in baseline.items()}
    assert all(r['baseline']==r['current'] for r in protected.values())
    rows=[]
    for tag in ['test02_stock_E8','test03_pair_E8','test7_nav2_stock','test6_CHESS_gauss7ms_mul51_stock']:
        b=c.effective_b(tag)
        p=c.protocol(tag)
        fresh=build(c.header(tag),read_diffusion(c.header(tag)),p['volumes'],p['pe_lines'],p['pe_order'],cache_dir=None)
        assert fresh['BMatrixSource']=='event-model-primary-pathway'
        assert np.allclose(fresh['BMatrix'],b['BMatrix'],rtol=0,atol=1e-10)
        m=b['BMatrixModel']
        assert b['BMatrixSource']=='event-model-primary-pathway'
        assert not b['BMatrixCalibrationApplied']
        assert m['Hashes']['PPL']==sha(m['PPL'])
        assert m['Hashes']['Protocol']==hashlib.sha256(c.header(tag).encode('latin-1')).hexdigest()
        for lib in m['RF1Library']['Libraries']:
            assert lib['SHA256']==sha(lib['Path'])==m['Hashes']['RF1'][lib['Alias']]
        tensor=np.asarray(b['BMatrix'])
        assert np.allclose(tensor[:,:3].sum(axis=1),b['EffectiveBValue'])
        assert b['BMatrixEcho']==1
        rows.append(dict(tag=tag,nominal=c.protocol(tag)['b_per_volume'],effective=b['EffectiveBValue'],
                         echo=b['BMatrixEcho'],source=b['BMatrixSource'],axes=b['BMatrixAxes'],
                         protocol_sha256=m['Hashes']['Protocol'],ppl_sha256=m['Hashes']['PPL'],
                         rf_library_hashes_checked=len(m['RF1Library']['Libraries']),
                         model_revision=m['ModelRevision'],cache_key=m['CacheKey'],
                         fresh_uncached_model_matches=True,
                         warnings=b['BMatrixWarnings']))
    report=dict(protected_source_hashes=protected,protected_sources_unchanged=True,
                effective_b_provenance=rows,
                caveat='Source model: primary instantaneous-RF pathway at k-space-center echo of first imaging shot; not full-volume average, mixed-pathway model, or measured calibration.')
    (c.ROOT/'runs/oct18_provenance_validation.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
