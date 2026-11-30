"""Compose exact merged app/code tail with published immutable non-app regions."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

if not __debug__:
    raise RuntimeError('Verification requires assertions; omit -O')
OUT=Path(os.environ.get('DNBOX_VALIDATION_OUT', str(Path(__file__).resolve().parent))).resolve()
SOURCE=OUT/'source'
sys.path.insert(0,str(SOURCE/'tools'))
import add_ctl as ctl
import fm1pkg_make as pm
import fm1_install as install
import package_nightly as pn
from fm1_rescue import package_flash_image

HEAD='8c92eaa1ea45924d7f121b9de7d7db2be8247b0f'
PIN={'elite':'e1234af807acd0c8720197359b4c469db00bc07cf1afb1b7210f83c45f93e840',
     'pro':'c4c6d240e0526d6173c972d71263d9f0b2256027ab69a4ea2d994503fc1a120f'}
CONTROLLER='a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984'
PUBLISHED=Path(os.environ.get('DNBOX_PACKAGE_ARCHIVE', '/workspace/scratch/617ee0d9cd97/nightly/artifacts/nightly-dev'))

def digest(raw): return hashlib.sha256(raw).hexdigest()

def sections(logical):
    count=struct.unpack_from('<H',ctl._dec(logical[:64]),8)[0]
    result={}
    for i in range(count):
        e=ctl._dec(logical[64+i*80:64+(i+1)*80])
        off,size=struct.unpack_from('<II',e,8)
        typ=struct.unpack_from('<H',e,0)[0]
        result[typ]={'name':e[64:80].split(b'\0')[0].decode(),'data':bytes(logical[off:off+size]),'offset':off,'crc16':struct.unpack_from('<H',e,4)[0]}
    return result

assert subprocess.check_output(['git','-C',str(SOURCE),'rev-parse','HEAD'],text=True).strip()==HEAD
assert not subprocess.check_output(['git','-C',str(SOURCE),'status','--porcelain'],text=True).strip()
pm.set_board('smk37')
controller=(OUT/'inputs/published-controller.bin').read_bytes()
assert len(controller)==61552 and digest(controller)==CONTROLLER
(OUT/'packages').mkdir(exist_ok=True)
(OUT/'emulator').mkdir(exist_ok=True)
receipts={}
for model in ('elite','pro'):
    label=model.title()
    published_path=PUBLISHED/PIN[model]/f'DnBOX-0.0.31-SMK37-{label}.fwsc'
    published=published_path.read_bytes()
    assert digest(published)==PIN[model]
    shutil.copy2(published_path,OUT/'inputs'/f'published-{model}.fwsc')
    product,old_logical,old_state=pn._package(published,model,'0.0.31')
    old_sections=sections(old_logical)
    assert ctl.controller_of(old_logical)==controller
    prefix=SOURCE/'build'/f'nightly-direct-{model}'
    mdir=prefix/('smk37-elite' if model=='elite' else 'smk37')
    native_path=prefix/('x0x-smk37-elite.fwsc' if model=='elite' else 'x0x-smk37.fwsc')
    native=native_path.read_bytes()
    nproduct,nlogical,nstate=pn._package(native,model,'0.0.31')
    assert nproduct==product
    nsections=sections(nlogical)
    assert nsections.keys()==old_sections.keys()
    for kind in old_sections.keys()-{0,100}:
        assert nsections[kind]['data']==old_sections[kind]['data'],old_sections[kind]['name']
    bundled,bundled_receipt=pn.compose(native,controller,model,CONTROLLER,61552,'0.0.31')
    _,blogical,bstate=pn._package(bundled,model,'0.0.31')
    bsections=sections(blogical)
    split=install.package_split_bank(blogical)
    assert split==(OUT/'inputs/s1-906.pack').read_bytes()
    assert old_sections[100]['data']==(OUT/'inputs'/f'{model}-published-ota.bin').read_bytes()
    final=pm.ufw(bsections[0]['data'],old_sections[100]['data'],product,
        xdata=old_sections[101]['data'],s1_split=split,
        break_images=(old_sections[106]['data'],old_sections[107]['data']))
    checked=pn.inspect(final,model,CONTROLLER,61552,'0.0.31')
    _,logical,state=pn._package(final,model,'0.0.31')
    final_sections=sections(logical)
    assert len(final)==len(published)==857761
    assert final_sections.keys()==old_sections.keys()
    assert state['area']==bstate['area']
    assert package_flash_image(final)==package_flash_image(bundled)
    for kind in old_sections.keys()-{0}:
        assert final_sections[kind]['data']==old_sections[kind]['data'],old_sections[kind]['name']
    assert state['flash'][:0x4000]==old_state['flash'][:0x4000]
    assert state['n']==old_state['n']
    assert state['flash'][0x4000+state['n']:]==old_state['flash'][0x4000+old_state['n']:]
    code0=0x120
    code1=code0+ctl.CODE_MAX
    tail0=code1+ctl.BLE_SIZE
    tail1=code0+ctl.SMK_SLOT
    allowed=((0,4),(32,36),(code0,code1),(tail0,tail1))
    for i,(before,after) in enumerate(zip(old_state['area'],state['area'])):
        if before!=after:
            assert any(lo<=i<hi for lo,hi in allowed),f'unexpected non-app change at {i:#x}'
    app=(mdir/'x0x.bin').read_bytes()
    tail=(mdir/'app-tail.bin').read_bytes()
    assert state['area'][code0:code1]==app.ljust(ctl.CODE_MAX,b'\xff')
    assert state['area'][tail0:tail1]==tail.ljust(tail1-tail0,b'\xff')
    assert HEAD[:8].encode() in app
    assert old_sections[101]['data']==(mdir/'xdata.img').read_bytes()
    target=OUT/'packages'/f'DnBOX-0.0.31-SMK37-{label}.fwsc'
    ctl.write_package(target,final)
    assert target.read_bytes()==final
    receipt={'source_commit':HEAD,'source_tree':'45e6321b7e99c43173737cabb97be6b2b861be08',
       'candidate':checked,'published_sha256':PIN[model],'native_package_sha256':digest(native),
       'package':str(target),'app_sha256':digest(app),'app_size':len(app),'app_region_sha256':digest(bytes(state['area'][code0:code1])),
       'app_tail_sha256':digest(tail),'app_tail_size':len(tail),'app_tail_capacity':tail1-tail0,
       'native_app_and_tail_exact':True,'protected_flash_matches_native_plus_controller':True,
       'preserved_sections':{v['name']:{'sha256':digest(v['data']),'bytes':len(v['data']),'crc16':f"{v['crc16']:04x}"} for k,v in final_sections.items() if k!=0},
       'published_loader_preserved':True,'native_loader_sha256':digest(nsections[100]['data']),
       'controller_preserved':True,'sdk_boot_head_preserved':True,'embedded_fittab_preserved':True,
       'other_nonapp_bytes_preserved':True,'hardware_tested':False,'catalog_updated':False}
    (target.with_suffix('.json')).write_text(json.dumps(receipt,indent=2)+'\n')
    receipts[model]=receipt
    print(json.dumps({'model':model,'sha256':digest(final),'size':len(final),'app_tail_size':len(tail),'output':str(target)}),flush=True)
    stage=OUT/'emulator'/f'{model}-stage'
    stage.mkdir(exist_ok=False)
    old_stage=Path(os.environ.get('DNBOX_EMULATOR_FIXTURE_ROOT', '/workspace/scratch/c97819977719/emu-baseline'))/('stage' if model=='elite' else 'stage-pro')
    seed=(old_stage/'seed.bin').read_bytes()
    protected=package_flash_image(final)
    assert len(seed)==0x100000 and len(protected)==0x9d000
    nor=bytearray(seed)
    nor[:len(protected)]=protected
    nor[0xad000:0xaf000]=final_sections[101]['data']
    (stage/'seed.bin').write_bytes(nor)
    (stage/'bench.fwsc').write_bytes(final)
    (stage/'provenance.json').write_text(json.dumps({'baseline_stage':str(old_stage),
        'baseline_seed_sha256':digest(seed),'final_seed_sha256':digest(nor),
        'package_sha256':digest(final),'protected_flash_sha256':digest(protected),
        'same_project_samples_bank_and_settings_as_playback_fixture':True},indent=2)+'\n')
(OUT/'package-manifest.json').write_text(json.dumps(receipts,indent=2)+'\n')
