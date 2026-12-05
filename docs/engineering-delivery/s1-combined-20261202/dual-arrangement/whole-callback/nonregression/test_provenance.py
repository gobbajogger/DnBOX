import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from provenance import validate

class CallbackEvidence(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p=Path(t.name)
        self.paths={k:self.p/k for k in ("elf","fixture","runner","dma","pcm")}
        for k in ("elf","fixture","runner"):
            self.paths[k].write_bytes(k.encode())
        self.paths["pcm"].write_bytes(bytes(8192))
        self.trace=[dict(event="dma_witness",hz=2880000000,abuf_address=0x1000,bank_bytes=4096),
                    dict(event="dma_epoch",epoch=1,tick=100,address=0x1000,words=1024,enabled=True,reason="arm",geometry_ok=True,trace_gap=False)]
        for seq in range(1,5):
            s=100+seq*33423360
            bank=seq%2
            self.trace.append(dict(event="dma_edge",epoch=1,seq=seq,scheduled_tick=s,observed_tick=s+40,
                active_half=bank,active_address=0x1000+4096*bank,geometry_ok=True,trace_gap=False,
                covered_bytes=4096,first_write_tick=s-10000000,last_write_tick=s-8000000))
        self.trace.append(dict(event="dma_end",epoch=1,edges=4,tick=140000000,last_seq=4,trace_gap=False))
        self.paths["dma"].write_text("".join(json.dumps(x)+"\n" for x in self.trace))
        self.expected={k+"_sha256":hashlib.sha256(f.read_bytes()).hexdigest() for k,f in self.paths.items()}
        self.timing=dict(binding={**self.expected,"arm":self.trace[1]},scored_callbacks=[])
        for e in (3,4):
            d=self.trace[e+1];start=self.trace[e]["observed_tick"]+400
            self.timing["scored_callbacks"].append(dict(edge=e,scheduled_tick=d["scheduled_tick"],
                observed_tick=d["observed_tick"],bank=d["active_half"],bank_address=d["active_address"],
                irq_ordinal=e-2,open_tick=start,close_tick=start+28800000,render_us=10000,
                guard_activations=0,firmware_xruns=0))
    def test_accept_exact_and_permit_late_close(self):
        r=self.timing["scored_callbacks"][0]
        r["close_tick"]=r["observed_tick"]+2880
        r["render_us"]=(r["close_tick"]-r["open_tick"])//2880
        future=self.timing["scored_callbacks"][1]
        future["open_tick"]=r["close_tick"]+1
        future["render_us"]=(future["close_tick"]-future["open_tick"])//2880
        self.assertEqual(validate(self.timing,self.paths,self.expected,failed_edges={3})[0]["edge"],3)
    def test_reject_transplanted_raw_pcm_while_quantities_match(self):
        self.paths["pcm"].write_bytes(bytes([1])*8192)
        with self.assertRaisesRegex(ValueError,"pcm"):
            validate(self.timing,self.paths,self.expected,failed_edges=set())
    def test_require_all_pins_and_every_witness_field(self):
        for k in ("arm","elf_sha256","fixture_sha256","runner_sha256","dma_sha256","pcm_sha256"):
            x=copy.deepcopy(self.timing);x["binding"].pop(k)
            with self.assertRaises(ValueError):validate(x,self.paths,self.expected,failed_edges=set())
        for k in ("observed_tick","scheduled_tick","bank","bank_address","irq_ordinal","open_tick","close_tick","render_us"):
            x=copy.deepcopy(self.timing);x["scored_callbacks"][0][k]+=(-1 if k in ("open_tick","close_tick") else 1)*(
                30000000 if k=="open_tick" else 1)
            with self.subTest(k=k), self.assertRaises(ValueError):validate(x,self.paths,self.expected,failed_edges=set())
    def test_reject_missing_callback_even_when_dma_failed(self):
        self.timing["scored_callbacks"].pop(0)
        with self.assertRaisesRegex(ValueError,"callback coverage"):
            validate(self.timing,self.paths,self.expected,failed_edges={3})
    def test_reject_overlap_and_missing_bound_writes(self):
        x=copy.deepcopy(self.timing);a,b=x["scored_callbacks"]
        a["close_tick"]=b["open_tick"]+1
        a["render_us"]=(a["close_tick"]-a["open_tick"])//2880
        with self.assertRaises(ValueError):validate(x,self.paths,self.expected,failed_edges={3})
        x=copy.deepcopy(self.timing);a=x["scored_callbacks"][0]
        a["close_tick"]=self.trace[4]["first_write_tick"]-1
        a["render_us"]=(a["close_tick"]-a["open_tick"])//2880
        with self.assertRaisesRegex(ValueError,"enclose observed bank writes"):
            validate(x,self.paths,self.expected,failed_edges=set())
