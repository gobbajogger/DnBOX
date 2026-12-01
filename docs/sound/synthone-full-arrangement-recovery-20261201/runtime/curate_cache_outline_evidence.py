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
files('recovery-runtime/generic-control-outline-native', 'control-outline/native',
      ['fit-code-stack-summary.json', 'source-setup.json'])
for model in ['elite', 'pro']:
    source = f'recovery-runtime/generic-control-outline-native/recovery-generic-control-outline-{model}'
    target = f'control-outline/native/{model}'
    files(source, target, ['receipt.json', 'build.log', 'audit.log', 'idle-audit.json',
                          'idle-audit.log', 'flags.txt', 'function-extraction.json',
                          'voice_run_generic.function.txt', 'voice_update_generic_controls.function.txt',
                          'voice_update_prepared_controls.function.txt', 's1c_render.function.txt',
                          'split_upper.function.txt'])
files('generic-control-outline-recovery/native-probe', 'control-outline/proof',
      ['README.md', 'app.ld', 'fixture.c', 'parameters.py', 'preflight-both.json',
       'preflight-reference.json', 'run.py', 'start.S', 'run01.log'])
copy('generic-control-outline-recovery/native-probe/run01/receipt.json',
     'control-outline/proof/run01/receipt.json')
for name in ['build_generic_control_outline.py', 'analyze_generic_control_outline_builds.py']:
    copy(f'recovery-runtime/{name}', f'control-outline/native/{name}')
copy('recovery-runtime/baseline-benchmark/generic-control-outline-preflight.json',
     'control-outline/native/staging-preflight.json')
files('shared-floor-recovery', 'shared-floor/host',
      ['SCOPE.md', 'TEST-PLAN.md', 'BOUNDED-RUN.md', 'candidate.patch',
       'raw_floor_test.c', 'run-host.sh', 'wrapper.c', 'receipt.json',
       'direct-source-calls.txt', 'old-floor-r3.dis'])
files('shared-floor-recovery/host-bounded01', 'shared-floor/host/host-bounded01',
      ['receipt.json', 'inputs.txt', 'stdout.txt', 'stderr.txt', 'exit.txt'])
for variant in ['base', 'candidate', 'mutant']:
    for name in ['firmware/hal/fm_mac.h', 'firmware/src/dsp/fastmath.h']:
        copy(f'shared-floor-recovery/{variant}/{name}', f'shared-floor/host/{variant}/{name}')
files('recovery-runtime/shared-floor-native', 'shared-floor/native',
      ['fit-code-stack-summary.json', 'source-setup.json', 'staging-header-gate.json',
       'staging-runner.patch'])
for model in ['elite', 'pro']:
    source = f'recovery-runtime/shared-floor-native/recovery-shared-floor-{model}'
    target = f'shared-floor/native/{model}'
    files(source, target, ['receipt.json', 'build.log', 'audit.log', 'idle-audit.json',
                          'idle-audit.log', 'flags.txt', 'floor-opcode-inventory.json'])
    if model == 'elite':
        files(source, target, ['function-extraction.json', 'fm_floorf.function.txt',
                              'd9_shape_other.function.txt', 'bank_ratio.function.txt',
                              'rs_trigger.function.txt'])
    for src in sorted((ROOT / source / 'caller-functions').iterdir()):
        if src.suffix in ['.json', '.txt']:
            copy(str(src.relative_to(ROOT)), f'{target}/caller-functions/{src.name}')
source = 'recovery-runtime/shared-floor-native/previous-fmac-elite'
copy(f'{source}/floor-opcode-inventory.json', 'shared-floor/native/reference/floor-opcode-inventory.json')
for src in sorted((ROOT / source / 'caller-functions').iterdir()):
    if src.suffix in ['.json', '.txt']:
        copy(str(src.relative_to(ROOT)), f'shared-floor/native/reference/caller-functions/{src.name}')
files('shared-floor-recovery/native-probe', 'shared-floor/proof',
      ['README.md', 'app.ld', 'fixture.c', 'vectors.py', 'preflight-reference.json',
       'run.py', 'start.S', 'run01.log', 'run02.log'])
files('shared-floor-recovery/native-probe/run01', 'shared-floor/proof/run01',
      ['fixture.c', 'run.py'])
copy('shared-floor-recovery/native-probe/run01/0/failure.log', 'shared-floor/proof/run01/failure.log')
copy('shared-floor-recovery/native-probe/run02/receipt.json', 'shared-floor/proof/run02/receipt.json')
files('shared-floor-recovery/native-probe/run01-analysis', 'shared-floor/proof/run01-analysis',
      ['README.md', 'inputs-and-trace.json', 'bundle-screen.json', 'production-static.json',
       'scan.py', 'bundle.dis'])
for name in ['build_shared_floor.py', 'run_shared_floor_trial.py']:
    copy(f'recovery-runtime/{name}', f'shared-floor/native/{name}')
copy('recovery-runtime/baseline-benchmark/shared-floor-preflight.json',
     'shared-floor/native/staging-preflight.json')
copy('recovery-runtime/baseline-benchmark/fmac-peak-location-availability.json',
     'profile/fmac-peak-location-availability.json')
files('recovery-runtime/diagnostics/fmac-p660-owner-b-4400-4500ms-8s',
      'profile/fmac-early-invalid', ['execution.json', 'host-input-delay-source.json',
                                   'load-verification.json', 'runtime-placement.json',
                                   'window-validity.json'])
copy('recovery-runtime/run_fmac_early_profile.py', 'profile/fmac-early-invalid/run_fmac_early_profile.py')
copy('recovery-runtime/fmac-native/early-profile-runner.patch',
     'profile/fmac-early-invalid/early-profile-runner.patch')
files('shared-control-recovery', 'shared-control/host',
      ['README.md', 'TEST-PLAN.md', 'HOST-RESULT.md', 'candidate.patch', 'check.py',
       'exercise.c', 'identities.json', 'test-first-receipt.json',
       'RANKED-FINDINGS.md', 'independent-review.md', 'independent-review.json'])
files('shared-control-recovery/host-verification-01', 'shared-control/host/host-verification-01',
      ['baseline-receipt.json', 'host-receipt.json'])
receipts('shared-control-recovery/host-verification-01', 'shared-control/host/host-verification-01')
files('shared-control-guard-recovery', 'shared-control/guard',
      ['README.md', 'RESULT.md', 'TEST-PLAN.md', 'candidate.patch', 'fmac-candidate.patch',
       'identities.json', 'test-first-receipt.json', 'patch-attempt-01.json',
       'check-selection.py', 'independent-review.md', 'independent-review.json'])
files('shared-control-guard-recovery/reference', 'shared-control/guard/reference',
      ['native-command.json', 'host-command.json'])
files('shared-control-guard-recovery/selection-verification-01',
      'shared-control/guard/selection-verification-01',
      ['receipt.json', 'original-selection.c', 'candidate-selection.c', 'old-selection.c'])
files('recovery-runtime/shared-control-native', 'shared-control/native/default',
      ['fit-code-stack-summary.json', 'source-setup.json'])
for model in ['elite', 'pro']:
    source = f'recovery-runtime/shared-control-native/recovery-shared-control-{model}'
    target = f'shared-control/native/default/{model}'
    files(source, target, ['receipt.json', 'build.log', 'audit.log', 'idle-audit.json',
                          'idle-audit.log', 'flags.txt'])
    for src in sorted((ROOT / source).iterdir()):
        if src.name.endswith('.function.txt') or src.name == 'function-extraction.json':
            copy(str(src.relative_to(ROOT)), f'{target}/{src.name}')

# Frozen source and actual-model receipts for guarded sharing and combined batching.
files('recovery-runtime/shared-control-batch-native', 'history',
      ['recovery-shared-control-batch-source.bundle', 'recovery-shared-control-batch-source.json'])
files('shared-control-batch-recovery', 'shared-control-batch/host',
      ['README.md', 'TEST-PLAN.md', 'HOST-RESULT.md', 'candidate.patch', 'fmac-candidate.patch',
       'test-first-receipt.json', 'identities.json', 'port-receipt.json', 'independent-review.md',
       'independent-review.json', 'exercise.c', 'check.py', 'batch-cases.inc', 'shared-cases.inc',
       'reference/original-batch.patch'])
files('shared-control-batch-recovery/host-verification-01', 'shared-control-batch/host/host-verification-01',
      ['baseline-receipt.json', 'host-receipt.json'])
receipts('shared-control-batch-recovery/host-verification-01', 'shared-control-batch/host/host-verification-01')
copy('shared-control-recovery/shared-cases.inc', 'shared-control/host/shared-cases.inc')

for variant, target, names in [
        ('shared-control-guard', 'shared-control/guard/native',
         ['build_shared_control_guard.py', 'classify_shared_control_guard.py', 'compare_shared_control_guard.py']),
        ('shared-control-batch', 'shared-control-batch/native',
         ['build_shared_control_batch.py', 'analyze_shared_control_batch_builds.py',
          'finalize_shared_control_batch_evidence.py'])]:
    source = f'recovery-runtime/{variant}-native'
    files(source, target, ['source-setup.json', 'fit-code-stack-summary.json'])
    files('recovery-runtime', target, names)
    for model in ['elite', 'pro']:
        directory = f'{source}/recovery-{variant}-{model}'
        common = ['build.log', 'audit.log', 'idle-audit.log', 'flags.txt', 'receipt.json', 'idle-audit.json']
        if variant == 'shared-control-guard':
            common.extend(['metadata-classification.json', 'native-equivalence.json'])
        else:
            common.extend(['direct-control-call-graph.json', 'batch-abi-inspection.json', 'function-extraction.json'])
            common.extend(p.name for p in sorted((ROOT / directory).glob('*.function.txt')))
            files(f'{source}/previous-guard-{model}', f'{target}/previous-guard-{model}',
                  ['function-extraction.json', 'voice_update_shared_controls.function.txt'])
        files(directory, f'{target}/{model}', common)

copy('recovery-runtime/run_placement_trial.py', 'shared-control-batch/native/run_placement_trial.py')
copy('recovery-runtime/shared-control-batch-native/build-driver.patch', 'shared-control-batch/native/build-driver.patch')
files('recovery-runtime/baseline-benchmark', 'shared-control-batch/native', ['shared-control-batch-preflight.json'])
# Include original fixture revisions, failed diagnostic logs and both terminal suite receipts.
# Leave the large ELF, PCM, RAM, object files and transient disassembly in the source workspaces.
for source, target in [('shared-control-recovery/native-probe', 'shared-control/guard/proof'),
                       ('shared-control-batch-recovery/native-probe', 'shared-control-batch/proof')]:
    for src in sorted((ROOT / source).rglob('*')):
        if src.is_file() and src.suffix in {'.py', '.md', '.log', '.c', '.S', '.ld', '.json'}:
            copy(str(src.relative_to(ROOT)), f'{target}/{src.relative_to(ROOT / source)}')

# Optional completed artifacts are admitted only with their terminal summary.
play = ROOT / 'recovery-runtime/baseline-benchmark'
for variant in ['phaser-cache-compact', 'generic-control-outline', 'shared-floor', 'shared-control-batch']:
    if not (play / f'{variant}-pair-summary.json').is_file():
        continue
    for name in [f'{variant}-pair-summary.json', f'{variant}-input-comparison.json']:
        copy(f'recovery-runtime/baseline-benchmark/{name}', f'playback/{name}')
    for scene in ['p660-owner-b', 'p893-owner-a']:
        directory = f'{variant}-elite-{scene}-8s'
        files(f'recovery-runtime/baseline-benchmark/{directory}', f'playback/{directory}',
              ['capture-receipt.json', 'report.json', 'runtime-placement.json', 'stack-markers.json'])
        if variant == 'shared-control-batch':
            files(f'recovery-runtime/baseline-benchmark/{directory}', f'playback/{directory}',
                  ['batch-runtime.json', 'comparisons.json', 'shift0/run.log', 'shift0/result.json',
                   'shift0/dma.jsonl', 'shift0/scene.keys'])
            files('recovery-runtime/baseline-benchmark', 'playback',
                  [f'{directory}-execution.json', f'{directory}-replay.log', f'stage-{variant}-elite-{scene}.log'])
        name = f'stage-{variant}-elite-{scene}-receipt.json'
        copy(f'recovery-runtime/baseline-benchmark/{name}', f'playback/{name}')

copy('recovery-runtime/curate_cache_outline_evidence.py', 'runtime/curate_cache_outline_evidence.py')
index['scope'] = ('Recovered runtime and retained exact DSP improvements; bounded host and linked-native '
                  'semantic proofs; failed strict full-scene captures and rejected flash-fit candidates; '
                  'compact phaser cache, control outline, shared floor, guarded shared controls and rejected control batching; attribution-only profile. '
                  'Zero-dropout/full-tail goal remains unqualified; consult README and each receipt for scope.')
index['files'] = list(entries.values())
history = DEST / 'history/README.md'
history_data = history.read_bytes()
entries['history/README.md'] = {'path': 'history/README.md', 'source': str(history),
                              'bytes': len(history_data),
                              'sha256': hashlib.sha256(history_data).hexdigest()}
index['files'] = list(entries.values())
for entry in index['files']:
    data = (DEST / entry['path']).read_bytes()
    assert len(data) == entry['bytes'], entry['path']
    assert hashlib.sha256(data).hexdigest() == entry['sha256'], entry['path']
INDEX.write_text(json.dumps(index, indent=2) + '\n')
print(json.dumps({'copied': len(copied), 'verified_entries': len(index['files']),
                  'total_indexed_bytes': sum(x['bytes'] for x in index['files'])}, indent=2))
