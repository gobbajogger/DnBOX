#!/usr/bin/env python3
"""Read-only attribution of the public FM-1 weighted-PC diagnostic.

Runs readelf and R3 objdump only. It does not build, execute, or modify firmware.
Percentages are exclusive weighted-PC shares, never callback timing or a
physical-hardware qualification. Controller code remains separately identified
but unsymbolized unless an independently matched controller ELF is available.
"""
import argparse
import bisect
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys


ROW = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)(.*)$")
F4_ELF = "509951f7a92a0fff3cd55b0fda8bbc13987ffdaf89d9536ade1930755c7933c7"
# Verified against the R3 listing and the corresponding C loops. Half-open
# linked-address ranges; these are not valid for a different linked image.
F4_LOOPS = [
    ("s1_main_ready_poll_body", "s1c_render", 0x0200A9C8, 0x0200A9F6,
     "Main-core ready polling. Callee busy/sync/timer costs are excluded."),
    ("s1_worker_backpressure_body", "split_upper", 0x0200B1E0, 0x0200B1EC,
     "Worker release-window polling plus the normal check on every tile; sync callee excluded."),
    ("lcd_wait_body", "fm1_lcd_wait", 0x02021942, 0x02021950,
     "Display completion polling, distinct from audio peer waiting."),
]
SELECTED = (
    "voice_run_generic", "shape_morph", "osc_pair", "s1c_render", "split_upper",
    "phaser_ch", "finish_room_span", "fm1_c1_main", "fm1_lcd_wait",
    "plat_cpu2_busy", "plat_cpu2_sync", "render_sub_jobs", "fm_floorf",
    "fm_cosf", "fm_wrap_pi", "fm_sin_pi",
)


def ident(path):
    path = Path(path).resolve()
    data = path.read_bytes()
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def checked_ident(record):
    actual = ident(record["path"])
    if actual["sha256"] != record["sha256"] or actual["bytes"] != record["bytes"]:
        raise ValueError("Input identity changed: " + record["path"])
    return actual


def load_symbols(elf):
    rows = []
    for line in subprocess.check_output(["readelf", "-Ws", str(elf)], text=True).splitlines():
        fields = line.split()
        if len(fields) < 8 or not fields[0].rstrip(":").isdigit():
            continue
        address, size = int(fields[1], 16), int(fields[2], 0)
        if fields[6] == "UND":
            continue
        rows.append({"address": address, "size": size, "type": fields[3],
                     "section": fields[6], "name": fields[7]})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--execution", required=True, type=Path)
    ap.add_argument("--load-verification", required=True, type=Path)
    ap.add_argument("--source", required=True, type=Path)
    ap.add_argument("--toolchain", required=True, type=Path)
    ap.add_argument("--controller", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    a = ap.parse_args()
    ex = json.loads(a.execution.read_text())
    proof = json.loads(a.load_verification.read_text())
    if ex["returncode"] != 0 or not proof["load_verified"] or proof["qualification_credit"]:
        raise ValueError("Expected a complete, workload-verified, non-qualifying diagnostic")
    if not proof["parameters"]["authored_parameters_verified"]:
        raise ValueError("Missing all-parameter witness")
    checked_ident(proof["execution"])
    elf_id = checked_ident(ex["elf"])
    profile_id = checked_ident(ex["artifacts"]["weights.txt"])
    checked_ident(ex["artifacts"]["ram.bin"])
    checked_ident(ex["emulator_main_source"])
    stage_id = checked_ident(ex["stage_files"]["inputs.json"])
    stage = json.loads(Path(stage_id["path"]).read_text())
    controller_id = ident(a.controller)
    if controller_id["sha256"] != stage["controller_sha256"]:
        raise ValueError("Controller differs from the staged controller")
    elf = Path(elf_id["path"])
    symbols = load_symbols(elf)
    by_name = {s["name"]: s for s in symbols}
    functions = [dict(s) for s in symbols if s["type"] == "FUNC" and s["size"]]
    # Assembly IRQ entry labels have STT_NOTYPE and no size. Restrict inference
    # to these known entry names, bounded by the next symbol in the same section.
    inferred = []
    for name in ("isr_timer5", "isr_alnk0"):
        s = dict(by_name[name])
        hi = min(t["address"] for t in symbols
                 if t["section"] == s["section"] and t["address"] > s["address"])
        s["size"] = hi - s["address"]
        s["extent_method"] = "Known assembly entry to next symbol in same ELF section"
        functions.append(s)
        inferred.append(s)
    functions.sort(key=lambda s: (s["address"], s["size"]))
    starts = [s["address"] for s in functions]

    def owner(pc):
        i = bisect.bisect_right(starts, pc) - 1
        if i >= 0 and pc < functions[i]["address"] + functions[i]["size"]:
            return functions[i]
        return None

    address = lambda n: by_name[n]["address"]
    load_lo, load_hi = address("_s1_hot_load"), address("_s1_hot_load_end")
    lease_hi = address("_delay_lease_load_end")
    hot_delta = int(proof["runtime_placement"]["s1_hot_delta_hex"], 16)
    lease_delta = int(proof["runtime_placement"]["fm1_delay_code_delta"])
    hot_lo, hot_hi = ((x + hot_delta) & 0xFFFFFFFF for x in (load_lo, load_hi))
    if hot_hi - hot_lo != proof["runtime_placement"]["permanent_bytes"]:
        raise ValueError("Permanent placement size disagrees")
    if not proof["runtime_placement"]["permanent_ram_equals_linked_app"]:
        raise ValueError("Resident code not validated")
    header = struct.unpack_from("<IHH15I", a.controller.read_bytes())
    if header[0] != 0x43423058 or header[2] != 68:
        raise ValueError("Unexpected controller header")
    controller_lo, controller_hi = 0x02087000, 0x02087000 + header[4]

    def normalize(pc):
        if hot_lo <= pc < hot_hi:
            return (pc - hot_delta) & 0xFFFFFFFF, "permanent_SRAM"
        if lease_delta:
            ll = (load_hi + lease_delta) & 0xFFFFFFFF
            lh = (lease_hi + lease_delta) & 0xFFFFFFFF
            if ll <= pc < lh:
                return (pc - lease_delta) & 0xFFFFFFFF, "live_lease_SRAM"
        if controller_lo <= pc < controller_hi:
            return pc, "controller_XIP_unsymbolized"
        if 0x01C01800 <= pc < 0x01C07F00:
            return pc, "controller_RAM_unsymbolized"
        return pc, "app_XIP" if pc >= 0x02000000 else "app_fixed_RAM"

    objdump = a.toolchain / "common/bin/objdump"
    instructions = {}
    listing = subprocess.check_output([str(objdump), "-d", "--mcpu=r3", str(elf)], text=True)
    for line in listing.splitlines():
        m = ROW.match(line)
        if m:
            pc = int(m[1], 16)
            instructions[pc] = {"bytes": "".join(m[2].split()), "operation": m[3].strip()}
    weights, misses = [Counter(), Counter()], [Counter(), Counter()]
    for line in Path(profile_id["path"]).read_text().splitlines():
        core, pc, value = line.split()
        pc, value = int(pc, 16), int(value)
        if value < 0:
            raise ValueError("Negative weight")
        if core in ("0", "1"):
            weights[int(core)][pc] += value
        elif core in ("m0", "m1") and pc & 63 == 0:
            misses[int(core[1])][pc] += value
        else:
            raise ValueError("Unexpected profiler record: " + line)
    counts = [sum(w.values()) for w in weights]
    if counts != [ex["weights"]["0"], ex["weights"]["1"]]:
        raise ValueError("Profiler totals disagree with capture receipt")
    clocks_per_weight = ex["profile_weight_ticks"] / ex["cycle_ticks"]
    milliseconds = [n * clocks_per_weight / (ex["configured_clock_mhz"] * 1000) for n in counts]
    cores, normalized = [], [Counter(), Counter()]

    def pct(n, core):
        return 100 * n / counts[core]

    for core in (0, 1):
        fn, region, unmapped = Counter(), Counter(), Counter()
        undecoded = []
        pc_rows = []
        for pc, n in weights[core].items():
            linked, reg = normalize(pc)
            normalized[core][linked] += n
            region[reg] += n
            sym = owner(linked)
            name = sym["name"] if sym else "[" + reg + "]"
            fn[name] += n
            if sym is None:
                unmapped[reg] += n
            elif linked not in instructions or instructions[linked]["operation"].startswith("<"):
                undecoded.append({"pc": hex(pc), "linked": hex(linked), "weight": n})
            pc_rows.append({"runtime_pc": hex(pc), "linked_pc": hex(linked),
                            "function": name, "region": reg, "weight": n,
                            "percent_of_core": pct(n, core),
                            "instruction": instructions.get(linked) if sym else None})
        cache_rows, unambiguous, ambiguous = [], Counter(), Counter()
        for pc, n in misses[core].items():
            owners = sorted(set(s["name"] for s in functions
                                if s["address"] < pc + 64 and s["address"] + s["size"] > pc))
            objects = sorted(set(s["name"] for s in symbols if s["type"] == "OBJECT" and s["size"]
                                 and s["address"] < pc + 64 and s["address"] + s["size"] > pc))
            if controller_lo <= pc < controller_hi:
                owners = ["[controller_XIP_unsymbolized]"]
            key = " | ".join(owners) if owners else "[no_function: data_or_padding]"
            (unambiguous if len(owners) == 1 else ambiguous)[key] += n
            cache_rows.append({"line_start": hex(pc), "line_end_exclusive": hex(pc + 64),
                               "misses": n, "overlapping_functions": owners,
                               "overlapping_objects": objects,
                               "attribution": "single_function_overlap" if len(owners) == 1 else "ambiguous_or_data"})
        if undecoded:
            raise ValueError("Mapped sampled PC is not a decoded instruction: " + repr(undecoded[:5]))
        if sum(misses[core].values()) != ex["weights"]["m" + str(core)]:
            raise ValueError("Miss histogram disagrees with capture receipt")
        if sum(fn.values()) != counts[core] or sum(region.values()) != counts[core]:
            raise ValueError("Attribution does not conserve the per-core denominator")
        cores.append({
            "core": core, "weights": counts[core], "weighted_span_ms": milliseconds[core],
            "regions": [{"region": k, "weight": n, "percent_of_core": pct(n, core)} for k, n in region.most_common()],
            "functions": [{"function": k, "weight": n, "percent_of_core": pct(n, core)} for k, n in fn.most_common()],
            "top_instruction_pcs": sorted(pc_rows, key=lambda r: -r["weight"])[:80],
            "unmapped": dict(unmapped), "flash_misses": sum(misses[core].values()),
            "flash_miss_lines": sorted(cache_rows, key=lambda r: -r["misses"]),
            "single_function_overlap_misses": dict(unambiguous.most_common()),
            "ambiguous_or_data_line_misses": dict(ambiguous.most_common()),
        })
    loop_rows = []
    if elf_id["sha256"] == F4_ELF:
        for name, fn, lo, hi, note in F4_LOOPS:
            if owner(lo)["name"] != fn or owner(hi - 2)["name"] != fn:
                raise ValueError("Loop range no longer lies within named function")
            samples = [sum(n for pc, n in w.items() if lo <= pc < hi) for w in normalized]
            loop_rows.append({"name": name, "function": fn, "linked_range": [hex(lo), hex(hi)],
                              "weights_by_core": samples,
                              "percent_by_core": [pct(n, i) for i, n in enumerate(samples)], "scope": note})
    a.output.mkdir(parents=True, exist_ok=True)
    # Small selected native listings retain exact operations and both-core
    # weights for reviewers. No whole ELF, RAM or PCM is duplicated.
    selected = []
    for name in SELECTED:
        s = by_name.get(name)
        if not s:
            continue
        lo, hi = s["address"], s["address"] + s["size"]
        for pc in sorted(p for p in instructions if lo <= p < hi):
            ins = instructions[pc]
            selected.append(f"{name}\t{pc:08x}\t{normalized[0][pc]}\t{normalized[1][pc]}\t{ins['bytes']}\t{ins['operation']}")
    selected_path = a.output / "selected-instructions.tsv"
    selected_path.write_text("function\tlinked_pc\tcpu0_weight\tcpu1_weight\tencoding\tR3_instruction\n" + "\n".join(selected) + "\n")
    source_files = ["firmware/src/dsp/s1c/s1c.c", "firmware/src/dsp/s1c/s1u.c",
                    "firmware/src/dsp/s1c/s1u.h", "firmware/src/app/engine.c",
                    "firmware/src/dsp/fastmath.h", "firmware/hal/fm1_cpu1.h",
                    "firmware/hal/x0x_ble_abi.h", "firmware/hal/fm_mac.h",
                    "firmware/hal/fm1_isr.S"]
    for filename in source_files:
        frozen = subprocess.check_output(["git", "-C", str(a.source), "show",
                                          ex["native_source"]["commit"] + ":" + filename])
        if frozen != (a.source / filename).read_bytes():
            raise ValueError("Reviewed source differs from the recorded build commit: " + filename)
    soc_source = Path(ex["emulator_main_source"]["path"]).parents[2] / "fm1-soc/src/lib.rs"
    result = {
        "schema": 1, "status": "VALIDATED_DIAGNOSTIC_ANALYSIS", "qualification_credit": False,
        "command": [sys.executable, *sys.argv], "analyzer": ident(__file__),
        "execution": ident(a.execution), "load_verification": ident(a.load_verification),
        "elf": elf_id, "profile": profile_id, "controller": controller_id,
        "objdump": ident(objdump), "profiler_source": checked_ident(ex["emulator_main_source"]),
        "cache_model_source": ident(soc_source),
        "source_commit": ex["native_source"]["commit"],
        "source_files": [ident(a.source / p) for p in source_files],
        "relocation": {"permanent_load": [hex(load_lo), hex(load_hi)],
                       "permanent_runtime": [hex(hot_lo), hex(hot_hi)],
                       "hot_delta": hex(hot_delta), "lease_delta": lease_delta,
                       "controller_image_range": [hex(controller_lo), hex(controller_hi)]},
        "denominator": {"weights_by_core": counts, "combined_weights": sum(counts),
                        "quantum_internal_ticks": ex["profile_weight_ticks"],
                        "internal_ticks_per_physical_cycle": ex["cycle_ticks"],
                        "physical_cycles_per_weight": clocks_per_weight,
                        "configured_mhz": ex["configured_clock_mhz"],
                        "weighted_span_ms_by_core": milliseconds,
                        "combined_core_ms": sum(milliseconds)},
        "methodology": [
            "Flat, exclusive weighted-PC profile; no caller stack or inclusive function attribution.",
            "CPU0 records pre-step PC; CPU1 records its current PC after that step, using the same elapsed quantum count.",
            "The unmodified profiler tests the requested window between 20,000-step chunks. Exact observed endpoints are absent.",
            "Only permanent SRAM PCs are normalized by hot_delta here; lease_delta=0 means the retired lease executes its XIP image.",
            "The app ELF has no DWARF line table. Instruction PCs are exact; C source lines are not automatically inferred.",
            "Controller XIP samples are identified by the staged image's header/address range, not credited as idle or removable work.",
            "Flash line histograms combine instruction-fetch and read32-data misses. A 64-byte line can span multiple symbols.",
            "Cache-line overlap labels do not prove which byte caused a miss; ambiguous lines are not fractionally allocated.",
            "Final guard count is one and full_drum_tails is false. Guard onset within/before the window is unknown.",
            "No DMA witness was recorded. Profiling changes stepping; these totals cannot qualify a callback deadline or physical hardware.",
        ],
        "inferred_assembly_extents": inferred, "verified_loop_ranges": loop_rows,
        "selected_instructions": ident(selected_path), "cores": cores,
        "verification": {"all_mapped_samples_decode": True,
                         "per_core_weights_and_misses_match_capture": True,
                         "all_function_and_region_sums_equal_denominators": True,
                         "reviewed_source_files_match_frozen_git_commit": True},
    }
    (a.output / "profile-analysis.json").write_text(json.dumps(result, indent=2) + "\n")
    lines = ["# Corrected permanent-placement profile", "",
             "Validated diagnostic only. No callback, DMA, or physical-hardware qualification credit.", "",
             f"Source `{result['source_commit']}`; ELF SHA-256 `{elf_id['sha256']}`.", "",
             f"Each core: **{counts[0]:,} weights / {milliseconds[0]:.9f} ms**. Combined: **{sum(counts):,} weights / {sum(milliseconds):.9f} core-ms**.", "",
             "Each weight represents 64 model ticks / 8 ticks per physical cycle = 8 configured cycles at 360 MHz. These denominators describe the sampled span.", ""]
    for c in cores:
        lines += [f"## CPU{c['core']} exclusive functions", "", "| Function/region | Weight | Share of core |", "|---|---:|---:|"]
        lines += [f"| `{r['function']}` | {r['weight']:,} | {r['percent_of_core']:.3f}% |" for r in c["functions"][:30]]
        lines += ["", f"Flash misses: **{c['flash_misses']:,}**. Top lines (multiple names mean ambiguous ownership):", "",
                  "| 64-byte line | Misses | Overlapping functions |", "|---|---:|---|"]
        lines += [f"| `{r['line_start']}` | {r['misses']:,} | {', '.join(r['overlapping_functions']) or 'data/padding; no function'} |" for r in c["flash_miss_lines"][:15]]
        lines.append("")
    lines += ["## Precisely identified polling bodies", "", "| Body | CPU0 share | CPU1 share | Scope |", "|---|---:|---:|---|"]
    for r in loop_rows:
        lines.append(f"| `{r['name']}` | {r['percent_by_core'][0]:.4f}% | {r['percent_by_core'][1]:.4f}% | {r['scope']} |")
    lines += ["", "`plat_cpu2_busy`, `plat_cpu2_sync`, timer reads, and `plat_cpu2_wait` are separately counted in the full JSON. Their caller context cannot be recovered from a flat profile, so they are not all assigned to the S1 loop.", "", "## Limits", ""]
    lines += ["- " + s for s in result["methodology"]]
    (a.output / "profile-analysis.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"status": result["status"], "output": str(a.output),
                      "weights": counts, "span_ms": milliseconds,
                      "loop_ranges": loop_rows}, indent=2))


if __name__ == "__main__":
    main()
