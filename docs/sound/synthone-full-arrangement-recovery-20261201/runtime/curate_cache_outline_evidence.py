#!/usr/bin/env python3
"""Preserve bounded cache/outline source and receipts without build payloads."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path('/workspace/scratch/108720a099e0')
DEST = ROOT / 'firmware/docs/sound/synthone-full-arrangement-recovery-20261201'
INDEX = DEST / 'evidence-index.json'
index = json.loads(INDEX.read_text())
entries = {entry['path']: entry for entry in index['files']}
copied = []


def copy(source, target):
    src, dst = ROOT / source, DEST / target
    if not src.is_file():
        raise FileNotFoundError(src)
    data = src.read_bytes()
    assert len(data) < 8_000_000, src
    assert src.suffix not in {'.img', '.ipa', '.fwsc', '.elf', '.o', '.exe', '.so', '.bin'}, src
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    assert dst.read_bytes() == data, dst
    entries[target] = {'path': target, 'source': str(src), 'bytes': len(data),
                      'sha256': hashlib.sha256(data).hexdigest()}
    copied.append(target)


def files(source, target, names):
    for name in names:
        copy(f'{source}/{name}', f'{target}/{name}')


def receipts(source, target):
    for src in sorted((ROOT / source).iterdir()):
        if src.is_file() and (src.name == 'receipt.json' or src.suffix == '.log'):
            copy(str(src.relative_to(ROOT)), f'{target}/{src.name}')


shared = ['README.md', 'HOST-RESULTS.md', 'TEST-PLAN.md', 'candidate.patch',
          'check.py', 'prepare.py', 'engine.c', 'cache-oracle.c', 'unit-wrapper.c', 'identities.json']
for source, target in [('phaser-cache-recovery', 'phaser-cache/original'),
                       ('phaser-cache-compact-recovery', 'phaser-cache/compact')]:
    files(source, target, shared)
    receipts(f'{source}/host-verification-01', f'{target}/host-verification-01')
files('phaser-cache-compact-recovery', 'phaser-cache/compact',
      ['revision.patch', 'check_interval.py', 'check_interval_shared_base.py',
       'interval.c', 'interval_shared_base.c', 'evidence-index.json',
       'independent-review.md', 'independent-review.json'])
for attempt in ['interval-verification-01', 'interval-shared-base-verification-01']:
    receipts(f'phaser-cache-compact-recovery/{attempt}', f'phaser-cache/compact/{attempt}')

files('recovery-runtime/phaser-cache-native', 'phaser-cache/native/original-failed',
      ['failure-summary.json', 'source-setup.json'])
files('recovery-runtime/phaser-cache-native/recovery-phaser-cache-elite',
      'phaser-cache/native/original-failed/elite', ['receipt.json', 'build.log', 'flags.txt'])
files('recovery-runtime/phaser-cache-compact-native', 'phaser-cache/native/compact',
      ['fit-code-stack-summary.json', 'source-setup.json', 'staging-runner.patch'])
copy('recovery-runtime/run_phaser_cache_compact_trial.py',
     'phaser-cache/native/compact/run_phaser_cache_compact_trial.py')
copy('recovery-runtime/baseline-benchmark/phaser-cache-compact-preflight.json',
     'phaser-cache/native/compact/staging-preflight.json')
for model in ['elite', 'pro']:
    source = f'recovery-runtime/phaser-cache-compact-native/recovery-phaser-cache-compact-{model}'
    target = f'phaser-cache/native/compact/{model}'
    files(source, target, ['receipt.json', 'build.log', 'audit.log', 'idle-audit.json',
                          'idle-audit.log', 'flags.txt', 'cache-path-gate.json',
                          'function-extraction.json', 's1c_render.function.txt',
                          's1u_phaser_run.function.txt', 's1u_phaser_run_cached.function.txt',
                          'silent_advance.function.txt'])
files('recovery-runtime/phaser-cache-compact-native/phase-floor-reference-functions',
      'phaser-cache/native/compact/reference-functions',
      ['function-extraction.json', 'phaser_ch.function.txt', 's1u_phaser_run.function.txt',
       'silent_advance.function.txt'])
files('phaser-cache-compact-recovery/native-probe', 'phaser-cache/proof',
      ['README.md', 'app.ld', 'fixture.c', 'parameters.py', 'preflight-both.json',
       'preflight-reference.json', 'run.py', 'start.S', 'run01.log', 'run02.log'])
copy('phaser-cache-compact-recovery/native-probe/run01/fixture.c',
     'phaser-cache/proof/run01/fixture.c')
copy('phaser-cache-compact-recovery/native-probe/run02/receipt.json',
     'phaser-cache/proof/run02/receipt.json')
files('generic-control-outline-recovery', 'control-outline/host',
      ['README.md', 'TEST-PLAN.md', 'candidate.patch', 'check.py', 'exercise.c',
       'identities.json', 'baseline-receipt.json', 'host-receipt.json', 'verification-summary.json'])
for src in sorted((ROOT / 'generic-control-outline-recovery').glob('*.log')):
    copy(str(src.relative_to(ROOT)), f'control-outline/host/{src.name}')

# Optional completed artifacts are admitted only with their terminal summary.
play = ROOT / 'recovery-runtime/baseline-benchmark'
variant = 'phaser-cache-compact'
if (play / f'{variant}-pair-summary.json').is_file():
    for name in [f'{variant}-pair-summary.json', f'{variant}-input-comparison.json']:
        copy(f'recovery-runtime/baseline-benchmark/{name}', f'playback/{name}')
    for scene in ['p660-owner-b', 'p893-owner-a']:
        directory = f'{variant}-elite-{scene}-8s'
        files(f'recovery-runtime/baseline-benchmark/{directory}', f'playback/{directory}',
              ['capture-receipt.json', 'report.json', 'runtime-placement.json', 'stack-markers.json'])
        name = f'stage-{variant}-elite-{scene}-receipt.json'
        copy(f'recovery-runtime/baseline-benchmark/{name}', f'playback/{name}')

copy('recovery-runtime/curate_cache_outline_evidence.py', 'runtime/curate_cache_outline_evidence.py')
index['scope'] = ('Recovered runtime and retained exact DSP improvements; bounded host and linked-native '
                  'semantic proofs; failed strict full-scene captures and rejected flash-fit candidates; '
                  'compact phaser cache and generic control outline experiments; attribution-only profile. '
                  'Zero-dropout/full-tail goal remains unqualified; consult README and each receipt for scope.')
index['files'] = list(entries.values())
for entry in index['files']:
    data = (DEST / entry['path']).read_bytes()
    assert len(data) == entry['bytes'], entry['path']
    assert hashlib.sha256(data).hexdigest() == entry['sha256'], entry['path']
INDEX.write_text(json.dumps(index, indent=2) + '\n')
print(json.dumps({'copied': len(copied), 'verified_entries': len(index['files']),
                  'total_indexed_bytes': sum(x['bytes'] for x in index['files'])}, indent=2))
