import copy
import json
from pathlib import Path
import unittest
from fx_slack import reconcile

class Archive(unittest.TestCase):
    def setUp(self):
        self.summary=json.loads(Path('handoff-summary.json').read_bytes())
        self.rows=json.loads(Path('handoff-excerpt.json').read_bytes())

    def test_scoped_math(self):
        for suffix, target, expected in (("",340,362.186),("-406",406,242.624)):
            s=json.loads(Path(f'handoff{suffix}-summary.json').read_bytes())
            e=json.loads(Path(f'handoff{suffix}-excerpt.json').read_bytes())
            row=next(x for x in reconcile(s,e) if x['edge']==target)
            self.assertAlmostEqual(row['remaining_if_every_mailbox_interval_free_us'],expected,places=3)

    def test_reject_incomplete_or_wrong_worker(self):
        for mutation in ('missing','duplicate','wrong_callback','bad_frame_count'):
            with self.subTest(mutation=mutation):
                w=copy.deepcopy(self.rows)
                i=next(i for i,x in enumerate(w) if x['job']==1449 and x['store']=='1c3b300')
                if mutation=='missing':del w[i]
                elif mutation=='duplicate':w.insert(i,copy.deepcopy(w[i]))
                elif mutation=='wrong_callback':w[i]['render_half']+=1
                else:w[i]['fx_frames']-=1
                with self.assertRaises(AssertionError):
                    reconcile(self.summary,w)

if __name__=='__main__':
    unittest.main()
