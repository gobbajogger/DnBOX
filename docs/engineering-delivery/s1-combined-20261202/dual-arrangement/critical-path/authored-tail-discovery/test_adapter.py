import os, struct, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from adapter import exact_inputs, native_metrics
from tape import build

class AdapterTest(unittest.TestCase):
    def test_known_native_fixture_tapes_when_available(self):
        root=Path("/tmp/dnperf/inputs")
        cases=(("authored-dual",8500,[900,900],"p900-900-arptrial.objects"),
               ("authored-dual",24000,[900,900],"p900-900-arptrial.objects"),
               ("held-tail",24000,[827,0],"p827-chi.objects"))
        if not all((root/f).is_file() for _,_,_,f in cases):
            self.skipTest("native project seeds not attached")
        for mode,ms,programs,file in cases:
            tape=build(mode,0,ms,"pro",programs,root/file)
            self.assertEqual(tape["duration_ms"],ms)
            self.assertEqual(tape["fixture_file"],file)
            self.assertEqual(len(tape["project_object_sha256"]),64)

    def test_missing_observer_blocks_before_any_profile_stage(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"file"; f.write_text("{}")
            names=("DN_TAIL_TAPE","DN_TAIL_PROJECT","DN_TAIL_EXPECTATIONS","DN_TAIL_STAGE")
            with patch.dict(os.environ,{k:str(f) for k in names},clear=True):
                with self.assertRaisesRegex(KeyError,"DN_TAIL_OBSERVER"):
                    exact_inputs({},{})

    def test_pinned_symbol_data_not_receipt_guess(self):
        base=0x1c00000
        ram=struct.pack("<15I",0x44424731,671,10130,*([0]*10),1,42)
        syms=dict(x0x_dbg=(base,52),eng_guard_count=(base+52,4),audio_xruns=(base+56,4))
        self.assertEqual(native_metrics(ram,syms),dict(peak_us=10130,guard_activations=1,firmware_xruns=42))
        with self.assertRaisesRegex(ValueError,"invalid native symbol"):
            native_metrics(ram[:-1],syms)

if __name__=="__main__": unittest.main()
