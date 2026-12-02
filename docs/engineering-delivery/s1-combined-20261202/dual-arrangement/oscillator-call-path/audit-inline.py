"""Check the native delay-backed code, physical buffers and relative branch targets."""

import argparse
from bisect import bisect_right
from pathlib import Path
import re
import subprocess


ROW = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)(.*)$")
TARGET = re.compile(r":\s*([0-9a-f]+)\s*>")
CONTROL = re.compile(r"\b(?:call|goto)\b")
REGISTER_CONTROL = re.compile(r"\b(?:call|goto)\s+r\d+\b")

LEASE_ENTRIES = (
    "core2_fx", "core2_jobs", "d8_render", "engine_render_advance",
    "engine_render_finish", "engine_render_next", "engine_render_output",
    "engine_render_setup", "fm1_timer5_body", "fxbus_process_st", "lane_mix",
    "render_sub_jobs", "run_job", "s1c_render", "voice_run",
)


NIGHTLY_PERMANENT_ENTRIES = (
    "s1c_render", "render_sub", "voice_run_generic", "osc_pair",
    "voice_run_prepared_steady_edge",
)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load_symbols(elf):
    symbols = {}
    functions = []
    listing = subprocess.check_output(["nm", "-nS", elf], text=True, stderr=subprocess.DEVNULL)
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) not in (3, 4):
            continue
        address = int(fields[0], 16)
        size = int(fields[1], 16) if len(fields) == 4 else 0
        kind, name = fields[-2:]
        symbols[name] = (address, size)
        if size and kind in "tTwW":
            functions.append((address, address + size, name))
    return symbols, sorted(functions)


def disassemble(elf, objdump, lower, upper, functions):
    listing = subprocess.check_output([objdump, "-d", "--mcpu=r3", f"--start-address={lower:#x}",
                                       f"--stop-address={upper:#x}", elf], text=True)
    lines = listing.splitlines()
    starts = [row[0] for row in functions]
    rows = {}
    for index, line in enumerate(lines):
        match = ROW.match(line)
        if not match:
            continue
        address, encoded, operation = int(match[1], 16), match[2], match[3]
        if not lower <= address < upper:
            continue
        function_index = bisect_right(starts, address) - 1
        if function_index < 0 or address >= functions[function_index][1]:
            continue
        name = functions[function_index][2]
        if not operation or operation.lstrip().startswith("< "):
            continue  # Embedded data displayed alongside the function.
        check("<unknown instruction>" not in operation, f"Unrecognized instruction in {name}: {line}")
        target = None
        if CONTROL.search(operation) and not REGISTER_CONTROL.search(operation):
            target_match = TARGET.search(operation)
            if not target_match and index + 1 < len(lines) and not ROW.match(lines[index + 1]):
                target_match = TARGET.search(lines[index + 1])
            check(target_match, f"Unrecognized relative branch in {name}: {line}")
            target = int(target_match[1], 16)
        rows[address] = (name, encoded, target)
    return rows


def audit(elf, objdump, decoder, *, direct=False, nightly_direct=False):
    symbols, functions = load_symbols(elf)

    def address(name):
        return symbols[name][0]

    load, split, end = map(address, ("_s1_hot_load", "_s1_hot_load_end", "_delay_lease_load_end"))
    ram, permanent_end, lease_end = map(address, ("_s1_hot_start", "_s1_hot_limit", "_delay_lease_exec_end"))
    ring_start, ring_end, crt = map(address, ("_delay_ring_start", "_delay_ring_end", "_crt_status"))
    queued, queued_size = symbols.get("audio_queued", (ring_end, 0))
    check(0x02000120 <= load < split < end <= address("_etext"), "Invalid code load range")
    check(address("_s1_hot_controller_end") == 0x01C07EE0 < ram == 0x01C08000, "Unexpected controller boundary")
    check(permanent_end == ram + split - load == ring_start, "Invalid permanent code range")
    check(lease_end == ram + end - load <= ring_end, "Code extends beyond delay storage")
    check(ring_end - ring_start == 158400, "Global delay must retain all 79,200 samples")
    if direct or nightly_direct:
        check("audio_queued" not in symbols, "Direct DMA must have no software audio bank")
    else:
        check(queued_size == 4096 and ring_end <= queued < queued + queued_size <= crt,
              "Invalid queued audio bank")
    banks, banks_size = symbols["abuf"]
    check(banks_size == 8192 and banks % 4 == 0
          and address("_bss_start") <= banks < banks + banks_size <= address("_bss_end"),
          "Invalid physical DMA banks")
    check(ring_end <= crt < address("_data_start") < address("_bss_end") <= address("_pool_start"),
          "SRAM overlap")
    pool_margin = 0x01C74000 - address("_pool_end") - 8192
    check(pool_margin >= 512, "Pool margin is below 512 bytes")
    check(address("_xpool_end") <= address("_guard0") == 0x01C77600 and address("_guard1") == 0x01C7A000,
          "Audio workspaces overlap a stack guard")

    check("osc_pair" not in symbols, "expected exactly one inlined oscillator pair in voice_run_generic")
    permanent = tuple(x for x in NIGHTLY_PERMANENT_ENTRIES if x != "osc_pair") if nightly_direct else ()
    for name in permanent:
        start, size = symbols[name]
        check(size and load <= start < start + size <= split, f"{name} is outside permanent copied code")
    for name in LEASE_ENTRIES:
        if name in permanent:
            continue
        start, size = symbols[name]
        check(size and split <= start < start + size <= end, f"{name} is outside the delay-backed code")

    rows = disassemble(elf, objdump, load, end, functions)
    encoded = "".join(f"{pc:x}: {data}\n" for pc, (_, data, _) in rows.items())
    decoded = subprocess.check_output([decoder, "--describe", "/dev/stdin"], text=True, input=encoded)
    native_targets = {}
    for line in decoded.splitlines():
        pc, meaning = line.split("|", 1)
        if meaning.startswith("T "):
            native_targets[int(pc, 16)] = int(meaning[2:], 16)
    tool_targets = {pc: target for pc, (_, _, target) in rows.items() if target is not None}
    check(native_targets == tool_targets, "The decoders disagree on relative control transfers")
    for pc, target in tool_targets.items():
        limit = split if pc < split else end
        check(load <= target < limit, f"{rows[pc][0]} at {pc:#x} branches out of copied code to {target:#x}")

    print(f"Permanent code {split-load} B, delay-backed code {end-split} B, audio queue {queued_size} B")
    print(f"Pool margin {pool_margin} B, {len(tool_targets)} independently decoded relative transfers")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("objdump", type=Path)
    parser.add_argument("decoder", type=Path)
    parser.add_argument("--direct", action="store_true", help="require a build without a software DMA half")
    parser.add_argument("--nightly-direct", action="store_true",
                        help="require direct DMA and the current permanent Synth One layout")
    args = parser.parse_args()
    try:
        audit(args.elf, args.objdump, args.decoder, direct=args.direct, nightly_direct=args.nightly_direct)
    except (KeyError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
