"""Read completed native images; record outline fit, placement, calls and frames."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess

R = Path(__file__).resolve().parent
C = R / "generic-control-outline-native"
BASE = R / "fmac-native"
SOURCE = "ed26b8c856e6ea3c66a6ff8f083f82d256cc16cd"
spec = importlib.util.spec_from_file_location("evidence", R / "finalize_compound_evidence.py")
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)
OBJDUMP = R / "jieli-linux-toolchains-20260730.1/common/bin/objdump"


def extract(build, directory, names):
    out = directory / "function-extraction.json"
    if out.exists():
        prior = e.read(out)
        assert prior["elf"] == build["artifacts"]["elf"]
        for f in prior["functions"].values():
            assert e.identity(f["listing_path"])["sha256"] == f["listing_sha256"]
        return prior
    syms = e.symbols(build["symbols"]["path"])
    value = dict(elf=build["artifacts"]["elf"], functions={})
    for name in names:
        pc, size = syms[name]
        command = [str(OBJDUMP), "-d", "--mcpu=r3", f"--start-address={pc:#x}",
                   f"--stop-address={pc+size:#x}", build["artifacts"]["elf"]["path"]]
        raw = subprocess.check_output(command, text=True)
        lines = [line for line in raw.splitlines()
                 if (m := re.match(r"\s*([0-9a-fA-F]+):", line)) and pc <= int(m[1], 16) < pc+size]
        path = directory / (name + ".function.txt")
        assert not path.exists()
        path.write_text("\n".join(lines) + "\n")
        value["functions"][name] = dict(address=hex(pc), bytes=size, command=command,
            raw_output_sha256=hashlib.sha256(raw.encode()).hexdigest(),
            listing_path=str(path), listing_sha256=e.identity(path)["sha256"],
            stack_operations=[line for line in lines if "[--sp]" in line or "[sp++]" in line or "sp +=" in line])
    e.save(out, value)
    return value


def main():
    result = dict(status="BOTH_MODELS_FIT_CLOSURE_IDLE_AND_STATIC_CONTROL_PATH_PASS",
        source_commit=SOURCE, base_commit="e21542a9626c6d1c564fac52948190feb90ffe9d",
        source_setup=e.identity(C / "source-setup.json"),
        analysis_script=e.identity(__file__), models={},
        scope="Static linked image inspection. Native numerical proof and strict replays have separate receipts.",
        no_phaser_cache_composition=True)
    names = list(e.read(C / "recovery-generic-control-outline-elite/function-extraction.json")["functions"])
    per_model = {}
    for model in ("elite", "pro"):
        directory = C / f"recovery-generic-control-outline-{model}"
        receipt = directory / "receipt.json"
        build = e.read(receipt)
        old = e.read(BASE / f"recovery-fmac-{model}/receipt.json")
        assert build["status"] == "PASS" and build["source_after"]["commit"] == SOURCE
        assert build["build"]["returncode"] == build["audit"]["returncode"] == build["idle_audit"]["returncode"] == 0
        for artifact in ("elf", "app", "unbundled_package"):
            assert e.identity(build["artifacts"][artifact]["path"]) == build["artifacts"][artifact]
        s = e.symbols(build["symbols"]["path"])
        bs = e.symbols(old["symbols"]["path"])
        app = Path(build["artifacts"]["app"]["path"]).read_bytes()
        old_app = Path(old["artifacts"]["app"]["path"]).read_bytes()
        functions = extract(build, directory, names)
        hot_lo, hot_hi = s["_s1_hot_load"][0], s["_s1_hot_load_end"][0]
        per_model[model] = {}
        selected = {}
        for name, f in functions["functions"].items():
            pc, size = s[name]
            code = app[pc-0x02000120:pc-0x02000120+size]
            assert len(code) == size
            per_model[model][name] = code
            old_size = bs[name][1] if name in bs else 0
            old_code = old_app[bs[name][0]-0x02000120:bs[name][0]-0x02000120+old_size] if name in bs else b""
            selected[name] = dict(pc=hex(pc), bytes=size, code_sha256=hashlib.sha256(code).hexdigest(),
                own_frame=e.static_frame(f["stack_operations"]), baseline_bytes=old_size,
                size_delta_bytes=size-old_size, identical_to_baseline=bool(name in bs and old_code == code),
                permanent=hot_lo <= pc and pc+size <= hot_hi)
        helper_text = Path(functions["functions"]["voice_update_generic_controls"]["listing_path"]).read_text()
        calls = []
        for line in helper_text.splitlines():
            if "call " not in line:
                continue
            m = re.search(r"<([^:]+)\s*:\s*([0-9a-fA-F]+)\s*>", line)
            assert m, line
            pc = int(line.split(":", 1)[0], 16)
            target = int(m[2], 16)
            assert hot_lo <= target < hot_hi, line
            calls.append(dict(pc=hex(pc), target=hex(target), name=m[1].strip(), permanent=True, instruction=line.strip()))
        assert len(calls) == 8
        body = Path(functions["functions"]["voice_run_generic"]["listing_path"]).read_text()
        assert "20077ce:" in body and "20077dc:" in body and "voice_update_generic_controls : 2006d54" in body
        assert body.count("<voice_update_generic_controls :") == 1
        assert "[r15+0] = 0x8" in helper_text
        assert selected["voice_run_generic"]["own_frame"]["own_frame_bytes"] == 76
        assert selected["voice_update_generic_controls"]["own_frame"]["own_frame_bytes"] == 68
        assert selected["voice_update_generic_controls"]["permanent"]
        ring_start, ring_end, crt = (s[n][0] for n in ("_delay_ring_start", "_delay_ring_end", "_crt_status"))
        assert ring_end-ring_start == 158400
        generic_names = [n for n in s if n.startswith("voice_run_generic")]
        assert generic_names == ["voice_run_generic"], generic_names
        result["models"][model] = dict(receipt=e.identity(receipt), elf=build["artifacts"]["elf"],
            app=build["artifacts"]["app"], package=build["artifacts"]["unbundled_package"],
            app_bytes=len(app), xip_free_bytes=552672-len(app),
            app_growth_vs_fmac_bytes=len(app)-len(old_app), permanent_bytes=hot_hi-hot_lo,
            leased_bytes=86180, ordinary_ram_free_bytes=724, pool_margin_bytes=688,
            audited_transfers=7087, full_and_idle_audits_pass=True,
            ring_start=hex(ring_start), ring_end=hex(ring_end), ring_bytes=ring_end-ring_start,
            ring_to_crt_gap_bytes=crt-ring_end, extraction=e.identity(directory / "function-extraction.json"),
            functions=selected, new_helper_direct_calls=calls,
            generic_body_count=len(generic_names))
    result["machine_bytes_identical_between_models"] = {
        n: per_model["elite"][n] == per_model["pro"][n] for n in names}
    assert result["machine_bytes_identical_between_models"]["voice_run_generic"]
    assert result["machine_bytes_identical_between_models"]["voice_update_generic_controls"]
    result["control_tick_path"] = dict(
        original_envelope_return="0x020077c6", filter_envelope_store="0x020077ca",
        countdown_read="0x020077ce", countdown_decrement="0x020077d6", countdown_store="0x020077d8",
        skip_when_positive="0x020077dc -> 0x020077ec",
        four_argument_setup="0x020077e0..0x020077e6: r0=s, r1=v, r2=previously captured mono, r3=previously captured ft",
        helper_call="0x020077e8 -> 0x02006d54", helper_countdown_reset="0x02006d60: v->kc=8",
        voice_filter_type_capture="0x02007602", mono_capture="0x020075e4..0x020075f4",
        no_extra_sample_loop=True, one_generic_body=True)
    result["frame_tradeoff"] = dict(baseline_generic_own_bytes=92, candidate_generic_own_bytes=76,
        helper_own_bytes=68, candidate_generic_plus_helper_bytes=144,
        ordinary_generic_path_delta_bytes=-16, control_tick_combined_delta_bytes=52,
        main_render_own_bytes=868, peer_worker_own_bytes=96,
        main_control_chain_own_frames=1012, peer_control_chain_own_frames=240,
        qualification="Own-frame sums only; further callee frames, entry plumbing and interrupt nesting are excluded. No runtime watermark or full stack bound claimed.")
    result["limitations"] = ["Static code size and call count are not performance measurements.",
        "The captured path is checked against the linked source; independent numerical proof is separate."]
    print(json.dumps(e.save(C / "fit-code-stack-summary.json", result)))


if __name__ == "__main__":
    main()
