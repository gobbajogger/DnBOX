# SPDX-License-Identifier: GPL-3.0-only
import unittest
from hashlib import sha256
from pathlib import Path
import sys

from sample_preflight import NEW, preflight

if __name__ == '__main__':
    SOURCE = Path(sys.argv.pop(1))
    sys.path.insert(0, str(SOURCE / 'tools'))
    import default_breaks
    import sampleio
    import x0x_slots

    class Preflight(unittest.TestCase):
        def setUp(self):
            self.lay = dict(count=3, size=32768,
                            slots=[dict(off=NEW[i][0], size=n)
                                   for i,n in enumerate((81920,122880,32768))])
            imgs = default_breaks.images()
            self.images = [imgs[1], imgs[2], None]

        def make(self):
            return x0x_slots.make_archive(self.lay, self.images, created='test')

        def check(self):
            b = self.make()
            return preflight(x0x_slots, b, sha256(b).hexdigest())

        def test_all_five(self):
            self.assertEqual(self.check(), [60237,50061,0])

        def test_refuses_oversized_existing_sample(self):
            h, data = sampleio.user_slot('Over', [([0]*133000,60,0,127)],44100,81920)
            self.images[0] = h.ljust(sampleio.SLOT_DATA_OFF,b'\xff')+data
            with self.assertRaisesRegex(ValueError, 'do not write firmware'):
                self.check()

        def test_refuses_unverified_backup_or_unknown_map(self):
            b = self.make()
            with self.assertRaisesRegex(ValueError, 'digest'):
                preflight(x0x_slots, b, 'bad')
            self.lay['slots'][0]['off'] += 4096
            with self.assertRaisesRegex(ValueError, 'unknown source flash location'):
                self.check()

    unittest.main(verbosity=2)
