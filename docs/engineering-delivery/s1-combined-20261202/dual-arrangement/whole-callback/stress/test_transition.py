import unittest
from transition import ROOTS, EDGES, CLOCK_TICKS_PER_MS, fixtures, verify
class Proof(unittest.TestCase):
    def test_exact_owner_midi(self):
        events=fixtures()["midi"].split(";")
        self.assertEqual(len(events),20)
        self.assertIn("5650:813000",events)
        self.assertIn("5746:913058",events)
    def test_both_tranches_and_native_release_required(self):
        roots=dict.fromkeys(ROOTS,1)
        row=lambda ms,a=roots,b=roots:(ms*CLOCK_TICKS_PER_MS,[a,b])
        evidence=[row(t) for t in range(4550,4850,25)]+[row(t) for t in range(7600,7900,25)]
        with self.assertRaisesRegex(ValueError,"missing native"):
            verify(evidence)
        for lane,p,off,on in EDGES:
            release={**roots,p:2}
            evidence += [row(off+20,release,roots) if lane==0 else row(off+20,roots,release),row(on+20)]
        self.assertEqual(len(verify(evidence)["voice_stage_transitions"]),4)
if __name__=="__main__": unittest.main()
