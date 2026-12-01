"""Classify exact guarded-build metadata changes without rewriting raw comparisons."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct

R = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("guard_compare", R / "compare_shared_control_guard.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
OLD = "b8aa3f1e566f8b2ec7e0b97858a6348559563ad2"
NEW = "65658f6c24946fa7a64aa8882e9b87694a348eb2"


def read(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    assert not path.exists(), path
    path.write_text(json.dumps(value, indent=2) + "\n")
    return c.identity(path)


def symbol_records(image):
    strings = image["sections"][".strtab"]["data"]
    raw = image["sections"][".symtab"]["data"]
    assert len(raw) % 16 == 0
    result = []
    for i in range(0, len(raw), 16):
        n, value, size, info, other, section = struct.unpack_from("<IIIBBH", raw, i)
        name = strings[n:].split(b"\0", 1)[0].decode()
        result.append(dict(index=i//16, name=name, value=value, size=size,
                           info=info, other=other, section=section))
    return result


def classify(model, previous):
    d = R / "shared-control-guard-native" / ("recovery-shared-control-guard-" + model)
    old_d = R / "shared-control-native" / ("recovery-shared-control-" + model)
    before, after = [read(p / "receipt.json") for p in (old_d, d)]
    raw_comparison = read(d / "native-equivalence.json")
    assert before["status"] == after["status"] == "PASS"
    assert before["source_after"]["commit"] == OLD
    assert after["source_after"]["commit"] == NEW
    assert raw_comparison["all_named_code_identical"]
    assert raw_comparison["all_named_code_count"] == 2308
    assert not raw_comparison["named_code_changes"]
    assert raw_comparison["program_headers_identical"]
    a, b = [c.elf_image(q["artifacts"]["elf"]["path"]) for q in (before, after)]
    old_label, new_label = OLD[:8].encode(), NEW[:8].encode()
    old_text, new_text = [im["sections"][".text"]["data"] for im in (a, b)]
    assert old_text.count(old_label + b"\0") == new_text.count(new_label + b"\0") == 1
    label_offset = old_text.index(old_label + b"\0")
    assert new_text.index(new_label + b"\0") == label_offset
    assert new_text.replace(new_label + b"\0", old_label + b"\0") == old_text
    for name, old_section in a["sections"].items():
        new_section = b["sections"][name]
        if old_section["flags"] & 2:
            assert {k: v for k, v in old_section.items() if k != "data"} == \
                   {k: v for k, v in new_section.items() if k != "data"}
            if name != ".text":
                assert old_section["data"] == new_section["data"]
    app_a, app_b = [Path(q["artifacts"]["app"]["path"]).read_bytes() for q in (before, after)]
    assert app_a.count(old_label + b"\0") == app_b.count(new_label + b"\0") == 1
    assert app_a.index(old_label + b"\0") == app_b.index(new_label + b"\0")
    assert app_b.replace(new_label + b"\0", old_label + b"\0") == app_a
    board = "smk37-elite" if model == "elite" else "smk37"
    old_file = f"build/recovery-shared-control-{model}/{board}/fm1_cpu1.o"
    new_file = f"build/recovery-shared-control-guard-{model}/{board}/fm1_cpu1.o"
    str_a, str_b = [im["sections"][".strtab"]["data"] for im in (a, b)]
    assert str_b.replace(new_file.encode() + b"\0", old_file.encode() + b"\0") == str_a
    sym_a, sym_b = [symbol_records(im) for im in (a, b)]
    assert len(sym_a) == len(sym_b)
    symbol_differences = []
    for old, new in zip(sym_a, sym_b):
        if old != new:
            assert old["name"] == old_file and new["name"] == new_file
            assert old["info"] & 15 == new["info"] & 15 == 4  # STT_FILE only
            assert {**new, "name": old_file} == old
            symbol_differences.append(dict(before=old, after=new))
    assert len(symbol_differences) == 1
    header_names = ("type", "machine", "version", "entry", "phoff", "shoff", "flags",
                    "ehsize", "phentsize", "phnum", "shentsize", "shnum", "shstrndx")
    header_diff = {n: dict(before=x, after=y) for n, x, y in zip(header_names, a["header"], b["header"]) if x != y}
    assert set(header_diff) == {"shoff"}
    assert header_diff["shoff"]["after"] - header_diff["shoff"]["before"] == 4
    for section in raw_comparison["sections"]:
        if section["name"] not in (".text", ".symtab", ".strtab", ".shstrtab"):
            assert section["data_identical"] and section["metadata_identical"]
    shared = [s for s in c.native_symbols(after["symbols"]["path"]) if s["name"].startswith("voice_update_shared_controls")]
    assert len(shared) == 1 and shared[0]["size"] == 1288 and shared[0]["address"] == 0x02006b0a
    for name, record in previous["functions"].items():
        symbol = next(s for s in c.native_symbols(after["symbols"]["path"]) if s["name"] == name)
        assert symbol["address"] == int(record["pc"], 16) and symbol["size"] == record["bytes"]
        assert hashlib.sha256(c.body(b, symbol)).hexdigest() == record["code_sha256"]
    build_text = "\n".join(after["build"]["summary"])
    xip_free = int(re.search(r"XIP free: (\d+) B", build_text)[1])
    assert xip_free == previous["xip_free_bytes"]
    assert after["audit"]["summary"] == before["audit"]["summary"]
    result = dict(status="NAMED_NATIVE_CODE_AND_LAYOUT_IDENTICAL_EXCEPT_EXPLICIT_COMMIT_METADATA",
        model=model, source_commit=NEW, default_source_commit=OLD,
        build_receipt=c.identity(d / "receipt.json"),
        raw_comparison=c.identity(d / "native-equivalence.json"),
        all_named_function_count=2308, named_function_bytes_sizes_addresses_identical=True,
        all_allocated_section_addresses_sizes_layout_identical=True,
        allocated_difference=dict(kind="embedded Git label only", before=old_label.decode(), after=new_label.decode(),
            address=hex(a["sections"][".text"]["address"] + label_offset), app_offset=app_a.index(old_label + b"\0"),
            string_bytes=8, differing_bytes=sum(x != y for x, y in zip(old_label, new_label))),
        app_equal_after_only_exact_git_label_normalization=True,
        all_other_allocated_bytes_identical=True, all_symbol_values_sizes_types_identical=True,
        symbol_record_count=len(sym_a), symbol_metadata_differences=symbol_differences,
        string_table_byte_delta=len(str_b)-len(str_a), elf_file_byte_delta=len(b["raw"])-len(a["raw"]),
        elf_header_differences=header_diff, program_headers_identical=True,
        raw_section_differences=[s for s in raw_comparison["sections"] if not s["data_identical"] or not s["metadata_identical"]],
        full_artifact_byte_equality=raw_comparison["artifact_bytes_identical"],
        app_bytes=after["artifacts"]["app"]["bytes"], xip_free_bytes=xip_free,
        permanent_bytes=49900, leased_bytes=86180, ordinary_ram_free_bytes=724, pool_margin_bytes=688,
        full_ring_bytes=158400, full_and_idle_audits_pass=True, audited_relative_transfers=7074,
        one_shared_control_body_count=1, functions=previous["functions"],
        inherited_static_analysis_basis="All named native bodies and all symbol values verified identical to the hashed default-model graph; no new runtime stack observation",
        conservative_direct_chain_maxima=previous["conservative_direct_chain_maxima"],
        static_call_graph=previous["graph"],
        stack_scope="Conservative direct callee chains; prepared path maxima include unreachable generic-only branches. Not a full firmware or IRQ stack bound.",
        artifacts={k: after["artifacts"][k] for k in ("elf", "app", "app_tail", "xdata", "unbundled_package")},
        analyzer=c.identity(__file__), no_guest_or_native_semantic_qualification=True)
    result["classification_receipt"] = save(d / "metadata-classification.json", result)
    return result


def main():
    previous_path = R / "shared-control-native/fit-code-stack-summary.json"
    previous = read(previous_path)
    selection = R.parent / "shared-control-guard-recovery/selection-verification-01/receipt.json"
    assert c.identity(selection)["sha256"] == "6b96998f13d7ad4d5409f31224e29faea34ed588858d597621b0b4cbd5efba47"
    models = {model: classify(model, previous["models"][model]) for model in ("elite", "pro")}
    result = dict(status="GUARDED_BOTH_MODELS_FIT_CLOSURE_IDLE_AND_NATIVE_CODE_IDENTITY_PASS",
        source_commit=NEW, base_commit=OLD,
        source_setup=c.identity(R / "shared-control-guard-native/source-setup.json"),
        selection_receipt=c.identity(selection), previous_static_summary=c.identity(previous_path),
        models=models, no_guest_or_native_semantic_qualification=True,
        scope="Exact033e production images only; the 96-row guard-selection proof is separate. No standalone timing result or hardware qualification.")
    target = R / "shared-control-guard-native/fit-code-stack-summary.json"
    print(json.dumps(dict(summary=save(target, result), model_receipts={m: q["classification_receipt"] for m, q in models.items()})))


if __name__ == "__main__":
    main()
