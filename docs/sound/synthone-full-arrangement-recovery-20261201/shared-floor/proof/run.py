from pathlib import Path
import argparse,hashlib,json,os,re,struct,subprocess
from vectors import vectors,raw,oracle
H=Path(__file__).resolve().parent
W=H.parents[1]
R=W/'recovery-runtime'
EMU=R/'public-build/release/fm1-emu'
REFERENCE=R/'fmac-native/recovery-fmac-elite'
ELF0='22beb52a7e228f3042dcb1dd689a95c94042c7813239c5e0b1f0f657906324b7'
HEAD0='e21542a9626c6d1c564fac52948190feb90ffe9d'
SRC=('33a89cae468154c60292de7dc377e48432b290a7b4a028de51e900b221c38d01','69f75a6e13eb836338526a7ddfa0892cf36f61a7902530727b30496bfebd20eb')
NAMES=('_rt_start _rt_load _rt_end _data_start _data_load _data_end _s1_hot_load _s1_hot_start _s1_hot_load_end '
       's1_hot_delta fm1_delay_code_delta fm_floorf fm_wrap_pi floor_mul d9_shape_other ui_miami_wave_value disc '
       'cv_tape_capturing cv_tape_error cv_y0 cv_y1 cv_oy cv_tape_used cv_store original_chicago_fx2_compact_init select_cold').split()
XIP=0x02000000;ENTRY=XIP+0xc0000;OPT=XIP+0xf0000
def sha(b):return hashlib.sha256(b).hexdigest()
def prepare(archive,pin,index,out):
    receipt=json.loads((archive/'receipt.json').read_bytes())
    elf=Path(receipt['artifacts']['elf']['path']);content=elf.read_bytes()
    assert receipt['status']=='PASS' and sha(content)==pin==receipt['artifacts']['elf']['sha256']
    flags=(archive/'flags.txt').read_bytes()
    assert sha(flags)=='033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc'
    orig,=[v for l in (archive/'native.commands.jsonl').read_text().splitlines() if 'firmware/src/dsp/s1c/s1c.c' in (v:=json.loads(l))['command']]
    cwd=Path(orig['cwd']); cc=Path(orig['command'][0]);cmd=orig['command'][:]
    file='firmware/src/dsp/fastmath.h'
    assert subprocess.check_output(['git','diff','--name-only',HEAD0,'--','firmware'],cwd=cwd,text=True).splitlines()==([file] if index else [])
    assert sha((cwd/file).read_bytes())==SRC[index]
    sym={}
    for line in (archive/'symbols.txt').read_text().splitlines():
        v=line.split()
        if len(v) in (3,4):sym[v[-1]]=(int(v[0],16),int(v[1],16) if len(v)==4 else 0)
    assert all(n in sym for n in NAMES)
    assert sym['cv_store'][1]==11072
    assert sym['_s1_hot_load'][0]<=sym['fm_floorf'][0]<sym['_s1_hot_load_end'][0]
    meta={'elf':str(elf),'sha256':pin,'flags':sha(flags),'source':SRC[index],
          'commit':receipt['source_before']['commit'],'entry_addresses':{n:hex(sym[n][0]) for n in NAMES}}
    if out is None:return meta,None,sym
    out.mkdir()
    def run(argv):
        cmdlist=[str(a) for a in argv];meta.setdefault('commands',[]).append(cmdlist)
        subprocess.run(cmdlist,cwd=cwd,check=True)
    header=''.join(f'#define A_{n} {sym[n][0]:#x}u\n' for n in NAMES)+'#define TAPE_OFFSET 2880u\n'
    (out/'addresses.h').write_text(header)
    addr,size=sym['fm_floorf']
    dis=subprocess.check_output([str(cc.parent/'objdump'),'-d','--mcpu=r3',f'--start-address={addr}',f'--stop-address={addr+size}',elf])
    body=re.search(rb'(?m)^fm_floorf:\n(.*?)(?:\n\n|\Z)',dis,re.S)[1]
    assert (b'(floor)' if index else b'(trunc)') in body and b'ftoi' in body and b'itof' in body
    for name,opcode in (('convert',b'ftoi'),('restore',b'itof')):
        matches=[int(m[1],16) for line in body.splitlines() if opcode+b'(' in line and
                 (m:=re.match(rb'\s*([0-9a-f]+):',line))]
        assert len(matches)==1,(name,matches)
        sym[name]=(matches[0],4)
    (out/'floor.dis').write_bytes(body)
    cmd.remove('-flto');cmd[cmd.index('firmware/src/dsp/s1c/s1c.c')]=str(H/'fixture.c');cmd[cmd.index('-o')+1]=str(out/'f.o')
    run(cmd+['-I'+str(out),'-Ifirmware/src/dsp','-Iexperiments/original_synth'])
    run([cc,'-target','pi32v2','-c',H/'start.S','-o',out/'start.o'])
    run([cc.parent/'ld','--gc-sections','-T',H/'app.ld',out/'start.o',out/'f.o','-o',out/'fixture.elf'])
    image=bytearray(OPT-XIP+16)
    off=struct.unpack_from('<I',content,28)[0];step,n=struct.unpack_from('<HH',content,42)
    for i in range(n):
        typ,fileoff,_,a,k,_,_,_=struct.unpack_from('<8I',content,off+i*step)
        if typ==1 and a>=XIP and k:
            assert a+k<ENTRY; image[a-XIP:a-XIP+k]=content[fileoff:fileoff+k]
    for name,a in (('micro',ENTRY),('marker',XIP+0xe0000)):
        path=out/(name+'.bin');run([cc.parent/'objcopy','-O','binary','-j','.'+name,out/'fixture.elf',path])
        data=path.read_bytes();assert len(data)>0 and a+len(data)<OPT
        image[a-XIP:a-XIP+len(data)]=data
    return meta,image,sym
def sample(image,sym,out,mode,copy,words):
    blob=image.copy();struct.pack_into('<3I',blob,OPT-XIP,mode,len(words),copy)
    payload=words[:]
    if mode==1:
        payload += [raw(abs(struct.unpack('<f',struct.pack('<I',w))[0])/16) for w in words]
    blob.extend(struct.pack('<'+'I'*len(payload),*payload));path=out/'probe.bin';path.write_bytes(blob)
    names=['fm_floorf']+({0:['convert','restore'],1:['fm_wrap_pi','d9_shape_other','floor_mul','ui_miami_wave_value'],2:['disc'],3:['select_cold'],4:['select_cold']}[mode])
    def pc(n):
        p=sym[n][0]
        if copy and sym['_s1_hot_load'][0]<=p<sym['_s1_hot_load_end'][0]:p+=sym['_s1_hot_start'][0]-sym['_s1_hot_load'][0]
        return p
    env={k:v for k,v in os.environ.items() if not k.startswith('FM1_')};env.update(FM1_BREAK_MAX='4096',FM1_BREAK_PCS=','.join(hex(pc(n)) for n in names),LD_LIBRARY_PATH=str(R/'native-sysroot/usr/lib/x86_64-linux-gnu'))
    size=4+({0:len(words),1:len(words)*6,2:len(words)*6,3:1300,4:1300}[mode])
    cmd=[str(EMU),'--bin',str(path),'--entry',hex(ENTRY),'--steps','3500000','--ram','1048576','--quiet','--break-pc','0x020e0000','--dump','0x01c80000',str(size)]
    proc=subprocess.run(cmd,env=env,capture_output=True,text=True)
    try:
        assert proc.returncode==0
        log=proc.stdout
        hits=[int(v,16) for v in re.findall(r'^break c0 pc=(0x[0-9a-f]+)',log,re.M)]
        assert hits.count(0x020e0000)==1
        hits=hits[hits.index(0x020e0000)+1:]
        got=[]
        for group in re.findall(r'^  0x[0-9a-f]+: ((?:[0-9a-f]{8} ?)+)$',log,re.M):got.extend(int(x,16) for x in group.split())
        assert got[0]==0x53464c52 and got[2:4]==[len(words),0] and 4<got[1]<=len(got),got[:4]
        result=got[4:got[1]];counts={n:hits.count(pc(n)) for n in names}
        if not mode:
            assert all(counts[n]==len(words) for n in ('fm_floorf','convert','restore'))
            for w,g in zip(words,result,strict=True):assert oracle(w)==g,(hex(w),hex(g),hex(oracle(w)))
        elif mode==1:
            assert all(counts[n]==len(words) for n in names[1:]);assert len(result)==len(words)*6
            for i,w in enumerate(words):
                x=struct.unpack('<f',struct.pack('<I',w))[0]
                assert result[6*i+1]==int(abs(x)/16*689.0625)

        elif mode==2:
            assert counts['disc']==len(words)
            for i,w in enumerate(words):
                base=6*i;x=struct.unpack('<f',struct.pack('<I',w))[0]
                cy=32+x/16
                assert result[base]&0xffff==22 and result[base+1]&255==4
                assert (result[base+1]>>8)&255==int(cy-2.75-1)
                assert (result[base+1]>>16)&255==int(cy+2.75+2)
        else:
            assert counts['select_cold']==1 and len(set(result[:96]))>2
        return result,counts
    except BaseException:
        (out/'failure.log').write_text(proc.stderr+'\n'+proc.stdout); raise
def main():
    p=argparse.ArgumentParser();p.add_argument('--candidate-archive',type=Path);p.add_argument('--candidate-sha256');p.add_argument('--execute',type=Path);args=p.parse_args()
    assert bool(args.candidate_archive)==bool(args.candidate_sha256)
    out=args.execute.resolve() if args.execute else None
    builds=[(REFERENCE,ELF0)]+([(args.candidate_archive.resolve(),args.candidate_sha256)] if args.candidate_archive else [])
    if out:assert len(builds)==2;out.mkdir()
    pairs=[prepare(a,p,i,out/str(i) if out else None) for i,(a,p) in enumerate(builds)]
    words=vectors();ordinary=[raw(x/8) for x in range(-189,190,7)]
    j={'status':'prepared-only','inputs':[m for m,_,_ in pairs],'vector_count':len(words),'emulator':sha(EMU.read_bytes()),'sources':{n:sha((H/n).read_bytes()) for n in ('fixture.c','run.py','vectors.py','start.S','app.ld')}}
    if not out:print(json.dumps(j,indent=2));return
    j['results']=[]
    tests=[(0,c,words[i:i+1024]) for c in (0,1) for i in range(0,len(words),1024)]
    tests+=[(1,0,ordinary),(2,0,ordinary),(3,0,[0]),(4,0,[0])]
    for mode,copy,w in tests:
        a,b=[sample(image,sym,out/str(i),mode,copy,w) for i,(_,image,sym) in enumerate(pairs)]
        if a[0]!=b[0]:
            (out/'mismatch.json').write_text(json.dumps([mode,copy,w,a,b]));raise AssertionError((mode,copy))
        # Compaction/inlining may remove floor calls from candidate callers. Baseline
        # non-vacuity is required; Chicago decimator is a separate regression.
        if mode in (1,2,3):assert a[1]['fm_floorf']>0,(mode,a[1])
        j['results'].append({'mode':mode,'copy':copy,'input_count':len(w),'counts':[a[1],b[1]],'bytes':4*len(a[0]),'sha256':sha(struct.pack('<'+'I'*len(a[0]),*a[0]))})
    j['status']='PASS';(out/'receipt.json').write_text(json.dumps(j,indent=2)+'\n')
if __name__=='__main__':main()
