#!/usr/bin/env python3
"""Host-only phase-floor proof; execute only in an authorized compute window."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import time

BASE = "f4dc922ec54f675852b015ada0fe6500136b743e"
HASHES = {
    "reference": "038a617be26bfd9ca0d80c764f49c156ffc8769d6c606792ffc8d6a3091d8a76",
    "candidate": "36eeca125f42aab3405372ee1fd3607c0524bda64da9f2e92dd202a6a01068c1",
    "patch": "bf8138b120975d9b445d903504a5f6f1d08c2cfb08c4f647cb6237a463f235f6",
    "phaser": "8f04a00338f2fe78e2d50f64d9aed16d0e301abf8628a33a2af259738158da2f",
    "flags": "033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc",
    "engine_driver": "eeb72a9096e7068641bc8d3619b8ac1021c6b313947321916d953e6b7ac8003a",
    "pack": "d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43",
}


def identity(p):
    p = Path(p).resolve()
    return {"path": str(p), "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "reference", "candidate", "patch", "phaser", "flags", "native-commands", "engine-driver", "pack", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    source, out, here = a.source.resolve(), a.output.resolve(), Path(__file__).resolve().parent
    if out.exists():
        raise ValueError("Use a fresh output directory")
    inputs = {k: identity(getattr(a, k)) for k in HASHES}
    for k, v in inputs.items():
        if v["sha256"] != HASHES[k]:
            raise ValueError("Pinned input changed: " + k)
    rows = [json.loads(s) for s in a.native_commands.read_text().splitlines() if s.strip()]
    matches = [r["command"] for r in rows if "firmware/src/dsp/s1c/s1u.c" in r["command"]]
    if len(matches) != 1:
        raise ValueError("Expected one frozen native s1u compile command")
    flags = shlex.split(a.flags.read_text())
    if not all(t.startswith("-D") for t in flags):
        raise ValueError("Expected definition-only recipe")
    defs = ["-DX0X_HOST", "-DX0X_S1C=1", "-DX0X_SYNTHONE_PATCH=1", "-DX0X_ORIGINAL_SYNTH=1",
            "-DX0X_WOBBLE=0", "-DX0X_DEV_WOBBLE=0", "-DX0X_CORE_PLAN=3", "-DS1C_SPLIT_SPAN=256u", *flags]
    native_defs = [t for t in matches[0] if t.startswith(("-DDNBOX_", "-DS1C_", "-DX0X_CORE_PLAN="))]
    defs += [t for t in native_defs if t not in defs]
    shared = {n: identity(source / n) for n in (
        "firmware/src/dsp/s1c/s1c.h", "firmware/src/dsp/s1c/s1u.h", "firmware/src/dsp/s1c/s1c_config.h",
        "firmware/src/dsp/fastmath.h", "firmware/hal/fm_mac.h", "firmware/src/dsp/s1c/s1c_front.c",
        "firmware/src/dsp/s1pack/s1pack.c", "firmware/src/app/s1c_part.c", "firmware/src/dsp/dnbx_s1_envelope.c")}
    for n, info in shared.items():
        frozen = subprocess.check_output(["git", "-C", str(source), "show", BASE + ":" + n])
        if hashlib.sha256(frozen).hexdigest() != info["sha256"]:
            raise ValueError("Shared source differs from frozen Git: " + n)
    cc = shutil.which("cc")
    out.mkdir(parents=True)
    frozen = out / "inputs"; frozen.mkdir()
    for name, row in inputs.items():
        suffix = Path(row["path"]).suffix
        dest = frozen / (name + suffix)
        dest.write_bytes(Path(row["path"]).read_bytes())
        row["snapshot"] = identity(dest)
    for name in ("verify.py", "oracle.c", "wrapper.c", "TEST-PLAN.md"):
        shutil.copyfile(here / name, frozen / name)
    (frozen / "native-s1u-command.jsonl").write_text(json.dumps({"command": matches[0]}) + "\n")
    engines = {name: Path(inputs[name]["snapshot"]["path"]) for name in ("reference", "candidate")}
    phaser = Path(inputs["phaser"]["snapshot"]["path"])
    engine_driver = Path(inputs["engine_driver"]["snapshot"]["path"])
    pack = Path(inputs["pack"]["snapshot"]["path"])
    common = [cc, "-std=c11", "-O2", "-fno-fast-math", "-ffp-contract=off", "-Werror=implicit-function-declaration",
              *["-I" + str(source / d) for d in ("firmware/src", "firmware/src/dsp", "firmware/src/dsp/s1c", "firmware/hal", "experiments/original_synth")],
              "-include", str(source / "firmware/src/dsp/s1c/s1c_config.h"), *defs,
              "-ffunction-sections", "-fdata-sections"]
    receipt = {"status": "RUNNING", "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "inputs": inputs, "shared_sources": shared, "shared_source_reference_commit": BASE,
               "native_commands_receipt": identity(a.native_commands), "native_unit_command": matches[0],
               "native_dsp_definitions": native_defs, "definitions": defs,
               "compiler": subprocess.check_output([cc, "--version"], text=True).splitlines()[0], "compiler_binary": identity(cc),
               "test_sources": {n: identity(frozen / n) for n in ("verify.py", "oracle.c", "wrapper.c", "TEST-PLAN.md")},
               "steps": [], "integration": [], "native_compilers": 0, "native_guests": 0}

    def save():
        (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")

    def run(name, cmd, expected=0):
        cmd = [str(t) for t in cmd]
        print(name, flush=True)
        start = time.monotonic()
        r = subprocess.run(cmd, cwd=source, capture_output=True, text=True)
        log = out / (name + ".log"); log.write_text(r.stdout + r.stderr)
        results = [json.loads(line) for line in r.stdout.splitlines() if line.startswith('{"')]
        receipt["steps"].append({"name": name, "command": cmd, "cwd": str(source), "returncode": r.returncode,
                                 "expected_returncode": expected, "wall_seconds_diagnostic_only": time.monotonic() - start,
                                 "log": identity(log), "results": results})
        save()
        if r.returncode != expected or (expected == 2 and (not results or results[0].get("status") != "MISMATCH")):
            receipt["status"] = "FAILED"; save()
            print(r.stdout[-3000:] + r.stderr[-3000:], flush=True)
            raise RuntimeError(name + " failed")
        return results

    runner = out / "oracle"
    run("compile-oracle", [cc, "-std=c11", "-O2", "-fno-fast-math", "-ffp-contract=off", frozen / "oracle.c", "-ldl", "-o", runner])
    macro_probe = out / "effective-macros.c"
    macro_probe.write_text('#include "s1c.h"\nPROBE_FLOOR DNBOX_DIAG_S1_NATIVE_FLOOR\nPROBE_SPLIT DNBOX_S1_SPLIT_START\n')

    def library(name, engine, native, instrument=False):
        dest = out / (name + ".so")
        run("compile-" + name, [*common, "-UDNBOX_DIAG_S1_NATIVE_FLOOR", "-DDNBOX_DIAG_S1_NATIVE_FLOOR=" + str(native),
            "-DTEST_INSTRUMENT=" + str(int(instrument)), '-DTEST_ENGINE_SOURCE="' + str(engine) + '"',
            "-fPIC", "-shared", "-fvisibility=hidden", "-fsanitize=undefined,float-cast-overflow", "-fno-sanitize-recover=all",
            frozen / "wrapper.c", "-Wl,--gc-sections", "-lm", "-o", dest])
        return dest

    engine_units = [source / n for n in ("firmware/src/dsp/s1c/s1c_front.c", "firmware/src/dsp/s1pack/s1pack.c",
                                         "firmware/src/app/s1c_part.c", "firmware/src/dsp/dnbx_s1_envelope.c")]
    for native in (1, 0):
        prefix = "on" if native else "off"
        override = ["-UDNBOX_DIAG_S1_NATIVE_FLOOR", "-DDNBOX_DIAG_S1_NATIVE_FLOOR=" + str(native)]
        run(prefix + "-effective-macros", [*common, *override, "-E", "-P", macro_probe])
        libs = [library(prefix + "-" + n, engines[n], native) for n in ("reference", "candidate")]
        counted = [library(prefix + "-counted-" + n, engines[n], native, True) for n in ("reference", "candidate")]
        run(prefix + "-baseline-self", [runner, "numeric-small", libs[0], libs[0]])
        if native:
            text = engines["candidate"].read_text()
            anchor = "return (uint32_t)(int32_t)(dt * 2147483520.0f) << 1;"
            if text.count(anchor) != 2:
                raise ValueError("Unexpected phase-scale anchors")
            mutant = out / "mutant-shift.c"; mutant.write_text(text.replace(anchor, anchor.replace("<< 1", "<< 0"), 1))
            mutlib = library("mutant-shift", mutant, 1)
            run("mutant-shift", [runner, "numeric-small", libs[0], mutlib], expected=2)
            anchor = "< UINT32_C(0x9e000000)"
            if text.count(anchor) != 1:
                raise ValueError("Unexpected guard anchor")
            mutant = out / "mutant-guard.c"; mutant.write_text(text.replace(anchor, "<= UINT32_C(0x9e000000)", 1))
            mutlib = library("mutant-guard", mutant, 1, True)
            run("mutant-guard-safe-route", [runner, "route-small", counted[0], mutlib], expected=2)
        run(prefix + "-numeric", [runner, "numeric", *libs])
        run(prefix + "-safe-route", [runner, "route", *counted])
        run(prefix + "-call-witness", [runner, "witness", *libs, *counted])
        traces = []
        for name in ("reference", "candidate"):
            exe = out / (prefix + "-engine-" + name); trace = Path(str(exe) + ".bin")
            run("compile-" + exe.name, [*common, *override, '-DTEST_ENGINE_SOURCE="' + str(engines[name]) + '"',
                engine_driver, phaser, *engine_units, "-Wl,--gc-sections", "-lm", "-o", exe])
            run(exe.name, [exe, pack, trace]); traces.append(trace)
        if traces[0].read_bytes() != traces[1].read_bytes():
            receipt["status"] = "INTEGRATION_MISMATCH"; save()
            raise RuntimeError(prefix + " engine trace differs")
        receipt["integration"].append({"native_floor": native, "reference_engine": identity(engines["reference"]),
            "candidate_engine": identity(engines["candidate"]), "same_phaser_both_sides": identity(phaser),
            "traces": [identity(t) for t in traces], "equal": True})
        save()
    receipt["status"] = "HOST_PASS_NATIVE_UNMEASURED"
    receipt["completed_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    receipt["limitations"] = [
        "The host fm_floor_whole uses builtin floorf; native opcode behavior and image fit are untested.",
        "Safe routing spies longjmp before either floor conversion; no unsupported original conversion is evaluated.",
        "Integration uses inherited pointer masking, 17 frames per factory entry, and synchronous worker callbacks; no sustained full-bank or native schedule claim.",
        "Primitive numeric corpus is broad and exhausts signed [0.5,1] bins; it is not exhaustive over the complete admitted float domain.",
        "Source call counts and host elapsed time are not native retired-instruction or callback timing results."]
    save()
    print(json.dumps({"status": receipt["status"], "receipt": str(out / "receipt.json")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
