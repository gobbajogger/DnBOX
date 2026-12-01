"""Freeze matched scenes or run one unchanged strict replay of an audited candidate."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

R = Path(__file__).resolve().parent
ROOT = R.parent
SOURCE = ROOT / "firmware"
FIXTURE = SOURCE / "docs/engineering-delivery/synth-one-realtime-handoff/fixture"
BENCH = R / "baseline-benchmark"
BASE = "a75116c5f96cbd975feb18aff89a18f3b29e4041"
SCENES = {
    660: ("b", "stage-elite-p660-owner-b-cold", "elite-p660-owner-b-cold-8s"),
    893: ("a", "stage-elite-p893-owner-a-wet-cold", "elite-p893-owner-a-wet-cold-8s"),
}


def identity(path):
    path = Path(path).resolve()
    data = path.read_bytes()
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def git(source, *args):
    return subprocess.check_output(["git", "-C", str(source), *args], text=True).strip()


def checked_build(path, model):
    receipt = json.loads(path.read_text())
    assert receipt["status"] == "PASS" and receipt["model"] == model
    assert receipt["build"]["returncode"] == receipt["audit"]["returncode"] == receipt["idle_audit"]["returncode"] == 0
    assert "--direct" in receipt["audit"]["command"] and "--s1-permanent" in receipt["audit"]["command"]
    source = Path(receipt["source_checkout"])
    assert git(source, "rev-parse", "HEAD") == receipt["source_after"]["commit"]
    assert git(source, "status", "--porcelain", "--untracked-files=no") == ""
    assert receipt["source_before"] == receipt["source_after"]
    assert receipt["flags"]["sha256"] == "033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc"
    for name in ("app", "elf", "app_tail", "xdata", "unbundled_package"):
        assert identity(receipt["artifacts"][name]["path"]) == receipt["artifacts"][name]
    return receipt, source


def fixtures():
    pins = {"project.c": "cc262e4098c98a701c938c4dbfbbad00bf7960526b3f77ac17ed159c4ebd1c3d",
            "project-builder": "9d3f43a137c2f55deb4460df52dde0319db09aee0215f634e82285ee97308d11",
            "stage.py": "cf11dc1c82c03d18c07d709d9b605bb1d24ff9e63339e9a707fcd5ec5b598182",
            "replay.py": "177434551c4d9140ccd89448930e020b65daa7b204c75c7ebe1e7d19c6a9b02e",
            "parameter_witness.py": "2c907053dfa7de4a75c7303fe97185928055a580891fa5e3270f4986e9e9dd4d"}
    result = {name: identity(FIXTURE / name) for name in pins}
    assert all(result[name]["sha256"] == digest for name, digest in pins.items())
    return result


def paths(label, preset):
    owner, baseline_stage, baseline_run = SCENES[preset]
    case = f"{label}-elite-p{preset}-owner-{owner}"
    return owner, BENCH / baseline_stage, BENCH / baseline_run, BENCH / ("stage-" + case), BENCH / (case + "-8s")


def stage_one(args, build, source, preset, context):
    owner, baseline, baseline_run, stage, output = paths(args.label, preset)
    receipt_path = BENCH / (stage.name + "-receipt.json")
    assert not stage.exists() and not receipt_path.exists()
    md = Path(build["artifacts"]["elf"]["path"]).parent
    command = [sys.executable, "-B", str(FIXTURE / "stage.py"), str(SOURCE), "elite", str(stage),
               "--build", str(md.parent), "--six-held", "--s1-owner", owner, "--preset", str(preset),
               "--mixer-delay", "85", "--split-pack", str(R / "nightly-payloads/s1-906.pack"),
               "--controller-template", str(R / "package-archive/DnBOX-0.0.31-SMK37-Elite.fwsc")]
    if preset == 893:
        command.append("--wet-effects")
    receipt = dict(context, status="STAGING", started_utc=now(), command=command, preset=preset, owner=owner)
    save(receipt_path, receipt)
    log = BENCH / (stage.name + ".log")
    with log.open("w") as stream:
        proc = subprocess.run(command, cwd=SOURCE, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                              stdout=stream, stderr=subprocess.STDOUT)
    receipt.update(returncode=proc.returncode, log=identity(log))
    save(receipt_path, receipt)
    proc.check_returncode()
    actual, expected = [json.loads((directory / "inputs.json").read_text()) for directory in (stage, baseline)]
    for key in ("model", "controller_sha256", "fdata_sha256", "fittab_sha256", "fittab_location", "fittab_offset",
                "mixer_delay_909", "authored_parameter_words", "preset_a", "preset_b", "arp_a", "s1_owner",
                "project_sha256", "sample_frames", "sample_rate", "sample_sha256"):
        assert actual[key] == expected[key], (key, actual[key], expected[key])
    assert len(actual["authored_parameter_words"]) == 150
    assert actual["wet_effects_enabled"] == (preset == 893)
    assert (stage / "project.objects").read_bytes() == (baseline / "project.objects").read_bytes()
    new_seed, old_seed = [(d / "seed.bin").read_bytes() for d in (stage, baseline)]
    assert len(new_seed) == len(old_seed) == 0x100000 and new_seed[0x9d000:] == old_seed[0x9d000:]
    sys.path.insert(0, str(SOURCE / "tools"))
    import add_ctl
    package = (stage / "bench.fwsc").read_bytes()
    opened = add_ctl._open(add_ctl.logical_of(package)[1])
    native = (md / "x0x.bin").read_bytes()
    assert opened["area"][0x120:0x120 + len(native)] == native
    assert add_ctl.add(package, None) == Path(build["artifacts"]["unbundled_package"]["path"]).read_bytes()
    tail = (md / "app-tail.bin").read_bytes()
    tail_start = 0x120 + add_ctl.CODE_MAX + add_ctl.BLE_SIZE
    assert len(tail) == 1295 and opened["area"][tail_start:tail_start + len(tail)] == tail
    receipt.update(status="FROZEN_READY", ended_utc=now(), baseline_stage=str(baseline),
                   stage_files={name: identity(stage / name) for name in ("inputs.json", "seed.bin", "project.objects", "bench.fwsc")},
                   full150_equal=True, project_objects_equal=True, nonprotected_seed_equal=True,
                   nonprotected_seed_sha256=hashlib.sha256(new_seed[0x9d000:]).hexdigest(),
                   package_controller_only_recomposition=True, native_app_and_fresh1295_tail=True)
    save(receipt_path, receipt)
    print(json.dumps({"status": receipt["status"], "preset": preset, "receipt": identity(receipt_path)}), flush=True)


def replay_one(args, build, source, context):
    preset = args.preset
    owner, baseline, baseline_run, stage, output = paths(args.label, preset)
    stage_receipt_path = BENCH / (stage.name + "-receipt.json")
    staged = json.loads(stage_receipt_path.read_text())
    assert staged["status"] == "FROZEN_READY" and staged["elite_build"] == context["elite_build"]
    assert all(identity(stage / name) == value for name, value in staged["stage_files"].items())
    receipt_path = BENCH / (output.name + "-execution.json")
    assert not output.exists() and not receipt_path.exists()
    channel = 0x91 if owner == "a" else 0x92
    usb = ";".join(f"{4400+3*i}:{channel:02x}{note:02x}58" for i, note in enumerate((48, 52, 55, 59, 62, 65)))
    previous = json.loads((BENCH / (baseline_run.name + "-execution.json")).read_text())
    assert previous["usb_script"] == usb
    command = [sys.executable, "-B", str(FIXTURE / "replay.py"), str(source),
               str(R / "public-build/release/fm1-live"), build["artifacts"]["elf"]["path"], str(stage), str(output),
               "--offsets", "0", "--layout", str(BENCH / "layouts/target-layout.bin"), "--dma-witness", "--duration-ms", "8000"]
    receipt = dict(context, status="RUNNING", started_utc=now(), command=command, preset=preset, owner=owner,
                   stage_receipt=identity(stage_receipt_path), stage_inputs=staged["stage_files"], usb_script=usb,
                   strict_clock_mhz=360, duration_ms=8000, offset_ms=0, target_peak_us=10809,
                   guards_enabled=True, dma_witness=True, profiling=False, authored_parameter_gate_count=150)
    save(receipt_path, receipt)
    print(json.dumps({"status": "STARTING", "preset": preset, "output": str(output)}), flush=True)
    log = BENCH / (output.name + "-replay.log")
    start = time.monotonic()
    with log.open("w") as stream:
        process = subprocess.Popen(command, cwd=source, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                                   stdout=stream, stderr=subprocess.STDOUT)
        receipt["replay_pid"] = process.pid
        save(receipt_path, receipt)
        code = process.wait()
    receipt.update(returncode=code, seconds=round(time.monotonic() - start, 3), ended_utc=now(), replay_log=identity(log))
    report_path = output / "report.json"
    if report_path.exists():
        result = json.loads(report_path.read_text())["results"][0]
        receipt.update(status="CANDIDATE_PASS" if result["pass"] and code == 0 else "CANDIDATE_SCORED_FAIL",
                       result=result, report=identity(report_path))
    else:
        receipt["status"] = "SETUP_OR_EXECUTION_FAIL"
    receipt["stage_inputs_unchanged"] = all(identity(stage / n) == v for n, v in staged["stage_files"].items())
    save(receipt_path, receipt)
    print(json.dumps({"status": receipt["status"], "seconds": receipt["seconds"], "receipt": identity(receipt_path),
                      "result": receipt.get("result")}), flush=True)
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("stage", "replay"))
    parser.add_argument("--elite-receipt", required=True, type=Path)
    parser.add_argument("--pro-receipt", required=True, type=Path)
    parser.add_argument("--label", required=True)
    parser.add_argument("--preset", choices=(660, 893), type=int)
    args = parser.parse_args()
    assert args.label.replace("-", "").isalnum()
    build, source = checked_build(args.elite_receipt, "elite")
    pro, pro_source = checked_build(args.pro_receipt, "pro")
    assert build["source_after"] == pro["source_after"] and source == pro_source
    # Permit only this exact declaration-only header delta; every type/member
    # remains byte-identical to the pinned baseline after removing that block.
    assert build["source_after"]["commit"] == "7eaab7d13e2d05434040dd20d823595445dbdf3a"
    headers = git(source, "diff", "--name-only", BASE, "--", "firmware/**/*.h").splitlines()
    assert set(headers) == {"firmware/hal/fm_mac.h", "firmware/src/dsp/s1c/s1u.h"}, headers
    header_path = source / "firmware/src/dsp/s1c/s1u.h"
    header = header_path.read_bytes()
    assert hashlib.sha256(header).hexdigest() == "331bd528c5eb7cfcfb02ae664c370a9561d84d101777d846225b09b0b0c6e463"
    declaration = b'#if DNBOX_DIAG_S1_FIXED_WET_COEFFS\n/* Private per-render cache: initialize coefficients[0] negative, and reuse\n * only while width and sample rate remain identical. NULL keeps fallback. */\nvoid s1u_phaser_run_cached(s1u_phaser *p, float *l, float *r, float mix, float rate,\n                          float width_hz, float feedback, float sr, float coefficients[2]);\n#endif\n'
    assert header.count(declaration) == 1
    stripped_header = header.replace(declaration, b"", 1)
    baseline_header = subprocess.check_output(["git", "-C", str(source), "show", BASE + ":firmware/src/dsp/s1c/s1u.h"])
    assert stripped_header == baseline_header
    assert hashlib.sha256(baseline_header).hexdigest() == "6ce036dfb26ff4d6713b7eb958b3c65de57e855881325b96896f42eb1c1e308a"
    header_gate = dict(header=identity(header_path), declaration_only=True,
                      removed_declaration_sha256=hashlib.sha256(declaration).hexdigest(),
                      stripped_header_sha256=hashlib.sha256(stripped_header).hexdigest(),
                      exact_baseline_header_equal=True)
    assert identity(source / "experiments/sound-hardware-v1/selected-native/run.py")["sha256"] == "8a293578a63399fcedc65cd68ae976f9f77516007e4e73ec50350d1d6410b152"
    assert identity(R / "public-build/release/fm1-live")["sha256"] == "cc5d6787ecded77cf8551643c056a3b09da550c97e648939d7c39981292c7ed9"
    layout = identity(BENCH / "layouts/target-layout.bin")
    assert layout["sha256"] == "dc0e77484c0539922e517cf1e13e20e59a8f5705d4f2015fe5d8f87a8a2d38a4"
    symbols = subprocess.check_output(["nm", "-S", build["artifacts"]["elf"]["path"]], text=True, stderr=subprocess.DEVNULL)
    bass = next(line.split() for line in symbols.splitlines() if line.endswith(" original_bass"))
    assert int(bass[1], 16) == 2 * struct.unpack_from("<I", (BENCH / "layouts/target-layout.bin").read_bytes())[0]
    context = dict(scope="Matched compact phaser-cache candidate measurement; not full qualification", native_source=build["source_after"],
                   elite_build=identity(args.elite_receipt), pro_build=identity(args.pro_receipt), fixture_files=fixtures(),
                   fixture_context=git(SOURCE, "rev-parse", "HEAD"), layout=layout, header_layout_gate=header_gate, layout_reuse_basis="Identical flags and persistent types: exact six-line API declaration removed reproduces baseline header bytes; original_bass native symbol size checked",
                   elf=build["artifacts"]["elf"], emulator=identity(R / "public-build/release/fm1-live"), driver=identity(__file__))
    if args.action == "stage":
        for preset in (660, 893):
            stage_one(args, build, source, preset, context)
        return 0
    assert args.preset is not None
    return replay_one(args, build, source, context)


if __name__ == "__main__":
    raise SystemExit(main())
