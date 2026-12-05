import hashlib,json,struct,unittest,zlib
from pathlib import Path
from audit import audit,WET_PAIR_CASES
from native_load_profiles import verify_project_seed

class SustainedFactoryMixedPairTest(unittest.TestCase):
    def setUp(self):
        self.cases=json.loads(Path("known-cases.json").read_bytes())[178:182]
        self.pins=dict(elf_sha256_by_model={"elite":"a"*64,"pro":"b"*64},
            runner_sha256="c"*64,fixture_sha256_by_case={x["case"]:"d"*64 for x in self.cases})
        self.rows=[]
        for c in self.cases:
            e=dict(load_verified=True,loops=5,triggered_909_808=[11,11],
                   peak_909_808_A_B_BREAK=[1]*5,seed_nor_sha256="e"*64,project_object_sha256=c["project_object_sha256"])
            e["lanes"]=[dict(program=p,kind=2,status=1,arp_on=0,pool_bytes=2152,
              roots=[48,52,55,59,62,65],active_voices=6,room_on=1,delay_on=int(p==656),
              room_mix={656:1.,627:.775}[p],delay_mix={656:.11,627:.755}[p]) for p in c["programs"]]
            self.rows.append(dict(c,load_evidence=e,load_verified=True,dma_refill_verified=True,
                peak_us=10809,guard_activations=0,firmware_xruns=0,dma_failed_edge_count=0,
                dma_scored_halves=1950,witness_clock_hz=2880000000,witness_end_tick=69120000000,
                elf_sha256=self.pins["elf_sha256_by_model"][c["model"]],runner_sha256="c"*64,
                fixture_sha256="d"*64))
    def test_preserve_and_require_all_four(self):
        base=Path("/tmp/dnperf/dnbox-heavy-coverage-worker/matrix-178/known-cases.json")
        if base.is_file():
            original=json.loads(base.read_bytes())
            current=json.loads(Path("known-cases.json").read_bytes())
            self.assertGreaterEqual(len(current),178)
            self.assertEqual(original,current[:178])
        self.assertFalse(audit(self.cases,self.pins,self.rows))
        self.assertEqual(audit(self.cases,self.pins,self.rows[:-1])[0][-1],"missing")
    def test_no_missing_dry_wrong_order_or_wrong_project(self):
        row=self.rows[0];e=row["load_evidence"]
        for bad in (None,dict(e,seed_nor_sha256=None),dict(e,project_object_sha256=self.cases[-1]["project_object_sha256"]),
                 dict(e,lanes=list(reversed(e["lanes"]))),
                 dict(e,lanes=[dict(e["lanes"][0],delay_on=0),e["lanes"][1]]),
                 dict(e,lanes=[e["lanes"][0],dict(e["lanes"][1],delay_on=1)]),
                 dict(e,lanes=[dict(e["lanes"][0],room_on=0),e["lanes"][1]]),
                 dict(e,lanes=[dict(e["lanes"][0],roots=[48,52]),e["lanes"][1]]),
                 dict(e,lanes=[dict(e["lanes"][0],active_voices=8),e["lanes"][1]]),
                 dict(e,loops=4)):
            with self.subTest(bad=bad):
                problem=audit(self.cases,self.pins,[dict(row,load_evidence=bad),*self.rows[1:]])
                self.assertEqual(len(problem),1)
                self.assertIn("load evidence",problem[0][-1])
    def test_wrong_order_cannot_be_relabeled_in_manifest(self):
        c=self.cases[0]
        bad=dict(c,programs=list(reversed(c["programs"])))
        failures=audit([bad,*self.cases[1:]],self.pins,self.rows)
        self.assertIn("wet pair manifest identity",failures[0][-1])
    def test_short_recipe_or_wrong_phase_cannot_qualify(self):
        for fields,problem in (
                (dict(duration_ms=8500),"duration_ms"),
                (dict(phase_ms=0),"phase_ms"),
                (dict(dma_scored_halves=669),"dma coverage"),
                (dict(witness_end_tick=24480000000),"truncated witness"),
                (dict(fixture_sha256="e"*64),"fixture_sha256")):
            with self.subTest(fields=fields):
                rows=[dict(self.rows[0],**fields),*self.rows[1:]]
                rejected=audit(self.cases,self.pins,rows)
                self.assertEqual(len(rejected),1)
                self.assertIn(problem,rejected[0][-1])

if __name__=="__main__": unittest.main()
