"""Bind completed shared-control-batch captures to unchanged scenes and audited native code."""
import importlib.util
import json
import subprocess
from pathlib import Path

R = Path(__file__).resolve().parent
ROOT = R.parent
B = R / "baseline-benchmark"
N = R / "shared-control-batch-native"
spec = importlib.util.spec_from_file_location("compound_evidence", R / "finalize_compound_evidence.py")
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
read, identity, save = common.read, common.identity, common.save
SOURCE = "071b7de448f31a94411625a1d189025d3e3acd35"


def main():
    build = read(N / "recovery-shared-control-batch-elite/receipt.json")
    assert build["status"] == "PASS" and build["source_after"]["commit"] == SOURCE
    proof_path = ROOT / "shared-control-batch-recovery/native-probe/receipt.json"
    proof = read(proof_path)
    assert proof["status"] == "PASS" and identity(proof_path)["sha256"] == "88229be88df7261368195cae1a94d12098b0499cb1ad97a2d7b9f964a4352909"
    for suite in ("controls", "ranges"):
        suite_path = proof_path.parent / "run01" / suite / "receipt.json"
        suite_proof = read(suite_path)
        assert identity(suite_path)["sha256"] == proof["suites"][suite]["receipt"]
        assert suite_proof["status"] == "PASS" and suite_proof["inputs"][1]["sha256"] == build["artifacts"]["elf"]["sha256"]
    syms = common.symbols(build["symbols"]["path"])
    app = Path(build["artifacts"]["app"]["path"]).read_bytes()
    rows, inputs = [], []
    fields = ("peak_callback_us", "raw_late", "audio_xruns", "dma_failed_edge_count", "dma_scored_halves",
              "dma_incomplete_refills", "dma_modified_active_banks", "nonzero_same_bank_repeats",
              "guard_activations", "full_drum_tails", "load_verified", "authored_parameters_verified",
              "mixer_delay_verified", "timing_pass", "pass")
    for preset, owner in ((660, "b"), (893, "a")):
        case = f"shared-control-batch-elite-p{preset}-owner-{owner}"
        run, stage = B / (case + "-8s"), B / ("stage-" + case)
        ep = B / (case + "-8s-execution.json")
        execution, row = read(ep), read(run / "report.json")["results"][0]
        assert execution["status"] in ("CANDIDATE_SCORED_FAIL", "CANDIDATE_PASS")
        assert execution["stage_inputs_unchanged"] and execution["native_source"]["commit"] == SOURCE
        assert row["load_verified"] and row["authored_parameters_verified"] and row["seed_intact"]
        assert row["duration_ms"] == 8000 and row["offset_ms"] == 0 and row["dma_period_ticks"] == 33423360
        assert row["authored_parameter_count"] == 150 and row["held_synthone_roots"] == [48, 52, 55, 59, 62, 65]
        assert row["triggered_rows_909_808"] == [11, 11] and row["mixer_delay_history_bytes"] == 158400
        assert row["mixer_delay_verified"] and row["room_on"] > 0 and row["delay_on"] > 0
        previous = B / f"fmac-elite-p{preset}-owner-{owner}-8s"
        pristine = B / ("elite-p660-owner-b-cold-8s" if preset == 660 else "elite-p893-owner-a-wet-cold-8s")
        comparators = {"fmac_e21542a9": previous, "pristine_a751": pristine}
        comparison = dict(scope="Matched strict capture observations; PCM differences do not isolate arithmetic from scheduling or guard effects",
                          candidate_report=identity(run / "report.json"), comparators={})
        for label, other in comparators.items():
            ref = read(other / "report.json")["results"][0]
            comparison["comparators"][label] = dict(report=identity(other / "report.json"),
                metrics={key: dict(candidate=row[key], comparator=ref[key]) for key in fields},
                peak_delta_us=row["peak_callback_us"]-ref["peak_callback_us"],
                peak_delta_percent=100*(row["peak_callback_us"]-ref["peak_callback_us"])/ref["peak_callback_us"],
                pcm=common.pcm_comparison(run / "shift0/stereo.s16le", other / "shift0/stereo.s16le"))
        comparison["qualification"] = "The untouched strict report determines acceptance. Native numerical parity is a separate DSP-agent proof."
        compare_id = save(run / "comparisons.json", comparison)
        old_stage = B / f"stage-fmac-elite-p{preset}-owner-{owner}"
        actual, prior = read(stage / "inputs.json"), read(old_stage / "inputs.json")
        for key in ("project_sha256", "authored_parameter_words", "controller_sha256", "sample_sha256", "mixer_delay_909"):
            assert actual[key] == prior[key]
        assert (stage / "project.objects").read_bytes() == (old_stage / "project.objects").read_bytes()
        assert (stage / "seed.bin").read_bytes()[0x9d000:] == (old_stage / "seed.bin").read_bytes()[0x9d000:]
        assert (run / "shift0/scene.keys").read_bytes() == (previous / "shift0/scene.keys").read_bytes()
        assert execution["usb_script"] == read(B / (previous.name + "-execution.json"))["usb_script"]
        inputs.append(dict(preset=preset, owner=owner, stage_receipt=identity(B / (stage.name + "-receipt.json")),
                           immediate_reference_stage=str(old_stage), all150_equal=True, project_objects_equal=True,
                           nonprotected_seed_equal=True, physical_keys_equal=True, usb_timing_and_bytes_equal=True,
                           fresh1295_tail_verified=True))
        runtime, stacks = read(run / "runtime-placement.json"), read(run / "stack-markers.json")
        ram = (run / "shift0/ram.bin").read_bytes()
        functions = []
        for name in ("voice_run_generic", "voice_update_shared_controls", "voice_update_prepared_controls", "s1c_render", "split_upper", "fm_floorf", "phaser_stage_cos"):
            pc, size = syms[name]
            address = (pc + runtime["selectors"]["s1_hot_delta"]) & 0xffffffff
            assert syms["_s1_hot_load"][0] <= pc < pc + size <= syms["_s1_hot_load_end"][0]
            assert ram[address-0x01c00000:address-0x01c00000+size] == app[pc-0x02000120:pc-0x02000120+size]
            functions.append(dict(name=name, bytes=size, linked_entry=hex(pc), selected_runtime_entry=hex(address),
                                  ram_matches_linked_app=True))
        static = read(N / "fit-code-stack-summary.json")["models"]["elite"]
        graph = read(Path(static["direct_call_graph"]["path"]))
        assert graph["elf"] == build["artifacts"]["elf"]
        delta = runtime["selectors"]["s1_hot_delta"]
        def resident(pc, opcode):
            address = (pc + delta) & 0xffffffff
            assert syms["_s1_hot_load"][0] <= pc < pc + len(opcode) <= syms["_s1_hot_load_end"][0]
            assert app[pc-0x02000120:pc-0x02000120+len(opcode)] == opcode
            assert ram[address-0x01c00000:address-0x01c00000+len(opcode)] == opcode
            return address
        transfer_checks, indirect = [], []
        for node in graph["nodes"].values():
            for site in node["edges"]:
                pc, target = int(site["pc"],16), int(site["target"],16)
                opcode = bytes.fromhex(site["encoding"])
                address = resident(pc, opcode)
                expected = (target+delta)&0xffffffff
                assert syms["_s1_hot_start"][0] <= expected < syms["_delay_ring_start"][0]
                item = dict(name=site["callee"], linked_pc=hex(pc), runtime_pc=hex(address),
                    runtime_target=hex(expected), opcode=opcode.hex(), resident_opcode_verified=True,
                    permanent_target=True, static_transfer_kind=site["kind"])
                if site["kind"].startswith("indirect"):
                    item["target_scope"] = "Static literal plus verified current hot delta; not an observed call-register trace"
                    indirect.append(item)
                else:
                    transfer_checks.append(item)
        assert len(transfer_checks) == 42 and len(indirect) == 1
        decoder = R / "public-build/release/fm1-emu"
        payload = "".join(f"{int(v['runtime_pc'],16):08x}: {bytes.fromhex(v['opcode']).hex(' ')}\n" for v in transfer_checks)
        decoded = subprocess.check_output([str(decoder),"--describe","/dev/stdin"],input=payload,text=True).splitlines()
        assert len(decoded) == len(transfer_checks)
        for item, answer in zip(transfer_checks, decoded):
            assert answer == f"{int(item['runtime_pc'],16):x}|T {int(item['runtime_target'],16):x}", answer
            item["decoder_output"] = answer
        abi = read(Path(static["abi_inspection"]["path"]))
        assert abi["elf"] == build["artifacts"]["elf"]
        caller_checks = []
        for site in abi["sites"]:
            checked = []
            for instruction in site["instructions"]:
                pc = int(instruction["pc"],16)
                opcode = bytes.fromhex(instruction["bytes"])
                address = resident(pc,opcode)
                checked.append(dict(linked_pc=hex(pc), runtime_pc=hex(address),opcode=opcode.hex(),resident_opcode_verified=True))
            caller_checks.append(dict(name=site["name"], call_pc=site["pc"],
                selected_generic_entry=hex((syms["voice_run_generic"][0]+delta)&0xffffffff),
                span=site["span"],terms=site["terms"], fifth_float_word=site["fifth_float_word"],resident_window=checked))
        assert len(caller_checks) == 7
        helper_id = save(run / "batch-runtime.json",dict(status="RESIDENT_BATCH_KERNEL_SHARED_HELPER_AND_CALL_WINDOWS_VERIFIED",
            functions=functions, relative_transfers=transfer_checks, statically_resolved_indirect=indirect,
            generic_caller_windows=caller_checks,decoder=identity(decoder),
            static_summary=identity(N/"fit-code-stack-summary.json"),runtime_placement=identity(run/"runtime-placement.json"),
            limitation="Complete resident island bytes, selected function bytes and copied-PC transfers are verified. Call windows are resident-byte evidence, not instruction/register execution traces; native parity has a separate receipt."))
        records = [json.loads(line) for line in (run / "shift0/dma.jsonl").read_text().splitlines()]
        assert records[0]["cycle_ticks"] == 8 and records[0]["hz"] == 2880000000
        first = next((item for item in records if item["event"] == "dma_edge" and item["seq"] == row["dma_first_failed_edge"]), None)
        log = (run / "shift0/run.log").read_text().splitlines()
        usb_lines = [line for line in log if "usb out:" in line]
        assert len(usb_lines) == 6 and any("skipped 0 cycles" in line for line in log)
        capture = dict(scope="Completed strict shared-control-batch capture; unchanged reviewed scoring",
            status="VALID_WORKLOAD_PASS" if row["pass"] else "VALID_WORKLOAD_PERFORMANCE_FAIL",
            clock_validation_completed_by_replay=True, all150_verified=True, full_load_verified=True,
            seed_intact=True, overall_pass=row["pass"], first_failed_dma_edge=first,
            first_failed_dma_scheduled_guest_ms=first["scheduled_tick"]/(records[0]["hz"]/1000) if first else None,
            guard_onset_time="Unknown; final counter does not timestamp onset", usb_note_evidence_lines=usb_lines,
            terminal_evidence_lines=log[-8:],
            artifacts={name: identity(run / "shift0" / name) for name in ("run.log", "ram.bin", "stereo.s16le", "dma.jsonl", "flash.bin", "scene.keys", "result.json")},
            panel=identity(run / "shift0/work/panel.ppm"), report=identity(run / "report.json"),
            stack_markers=identity(run / "stack-markers.json"), runtime_placement=identity(run / "runtime-placement.json"),
            batch_runtime=helper_id, execution_receipt=identity(ep), comparisons=compare_id)
        capture_id = save(run / "capture-receipt.json", capture)
        usage = {s["stack"]: s["observed_usage_upper_estimate_bytes"] for s in stacks["stacks"]}
        old_usage = {s["stack"]: s["observed_usage_upper_estimate_bytes"] for s in read(previous / "stack-markers.json")["stacks"]}
        rows.append(dict(preset=preset, owner=owner, duration_ms=8000, offset_ms=0,
            **{key: row[key] for key in fields},
            delta_vs_fmac_us=comparison["comparators"]["fmac_e21542a9"]["peak_delta_us"],
            delta_vs_pristine_us=comparison["comparators"]["pristine_a751"]["peak_delta_us"],
            observed_stack_usage_bytes=usage, observed_stack_usage_delta_vs_fmac_bytes={name: usage[name]-old_usage[name] for name in usage},
            capture_receipt=capture_id, comparisons=compare_id, runtime_placement=identity(run / "runtime-placement.json"),
            stack_markers=identity(run / "stack-markers.json")))
    input_id = save(B / "shared-control-batch-input-comparison.json", dict(status="MATCHED_INPUTS_VERIFIED", source_commit=SOURCE, rows=inputs))
    summary = dict(scope="Fresh shared-control-batch matched pair on FMAC; separate from compact cache and historical ledger",
        native_source=SOURCE, immediate_comparator="e21542a9626c6d1c564fac52948190feb90ffe9d",
        pristine_source="a75116c5f96cbd975feb18aff89a18f3b29e4041", build_and_code_summary=identity(N / "fit-code-stack-summary.json"),
        separate_native_parity_receipt=identity(proof_path),
        input_comparison=input_id, target_peak_us=10809, strict_clock_mhz=360, cycle_ticks=8,
        flags_sha256="033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc",
        profiling=False, rows=rows,
        conclusion="The recorded untouched strict reports determine acceptance. No wider grid, longer shot or Pro workload qualification.")
    print(json.dumps(dict(summary=save(B / "shared-control-batch-pair-summary.json", summary), rows=rows), indent=2))


if __name__ == "__main__":
    main()
