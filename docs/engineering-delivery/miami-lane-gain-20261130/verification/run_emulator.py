#!/usr/bin/env python3
"""Stage and score private strict-emulator runs from one native-build receipt."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import struct
import subprocess
import sys
import time
import zlib
sys.dont_write_bytecode = True

EMU_SHA = 'ed2f411031677c8b0b1d576b5ab23091e607e5b605edfb26fca3f73af612d0e9'
CTL_SHA = 'a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984'
LOADED_USB = '4400:913058;4403:913458;4406:913758;4409:913b58;4412:913e58;4415:914158'


def sha(value):
    if isinstance(value, Path):
        value = value.read_bytes()
    return hashlib.sha256(value).hexdigest()


def run_logged(command, cwd, env, log, timeout=300):
    with log.open('w') as stream:
        subprocess.run(command, cwd=cwd, env=env, stdout=stream,
                       stderr=subprocess.STDOUT, timeout=timeout, check=True)


def build_miami_project(source, output, native_dir):
    """Use the production project serializer; no hand-authored sound byte offsets."""
    fixture = source / 'docs/engineering-delivery/synth-one-realtime-handoff/fixture/project.c'
    body = fixture.read_text()
    marker = '    assert(project_save() == 0);'
    if body.count(marker) != 1:
        raise ValueError('Project fixture serializer marker changed')
    body = body.replace(marker, '''    for (unsigned part = 0; part < NPARTS; ++part) {
        (void)engine_lane_gain_set(&proj.sound, part, 24);
        assert(engine_lane_gain_get(&proj.sound, part) == 24);
    }
    assert(project_save() == 0);''')
    cfile = output / 'miami-gain-project.c'
    cfile.write_text(body)
    script = output / 'build-project.sh'
    script.write_text('''#!/bin/sh
set -eu
sh host/build_host.sh --generate-only
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
. tests/host/original_build.sh
cc -std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_906_SPLIT=1 \\
    -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app \\
    -Ifirmware/src/dsp -Ibuild/gen "$3" "$4" $ORIGINAL_FLAGS "$1" $ORIGINAL_SOURCES -lm -o "$2"
''')
    exe = output / 'miami-gain-project'
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    # The archived host recipe enables split storage but does not include the
    # board HAL. Read its capacities from this exact candidate's native map.
    flash_map = (source / 'firmware/hal/fm1_flash_map.h').read_text()
    capacities = []
    for name in ('DNBOX_S1_906_BREAK1_SIZE', 'DNBOX_S1_906_BREAK2_SIZE'):
        match = re.search(r'^#define ' + name + r' (0x[0-9a-fA-F]+u)\s*$', flash_map, re.M)
        if not match:
            raise ValueError('Missing source-defined split slot capacity: ' + name)
        capacities.append('-D' + name + '=' + match.group(1))
    (output / 'project-build-capacities.json').write_text(json.dumps(capacities, indent=2) + '\n')
    run_logged(['sh', str(script), str(cfile), str(exe), *capacities], source, env,
               output / 'project-builder.log')
    project = output / 'miami-gain.objects'
    command = [str(exe), '1', '0', '2', str(project), str(native_dir / 'inputs/s1-906.pack'),
               '1', '518', '85']
    run_logged(command, source, env, output / 'project-serialize.log')
    return project


def put_project(nor, path):
    saved = path.read_bytes()
    pos = 0
    for object_id in range(7):
        size, = struct.unpack_from('<I', saved, pos)
        pos += 4
        payload = saved[pos:pos + size]
        pos += size
        if len(payload) != size or size > 3840:
            raise ValueError('Invalid serialized project payload')
        start = 0x9d000 + object_id * 8192
        nor[start:start + 8192] = b'\xff' * 8192
        if not payload:
            continue
        header = struct.pack('<IHH5I', 0x30583058, object_id, 0, 1, size,
                             zlib.crc32(payload), 0xffffffff, 0xffffffff)
        nor[start:start + 32] = header + struct.pack('<I', zlib.crc32(header))
        nor[start + 256:start + 256 + size] = payload
    if pos != len(saved):
        raise ValueError('Trailing project bytes')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-dir', required=True, type=Path)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--models', nargs='+', choices=('elite', 'pro'), default=['elite', 'pro'])
    parser.add_argument('--scenarios', nargs='+', choices=('loaded', 'miami-gain'), default=['loaded', 'miami-gain'])
    parser.add_argument('--emulator', type=Path, default=Path('/workspace/scratch/c97819977719/emu-baseline/public-build/release/fm1-live'))
    parser.add_argument('--fixture-root', type=Path, default=Path('/workspace/scratch/c97819977719/emu-baseline'))
    parser.add_argument('--shared-inputs', type=Path, default=Path('/workspace/scratch/5783b5fcc0f0/build-inputs'))
    args = parser.parse_args()
    native_dir = args.native_dir.resolve(strict=True)
    manifest = json.loads((native_dir / 'native-build.json').read_text())
    if manifest['source']['commit'] != args.expected_head:
        raise ValueError('Native build source does not match requested exact commit')
    source = Path(manifest['source_checkout'])
    if subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip() != args.expected_head:
        raise ValueError('Native source snapshot moved')
    if sha(args.emulator) != EMU_SHA:
        raise ValueError('Strict emulator pin mismatch')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(source / 'tools'))
    import package_nightly as pn
    from fm1_rescue import package_flash_image
    sys.path.insert(0, str(source / 'docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
    from dma_score import score_dma_trace
    from replay_clock import validate_clock
    controller = (args.shared_inputs / 'nightly-payloads/published-controller.bin').read_bytes()
    if len(controller) != 61552 or sha(controller) != CTL_SHA:
        raise ValueError('Controller pin mismatch')
    tc = args.shared_inputs / 'jieli-linux-toolchains-20260730.1'
    project = build_miami_project(source, output, native_dir) if 'miami-gain' in args.scenarios else None
    layout_c = output / 'native-layout.c'
    layout_c.write_text('''#include <stddef.h>
#include "app/original_runtime.h"
const unsigned gain_layout[] = {sizeof(original_runtime_part), offsetof(original_runtime_part, kind)};
''')
    layout_obj = output / 'native-layout.o'
    layout_bin = output / 'native-layout.bin'
    flags = shlex.split((native_dir / 'inputs/nightly-direct-flags.txt').read_text())
    command = [str(tc / 'pi32v2/bin/clang'), '-target', 'pi32v2', '-mcpu=r3', '-mfprev1',
               '-Iexperiments/original_synth', '-Ifirmware/src', '-idirafter', str(tc / 'pi32v2/include'),
               '-DBOARD_SMK37=1', '-DX0X_S1C=1', '-DX0X_SYNTHONE_PATCH=1', *flags,
               '-DX0X_CORE_PLAN=3', '-DDNBOX_S1_SKIP_FIXED=1', '-DDNBOX_S1_LAZY_PEER=1',
               '-DDNBOX_S1_WORK_SPLIT=1', '-DDNBOX_S1_SPLIT_START=2', '-DS1C_SPLIT_SPAN=256u',
               '-c', str(layout_c), '-o', str(layout_obj)]
    run_logged(command, source, os.environ, output / 'layout.log')
    subprocess.run([str(tc / 'common/bin/objcopy'), '-O', 'binary', '-j', '.rodata',
                    str(layout_obj), str(layout_bin)], check=True)
    part_size, kind_offset = struct.unpack('<2I', layout_bin.read_bytes())

    def run(model, scenario):
        row = manifest['models'][model]
        if row['exit']:
            raise ValueError('Native build did not pass: ' + model)
        for name, value in row['artifacts'].items():
            if sha(Path(value['path'])) != value['sha256']:
                raise ValueError('Native artifact changed: ' + name)
        dest = output / f'{model}-{scenario}'
        dest.mkdir()
        (dest / 'work').mkdir()
        raw = Path(row['artifacts']['unbundled_package']['path']).read_bytes()
        package, package_receipt = pn.compose(raw, controller, model, CTL_SHA, 61552, manifest['version'])
        protected = package_flash_image(package)
        old_stage = args.fixture_root / ('stage' if model == 'elite' else 'stage-pro')
        old_inputs = json.loads((old_stage / 'inputs.json').read_text())
        seed = (old_stage / 'seed.bin').read_bytes()
        if sha(seed) != old_inputs['seed_sha256']:
            raise ValueError('Loaded fixture seed pin mismatch')
        xdata = Path(row['artifacts']['xdata']['path']).read_bytes()
        if len(protected) != 0x9d000 or len(xdata) != 8192 or len(seed) != 0x100000:
            raise ValueError('Unexpected virtual flash layout')
        nor = bytearray(seed)
        nor[:len(protected)] = protected
        nor[0xad000:0xaf000] = xdata
        if scenario == 'miami-gain':
            put_project(nor, project)
        (dest / 'seed.bin').write_bytes(nor)
        (dest / 'virtual-nor.bin').write_bytes(nor)
        (dest / 'bench.fwsc').write_bytes(package)
        elf = Path(row['artifacts']['elf']['path'])
        symbols = {}
        for line in subprocess.check_output([str(tc / 'pi32v2/bin/nm'), '-S', str(elf)], text=True).splitlines():
            fields = line.split()
            if len(fields) == 4:
                symbols[fields[-1]] = (int(fields[0], 16), int(fields[1], 16))
        if symbols['original_bass'][1] != 2 * part_size:
            raise ValueError('Readback layout differs from native runtime')
        env = {k: v for k, v in os.environ.items() if not k.startswith('FM1_')}
        env.update(FM1_STRICT='1', FM1_NO_SKIP='1', FM1_DUMPRAM='ram.bin', FM1_DNBOX_PCM='stereo.s16le',
                   FM1_DNBOX_ABUF=hex(symbols['abuf'][0]), FM1_DNBOX_DMA_TRACE='dma.jsonl',
                   FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^',
                   FM1_USB_SEND=LOADED_USB if scenario == 'loaded' else '')
        command = [str(args.emulator), '--fwsc', str(dest / 'bench.fwsc'), '--mhz', '360',
                   '--shot', '24000', '--lcd-only', '--flash', 'virtual-nor.bin', '--usb']
        invocation = {'source_commit': args.expected_head, 'source_tree': manifest['source']['tree'],
                      'model': model, 'scenario': scenario, 'command': command,
                      'environment': {k: v for k, v in env.items() if k.startswith('FM1_')},
                      'runner_sha256': EMU_SHA, 'elf_sha256': sha(elf), 'package_sha256': sha(package),
                      'seed_sha256': sha(nor), 'baseline_seed_sha256': sha(seed),
                      'project_objects_sha256': sha(project) if scenario == 'miami-gain' else old_inputs['project_sha256'],
                      'package_receipt': package_receipt, 'duration_ms': 24000}
        (dest / 'invocation.json').write_text(json.dumps(invocation, indent=2) + '\n')
        started = time.monotonic()
        run_logged(command, dest, env, dest / 'run.log', timeout=900)
        ram = (dest / 'ram.bin').read_bytes()
        def sym(name):
            address, size = symbols[name]
            offset = address - 0x1c00000
            return ram[offset:offset + size]
        debug = struct.unpack('<13I', sym('x0x_dbg'))
        if debug[0] != 0x44424731:
            raise ValueError('Debug state header mismatch')
        result = {'source_commit': args.expected_head, 'model': model, 'scenario': scenario,
                  'duration_ms': 24000, 'wall_seconds': round(time.monotonic() - started, 3),
                  'ui_frame_starts': debug[7], 'max_audio_render_us': debug[2], 'firmware_late': debug[5],
                  'xruns': int.from_bytes(sym('audio_xruns'), 'little'),
                  'guard_activations': int.from_bytes(sym('eng_guard_count'), 'little'),
                  'xdata_fonts': int.from_bytes(sym('gfx_xdata_ok'), 'little'), 'hardware_tested': False}
        result['engine_kinds'] = [sym('original_bass')[v * part_size + kind_offset] for v in range(2)]
        if 'mix_gain' in symbols:
            result['lane_gain_multipliers'] = list(struct.unpack('<5f', sym('mix_gain')))
        hits = struct.unpack('<22I', sym('eng_hit_ms'))
        result['rows_triggered'] = [sum(v != 0 for v in hits[:11]), sum(v != 0 for v in hits[11:])]
        result.update(score_dma_trace(dest / 'dma.jsonl', symbols['abuf'][0],
                                     (dest / 'stereo.s16le').stat().st_size // 2048))
        rows = [json.loads(line) for line in (dest / 'dma.jsonl').read_text().splitlines()]
        result.update(validate_clock(rows, duration_ms=24000, coverage_start_ms=1000))
        hz = rows[0]['hz']
        edges = [r for r in rows if r['event'] == 'dma_edge' and not r['priming']]
        result['min_refill_margin_us'] = min((r['scheduled_tick'] - r['last_write_tick']) * 1e6 / hz for r in edges)
        loaded = [r for r in edges if r['scheduled_tick'] >= 6 * hz + result['dma_period_ticks']]
        nonzero = [sum(r['retired_nonzero_words'] > 0 for r in loaded), len(loaded)]
        result['completed_banks_nonzero_after_6s'] = nonzero
        expected_gain = 10 ** (12 / 20) if scenario == 'miami-gain' else 1.0
        result['criteria'] = {
            'all_scored_dma_refills_valid': result['dma_refill_verified'],
            'no_firmware_late_xruns_guards': result['firmware_late'] == result['xruns'] == result['guard_activations'] == 0,
            'peak_render_under_10809us': 0 < result['max_audio_render_us'] <= 10809,
            'fonts_valid': result['xdata_fonts'] == 1,
            'all_kit_rows_played': result['rows_triggered'] == [11, 11],
            'all_loaded_banks_nonzero': nonzero[0] == nonzero[1] > 0,
            'expected_engine_kinds': result['engine_kinds'] == ([1, 0] if scenario == 'miami-gain' else [2, 0]),
            'gain_values_loaded': len(result.get('lane_gain_multipliers', [])) == 5 and
                all(math.isclose(v, expected_gain, rel_tol=5e-5, abs_tol=1e-5) for v in result.get('lane_gain_multipliers', [])),
        }
        result['status'] = 'PASS' if all(result['criteria'].values()) else 'FAIL'
        result['artifact_sha256'] = {name: sha(dest / name) for name in
                                    ('run.log', 'ram.bin', 'stereo.s16le', 'dma.jsonl', 'work/lcd.ppm')}
        (dest / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        return result

    results = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {pool.submit(run, m, s): (m, s) for s in args.scenarios for m in args.models}
        for future in as_completed(futures):
            model, scenario = futures[future]
            try:
                result = future.result()
            except Exception as error:
                result = {'model': model, 'scenario': scenario, 'status': 'ERROR', 'error': str(error)}
            results[model + '-' + scenario] = result
            (output / 'emulator-results.json').write_text(json.dumps(results, indent=2) + '\n')
            print(json.dumps(result), flush=True)
    return int(any(row['status'] != 'PASS' for row in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
