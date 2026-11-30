"""Compare actual linked SMC state and native fit against the prior integration build."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

OUT=Path(os.environ.get('DNBOX_VALIDATION_OUT',str(Path(__file__).resolve().parent))).resolve()
BASE=Path(os.environ.get('DNBOX_BASELINE_VALIDATION',str(OUT.parent/'validation'))).resolve()
INPUTS=Path(os.environ.get('DNBOX_BUILD_INPUTS','/workspace/scratch/5783b5fcc0f0/build-inputs'))
NM=INPUTS/'jieli-linux-toolchains-20260730.1/pi32v2/bin/nm'

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def symbols(elf):
    result={}
    for line in subprocess.check_output([str(NM),'-S',str(elf)],text=True).splitlines():
        f=line.split()
        if len(f)==4: result[f[-1]]={'address':int(f[0],16),'size':int(f[1],16)}
        elif len(f)==3: result[f[-1]]={'address':int(f[0],16)}
    return result

native=json.loads((OUT/'native-build.json').read_text())
before=json.loads((BASE/'native-build.json').read_text())
report={'source_commit':native['source']['commit'],'source_tree':native['source']['tree'],
        'comparison_source_commit':before['source']['commit'],'models':{},'result':'PASS'}
for model in ('elite','pro'):
    rows={}
    for label,root,data in [('before',BASE,before),('after',OUT,native)]:
        elf=Path(data['models'][model]['artifacts']['elf']['path'])
        assert sha(elf)==data['models'][model]['artifacts']['elf']['sha256']
        sy=symbols(elf)
        layout=sy['smc_states']
        map_path=root/f'native-{model}.map'
        match=re.search(r'\.bss\.smc_states\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)',map_path.read_text())
        assert match and int(match[1],16)==layout['address'] and int(match[2],16)==layout['size']
        rows[label]={'elf_sha256':sha(elf),'map_sha256':sha(map_path),'smc_states_address':hex(layout['address']),
                     'smc_states_bytes':layout['size'],'data_bss_bytes':sy['_bss_end']['address']-sy['_data_start']['address'],
                     'app_bytes':data['models'][model]['artifacts']['app']['bytes']}
    assert rows['before']['smc_states_bytes']==800 and rows['after']['smc_states_bytes']==588
    rows['smc_states_saved_bytes']=rows['before']['smc_states_bytes']-rows['after']['smc_states_bytes']
    rows['normal_ram_saved_bytes']=rows['before']['data_bss_bytes']-rows['after']['data_bss_bytes']
    rows['app_flash_saved_bytes']=rows['before']['app_bytes']-rows['after']['app_bytes']
    assert rows['normal_ram_saved_bytes']==rows['smc_states_saved_bytes']==212
    assert rows['app_flash_saved_bytes']==400
    report['models'][model]=rows
(OUT/'smc-native-layout.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
