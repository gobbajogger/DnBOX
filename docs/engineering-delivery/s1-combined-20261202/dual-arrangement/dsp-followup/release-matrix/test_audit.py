import json
import unittest
from pathlib import Path
from audit import audit

class Audit(unittest.TestCase):
    def setUp(self):
        self.keys = [dict(case="p627-chi",model=m,duration_ms=8500,phase_ms=0,
                          min_dma_scored_halves=600) for m in ("elite","pro")]
        self.pins = dict(elf_sha256_by_model={"elite":"a"*64,"pro":"b"*64},
                         fixture_sha256_by_case={"p627-chi":"c"*64},runner_sha256="d"*64)
        self.rows = [dict(k,elf_sha256=self.pins["elf_sha256_by_model"][k["model"]],
                          runner_sha256="d"*64,fixture_sha256="c"*64,
                          load_verified=True,dma_refill_verified=True,dma_scored_halves=671,
                          witness_clock_hz=2880000000,witness_end_tick=24480000000,
                          dma_failed_edge_count=0,firmware_xruns=0,guard_activations=0,
                          peak_us=10809) for k in self.keys]
    def test_complete(self):
        self.assertFalse(audit(self.keys,self.pins,self.rows))
    def test_missing_duplicate(self):
        self.assertEqual(1,len(audit(self.keys,self.pins,self.rows[:1])))
        self.assertEqual(2,len(audit(self.keys,self.pins,self.rows[:1]*2)))
    def test_every_dimension(self):
        for field, val in [("peak_us",10810),("guard_activations",1),("dma_failed_edge_count",1),
                           ("firmware_xruns",1),("load_verified",False),("dma_refill_verified",False),
                           ("dma_scored_halves",589),("witness_end_tick",23000000000),("witness_clock_hz",1),("phase_ms",5),("duration_ms",24000),
                           ("runner_sha256","e"*64),("elf_sha256","e"*64),("fixture_sha256","e"*64)]:
            with self.subTest(field=field):
                self.assertEqual(1,len(audit(self.keys,self.pins,self.rows[:1]+[dict(self.rows[1],**{field:val})])))

    def test_selected_idle_load_receipt_is_distinct(self):
        wet = dict(arp_on=0,room_on=1.,room_mix=0.13,delay_on=1.,delay_mix=0.055,pool_bytes=2152)
        load = dict(lanes=[
            dict(kind=2,status=1,program=827,roots=[48,52,55,59,62,65],active_voices=6,**wet),
            dict(kind=2,status=1,program=827,roots=[],active_voices=0,**wet)],
            peak_909_808_A_B_BREAK=[28330,24692,2303,0,28672],
            triggered_909_808=[11,11],loops=5,load_verified=True)
        want = [dict(self.keys[0],load_profile="s1-twin-selected-idle-b",
                     programs=[827,827])]
        receipt = dict(self.rows[0],load_evidence=load)
        self.assertFalse(audit(want,self.pins,[receipt]))
        for bad in [
            dict(receipt,load_evidence=None),
            *(dict(receipt,load_evidence=dict(load,lanes=[load["lanes"][0],
                 dict(load["lanes"][1],**{field:value})]))
              for field,value in [("program",826),("program",828),("active_voices",1),
                                  ("room_on",0),("delay_on",0),("pool_bytes",0),("arp_on",1)]),
            dict(receipt,load_evidence=dict(load,lanes=[load["lanes"][0],
                                                        dict(load["lanes"][1],kind=1)])),
            dict(receipt,load_evidence=dict(load,lanes=[load["lanes"][0],
                                                        dict(load["lanes"][1],status=0)])),
            dict(receipt,load_evidence=dict(load,lanes=[load["lanes"][0],load["lanes"][0]])),
            dict(receipt,load_evidence=dict(load,peak_909_808_A_B_BREAK=[1,1,1,1,1])),
            dict(receipt,load_evidence=dict(load,peak_909_808_A_B_BREAK=[1,1,0,0,1])),
            dict(receipt,load_evidence=dict(load,triggered_909_808=[10,11])),
            dict(receipt,load_evidence=dict(load,loops=4)),
        ]:
            self.assertEqual(audit(want,self.pins,[bad]),
                             [("p627-chi","elite","s1-twin-selected-idle-b load evidence")])
        pins = dict(self.pins,fixture_sha256_by_case={})
        self.assertEqual(audit(want,pins,[receipt]),
                         [("p627-chi","elite","fixture_sha256")])

    def test_wet_627_does_not_admit_factory_delay_off_or_silent_chicago(self):
        load = dict(lanes=[
            dict(kind=2,status=1,program=627,roots=[48,52,55,59,62,65],
                 active_voices=6,arp_on=0,room_on=1.,room_mix=0.775,
                 delay_on=1.,delay_mix=0.755,pool_bytes=2152),
            dict(kind=0,status=1)],
            peak_909_808_A_B_BREAK=[28672,25237,8920,7229,28672],
            triggered_909_808=[11,11],loops=5,load_verified=True)
        want=[dict(self.keys[0],load_profile="s1-627-wet-chicago",programs=[627,0])]
        receipt=dict(self.rows[0],load_evidence=load)
        self.assertFalse(audit(want,self.pins,[receipt]))
        for field,value in (("program",626),("program",628),("delay_on",0),("room_on",0),
                            ("delay_mix",0),("room_mix",0),("active_voices",5)):
            bad=dict(load,lanes=[dict(load["lanes"][0],**{field:value}),load["lanes"][1]])
            self.assertEqual(audit(want,self.pins,[dict(receipt,load_evidence=bad)]),
                             [("p627-chi","elite","s1-627-wet-chicago load evidence")])
        bad=dict(load,peak_909_808_A_B_BREAK=[1,1,1,0,1])
        self.assertEqual(audit(want,self.pins,[dict(receipt,load_evidence=bad)]),
                         [("p627-chi","elite","s1-627-wet-chicago load evidence")])

class Manifest(unittest.TestCase):
    def test_previously_missed_heavy_variants(self):
        rows = json.loads(Path(__file__).with_name("known-cases.json").read_text())
        keyed = {(x["case"], x["model"]):x for x in rows}
        self.assertEqual(len(rows), len(keyed))
        for m in ("elite", "pro"):
            for c, mode, programs, duration, phase in (
                ("held-867-900", "six held per lane", [867,900], 8500, 0),
                ("held-607-518-long-phase5", "six held per lane", [607,518], 24000, 5),
                ("held-607-518-six-long-phase5", "three held per lane", [607,518], 24000, 5),
                ("pchi-827", "Chicago + six held", [0,827], 8500, 0),
                ("held-607-518-six-long-phase0", "three held per lane", [607,518], 24000, 0),
                ("held-867-460-six", "three held per lane", [867,460], 8500, 0),
            ):
                with self.subTest(case=c, model=m):
                    row = keyed[(c,m)]
                    self.assertEqual((mode,programs,duration,phase),
                        tuple(row[k] for k in ("mode","programs","duration_ms","phase_ms")))

    def test_sustained_phase5_heavy_regressions(self):
        rows = json.loads(Path(__file__).with_name("known-cases.json").read_text())
        keyed = {(row["case"], row["model"]): row for row in rows}
        self.assertEqual(len(rows), len(keyed))
        for model in ("elite", "pro"):
            for case, mode, programs in (
                ("held-657-900-long-phase5", "six held per lane", [657, 900]),
                ("p827-chi-long-phase5", "six held + Chicago", [827, 0]),
            ):
                with self.subTest(case=case, model=model):
                    self.assertEqual(keyed.get((case, model)), dict(
                        case=case, model=model, mode=mode, programs=programs,
                        duration_ms=24000, phase_ms=5, min_dma_scored_halves=1950))

    def test_twin_827_regressions(self):
        rows = json.loads(Path(__file__).with_name("known-cases.json").read_text())
        keyed = {(row["case"],row["model"]): row for row in rows}
        self.assertEqual(len(rows),len(keyed))
        for model in ("elite","pro"):
            self.assertEqual(keyed.get(("p827-827-idle-b",model)),dict(
                case="p827-827-idle-b",model=model,mode="six held on A; B selected-idle",
                programs=[827,827],duration_ms=8500,phase_ms=0,min_dma_scored_halves=600,
                load_profile="s1-twin-selected-idle-b"))
            self.assertEqual(keyed.get(("held-827-827-long-phase5",model)),dict(
                case="held-827-827-long-phase5",model=model,mode="six held per lane",
                programs=[827,827],duration_ms=24000,phase_ms=5,min_dma_scored_halves=1950))

    def test_wet_627_workload_present_on_both_boards(self):
        rows = json.loads(Path(__file__).with_name("known-cases.json").read_text())
        keyed = {(row["case"],row["model"]): row for row in rows}
        for model in ("elite","pro"):
            self.assertEqual(keyed.get(("p627-wet-chi",model)),dict(
                case="p627-wet-chi",model=model,mode="six held + Chicago; saved Delay and Room on",
                programs=[627,0],duration_ms=8500,phase_ms=0,min_dma_scored_halves=600,
                load_profile="s1-627-wet-chicago"))
            self.assertNotIn("load_profile",keyed[("p627-chi",model)])

if __name__ == "__main__":
    unittest.main()
