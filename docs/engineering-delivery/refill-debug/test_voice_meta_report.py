import tempfile
import unittest
from pathlib import Path
from op_scope_receipt import ARTIFACTS
from voice_meta_report import summarize

class TestVoiceMeta(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.a,self.b=Path(t.name)/'a',Path(t.name)/'b'
        for p in (self.a,self.b):
            p.mkdir()
            for f in ARTIFACTS:
                (p/f).write_text(f)
        self.rows=('pc 42 1 02006d3a 0 0 0 0\n'
                   'voice-meta 42 1 1 00000000 00000001 3e800000 80000000 00000002\n'
                   'pc 44 1 02066a12 0 0 0 0\n')

    def check(self,s):
        (self.b/'run.log').write_text(s)
        return summarize(self.a,self.b)

    def test_tag_is_per_oscillator_not_preset(self):
        r=self.check(self.rows)
        a,b=r['oscillator_input_counts_by_lane_core']
        self.assertEqual((a['lane'],a['oscillator'],a['tag7_shape_inputs']),('B',1,1))
        self.assertEqual((b['lane'],b['oscillator'],b['tag7_shape_inputs']),('B',2,0))
        self.assertEqual(r['common_fallback_leaf_entries_by_core'],{'1':1})

    def test_requires_both_band_limiting_and_positive_fraction(self):
        for x in [self.rows.replace('00000002\n','00000000\n'), self.rows.replace('3e800000','00000000')]:
            r=self.check(x)
            self.assertEqual(r['oscillator_input_counts_by_lane_core'][0]['tag7_shape_inputs'],0)

    def test_fails_closed_on_missing_unknown_or_bad_shape(self):
        for x in [self.rows.replace('voice-meta ','not-meta '),
                  self.rows+'voice-meta-unknown-state 3 0 0\n',
                  self.rows.replace('00000000 00000001','00000005 00000001')]:
            with self.assertRaises(ValueError):
                self.check(x)

    def test_replay_parity_required(self):
        (self.b/'ram').write_text('different')
        with self.assertRaisesRegex(ValueError,'changed ram'):
            self.check(self.rows)

if __name__=='__main__':
    unittest.main()
