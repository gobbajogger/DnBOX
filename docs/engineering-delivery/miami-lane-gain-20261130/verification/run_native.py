#!/usr/bin/env python3
"""Build one exact committed DnBOX candidate in a private snapshot; no publishing."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
sys.dont_write_bytecode = True


def git(source, *args):
    return subprocess.check_output(['git', '-C', str(source), *args], text=True).strip()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def identity(source):
    return {'commit': git(source, 'rev-parse', 'HEAD'),
            'tree': git(source, 'rev-parse', 'HEAD^{tree}'),
            'status': git(source, 'status', '--porcelain', '--untracked-files=normal')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('/home/agent/dnbox-lane-gain-builds/firmware'))
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--output', type=Path, required=True, help='New directory outside source')
    parser.add_argument('--shared-inputs', type=Path, default=Path('/workspace/scratch/5783b5fcc0f0/build-inputs'))
    parser.add_argument('--version', default='0.0.31')
    parser.add_argument('--models', nargs='+', choices=('elite', 'pro'), default=['elite', 'pro'])
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    expected = git(source, 'rev-parse', args.expected_head + '^{commit}')
    original = identity(source)
    if original['commit'] != expected or original['status']:
        raise ValueError('Source must be clean at the requested commit: ' + json.dumps(original))
    output = args.output.resolve()
    if output.exists() or output == source or source in output.parents:
        raise ValueError('Output must be new and outside the source checkout')
    output.mkdir(parents=True)
    logs = output / 'logs'
    logs.mkdir()
    checkout = output / 'source'
    shared = args.shared_inputs.resolve(strict=True)
    with (logs / 'source-snapshot.log').open('w') as stream:
        subprocess.run(['git', 'clone', '--shared', '--no-checkout', str(source), str(checkout)],
                       stdout=stream, stderr=subprocess.STDOUT, check=True)
        sparse = sorted(set(git(source, 'sparse-checkout', 'list').splitlines()) |
                        {'ble', 'LICENSES', 'releases', 'experiments/original_synth', 'experiments/wobble'})
        subprocess.run(['git', '-C', str(checkout), 'sparse-checkout', 'set', '--cone', *sparse],
                       stdout=stream, stderr=subprocess.STDOUT, check=True)
        subprocess.run(['git', '-C', str(checkout), 'checkout', '--detach', expected],
                       stdout=stream, stderr=subprocess.STDOUT, check=True)
    snapshot = identity(checkout)
    if snapshot != original:
        raise ValueError('Snapshot differs from selected source: ' + json.dumps(snapshot))
    spec = importlib.util.spec_from_file_location('native_probe', checkout / 'tools/native_nightly_build_probe.py')
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    toolchain = shared / 'jieli-linux-toolchains-20260730.1'
    shared_sdk = shared / 'fw-AC79_AIoT_SDK-AC79NN_SDK_V1.2.14_2026-10-13'
    verified = probe.verify_inputs(toolchain, shared_sdk)
    sdk = output / 'sdk'
    for relative in verified['sdk_pins_sha256']:
        dest = sdk / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(shared_sdk / relative, dest)
    probe.verify_inputs(toolchain, sdk)
    input_pins = {
        'nightly-direct-flags.txt': '033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc',
        'nightly-payloads/s1-906.pack': 'd5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43',
        'nightly-payloads/slot1.img': '77ae0a208740797b35f5a92164980e8a48b1529e5c003ff9e706481719500cf8',
        'nightly-payloads/slot2.img': '5c87d668124fff63d092acb0493c94515a9010463c148c0fc9bf522bea0ee947',
    }
    inputs = output / 'inputs'
    inputs.mkdir()
    for name, digest in input_pins.items():
        if sha(shared / name) != digest:
            raise ValueError('Pinned input mismatch: ' + name)
        shutil.copy2(shared / name, inputs / Path(name).name)
    wrapper = output / 'native_link_map.py'
    wrapper.write_text('''import json
from pathlib import Path
import runpy
import subprocess
import sys
map_path=Path(sys.argv[1]).resolve()
build_script=sys.argv[2]
sys.argv=sys.argv[2:]
run=subprocess.run
def mapped_run(command,*args,**kwargs):
    if isinstance(command,list) and str(command[0]).endswith('/pi32v2/bin/ld') and '-o' in command and str(command[command.index('-o')+1]).endswith('/x0x.elf'):
        command=[*command,'-Map',str(map_path)]
        map_path.with_suffix('.argv.json').write_text(json.dumps(command,indent=2)+'\\n')
    return run(command,*args,**kwargs)
subprocess.run=mapped_run
runpy.run_path(build_script,run_name='__main__')
''')
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('X0X_', 'DNBOX_', 'JIELI_')) and k not in ('BOARD', 'MODEL', 'AC79_SDK', 'SDK_LOCAL')}
    env.update(JIELI_TOOLCHAIN=str(toolchain), AC79_SDK=str(sdk), JIELI_DOCKER='0',
               X0X_S1C='1', X0X_SYNTHONE_PATCH='1', X0X_DEV_PADCAL='0',
               X0X_FITTAB_IN_APP='1', X0X_FITTAB_RODATA='1', X0X_JOBS='4',
               DNBOX_LOCAL_S1_906_PACK=str(inputs / 's1-906.pack'),
               DNBOX_LOCAL_FIVE_BREAKS=str(inputs), X0X_GEN_CACHE=str(output / 'generated-cache'),
               PYTHONDONTWRITEBYTECODE='1')
    dsp = 'docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp'
    manifest = {'source': snapshot, 'source_checkout': str(checkout), 'version': args.version,
                'verified_toolchain_sdk': verified, 'input_pins': input_pins,
                'scope': 'Native builds and memory fit only; no device write or publication',
                'models': {}}
    for model in args.models:
        profile = 'lane-gain-' + model
        command = [sys.executable, '-B', str(wrapper), str(output / f'native-{model}.map'),
                   dsp + '/build-diagnostic.py', model, '--profile', profile,
                   '--flags', str(inputs / 'nightly-direct-flags.txt'),
                   '--settings', dsp + '/realtime-playback/direct-settings.json',
                   '--nightly-version', args.version]
        started = time.monotonic()
        log = logs / f'native-{model}.log'
        with log.open('w') as stream:
            try:
                code = subprocess.run(command, cwd=checkout, env=env, stdout=stream,
                                      stderr=subprocess.STDOUT, timeout=300).returncode
            except subprocess.TimeoutExpired:
                code = 124
                stream.write('\nTimed out after 300 seconds\n')
        prefix = checkout / 'build' / profile
        modeldir = prefix / ('smk37-elite' if model == 'elite' else 'smk37')
        paths = {'app': modeldir / 'x0x.bin', 'elf': modeldir / 'x0x.elf',
                 'ota': modeldir / 'loader/ota.bin', 'xdata': modeldir / 'xdata.img',
                 'font_header': modeldir / 'gen/felucca_font.h',
                 'unbundled_package': prefix / ('x0x-smk37-elite.fwsc' if model == 'elite' else 'x0x-smk37.fwsc')}
        row = {'command': command, 'exit': code, 'seconds': round(time.monotonic() - started, 3),
               'log': str(log), 'log_sha256': sha(log),
               'summary': [line for line in log.read_text().splitlines() if any(marker in line for marker in
                   ('XIP free:', 'pool ', 'RAM .data', 'XDATA:', 'FITTAB:', 'package ', 'loader:', 'error:', 'ERROR', 'overflow'))],
               'artifacts': {key: {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}
                             for key, path in paths.items() if path.is_file()}}
        manifest['models'][model] = row
        (output / 'native-build.json').write_text(json.dumps(manifest, indent=2) + '\n')
        print(json.dumps({'model': model, 'exit': code, 'seconds': row['seconds'], 'summary': row['summary']}), flush=True)
    manifest['source_after'] = identity(checkout)
    if manifest['source_after'] != snapshot:
        raise ValueError('Build modified the pinned source checkout')
    (output / 'native-build.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return int(any(row['exit'] for row in manifest['models'].values()))


if __name__ == '__main__':
    raise SystemExit(main())
