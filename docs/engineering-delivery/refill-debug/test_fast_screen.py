import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from fast_screen import GateError, qualify_minute, prepare

K = {"model": "pro", "manifest_sha256": "a"*64,
     "common": {"transport": "b"*64, "firmware": "c"*64},
     "short": {"shot_ms":4580, "through_edge":324, "artifacts": {"forward_project": "d"*64, "mirror_project": "e"*64,
                              "forward_midi": "f"*64, "mirror_midi": "1"*64}}}
M = {"model": "pro", "effective_pins": {"kit_manifest_sha256": "a"*64},
     "firmware": {"baseline": "c"*64, "candidate": "2"*64},
     "orders": {key:{"project_sha256": K["short"]["artifacts"][key + "_project"],
                     "tapes_sha256":{"midi":K["short"]["artifacts"][key + "_midi"],"transport":"b"*64}}
                for key in ("forward","mirror")}}

class WorkflowTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / "verdict.json"
        self.case = json.loads(json.dumps(M))
        for order, row in self.case["orders"].items():
            for arm in ("baseline", "candidate"):
                label = order + "-" + arm
                (self.root/label).mkdir()
                row[arm] = {"run": label}
                self.capture(label)
        self.manifest.write_text(json.dumps(self.case))
        self.kit = Mock(return_value=K)

    def capture(self, label, *, tick=13_190_400_008, edge=324):
        rows = [{"event":"dma_witness","hz":2_880_000_000},
                {"event":"dma_edge","seq":edge},
                {"event":"dma_end","tick":tick}]
        (self.root/label/"dma.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows))

    def test_rejects_long_run_before_scoring(self):
        self.capture("forward-candidate", tick=172_800_000_000)
        scorer = Mock()
        with self.assertRaisesRegex(GateError,"shot duration"):
            qualify_minute("kit","assets",self.manifest,kit_check=self.kit,verdict_check=scorer)
        scorer.assert_not_called()

    def test_rejects_missing_target_edge_before_scoring(self):
        self.capture("forward-candidate", edge=323)
        scorer = Mock()
        with self.assertRaisesRegex(GateError,"target edge"):
            qualify_minute("kit","assets",self.manifest,kit_check=self.kit,verdict_check=scorer)
        scorer.assert_not_called()

    def test_prepare_negatives_block_even_if_kit_is_valid(self):
        bad = Mock(return_value={"decision":"reject_duplicate"})
        patch = self.root/"patch"
        brief = self.root/"brief"
        patch.write_text("patch")
        brief.write_text("{}")
        self.assertFalse(prepare("kit", "assets", "root", patch, brief,
                                 kit_check=self.kit, archive_check=bad)["ready_for_review"])
        bad.assert_called_once()

    def test_minute_requires_raw_verdict_and_binds_verified_kit(self):
        scorer = Mock(return_value={"status":"pass","authorize_minute":True})
        r = qualify_minute("kit","assets",self.manifest,kit_check=self.kit,verdict_check=scorer)
        self.assertTrue(r["authorize_minute"])
        self.assertFalse(r["zero_dropout_release"])
        scorer.assert_called_once_with(self.manifest)

    def test_one_wrong_mirror_midi_blocks_before_scoring(self):
        m = json.loads(json.dumps(self.case))
        m["orders"]["mirror"]["tapes_sha256"]["midi"] = "8"*64
        self.manifest.write_text(json.dumps(m))
        scorer = Mock()
        with self.assertRaisesRegex(GateError,"mirror input mismatch"):
            qualify_minute("kit","assets",self.manifest,kit_check=self.kit,verdict_check=scorer)
        scorer.assert_not_called()

    def test_unauthorized_minute_after_valid_failure(self):
        scorer = Mock(return_value={"status":"fail","authorize_minute":False})
        self.assertFalse(qualify_minute("kit","assets",self.manifest,kit_check=self.kit,
                                       verdict_check=scorer)["authorize_minute"])
