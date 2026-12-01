#!/usr/bin/env python3
"""Copy bounded proof and failure receipts; do not rewrite original evidence."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path('/workspace/scratch/108720a099e0')
DEST = ROOT / 'firmware/docs/sound/synthone-full-arrangement-recovery-20261201'
index_path = DEST / 'evidence-index.json'
index = json.loads(index_path.read_text())
entries = {entry['path']: entry for entry in index['files']}
copied = []

def copy(source, target):
    src, dst = ROOT / source, DEST / target
    if not src.is_file():
        raise FileNotFoundError(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    data = dst.read_bytes()
    entries[target] = {'path': target, 'source': str(src), 'bytes': len(data),
                      'sha256': hashlib.sha256(data).hexdigest()}
    copied.append(target)

def files(source, target, names):
    for name in names:
        copy(f'{source}/{name}', f'{target}/{name}')

files('shape-compact-recovery', 'compound/compact-shape',
      ['PLAN.md', 'README.md', 'candidate.patch', 'check.py', 'exercise.c',
       'host-receipt.json', 'identities.json'])
files('shape-compact-recovery/unit', 'compound/compact-shape/unit',
      ['run.py', 'test.c', 'functions.inc', 'green-receipt.json'])
files('phaser-recovery', 'compound/phaser',
      ['HOST-RESULTS.md', 'README.md', 'TEST-PLAN.md', 'differential.c',
       'preparation.json', 'prepare_candidates.py', 'verify.py',
       'SHA256SUMS', 'snapshot-verification.json'])
for variant in ('coefficients', 'cosine'):
    copy(f'phaser-recovery/{variant}/candidate.patch',
         f'compound/phaser/{variant}/candidate.patch')
for attempt in ('host-verification-01', 'host-verification-02'):
    for src in sorted((ROOT / 'phaser-recovery' / attempt).iterdir()):
        if src.name == 'receipt.json' or src.suffix == '.log':
            copy(str(src.relative_to(ROOT)), f'compound/phaser/{attempt}/{src.name}')

files('dsp-recovery/compound-probe', 'compound/proof',
      ['README.md', 'app.ld', 'fixture.c', 'phaser.py', 'preflight-baseline.json',
       'run.py', 'run01.log', 'start.S', 'vectors.py'])
copy('dsp-recovery/compound-probe/run01/receipt.json', 'compound/proof/run01/receipt.json')
files('recovery-runtime/compound-native', 'compound/native',
      ['fit-code-stack-summary.json', 'source-setup-compound.json', 'compound-commit.txt'])
for model in ('elite', 'pro'):
    files(f'recovery-runtime/compound-native/recovery-compound-{model}',
          f'compound/native/{model}',
          ['receipt.json', 'audit.log', 'idle-audit.json', 'idle-audit.log',
           'new-helper-placement-gate.json', 'flags.txt'])
files('recovery-runtime/compound-native/recovery-compound-elite', 'compound/native/elite',
      ['function-extraction.json', 'phaser_ch.function.txt', 'phaser_stage_cos.function.txt',
       's1u_phaser_run.function.txt', 'shape_morph.function.txt'])
files('recovery-runtime/compound-native/recovery-compound-compact-elite',
      'compound/native/compact-only-elite', ['receipt.json', 'fit-code-stack-summary.json'])

files('phase-floor-recovery', 'phase-floor',
      ['README.md', 'TEST-PLAN.md', 'candidate.patch', 'baseline-floor-r3.txt',
       'HOST-SHA256SUMS', 'HOST-SNAPSHOT-VERIFICATION.json'])
files('phase-floor-recovery/host', 'phase-floor/host',
      ['RESULTS.md', 'TEST-PLAN.md', 'oracle.c', 'verify.py', 'wrapper.c'])
for attempt in ('host-verification-01', 'host-verification-02'):
    for src in sorted((ROOT / 'phase-floor-recovery' / attempt).iterdir()):
        if src.name == 'receipt.json' or src.suffix == '.log':
            copy(str(src.relative_to(ROOT)), f'phase-floor/{attempt}/{src.name}')
files('phase-floor-recovery/native-probe', 'phase-floor/proof',
      ['README.md', 'app.ld', 'fixture.c', 'preflight-baseline.json',
       'preflight-both.json', 'run.py', 'run01.log', 'run02.log', 'run03.log',
       'start.S', 'words.py'])
for attempt in ('run01', 'run02'):
    files(f'phase-floor-recovery/native-probe/{attempt}', f'phase-floor/proof/{attempt}',
          ['run.py', 'fixture.c'])
copy('phase-floor-recovery/native-probe/run03/receipt.json', 'phase-floor/proof/run03/receipt.json')
files('recovery-runtime/phase-floor-native', 'phase-floor/native',
      ['fit-code-stack-summary.json', 'source-setup.json', 'commit.txt', 'renderer-model-addresses.json'])
for model in ('elite', 'pro'):
    files(f'recovery-runtime/phase-floor-native/recovery-phase-floor-{model}',
          f'phase-floor/native/{model}',
          ['receipt.json', 'audit.log', 'idle-audit.json', 'idle-audit.log',
           'phase-path-gate.json', 'function-extraction.json',
           'voice_run_generic.function.txt', 'fm_floorf.function.txt', 'flags.txt'])

files('generic-batch-recovery', 'failed-batch/original',
      ['README.md', 'TEST-PLAN.md', 'baseline-receipt.json', 'candidate.patch',
       'check.py', 'exercise.c', 'host-receipt.json', 'identities.json'])
files('generic-batch-minsize-recovery', 'failed-batch/minsize',
      ['README.md', 'TEST-PLAN.md', 'candidate.patch', 'revision.patch', 'identities.json'])
for variant in ('generic-batch', 'generic-batch-minsize'):
    files(f'recovery-runtime/{variant}-native/recovery-{variant}-elite',
          f'failed-batch/native/{variant}', ['receipt.json', 'build.log'])

for variant in ('compound', 'phase-floor'):
    for name in (f'{variant}-pair-summary.json', f'{variant}-input-comparison.json'):
        copy(f'recovery-runtime/baseline-benchmark/{name}', f'playback/{name}')
    for scene in ('p660-owner-b', 'p893-owner-a'):
        directory = f'{variant}-elite-{scene}-8s'
        files(f'recovery-runtime/baseline-benchmark/{directory}', f'playback/{directory}',
              ['capture-receipt.json', 'report.json', 'runtime-placement.json', 'stack-markers.json'])
        name = f'stage-{variant}-elite-{scene}-receipt.json'
        copy(f'recovery-runtime/baseline-benchmark/{name}', f'playback/{name}')

files('fmac-recovery', 'fmac/host',
      ['README.md', 'TEST-PLAN.md', 'arithmetic.c', 'arithmetic-green.log',
       'arithmetic-red.log', 'candidate.patch', 'check.py', 'engine.c',
       'instrumented.c', 'prepare.py', 'receipt.json', 'reference.log',
       'candidate.log', 'counted.log', 'fused.log', 'verification.log'])
files('fmac-recovery/initial-instrumentation', 'fmac/host/initial-instrumentation',
      ['counted.log', 'fused.log', 'instrumented.c', 'prepare.py', 'receipt.json'])
files('fmac-recovery/native-probe', 'fmac/proof',
      ['README.md', 'app.ld', 'fixture.c', 'parameters.py', 'preflight-both.json',
       'run.py', 'run01.log', 'run02.log', 'sites.py', 'start.S'])
copy('fmac-recovery/native-probe/run01/driver.py', 'fmac/proof/run01/driver.py')
copy('fmac-recovery/native-probe/run02/receipt.json', 'fmac/proof/run02/receipt.json')
files('recovery-runtime/fmac-native', 'fmac/native',
      ['commit.txt', 'fit-code-stack-summary.json', 'seven-mac-windows.json', 'source-setup.json'])
for model in ('elite', 'pro'):
    files(f'recovery-runtime/fmac-native/recovery-fmac-{model}', f'fmac/native/{model}',
          ['receipt.json', 'audit.log', 'idle-audit.json', 'idle-audit.log',
           'flags.txt', 'voice_run_generic.function.txt'])
files('worker-batch-recovery', 'worker-batch/host',
      ['README.md', 'TEST-PLAN.md', 'baseline-receipt.json', 'candidate.patch',
       'check.py', 'exercise.c', 'host-receipt.json', 'identities.json', 'verification-summary.json'])
for name in ('fmac-pair-summary.json', 'fmac-input-comparison.json'):
    copy(f'recovery-runtime/baseline-benchmark/{name}', f'playback/{name}')
for scene in ('p660-owner-b', 'p893-owner-a'):
    directory = f'fmac-elite-{scene}-8s'
    files(f'recovery-runtime/baseline-benchmark/{directory}', f'playback/{directory}',
          ['capture-receipt.json', 'report.json', 'runtime-placement.json', 'stack-markers.json'])
    name = f'stage-fmac-elite-{scene}-receipt.json'
    copy(f'recovery-runtime/baseline-benchmark/{name}', f'playback/{name}')

copy('recovery-runtime/curate_compound_phase_evidence.py', 'runtime/curate_compound_phase_evidence.py')
index['scope'] = ('Recovered runtime; retained placement, exact waveform, phaser, guarded '
                  'phase-floor and two-round generic MAC optimizations; bounded native semantic proofs; thirteen failed '
                  'strict eight-second captures; two batch fit failures; attribution-only '
                  'profile. Zero-dropout/full-tail goal remains unqualified.')
index['files'] = list(entries.values())
for entry in index['files']:
    data = (DEST / entry['path']).read_bytes()
    assert len(data) == entry['bytes'], entry['path']
    assert hashlib.sha256(data).hexdigest() == entry['sha256'], entry['path']
index_path.write_text(json.dumps(index, indent=2) + '\n')
print(json.dumps({'copied': len(copied), 'verified_entries': len(index['files']),
                  'total_indexed_bytes': sum(x['bytes'] for x in index['files'])}, indent=2))
