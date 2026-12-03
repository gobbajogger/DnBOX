import tempfile, unittest
from pathlib import Path
from tape import build
from observer import validate

class TapeTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.obj=Path(tmp.name)/"project.objects"
        self.obj.write_bytes(b"synthetic")

    def test_held_tail_route_and_balanced_ups(self):
        spec=build("held-tail",5,24000,"elite",[0,827],self.obj)
        events=spec["midi"].split(";")
        self.assertEqual(events[0],"4407:923058")
        self.assertEqual(len([e for e in events if ":82" in e]),12)
        self.assertEqual(len([e for e in events if ":92" in e]),12)
        self.assertIn("17507:924158",events)

    def test_authored_needs_two_lanes_and_long_duration(self):
        for programs, duration in (([0,900],24000),([900,900],10000)):
            with self.assertRaises(ValueError):
                build("authored-dual",0,duration,"pro",programs,self.obj)
        spec=build("authored-dual",0,24000,"pro",[900,900],self.obj)
        self.assertEqual(len(spec["midi"].split(";")),12)

    def test_authored_short_has_native_historical_same_time_input(self):
        spec=build("authored-dual",0,8500,"pro",[900,900],self.obj)
        self.assertEqual(spec["midi"].split(";")[:4],["4400:913058","4400:923058","4403:913458","4403:923458"])
        self.assertLess(spec["windows"][-1]["end_ms"],8500)

    def test_terminal_arp_hint_is_not_observer_proof(self):
        tape=build("authored-dual",0,24000,"pro",[900,900],self.obj)
        row=dict(midi_sha256=tape["midi_sha256"],tape_sha256="t",trace_sha256="n",
            programs=[900,900],model="pro",triggered_909_808=[11,11],loops=5,
            windows={w["name"]:dict(w,scored_halves=1,peak_refill_us=1,guard_activations=0,
                firmware_xruns=0,dma_failed_edges=0,concurrent_arrangement_spans=1,
                lanes=[dict(program=900,arp_enabled=True,peak_simultaneous_sounding=6,
                            arp_fired_snapshots=1)]*2) for w in tape["windows"]})
        with self.assertRaisesRegex(ValueError,"arp_backend_note_ons"):
            validate(tape,"t",row,"n",[dict(expected_sounding=6)]*2)

if __name__=="__main__": unittest.main()
