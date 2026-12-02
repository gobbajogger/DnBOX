import unittest
from pathlib import Path
from projector import compare, project
class NativeProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path('/tmp/dnperf')
        cls.result=compare(cls.root)
    def test_clean_played_audio_only(self):
        result=self.result
        self.assertTrue(result["same_complete_dac"])
        for run in ("base","trial"):
            self.assertEqual(671,result[run]["dma_scored_halves"])
            self.assertEqual(673,result[run]["pcm_halves"])
            self.assertEqual(0,result[run]["dma_failed_edge_count"])
            self.assertEqual(0,result[run]["guard_activations"])
            self.assertEqual(0,result[run]["firmware_xruns"])
            self.assertEqual("b350728482c4fca2f2d610bb4be4ba5f5834f0517d415f84a62995977f9589ed",
                             result[run]["raw_pcm_sha256"])
    def test_nonquiescent_snapshots_fail_state(self):
        result=self.result
        self.assertFalse(result["same_partial_terminal_state"])
        self.assertFalse(result["callback_boundary_admissible"])
        self.assertEqual(1,result["base"]["in_audio"])
        self.assertEqual(1,result["trial"]["in_audio"])
        self.assertEqual(672,result["base"]["completed_callbacks"])
        self.assertTrue(result["differing_state_fields"])
        self.assertTrue(all(k.startswith("voice_slots[") for k in result["differing_state_fields"]))
    def test_projector_rejects_wrong_voice(self):
        p=self.root/"k0-packed-tag-pro-p827-chi"/"packedtag-0-8500"/"ram.bin"
        b=bytearray(p.read_bytes()[0x61e88:0x61e88+5344])
        project(b)
        b[840+100] = 17
        with self.assertRaisesRegex(ValueError,"roots"):
            project(b)
if __name__=="__main__":
    unittest.main()
