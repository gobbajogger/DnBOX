#!/usr/bin/env python3
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess

out = Path(__file__).resolve().parent
before = json.loads((out / 'source-before.json').read_text())
root = Path(before['worktree'])
getgit = lambda *args: subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()
after = {'commit': getgit('rev-parse', 'HEAD'), 'tree': getgit('rev-parse', 'HEAD^{tree}'), 'tracked_status': getgit('status', '--porcelain', '--untracked-files=no')}
(out / 'source-after.json').write_text(json.dumps(after, indent=2) + '\n')
assert after['commit'] == before['commit'] and after['tree'] == before['tree']
assert not after['tracked_status']
assert (out / 'exit-code.txt').is_file(), 'suite is not complete'
result_dir = root / 'build/host/.results'
shutil.copytree(result_dir, out / 'runner-results', dirs_exist_ok=True)
results = {}
for p in sorted(result_dir.iterdir()):
    if '.' in p.name:
        continue
    line = p.read_text()
    m = re.match(r'\s*(ok|FAIL|not-run)\s+(\S+)', line)
    if not m:
        continue
    state, name = m.groups()
    assert name not in results, ('duplicate', name)
    duration = p.with_suffix('.time')
    seconds = int(duration.read_text().split()[0]) if duration.exists() else None
    results[name] = {'result': state, 'seconds': seconds, 'runner_output': line.rstrip()}
selected = before['selected_tests']
missing = sorted(set(selected) - set(results))
extra = sorted(set(results) - set(selected))
for p in sorted((root / 'build/host').rglob('*.log')):
    target = out / 'logs' / p.relative_to(root / 'build/host')
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, target)
for relative in ('ui-synthone-tape/result.json', 'synthone-mod-factory/legacy/receipt.json', 'synthone-mod-factory/stock/receipt.json'):
    source = root / 'build/host' / relative
    if source.exists():
        target = out / 'details' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
summary = {'source': after, 'exit_code': int((out / 'exit-code.txt').read_text()), 'requested': len(selected), 'passed': sum(v['result'] == 'ok' for v in results.values()), 'failed': sum(v['result'] == 'FAIL' for v in results.values()), 'not_run': sum(v['result'] == 'not-run' for v in results.values()), 'missing': missing, 'extra': extra, 'results': {n: results.get(n) for n in selected}}
(out / 'results.json').write_text(json.dumps(summary, indent=2) + '\n')
(out / 'results.tsv').write_text('suite\tresult\tseconds\n' + ''.join(f"{n}\t{results[n]['result']}\t{results[n]['seconds']}\n" for n in selected if n in results))
manifest = []
for p in sorted(out.rglob('*')):
    if p.is_file() and p.name != 'SHA256SUMS':
        manifest.append(hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + str(p.relative_to(out)))
(out / 'SHA256SUMS').write_text('\n'.join(manifest) + '\n')
print(json.dumps(summary, indent=2))
assert not missing and not extra
assert summary['exit_code'] == 0 and summary['passed'] == len(selected) and summary['failed'] == 0 and summary['not_run'] == 0
