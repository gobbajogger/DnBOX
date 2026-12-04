import tempfile
import unittest
from pathlib import Path

from op_scope_receipt import ARTIFACTS, receipt


class BenchmarkReceiptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        self.baseline, self.observed, self.elf = d/'a', d/'b', d/'elf'
        self.elf.write_bytes(b'fixed-elf')
        for p in (self.baseline, self.observed):
            p.mkdir()
            for name in ARTIFACTS:
                (p/name).write_bytes(name.encode())
        self.valid = ('pc 15 1 02006d3a 0 0 0 0\n'
                      'span 1 02006d3a 15 100 4040 8 1 1\n'
                      'op-scope 1 2\n'
                      'op-charge 02006d3a 1 4020\n'
                      'op-charge 02006d3c 1 11\n')

    def run_receipt(self, contents):
        (self.observed/'run.log').write_text(contents)
        return receipt(self.baseline, self.observed, self.elf, 10, 105, 0x02006d3a, 1)

    def test_accepts_complete_and_reconciled(self):
        r = self.run_receipt(self.valid)
        self.assertEqual((1, 4040, 8, 4031, 1),
                         tuple(r[k] for k in ('calls','service_ticks','xip_ticks','base_op_ticks','boundary_residual_ticks')))

    def test_accepts_same_global_slice_tick(self):
        r = self.run_receipt(self.valid.replace("15 100 4040", "15 15 4040"))
        self.assertEqual(r["service_ticks"],4040)

    def test_rejects_replay_difference(self):
        (self.observed/'pcm.raw').write_bytes(b'different')
        with self.assertRaisesRegex(ValueError, 'pcm.raw'):
            self.run_receipt(self.valid)

    def test_rejects_wrong_scope(self):
        for s in ('span-overlap 1 02006d3a 16\n', 'op-charge 02006d3a 1 11\n', 'op-scope 1 2\n'):
            with self.subTest(s=s), self.assertRaises(ValueError):
                self.run_receipt(self.valid+s)

    def test_rejects_partial_and_unreconciled(self):
        with self.assertRaisesRegex(ValueError, 'partial or invalid'):
            self.run_receipt(self.valid.replace('15 100 4040', '15 106 40'))
        with self.assertRaisesRegex(ValueError, 'does not reconcile'):
            self.run_receipt(self.valid.replace(' 4040 8 1', ' 4080 8 1'))

    def test_rejects_missing_entry_or_return(self):
        with self.assertRaisesRegex(ValueError,'entry witness'):
            self.run_receipt(self.valid.replace('pc 15','pc 16'))
        with self.assertRaisesRegex(ValueError,'number of scopes'):
            self.run_receipt('\n'.join(s for s in self.valid.splitlines() if not s.startswith('span ')))
