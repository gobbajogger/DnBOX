import io
import unittest
import costs


class Costs(unittest.TestCase):
    def test_sp_versus_voice_and_indirection(self):
        examples = {
            'r0 = [sp+32]': 'stack_load',
            'd[sp+32] = r1_r0': 'stack_store',
            '[sp+4] += r0': 'stack_rmw',
            '[--sp] = {rets,r4}': 'abi_frame',
            '{pc,r4} = [sp++]': 'abi_frame',
            'r1 = [r12+4]': 'direct_voice',
            'd[r12+48] = r5_r4': 'direct_voice',
            'sp += -76': 'indirect_or_nonmem',
            'r0 = sp+60': 'indirect_or_nonmem',
            '[r1+4] = r0': 'indirect_or_nonmem',
        }
        for op, expected in examples.items():
            self.assertEqual(costs.memkind(0, op), expected, op)
        self.assertEqual(costs.memkind(0x200731c, '[r1+4] = r0'), 'stack_store')

    def test_window_rejects_duplicate_and_missing(self):
        head, row = 'dnbox-op-window,1,3,1\n', 'dnbox-op-cost,0,1200,1,10\n'
        self.assertEqual(costs.read_ops(io.StringIO(head+row), (1,3,1)), {(0,0x1200):(1,10)})
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            costs.read_ops(io.StringIO(head+row+row), (1,3,1))
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            costs.read_ops(io.StringIO(head), (1,3,1))

    def test_relocates_hot_pc_and_never_double_counts(self):
        p = 0x20072a8
        source = 0x2000180
        hot = 0x1c08000
        rows = {(0,p-source+hot):(2,20), (0,p+4):(1,11),
                (0,0x2007df0):(1,11)}
        ins = {p:'r0 = [sp+4]', p+4:'[r12+4] = r1'}
        c = costs.summary(rows,ins,0x20070c6,0x2007df0,source,0x200c918,hot)[0]
        self.assertEqual(c['generic_total/all']['eighth_cycles'],31)
        self.assertEqual(c['envelope/stack_load']['eighth_cycles'],20)
        self.assertEqual(c['envelope/direct_voice']['eighth_cycles'],11)

    def test_whole_window_helper_bound_not_inclusive(self):
        rows = {(0,0x1210):(2,20), (0,0x1214):(1,11), (0,0x1215):(1,12)}
        syms = {'lfo10_code':(0x1200,0x15,'FUNC')}
        c = costs.leaf_upper_bounds(rows,syms,0,0,0)[0]
        self.assertEqual(c, {'lfo10_code':round(31/2880,4)})


if __name__ == '__main__':
    unittest.main()
