import json
import struct
import tempfile
import unittest
from pathlib import Path
from strict_sram_gate import RAM_BASE, CRASH_MAGIC, check_run, plan

SY = {"_s1_hot_load":0x2001000,"_s1_hot_load_end":0x2001400,
      "_s1_hot_start":0x1c08000,"_s1_hot_limit":0x1c08400,
      "_s1_hot_controller_end":0x1c07ee0,"voice_run_generic":0x2001100,
      "fm1_crash":0x1c10100,"fm1_guard_ram_hi":0x1c10120,"s1_hot_delta":0x1c10124}

class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)
        (self.p/"symbols").write_text("".join(f"{v:x} T {k}\n" for k,v in SY.items()))
        (self.p/"dma.jsonl").write_text(json.dumps(dict(event="dma_epoch",reason="arm"))+"\n")
        (self.p/"run.log").write_text("pc 100 1 01c08100 0 0 0 0\n")
        self.b=bytearray(0x100000)
        self.store("s1_hot_delta",(SY["_s1_hot_start"]-SY["_s1_hot_load"])&0xffffffff)
        self.store("fm1_guard_ram_hi",SY["_s1_hot_controller_end"])

    def store(self,k,val,i=0):
        struct.pack_into("<I",self.b,SY[k]-RAM_BASE+4*i,val)
        (self.p/"ram").write_bytes(self.b)

    def test_accepts_only_observed_ram_execution(self):
        self.assertEqual(check_run(self.p,"voice_run_generic")["execution"],"sram")

    def test_rejects_flash_even_with_copy(self):
        self.store("s1_hot_delta",0)
        with self.assertRaisesRegex(ValueError,"no active SRAM alias"):
            check_run(self.p,"voice_run_generic")

    def test_rejects_missing_pc_witness(self):
        (self.p/"run.log").write_text("pc 100 1 02001100 0 0 0 0\n")
        with self.assertRaisesRegex(ValueError,"no live SRAM execution"):
            check_run(self.p,"voice_run_generic")

    def test_rejects_reboot_and_wrong_boundary(self):
        with (self.p/"dma.jsonl").open("a") as f:
            f.write(json.dumps(dict(event="dma_epoch",reason="reset"))+"\n")
        self.store("fm1_guard_ram_hi",0)
        self.store("fm1_crash",CRASH_MAGIC)
        self.store("fm1_crash",1,1)
        with self.assertRaisesRegex(ValueError,"uninterrupted arm.*crash count 1.*boundary not active"):
            check_run(self.p,"voice_run_generic")

    def test_rejects_source_not_in_permanent_copy(self):
        with self.assertRaisesRegex(ValueError,"not permanent"):
            plan(dict(SY,voice_run_generic=SY["_s1_hot_load_end"]),1,2,"voice_run_generic")

if __name__=="__main__":
    unittest.main()
