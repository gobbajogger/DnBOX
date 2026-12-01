#!/usr/bin/env python3
"""Prepare or build exact candidate commits without modifying the source owner.

Preparation is the default. Native compilation requires an explicit --build.
Each full candidate SHA receives its own shared Git clone and evidence directory.
No baseline rebuild, network operation, publication, or device operation is used.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SHARED_DEFAULT = Path("/workspace/scratch/5783b5fcc0f0/build-inputs")
TC_NAME = "jieli-linux-toolchains-20260730.1"
SDK_NAME = "fw-AC79_AIoT_SDK-AC79NN_SDK_V1.2.14_2026-10-13"
COMPILER_SHA = "c45189ee624de0430deb0db02e6dce171fb5538e7fe323e3964dc8ac6236240f"
SDK_PINS = {
    "cpu/wl82/tools/uboot.boot": "64ccc63e4df3238046fadb200f1b134311d8fe6ec6e3ccb8c8b81379231b867e",
    "cpu/wl82/tools/cfg_tool.bin": "276579954f076886a6a7694f65dc71c034a63a2c204b76749065c0ac7b010d1b",
    "cpu/wl82/tools/cfg/eq_cfg_hw.bin": "179ac9f4501d2cf8c3bdbc06fcda1e46228b7ace7e339342c767bb6568de57d8",
}
INPUT_PINS = {
    "nightly-direct-flags.txt": (3195, "033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc"),
    "nightly-payloads/s1-906.pack": (85380, "d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43"),
    "nightly-payloads/slot1.img": (60237, "77ae0a208740797b35f5a92164980e8a48b1529e5c003ff9e706481719500cf8"),
    "nightly-payloads/slot2.img": (50061, "5c87d668124fff63d092acb0493c94515a9010463c148c0fc9bf522bea0ee947"),
    "nightly-payloads/published-controller.bin": (61552, "a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984"),
    "nightly-payloads/elite-published-ota.bin": (8724, "800c5ea56487f85c047466ed4e3970b2d070c4f73551582c926e3de82622d4fa"),
    "nightly-payloads/pro-published-ota.bin": (8718, "67ffe2a63fc555e0462f0e0ab783f510cecb7a64fa870a4d3a1a007644a6b9b4"),
}
SPARSE = ["LICENSES", "assets", "ble", "docs", "experiments/original_synth",
          "experiments/wobble", "firmware", "host", "releases", "scripts", "tests", "tools", "web"]
DSP = "docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp"
REQUIRED = ["AGENTS.md", "RULES.md", "tools/build.py", "tools/fm1pkg_make.py",
            "tools/check_original_inputs.py", "tools/check_locked_settings.py",
            "tools/engine_memory_report.py", "firmware/app.ld", "ble/ctl/src/config.c",
            DSP + "/build-diagnostic.py", DSP + "/realtime-playback/direct-settings.json",
            DSP + "/../fixture/cold-units.txt"]
GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT_ENV.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def describe(path):
    path = Path(path)
    return {"path": str(path), "resolved_path": str(path.resolve()),
            "bytes": path.stat().st_size, "sha256": sha(path)}


def write_json(path, data):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], env=GIT_ENV,
                                   text=True, stderr=subprocess.PIPE).strip()


def identity(repo):
    return {"commit": git(repo, "rev-parse", "HEAD"),
            "tree": git(repo, "rev-parse", "HEAD^{tree}"),
            "status": git(repo, "status", "--porcelain", "--untracked-files=normal")}


def verify_source(source, commit, tree):
    actual = identity(source)
    if actual != {"commit": commit, "tree": tree, "status": ""}:
        raise ValueError("Isolated source is not exact and clean: " + json.dumps(actual))
    return actual


def linked(target, origin):
    if not origin.exists():
        raise ValueError(f"Missing shared input: {origin}")
    if target.is_symlink():
        if target.resolve() != origin.resolve():
            raise ValueError(f"Wrong existing shared-input link: {target}")
    elif target.exists():
        raise ValueError(f"Shared-input path is not a symlink: {target}")
    else:
        target.symlink_to(origin.resolve(), target_is_directory=origin.is_dir())


def verify_inputs(shared):
    tc, sdk = shared / TC_NAME, shared / SDK_NAME
    compiler = describe(tc / "pi32v2/bin/clang")
    if compiler["sha256"] != COMPILER_SHA or not os.access(compiler["path"], os.X_OK):
        raise ValueError("Runnable compiler does not match the retained immutable pin")
    version = subprocess.check_output([compiler["path"], "--version"], text=True, timeout=15)
    if "clang version 4.0.1" not in version:
        raise ValueError("Unexpected native compiler version")
    sdks = {}
    for name, expected in SDK_PINS.items():
        item = describe(sdk / name)
        if item["sha256"] != expected:
            raise ValueError("SDK pin mismatch: " + name)
        sdks[name] = item
    payloads = {}
    for name, (size, expected) in INPUT_PINS.items():
        item = describe(shared / name)
        if item["bytes"] != size or item["sha256"] != expected:
            raise ValueError("Payload pin mismatch: " + name)
        payloads[name] = item
    tools = {name: describe(tc / "pi32v2/bin" / name)
             for name in ("clang", "ld", "LLVMgold.so", "nm", "objcopy", "objdump")}
    return {"compiler_version": version.splitlines()[0], "tools": tools,
            "sdk": sdks, "payloads": payloads}


def source_files(source):
    names = subprocess.check_output(["git", "-C", str(source), "ls-files", "-z"], env=GIT_ENV)
    entries = {}
    for raw in names.split(b"\0"):
        if not raw:
            continue
        name = os.fsdecode(raw)
        path = source / name
        if path.is_symlink():
            entries[name] = {"symlink": os.readlink(path)}
        elif path.is_file():
            entries[name] = {"bytes": path.stat().st_size, "sha256": sha(path)}
    return entries


def build_environment(out):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("X0X_", "DNBOX_", "JIELI_", "GIT_", "FM1_", "FELUCCA_"))
           and k not in ("BOARD", "MODEL", "AC79_SDK", "SDK_LOCAL")}
    env.update(JIELI_TOOLCHAIN=str(out / "dependencies/toolchain"),
               AC79_SDK=str(out / "dependencies/sdk"), JIELI_DOCKER="0",
               X0X_S1C="1", X0X_SYNTHONE_PATCH="1", X0X_DEV_PADCAL="0",
               X0X_FITTAB_IN_APP="1", X0X_FITTAB_RODATA="1", X0X_JOBS="4",
               DNBOX_LOCAL_S1_906_PACK=str(out / "inputs/s1-906.pack"),
               DNBOX_LOCAL_FIVE_BREAKS=str(out / "inputs"),
               X0X_GEN_CACHE=str(out / "generated-cache"),
               PYTHONDONTWRITEBYTECODE="1", GIT_OPTIONAL_LOCKS="0",
               GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0", TMPDIR=str(out / "tmp"))
    return env


def run_logged(command, source, env, log, timeout):
    start = time.monotonic()
    with log.open("w") as stream:
        try:
            result = subprocess.run(command, cwd=source, env=env, stdout=stream,
                                    stderr=subprocess.STDOUT, timeout=timeout)
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = 124
            stream.write(f"\nTimed out after {timeout} seconds\n")
    return {"command": [str(x) for x in command], "exit": code,
            "seconds": round(time.monotonic() - start, 3),
            "log": str(log), "log_sha256": sha(log)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-repo", "--candidate-repo", type=Path, required=True)
    p.add_argument("--commit", required=True, help="Exact full 40-character candidate commit")
    p.add_argument("--expected-tree", help="Optional independently supplied full tree SHA")
    p.add_argument("--output", type=Path, help="New run directory inside this validation directory")
    p.add_argument("--inputs", type=Path, default=SHARED_DEFAULT)
    p.add_argument("--build", action="store_true", help="Run both native builds after preparation")
    p.add_argument("--timeout", type=int, default=300)
    a = p.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", a.commit):
        p.error("--commit must be a full lowercase SHA, not a moving branch name")
    if a.expected_tree and not re.fullmatch(r"[0-9a-f]{40}", a.expected_tree):
        p.error("--expected-tree must be a full lowercase SHA")
    if not 30 <= a.timeout <= 1800:
        p.error("--timeout must be between 30 and 1800 seconds")
    owner, shared = a.source_repo.resolve(strict=True), a.inputs.resolve(strict=True)
    if git(owner, "rev-parse", a.commit + "^{commit}") != a.commit:
        raise ValueError("Candidate commit is not available from the supplied object source")
    tree = git(owner, "rev-parse", a.commit + "^{tree}")
    if a.expected_tree and a.expected_tree != tree:
        raise ValueError("Candidate tree does not match --expected-tree")
    out = (a.output or HERE / "runs" / a.commit).resolve()
    if HERE not in out.parents or out == owner or owner in out.parents:
        raise ValueError("Output must stay inside this validation directory and outside the owner checkout")
    if out.exists() and not (out / "native-build.json").is_file():
        raise ValueError("Existing run directory has no preparation manifest; refusing to reuse it")
    inputs_before = verify_inputs(shared)
    out.mkdir(parents=True, exist_ok=True)
    for name in ("logs", "inputs", "dependencies", "tmp"):
        (out / name).mkdir(exist_ok=True)
    record_path = out / "native-build.json"
    if record_path.exists():
        old = json.loads(record_path.read_text())
        if old["source"]["commit"] != a.commit or old["source"]["tree"] != tree:
            raise ValueError("Existing run belongs to another source identity")
        if old.get("models"):
            raise ValueError("Existing run has native build evidence; choose a fresh --output directory")
    linked(out / "dependencies/toolchain", shared / TC_NAME)
    linked(out / "dependencies/sdk", shared / SDK_NAME)
    for name in INPUT_PINS:
        linked(out / "inputs" / Path(name).name, shared / name)
    source = out / "source"
    owner_before = identity(owner)
    if not source.exists():
        subprocess.run(["git", "clone", "--shared", "--no-checkout", "--no-tags",
                        str(owner), str(source)], env=GIT_ENV, check=True)
        git(source, "config", "core.hooksPath", "/dev/null")
        git(source, "config", "gc.auto", "0")
        git(source, "sparse-checkout", "set", "--cone", *SPARSE)
        git(source, "checkout", "--detach", a.commit)
    before = verify_source(source, a.commit, tree)
    for name in REQUIRED:
        if not (source / name).is_file():
            raise ValueError("Required source input not materialized: " + name)
    env = build_environment(out)
    manifest = {"schema": 1, "status": "PREPARING", "source": before,
                "source_checkout": str(source), "source_object_repository": str(owner),
                "owner_before": owner_before, "owner_role": "Read-only Git objects; working changes are not copied",
                "sparse_materialization": git(source, "sparse-checkout", "list").splitlines(),
                "verified_inputs": inputs_before, "models": {}, "checks": [],
                "version": "0.0.31", "hardware_tested": False,
                "full_product_gate": "Not run; this runner qualifies native compilation and memory only",
                "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "host": {"platform": platform.platform(), "python": sys.version},
                "runner": describe(Path(__file__)), "trace_wrapper": describe(HERE / "native_trace.py"),
                "environment": {k: v for k, v in env.items()
                                if k.startswith(("X0X_", "DNBOX_", "JIELI_"))
                                or k in ("AC79_SDK", "PYTHONDONTWRITEBYTECODE", "TMPDIR")}}
    write_json(record_path, manifest)
    try:
        for label, command in [
            ("original-inputs", [sys.executable, "-B", "tools/check_original_inputs.py", "--json"]),
            ("locked-settings", [sys.executable, "-B", "tools/check_locked_settings.py"]),
        ]:
            check = run_logged(command, source, env, out / "logs" / (label + ".log"), 30)
            manifest["checks"].append({"name": label, **check})
            if check["exit"]:
                raise ValueError(label + " failed; see " + check["log"])
        closure_before = source_files(source)
        write_json(out / "source-files.json", closure_before)
        manifest["source_files_manifest"] = describe(out / "source-files.json")
        manifest["source_files_materialized"] = len(closure_before)
        manifest["status"] = "PREPARED"
        write_json(record_path, manifest)
        if a.build:
            for model in ("elite", "pro"):
                command = [sys.executable, "-B", str(HERE / "native_trace.py"),
                           "--map", str(out / f"native-{model}.map"),
                           "--commands", str(out / f"native-{model}-commands.jsonl"),
                           DSP + "/build-diagnostic.py", model, "--profile", "nightly-direct-" + model,
                           "--flags", str(out / "inputs/nightly-direct-flags.txt"),
                           "--settings", DSP + "/realtime-playback/direct-settings.json",
                           "--nightly-version", "0.0.31"]
                print("Building", model, "at", a.commit, flush=True)
                row = run_logged(command, source, env, out / "logs" / f"native-{model}.log", a.timeout)
                prefix = source / "build" / ("nightly-direct-" + model)
                board = "smk37-elite" if model == "elite" else "smk37"
                mdir = prefix / board
                paths = {"app": mdir / "x0x.bin", "elf": mdir / "x0x.elf", "app_tail": mdir / "app-tail.bin",
                         "ota": mdir / "loader/ota.bin", "loader": mdir / "loader/loader.bin",
                         "loader_elf": mdir / "loader/loader.elf", "xdata": mdir / "xdata.img",
                         "font_header": mdir / "gen/felucca_font.h", "map": out / f"native-{model}.map",
                         "commands": out / f"native-{model}-commands.jsonl",
                         "unbundled_package": prefix / ("x0x-" + board + ".fwsc")}
                row["artifacts"] = {name: describe(path) for name, path in paths.items() if path.is_file()}
                body = Path(row["log"]).read_text()
                row["summary"] = [line for line in body.splitlines() if any(mark in line for mark in
                                  ("XIP free:", "pool ", "RAM .data", "XDATA:", "FITTAB:", "error:", "overflow", "FAIL"))]
                commands = paths["commands"]
                if commands.is_file():
                    starts = [json.loads(line) for line in commands.read_text().splitlines()
                              if json.loads(line).get("event") == "start"]
                    app_compiles = [c["command"] for c in starts if isinstance(c["command"], list)
                                    and "-c" in c["command"] and
                                    c["command"][c["command"].index("-c") + 1].endswith("/src/x0x.c")]
                    row["actual_app_compile_commands"] = app_compiles
                    row["actual_app_feature_defines"] = [[x for x in command if x.startswith("-D")]
                                                         for command in app_compiles]
                if row["exit"] == 0:
                    needed = {"app", "elf", "app_tail", "xdata", "map", "commands", "unbundled_package"}
                    if not needed.issubset(row["artifacts"]):
                        raise ValueError(model + " succeeded without required native artifacts")
                    memory = run_logged([sys.executable, "-B", "tools/engine_memory_report.py",
                                         str(paths["elf"]), "--model", model,
                                         "--nm", str(out / "dependencies/toolchain/pi32v2/bin/nm")],
                                        source, env, out / "logs" / f"memory-{model}.log", 30)
                    row["memory_check"] = memory
                    row["native_pass"] = memory["exit"] == 0
                else:
                    row["native_pass"] = False
                manifest["models"][model] = row
                write_json(record_path, manifest)
                print(json.dumps({"model": model, "exit": row["exit"], "native_pass": row["native_pass"],
                                  "summary": row["summary"]}), flush=True)
            manifest["status"] = "PASS" if all(v["native_pass"] for v in manifest["models"].values()) else "FAIL"
        manifest["source_after"] = verify_source(source, a.commit, tree)
        if closure_before != source_files(source):
            raise ValueError("Materialized tracked source inputs changed during validation")
        if inputs_before != verify_inputs(shared):
            raise ValueError("Immutable shared inputs changed during validation")
        manifest["source_inputs_unchanged"] = True
        manifest["shared_inputs_unchanged"] = True
    except BaseException as exc:
        manifest["status"] = "ERROR"
        manifest["error"] = str(exc)
        raise
    finally:
        manifest["owner_after"] = identity(owner)
        manifest["completed_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        write_json(record_path, manifest)
    print(json.dumps({"status": manifest["status"], "commit": a.commit, "tree": tree,
                      "output": str(out), "receipt_sha256": sha(record_path)}), flush=True)
    return 0 if manifest["status"] in ("PREPARED", "PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
