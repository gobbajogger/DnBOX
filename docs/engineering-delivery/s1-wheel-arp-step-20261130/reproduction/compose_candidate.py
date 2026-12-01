#!/usr/bin/env python3
"""Compose the recorded candidate app AND tail with pinned non-app regions.

Adapted from the validated final composer, SHA-256
47bba0a53b0ef68c8313836c3137631ddd558c16a46527186343a7fab53fde4a.
This writes local validation artifacts only. It performs no device operations.
"""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
from candidate_artifacts import (ARCHIVE, CONTROLLER_BYTES, CONTROLLER_SHA, EMULATOR,
    FIXTURES, HERE, MODELS, VERSION, checked_file, describe, digest, external_inputs,
    load_run, local_output, require, sha, write_json)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="Exact candidate's native run directory")
    parser.add_argument("--commit", help="Exact full candidate commit, checked against native receipt")
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--emulator", type=Path, default=EMULATOR)
    parser.add_argument("--check-inputs", action="store_true", help="Check shared pins only; do not compose")
    parser.add_argument("--report", type=Path, help="Optional input-only receipt inside validation directory")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Source package utilities require active assertions; omit Python -O")
    external = external_inputs(args.archive, args.fixtures, args.emulator)
    if args.check_inputs:
        report = {"status": "PASS", "operation": "immutable-input-preflight",
                  "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  "inputs": external, "runner": describe(__file__),
                  "shared_inputs_written": False, "candidate_built": False}
        if args.report:
            write_json(local_output(args.report), report)
        print(json.dumps(report, indent=2))
        return 0
    if not args.run or not args.commit:
        parser.error("Composition requires --run and --commit")
    out, source, native = load_run(args.run, args.commit)
    for path in (out / "packages", out / "emulator", out / "package-manifest.json"):
        require(not path.exists(), "Refusing to overwrite existing composition evidence: " + str(path))
    sys.path.insert(0, str(source / "tools"))
    import add_ctl as ctl
    import fm1pkg_make as pm
    import fm1_install as install
    import package_nightly as pn
    from fm1_rescue import package_flash_image

    def sections(logical):
        count = struct.unpack_from("<H", ctl._dec(logical[:64]), 8)[0]
        result = {}
        for i in range(count):
            entry = ctl._dec(logical[64 + i * 80:64 + (i + 1) * 80])
            offset, size = struct.unpack_from("<II", entry, 8)
            kind = struct.unpack_from("<H", entry, 0)[0]
            data = bytes(logical[offset:offset + size])
            require(kind not in result and len(data) == size, "Invalid/duplicate package section")
            result[kind] = {"name": entry[64:80].split(b"\0")[0].decode(),
                            "data": data, "offset": offset,
                            "crc16": struct.unpack_from("<H", entry, 4)[0]}
        return result

    pm.set_board("smk37")
    controller = (out / "inputs/published-controller.bin").read_bytes()
    require(len(controller) == CONTROLLER_BYTES and digest(controller) == CONTROLLER_SHA,
            "Controller bytes do not match the pinned input")
    flash_map = (source / "firmware/hal/fm1_flash_map.h").read_text()
    xdata_lo, xdata_hi = (int(re.search(r"#define\s+" + name + r"\s+0x([0-9A-Fa-f]+)u", flash_map)[1], 16)
                          for name in ("FL_XDATA_LO", "FL_XDATA_HI"))
    (out / "packages").mkdir()
    (out / "emulator").mkdir()
    native_pin = describe(out / "native-build.json")
    manifest = {"schema": 2, "status": "RUNNING", "source": native["source"],
                "native_receipt": native_pin, "external_inputs": external,
                "runner": describe(__file__), "helpers": describe(HERE / "candidate_artifacts.py"),
                "models": {}, "hardware_tested": False, "published": False}
    write_json(out / "package-manifest.json", manifest)
    try:
        for model in MODELS:
            artifacts = native["models"][model]["artifacts"]
            published = checked_file(external["packages"][model]).read_bytes()
            product, old_logical, old_state = pn._package(published, model, VERSION)
            old = sections(old_logical)
            require(ctl.controller_of(old_logical) == controller, "Published controller mismatch")
            native_path = checked_file(artifacts["unbundled_package"], out)
            native_bytes = native_path.read_bytes()
            nproduct, nlogical, _ = pn._package(native_bytes, model, VERSION)
            new = sections(nlogical)
            require(nproduct == product and new.keys() == old.keys(), "Native package layout changed")
            for kind in old.keys() - {0, 100}:
                require(new[kind]["data"] == old[kind]["data"], "Native non-app input changed: " + old[kind]["name"])
            bundled, _ = pn.compose(native_bytes, controller, model, CONTROLLER_SHA, CONTROLLER_BYTES, VERSION)
            _, blogical, bstate = pn._package(bundled, model, VERSION)
            bsections = sections(blogical)
            split = install.package_split_bank(blogical)
            require(split == (out / "inputs/s1-906.pack").read_bytes(), "Synth One bank changed")
            require(old[100]["data"] == (out / "inputs" / f"{model}-published-ota.bin").read_bytes(),
                    "Published OTA loader mismatch")
            final = pm.ufw(bsections[0]["data"], old[100]["data"], product,
                           xdata=old[101]["data"], s1_split=split,
                           break_images=(old[106]["data"], old[107]["data"]))
            checked = pn.inspect(final, model, CONTROLLER_SHA, CONTROLLER_BYTES, VERSION)
            _, logical, state = pn._package(final, model, VERSION)
            final_sections = sections(logical)
            require(len(final) == len(published) and final_sections.keys() == old.keys(), "Final layout changed")
            require(state["area"] == bstate["area"], "Final app area differs from native plus controller")
            protected = package_flash_image(final)
            require(protected == package_flash_image(bundled), "Final protected flash differs from native plus controller")
            for kind in old.keys() - {0}:
                require(final_sections[kind]["data"] == old[kind]["data"], "Final non-app section changed: " + old[kind]["name"])
            require(state["flash"][:0x4000] == old_state["flash"][:0x4000], "SDK boot head changed")
            require(state["n"] == old_state["n"], "App-area geometry changed")
            require(state["flash"][0x4000 + state["n"]:] == old_state["flash"][0x4000 + old_state["n"]:],
                    "Config, FITTAB or slot map changed")
            code0, code1 = 0x120, 0x120 + ctl.CODE_MAX
            tail0, tail1 = code1 + ctl.BLE_SIZE, code0 + ctl.SMK_SLOT
            allowed = ((0, 4), (32, 36), (code0, code1), (tail0, tail1))
            require(len(state["area"]) == len(old_state["area"]), "App area length changed")
            for index, (before, after) in enumerate(zip(old_state["area"], state["area"])):
                if before != after:
                    require(any(lo <= index < hi for lo, hi in allowed), f"Unexpected non-app change at {index:#x}")
            app = checked_file(artifacts["app"], out).read_bytes()
            tail = checked_file(artifacts["app_tail"], out).read_bytes()
            require(len(app) <= ctl.CODE_MAX and len(tail) <= tail1 - tail0, "Candidate app/tail exceeds region")
            require(state["area"][code0:code1] == app.ljust(ctl.CODE_MAX, b"\xff"), "Candidate app was not preserved exactly")
            require(state["area"][tail0:tail1] == tail.ljust(tail1 - tail0, b"\xff"), "Candidate tail was not preserved exactly")
            require(args.commit[:8].encode() in app, "Application lacks the expected candidate commit stamp")
            require(old[101]["data"] == checked_file(artifacts["xdata"], out).read_bytes(), "Native XDATA changed")
            target = out / "packages" / f"DnBOX-{VERSION}-SMK37-{model.title()}.fwsc"
            ctl.write_package(target, final)
            require(target.read_bytes() == final, "Durable package differs from composed bytes")
            receipt = {"source_commit": args.commit, "source_tree": native["source"]["tree"],
                       "candidate": checked, "package": describe(target),
                       "published_package": external["packages"][model],
                       "native_package": artifacts["unbundled_package"],
                       "app": artifacts["app"], "app_tail": artifacts["app_tail"],
                       "app_region_sha256": digest(state["area"][code0:code1]),
                       "app_tail_capacity": tail1 - tail0,
                       "native_app_and_tail_exact": True,
                       "protected_flash_matches_native_plus_controller": True,
                       "protected_flash_sha256": digest(protected),
                       "preserved_sections": {value["name"]: {"sha256": digest(value["data"]),
                           "bytes": len(value["data"]), "crc16": f"{value['crc16']:04x}"}
                           for kind, value in final_sections.items() if kind != 0},
                       "published_loader_preserved": True, "native_loader_sha256": digest(new[100]["data"]),
                       "controller_preserved": True, "sdk_boot_head_preserved": True,
                       "embedded_fittab_preserved": True, "other_nonapp_bytes_preserved": True,
                       "hardware_tested": False, "published": False}
            write_json(target.with_suffix(".json"), receipt)
            stage = out / "emulator" / f"{model}-stage"
            stage.mkdir()
            seed = checked_file(external["seeds"][model]).read_bytes()
            require(len(protected) == pm.BOARDS["smk37"][0] <= xdata_lo < xdata_hi <= len(seed),
                    "Unexpected seed/protected/XDATA geometry")
            require(len(final_sections[101]["data"]) == xdata_hi - xdata_lo, "Unexpected XDATA size")
            nor = bytearray(seed)
            nor[:len(protected)] = protected
            nor[xdata_lo:xdata_hi] = final_sections[101]["data"]
            require(nor[len(protected):xdata_lo] == seed[len(protected):xdata_lo]
                    and nor[xdata_hi:] == seed[xdata_hi:], "Playback fixture data changed")
            (stage / "seed.bin").write_bytes(nor)
            (stage / "bench.fwsc").write_bytes(final)
            provenance = {"source": native["source"], "model": model,
                          "baseline_seed": external["seeds"][model],
                          "seed": describe(stage / "seed.bin"), "package": describe(stage / "bench.fwsc"),
                          "protected_flash_sha256": digest(protected),
                          "replaced_ranges": [[0, len(protected)], [xdata_lo, xdata_hi]],
                          "same_project_samples_bank_and_settings_as_playback_fixture": True}
            write_json(stage / "provenance.json", provenance)
            receipt["stage_provenance"] = describe(stage / "provenance.json")
            manifest["models"][model] = receipt
            write_json(out / "package-manifest.json", manifest)
            print(json.dumps({"model": model, "package": describe(target),
                              "app_bytes": len(app), "app_tail_bytes": len(tail)}), flush=True)
        require(describe(out / "native-build.json") == native_pin, "Native receipt changed during composition")
        load_run(out, args.commit)
        require(external_inputs(args.archive, args.fixtures, args.emulator) == external, "Shared inputs changed")
        manifest["status"] = "PASS"
        manifest["source_and_inputs_unchanged"] = True
    except BaseException as exc:
        manifest["status"] = "ERROR"
        manifest["error"] = str(exc)
        raise
    finally:
        write_json(out / "package-manifest.json", manifest)
    print(json.dumps({"status": "PASS", "source": native["source"],
                      "receipt": describe(out / "package-manifest.json")}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
