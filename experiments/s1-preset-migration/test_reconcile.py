# SPDX-License-Identifier: GPL-3.0-only
import unittest

from reconcile import reconcile, resolve


def preset(uid='same', name='Preset', value=0.0, bank='BankA'):
    return {'uid': uid, 'name': name, 'bank': bank, 'commands': [(4, value)],
            'app_settings': {'saveTuningWithPreset': False}}


class ReconcileTest(unittest.TestCase):
    def test_reorder_and_duplicate_prefers_original_bank(self):
        p = preset()
        other = preset(bank='Another')
        alias, old = reconcile([p], [other, p])
        self.assertEqual(alias, ((0, 1),))
        self.assertEqual(old, ())

    def test_similar_is_not_exact_and_init_is_not_a_fallback(self):
        a, b = preset(), preset(uid='other')
        alias, old = reconcile([a, b], [preset(value=-0.0), preset(uid='other', name='Changed')])
        self.assertEqual(alias, ((1, 0), (1, 1)))
        self.assertEqual(old, (a, b))
        self.assertIsNone(resolve(alias, 0, {}))
        with self.assertRaises(LookupError):
            resolve(alias, 1, {})
        with self.assertRaises(LookupError):
            resolve(alias, 2, {1: (a,)})
        self.assertEqual(resolve(alias, 2, {1: old}), b)
        for invalid in (-1, 3, 1000):
            with self.assertRaises(LookupError):
                resolve(alias, invalid, {1: old})

    def test_parameter_order_and_application_settings_are_identity(self):
        p = preset()
        p['commands'] = [(1, 0.5), (2, 0.75)]
        q = dict(p, commands=p['commands'][::-1])
        r = dict(p, app_settings={'saveTuningWithPreset': True})
        self.assertEqual(reconcile([p], [q, r]), (((1, 0),), (p,)))


if __name__ == '__main__':
    unittest.main()
