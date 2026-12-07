"""Build provenance and simulation-entry contract for the new scanner version."""
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]


class BuildTests(unittest.TestCase):
    def test_built_sources_match_generator_and_paired_variant_contract(self):
        from examples.build_v184_ppl import generate_ppl,generate_newrf_ppl,generate_ppr,OUT
        source,_=generate_ppl()
        self.assertEqual(OUT.read_bytes(),source.replace('\n','\r\n').encode('latin-1'))
        paired=generate_newrf_ppl(source)
        pair_path=OUT.with_name(OUT.stem+'_newrf.ppl')
        self.assertEqual(pair_path.read_bytes(),paired.replace('\n','\r\n').encode('latin-1'))
        new=pair_path.read_text(encoding='latin-1')
        old=OUT.read_text(encoding='latin-1')
        self.assertIn('#use RF1 "g:\\J_Figger\\seqlib\\v184_exc90.seq" pf18',new)
        self.assertIn('#use RF1 "g:\\J_Figger\\seqlib\\v184_ref180.seq" pf19',new)
        self.assertIn('NEWSHAPE_MAC(18, pf18,"v184_exc90", 1332, 3000)',new)
        self.assertIn('"fixed 1","%d",1,1,1,1,rfnum;',new)
        self.assertIn('NEWSHAPE_MAC(19, pf19,"v184_ref180", 1332, 3000)',new)
        self.assertIn('if (rfnum!=1)',new)
        self.assertIn('\tint v184_rf90, v184_rf180;',new)
        self.assertIn('v184_rf90=18;',new)
        self.assertIn('v184_rf180=19;',new)
        self.assertIn('NEWSHAPE_SETUP(v184_rf90, p90_mul)',new)
        self.assertIn('NEWSHAPE_SETUP(v184_rf180, p180_mul)',new)
        self.assertEqual(new.count('NEWSHAPE_SETUP(v184_rf90, p90_mul)'),3)
        self.assertEqual(new.count('NEWSHAPE_SETUP(v184_rf180, p180_mul)'),2)
        self.assertNotIn('NEWSHAPE_SETUP(18, p90_mul)',new)
        self.assertNotIn('NEWSHAPE_SETUP(19, p180_mul)',new)
        self.assertNotIn('NEWSHAPE_SETUP(rfnum, p90_mul)',new)
        self.assertNotIn('NEWSHAPE_SETUP(rfnum, p180_mul)',new)
        self.assertLess(new.index('if (rfnum!=1)'),new.index('tsel90 = rf_length[rfnum];'))
        self.assertLess(new.index('v184_rf90=18;'),new.index('tsel90 = rf_length[rfnum];'))
        # The stock PPL remains the exact output of the original v1.84 builder.
        self.assertNotEqual(old,new)
        for phantom in (False,True):
            name=OUT.stem+('_phantom' if phantom else '')+'.ppr'
            self.assertEqual((OUT.parent/name).read_bytes(),generate_ppr(phantom=phantom).replace('\n','\r\n').encode('latin-1'))

    def test_legacy_generator_cannot_silently_simulate_v184_as_v16(self):
        from dwfse.generate import load_params,PPLAbort
        for suffix in ('','_newrf'):
            with self.assertRaisesRegex(PPLAbort,'actual PPL event mapper'):
                load_params(ROOT/f'scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84{suffix}.ppr')


if __name__=='__main__':unittest.main()
