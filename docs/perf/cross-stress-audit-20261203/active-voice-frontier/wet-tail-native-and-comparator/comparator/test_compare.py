import copy
import json
import os
import unittest
from pathlib import Path
from compare import SCHEMA, compare, witness
from tag33 import adapt

class Logical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        q=Path(os.environ["TAG33_FIXTURE"])
        ar, br=(q/(v+"-hard") for v in ("fallback","observe"))
        cls.ld=witness(ar/"run/dma.jsonl.gz")
        cls.rd=witness(br/"run/dma.jsonl.gz")
        cls.l=adapt(ar,"fallback")
        cls.r=adapt(br,"observe")
        cls.left_score=json.loads((ar/"score.json").read_text())["dma"]
        cls.right_score=json.loads((br/"score.json").read_text())["dma"]
        cls.back=json.loads((q/"matched-onsets-scored.json").read_text())

    def query(self,l=None,r=None):
        return compare(self.l if l is None else l,self.r if r is None else r,self.ld,self.rd)

    def test_all_retained_report_pairs(self):
        z={row["cursor"]:row for row in self.query()["results"]}
        for e, known in self.back.items():
            key=known["fallback"]["logical"][0]
            row=z[key]
            expected="matched_fingerprints" if all(known["logical_state_equal"]) else "state_signature_drift"
            self.assertEqual(expected,row["status"],e)
            self.assertEqual(known["fallback"]["starting_edge"]+1,row["left"][0]["physical"]["attempted_edge"])
            self.assertEqual(known["shortcut"]["starting_edge"]+1,row["right"][0]["physical"]["attempted_edge"])
            if expected!="matched_fingerprints": continue
            self.assertAlmostEqual(known["delta_final_B_us"],row["timing_delta_us"]["stage4_tick"][-1],places=2)
            self.assertAlmostEqual(known["delta_second_emit_us"],row["timing_delta_us"]["emit"][-1],places=2)

    def one(self):
        cur=self.back["410"]["fallback"]["logical"][0]
        l,r=copy.deepcopy((self.l,self.r))
        for side in (l,r): side["callbacks"]=[z for z in side["callbacks"] if z["spans"] and z["spans"][0]["cursor"]==cur]
        return l,r

    def test_missing_marker(self):
        l,r=self.one(); r["callbacks"][0]["spans"][1]["stage4_tick"]=None
        self.assertEqual("incomplete_observation",self.query(l,r)["results"][0]["status"])

    def test_repeat_even_if_hash_differs(self):
        l,r=self.one(); d=copy.deepcopy(r["callbacks"][0]); d["id"]="repeated"
        d["spans"][0]["signatures"]["seq"]="invalidated"
        r["callbacks"].append(d)
        self.assertEqual("ambiguous_repeated_cursor",self.query(l,r)["results"][0]["status"])

    def test_geometry(self):
        l,r=self.one(); p=r["callbacks"][0]["spans"]
        p[1]["frames"]+=1; p[2]["cursor"]+=1; p[2]["frames"]-=1
        self.assertEqual("logical_geometry_drift",self.query(l,r)["results"][0]["status"])

    def test_separate_overlap_and_dropped_observation(self):
        l,r=self.one(); r["callbacks"][0]["spans"].pop(0)
        self.assertEqual("partial_unmatched_overlap", self.query(l,r)["results"][0]["status"])
        r["callbacks"].clear()
        self.assertEqual("unmatched_observation", self.query(l,r)["results"][0]["status"])

    def test_optional_fifo_and_signature_domain(self):
        l,r=self.one()
        a,b=(v["callbacks"][0]["spans"][0] for v in (l,r))
        a["fifo"],b["fifo"]={"mi":0},{"mi":1}
        self.assertEqual("fifo_metadata_drift",self.query(l,r)["results"][0]["status"])
        b["signatures"]["seq"]="changed"
        ans=self.query(l,r)["results"][0]
        self.assertEqual("state_signature_drift",ans["status"])
        self.assertEqual(["seq"],ans["signature_differences"][0]["fields"])
        r["signature_scheme"]="wrong"
        with self.assertRaisesRegex(ValueError,"signature_scheme"): self.query(l,r)

    def test_dma_scorer_exact_agreement(self):
        self.assertEqual(self.left_score["failed_edges"],self.ld["failed_edges"])
        self.assertEqual(self.right_score["failed_edges"],self.rd["failed_edges"])

    def test_witness_is_bound(self):
        l,r=self.one(); r["dma_sha256"]="different"
        with self.assertRaisesRegex(ValueError,"not bound"): self.query(l,r)

    def test_physical_drift_and_censoring(self):
        l,r=self.one()
        ans=self.query(l,r)["results"][0]
        self.assertEqual("matched_fingerprints",ans["status"])
        self.assertEqual(-37,ans["physical_edge_delta"])
        self.assertTrue(ans["physical_drift"])
        self.assertTrue(ans["left"][0]["physical"]["attempt_witness"]["failed"])
        self.assertTrue(ans["right"][0]["physical"]["attempt_witness"]["failed"])

if __name__=="__main__": unittest.main()
