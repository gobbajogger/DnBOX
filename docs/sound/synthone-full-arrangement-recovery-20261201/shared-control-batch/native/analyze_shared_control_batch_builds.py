"""Inspect exact combined-batch R3 bodies, callers, ABI and conservative frames."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re

R = Path(__file__).resolve().parent
C = R / "shared-control-batch-native"
spec = importlib.util.spec_from_file_location("shared_controls", R / "analyze_shared_control_builds.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
e, x, f = m.e, m.x, m.f
HEAD = "071b7de448f31a94411625a1d189025d3e3acd35"
BASE = "65658f6c24946fa7a64aa8882e9b87694a348eb2"


def rows(path):
    pattern = re.compile(r"^\s*([0-9a-fA-F]+):\s+((?:[0-9a-fA-F]{2}\s+)+)(.*)$")
    result = {}
    for line in path.read_text().splitlines():
        match = pattern.match(line)
        assert match, line
        result[int(match[1], 16)] = dict(bytes="".join(match[2].split()), operation=match[3], line=line.strip())
    return result


def window(instructions, start, end):
    return [dict(pc=hex(pc), **value) for pc, value in instructions.items() if start <= pc <= end]


def main():
    prior = e.read(R / "shared-control-guard-native/fit-code-stack-summary.json")
    summary = dict(status="BOTH_MODELS_FIT_ONE_KERNEL_SHARED_CONTROLS_CLOSURE_STATIC_ABI_PASS",
        source_commit=HEAD, base_commit=BASE, source_setup=e.identity(C / "source-setup.json"),
        analyzer=e.identity(__file__), models={},
        scope="Static linked R3 inspection, not native semantic or full-scene timing qualification",
        no_shared_floor_or_cache_composition=True, no_guest_launched=True)
    code_by_model = {}
    for model in ("elite", "pro"):
        d = C / ("recovery-shared-control-batch-" + model)
        b = e.read(d / "receipt.json")
        old = e.read(R / f"shared-control-guard-native/recovery-shared-control-guard-{model}/receipt.json")
        assert b["status"] == old["status"] == "PASS"
        assert b["source_after"]["commit"] == HEAD and old["source_after"]["commit"] == BASE
        assert b["flags"]["sha256"] == old["flags"]["sha256"] == "033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc"
        syms, old_syms = [e.symbols(q["symbols"]["path"]) for q in (b, old)]
        names = list(m.ROOTS) + ["s1c_render", "split_upper", "shape_morph", "osc_pair"]
        assert [n for n in syms if n.startswith("voice_run_generic")] == ["voice_run_generic"]
        assert [n for n in syms if n.startswith("voice_update_shared_controls")] == ["voice_update_shared_controls"]
        assert "voice_update_generic_controls" not in syms and "voice_update_controls" not in syms
        extracted = x.extract(b, d, names)
        app = Path(b["artifacts"]["app"]["path"]).read_bytes()
        assert e.identity(b["artifacts"]["app"]["path"]) == b["artifacts"]["app"]
        functions, code_by_model[model] = {}, {}
        for name in names:
            pc, size = syms[name]
            code = app[pc - 0x02000120:pc - 0x02000120 + size]
            code_by_model[model][name] = code
            functions[name] = dict(pc=hex(pc), bytes=size,
                own_frame=f.static_frame(extracted["functions"][name]["stack_operations"]),
                code_sha256=hashlib.sha256(code).hexdigest(),
                listing=e.identity(d / (name + ".function.txt")))
        old_dir = C / ("previous-guard-" + model)
        old_dir.mkdir(exist_ok=True)
        x.extract(old, old_dir, ["voice_update_shared_controls"])
        old_shared = rows(old_dir / "voice_update_shared_controls.function.txt")
        new_shared = rows(d / "voice_update_shared_controls.function.txt")
        assert old_shared.keys() == new_shared.keys()
        shared_relocations = []
        for pc, old_row in old_shared.items():
            new_row = new_shared[pc]
            if old_row["bytes"] == new_row["bytes"]:
                continue
            before_call = re.fullmatch(r"\s*call (-?\d+)(?: <[^>]+>)?\s*", old_row["operation"])
            after_call = re.fullmatch(r"\s*call (-?\d+)(?: <[^>]+>)?\s*", new_row["operation"])
            assert before_call and after_call and len(old_row["bytes"]) == len(new_row["bytes"]) == 8
            before_target, after_target = pc + 4 + int(before_call[1]), pc + 4 + int(after_call[1])
            targets = [name for name in ("lfo01", "lfo10")
                       if old_syms[name][0] == before_target and syms[name][0] == after_target]
            assert len(targets) == 1
            shared_relocations.append(dict(pc=hex(pc), callee=targets[0],
                before_target=hex(before_target), after_target=hex(after_target),
                before_instruction=old_row, after_instruction=new_row))
        assert len(shared_relocations) == 7
        assert functions["voice_run_generic"]["bytes"] == 1620
        assert functions["voice_run_generic"]["own_frame"]["own_frame_bytes"] == 120
        generic = rows(d / "voice_run_generic.function.txt")
        main_rows = rows(d / "s1c_render.function.txt")
        worker = rows(d / "split_upper.function.txt")
        assert "r4 = [sp+120]" in generic[0x0200738e]["operation"]
        assert "[sp+24] = r4" in generic[0x02007390]["operation"]
        assert "(r2 & 0xFF) == 0" in generic[0x02007392]["operation"]
        assert "20079d6" in generic[0x02007392]["operation"]
        assert "r0 = r0 + r6 (f)" in generic[0x020079ae]["operation"]
        assert "[r11+0] = r6" in generic[0x020079b4]["operation"]
        assert "[sp+24] = r6" in generic[0x020079d4]["operation"]
        assert "r0 = [sp+24]" in generic[0x020079d6]["operation"]
        assert "200749e" in generic[0x020079cc]["operation"]
        site_specs = [
            ("main_scalar_poly", main_rows, 0x0200a5ba, 0x0200a5d4, 0x0200a5d2, "r6", "513: one scalar voice", "NULL", "zero at caller SP"),
            ("main_summed_root_range", main_rows, 0x0200a5ee, 0x0200a614, 0x0200a612, "r4", "(6-first)|0x100", "NULL", "live r8 sum stored at 0x0200a5f0"),
            ("main_scalar_mono", main_rows, 0x0200a62e, 0x0200a648, 0x0200a646, "r4", "513: one scalar voice", "NULL", "zero r5 at caller SP"),
            ("main_lower_range", main_rows, 0x0200aa02, 0x0200aa24, 0x0200aa20, "r7", "1: lower voice count", "NULL", "zero at caller SP, packed instruction reads pre-packet r0"),
            ("main_lower_scalar_fallback", main_rows, 0x0200aa40, 0x0200aa62, 0x0200aa60, "r7", "513: one scalar voice", "NULL", "zero at caller SP, packed instruction reads pre-packet r0"),
            ("worker_scalar_fallback", worker, 0x0200b292, 0x0200b2a8, 0x0200b2a6, "r7", "513: one scalar voice", "NULL", "zero r9 stored at 0x0200b2a0"),
            ("worker_upper_terms", worker, 0x0200b2ba, 0x0200b2dc, 0x0200b2da, "r5", "5: upper voice count", "slot term row", "zero r9 stored at 0x0200b2d2"),
        ]
        sites = []
        for name, instructions, start, end, pc, reg, span, terms, incoming in site_specs:
            assert instructions[pc]["operation"] == "call " + reg
            selected = window(instructions, start, end)
            assert any("[sp] =" in q["operation"] for q in selected)
            sites.append(dict(name=name, pc=hex(pc), call_register=reg, span=span, terms=terms,
                              fifth_float_word=incoming, instructions=selected))
        assert "r9 = 0" in worker[0x0200b1a6]["operation"]
        assert "r2 = 5" in worker[0x0200b2d0]["operation"]
        assert "r2 = 1" in main_rows[0x0200aa12]["operation"]
        lo, hi = (syms[n][0] for n in ("_s1_hot_load", "_s1_hot_load_end"))
        for name in names:
            pc, size = syms[name]
            assert lo <= pc < pc + size <= hi
        assert hi - lo == 50212
        ring_start, ring_end, crt = (syms[n][0] for n in ("_delay_ring_start", "_delay_ring_end", "_crt_status"))
        assert ring_end - ring_start == 158400
        g = m.graph(b, d)
        assert g["maxima"]["voice_run_generic"]["bytes"] == 268
        abi = dict(status="STATIC_FIVE_ARGUMENT_ABI_AND_COPIED_CALLER_INSPECTION_PASS", elf=b["artifacts"]["elf"],
            arguments=dict(r0="s1c pointer", r1="first voice pointer", r2="low-byte count plus root/scalar flags", r3="optional terms pointer", caller_sp="incoming binary32 sum word"),
            callee_own_frame_bytes=120, callee_fifth_arg_load="0x0200738e: r4=[sp+120]", local_sum_slot=24,
            generic_entry=window(generic, 0x02007388, 0x02007398),
            generic_results_and_loop=window(generic, 0x02007994, 0x020079da), sites=sites,
            worker_hot_entry_materialization=window(worker, 0x0200b1bc, 0x0200b1c8),
            pointer_target="All listed callers form voice_run_generic's linked address plus s1_hot_delta; source and copied caller/kernel are within the audited permanent island.",
            source_wrapper_note="The S1 voice_run source wrapper is inlined into its callers. The separate named voice_run symbol at 0x0201bf7a belongs to D8 and is not this ABI entry.",
            limitations=["R3 parallel packets read operands before the packet; sequential interpretation of printed lines can misclassify outgoing stack values.", "Raw return values, caller sums and mode behavior still require actual native semantic probes."])
        abi_id = e.save(d / "batch-abi-inspection.json", abi)
        code_names = set(f.code_symbols(b))
        size_changes = [dict(name=n, before=old_syms[n][1], after=syms[n][1], delta=syms[n][1]-old_syms[n][1])
                        for n in sorted(set(syms) & set(old_syms)) if n in code_names and syms[n][1] != old_syms[n][1]]
        assert {q["name"] for q in size_changes} == {"s1c_render", "split_upper", "voice_run_generic"}
        assert sum(q["delta"] for q in size_changes) == 312
        own_main = functions["s1c_render"]["own_frame"]["own_frame_bytes"]
        own_worker = functions["split_upper"]["own_frame"]["own_frame_bytes"]
        assert (own_main, own_worker) == (872, 112)
        summary["models"][model] = dict(receipt=e.identity(d / "receipt.json"), elf=b["artifacts"]["elf"],
            app=b["artifacts"]["app"], package=b["artifacts"]["unbundled_package"],
            app_bytes=len(app), xip_free_bytes=552672-len(app), app_delta_vs_guard=len(app)-old["artifacts"]["app"]["bytes"],
            permanent_bytes=50212, leased_bytes=86180, pool_margin_bytes=688, ordinary_ram_free_bytes=724,
            full_and_idle_audits_pass=True, audited_relative_transfers=7088, generic_kernel_bodies=1, shared_control_bodies=1,
            functions=functions, named_function_size_changes=size_changes, permanent_delta_vs_guard=312,
            shared_control_body_changes=dict(scope="Seven relative call displacements to the same relocated lfo01/lfo10 functions; every other instruction byte and all instruction addresses unchanged", relocations=shared_relocations),
            remaining_app_growth_beyond_named_body_growth_bytes=8,
            ring_start=hex(ring_start), ring_end=hex(ring_end), ring_bytes=158400, ring_to_crt_gap_bytes=crt-ring_end,
            abi_inspection=abi_id, direct_call_graph=e.identity(d / "direct-control-call-graph.json"),
            conservative_direct_chain_maxima=g["maxima"],
            specific_caller_chain_estimates=dict(main_generic=own_main+268, worker_generic=own_worker+268,
                main_prepared_edge=own_main+176, worker_prepared_edge=own_worker+176),
            frame_limitations="These selected chains sum static frames, not IRQ-inclusive firmware bounds or observed high-water marks. Mode-specific conservative graph caveats remain.")
    summary["selected_body_bytes_equal_between_models"] = {n: code_by_model["elite"][n] == code_by_model["pro"][n] for n in code_by_model["elite"]}
    print(json.dumps(e.save(C / "fit-code-stack-summary.json", summary)))


if __name__ == "__main__":
    main()
