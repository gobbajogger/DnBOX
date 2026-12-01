#!/usr/bin/env python3
"""First-stage integer proof, before generating the production revision."""
from pathlib import Path
import hashlib
import json
import subprocess as sp

HERE = Path(__file__).resolve().parent
OUT = HERE / 'interval-shared-base-verification-01'
if OUT.exists(): raise RuntimeError('Use a fresh output directory')
OUT.mkdir()
compiler = '/usr/bin/cc'
def identity(p):
    p = Path(p).resolve(); data = p.read_bytes()
    return {'path': str(p), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
r = {'status': 'RUNNING', 'compiler': identity(compiler),
     'compiler_version': sp.check_output([compiler, '--version'], text=True).splitlines()[0],
     'source': identity(HERE / 'interval_shared_base.c'), 'runner': identity(__file__), 'steps': []}
def save(): (OUT / 'receipt.json').write_text(json.dumps(r, indent=2) + '\n')
def run(name, cmd, expected):
    c = sp.run(list(map(str, cmd)), capture_output=True, text=True)
    log = OUT / (name + '.log'); log.write_text(c.stdout + c.stderr)
    row = {'name': name, 'command': list(map(str, cmd)), 'returncode': c.returncode,
           'expected': expected, 'log': identity(log)}
    if c.stdout.strip().startswith('{'): row['result'] = json.loads(c.stdout)
    r['steps'].append(row); save()
    if c.returncode != expected:
        r['status'] = 'FAIL'; save(); raise RuntimeError((name, c.returncode, c.stdout, c.stderr))
    if expected == 3: assert row['result']['status'] == 'MISMATCH'
for mutant in (1, 2, 3, 0):
    name = f'mutant-{mutant}' if mutant else 'correct'
    exe = OUT / name
    run(name + '-build', [compiler, '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
        '-fsanitize=undefined', '-fno-sanitize-recover=all', f'-DMUTANT={mutant}', HERE / 'interval_shared_base.c', '-o', exe], 0)
    run(name, [exe], 3 if mutant else 0)
r['status'] = 'INTEGER_INTERVAL_IDENTITY_PASS'
save(); print(json.dumps(r['steps'][-1]['result'], indent=2))
