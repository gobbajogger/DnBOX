"""Prepare or execute a deterministic semantic probe of two frozen linked PI32 ELFs."""
from parameters import verify
import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNTIME = ROOT / 'recovery-runtime'
EMU = RUNTIME / 'public-build/release/fm1-emu'
BASE = RUNTIME / 'phase-floor-native/recovery-phase-floor-elite'
BASE_COMMIT='271f496044bbb7162da0dc0b20111c51a4375a7c'
SOURCES=('36eeca125f42aab3405372ee1fd3607c0524bda64da9f2e92dd202a6a01068c1','0508df3ea54cb2cea59f210a181a570d091006d2a051be93dd654b3c4b4fc4b1')
IDENTITIES=json.loads((HERE.parent/'identities.json').read_text())['files']
XIP = 0x02000000
ENTRY = 0x020c0000
OPT = 0x020f0000
ROWS = [(c,worker,shape,alias) for c in (0,1,2) for worker,shape,alias in
        ((1,0,0),(2,0,2),(1,4,0))]+[(1,m,0,1) for m in (0,3,4)]+[(1,1,1,0),(1,1,2,1)]
HOOKS = {'run':'plat_cpu2_run', 'wait':'plat_cpu2_wait', 'busy':'plat_cpu2_busy'}
SYMBOLS = ('_rt_start _rt_load _rt_end _data_start _data_end _data_load '
           '_s1_hot_start _s1_hot_load _s1_hot_load_end _delay_lease_load_end '
           's1_hot_delta fm1_delay_code_delta s1c_smid s1_part_note s1_part_init '
           '_delay_ring_start _delay_ring_end _delay_lease_exec_end fm1_delay_lease_end '
           'silent_advance silent_eligible s1_part_render s1_part_bind s1c_set s1c_split_enable s1c_render split_upper osc_pair voice_run_generic s1u_phaser_run fm_expf s1c_smap').split()
BASE_ELF='fa5f8481e0b9b09acbcd4a93d49368d9b6ba5efa238d230cbaee820aa44f4150'
DIRECT=[(1,0,mode,0) for mode in range(19,22)]
PUBLIC=[(1,0,mode,0) for mode in range(12,19)]+[(0,0,12,0),(2,0,12,0)]
def digest(data):
    return hashlib.sha256(data).hexdigest()

def inventory(path):
    result = {}
    for line in path.read_text().splitlines():
        fields = line.split()
        if len(fields) in (3,4):
            result[fields[-1]] = (int(fields[0],16), int(fields[1],16) if len(fields)==4 else 0)
    return result

def load_segments(data):
    assert data[:6] == b'\x7fELF\x01\x01'
    phoff = struct.unpack_from('<I',data,28)[0]
    stride,count = struct.unpack_from('<HH',data,42)
    for i in range(count):
        kind,off,_,addr,size,_,_,_ = struct.unpack_from('<8I',data,phoff+i*stride)
        if kind == 1 and size and addr >= XIP:
            yield addr, data[off:off+size]

def prepare(index,directory,execute,archive,pin):
    receipt = json.loads((archive/'receipt.json').read_text())
    elf = Path(receipt['artifacts']['elf']['path'])
    raw = elf.read_bytes()
    assert digest(raw) == receipt['artifacts']['elf']['sha256'] == pin
    sym = inventory(archive/'symbols.txt')
    for name in SYMBOLS+list(HOOKS.values()):
        assert name in sym,name
    cmds=[json.loads(s) for s in (archive/'native.commands.jsonl').read_text().splitlines()]
    original, = [j for j in cmds if 'firmware/src/dsp/s1c/s1c.c' in j['command']]
    cc=Path(original['command'][0])
    root=Path(original['cwd'])
    rev=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    subprocess.run(['git','merge-base','--is-ancestor',BASE_COMMIT,rev],cwd=root,check=True)
    changes=subprocess.check_output(['git','diff','--name-only',BASE_COMMIT,'--','firmware'],cwd=root,text=True).splitlines()
    fn='firmware/src/dsp/s1c/s1c.c'
    files=['firmware/src/dsp/s1c/'+n for n in ('s1c.c','s1u.c','s1u.h')]
    tag='candidate' if index else 'reference'
    assert changes==(files if index else [])
    for name in files: assert digest((root/name).read_bytes())==IDENTITIES[Path(name).name][tag]
    if index:
        assert 's1u_phaser_run_cached' in sym
        assert sym['_s1_hot_load'][0]<=sym['s1u_phaser_run_cached'][0]<sym['_s1_hot_load_end'][0]
    assert sym['_s1_hot_load'][0]<=sym['s1u_phaser_run'][0]<sym['_s1_hot_load_end'][0]
    assert receipt['status']=='PASS' and receipt['source_before']['commit']==rev
    assert sym['_s1_hot_load'][0]<=sym['voice_run_generic'][0]<sym['_s1_hot_load_end'][0]
    assert digest((archive/'flags.txt').read_bytes())=='033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc'
    targetfile = RUNTIME/'baseline-benchmark/stage-elite-p660-owner-b-cold/inputs.json'
    words = json.loads(targetfile.read_text())['authored_parameter_words']
    assert len(words)==150 and all(isinstance(x,int) and 0<=x<2**32 for x in words)
    segment_list=list(load_segments(raw))
    named=verify((root/fn).read_text(),(root/fn).with_suffix('.h').read_text(),(HERE/'fixture.c').read_text(),segment_list,sym)
    header = ''.join(f'#define A_{n} 0x{sym[n][0]:08x}u\n' for n in SYMBOLS)
    if index:header+=f'#define A_s1u_phaser_run_cached 0x{sym["s1u_phaser_run_cached"][0]:08x}u\n'
    header+='enum {'+','.join('PARAM_'+n+'='+str(v['id']) for n,v in named.items())+'};\n'
    header += 'static const unsigned targets[150]={'+','.join(hex(x)+'u' for x in words)+'};\n'
    command = list(original['command'])
    command.remove('-flto')
    command[command.index('firmware/src/dsp/s1c/s1c.c')]=str(HERE/'fixture.c')
    command[command.index('-o')+1]=str(directory/'fixture.o')
    command.extend(('-Ifirmware/src','-I'+str(directory),f'-DCANDIDATE_CACHE={index}'))
    segment_list=list(load_segments(raw))
    assert max(a+len(b) for a,b in segment_list)<ENTRY
    record={'parameter_map':named,'s1c_source':SOURCES[index],'s1u_source':IDENTITIES['s1u.c'][tag],'s1u_header':IDENTITIES['s1u.h'][tag],'build_receipt':digest((archive/'receipt.json').read_bytes()),'source_commit':rev,'elf':str(elf),'sha256':digest(raw),'flags':digest((archive/'flags.txt').read_bytes()),
            'witness':digest(targetfile.read_bytes()),'targets_sha256':digest(struct.pack('<150I',*words)),
            'original_compile':original,'fixture_compile':command,'header_sha256':digest(header.encode()),
            'hooks':{n:sym[n] for n in HOOKS.values()},'addresses':{n:sym[n][0] for n in SYMBOLS}}
    if not execute:
        return record,None,sym
    directory.mkdir(parents=True)
    (directory/'addresses.h').write_text(header)
    def run(args):
        subprocess.run(args,cwd=original['cwd'],check=True)
    phase='s1u_phaser_run_cached' if index else 's1u_phaser_run'
    address,size=sym[phase]
    args=[str(cc.parent/'objdump'),'-d','--mcpu=r3',f'--start-address={address}',f'--stop-address={address+size}',str(elf)]
    dis=subprocess.check_output(args)
    assert re.search(rb'(?m)^'+phase.encode()+rb':$',dis) and b'<fm_expf :' in dis
    (directory/'phase-r3.dis').write_bytes(dis)
    record['r3']={'args':args,'sha256':digest(dis),'phase':phase,'symbol_address':address,'symbol_bytes':size}
    run(command)
    run([cc,'-target','pi32v2','-c',HERE/'start.S','-o',directory/'start.o'])
    overlay=directory/'probe.elf'
    run([cc.parent/'ld','-T',HERE/'app.ld',directory/'start.o',directory/'fixture.o','-o',overlay])
    img=bytearray(OPT-XIP+16)
    for a,b in segment_list:img[a-XIP:a-XIP+len(b)]=b
    for section in ['.micro','.marker']+['.hook.'+k for k in HOOKS]:
        out=directory/(section[1:]+'.bin')
        run([cc.parent/'objcopy','-O','binary','-j',section,overlay,out])
        b=out.read_bytes()
        if section=='.micro':
            assert 0<len(b)<OPT-ENTRY
            a=ENTRY
        elif section=='.marker':
            assert 0<len(b)<=8
            a=0x020e0000
        else:
            a,capacity=sym[HOOKS[section.split('.')[-1]]]
            assert 2<=len(b)<=capacity
        img[a-XIP:a-XIP+len(b)] = b
    record['overlay_sha256']=digest(overlay.read_bytes())
    return record,img,sym

def sample(image,sym,directory,row):
    copy,worker,shape,alias=row
    struct.pack_into('<4I',image,OPT-XIP,*row)
    path=directory/'probe.bin'
    path.write_bytes(image)
    def resolved(name):
        pc=sym[name][0]
        if copy and sym['_s1_hot_load'][0]<=pc<sym['_s1_hot_load_end' if copy==1 else '_delay_lease_load_end'][0]:
            pc+=sym['_s1_hot_start'][0]-sym['_s1_hot_load'][0]
        return pc
    names=('s1c_render','silent_eligible','silent_advance','split_upper')
    phase='s1u_phaser_run_cached' if directory.name=='cache' else 's1u_phaser_run'
    if shape in (0,1,2):names+=(phase,'fm_expf')
    if shape>=12:names=('s1c_render','s1u_phaser_run',phase,'fm_expf')
    locations={name:resolved(name) for name in names}
    env={k:v for k,v in os.environ.items() if not k.startswith('FM1_')}
    env['FM1_BREAK_MAX']='16000'
    env['FM1_BREAK_PCS']=','.join(hex(pc) for pc in locations.values())
    env['LD_LIBRARY_PATH']=str(RUNTIME/'native-sysroot/usr/lib/x86_64-linux-gnu')
    args=[EMU,'--bin',path,'--entry',hex(ENTRY),'--steps',('36000000' if shape==15 else '6000000'),'--ram','1048576',
          '--quiet','--break-pc','0x020e0000','--dump','0x01c80000','12000']
    proc=subprocess.run(args,env=env,capture_output=True,text=True)
    raw=bytearray()
    for l in proc.stdout.splitlines():
        found=re.fullmatch(r'  0x[0-9a-f]{8}: ((?:[0-9a-f]{8} ?)+)',l)
        if found:
            for word in found[1].split():raw.extend(struct.pack('<I',int(word,16)))
    try:
        assert proc.returncode==0 and len(raw)>=16
        done,words,cases,fault=struct.unpack_from('<4I',raw)
        assert (done,cases,fault)==(0x534f4e45,2,0),(hex(done),words,cases,fault)
        assert 16<words*4<=len(raw)
        hits=[int(pc,16) for pc in re.findall(r'^break c0 pc=(0x[0-9a-f]+)',proc.stdout,re.M)]
        marks=[i for i,pc in enumerate(hits) if pc==0x020e0000]
        assert len(marks)==2,hits
        regs=[(int(pc,16),int(ret,16)) for pc,ret in
              re.findall(r'^break c0 pc=(0x[0-9a-f]+).*?rets=(0x[0-9a-f]+)',proc.stdout,re.M)]
        assert len(regs)==len(hits)
        extra=[]
        for owner,(start,end) in enumerate(zip(marks,marks[1:]+[len(hits)])):
            trace=hits[start+1:end]
            if shape>=12:
                loc=locations[phase];size=sym[phase][1]
                returns=[ret for pc,ret in regs[start+1:end] if pc==locations['fm_expf'] and loc<=ret<loc+size]
                direct=shape>=19
                expected={12:16,13:16,14:16,15:257,16:16,17:16,18:0,19:32,20:32,21:32}[shape]
                if directory.name=='cache' and shape in (12,20):expected=1 if shape==12 else 2
                assert len(returns)==expected,(row,owner,phase,len(returns),expected)
                n=38 if direct else 257 if shape==15 else 0 if shape==18 else 16
                assert trace.count(loc)==n,(row,owner,phase,trace.count(loc),n)
                if directory.name=='cache':
                    assert trace.count(locations['s1u_phaser_run'])==(38 if shape==19 else 0)
                assert trace.count(locations['s1c_render'])==int(not direct)
                assert len(set(returns))==int(bool(expected))
                extra.append({'phase':phase,'entries':n,'coefficient_exp_calls':len(returns),
                              'return_pcs':[hex(r) for r in sorted(set(returns))]})
            else:
                assert trace.count(locations['s1c_render'])==1 and trace.count(locations['silent_eligible'])==1,(row,hits)
                assert trace.count(locations['silent_advance'])==(shape==4),(row,hits)
                assert trace.count(locations['split_upper'])==(shape==0 and worker in (1,2)),(row,hits)
                if shape in (0,1,2):
                    loc=locations[phase];size=sym[phase][1]
                    returns=[ret for pc,ret in regs[start+1:end] if pc==locations['fm_expf'] and loc<=ret<loc+size]
                    expected=1 if directory.name=='cache' and shape==0 else 16
                    assert trace.count(loc)==16 and len(returns)==expected,(row,owner,len(returns),expected)
                    extra.append({'entries':16,'coefficient_exp_calls':len(returns),'return_pcs':[hex(r) for r in sorted(set(returns))]})
    except Exception:
        (directory/'failure.log').write_text(proc.stderr+'\n'+proc.stdout)
        raise
    return bytes(raw[:4*words]),{'resolved_entries':{n:hex(pc) for n,pc in locations.items()},
                                 'marker_and_entry_pcs':[hex(pc) for pc in hits],
                                 'ring_checks_and_worker_fault_bits':fault,'direct_results':extra}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--execute',type=Path,help='new output directory; compiles overlays and runs short native guests')
    p.add_argument('--candidate-archive',type=Path)
    p.add_argument('--candidate-sha256')
    args=p.parse_args()
    if bool(args.candidate_archive)!=bool(args.candidate_sha256) or (args.execute and not args.candidate_archive):
        p.error('execution requires an audited candidate build and an independent ELF digest')
    builds=[(BASE,BASE_ELF,'base')]
    if args.candidate_archive:builds.append((args.candidate_archive.resolve(),args.candidate_sha256,'cache'))
    out=args.execute.resolve() if args.execute else HERE/'unbuilt'
    if args.execute and out.exists(): p.error('choose a fresh output directory')
    entries=[prepare(i,out/name,bool(args.execute),archive,pin) for i,(archive,pin,name) in enumerate(builds)]
    report={'status':'prepared-only','sources':{p.name:digest(p.read_bytes()) for p in
            (HERE/'fixture.c',HERE/'parameters.py',HERE/'start.S',HERE/'app.ld',Path(__file__))},
            'inputs':[e[0] for e in entries],'emulator':digest(EMU.read_bytes()),'matrix':ROWS,'direct':DIRECT,'extra_public':PUBLIC,'candidate_s1c':SOURCES[1]}
    if not args.execute:
        print(json.dumps(report,indent=2))
        return
    report['results']=[]
    for row in ROWS+DIRECT+PUBLIC:
        pairs=[sample(image,sym,out/model,row) for (_,image,sym),model in zip(entries,('base','cache'))]
        records, traces=zip(*pairs)
        if records[0]!=records[1]:
            for model,data in zip(('base','cache'),records):(out/(model+'-mismatch.bin')).write_bytes(data)
            raise ValueError(('PCM/state mismatch',row,next((i for i,(a,b) in enumerate(zip(*records)) if a!=b),None)))
        report['results'].append({'row':row,'bytes':len(records[0]),'sha256':digest(records[0]),'entry_traces':traces})
    report['status']='PASS'
    (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
