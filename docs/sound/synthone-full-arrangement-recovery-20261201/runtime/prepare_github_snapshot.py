#!/usr/bin/env python3
"""Prepare exact committed Git data for the connected GitHub API; never publish."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--repo', type=Path, required=True)
p.add_argument('--base-local', required=True)
p.add_argument('--parent-remote', required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()

def git(*args):
    return subprocess.check_output(['git', *args], cwd=a.repo)

head = git('rev-parse', 'HEAD').decode().strip()
tree = git('rev-parse', 'HEAD^{tree}').decode().strip()
base_tree = git('rev-parse', a.base_local + '^{tree}').decode().strip()
raw = git('diff', '--name-status', '--no-renames', '-z', a.base_local, head).split(b'\0')
elements, blobs = [], []
for i in range(0, len(raw) - 1, 2):
    status, path = raw[i].decode(), raw[i + 1].decode()
    if path.startswith('.github/workflows/') or Path(path).suffix.lower() in ('.img', '.ipa', '.component', '.vst3'):
        raise ValueError('Excluded publication path: ' + path)
    if status == 'D':
        elements.append({'path': path, 'mode': '100644', 'type': 'blob', 'sha': None})
        continue
    mode, kind, sha = git('ls-tree', head, '--', path).decode().split('\t')[0].split()
    if kind != 'blob':
        raise ValueError('Review unsupported Git object: ' + path)
    data = git('cat-file', 'blob', sha)
    element = {'path': path, 'mode': mode, 'type': kind}
    try:
        element['content'] = data.decode('utf-8')
    except UnicodeDecodeError:
        element['sha'] = sha
        blobs.append({'path': path, 'expected_sha': sha, 'encoding': 'base64',
                      'content': base64.b64encode(data).decode()})
    elements.append(element)

payload = {'repository_full_name': 'gobbajogger/DnBOX', 'base_tree_sha': base_tree,
           'tree_elements': elements}
document = {'tree_request': payload, 'blobs': blobs}
a.out.mkdir(parents=True, exist_ok=True)
path = a.out / 'payload.json'
path.write_text(json.dumps(document, ensure_ascii=True, separators=(',', ':')))
meta = {'repository': 'gobbajogger/DnBOX',
        'branch': 'lane/sound-full-arrangement-recovery-20261201',
        'local_commit': head, 'expected_tree': tree, 'base_local': a.base_local,
        'base_tree': base_tree, 'parent_remote': a.parent_remote,
        'changed_files': len(elements), 'binary_blobs': len(blobs),
        'payload_bytes': path.stat().st_size,
        'payload_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'chunk_bytes': 131072}
(a.out / 'manifest.json').write_text(json.dumps(meta, indent=2) + '\n')
print(json.dumps(meta, indent=2))
