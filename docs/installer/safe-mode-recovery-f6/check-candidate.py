#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Offline stage-one and stage-two checks of an exact loader-only package candidate."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ['DNBOX_RECOVERY_SOURCE']).resolve() if 'DNBOX_RECOVERY_SOURCE' in os.environ else HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import build

spec = importlib.util.spec_from_file_location('repack', HERE / 'repack-loader.py')
repack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(repack)
PREVIOUS_PINS = {
    'elite': 'ba43e0646e760a4381bfa3883845bba51a6e9451297a06cdc362634583450cb2',
    'pro': '8e1527fa9bc680fc0484c1d61d6d4071e38b4b198baf184b0f6a39b392909a20',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned_source(name, commit=repack.BASELINE_SOURCE):
    return subprocess.check_output(['git', 'show', commit + ':' + name], cwd=ROOT)


def run(command, environment, log):
    result = subprocess.run(command, env=environment, text=True, capture_output=True)
    log.write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f'Command failed ({result.returncode}); inspect {log}')
    if result.stderr:
        raise RuntimeError(f'Unexpected stderr; inspect {log}')
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True, choices=repack.PINS)
    parser.add_argument('--baseline', required=True, type=Path, help='exact same-model f6 complete 0.0.28')
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--receipt', required=True, type=Path)
    parser.add_argument('--previous', required=True, type=Path, help='same-model original d42 0.0.28 SAFE MODE application')
    parser.add_argument('--samples', required=True, type=Path, help='directory with deterministic slot1.bin/slot2.bin fixtures')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    receipt = json.loads(args.receipt.read_text())
    repack.need({'BOARD_SMK37=1', 'DNBOX_INSTALL_S1_906=1', 'DNBOX_SAFE_MODE_RECOVERY=1',
                 'DNBOX_DIAG_S1_906_SPLIT=1'}.issubset(receipt.get('compiler_defines', [])),
                'candidate is not the dedicated recovery profile')
    repack.need(receipt['model'] == args.model, 'receipt model mismatch')
    repack.need(sha(args.candidate.read_bytes()) == receipt['package_sha256'], 'candidate differs from receipt')
    repack.need(sha(args.baseline.read_bytes()) == repack.PINS[args.model], 'wrong original 0.0.28')
    for name, expected in receipt['native_source_hashes'].items():
        repack.need(sha((ROOT / name).read_bytes()) == expected, 'native source changed since packaging: ' + name)
    states = [('f6-app-safe-mode', args.baseline.resolve())]
    if args.previous:
        repack.need(sha(args.previous.read_bytes()) == PREVIOUS_PINS[args.model], 'wrong original d42 0.0.28')
        states.append(('d42-app-safe-mode', args.previous.resolve()))
    # These unchanged application inputs generate its expected FTR1 identity.
    app_inputs = ['tools/build.py', 'firmware/src/app/fittab.h', 'firmware/src/app/asset_blob.h',
                  'firmware/src/app/main_fm1.c', 'firmware/src/x0x_endian.h',
                  'firmware/src/crc32_nibble.h',
                  'experiments/original_synth/chicago_program_private.h',
                  'experiments/original_synth/program_values_compact.h']
    for name in app_inputs:
        repack.need((ROOT / name).read_bytes() == pinned_source(name), 'app expectation differs from pinned source: ' + name)
    source_names = ['tests/ldr_test.c', 'firmware/src/ota.c', 'firmware/loader/ldr_core.c',
                    'firmware/loader/ldr_sample_bound.h', 'firmware/hal/fm1_flash_map.h',
                    'firmware/hal/fm1_cc.h', *app_inputs]
    source_hashes = {name: sha((ROOT / name).read_bytes()) for name in dict.fromkeys(source_names)}
    rodata = build.fittab_rodata()
    import zlib
    expected_crc = zlib.crc32(rodata)
    repack.need(len(rodata) == receipt['fittab_rodata_length'] and
                f'{expected_crc:08x}' == receipt['fittab_rodata_crc32'], 'FTR1 expectation differs from receipt')
    environment = os.environ.copy()
    environment['ASAN_OPTIONS'] = 'detect_leaks=0'
    cc = [os.environ.get('CC', 'cc'), '-std=c11', '-O1', '-g', '-DBOARD_SMK37=1',
          '-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-fno-omit-frame-pointer']
    with tempfile.TemporaryDirectory(prefix='dnbox-candidate-gate-') as temporary:
        tmp = Path(temporary)
        # Stage one is the application source actually shipped in d42b9337,
        # even if later loader work adds helpers to the checkout's ota.c.
        stage1_sources = ['tests/ota_test.c', 'firmware/src/ota.c', 'firmware/src/x0x_endian.h']
        stage1_hashes = {}
        for name in stage1_sources:
            content = pinned_source(name, repack.ORIGINAL_SOURCE)
            repack.need(content == pinned_source(name), 'stage-one source differs between d42 and f6: ' + name)
            destination = tmp / 'old-app' / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content)
            stage1_hashes[name] = sha(content)
        stage1 = tmp / 'ota-stage-one'
        run([*cc, '-DT_MODEL=' + ('1' if args.model == 'elite' else '0'),
             str(tmp / 'old-app/tests/ota_test.c'), '-o', str(stage1)], environment,
            args.output / 'stage1-compile.log')
        stage1_output = run([str(stage1), str(args.candidate.resolve())], environment,
                            args.output / 'stage1.log')
        repack.need('ota test passed' in stage1_output, 'missing stage-one completion')
        repack.need(re.findall(r'^\s+(\d+) requests$', stage1_output, re.M) == ['22'],
                    'unexpected stage-one request count')
        adapter = (ROOT / 'tests/ldr_test.c').read_text()
        marker = '\n#if DNBOX_INSTALL_S1_906\n#include <assert.h>'
        repack.need(adapter.count(marker) == 1, 'upstream host adapter boundary changed')
        adapter = adapter.split(marker)[0]
        anchor = '#include <string.h>'
        repack.need(adapter.count(anchor) == 1, 'host include anchor changed')
        adapter = adapter.replace(anchor, anchor + '\nstatic unsigned audit_erases[256], audit_programs[4096];')
        repack.need(adapter.count('    erases++;') == 1, 'host erase hook changed')
        adapter = adapter.replace('    erases++;', '    erases++; audit_erases[off / 4096u]++;')
        anchor = '    const uint8_t *s = p;'
        repack.need(adapter.count(anchor) == 1, 'host program hook changed')
        adapter = adapter.replace(anchor, anchor + '\n    audit_programs[off / 256u]++;')
        for path in ('firmware/src/ota.c', 'firmware/loader/ldr_core.c'):
            adapter = adapter.replace('"../' + path + '"', json.dumps(str(ROOT / path)))
        adapter_file = tmp / 'adapter.h'
        adapter_file.write_text(adapter)
        stage2 = tmp / 'loader-stage-two'
        run([*cc, '-DDNBOX_INSTALL_S1_906=1', '-DDNBOX_SAFE_MODE_RECOVERY=1', '-DX0X_FITTAB_IN_APP=1',
             '-DDNBOX_AUDIT_ADAPTER=' + json.dumps(str(adapter_file)),
             '-DDNBOX_FITTAB_HEADER=' + json.dumps(str(ROOT / 'firmware/src/app/fittab.h')),
             '-DDNBOX_EXPECT_FTR_LENGTH=' + str(len(rodata)),
             '-DDNBOX_EXPECT_FTR_CRC=' + hex(expected_crc) + 'u',
             str(HERE / 'candidate-flash-test.c'), '-o', str(stage2)], environment,
            args.output / 'stage2-compile.log')
        stage2_outputs = {}
        for label, old in states:
            stdout = run([str(stage2), str(old), str(args.candidate.resolve()),
                          str((args.samples / 'slot1.bin').resolve()), str((args.samples / 'slot2.bin').resolve()),
                          str((args.samples / 'slot3.bin').resolve())],
                         environment, args.output / ('stage2-' + label + '.log'))
            repack.need(stdout.count('PASS ') == 2, 'missing erased/corrupt FITTAB results')
            stage2_outputs[label] = stdout
    repack.need(source_hashes == {name: sha((ROOT / name).read_bytes()) for name in source_hashes},
                'source changed during replay')
    result = {
        'schema': 1, 'status': 'local-candidate-verified', 'model': args.model,
        'candidate_sha256': receipt['package_sha256'], 'ota_sha256': receipt['ota_sha256'],
        'compiler_defines': receipt['compiler_defines'],
        'stage1_application_source': repack.ORIGINAL_SOURCE, 'stage1_source_sha256': stage1_hashes,
        'stage1_sources_identical_at': [repack.ORIGINAL_SOURCE, repack.BASELINE_SOURCE],
        'stage2_source_sha256': source_hashes, 'fittab_rodata_length': len(rodata),
        'fittab_rodata_crc32': f'{expected_crc:08x}',
        'stage1_staging_boundary': ['0xBB000', '0xC0000'], 'stage1': stage1_output,
        'stage2': stage2_outputs, 'source_stable_during_test': True,
        'replay_harness_sha256': sha((HERE / 'candidate-flash-test.c').read_bytes()),
        'gate_script_sha256': sha(Path(__file__).read_bytes()),
        'repack_script_sha256': sha((HERE / 'repack-loader.py').read_bytes()),
        'host_predicate_defines': ['X0X_FITTAB_IN_APP=1'],
        'sanitizers': 'ASan + UBSan, fatal findings; LSan disabled for ptrace host',
        'hardware_access': False, 'published': False,
        'scope_limit': 'Proves embedded app-region bytes and the FTR1 predicate after the expected SFC decryption, with flash_ok assumed true. No full application execution or physical boot proof.',
    }
    (args.output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    receipt['status'] = 'local-candidate-verified'
    receipt['qualification_result_sha256'] = sha((args.output / 'result.json').read_bytes())
    args.receipt.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
