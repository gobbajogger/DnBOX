"""Finite native/package gate, with receipts for every completed subprocess."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

OUT=Path(os.environ.get('DNBOX_VALIDATION_OUT', str(Path(__file__).resolve().parent))).resolve()
SOURCE=OUT/'source'
SHARED=Path(os.environ.get('DNBOX_BUILD_INPUTS', '/workspace/scratch/5783b5fcc0f0/build-inputs'))
TC=SHARED/'jieli-linux-toolchains-20260730.1'
ARCHIVE=Path(os.environ.get('DNBOX_PACKAGE_ARCHIVE', '/workspace/scratch/617ee0d9cd97/nightly/artifacts/nightly-dev'))
PIN26={'elite':('95b3195f4767ef5df33b365197b01203873e5eec3d7fa497c73e5e509484a4a6','DnBOX-0.0.26-SMK37-Elite-94197fc8-hwtest.fwsc'),
       'pro':('ce67d560eebd03cb8b9087f7723b1e0b71fb7cca256184cdfdd55a8c27c708b8','DnBOX-0.0.26-SMK37-Pro-94197fc8-hwtest.fwsc')}
PIN28={'elite':('baaec3c668422a998e6659eda09e3229fe3732f5b790a0b4b6a6ad51223c4346','DnBOX-0.0.28.1-SMK37-Elite-recovery.fwsc'),
       'pro':('9a3f30074765849e74ff928c0ca5b83ec5ade02ef1420837c199ae5d1886be10','DnBOX-0.0.28.1-SMK37-Pro-recovery.fwsc')}

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
logs=OUT/'logs'
checks=[]
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',JIELI_TOOLCHAIN=str(TC),
         AC79_SDK=str(SHARED/'fw-AC79_AIoT_SDK-AC79NN_SDK_V1.2.14_2026-10-13'))
for key in list(env):
    if key.startswith(('X0X_','DNBOX_')): env.pop(key)

def run(name,argv,extra=None,timeout=180):
    argv=[str(x) for x in argv]
    log=logs/(name+'.log')
    start=time.monotonic()
    with log.open('w') as stream:
        try:
            rc=subprocess.run(argv,cwd=SOURCE,env=dict(env,**(extra or {})),stdout=stream,stderr=subprocess.STDOUT,timeout=timeout).returncode
        except subprocess.TimeoutExpired: rc=124
    row={'name':name,'argv':argv,'environment':extra or {},'exit':rc,'seconds':round(time.monotonic()-start,3),'log':str(log),'sha256':sha(log)}
    checks.append(row)
    (OUT/'package-checks.json').write_text(json.dumps({'checks':checks,'result':'PASS' if all(x['exit']==0 for x in checks) else 'FAIL'},indent=2)+'\n')
    print(name,rc,flush=True)
    return rc

packages=[OUT/'packages'/f'DnBOX-0.0.31-SMK37-{m.title()}.fwsc' for m in ('elite','pro')]
for model in ('elite','pro'):
    for label,pins in [('0.0.26',PIN26),('0.0.28.1',PIN28)]:
        want,name=pins[model]
        old=ARCHIVE/want/name
        assert sha(old)==want
        shutil.copy2(old,OUT/'inputs'/f'old-{label}-{model}.fwsc')

run('original-inputs',[sys.executable,'-B','tools/check_original_inputs.py'])
run('locked-settings',[sys.executable,'-B','tools/check_locked_settings.py'])
run('flash-map',[sys.executable,'-B','tools/gate_flashmap.py','firmware/hal/fm1_flash_map.h','firmware/src/storage.c'])
run('s1-split-packages',[sys.executable,'-B','tests/host/s1_split_package_test.py',*packages])
run('actual-embedded-fittab',[sys.executable,'-B','tests/host/fittab_in_app_package_test.py',*packages])
run('nightly-package-regressions',[sys.executable,'-B','tests/nightly_package_test.py'])
run('fittab-package-regressions',[sys.executable,'-B','tests/host/fittab_package_test.py','-v'])
(OUT/'font-gen').mkdir(exist_ok=True)
assert run('fresh-font-generation',[sys.executable,'-B','tools/gen_font.py',OUT/'font-gen/felucca_font.h'])==0
for model in ('elite','pro'):
    sub='smk37-elite' if model=='elite' else 'smk37'
    actual=SOURCE/'build'/f'nightly-direct-{model}'/sub
    target=SOURCE/'build'/sub
    target.mkdir(exist_ok=True)
    (target/'gen').mkdir(exist_ok=True)
    for rel in ['xdata.img','gen/felucca_font.h']:
        (target/rel).symlink_to(actual/rel)
run('xdata-package-regressions',[sys.executable,'-B','tests/host/xdata_package_test.py','-v'])
run('font-pack-regressions',[sys.executable,'-B','tests/font_pack_test.py'])
run('font-cap-metrics',[sys.executable,'-B','tests/font_cap_metrics_test.py'])

(OUT/'host').mkdir(exist_ok=True)
run('compile-xdata-region',['cc','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-type-limits','-DBOARD_SMK37=1','-Ifirmware/hal','tests/host/xdata_region_test.c','-o',OUT/'host/xdata-region'])
run('xdata-region',[OUT/'host/xdata-region'])
run('compile-xdata-fallback',['cc','-std=c99','-O2','-Wall','-Wextra','-Werror','-Wno-unused-function','-I'+str(OUT/'font-gen'),'tests/host/xdata_font_fallback_test.c','-o',OUT/'host/xdata-fallback'])
run('xdata-fallback',[OUT/'host/xdata-fallback'])
run('compile-split-loader',['cc','-std=c11','-O2','-DBOARD_SMK37=1','-DDNBOX_INSTALL_S1_906=1','-DDNBOX_SAFE_MODE_RECOVERY=1','tests/ldr_test.c','-o',OUT/'host/split-loader'])
run('compile-shadow-admission',['cc','-std=c11','-O2','-DBOARD_SMK37=1','-DDNBOX_INSTALL_S1_906=1','tests/ldr_shadow_admission_test.c','-o',OUT/'host/shadow-admission'])
source_audit=Path(__file__).resolve().with_name('font_replay_template.c')
font_c=source_audit.read_text().replace('"../../../tests/ldr_test.c"',json.dumps(str(SOURCE/'tests/ldr_test.c'))).replace('"../../../firmware/src/app/xdata.h"',json.dumps(str(SOURCE/'firmware/src/app/xdata.h')))
(OUT/'font-replay.c').write_text(font_c)
run('compile-font-replay',['cc','-std=c11','-O2','-DBOARD_SMK37=1','-DDNBOX_INSTALL_S1_906=1','-DDNBOX_SAFE_MODE_RECOVERY=1','-I'+str(OUT/'font-gen'),OUT/'font-replay.c','-o',OUT/'host/font-replay'])
for model,package in zip(('elite','pro'),packages):
    run('package-inspect-'+model,[sys.executable,'-B','tools/package_nightly.py',package,'--check','--model',model,
        '--controller-sha256','a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984','--controller-size','61552','--firmware-version','0.0.31'])
    run('smk-package-'+model,[sys.executable,'-B','tests/smk_pkg_test.py',package,'SMK-37 '+model.title()+'_900'])
    run('compile-ota-'+model,['cc','-std=c11','-O2','-DBOARD_SMK37=1','-DT_MODEL='+('1' if model=='elite' else '0'),'tests/ota_test.c','-o',OUT/'host'/('ota-'+model)])
    run('ota-stage1-'+model,[OUT/'host'/('ota-'+model),package])
    run('split-loader-'+model,[OUT/'host/split-loader',OUT/'inputs'/f'old-0.0.26-{model}.fwsc',package,OUT/'inputs/slot1.img',OUT/'inputs/slot2.img'])
    run('shadow-admission-'+model,[OUT/'host/shadow-admission',OUT/'inputs'/f'published-{model}.fwsc',package])
    run('font-replay-'+model,[OUT/'host/font-replay',OUT/'inputs'/f'old-0.0.28.1-{model}.fwsc',package])
    elf=SOURCE/'build'/f'nightly-direct-{model}'/('smk37-elite' if model=='elite' else 'smk37')/'x0x.elf'
    run('idle-native-audit-'+model,[sys.executable,'-B','tests/host/s1c_idle_native_audit.py',elf,'--toolchain',TC,'--json',OUT/f'idle-native-{model}.json'])

run('rebuild-preserved-loaders',[sys.executable,'-B','docs/installer/safe-mode-recovery-f6/build-loaders.py',
    '--toolchain',TC,'--bank',OUT/'inputs/s1-906.pack','--record',OUT/'preserved-loader-build.json'])
loader_checks={}
for model in ('elite','pro'):
    built=SOURCE/'build/safe-mode-recovery-loader'/model/'ota.bin'
    pinned=OUT/'inputs'/f'{model}-published-ota.bin'
    loader_checks[model]={'built':str(built),'built_sha256':sha(built),'published_sha256':sha(pinned),'identical':built.read_bytes()==pinned.read_bytes()}
(OUT/'preserved-loader-equality.json').write_text(json.dumps(loader_checks,indent=2)+'\n')
print('preserved_loader_equality',json.dumps(loader_checks),flush=True)
if not all(x['exit']==0 for x in checks) or not all(x['identical'] for x in loader_checks.values()): raise SystemExit(1)
