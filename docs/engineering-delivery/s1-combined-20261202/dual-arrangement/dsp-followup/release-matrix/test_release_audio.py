import unittest
from copy import deepcopy
from audio_parity import release_audio_failures
from audit import audit
from test_audio_parity import AudioParity

class ReleaseAudio(unittest.TestCase):
    def setUp(self):
        self.case=dict(case="held-827-827", model="pro", programs=[827,827],
                       duration_ms=8500,phase_ms=0,min_dma_scored_halves=600)
        fixture=AudioParity(); fixture.setUp()
        self.pin=fixture.ref
        self.rows=[dict(fixture.candidate,audio_parity=fixture.proof)]
        self.pins={"held-827-827":{"pro":fixture.ref}}
    def test_audio_incomplete(self):
        self.assertFalse(release_audio_failures([self.case],self.rows,self.pins))
        self.assertTrue(release_audio_failures([self.case],self.rows,{}))
        self.assertTrue(release_audio_failures([self.case],[],self.pins))
        self.assertTrue(release_audio_failures([dict(self.case,min_dma_scored_halves=700)],self.rows,self.pins))
    def test_structured_dual_required(self):
        a=dict(kind=2,status=1,program=827,roots=[48,52,55,59,62,65],
               active_voices=6,arp_on=0,room_on=1.,room_mix=.13,delay_on=1.,delay_mix=.055,pool_bytes=2152)
        load=dict(load_verified=True,lanes=[a,dict(a)],triggered_909_808=[11,11],loops=5,
                  peak_909_808_A_B_BREAK=[1,1,1,1,1])
        p=dict(elf_sha256_by_model=dict(pro="2"*64),runner_sha256="b"*64,
               fixture_sha256_by_case={"held-827-827":"a"*64})
        trial=dict(self.rows[0],peak_us=10809,load_verified=True,load_evidence=load)
        self.assertFalse(audit([self.case],p,[trial]))
        trial=deepcopy(trial)
        trial["load_evidence"]["lanes"][1]["delay_on"]=0
        self.assertTrue(audit([self.case],p,[trial]))
        trial.pop("load_evidence")
        self.assertTrue(audit([self.case],p,[trial]))
