import unittest
from fixture import compose, validate_voice, TICK, INITIAL, EDGES, ROOTS, UI
import copy

KEYS = "3550:SEQ PLAY,3600:SEQ PLAY^," + ",".join(f"{t}:{k},{t+60}:{k}^" for k,t,_ in UI)
from pathlib import Path
USB = Path(__file__).with_name("usb-source.txt").read_text().strip()
TRANS = ";".join(INITIAL+EDGES)

def observations():
    before = [[(p,1) for p in ROOTS] for _ in range(2)]
    rows = [(t*TICK,before) for t in list(range(4550,4560))+list(range(7600,7610))]
    for off,on,lane,p in ((5650,5746,0,48),(6250,6346,1,52),(6900,6996,0,65),(7350,7446,1,59)):
        release=copy.deepcopy(before)
        release[lane][ROOTS.index(p)]=(p,2)
        rows.extend([(off*TICK,release),(on*TICK,before)])
    return sorted(rows)

class Fixture(unittest.TestCase):
    def test_exact_once(self):
        f=compose(KEYS,USB,TRANS)
        self.assertEqual(f['keys'].count('3550:SEQ PLAY'),1)
        self.assertEqual(len(f['usb'].split(';')),43)
        self.assertEqual(f['usb'].split(';')[:12],list(INITIAL))
    def test_duplicate_play_rejected(self):
        with self.assertRaises(ValueError): compose(KEYS+',3550:SEQ PLAY',USB,TRANS)
    def test_duplicate_extra_initial_midi_rejected(self):
        with self.assertRaises(ValueError): compose(KEYS,USB+';'+INITIAL[0],TRANS)
        with self.assertRaises(ValueError): compose(KEYS,USB,TRANS+';'+INITIAL[0])
    def test_four_real_stage_edges_same_slot(self):
        self.assertEqual(len(validate_voice(observations())['voice_stage_transitions']),4)
    def test_wrong_slot_or_wrong_lane_not_accepted(self):
        for lane in (0,1):
            rows=observations()
            i=next(i for i,r in enumerate(rows) if r[0]==5746*TICK)
            lanes=copy.deepcopy(rows[i][1])
            lanes[lane][0],lanes[lane][1]=lanes[lane][1],lanes[lane][0]
            rows[i]=(rows[i][0],lanes)
            with self.assertRaisesRegex(ValueError,'same-owner'): validate_voice(rows)
    def test_stage2_on_wrong_lane_does_not_substitute(self):
        rows=observations()
        i=next(i for i,r in enumerate(rows) if r[0]==5650*TICK)
        rows[i]=(rows[i][0],rows[i][1][::-1])
        with self.assertRaisesRegex(ValueError,'same-owner'): validate_voice(rows)

if __name__=='__main__': unittest.main()
