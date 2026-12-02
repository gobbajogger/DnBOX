import unittest
from copy import deepcopy
from audio_parity import trial_parity_ok, isolated_parity_ok, measure_artifacts

class AudioParity(unittest.TestCase):
    def setUp(self):
        self.pin = dict(case="held-827-827",model="pro",duration_ms=8500,phase_ms=0,
                        fixture_sha256="a"*64,runner_sha256="b"*64,
                        pcm_schema="dac-s16le-full-halves-v1",state_schema_sha256="c"*64)
        self.clean = dict(pcm_halves=671,pcm_sha256="d"*64,state_sha256="e"*64,
                          dma_sha256="f"*64,firmware_xruns=0,guard_activations=0,
                          dma_failed_edge_count=0,dma_refill_verified=True,
                          dma_scored_halves=669,witness_clock_hz=2880000000,
                          witness_end_tick=24480000000)
        self.ref = dict(self.pin, **self.clean, elf_sha256="1"*64,
                        kind="native-clean-v1", load_verified=True)
        self.candidate = dict(self.pin, **self.clean, elf_sha256="2"*64)
        self.proof = dict(kind="native-clean-v1", reference=self.ref)
    def test_real_artifacts_length_and_digests(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from hashlib import sha256
        with TemporaryDirectory(dir=Path(__file__).resolve().parent) as td:
            files=[Path(td)/k for k in ("dac","state","dma")]
            for path,data in zip(files,(b"x"*4096,b"native projection",b"strict trace")):
                path.write_bytes(data)
            r=measure_artifacts(*files)
            self.assertEqual(2,r["pcm_halves"])
            self.assertEqual(r["state_sha256"],sha256(b"native projection").hexdigest())
            files[0].write_bytes(b"x"*4095)
            with self.assertRaisesRegex(ValueError,"complete"):
                measure_artifacts(*files)
            files[0].write_bytes(b"x"*4096)
            files[1].write_bytes(b"")
            with self.assertRaisesRegex(ValueError,"empty"):
                measure_artifacts(*files)

    def test_clean_native(self):
        self.assertTrue(trial_parity_ok(self.candidate,self.proof,self.ref))
    def test_missing_or_unapproved(self):
        for proof,pin in [(None,self.ref),(True,self.ref),(self.proof,None),
                          (self.proof,dict(self.ref,elf_sha256="3"*64))]:
            self.assertFalse(trial_parity_ok(self.candidate,proof,pin))
    def test_corrupt_or_mismatched_native(self):
        for field,bad in [("firmware_xruns",1),("guard_activations",1),
             ("dma_failed_edge_count",1),("load_verified",False),("phase_ms",5),
             ("witness_end_tick",23000000000),("pcm_halves",670),
             ("pcm_sha256","1"*64),("state_sha256","1"*64),
             ("state_schema_sha256","1"*64),("runner_sha256","1"*64)]:
            with self.subTest(field=field):
                ref=dict(self.ref,**{field:bad})
                self.assertFalse(trial_parity_ok(self.candidate,dict(self.proof,reference=ref),ref))
    def test_no_same_image_or_alternate_representation(self):
        for change in (dict(elf_sha256="1"*64),dict(pcm_sha256=True),
                       dict(pcm_schema="wet-only"),dict(state_sha256=None),
                       dict(dma_fresh=True,guard_activations=1)):
            self.assertFalse(trial_parity_ok(dict(self.candidate,**change),self.proof,self.ref))
    def test_isolated_never_substitutes_native(self):
        isolated=dict(kind="isolated-deterministic-v1",
                      case="s1-dsp-pair-leaf",fixture_sha256="a"*64,
                      reference_executable_sha256="1"*64,candidate_executable_sha256="2"*64,
                      comparator_sha256="3"*64,state_schema_sha256="4"*64,
                      record_count=906,reference_pcm_sha256="5"*64,candidate_pcm_sha256="5"*64,
                      reference_state_sha256="6"*64,candidate_state_sha256="6"*64)
        self.assertTrue(isolated_parity_ok(isolated,deepcopy(isolated)))
        self.assertFalse(trial_parity_ok(self.candidate,isolated,self.ref))
        self.assertFalse(isolated_parity_ok(dict(isolated,record_count=1),isolated))
        self.assertFalse(isolated_parity_ok(dict(isolated,candidate_pcm_sha256="7"*64),
                                           dict(isolated,candidate_pcm_sha256="7"*64)))

if __name__=="__main__":
    unittest.main()
