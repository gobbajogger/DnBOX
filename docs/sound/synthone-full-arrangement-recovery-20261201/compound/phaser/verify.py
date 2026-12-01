#!/usr/bin/env python3
"""Sequential host-only differential verification; never builds/runs native code."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time

BASE = "f4dc922ec54f675852b015ada0fe6500136b743e"
COMPACT_SHA = "038a617be26bfd9ca0d80c764f49c156ffc8769d6c606792ffc8d6a3091d8a76"
FLAGS_SHA = "033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc"


def identity(path):
    path = Path(path).resolve(); data = path.read_bytes()
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--flags", type=Path, required=True)
    p.add_argument("--native-commands", type=Path, required=True)
    p.add_argument("--compact-source", type=Path, required=True)
    p.add_argument("--engine-driver", type=Path, required=True)
    p.add_argument("--pack", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    source, out = a.source.resolve(), a.output.resolve()
    here = Path(__file__).resolve().parent
    if out.exists():
        raise ValueError("Use a new output directory")
    if identity(a.flags)["sha256"] != FLAGS_SHA or identity(a.compact_source)["sha256"] != COMPACT_SHA:
        raise ValueError("Flags or compact source changed")
    prep = json.loads((here / "preparation.json").read_text())
    for row in prep["candidates"].values():
        if identity(row["path"])["sha256"] != row["sha256"]:
            raise ValueError("Prepared source changed")
    for filename, info in prep["shared_frozen_sources"].items():
        if identity(source / filename)["sha256"] != info["sha256"]:
            raise ValueError("Shared source changed: " + filename)
    out.mkdir(parents=True)
    cc = shutil.which("cc")
    compiler = subprocess.check_output([cc, "--version"], text=True).splitlines()[0]
    flags = shlex.split(a.flags.read_text())
    if not all(t.startswith("-D") for t in flags):
        raise ValueError("Expected a definition-only release flag file")
    defs = ["-DX0X_HOST", "-DX0X_S1C=1", "-DX0X_SYNTHONE_PATCH=1", "-DX0X_ORIGINAL_SYNTH=1",
            "-DX0X_WOBBLE=0", "-DX0X_DEV_WOBBLE=0", "-DX0X_CORE_PLAN=3", "-DS1C_SPLIT_SPAN=256u", *flags]
    native = [json.loads(line)["command"] for line in a.native_commands.read_text().splitlines()
              if line.strip() and "firmware/src/dsp/s1c/s1u.c" in json.loads(line)["command"]]
    if len(native) != 1:
        raise ValueError("Expected one recorded native s1u compile command")
    # The external recipe contains additional flags, not the base profile's
    # split/fixed-control definitions. Extract those from the actual DSP unit.
    native_dsp_defs = [t for t in native[0] if t.startswith(("-DDNBOX_", "-DS1C_", "-DX0X_CORE_PLAN="))]
    defs += [t for t in native_dsp_defs if t not in defs]
    config = source / "firmware/src/dsp/s1c/s1c_config.h"
    common = [cc, "-std=c11", "-O2", "-fno-fast-math", "-ffp-contract=off",
              "-Werror=implicit-function-declaration", "-I" + str(source / "firmware/src"),
              "-I" + str(source / "firmware/src/dsp/s1c"), "-I" + str(source / "experiments/original_synth"),
              "-include", str(config), *defs]
    checked_sources = {name: identity(source / name) for name in (
        "firmware/src/dsp/s1c/s1u.h", "firmware/src/dsp/s1c/s1c_config.h",
        "firmware/src/dsp/fastmath.h", "firmware/hal/fm_mac.h", "firmware/src/dsp/s1c/s1c.h",
        "firmware/src/dsp/s1c/s1c_front.c", "firmware/src/dsp/s1pack/s1pack.c",
        "firmware/src/app/s1c_part.c", "firmware/src/dsp/dnbx_s1_envelope.c")}
    for name, info in checked_sources.items():
        frozen = subprocess.check_output(["git", "-C", str(source), "show", BASE + ":" + name])
        if hashlib.sha256(frozen).hexdigest() != info["sha256"]:
            raise ValueError("Source does not match frozen Git reference: " + name)
    receipt = {"status": "RUNNING", "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "reference_commit": BASE, "compiler": compiler, "cc": identity(cc),
               "flags": identity(a.flags), "definitions": defs, "driver": identity(__file__),
               "oracle": identity(here / "differential.c"), "shared_sources": checked_sources,
               "preparation": identity(here / "preparation.json"), "steps": [], "source_units": {},
               "native_command_receipt": identity(a.native_commands), "native_s1u_command": native[0],
               "native_dsp_definitions": native_dsp_defs,
               "native_builds": 0, "native_guests": 0}

    def save():
        (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")

    def run(name, command, expected=0):
        command = [str(s) for s in command]
        print(name, flush=True)
        start = time.monotonic()
        result = subprocess.run(command, cwd=source, capture_output=True, text=True)
        log = out / (name + ".log")
        log.write_text(result.stdout + result.stderr)
        rows = []
        for line in result.stdout.splitlines():
            if line.startswith("{"):
                rows.append(json.loads(line))
        record = {"name": name, "command": command, "cwd": str(source), "returncode": result.returncode,
                  "expected_returncode": expected, "wall_seconds_diagnostic_only": time.monotonic() - start,
                  "log": identity(log), "results": rows}
        receipt["steps"].append(record); save()
        if result.returncode != expected:
            receipt["status"] = "FAILED"; save()
            print(result.stdout[-3000:] + result.stderr[-3000:], flush=True)
            raise RuntimeError(name + " returned " + str(result.returncode))
        if expected == 2 and (not rows or rows[0].get("status") != "MISMATCH"):
            raise RuntimeError("Mutant failed without a normal differential mismatch")
        return record

    def library(name, code, has_cos=False, libm=False, instrument=False):
        unit = out / (name + "-s1u.c")
        if instrument:
            code = code.replace(
                "    if (bits.u - 0x3c800000u <= 0x03000000u)\n        return fm_sin_pi(angle + 0.5f * FM_PI);\n    return cosf(angle);",
                "    if (bits.u - 0x3c800000u <= 0x03000000u) {\n        ++phaser_probe_paths[0];\n        return fm_sin_pi(angle + 0.5f * FM_PI);\n    }\n    ++phaser_probe_paths[1];\n    return cosf(angle);",
            )
        unit.write_text(code)
        wrapper = out / (name + "-wrapper.c")
        prefix = "#include <stdint.h>\nstatic uint64_t phaser_probe_paths[2];\n"
        if libm:
            prefix += "#undef S1C_FASTMATH\n"
        wrapper.write_text(prefix + '#include "' + str(unit) + '"\n' +
            '__attribute__((visibility("default"))) void probe_phaser(s1u_phaser *p, float *l, float *r, float pm, float rate, float width, float feedback, float sr) { s1u_phaser_run(p,l,r,pm,rate,width,feedback,sr); }\n' +
            '__attribute__((visibility("default"))) float probe_cosine(float x) { return ' + ("phaser_stage_cos" if has_cos else "cosf") + '(x); }\n' +
            '__attribute__((visibility("default"))) uint64_t probe_path(unsigned i) { return phaser_probe_paths[i]; }\n')
        so = out / (name + ".so")
        receipt["source_units"][name] = {"source": identity(unit), "wrapper": identity(wrapper),
                                               "libm": libm, "instrumented": instrument}
        run("compile-" + name, [*common, "-fPIC", "-shared", "-fvisibility=hidden",
            "-fsanitize=undefined,float-cast-overflow", "-fno-sanitize-recover=all", wrapper, "-lm", "-o", so])
        return so

    codes = {name: Path(row["path"]).read_text() for name, row in prep["candidates"].items()}
    baseline = library("baseline", codes["base"])
    runner = out / "differential"
    run("compile-oracle", [*common, here / "differential.c", "-ldl", "-lm", "-o", runner])
    run("baseline-self", [runner, "public", baseline, baseline])
    # Normal-completing red gates establish detection before candidate verdicts.
    mut1 = library("mutant-coefficient", codes["coefficients"].replace("-3.14159f * width / sr", "-3.14159f * (width + 1.0f) / sr"))
    run("mutant-coefficient", [runner, "public", baseline, mut1], expected=2)
    mut2 = library("mutant-cosine-domain", codes["cosine"].replace("<= 0x03000000u", "<= 0x04800000u"), has_cos=True)
    run("mutant-cosine-domain", [runner, "cosine-directed", baseline, mut2], expected=2)
    c1 = library("coefficients", codes["coefficients"])
    c2 = library("cosine", codes["cosine"], has_cos=True)
    combined = library("combined", codes["composed-preview"], has_cos=True)
    run("public-fastmath", [runner, "public", baseline, c1, c2, combined])
    run("cosine-exhaustive", [runner, "cosine-exhaustive", baseline, c2])
    witness = library("cosine-instrumented", codes["cosine"], has_cos=True, instrument=True)
    result = run("public-path-witness", [runner, "public", baseline, witness])
    path = result["results"][-1]
    if not path.get("guard_hits") or not path.get("guard_fallbacks"):
        raise RuntimeError("Both real cosine paths were not exercised")
    libm = [library("libm-" + name, codes[name], has_cos=name in ("cosine", "composed-preview"), libm=True)
            for name in ("base", "coefficients", "cosine", "composed-preview")]
    run("public-libm", [runner, "public", *libm])
    # Explicit source-unit replacement prevents a same-s1u integration false pass.
    frozen_engine = out / "engine-reference-s1c.c"
    frozen_engine.write_bytes(subprocess.check_output(["git", "-C", str(source), "show", BASE + ":firmware/src/dsp/s1c/s1c.c"]))
    engine_sources = [source / n for n in ("firmware/src/dsp/s1c/s1c_front.c", "firmware/src/dsp/s1pack/s1pack.c",
                      "firmware/src/app/s1c_part.c", "firmware/src/dsp/dnbx_s1_envelope.c")]
    traces = []
    receipt["integration"] = {"reference_engine": identity(frozen_engine),
                              "candidate_engine": identity(a.compact_source), "engine_driver": identity(a.engine_driver),
                              "pack": identity(a.pack), "comparisons": []}
    for name, engine, shared in (("engine-reference", frozen_engine, out / "baseline-s1u.c"),
                                  ("engine-composed", a.compact_source.resolve(), out / "combined-s1u.c")):
        exe, trace = out / name, out / (name + ".bin")
        receipt["integration"]["comparisons"].append({"name": name, "engine_source": identity(engine), "s1u_translation_unit": identity(shared)})
        run("compile-" + name, [*common, "-ffunction-sections", "-fdata-sections",
            '-DTEST_ENGINE_SOURCE="' + str(engine) + '"', a.engine_driver.resolve(), shared, *engine_sources,
            "-Wl,--gc-sections", "-lm", "-o", exe])
        run(name, [exe, a.pack.resolve(), trace]); traces.append(trace)
    if traces[0].read_bytes() != traces[1].read_bytes():
        receipt["status"] = "INTEGRATION_MISMATCH"; save(); raise RuntimeError("Engine trace differs")
    receipt["integration"]["trace_equal"] = True
    receipt["integration"]["traces"] = [identity(p) for p in traces]
    receipt["integration"]["limitations"] = "Inherited engine driver zeros its documented pointer fields before state serialization; this is not a pointer-offset oracle. Full phaser public state comparison above excludes no bytes. Factory coverage is 17 frames per 907 entries, plus directed worker/owner/envelope/delay cases; not a sustained full-bank qualification."
    receipt["status"] = "HOST_EXACTNESS_PASS_NATIVE_UNMEASURED"
    receipt["completed_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    save()
    print(json.dumps({"status": receipt["status"], "receipt": str(out / "receipt.json"),
                      "integration_bytes": traces[0].stat().st_size}, indent=2), flush=True)


if __name__ == "__main__":
    main()
