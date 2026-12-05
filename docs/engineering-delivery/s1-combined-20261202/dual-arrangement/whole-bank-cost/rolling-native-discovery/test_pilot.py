import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pilot

class HeldPresetTest(unittest.TestCase):
    def test_b_lane_tape_and_mono_expectation(self):
        with patch.object(pilot,'voice_expectations',return_value={1:1}), patch.object(pilot,'files',return_value={}):
            spec = pilot.semantics('pro','cfg',Path('notused'),1,'b')
        self.assertEqual(spec['case'],'pchi-1')
        self.assertEqual(spec['programs'],[0,1])
        self.assertEqual(spec['object_command'],['0','2','2','1','1','85'])
        self.assertEqual(spec['voices'],1)
        self.assertEqual(spec['midi'].split(';'),[
            '4400:923058','4403:923458','4406:923758','4409:923b58','4412:923e58','4415:924158'])

    def test_out_of_range_preset_has_no_receipt_semantics(self):
        for preset in (0,907):
            with self.subTest(preset=preset), self.assertRaisesRegex(ValueError,'invalid held preset'):
                pilot.semantics('elite','cfg',Path('missing'),preset,'a')

    def test_reject_missing_and_contradictory_host_rows(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/'a.csv',Path(d)/'b.csv'
            a.write_text('program,held_voices\n'+''.join(f'{p},6\n' for p in range(1,907)))
            b.write_text(a.read_text().replace('827,6','827,1'))
            with self.assertRaisesRegex(ValueError,'divergent'):
                pilot.voice_expectations([a,b])
            b.write_text('program,held_voices\n1,1\n')
            with self.assertRaisesRegex(ValueError,'missing'):
                pilot.voice_expectations([a,b])

if __name__ == '__main__':
    unittest.main()
