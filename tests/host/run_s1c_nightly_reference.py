#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare the compact 906-preset runtime with the pinned full Synth One graph."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes
import hashlib
import json
import os
from pathlib import Path
import shlex
import struct
import subprocess

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
REFERENCE_COMMIT = "36601a5855fd64fe9262bf9eb2db1b68643a5d17"
PROJECTION = "experiments/sound-hardware-v1/synthone-factory-projection"
DIRECT_PROFILE = (ROOT / "docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp"
                  / "realtime-playback/flags.txt")
PACK_SHA = "d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43"
MANIFEST_SHA = "49f51b867d555649880bd9db54d05ab33a29454b7fe249b6d311ab2867974493"
PROGRAMS, WRITES, FRAMES = 906, 144, 132300


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build_renderers(factory, output, flags):
    source = subprocess.check_output(
        ["git", "show", f"{REFERENCE_COMMIT}:{PROJECTION}/original.cpp"], cwd=ROOT, text=True)
    guard = "word(commands) == 694 && selected < 694"
    assert source.count(guard) == 1
    source = source.replace(guard, f"word(commands) == {PROGRAMS} && selected < {PROGRAMS}")
    if os.getenv("S1_SETTLED"):
        source = source.replace("    for (unsigned at = 0;", """    float idle[2]{};
    out.left = idle;
    out.right = idle + 1;
    compact_oracle_window = true;
    pair.o.process(1, 0, out.left, out.right);
    compact_oracle_window = false;
    for (unsigned at = 0;""")
    original = output / "original.cpp"
    original.write_text(source)
    commands = json.loads((factory / "factory-build-commands.json").read_text())
    compile_command = next(cmd for cmd in commands if any(a.endswith("/preset_audio.cpp") for a in cmd))
    old_object = compile_command[compile_command.index("-o") + 1]
    for flag, path in [("-c", original), ("-o", output / "original.o"), ("-MF", output / "original.d")]:
        compile_command[compile_command.index(flag) + 1] = str(path)
    subprocess.run(compile_command, check=True)
    link = commands[-1]
    link[link.index(old_object)] = str(output / "original.o")
    link[link.index("-o") + 1] = str(output / "original")
    subprocess.run(link, check=True)
    subprocess.run(["sh", "-eu", "-c", '''
        export X0X_S1C=1
        . tests/host/original_build.sh
        units=$(python3 -c 'from tools import build; print(" ".join(build.ORIGINAL_SYNTH_UNITS + build.ORIGINAL_SYNTH_BACKENDS))')
        output=$1
        shift
        ${CC:-cc} -O2 -std=c11 -ffunction-sections -fdata-sections -DX0X_HOST -DX0X_S1C=1 \
            "$@" $ORIGINAL_FLAGS -Ifirmware/src -Ifirmware/src/app \
            -Ifirmware/src/dsp -Ibuild/gen tests/host/s1c_reference_render.c $units \
            -Wl,--gc-sections -lm -o "$output/compact"
        ${CC:-cc} -O2 -shared -fPIC firmware/src/dsp/s1pack/s1pack.c -o "$output/s1pack.so"
    ''', "build-s1c-reference", output, *flags], cwd=ROOT, check=True)


def pack_cases(pack, factory, output):
    archived = json.loads((factory / "commands/ORIGINAL-PRESET-COMMANDS.json").read_text())["cases"]
    by_value = {b"".join(struct.pack("<If", index, value) for index, value in case["commands"]): i
                for i, case in enumerate(archived)}
    callback = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_uint, ctypes.c_float)
    read = ctypes.CDLL(str(output / "s1pack.so")).s1pack_read
    read.argtypes = [ctypes.c_char_p, ctypes.c_uint, ctypes.c_void_p, callback, ctypes.c_void_p]
    cases = []
    with (output / "commands.bin").open("wb") as commands:
        commands.write(struct.pack("<II", 0x53315043, PROGRAMS))
        for i in range(PROGRAMS):
            name = ctypes.create_string_buffer(48)
            values = []
            emit = callback(lambda _, index, value: values.append((index, value)))
            assert read(pack, i, name, emit, None) == len(values) == WRITES
            data = b"".join(struct.pack("<If", index, value) for index, value in values)
            commands.write(struct.pack("<I", WRITES) + data)
            cases.append((i, name.value.decode("utf-8", errors="replace"), dict(values)[64], by_value.get(data)))
    return cases


def spectral_amplitude(samples):
    windows = np.lib.stride_tricks.sliding_window_view(samples, 512)[::128] * np.hanning(512)
    return np.sqrt(np.mean(abs(np.fft.rfft(windows, axis=1)) ** 2, axis=0))


def score(reference, compact):
    ref, test = reference.astype(float), compact.astype(float)
    level = 10 * np.log10(max(1e-20, np.mean(test * test)) / max(1e-20, np.mean(ref * ref)))
    ref_bins, test_bins = spectral_amplitude(ref), spectral_amplitude(test)
    floor = max(ref_bins.max() * 1e-4, 1e-12)
    keep = (ref_bins > floor) | (test_bins > floor)
    delta = 20 * np.log10(np.maximum(test_bins[keep], floor) / np.maximum(ref_bins[keep], floor))
    spectral = np.sqrt(np.mean(delta * delta)) if len(delta) else 0
    return dict(level_db=float(level), spectral_db=float(spectral),
                passed=bool(ref.any() and test.any() and abs(level) <= 1 and spectral <= 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("pack", "factory-build", "archive", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--program", type=int, help="Compare only one one-based preset")
    parser.add_argument("--settled", action="store_true", help="Render one idle frame on both arms before play")
    parser.add_argument("--profile", choices=("direct", "generic"), default="direct",
                        help="Compact host DSP configuration. Defaults to the nightly Direct flags")
    args = parser.parse_args()
    if args.jobs < 1 or (args.program is not None and not 1 <= args.program <= PROGRAMS):
        parser.error("jobs must be positive and program must be in 1..906")
    if args.settled:
        os.environ["S1_SETTLED"] = "1"
    else:
        os.environ.pop("S1_SETTLED", None)
    output, factory = args.output.resolve(), args.factory_build.resolve()
    pack = args.pack.resolve()
    pack_bytes, manifest = pack.read_bytes(), (args.archive / "manifest.json").read_bytes()
    assert digest(pack_bytes) == PACK_SHA and digest(manifest) == MANIFEST_SHA
    archive_records = json.loads(manifest)["records"]
    output.mkdir(parents=True)
    flags = ["-DDNBOX_DIAG_S1_906_SPLIT=1"]
    if args.profile == "direct":
        flags += [flag for flag in shlex.split(DIRECT_PROFILE.read_text())
                  if not flag.startswith("-DDNBOX_DIAG_QUEUED_")]
        flags += ["-DX0X_CORE_PLAN=3", "-DDNBOX_S1_SKIP_FIXED=1", "-DDNBOX_S1_LAZY_PEER=1",
                  "-DDNBOX_S1_WORK_SPLIT=1", "-DDNBOX_S1_SPLIT_START=2", "-DS1C_SPLIT_SPAN=256u"]
    build_renderers(factory, output, flags)
    cases = pack_cases(pack_bytes, factory, output)
    if args.program is not None:
        cases = cases[args.program - 1:args.program]
    inputs = factory / "factory-inputs"

    def render(case):
        index, name, bpm, archived = case
        if archived is not None and not args.settled:
            record = archive_records[archived]
            original = (args.archive / record["file"]).read_bytes()
            assert digest(original) == record["original_sha256"]
        else:
            pcm = output / f"reference-{index}.pcm"
            subprocess.run([output / "original", inputs / "public-morphs.f32", inputs / "compact.bin",
                            output / "commands.bin", str(index), pcm], check=True)
            original = pcm.read_bytes()
            pcm.unlink()
        compact = subprocess.check_output([output / "compact", pack, str(index + 1), str(bpm)])
        ref, test = (np.frombuffer(raw, dtype="<f4").reshape(FRAMES, 2) for raw in (original, compact))
        finite = bool(np.isfinite(ref).all() and np.isfinite(test).all())
        channels = [score(ref[:, i], test[:, i]) for i in range(2)] if finite else []
        return dict(program=index + 1, name=name, bpm=bpm, archived=archived is not None and not args.settled,
                    reference_sha256=digest(original), candidate_sha256=digest(compact), finite=finite,
                    channels=channels, passed=finite and all(channel["passed"] for channel in channels))

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(render, cases))
    with (output / "per-program.jsonl").open("w") as report:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False), file=report)
    summary = dict(programs=len(rows), passed=sum(row["passed"] for row in rows),
                   archived=sum(row["archived"] for row in rows),
                   nonfinite=sum(not row["finite"] for row in rows), settled=args.settled,
                   profile=args.profile, flags=flags)
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))
    return int(summary["passed"] != len(rows))


if __name__ == "__main__":
    raise SystemExit(main())
