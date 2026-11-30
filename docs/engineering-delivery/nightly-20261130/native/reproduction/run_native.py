import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time

OUT = Path(os.environ.get('DNBOX_VALIDATION_OUT', str(Path(__file__).resolve().parent))).resolve()
ROOT = Path(os.environ.get('DNBOX_BUILD_OBJECT_SOURCE', str(OUT.parent / 'firmware'))).resolve()
SOURCE = OUT / 'source'
SHARED = Path(os.environ.get('DNBOX_BUILD_INPUTS', '/workspace/scratch/5783b5fcc0f0/build-inputs'))
HEAD = '8c92eaa1ea45924d7f121b9de7d7db2be8247b0f'
TREE = '45e6321b7e99c43173737cabb97be6b2b861be08'
LOCAL_HEAD = '1607559766002e9f31d66377dd858c5f75dbc563'

def git(path, *args):
    return subprocess.check_output(['git', '-C', str(path), *args], text=True).strip()

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def identity(path, expected_head=HEAD):
    value = {'commit': git(path, 'rev-parse', 'HEAD'), 'tree': git(path, 'rev-parse', 'HEAD^{tree}'),
             'status': git(path, 'status', '--porcelain', '--untracked-files=normal')}
    if value != {'commit': expected_head, 'tree': TREE, 'status': ''}:
        raise ValueError('Source not exact and clean: ' + json.dumps(value))
    return value

workspace_before = {'commit': git(ROOT, 'rev-parse', 'HEAD'),
                    'tree': git(ROOT, 'rev-parse', 'HEAD^{tree}'),
                    'role': 'Object source only; working files and untracked evidence are not copied'}
assert git(ROOT, 'rev-parse', HEAD + '^{tree}') == TREE
if not SOURCE.exists():
    subprocess.run(['git', 'clone', '--shared', '--no-checkout', str(ROOT), str(SOURCE)], check=True)
    alternatives = SOURCE / '.git/objects/info/alternates'
    stores = alternatives.read_text().splitlines()
    for workspace in ('5783b5fcc0f0', '4934f41a82f5', 'c97819977719', '617ee0d9cd97'):
        local_repo = Path('/workspace/scratch') / workspace / 'firmware'
        if not local_repo.is_dir():
            continue
        objects = Path(git(local_repo, 'rev-parse', '--git-path', 'objects'))
        if not objects.is_absolute():
            objects = local_repo / objects
        if str(objects.resolve()) not in stores:
            stores.append(str(objects.resolve()))
    alternatives.write_text('\n'.join(stores) + '\n')
    sparse_source = subprocess.run(['git', '-C', str(ROOT), 'sparse-checkout', 'list'],
                                   text=True, capture_output=True)
    source_paths = sparse_source.stdout.splitlines() if sparse_source.returncode == 0 else [
        '.github', 'assets', 'docs', 'firmware', 'host', 'reference', 'scripts', 'tests', 'tools', 'web']
    sparse = sorted(set(source_paths) |
                    {'ble', 'LICENSES', 'releases', 'experiments/original_synth', 'experiments/wobble'})
    subprocess.run(['git', '-C', str(SOURCE), 'sparse-checkout', 'set', '--cone', *sparse], check=True)
    subprocess.run(['git', '-C', str(SOURCE), 'checkout', '--detach', HEAD], check=True)
source_before = identity(SOURCE)
(OUT/'logs').mkdir(exist_ok=True)
(OUT/'inputs').mkdir(exist_ok=True)
inputs={}
for name in ['nightly-direct-flags.txt', 'nightly-payloads/s1-906.pack',
             'nightly-payloads/slot1.img', 'nightly-payloads/slot2.img',
             'nightly-payloads/published-controller.bin',
             'nightly-payloads/elite-published-ota.bin', 'nightly-payloads/pro-published-ota.bin']:
    origin=SHARED/name
    target=OUT/'inputs'/Path(name).name
    shutil.copy2(origin, target)
    inputs[name]={'bytes':target.stat().st_size,'sha256':sha(target),'source':str(origin),'copy':str(target)}

spec=importlib.util.spec_from_file_location('native_probe',SOURCE/'tools/native_nightly_build_probe.py')
probe=importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
verified_inputs=probe.verify_inputs(SHARED/'jieli-linux-toolchains-20260730.1',SHARED/'fw-AC79_AIoT_SDK-AC79NN_SDK_V1.2.14_2026-10-13')
wrapper=OUT/'native_link_map.py'
wrapper.write_text('''import json\nfrom pathlib import Path\nimport runpy\nimport subprocess\nimport sys\nmap_path=Path(sys.argv[1]).resolve()\nbuild_script=sys.argv[2]\nsys.argv=sys.argv[2:]\nrun=subprocess.run\ndef mapped_run(command,*args,**kwargs):\n    if isinstance(command,list) and str(command[0]).endswith('/pi32v2/bin/ld') and '-o' in command and str(command[command.index('-o')+1]).endswith('/x0x.elf'):\n        command=[*command,'-Map',str(map_path)]\n        map_path.with_suffix('.argv.json').write_text(json.dumps(command,indent=2)+'\\n')\n    return run(command,*args,**kwargs)\nsubprocess.run=mapped_run\nrunpy.run_path(build_script,run_name='__main__')\n''')
env=dict(os.environ)
for name in list(env):
    if name.startswith(('X0X_', 'DNBOX_', 'JIELI_')) or name in ('BOARD','MODEL','AC79_SDK','SDK_LOCAL'):
        env.pop(name)
env.update(JIELI_TOOLCHAIN=str(SHARED/'jieli-linux-toolchains-20260730.1'),
           AC79_SDK=str(SHARED/'fw-AC79_AIoT_SDK-AC79NN_SDK_V1.2.14_2026-10-13'),
           JIELI_DOCKER='0',X0X_S1C='1',X0X_SYNTHONE_PATCH='1',X0X_DEV_PADCAL='0',
           X0X_FITTAB_IN_APP='1',X0X_FITTAB_RODATA='1',X0X_JOBS='4',
           DNBOX_LOCAL_S1_906_PACK=str(OUT/'inputs/s1-906.pack'),
           DNBOX_LOCAL_FIVE_BREAKS=str(OUT/'inputs'),
           X0X_GEN_CACHE=str(OUT/'generated-cache'),PYTHONDONTWRITEBYTECODE='1')
manifest={'source':source_before,'source_checkout':str(SOURCE),'version':'0.0.31',
          'local_source_equivalence':workspace_before,
          'sparse_materialization':git(SOURCE,'sparse-checkout','list').splitlines(),
          'scope':'Agent-run native and package checks; no device validation',
          'inputs':inputs,'verified_toolchain_sdk':verified_inputs,
          'environment':{k:v for k,v in env.items() if k.startswith(('X0X_','DNBOX_','JIELI_')) or k in ('AC79_SDK','PYTHONDONTWRITEBYTECODE')},
          'host':{'platform':platform.platform(),'python':sys.version},'models':{}}
dsp='docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp'
manifest['build_sources']={name:sha(SOURCE/name) for name in ['tools/build.py','tools/fm1pkg_make.py',
    'firmware/app.ld',dsp+'/build-diagnostic.py',dsp+'/realtime-playback/direct-settings.json',
    dsp+'/../fixture/cold-units.txt']}
for model in ('elite','pro'):
    command=[sys.executable,'-B',str(wrapper),str(OUT/f'native-{model}.map'),
             dsp+'/build-diagnostic.py',model,'--profile','nightly-direct-'+model,
             '--flags',str(OUT/'inputs/nightly-direct-flags.txt'),
             '--settings',dsp+'/realtime-playback/direct-settings.json','--nightly-version','0.0.31']
    log=OUT/'logs'/f'native-{model}.log'
    started=time.monotonic()
    with log.open('w') as stream:
        result=subprocess.run(command,cwd=SOURCE,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=300)
    body=log.read_text()
    row={'command':command,'exit':result.returncode,'seconds':round(time.monotonic()-started,3),
         'log':str(log),'log_sha256':sha(log),'summary':[line for line in body.splitlines()
            if any(marker in line for marker in ('XIP free:','pool ','RAM .data','XDATA:','FITTAB:','package ','loader:','error:','ERROR','overflow'))]}
    prefix=SOURCE/'build'/('nightly-direct-'+model)
    modeldir=prefix/('smk37-elite' if model=='elite' else 'smk37')
    paths={'app':modeldir/'x0x.bin','elf':modeldir/'x0x.elf','ota':modeldir/'loader/ota.bin',
           'loader':modeldir/'loader/loader.bin','loader_elf':modeldir/'loader/loader.elf',
           'xdata':modeldir/'xdata.img','font_header':modeldir/'gen/felucca_font.h',
           'unbundled_package':prefix/('x0x-smk37-elite.fwsc' if model=='elite' else 'x0x-smk37.fwsc')}
    row['artifacts']={kind:{'path':str(path),'bytes':path.stat().st_size,'sha256':sha(path)} for kind,path in paths.items() if path.is_file()}
    manifest['models'][model]=row
    (OUT/'native-build.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'model':model,'exit':row['exit'],'seconds':row['seconds'],'summary':row['summary']}),flush=True)
manifest['local_workspace_after']={'commit': git(ROOT, 'rev-parse', 'HEAD'),
                                   'tree': git(ROOT, 'rev-parse', 'HEAD^{tree}'),
                                   'role': 'Object source only; concurrent parent evidence changes are outside build inputs'}
manifest['source_after']=identity(SOURCE)
manifest['isolated_after']=identity(SOURCE)
(OUT/'native-build.json').write_text(json.dumps(manifest,indent=2)+'\n')
if any(row['exit'] for row in manifest['models'].values()):
    raise SystemExit(1)
