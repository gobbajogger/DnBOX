"""Behavior tests: real SRAM/DMA scorer, synthetic saved captures; no emulator."""
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

try:
    from fast_replay_verdict import evaluate
except ImportError:
    def evaluate(_):
        return {"status": "missing_proof", "authorize_minute": False}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class Verdict(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="fast-verdict-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.inputs = {}
        for name in ("baseline", "candidate", "observer", "forwardproject", "mirrorproject", "forwardmidi", "mirrormidi", "transport"):
            p = self.root/name
            p.write_text(name)
            self.inputs[name] = p
        self.manifest = {"schema": 1, "model": "elite", "effective_pins": {"clock": 360},
                         "firmware": {"baseline": digest(self.inputs["baseline"]), "candidate": digest(self.inputs["candidate"])},
                         "observer_sha256": digest(self.inputs["observer"]), "expected_entry": "voice_run_generic",
                         "window": {"start_frame": 0, "stop_frame": 1536}, "orders": {}}
        for order in ("forward", "mirror"):
            pair = {"project_sha256": digest(self.inputs[order+"project"]), "tapes_sha256": {"midi": digest(self.inputs[order+"midi"]), "transport": digest(self.inputs["transport"])}}
            for role, peak in (("baseline", 12000), ("candidate", 11000)):
                run = self.root / (order + role)
                run.mkdir()
                pair[role] = self.capture(run, role, peak, pair, order)
            audio = {"schema": 1, "window": self.manifest["window"], "pcm_sha256": [digest(Path(pair[r]["run"])/"pcm.raw") for r in ("baseline", "candidate")],
                     "equivalent": True, "method": "native-waveform-v1", "clean_frame_ranges": [[0, 1536]]}
            pair["audio"] = self.witness(order+"audio.json", audio)
            callbacks = {"schema": 1, "window": self.manifest["window"], "pcm_sha256": audio["pcm_sha256"], "rows": [
                {"logical_callback": 0, "event_anchor": hashlib.sha256(bytes.fromhex("01020304")).hexdigest(), "frame": 0,
                 "baseline": {"service_ns": 10000, "coverage_bytes": 4096, "entry_line": 2, "exit_line": 3, "physical_edge": 3},
                 "candidate": {"service_ns": 9000, "coverage_bytes": 4096, "entry_line": 2, "exit_line": 3, "physical_edge": 3}}]}
            pair["callbacks"] = self.witness(order+"callbacks.json", callbacks)
            self.manifest["orders"][order] = pair
        self.path = self.root/"manifest.json"

    def witness(self, name, obj):
        p = self.root/name
        p.write_text(json.dumps(obj))
        return {"path": str(p), "sha256": digest(p)}

    def capture(self, p, role, peak, pair, order):
        from strict_sram_gate import check_run
        from score_sram_baseline import score
        sy = {"_s1_hot_load":0x2001000,"_s1_hot_load_end":0x2001400,"_s1_hot_start":0x1c08000,
              "_s1_hot_limit":0x1c08400,"_s1_hot_controller_end":0x1c07ee0,"voice_run_generic":0x2001100,
              "fm1_crash":0x1c10100,"fm1_guard_ram_hi":0x1c10120,"s1_hot_delta":0x1c10124,
              "x0x_dbg":0x1c10200,"audio_xruns":0x1c10300,"eng_guard_count":0x1c10304,
              "fm1_delay_code_delta":0x1c10308,"abuf":0x1c20000}
        (p/"symbols").write_text("".join(f"{v:x} T {k}\n" for k,v in sy.items()))
        ram = bytearray(0x100000)
        for k,v,off in [("s1_hot_delta",(sy["_s1_hot_start"]-sy["_s1_hot_load"])&0xffffffff,0),
                        ("fm1_guard_ram_hi",sy["_s1_hot_controller_end"],0),("x0x_dbg",0x44424731,0),("x0x_dbg",peak,8)]:
            struct.pack_into("<I",ram,sy[k]-0x1c00000+off,v)
        (p/"ram").write_bytes(ram)
        service = 28800 if role == "baseline" else 25920
        (p/"run.log").write_text("pc 100 1 01c08100 0 0 0 0\n" +
            "diag core2_xip 210 1 01c08100 01c08104 01c70000 0 0 0 0 100000 0 0 00000000 0001000000000000 00 00 01020304\n" +
            f"diag core2_xip_ret 290 1 01c08104 01c08104 01c70000 0 0 0 0 {100000+service} 0 0 00000000 0001000000000000 00 00 01020304\n")
        (p/"pcm.raw").write_bytes(b'\1\0'*3072)
        (p/"inputs.sha").write_text("".join(f"{digest(self.inputs[n])}  {self.inputs[n]}\n" for n in (role, "observer", order+"project", order+"midi", "transport")))
        events = [{"event":"dma_witness","schema":1,"clock_unit":"emulator_tick","cycle_ticks":8,"hz":2880000000,"abuf_address":sy["abuf"],"bank_bytes":4096},
                  {"event":"dma_epoch","reason":"arm","epoch":1,"enabled":True,"geometry_ok":True,"address":sy["abuf"],"words":1024}]
        for seq in range(1,4):
            bank = seq%2
            events.append(dict(event="dma_edge",seq=seq,epoch=1,geometry_ok=True,bank_bytes=4096,active_half=bank,retired_half=bank^1,
                               active_address=sy["abuf"]+bank*4096,priming=seq<=2,trace_gap=False,observed_tick=seq*100,scheduled_tick=seq*100,
                               retired_active_write=False,active_fingerprint="aaa",retired_fingerprint="aaa",covered_bytes=4096,first_write_tick=201,last_write_tick=299))
        events.append(dict(event="dma_end",edges=3,epoch=1,last_seq=3,active_half=1,tick=301,next_scheduled_tick=400,trace_gap=False,active_write=False,active_fingerprint="aaa"))
        (p/"dma.jsonl").write_text("".join(json.dumps(e)+"\n" for e in events))
        (p/"sram-admission.json").write_text(json.dumps(check_run(p,"voice_run_generic")))
        identity = {k:copy.deepcopy(self.manifest[k]) for k in ("model","effective_pins","observer_sha256","window")}
        identity.update(orientation=order, firmware_sha256=self.manifest["firmware"][role],project_sha256=pair["project_sha256"],tapes_sha256=pair["tapes_sha256"])
        (p/"replay-identity.json").write_text(json.dumps(identity))
        return {"run":str(p),"receipt":self.witness(p.name+"score.json", {"identity":identity,"score":score(p), "artifacts":{n:digest(p/n) for n in ("ram","symbols","dma.jsonl","pcm.raw","run.log","sram-admission.json","inputs.sha","replay-identity.json")}})}

    def run_verdict(self):
        self.path.write_text(json.dumps(self.manifest))
        return evaluate(self.path)

    def mutate_witness(self, order, key, change):
        spec = self.manifest["orders"][order][key]
        p = Path(spec["path"])
        data = json.loads(p.read_text())
        change(data)
        p.write_text(json.dumps(data))
        spec["sha256"] = digest(p)

    def test_speed_gain_authorizes_minute_but_not_release(self):
        r = self.run_verdict()
        self.assertEqual(r["status"], "pass")
        self.assertTrue(r["authorize_minute"])
        self.assertFalse(r["zero_dropout_release"])
        self.assertEqual(r["orders"]["forward"]["deltas"]["peak_us"], -1000)
        self.assertEqual(r["orders"]["mirror"]["clean_pcm"], "exact")

    def refresh(self, order, role, rescore=True):
        from score_sram_baseline import score
        spec = self.manifest["orders"][order][role]
        run = Path(spec["run"])
        p = Path(spec["receipt"]["path"])
        obj = json.loads(p.read_text())
        obj["artifacts"] = {n:digest(run/n) for n in obj["artifacts"]}
        if rescore:
            obj["score"] = score(run)
        p.write_text(json.dumps(obj)); spec["receipt"]["sha256"] = digest(p)

    def neutral(self, order):
        run = Path(self.manifest["orders"][order]["candidate"]["run"])
        ram = bytearray((run/"ram").read_bytes())
        struct.pack_into("<I",ram,0x10208,12000)
        (run/"ram").write_bytes(ram)
        (run/"run.log").write_text((run/"run.log").read_text().replace("125920", "128800"))
        self.refresh(order,"candidate")
        self.mutate_witness(order,"callbacks",lambda x:x["rows"][0]["candidate"].update(service_ns=10000))

    def test_neutral_order_allowed_when_other_order_improves(self):
        self.neutral("mirror")
        self.assertEqual(self.run_verdict()["status"], "pass")

    def test_all_neutral_is_valid_failure(self):
        for order in ("forward", "mirror"):
            self.neutral(order)
        self.assertEqual(self.run_verdict()["status"], "fail")

    def test_reusing_forward_as_mirror_cannot_pass(self):
        self.manifest["orders"]["mirror"] = copy.deepcopy(self.manifest["orders"]["forward"])
        self.assertEqual(self.run_verdict()["status"], "missing_proof")

    def test_relabeling_claims_does_not_change_observed_identity(self):
        self.manifest["model"] = "pro"
        for order in self.manifest["orders"].values():
            for role in ("baseline", "candidate"):
                spec = order[role]["receipt"]
                p = Path(spec["path"]); obj=json.loads(p.read_text())
                obj["identity"]["model"] = "pro"
                p.write_text(json.dumps(obj)); spec["sha256"] = digest(p)
        self.assertEqual(self.run_verdict()["status"], "missing_proof")

    def test_manifest_and_receipt_tampering_fail_closed(self):
        for key, val in (("model","pro"),("effective_pins",{"clock":240}),("observer_sha256","0"*64),
                         ("window",{"start_frame":0,"stop_frame":1024}),("expected_entry","not_observed")):
            with self.subTest(key=key):
                original = self.manifest[key]
                self.manifest[key] = val
                self.assertEqual(self.run_verdict()["status"], "missing_proof")
                self.manifest[key] = original

    def test_truncated_dma_is_missing_proof_not_valid_failure(self):
        run = Path(self.manifest["orders"]["forward"]["candidate"]["run"])
        (run/"dma.jsonl").write_bytes((run/"dma.jsonl").read_bytes()[:-1])
        self.refresh("forward", "candidate", rescore=False)
        self.assertEqual(self.run_verdict()["status"], "missing_proof")

    def test_audio_failure_is_valid_failure(self):
        self.mutate_witness("mirror","audio",lambda x:x.update(equivalent=False))
        self.assertEqual(self.run_verdict()["status"], "fail")

    def test_missing_audio_verdict_is_missing_proof(self):
        self.mutate_witness("mirror","audio",lambda x:x.pop("equivalent"))
        self.assertEqual(self.run_verdict()["status"], "missing_proof")

    def test_changed_post_miss_ids_cannot_prove_gain(self):
        self.mutate_witness("forward","callbacks",lambda x:x.update(rows=[]))
        self.assertEqual(self.run_verdict()["status"], "missing_proof")

    def test_callback_regression_blocks_other_order_gain(self):
        self.mutate_witness("mirror","callbacks",lambda x:x["rows"][0]["candidate"].update(service_ns=11000))
        self.assertEqual(self.run_verdict()["status"], "missing_proof")

    def test_bare_callback_numbers_without_native_span_are_missing_proof(self):
        for order in ("forward", "mirror"):
            self.mutate_witness(order,"callbacks",lambda x:x["rows"][0]["candidate"].update(entry_line=999))
        self.assertEqual(self.run_verdict()["status"], "missing_proof")

    def test_empty_input_manifest_cannot_bind_firmware(self):
        pair = self.manifest["orders"]["forward"]
        run = Path(pair["baseline"]["run"])
        (run/"inputs.sha").write_text("")
        spec = pair["baseline"]["receipt"]
        p = Path(spec["path"])
        r = json.loads(p.read_text())
        r["artifacts"]["inputs.sha"] = digest(run/"inputs.sha")
        r["score"]["inputs"] = []
        p.write_text(json.dumps(r)); spec["sha256"] = digest(p)
        self.assertEqual(self.run_verdict()["status"], "missing_proof")

    def test_count_regression_with_valid_capture_is_valid_failure(self):
        run = Path(self.manifest["orders"]["mirror"]["candidate"]["run"])
        ram = bytearray((run/"ram").read_bytes()); struct.pack_into("<I",ram,0x10300,1)
        (run/"ram").write_bytes(ram)
        self.refresh("mirror","candidate")
        self.assertEqual(self.run_verdict()["status"], "fail")

    def test_post_miss_callback_has_no_gain_credit(self):
        for order in ("forward", "mirror"):
            for role in ("baseline", "candidate"):
                run = Path(self.manifest["orders"][order][role]["run"])
                (run/"run.log").write_text((run/"run.log").read_text().replace("00000000 00010000", "00040000 00010000"))
                rows=[json.loads(l) for l in (run/"dma.jsonl").read_text().splitlines()]
                rows[-2]["covered_bytes"]=2048
                (run/"dma.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows))
                self.refresh(order,role)
            self.mutate_witness(order,"audio",lambda x:x.update(clean_frame_ranges=[[0,512]]))
            self.mutate_witness(order,"callbacks",lambda x:(x["rows"][0].update(frame=1024, logical_callback=4),
                 x["rows"][0]["baseline"].update(coverage_bytes=2048),x["rows"][0]["candidate"].update(coverage_bytes=2048)))
        self.assertEqual(self.run_verdict()["status"], "missing_proof")

    def test_omitted_native_callback_regression_is_missing_proof(self):
        for role, ticks in (("baseline",28800),("candidate",57600)):
            run=Path(self.manifest["orders"]["forward"][role]["run"])
            with (run/"run.log").open("a") as stream:
                stream.write("diag core2_xip 210 1 01c08100 01c08104 01c70000 0 0 0 0 200000 0 0 00010000 0001000000000000 00 00 01020304\n")
                stream.write(f"diag core2_xip_ret 290 1 01c08104 01c08104 01c70000 0 0 0 0 {200000+ticks} 0 0 00010000 0001000000000000 00 00 01020304\n")
            self.refresh("forward",role)
        self.assertEqual(self.run_verdict()["status"],"missing_proof")

    def test_edge_coverage_without_native_refill_attribution_earns_no_gain(self):
        for order in ("forward","mirror"):
            self.neutral(order)
            run=Path(self.manifest["orders"][order]["baseline"]["run"])
            rows=[json.loads(l) for l in (run/"dma.jsonl").read_text().splitlines()]
            rows[-2].update(covered_bytes=2048,first_write_tick=201,last_write_tick=205)
            (run/"dma.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows))
            self.refresh(order,"baseline")
            self.mutate_witness(order,"audio",lambda x:x.update(clean_frame_ranges=[[0,512]]))
            self.mutate_witness(order,"callbacks",lambda x:x["rows"][0]["baseline"].update(coverage_bytes=2048))
        self.assertEqual(self.run_verdict()["status"],"missing_proof")

    def attributed_gain(self, order, writes_before=False):
        self.neutral(order)
        for role in ("baseline","candidate"):
            run=Path(self.manifest["orders"][order][role]["run"])
            lines=(run/"run.log").read_text().splitlines()
            entry="diag sub_xip 205 0 01c08100 01c08108 01c70004 0 0 0 0 1 0 0 00000000 0001000000000000 00 00 01020304"
            end="diag sub_xip_ret 295 0 01c08108 01c08108 01c70004 0 0 0 0 1 0 0 00000000 0001000000000000 00 00 01020304"
            (run/"run.log").write_text("\n".join([lines[0],entry,*lines[1:],end])+"\n")
            rows=[json.loads(l) for l in (run/"dma.jsonl").read_text().splitlines()]
            rows[-2].update(covered_bytes=2048 if role=="baseline" else 4096,
                            first_write_tick=201 if writes_before else 211,
                            last_write_tick=204 if writes_before else 289)
            (run/"dma.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows))
            self.refresh(order,role)
            def change(obj):
                obj["rows"][0][role].update(entry_line=3,exit_line=4,
                    coverage_bytes=2048 if role=="baseline" else 4096,
                    refill_span={"entry_line":2,"exit_line":5})
            self.mutate_witness(order,"callbacks",change)
        self.mutate_witness(order,"audio",lambda x:x.update(clean_frame_ranges=[[0,512]]))

    def test_native_refill_attribution_can_verify_missed_refill_gain(self):
        self.attributed_gain("forward")
        self.neutral("mirror")
        r=self.run_verdict()
        self.assertEqual(r["status"],"pass")
        self.assertEqual(r["orders"]["forward"]["deltas"]["dma_failed_edge_count"],-1)
        self.assertTrue(r["orders"]["forward"]["callback_deltas"][0]["refill_attributed"])

    def test_native_refill_span_rejects_writes_before_callback(self):
        self.attributed_gain("forward",writes_before=True)
        self.assertEqual(self.run_verdict()["status"],"missing_proof")

    def test_cli_malformed_nested_evidence_is_json_missing_proof(self):
        for malformed in ([], None, 42):
            spec=self.manifest["orders"]["forward"]["baseline"]["receipt"]
            p=Path(spec["path"]);obj=json.loads(p.read_text())
            obj["artifacts"]=malformed
            p.write_text(json.dumps(obj));spec["sha256"]=digest(p)
            self.path.write_text(json.dumps(self.manifest))
            result=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("fast_replay_verdict.py")),str(self.path)],capture_output=True,text=True)
            self.assertEqual(result.returncode,2,result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"],"missing_proof")
            self.assertEqual(result.stderr,"")

    def test_cli_is_single_manifest_and_returns_json(self):
        self.run_verdict()
        p = subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("fast_replay_verdict.py")),str(self.path)],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertTrue(json.loads(p.stdout)["authorize_minute"])


@unittest.skipUnless(os.environ.get("DNBOX_MIRROR_ARTIFACTS"), "optional retained native mirror artifacts")
class RetainedNativeMirror(unittest.TestCase):
    def test_native_core1_service_spans_both_orders(self):
        from fast_replay_verdict import callback_span
        root = Path(os.environ["DNBOX_MIRROR_ARTIFACTS"])
        for order, expected in (("forward",1982944),("mirror",1980173)):
            run = root/(order+"-obs2")
            fields = (run/"run.log").read_text().splitlines()[56].split()
            anchor = hashlib.sha256(bytes.fromhex(fields[18])).hexdigest()
            service, coverage, frame = callback_span(run,dict(entry_line=57,exit_line=77,physical_edge=310),anchor,157952)
            self.assertEqual((service, coverage, frame),(expected,4096,157952))


if __name__ == "__main__":
    unittest.main()
