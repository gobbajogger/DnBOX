#!/usr/bin/env python3
"""Run exact-candidate packages in two finite 24-second strict DMA replays.

Adapted from the validated final runner, SHA-256
469c90b64770c77475f7f60ff2f07559d7ed24793ceef76c4c5c00aa75551de7.
The loaded playback fixture is unchanged. Measurements are always read from the
new candidate captures; no hardware, network, or publication operation is used.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time

sys.dont_write_bytecode = True
from candidate_artifacts import (EMULATOR, EMU_SHA, HERE, MODELS, SCORERS,
    checked_file, describe, load_run, require, sha, write_json)

DURATION_MS = 24000
CPU_MHZ = 360
MAX_RENDER_US = 10809
KEY_EVENTS = "3550:SEQ PLAY,3600:SEQ PLAY^"
USB_EVENTS = "4400:913058;4403:913458;4406:913758;4409:913b58;4412:913e58;4415:914158"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--commit", required=True, help="Exact full candidate commit")
    parser.add_argument("--emulator", type=Path, default=EMULATOR)
    parser.add_argument("--timeout", type=int, default=900, help="Finite wall-time limit per model")
    parser.add_argument("--workers", type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    if not 60 <= args.timeout <= 1800:
        parser.error("--timeout must be between 60 and 1800 seconds")
    out, source, native = load_run(args.run, args.commit)
    emulator = args.emulator.resolve(strict=True)
    require(os.access(emulator, os.X_OK) and sha(emulator) == EMU_SHA, "Runnable emulator pin mismatch")
    manifest_path = out / "package-manifest.json"
    package_pin = describe(manifest_path)
    packages = json.loads(manifest_path.read_text())
    require(packages["status"] == "PASS" and packages["source"] == native["source"]
            and packages.get("source_and_inputs_unchanged"), "Candidate package proof is not complete")
    checked_file(packages["native_receipt"], out)
    nm = checked_file(native["verified_inputs"]["tools"]["nm"])
    stages = {}
    for model in MODELS:
        row = packages["models"][model]
        require(row["source_commit"] == args.commit and row["source_tree"] == native["source"]["tree"],
                "Package source identity mismatch: " + model)
        package = checked_file(row["package"], out)
        provenance_path = checked_file(row["stage_provenance"], out)
        provenance = json.loads(provenance_path.read_text())
        require(provenance["source"] == native["source"] and provenance["model"] == model,
                "Emulator stage source/model mismatch")
        checked_file(provenance["baseline_seed"])
        checked_file(provenance["seed"], out)
        stage_package = checked_file(provenance["package"], out)
        require(sha(package) == sha(stage_package) == row["candidate"]["sha256"],
                "Emulator package differs from composed candidate")
        require(provenance.get("same_project_samples_bank_and_settings_as_playback_fixture"),
                "Emulator fixture-preservation proof missing")
        stages[model] = provenance
        require(not (out / "emulator" / f"{model}-play24").exists(), "Refusing to overwrite an emulator capture")
    require(not (out / "emulator-results.json").exists(), "Refusing to overwrite an emulator receipt")
    sys.path.insert(0, str(source / SCORERS))
    from dma_score import score_dma_trace
    from replay_clock import validate_clock
    scorer_pins = {name: describe(source / SCORERS / name) for name in ("dma_score.py", "replay_clock.py")}
    summary = {"schema": 2, "status": "RUNNING", "source": native["source"],
               "native_receipt": packages["native_receipt"], "package_receipt": package_pin,
               "runner": describe(__file__), "helpers": describe(HERE / "candidate_artifacts.py"),
               "emulator": describe(emulator), "scorers": scorer_pins,
               "duration_ms": DURATION_MS, "cpu_mhz": CPU_MHZ,
               "models": {}, "hardware_tested": False, "published": False,
               "scope": "Finite strict-model loaded playback; no physical latency or full product gate"}
    write_json(out / "emulator-results.json", summary)

    def run(model):
        provenance = stages[model]
        dest = out / "emulator" / f"{model}-play24"
        dest.mkdir()
        (dest / "work").mkdir()
        result = {"model": model, "source": native["source"], "status": "ERROR",
                  "duration_ms": DURATION_MS, "runner_sha256": EMU_SHA, "hardware_tested": False}
        started = time.monotonic()
        try:
            seed = checked_file(provenance["seed"], out)
            package = checked_file(provenance["package"], out)
            shutil.copyfile(seed, dest / "virtual-nor.bin")
            elf = checked_file(native["models"][model]["artifacts"]["elf"], out)
            symbols = {}
            nm_command = [str(nm), "-S", str(elf)]
            nm_output = subprocess.check_output(nm_command, text=True, timeout=30)
            (dest / "symbols.txt").write_text(nm_output)
            for line in nm_output.splitlines():
                cells = line.split()
                if len(cells) == 4:
                    symbols[cells[-1]] = (int(cells[0], 16), int(cells[1], 16))
            require(symbols.get("abuf", (0, 0))[1] == 8192, "ELF lacks the expected DMA double buffer")
            required = ("abuf", "x0x_dbg", "audio_xruns", "eng_guard_count", "gfx_xdata_ok", "eng_hit_ms")
            require(all(name in symbols for name in required), "Required playback witness symbol missing")
            env = {key: value for key, value in os.environ.items() if not key.startswith("FM1_")}
            env.update(FM1_STRICT="1", FM1_NO_SKIP="1", FM1_DUMPRAM="ram.bin", FM1_DNBOX_PCM="stereo.s16le",
                       FM1_DNBOX_ABUF=hex(symbols["abuf"][0]), FM1_DNBOX_DMA_TRACE="dma.jsonl",
                       FM1_BENCH_KEYS=KEY_EVENTS, FM1_USB_SEND=USB_EVENTS)
            command = [str(emulator), "--fwsc", str(package), "--mhz", str(CPU_MHZ),
                       "--shot", str(DURATION_MS), "--lcd-only", "--flash", "virtual-nor.bin", "--usb"]
            invocation = {"command": command, "cwd": str(dest), "wall_timeout_seconds": args.timeout,
                          "environment": {key: value for key, value in env.items() if key.startswith("FM1_")},
                          "source": native["source"], "model": model, "duration_ms": DURATION_MS,
                          "emulator": describe(emulator), "elf": describe(elf), "package": describe(package),
                          "stage": provenance, "nm_command": nm_command,
                          "witness_symbols": {name: list(symbols[name]) for name in required},
                          "scorers": scorer_pins, "native_receipt": packages["native_receipt"],
                          "package_receipt": package_pin,
                          "method": "Pinned public strict emulator; unchanged six-note S1/Chicago/kits/BREAK playback fixture"}
            write_json(dest / "invocation.json", invocation)
            with (dest / "run.log").open("w") as stream:
                try:
                    completed = subprocess.run(command, cwd=dest, env=env, stdout=stream,
                                               stderr=subprocess.STDOUT, timeout=args.timeout)
                    result["exit"] = completed.returncode
                except subprocess.TimeoutExpired:
                    result["exit"] = 124
                    stream.write(f"\nFinite replay wall timeout after {args.timeout} seconds\n")
                    raise
            require(result["exit"] == 0, "Emulator returned a nonzero exit")
            ram = (dest / "ram.bin").read_bytes()

            def sym(name):
                address, size = symbols[name]
                offset = address - 0x1C00000
                require(0 <= offset and offset + size <= len(ram), "RAM dump misses symbol " + name)
                return ram[offset:offset + size]

            dbg = struct.unpack("<13I", sym("x0x_dbg"))
            require(dbg[0] == 0x44424731, "Invalid firmware debug witness")
            result.update(ui_frame_starts=dbg[7], max_audio_render_us=dbg[2], firmware_late=dbg[5],
                          xruns=int.from_bytes(sym("audio_xruns"), "little"),
                          guard_activations=int.from_bytes(sym("eng_guard_count"), "little"),
                          xdata_fonts=int.from_bytes(sym("gfx_xdata_ok"), "little"))
            hits = struct.unpack("<22I", sym("eng_hit_ms"))
            result["rows_triggered"] = [sum(value != 0 for value in hits[:11]), sum(value != 0 for value in hits[11:])]
            result["drum_last_hit_ms"] = list(hits)
            pcm_bytes = (dest / "stereo.s16le").stat().st_size
            pcm_halves, trailing = divmod(pcm_bytes, 2048)
            require(trailing == 0, "PCM ends in an incomplete stereo half")
            result.update(score_dma_trace(dest / "dma.jsonl", symbols["abuf"][0], pcm_halves))
            rows = [json.loads(line) for line in (dest / "dma.jsonl").read_text().splitlines()]
            result.update(validate_clock(rows, duration_ms=DURATION_MS, coverage_start_ms=1000))
            hz = rows[0]["hz"]
            edges = [row for row in rows if row["event"] == "dma_edge" and not row["priming"]]
            result["min_refill_margin_us"] = min((row["scheduled_tick"] - row["last_write_tick"]) * 1e6 / hz for row in edges)
            loaded = [row for row in edges if row["scheduled_tick"] >= 6 * hz + result["dma_period_ticks"]]
            result["completed_banks_nonzero_after_6s"] = [sum(row["retired_nonzero_words"] > 0 for row in loaded), len(loaded)]
            result["criteria"] = {
                "all_scored_dma_refills_valid": result["dma_refill_verified"],
                "no_firmware_late_xruns_guards": result["firmware_late"] == result["xruns"] == result["guard_activations"] == 0,
                "peak_render_under_10809us": 0 < result["max_audio_render_us"] <= MAX_RENDER_US,
                "fonts_valid": result["xdata_fonts"] == 1,
                "ui_frames_present": result["ui_frame_starts"] > 0,
                "all_kit_rows_played": result["rows_triggered"] == [11, 11],
                "all_loaded_banks_nonzero": result["completed_banks_nonzero_after_6s"][0] == result["completed_banks_nonzero_after_6s"][1] > 0,
            }
            result["status"] = "PASS" if all(result["criteria"].values()) else "FAIL"
            checked_file(provenance["seed"], out)
            checked_file(provenance["package"], out)
            checked_file(provenance["baseline_seed"])
            checked_file(native["models"][model]["artifacts"]["elf"], out)
        except BaseException as exc:
            result["status"] = "ERROR"
            result["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            result["wall_seconds"] = round(time.monotonic() - started, 3)
            names = ("invocation.json", "symbols.txt", "run.log", "ram.bin", "stereo.s16le", "dma.jsonl", "work/lcd.ppm", "virtual-nor.bin")
            result["artifacts"] = {name: describe(dest / name) for name in names if (dest / name).is_file()}
            write_json(dest / "result.json", result)
        return result

    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(run, model): model for model in MODELS}
            for future in as_completed(futures):
                model = futures[future]
                summary["models"][model] = future.result()
                write_json(out / "emulator-results.json", summary)
                row = summary["models"][model]
                print(json.dumps({key: row[key] for key in ("model", "status", "exit", "wall_seconds", "error", "max_audio_render_us", "dma_scored_halves", "criteria") if key in row}), flush=True)
        require(describe(manifest_path) == package_pin, "Package receipt changed during replay")
        load_run(out, args.commit)
        require(sha(emulator) == EMU_SHA, "Emulator changed during replay")
        for record in scorer_pins.values():
            checked_file(record, out)
        summary["status"] = "PASS" if all(summary["models"][model]["status"] == "PASS" for model in MODELS) else "FAIL"
        summary["source_and_inputs_unchanged"] = True
    except BaseException as exc:
        summary["status"] = "ERROR"
        summary["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        summary["completed_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        write_json(out / "emulator-results.json", summary)
    print(json.dumps({"status": summary["status"], "source": native["source"],
                      "receipt": describe(out / "emulator-results.json")}), flush=True)
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
