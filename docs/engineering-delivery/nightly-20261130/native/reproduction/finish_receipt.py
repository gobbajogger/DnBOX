import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

OUT=Path(os.environ.get('DNBOX_VALIDATION_OUT', str(Path(__file__).resolve().parent))).resolve()
SOURCE=OUT/'source'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
native=json.loads((OUT/'native-build.json').read_text())
packages=json.loads((OUT/'package-manifest.json').read_text())
checks=json.loads((OUT/'package-checks.json').read_text())
emu=json.loads((OUT/'emulator-results.json').read_text())
loaders=json.loads((OUT/'preserved-loader-equality.json').read_text())
assert all(v['exit']==0 for v in native['models'].values())
assert checks['result']=='PASS' and all(row['exit']==0 for row in checks['checks'])
assert all(v['status']=='PASS' for v in emu.values())
assert all(v['identical'] for v in loaders.values())
status=subprocess.check_output(['git','-C',str(SOURCE),'status','--porcelain'],text=True).strip()
head=subprocess.check_output(['git','-C',str(SOURCE),'rev-parse','HEAD'],text=True).strip()
tree=subprocess.check_output(['git','-C',str(SOURCE),'rev-parse','HEAD^{tree}'],text=True).strip()
assert not status and head==native['source']['commit'] and tree==native['source']['tree']
for model,row in packages.items():
 assert sha(row['package'])==row['candidate']['sha256']
 assert sha(OUT/'emulator'/f'{model}-stage/bench.fwsc')==row['candidate']['sha256']
 assert sha(OUT/'emulator'/f'{model}-play24/dma.jsonl')==emu[model]['artifact_sha256']['dma.jsonl']
results={}
for model,row in native['models'].items():
 log=Path(row['log']).read_text()
 ram=re.search(r'RAM \.data\+\.bss (\d+) B of (\d+)',log)
 xip=int(re.search(r'XIP free: (\d+) B',log)[1])
 margin=int(re.search(r'pool margin: (\d+) B',log)[1])
 assert xip>=0 and int(ram[1])<=int(ram[2]) and margin>=512
 results[model]={
   'package':packages[model]['package'],'package_sha256':packages[model]['candidate']['sha256'],
   'package_size':packages[model]['candidate']['size'],'package_crc32':f"{__import__('zlib').crc32(Path(packages[model]['package']).read_bytes()):08x}",
   'app_bytes':row['artifacts']['app']['bytes'],'xip_free_bytes':xip,
   'data_bss_bytes':int(ram[1]),'data_bss_capacity':int(ram[2]),'ordinary_ram_free_bytes':int(ram[2])-int(ram[1]),
   'pool_reserve_bytes':8192,'pool_margin_bytes':margin,'tail_bytes':packages[model]['app_tail_size'],'tail_free_bytes':1312-packages[model]['app_tail_size'],
   'font_xdata_length':8062,'font_xdata_identity':'94000519','xdata_spare_bytes':114,'embedded_fittab_spare_bytes':47,
   'preserved_published_loader':loaders[model],'emulator':emu[model]}
summary={'schema':1,'result':'PASS','scope':'Finite agent-run native build, package and two loaded strict-emulator checks',
 'source_commit':head,'source_tree':tree,'source_clean_after':True,'firmware_version':'0.0.31',
 'hardware_tested':False,'full_product_gate':'Not claimed; parent owns scoped firmware/UI host checks',
 'models':results,'completed_package_commands':len(checks['checks']),'package_commands_failed':[],
 'evidence':{p.name:{'path':str(p),'sha256':sha(p)} for p in [OUT/'native-build.json',OUT/'package-manifest.json',OUT/'package-checks.json',OUT/'emulator-results.json',OUT/'preserved-loader-equality.json',OUT/'preserved-loader-build.json',OUT/'smc-native-layout.json']},
 'important_checks':{
   'font_recovery':'Both models: erased/corrupt/older font state repaired byte-exactly; reinstall erases zero sectors; safe cleanup profile enabled',
   'split_loader':'Both models: 21 interrupted sectors and two final-handshake resumes; samples and protected regions unchanged; invalid inputs refused; safe cleanup profile enabled',
   'shadow_admission':'45 cases per model; stock portable loader admission fixture uses its generic cleanup profile',
   'native_preserved_loader':'Both retained published OTA binaries rebuilt byte-identically from exact source with DNBOX_SAFE_MODE_RECOVERY=1',
   'app_tail':'Exact newly built 1266-byte editor/font catalog tail included; display-only composer was not reused',
   'fittab':'Actual final embedded tables checked on both packages; all non-app bytes preserved',
   'native_idle_calls':'Both ELFs: all direct calls/gotos in three idle functions checked; two absolute history helper calls verified; other register calls reported',
 },
 'resolved_setup_failures':[],
 'source_delivery':native.get('local_source_equivalence'),
 'smc_native_layout':json.loads((OUT/'smc-native-layout.json').read_text()),
 'limits':['No hardware writes or physical keyboard boot test','No claim that previous physical font failure root cause is established','No DEV CHECKED record fabricated','No website or repository publication performed by this worker']}
(OUT/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
packet=OUT/'evidence'
packet.mkdir(exist_ok=True)
for p in [OUT/'result.json',OUT/'native-build.json',OUT/'package-manifest.json',OUT/'package-checks.json',OUT/'emulator-results.json',OUT/'preserved-loader-equality.json',OUT/'preserved-loader-build.json',OUT/'idle-native-elite.json',OUT/'idle-native-pro.json',OUT/'smc-native-layout.json']:
 shutil.copy2(p,packet/p.name)
for model in ('elite','pro'):
 with (OUT/f'native-{model}.map').open('rb') as source, gzip.open(packet/f'native-{model}.map.gz','wb') as target:
  shutil.copyfileobj(source,target)
 for name in [f'native-{model}.log',f'font-replay-{model}.log',f'split-loader-{model}.log',f'shadow-admission-{model}.log',f'ota-stage1-{model}.log',f'package-inspect-{model}.log',f'idle-native-audit-{model}.log']:
  shutil.copy2(OUT/'logs'/name,packet/name)
 for name in ['invocation.json','result.json']:
  shutil.copy2(OUT/'emulator'/f'{model}-play24'/name,packet/f'emulator-{model}-{name}')
 print(model,results[model]['package_sha256'],results[model]['package_crc32'])
print('PASS',head,'commands',len(checks['checks']))

recipe=packet/'reproduction'
recipe.mkdir(exist_ok=True)
script_root=Path(__file__).resolve().parent
for name in ['run_native.py','compose_candidate.py','run_emulator.py','validate_packages.py','finish_receipt.py','check_smc_layout.py','font_replay_template.c','README-reproduction.md']:
 shutil.copy2(script_root/name,recipe/name)
recipe_hashes={p.name:sha(p) for p in recipe.iterdir() if p.is_file()}
(packet/'reproduction-sha256.json').write_text(json.dumps(recipe_hashes,indent=2)+'\n')
package_logs=packet/'package-logs'
package_logs.mkdir(exist_ok=True)
for item in checks['checks']:
 source_log=Path(item['log'])
 shutil.copy2(source_log,package_logs/source_log.name)
for model in ('elite','pro'):
 shutil.copy2(OUT/'emulator'/f'{model}-play24/run.log',packet/f'emulator-{model}-run.log')
evidence_manifest={str(p.relative_to(packet)):{'bytes':p.stat().st_size,'sha256':sha(p)}
                   for p in sorted(packet.rglob('*')) if p.is_file() and p.name!='evidence-sha256.json'}
(packet/'evidence-sha256.json').write_text(json.dumps(evidence_manifest,indent=2)+'\n')
