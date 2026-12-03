import unittest
from matrix_coverage import audit

def row(model, case, mode, ms=8500, phase=0):
    return dict(model=model, case=case, mode=mode, duration_ms=ms, phase_ms=phase,
                programs=[656, 627], min_dma_scored_halves=600)

class MatrixCoverage(unittest.TestCase):
    def test_nominal_counts_do_not_claim_activity(self):
        got = audit([row(x, 'held-one', 'held') for x in ('elite','pro')], ['held-one'])
        self.assertEqual(got['paired_recipes'], 1)
        self.assertEqual(got['recipe_labels_not_activation']['held'], 2)
        self.assertFalse(got['native_activity_verified'])
        self.assertFalse(got['certifies_release'])

    def test_mismatched_board_fixtures_rejected(self):
        with self.assertRaisesRegex(ValueError, 'board fixtures disagree'):
            audit([row('elite','pair','held'),row('pro','pair','held',phase=5)], ['pair'])

    def test_duplicate_and_missing_board_rejected(self):
        with self.assertRaisesRegex(ValueError,'duplicate'):
            audit([row('elite','pair','held')]*2,['pair'])
        with self.assertRaisesRegex(ValueError,'both boards'):
            audit([row('elite','pair','held')],['pair'])

    def test_diagnostic_selection_cannot_include_unknown_recipe(self):
        with self.assertRaisesRegex(ValueError,'unknown'):
            audit([row(x,'one','held') for x in ('elite','pro')],['fake'])
