"""Replay loaded Synth One on the archived strict PI32 emulator and score guest activity."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import re
import subprocess
import sys

from dma_score import score_dma_trace
from parameter_witness import verify_authored_parameters
from replay_clock import validate_clock

parser = argparse.ArgumentParser(description=__doc__)
for name in ("source", "emulator", "elf", "stage", "output"):
    parser.add_argument(name, type=lambda path: Path(path).resolve())
parser.add_argument("--offsets", type=int, nargs="+", default=list(range(6)))
parser.add_argument("--layout", type=Path, required=True, help="PI32 layout probe built from the matching source")
parser.add_argument("--arp-layout", type=Path, help="matching PI32 live ARP layout; defaults to the archived layout")
parser.add_argument("--rescore", action="store_true", help="read the artifacts of an existing run")
parser.add_argument("--dma-witness", action="store_true", help="require independent DMA refill evidence")
parser.add_argument("--diagnostic-full-tail", action="store_true",
                    help="score an image built with X0X_DIAG_DISABLE_LOAD_GUARD=1")
parser.add_argument("--duration-ms", type=int, default=8000,
                    help="shot duration including firmware boot, at least 8000 ms")
args = parser.parse_args()
if args.duration_ms < 8000:
    parser.error("the complete live input tape requires at least 8000 ms")
assert args.offsets and set(args.offsets) <= set(range(6))
assert len(set(args.offsets)) == len(args.offsets)
sys.path.insert(0, str(args.source / "experiments/sound-hardware-v1/selected-native"))
from run import measure

here = Path(__file__).resolve().parent
scene = here.parent / "direct-dma-startup/heavy.keys"
digest = lambda data: hashlib.sha256(data).hexdigest()
assert digest(scene.read_bytes()) == "d08718b1521119b252b5cca0c5e1db6981ea25a5a0b31b6ead60dceccb3f6271"
manifest = json.loads((args.stage / "inputs.json").read_text())
owner_name = manifest.get("s1_owner", "a")
assert owner_name in ("a", "b")
owner_index = ("a", "b").index(owner_name)
preset_ids = [manifest["preset_a"], manifest["preset_b"]]
s1_preset = preset_ids[owner_index]
assert s1_preset in (21, 518, 607) and preset_ids[1 - owner_index] == 0
assert manifest["arp_a"] and owner_index == 0 and s1_preset == 518
midi_note_on = 0x91 + owner_index
assert digest(args.elf.read_bytes()) == manifest["elf_sha256"]
seed = (args.stage / "seed.bin").read_bytes()
assert digest(seed) == manifest["seed_sha256"]
package = args.stage / "bench.fwsc"
assert digest(package.read_bytes()) == manifest["emulator_package_sha256"]

names = {}
for line in subprocess.check_output(["nm", "-S", args.elf], text=True).splitlines():
    fields = line.split()
    if len(fields) == 4:
        names[fields[-1]] = (int(fields[0], 16) - 0x1c00000, int(fields[1], 16))
    elif len(fields) == 3:
        names[fields[-1]] = (int(fields[0], 16) - 0x1c00000, None)
(part_size, kind, status, arp, number, parameters, voices, pool,
 gate, root, stage, voice_size, voice_count,
 room_on_id, room_mix_id, delay_on_id, delay_mix_id) = struct.unpack(
    "<17I", args.layout.read_bytes()
)
owner_a, owners_size = names["original_bass"]
assert owners_size == 2 * part_size, (owners_size, part_size)
s1_address = owner_a + owner_index * part_size
if args.dma_witness:
    abuf_offset, abuf_bytes = names["abuf"]
    assert abuf_offset >= 0 and abuf_bytes == 8192, "Unexpected native audio buffer layout"
    abuf_address = abuf_offset + 0x1c00000
events = []
for entry in scene.read_text().strip().split(","):
    timestamp, payload = entry.split(":", 1)
    events.append((int(timestamp), payload))
assert len(events) == 922
if not manifest["arp_a"]:
    events = [(3550, "SEQ PLAY"), (3600, "SEQ PLAY^")]
notes = (50, 54, 57, 61, 64, 67)
if not args.rescore:
    args.output.mkdir()
results = []
for offset in args.offsets:
    out = args.output / f"shift{offset}"
    flash = out / "flash.bin"
    keys = out / "scene.keys"
    dma_trace = out / "dma.jsonl"
    if not args.rescore:
        (out / "work").mkdir(parents=True)
        flash.write_bytes(seed)
        keys.write_text(",".join(f"{t + offset}:{event}" for t, event in events) + "\n")
        env = {key: value for key, value in os.environ.items() if not key.startswith("FM1_")}
        env.update(FM1_STRICT="1", FM1_NO_SKIP="1", FM1_BENCH_KEYS=f"@{keys}",
                   FM1_DUMPRAM=str(out / "ram.bin"), FM1_DNBOX_PCM=str(out / "stereo.s16le"))
        if args.dma_witness:
            env.update(FM1_DNBOX_DMA_TRACE=str(dma_trace), FM1_DNBOX_ABUF=f"{abuf_address:x}")
        command = [args.emulator, "--fwsc", package, "--mhz", "360", "--shot", str(args.duration_ms), "--flash", flash]
        command.append("--usb")
        env["FM1_USB_SEND"] = ";".join(f"{5200 + offset + 3*i}:{midi_note_on:02x}{note:02x}58"
                                      for i, note in enumerate(notes))
        (out / "scene.usb").write_text(env["FM1_USB_SEND"] + "\n")
        with (out / "run.log").open("w") as log:
            subprocess.run(command, env=env, cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True)
    assert keys.read_text() == ",".join(f"{t + offset}:{event}" for t, event in events) + "\n"
    row = measure(args.elf, out, duration_ms=args.duration_ms, mixer_delay=manifest.get("mixer_delay_909"))
    pcm = (out / "stereo.s16le").read_bytes()
    block_size = 512 * 2 * 2
    assert len(pcm) % block_size == 0
    blocks = [pcm[start:start + block_size] for start in range(0, len(pcm), block_size)]
    silence = bytes(block_size)
    row["physical_dac_halves"] = len(blocks)
    row["nonzero_same_bank_repeats"] = sum(
        current != silence and current == previous
        for current, previous in zip(blocks[2:], blocks)
    )
    refill_verified = row["nonzero_same_bank_repeats"] == 0
    if args.dma_witness:
        row.update(score_dma_trace(dma_trace, abuf_address, pcm_halves=len(blocks)))
        row["dma_trace_sha256"] = digest(dma_trace.read_bytes())
        records = [json.loads(line) for line in dma_trace.read_text().splitlines()]
        assert records[0]["cycle_ticks"] == 8, "Expected the pinned public timing model"
        row.update(validate_clock(records, duration_ms=args.duration_ms, coverage_start_ms=1000))
        first_end = 6000 * (records[0]["hz"] // 1000) + row["dma_period_ticks"]
        first = sum(record["event"] == "dma_edge" and record["scheduled_tick"] < first_end
                    for record in records)
        assert first < len(blocks), "No complete loaded DAC half"
        row["loaded_audio_halves"] = len(blocks) - first
        row["loaded_silent_halves"] = sum(block == silence for block in blocks[first:])
        refill_verified = refill_verified and row["dma_refill_verified"]
        refill_verified = refill_verified and row["loaded_silent_halves"] == 0
    ram = (out / "ram.bin").read_bytes()
    assert len(ram) == 0x100000, "Expected a complete guest RAM capture"
    row.update(verify_authored_parameters(ram, s1_address + parameters,
                                         manifest.get("authored_parameter_words")))
    guard_count = None
    if "eng_guard_count" in names:
        guard_count, = struct.unpack_from("<I", ram, names["eng_guard_count"][0])
    quiet808 = None
    if "drum808_quiet" in names:
        quiet808, = struct.unpack_from("<f", ram, names["drum808_quiet"][0])
    full_quiet808, = struct.unpack("<f", struct.pack("<f", 3.2e-5))
    runtime_tails = guard_count == 0 and quiet808 == full_quiet808
    fixed_tails = args.diagnostic_full_tail and guard_count is None and quiet808 is None
    row.update(guard_activations=guard_count, drum808_quiet=quiet808,
               tail_evidence="runtime" if runtime_tails else "fixed_diagnostic" if fixed_tails else "missing_or_shed",
               full_drum_tails=runtime_tails or fixed_tails)
    part = ram[s1_address:s1_address+part_size]
    source_bytes, arp_nheld, arp_fired, arp_count, count_size = struct.unpack('<5I', (args.arp_layout or here / "live-arp-layout.bin").read_bytes())
    assert source_bytes == part_size
    row.update(live_arp_held=part[arp_nheld], live_arp_has_fired=bool(part[arp_fired]),
               live_arp_active_notes=int.from_bytes(part[arp_count:arp_count+count_size], 'little'))
    usb_events = re.findall(r'\[\s*(\d+) ms\] usb out: ([0-9a-f ]+)\n', (out/'run.log').read_text())
    sent_hex = [event.split(':')[1] for event in (out/'scene.usb').read_text().strip().split(';')]
    assert [data.replace(' ', '') for t, data in usb_events if 5200 + offset <= int(t) <= 5216 + offset] == sent_hex, usb_events
    row['actuated_live_arp'] = row['live_arp_has_fired'] and row['live_arp_held'] == len(notes)
    roots = []
    for index in range(voice_count):
        start = voices + index * voice_size
        gate_value, = struct.unpack_from("<f", part, start + gate)
        root_value, = struct.unpack_from("<b", part, start + root)
        stage_value = part[start + stage]
        if gate_value > 0 and stage_value:
            roots.append(root_value)
    get_param = lambda i: struct.unpack_from("<f", part, parameters + 4 * i)[0]
    program, = struct.unpack_from("<H", part, number)
    history, = struct.unpack_from("<i", part, pool)
    row.update(offset_ms=offset, physical_events=len(events), synthone_pack_program=program,
               arp_on=part[arp], room_on=get_param(room_on_id), room_mix=get_param(room_mix_id),
               delay_on=get_param(delay_on_id), delay_mix=get_param(delay_mix_id),
               delay_pool_bytes=history, held_synthone_roots=sorted(roots),
               seed_intact=flash.read_bytes() == seed, scene_sha256=digest(keys.read_bytes()))
    if "d9_suffix_adoptions" in names:
        row["d9_suffix_adoptions"] = struct.unpack_from("<I", ram, names["d9_suffix_adoptions"][0])[0]
    row["load_verified"] = (
        row["bass_kinds"] == ([2, 0] if owner_index == 0 else [0, 2]) and row["runtime_status"] == [1, 1]
        and row["triggered_rows_909_808"] == [11, 11] and row["max_drum_hit_age_ms"] <= 2500
        and all(row["peak_meter_909_808_A_B_BREAK"]) and row["last_half_second_nonzero_words"] > 0
        and row["loop_count"] == 1 and row["first_catalog_slot_zone"] == [1, 0]
        and program == s1_preset - 1 and row["arp_on"] == int(manifest["arp_a"])
        and all(row[k] > 0 for k in ("room_on", "room_mix", "delay_on", "delay_mix", "delay_pool_bytes"))
        and row["actuated_live_arp"]
        and row.get("mixer_delay_verified", True)
        and row["authored_parameters_verified"]
    )
    row["timing_pass"] = (row["raw_late"] == 0 and row["audio_xruns"] == 0 and refill_verified
                          and row["peak_callback_us"] <= 10809)
    row["pass"] = (args.dma_witness and row["load_verified"] and runtime_tails and not args.diagnostic_full_tail
                   and row["seed_intact"] and row["timing_pass"])
    (out / "result.json").write_text(json.dumps(row, indent=2) + "\n")
    print(json.dumps(row), flush=True)
    results.append(row)
    report = dict(duration_ms=args.duration_ms, inputs=manifest, emulator_sha256=digest(args.emulator.read_bytes()),
                  strict_clock_mhz=360, target_peak_us=10809, dma_witness=args.dma_witness,
                  diagnostic_full_tail=args.diagnostic_full_tail, results=results)
    (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
raise SystemExit(0 if all(row["pass"] for row in results) else 1)
