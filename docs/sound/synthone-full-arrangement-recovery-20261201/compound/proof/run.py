"""Prepare or execute a deterministic semantic probe of two frozen linked PI32 ELFs."""
from vectors import directed, ANCHORS
from phaser import cosine_inputs, phaser_frames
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
BASE = RUNTIME / 'shape-native/recovery-shape-elite'
BASE_COMMIT = 'c11779906889bb20de72f7da6df621f162415aa9'
SOURCE_HASH = ('7956bcb8d97b8d323d8728574a3a4db1bda3b3843cbb49a3e7e93073dad57384','038a617be26bfd9ca0d80c764f49c156ffc8769d6c606792ffc8d6a3091d8a76')
PHASER_HASH=('33278c40a568181546e2e7bcf311f58628806c4d2b879f0851403384f2d84aca','8f04a00338f2fe78e2d50f64d9aed16d0e301abf8628a33a2af259738158da2f')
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
           'silent_advance silent_eligible s1_part_render s1_part_bind s1c_set s1c_split_enable s1c_render split_upper osc_pair shape_morph s1u_phaser_run fm_cosf').split()
BASE_ELF = 'f0b7ec9330a76a033c064fe7b0e7bce24bcca7dff44f709082a30e2dadb247b4'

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

def prepare(index, directory, execute, archive, pin):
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
    filename='firmware/src/dsp/s1c/s1c.c'
    phasefile='firmware/src/dsp/s1c/s1u.c'
    assert changes==([filename,phasefile] if index else []) and digest((root/filename).read_bytes())==SOURCE_HASH[index]
    assert digest((root/phasefile).read_bytes())==PHASER_HASH[index]
    if index:
        source=(root/phasefile).read_text()
        eq=re.search(r'static float phaser_stage_cos\(float angle\)\s*\{(.*?)\n\}',source,re.S)
        assert eq and 'if (bits.u - 0x3c800000u <= 0x03000000u)' in eq[1]
        assert 'return fm_sin_pi(angle + 0.5f * FM_PI);' in eq[1] and eq[1].rstrip().endswith('return cosf(angle);')
    stage='phaser_stage_cos' if index else 'fm_cosf'
    assert stage in sym
    sym['probe_stage_cos']=sym[stage]
    assert sym['_s1_hot_load'][0]<=sym[stage][0]<sym['_s1_hot_load_end'][0]
    assert receipt['status']=='PASS' and sym['_s1_hot_load'][0]<=sym['shape_morph'][0]<sym['_s1_hot_load_end'][0]
    assert receipt['source_before']['commit']==rev
    assert digest((archive/'flags.txt').read_bytes())=='033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc'
    targetfile = RUNTIME/'baseline-benchmark/stage-elite-p660-owner-b-cold/inputs.json'
    words = json.loads(targetfile.read_text())['authored_parameter_words']
    assert len(words)==150 and all(isinstance(x,int) and 0<=x<2**32 for x in words)
    header = ''.join(f'#define A_{n} 0x{sym[n][0]:08x}u\n' for n in SYMBOLS+['probe_stage_cos'])
    header += 'static const unsigned targets[150]={'+','.join(hex(x)+'u' for x in words)+'};\n'
    command = list(original['command'])
    command.remove('-flto')
    command[command.index('firmware/src/dsp/s1c/s1c.c')]=str(HERE/'fixture.c')
    command[command.index('-o')+1]=str(directory/'fixture.o')
    command.extend(('-Ifirmware/src','-I'+str(directory)))
    segment_list=list(load_segments(raw))
    assert max(a+len(b) for a,b in segment_list)<ENTRY
    record={'s1c_source':SOURCE_HASH[index],'s1u_source':PHASER_HASH[index],'linked_stage_cos':stage,'build_receipt_sha256':digest((archive/'receipt.json').read_bytes()),'source_commit':rev,'elf':str(elf),'sha256':digest(raw),'flags':digest((archive/'flags.txt').read_bytes()),
            'witness':digest(targetfile.read_bytes()),'targets_sha256':digest(struct.pack('<150I',*words)),
            'original_compile':original,'fixture_compile':command,'header_sha256':digest(header.encode()),
            'hooks':{n:sym[n] for n in HOOKS.values()},'addresses':{n:sym[n][0] for n in SYMBOLS}}
    if not execute:
        return record,None,sym
    directory.mkdir(parents=True)
    (directory/'addresses.h').write_text(header)
    def run(args):
        subprocess.run(args,cwd=original['cwd'],check=True)
    address,size=sym['shape_morph']
    objdump_args=[str(cc.parent/'objdump'),'-d','--mcpu=r3',f'--start-address={address}',f'--stop-address={address+size}',str(elf)]
    dis=subprocess.check_output(objdump_args,cwd=original['cwd'])
    assert re.search(rb'(?m)^(?:<shape_morph>|shape_morph):$',dis)
    assert re.search(rb'(?m)^\s*'+format(address,'x').encode()+rb':\s+[0-9a-f]{2} ',dis)
    (directory/'shape-r3.dis').write_bytes(dis)
    record['shape_r3_disassembly']={'command':objdump_args,'sha256':digest(dis),'bytes':size}
    for routine in ('s1u_phaser_run','phaser_ch',stage):
        a,sz=sym[routine]
        disargs=[str(cc.parent/'objdump'),'-d','--mcpu=r3',f'--start-address={a}',f'--stop-address={a+sz}',str(elf)]
        dis=subprocess.check_output(disargs,cwd=original['cwd'])
        assert re.search(rb'(?m)^\s*'+format(a,'x').encode()+rb':\s+[0-9a-f]{2} ',dis)
        (directory/(routine+'-r3.dis')).write_bytes(dis)
        record.setdefault('phaser_r3_disassembly',{})[routine]={'command':disargs,'sha256':digest(dis),'bytes':sz}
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
    locations={name:resolved(name) for name in names}
    env={k:v for k,v in os.environ.items() if not k.startswith('FM1_')}
    env['FM1_BREAK_MAX']='80'
    env['FM1_BREAK_PCS']=','.join(hex(pc) for pc in locations.values())
    env['LD_LIBRARY_PATH']=str(RUNTIME/'native-sysroot/usr/lib/x86_64-linux-gnu')
    args=[EMU,'--bin',path,'--entry',hex(ENTRY),'--steps','6000000','--ram','1048576',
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
        for start,end in zip(marks,marks[1:]+[len(hits)]):
            trace=hits[start+1:end]
            assert trace.count(locations['s1c_render'])==1 and trace.count(locations['silent_eligible'])==1,(row,hits)
            assert trace.count(locations['silent_advance'])==(shape==4),(row,hits)
            assert trace.count(locations['split_upper'])==(shape==0 and worker in (1,2)),(row,hits)
    except Exception:
        (directory/'failure.log').write_text(proc.stderr+'\n'+proc.stdout)
        raise
    return bytes(raw[:4*words]),{'resolved_entries':{n:hex(pc) for n,pc in locations.items()},
                                 'marker_and_entry_pcs':[hex(pc) for pc in hits],
                                 'ring_checks_and_worker_fault_bits':fault}

def primitive(image,sym,directory,rows):
    assert 0<len(rows)<=4096
    body=b''.join(struct.pack('<iIII',*r) for r in rows)
    packet=struct.pack('<4I',1,0,5,len(rows))+body
    path=directory/'primitive.bin'
    path.write_bytes(bytes(image[:OPT-XIP])+packet)
    entry=sym['shape_morph'][0]+sym['_s1_hot_start'][0]-sym['_s1_hot_load'][0]
    env={k:v for k,v in os.environ.items() if not k.startswith('FM1_')}
    env['FM1_BREAK_MAX']='2'
    env['FM1_BREAK_PCS']=hex(entry)
    env['LD_LIBRARY_PATH']=str(RUNTIME/'native-sysroot/usr/lib/x86_64-linux-gnu')
    args=[EMU,'--bin',path,'--entry',hex(ENTRY),'--steps','6000000','--ram','1048576','--quiet',
          '--break-pc','0x020e0000','--dump','0x01c80000',str(4+len(rows))]
    proc=subprocess.run(args,env=env,capture_output=True,text=True)
    try:
        assert proc.returncode==0,proc.stderr[-500:]
        hits=[int(s,16) for s in re.findall(r'^break c0 pc=(0x[0-9a-f]+)',proc.stdout,re.M)]
        assert hits==[0x020e0000,entry],hits
        words=[]
        for line in proc.stdout.splitlines():
            m=re.fullmatch(r'  0x[0-9a-f]{8}: ((?:[0-9a-f]{8} ?)+)',line)
            if m:words.extend(int(x,16) for x in m[1].split())
        assert words[:4]==[0x53485045,4+len(rows),len(rows),0] and len(words)==4+len(rows)
        for r,value in zip(rows,words[4:]):
            if r in ANCHORS:assert value==ANCHORS[r],(r,hex(value),hex(ANCHORS[r]))
        return words[4:],{'physical_entry':hex(entry),'bytes':len(rows)*4,'input_sha256':digest(body)}
    except Exception:
        (directory/'primitive-failure.log').write_text(proc.stderr+'\n'+proc.stdout)
        raise

def phase_probe(image,sym,directory,mode,rows):
    count=len(rows)
    assert 0<count<=4096 and mode in (6,7)
    if mode==6:
        payload=struct.pack('<'+'I'*count,*rows);stride=1;routine='probe_stage_cos'
    else:
        payload=b''.join(struct.pack('<9I',*r) for r in rows);stride=29;routine='s1u_phaser_run'
    path=directory/('phase-%d.bin'%mode)
    packet=struct.pack('<4I',1,0,mode,count)+payload
    path.write_bytes(bytes(image[:OPT-XIP])+packet)
    a=sym[routine][0]
    assert sym['_s1_hot_load'][0]<=a<sym['_s1_hot_load_end'][0]
    pc=a+sym['_s1_hot_start'][0]-sym['_s1_hot_load'][0]
    env={k:v for k,v in os.environ.items() if not k.startswith('FM1_')}
    env.update(FM1_BREAK_MAX='2',FM1_BREAK_PCS=hex(pc),
               LD_LIBRARY_PATH=str(RUNTIME/'native-sysroot/usr/lib/x86_64-linux-gnu'))
    args=[EMU,'--bin',path,'--entry',hex(ENTRY),'--steps','6000000','--ram','1048576','--quiet',
          '--break-pc','0x020e0000','--dump','0x01c80000',str(4+stride*count)]
    proc=subprocess.run(args,env=env,capture_output=True,text=True)
    try:
        assert proc.returncode==0,proc.stderr[-500:]
        hits=[int(x,16) for x in re.findall(r'^break c0 pc=(0x[0-9a-f]+)',proc.stdout,re.M)]
        assert hits==[0x020e0000,pc],hits
        words=[]
        for line in proc.stdout.splitlines():
            m=re.fullmatch(r'  0x[0-9a-f]{8}: ((?:[0-9a-f]{8} ?)+)',line)
            if m:words.extend(int(v,16) for v in m[1].split())
        assert len(words)==4+stride*count and words[:4]==[0x50485352,4+stride*count,count,0]
        data=words[4:]
        if mode==7:
            observations=[data[i:i+stride] for i in range(0,len(data),stride)]
            for row,obs in zip(rows,observations):
                if not row[3]&0x7fffffff:assert obs[:2]==list(row[1:3])
                else:
                    assert all((w&0x7fffffff)<0x7f800000 for w in obs)
                    if row[0]&2:assert obs[1]==row[2]
            assert len({o[-1] for o in observations})>100
        elif 0 in rows:
            # Production cosine is a polynomial; zero is only a near-one ABI
            # sanity anchor. Paired output comparisons remain bit-for-bit.
            assert 0x3f7ffff0<=data[rows.index(0)]<=0x3f800010
        return data,{'linked_entry':hex(pc),'input_sha256':digest(payload),'words':len(data)}
    except Exception:
        (directory/f'phase-{mode}-failure.log').write_text(proc.stderr+'\n'+proc.stdout)
        raise

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--execute',type=Path,help='new output directory; compiles overlays and runs short native guests')
    p.add_argument('--candidate-archive',type=Path,help='completed corrected shape Elite native build directory')
    p.add_argument('--candidate-sha256',help='independently supplied candidate ELF digest')
    args=p.parse_args()
    if bool(args.candidate_archive)!=bool(args.candidate_sha256) or (args.execute and not args.candidate_archive):
        p.error('execution needs native build archive and independent candidate ELF SHA-256')
    rows=directed()
    assert set(ANCHORS)<=set(rows)
    builds=[(BASE,BASE_ELF,'base')]
    if args.candidate_archive:
        builds.append((args.candidate_archive.resolve(),args.candidate_sha256,'compound'))
    out=args.execute.resolve() if args.execute else HERE/'unbuilt'
    if args.execute and out.exists(): p.error('choose a fresh output directory')
    entries=[prepare(i,out/name,bool(args.execute),archive,pin) for i,(archive,pin,name) in enumerate(builds)]
    report={'status':'prepared-only','sources':{p.name:digest(p.read_bytes()) for p in
            (HERE/'fixture.c',HERE/'start.S',HERE/'app.ld',HERE/'vectors.py',HERE/'phaser.py',Path(__file__))},
            'inputs':[e[0] for e in entries],'emulator':digest(EMU.read_bytes()),'matrix':ROWS,'primitive_vectors':len(rows),'frozen_s1c_sources':SOURCE_HASH,'frozen_s1u_sources':PHASER_HASH,'cos_inputs':len(cosine_inputs()),'phaser_frames':len(phaser_frames()),'candidate_archive_supplied':bool(args.candidate_archive)}
    if not args.execute:
        print(json.dumps(report,indent=2))
        return
    report['results']=[]
    for row in ROWS:
        pairs=[sample(image,sym,out/model,row) for (_,image,sym),model in zip(entries,('base','compound'))]
        records, traces=zip(*pairs)
        if records[0]!=records[1]:
            for model,data in zip(('base','compound'),records):(out/(model+'-mismatch.bin')).write_bytes(data)
            raise ValueError(('PCM/state mismatch',row,next((i for i,(a,b) in enumerate(zip(*records)) if a!=b),None)))
        report['results'].append({'row':row,'bytes':len(records[0]),'sha256':digest(records[0]),'entry_traces':traces})
    report['primitive']=[]
    shortcut={}
    for offset in range(0,len(rows),4096):
        group=rows[offset:offset+4096]
        pairs=[primitive(image,sym,out/model,group) for (_,image,sym),model in zip(entries,('base','compound'))]
        values,witness=zip(*pairs)
        if values[0]!=values[1]:
            pos=next(i for i,(a,b) in enumerate(zip(*values)) if a!=b)
            evidence={'index':offset+pos,'k_f_t_dt':group[pos],'base':values[0][pos],'shape':values[1][pos]}
            (out/'primitive-mismatch.json').write_text(json.dumps(evidence,indent=2))
            raise ValueError(evidence)
        data=struct.pack('<'+'I'*len(group),*values[0])
        assert len(set(values[0]))>8
        for row,word in zip(group,values[0]):
            if row[2:]==(0x3e8d9df6,0x3eafd1f2):shortcut[row[:2]]=word
        report['primitive'].append({'start':offset,'count':len(group),'result_sha256':digest(data),'witnesses':witness})
    mix=shortcut[2,0x3f800000]
    saw=shortcut[3,0]
    assert mix!=saw,(hex(mix),hex(saw))
    report['native_fraction_one_counterexample']={'interpolated':hex(mix),'second_shape_alone':hex(saw)}
    report['phaser_checks']=[]
    for mode,inputs in ((6,cosine_inputs()),(7,phaser_frames())):
        for start in range(0,len(inputs),4096):
            group=inputs[start:start+4096]
            pairs=[phase_probe(image,sym,out/model,mode,group) for (_,image,sym),model in zip(entries,('base','compound'))]
            values,traces=zip(*pairs)
            if values[0]!=values[1]:
                word=next(i for i,(x,y) in enumerate(zip(*values)) if x!=y)
                idx=word if mode==6 else word//29
                mismatch={'mode':mode,'index':start+idx,'input':group[idx],'record_word':word if mode==6 else word%29,
                          'baseline':hex(values[0][word]),'candidate':hex(values[1][word])}
                (out/'phase-mismatch.json').write_text(json.dumps(mismatch,indent=2))
                raise ValueError(mismatch)
            data=struct.pack('<'+'I'*len(values[0]),*values[0])
            report['phaser_checks'].append({'mode':mode,'count':len(group),'offset':start,'bytes':len(data),
                                           'sha256':digest(data),'entry_witnesses':traces})
    report['status']='PASS'
    (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
