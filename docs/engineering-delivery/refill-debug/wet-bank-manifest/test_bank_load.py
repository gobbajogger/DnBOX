import unittest
from bank_load import actual_wet, first_full
# Native field schema from the callback observer. Gated note output, not MIDI input counts.
A='862/10/0/0/48:1;52:1;55:1;59:1;62:1;65:1//48;52;55;59;62;65/0/be7016dc:3d0c5371/bec0c423:3efb1111'
B=A.replace('862/', '636/',1)
class Coverage(unittest.TestCase):
    def test_uses_observed_patch_id_and_notes(self):
        self.assertTrue(actual_wet(A,863))
        self.assertFalse(actual_wet(A,637))
        self.assertFalse(actual_wet(A.replace(';65/0','/0'),863))
    def test_requires_signal_on_both_inserts_not_only_a_parameter(self):
        self.assertFalse(actual_wet(A.rsplit('/',1)[0]+'/00000000:80000000',863))
        self.assertFalse(actual_wet(A.replace('be7016dc:3d0c5371','00000000:00000000'),863))
    def test_guard_already_applied_is_not_full_load_but_end_of_callback_activation_is(self):
        guarded=('end', 30, 1, 512, 11300, 0, 1, 1, 0, 35, A, B)
        unmitigated=('end', 60, 2,1024, 11800, 1, 1, 0, 1, 55, A, B)
        self.assertIsNone(first_full([guarded],(863,637)))
        self.assertEqual(first_full([guarded,unmitigated],(863,637)),unmitigated)
    def test_swapped_input_is_not_correct_direction(self):
        row=('end', 60, 2,1024, 11800, 1, 1, 0, 1,55, B, A)
        self.assertIsNone(first_full([row],(863,637)))
        self.assertEqual(first_full([row],(637,863)),row)
if __name__=='__main__':unittest.main()
