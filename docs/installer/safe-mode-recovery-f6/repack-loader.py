#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Repack an audited 0.0.28 package with one checked, model-specific OTA loader.

This creates local candidate files only; it has no device or publication path.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import zlib

sys.dont_write_bytecode = True
ROOT = Path(os.environ['DNBOX_RECOVERY_SOURCE']).resolve() if 'DNBOX_RECOVERY_SOURCE' in os.environ else Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
import add_ctl
import build
import fm1_install
import fm1pkg_make as pm
import package_nightly

BASELINE_SOURCE = 'f6ecccfc94d31d619ef95c6207f66472d46d3679'
ORIGINAL_SOURCE = 'd42b93372037b3e7735ce94f38ac7d5494b563ac'
PINS = {
    'elite': '251b0f7f03034aedb215770094d97c95572825a9807e0dc914d9f99354205b96',
    'pro': 'fa06ab6e227d2dfadeaa83c777f31d41cded81ed3d05843f538d69acd2d4431f',
}
CONTROLLER_SHA = 'a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def files(logical):
    header = add_ctl._dec(logical[:64])
    result = {}
    for index in range(struct.unpack_from('<H', header, 8)[0]):
        entry = add_ctl._dec(logical[64 + index * 80:64 + (index + 1) * 80])
        kind = struct.unpack_from('<H', entry)[0]
        offset, length = struct.unpack_from('<II', entry, 8)
        need(kind not in result, 'duplicate package file type')
        result[kind] = (offset, bytes(logical[offset:offset + length]))
    return result


def descriptors(logical):
    header = add_ctl._dec(logical[:64])
    count = struct.unpack_from('<H', header, 8)[0]
    return header, [add_ctl._dec(logical[64 + i * 80:64 + (i + 1) * 80]) for i in range(count)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('ota', type=Path)
    parser.add_argument('native_loader', type=Path)
    parser.add_argument('--model', required=True, choices=PINS)
    parser.add_argument('--build-record', required=True, type=Path,
                        help='native build JSON with source hashes and candidate OTA hashes')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--receipt', required=True, type=Path)
    args = parser.parse_args()
    need(args.out.resolve() != args.baseline.resolve(), 'never replace the immutable baseline')
    record_bytes = args.build_record.read_bytes()
    record = json.loads(record_bytes)
    required_defines = {'BOARD_SMK37=1', 'DNBOX_INSTALL_S1_906=1', 'DNBOX_SAFE_MODE_RECOVERY=1',
                        'DNBOX_DIAG_S1_906_SPLIT=1'}
    compiler_defines = record.get('compiler_defines', [])
    need(required_defines.issubset(compiler_defines), 'native build is not the dedicated safe-mode recovery profile')
    for name, expected in record['sources_sha256'].items():
        need(sha((ROOT / name).read_bytes()) == expected, 'native source differs from build record: ' + name)
    selected = [item for item in record['models'] if item['model'] == args.model]
    need(len(selected) == 1, 'build record must identify exactly one selected model')
    native = selected[0]
    raw = args.baseline.read_bytes()
    need(sha(raw) == PINS[args.model] and len(raw) == 857505, 'wrong baseline bytes or model')
    product, logical = add_ctl.logical_of(raw)
    package_nightly.inspect(raw, args.model, CONTROLLER_SHA, 61552, '0.0.28')
    old = files(logical)
    need(sorted(old) == [0, 100, 101, 104, 105, 106, 107], 'unexpected baseline file layout')
    need(sha(old[100][1]) == native['baseline_ota_sha256'], 'baseline OTA differs from build provenance')
    split = fm1_install.package_split_bank(logical)

    def compose(ota):
        return pm.ufw(old[0][1], ota, product, xdata=old[101][1],
                      s1_split=split, break_images=(old[106][1], old[107][1]))

    need(compose(old[100][1]) == raw, 'existing packer cannot exactly reconstruct the baseline')
    ota, loader = args.ota.read_bytes(), args.native_loader.read_bytes()
    need(sha(ota) == native['candidate_ota_sha256'] and len(ota) == native['candidate_ota_bytes'],
         'wrong native OTA bytes or model')
    need(len(loader) == native['candidate_loader_bytes'], 'wrong native loader length')
    need(sha(loader) == native['candidate_loader_sha256'], 'wrong native loader hash')
    need(build.ldr_wrap(loader) == ota, 'OTA wrapper does not exactly encode the supplied native loader')
    candidate = compose(ota)
    _, new_logical = add_ctl.logical_of(candidate)
    new = files(new_logical)
    need(sorted(new) == sorted(old), 'package file set changed')
    need(all(new[kind][1] == old[kind][1] for kind in old if kind != 100),
         'a non-OTA payload changed')
    need(new[0][0] == old[0][0], 'flash.bin offset changed')
    need(new[100][0] == old[100][0], 'OTA offset changed')
    # A larger OTA may move subsequent extents to their next 256-byte boundary.
    # Aside from OTA CRC/size, descriptors may change only their offsets; the
    # header may change only its two CRCs and total length.
    old_header, old_entries = descriptors(logical)
    new_header, new_entries = descriptors(new_logical)
    need(old_header[8:] == new_header[8:], 'non-length/checksum header fields changed')
    for before, after in zip(old_entries, new_entries):
        kind = struct.unpack_from('<H', before)[0]
        if kind == 100:
            need(before[:4] == after[:4] and before[6:12] == after[6:12] and before[20:] == after[20:],
                 'unexpected OTA descriptor change')
        else:
            need(before[:8] == after[:8] and before[12:] == after[12:], 'non-offset descriptor field changed')
    relocations = [{'type': kind, 'old_offset': old[kind][0], 'new_offset': new[kind][0]}
                   for kind in old if old[kind][0] != new[kind][0]]
    inspection = package_nightly.inspect(candidate, args.model, CONTROLLER_SHA, 61552, '0.0.28')
    rodata = build.fittab_rodata()
    state = add_ctl._open(logical)
    embedded = bytearray(old[0][1][0x9BE00:0x9CE00])
    pm.sfc(embedded, 0, len(embedded), 0x4000 - 0x9BE00, state['key'])
    need(embedded == build.fittab_image(rodata), 'embedded FITTAB does not match current app constants')
    need(build.fittab_problems(embedded, rodata) == [], 'invalid embedded FITTAB content')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    add_ctl.write_package(args.out, candidate)
    need(args.out.read_bytes() == candidate, 'candidate file readback differs')
    receipt = {
        'schema': 1, 'status': 'local-candidate-awaiting-replay', 'model': args.model,
        'application_source': BASELINE_SOURCE,
        'packaging_checkout': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'build_record_sha256': sha(record_bytes), 'native_source_hashes': record['sources_sha256'],
        'compiler_defines': compiler_defines,
        'baseline_sha256': PINS[args.model], 'package_sha256': sha(candidate),
        'package_crc32': f'{zlib.crc32(candidate):08x}', 'package_bytes': len(candidate),
        'loader_sha256': sha(loader), 'ota_sha256': sha(ota), 'ota_bytes': len(ota),
        'non_ota_payloads_unchanged': True, 'relocated_extents': relocations,
        'embedded_fittab_offset': '0x9BE00', 'fittab_entry_absent': True,
        'bundled_break_payloads_unchanged': True,
        'recovery_policy': 'Preserve all existing samples; bundled BREAK entries are retained but must not be uploaded in SAFE MODE recovery.',
        'strict_package_inspection': inspection,
        'fittab_rodata_length': len(rodata), 'fittab_rodata_crc32': f'{zlib.crc32(rodata):08x}',
        'payloads': [{'type': kind, 'offset': offset, 'size': len(data), 'sha256': sha(data),
                      'crc16': f'{pm.crc16(data):04x}'} for kind, (offset, data) in new.items()],
        'hardware_access': False, 'published': False,
    }
    args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
