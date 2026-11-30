#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the exact complete-package app's compiled FTR1 call, without hardware."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools'))
import add_ctl
import fm1pkg_make as pm

BASELINE_SHA = {
    'elite': '251b0f7f03034aedb215770094d97c95572825a9807e0dc914d9f99354205b96',
    'pro': 'fa06ab6e227d2dfadeaa83c777f31d41cded81ed3d05843f538d69acd2d4431f',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def wrap_elf(code, template):
    """Give objdump only the native machine/flags and actual app XIP address."""
    old = struct.unpack_from('<16sHHIIIIIHHHHHH', template)
    assert old[0][:6] == b'\x7fELF\x01\x01'
    names = b'\0.text\0.shstrtab\0'
    name_off = 64 + len(code)
    section_off = (name_off + len(names) + 3) & ~3
    header = struct.pack('<16sHHIIIIIHHHHHH', old[0], 2, old[2], 1,
                         0x02000120, 0, section_off, old[7], 52, 0, 0, 40, 3, 2)
    image = bytearray(header)
    image.extend(bytes(64 - len(image)))
    image.extend(code)
    image.extend(names)
    image.extend(bytes(section_off - len(image)))
    image.extend(bytes(40))
    image.extend(struct.pack('<IIIIIIIIII', 1, 1, 6, 0x02000120, 64, len(code), 0, 0, 4, 0))
    image.extend(struct.pack('<IIIIIIIIII', 7, 3, 0, 0, name_off, len(names), 0, 0, 1, 0))
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-dir', type=Path, required=True)
    parser.add_argument('--candidate-dir', type=Path, required=True)
    parser.add_argument('--objdump', type=Path, required=True)
    parser.add_argument('--machine-elf', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    record_dir = Path(__file__).resolve().parent.parent
    build = json.loads((record_dir / 'native-build.json').read_text())
    for name, expected in build['sources_sha256'].items():
        assert sha((ROOT / name).read_bytes()) == expected, name
    previous = json.loads((ROOT / 'docs/installer/safe-mode-recovery/native-build.json').read_text())
    changed_native_inputs = sorted(name for name, value in build['sources_sha256'].items()
                                  if previous['sources_sha256'].get(name) != value)
    assert changed_native_inputs == ['tools/build.py'], changed_native_inputs
    for new, old in zip(build['models'], previous['models']):
        for key in ('model', 'candidate_ota_sha256', 'candidate_ota_bytes',
                    'candidate_loader_sha256', 'candidate_loader_bytes'):
            assert new[key] == old[key], key
        for filename, field in (('ota.bin', 'candidate_ota_sha256'),
                                ('loader.bin', 'candidate_loader_sha256')):
            assert sha((ROOT / 'build/safe-mode-recovery-loader' / new['model'] / filename).read_bytes()) == new[field]

    results = []
    for model in ('elite', 'pro'):
        baseline = (args.baseline_dir / (model + '.fwsc')).read_bytes()
        assert sha(baseline) == BASELINE_SHA[model]
        candidate = (args.candidate_dir / f'DnBOX-0.0.28.1-SMK37-{model.title()}-recovery.fwsc').read_bytes()
        package_record = json.loads((record_dir / (model + '-package.json')).read_text())
        assert sha(candidate) == package_record['package_sha256']
        _, old_logical = add_ctl.logical_of(baseline)
        _, logical = add_ctl.logical_of(candidate)
        old, state = add_ctl._open(old_logical), add_ctl._open(logical)
        assert state['flash'] == old['flash'], 'application must be exactly the published complete package'
        code = bytes(state['area'][0x120:0x120 + add_ctl.CODE_MAX])
        fit = bytearray(state['flash'][0x9BE00:0x9CE00])
        pm.sfc(fit, 0, len(fit), 0x4000 - 0x9BE00, state['key'])
        magic, length, crc, identity = struct.unpack_from('<IIII', fit, 0x580)
        assert (magic, length, crc, identity) == (0x31525446, 2485, 0xBCB5512E, 0xBCB5512E)
        assert zlib.crc32(fit[0x590:0x590 + length]) == crc
        # Actual instruction bytes through the validator call and SAFE_MODE=2.
        call = bytes.fromhex('c4ff2e51b5bc c0ff80830902 c2ff46545231 41f0800a '
                             '8420 43e0b509 beeae187 8043 4022 52eef705')
        at = 0x02057200 - 0x02000120
        assert code[at:at + len(call)] == call
        with tempfile.TemporaryDirectory(prefix='dnbox-ftr1-') as temporary:
            elf = Path(temporary) / (model + '-app.elf')
            elf.write_bytes(wrap_elf(code, args.machine_elf.read_bytes()))
            dis = subprocess.check_output([str(args.objdump.resolve()), '-d', '-print-imm-hex',
                    '-start-address=0x2057200', '-stop-address=0x2057234', str(elf)], text=True)
        excerpt = '\n'.join(line for line in dis.splitlines() if line.startswith(' 20572')) + '\n'
        assert all(text in excerpt for text in ('r0 = 0x2098380', 'r1 = 0xa80',
                   'r2 = 0x31525446', 'r3 = 0x9b5', 'r4 = 0xbcb5512e'))
        (args.output / (model + '-ftr1-call.txt')).write_text(excerpt)
        results.append({
            'model': model, 'baseline_sha256': sha(baseline), 'package_sha256': sha(candidate),
            'package_bytes': len(candidate), 'app_code_sha256': sha(code),
            'entire_flash_bin_identical_to_published_f6': True,
            'compiled_ftr1_call_address': '0x02057200',
            'compiled_ftr1_xip_pointer': '0x02098380',
            'compiled_ftr1_physical_address': '0x0009C380',
            'compiled_ftr1_room': 2688, 'compiled_ftr1_magic': '0x31525446',
            'compiled_ftr1_length': 2485, 'compiled_ftr1_identity': '0xBCB5512E',
            'packaged_encrypted_sector_start': '0x0009BE00',
            'packaged_decrypted_sector_sha256': sha(fit),
            'packaged_ftr1_magic_length_crc_identity': [magic, length, crc, identity],
            'payload_crc32_matches': True, 'disassembly_excerpt': excerpt,
        })
    report = {
        'status': 'PASS', 'hardware_access': False,
        'application_source': 'f6ecccfc94d31d619ef95c6207f66472d46d3679',
        'method': 'Authenticate complete baseline and candidate hashes; compare full flash.bin; decrypt app and embedded FITTAB; verify instruction bytes and native disassembly; compare FTR1 length, identity and payload CRC32.',
        'native_source_hashes_match_build_record': True,
        'native_inputs_changed_from_previous_recovery': changed_native_inputs,
        'loader_sources_and_native_outputs_identical_to_previous_reviewed_recovery': True,
        'limits': 'Offline binary verification does not prove physical device state or successful hardware startup.',
        'results': results,
    }
    (args.output / 'compiled-ftr1.json').write_text(json.dumps(report, indent=2) + '\n')
    print('PASS: both exact complete-package app calls, embedded FITTAB payloads and frozen native loader sources/outputs')


if __name__ == '__main__':
    main()
