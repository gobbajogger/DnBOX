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

if __name__ == "__main__":
    unittest.main()
