import hashlib,json,shutil,subprocess as sp,sys
from pathlib import Path
d=Path(__file__).resolve().parent; w=d.parent
src=w/'phase-floor-native-source'; rev='271f496044bbb7162da0dc0b20111c51a4375a7c'
runtime=w/'recovery-runtime'; build=runtime/'phase-floor-native/recovery-phase-floor-elite'
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sp.check_output(['git','rev-parse','HEAD'],cwd=src,text=True).strip()==rev
assert not sp.check_output(['git','diff','HEAD','--','firmware'],cwd=src)
sc=src/'firmware/src/dsp/s1c/s1c.c';su=sc.with_name('s1u.c')
pack=w/'dsp-recovery/factory.pack';driver=w/'dsp-recovery/exercise.c'
assert h(sc)=='36eeca125f42aab3405372ee1fd3607c0524bda64da9f2e92dd202a6a01068c1'
assert h(su)=='8f04a00338f2fe78e2d50f64d9aed16d0e301abf8628a33a2af259738158da2f'
assert h(driver)=='eeb72a9096e7068641bc8d3619b8ac1021c6b313947321916d953e6b7ac8003a'
assert h(pack)=='d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43'
prior=w/'phase-floor-recovery/host-verification-02/receipt.json';assert h(prior)=='e1515c8b3ec3dd3c43583830f9acd2ac196decfdf3fa9aea95726632749e205e'
prior_cmd=next(x['command'] for x in json.loads(prior.read_text())['steps'] if x['name']=='compile-on-engine-candidate')
flags=[x.replace(str(w/'placement-native-source'),str(src)) for x in prior_cmd[:next(i for i,x in enumerate(prior_cmd) if x.startswith('-DTEST_ENGINE_SOURCE'))]]
assert '-ffp-contract=off' in flags and '-fno-fast-math' in flags
native=[json.loads(x)['command'] for x in (build/'native.commands.jsonl').read_text().splitlines()]
args={}
for name in ('s1c','s1u'):
 target=f'firmware/src/dsp/s1c/{name}.c'
 cmd,=[c for c in native if target in c]
 proddefs=[v for v in cmd if v.startswith(('-DDNBOX_','-DS1C_','-DX0X_CORE_PLAN='))]
 assert all(v in flags for v in proddefs)
 args[name]=cmd
r={'status':'RUNNING','reference_commit':rev,'actual_s1c_commands':args,'host_compiler':flags[0],
   'compiler_sha256':h(flags[0]),'compiler_version':sp.check_output([flags[0],'--version'],text=True).splitlines()[0],
   'flags_sha256':h(build/'flags.txt'),'inputs':{str(p):h(p) for p in [sc,su,driver,pack,prior,d/'s1c.c',d/'candidate.patch',d/'instrumented.c',d/'engine.c',d/'arithmetic.c',d/'prepare.py',Path(__file__)]},
   'steps':[]}
assert r['flags_sha256']=='033e7b057f845b9f3130719fb081b0642fa68e99f846d61c0c4365df2b23d0fc'
srcs=[src/'firmware/src/dsp/s1c/s1c_front.c',src/'firmware/src/dsp/s1pack/s1pack.c',src/'firmware/src/app/s1c_part.c',src/'firmware/src/dsp/dnbx_s1_envelope.c']
r['common_sources']={str(x):h(x) for x in srcs}
def save(): (d/'receipt.json').write_text(json.dumps(r,indent=2)+'\n')
def step(name,cmd,expected=0):
 cmd=list(map(str,cmd))
 c=sp.run(cmd,cwd=src,text=True,capture_output=True)
 (d/(name+'.log')).write_text(c.stdout+c.stderr)
 r['steps'].append({'name':name,'command':cmd,'cwd':str(src),'returncode':c.returncode,'log_sha256':h(d/(name+'.log'))});save()
 if c.returncode!=expected:raise RuntimeError((name,c.returncode,c.stderr[-1000:]))
 return c.stdout
for mutant in (1,0):
 name='arithmetic-'+('red' if mutant else 'green');bin=d/(name+'.exe')
 step(name+'-build',[flags[0],'-std=c11','-O2','-fno-fast-math','-ffp-contract=off','-DDNBOX_DIAG_FMAC=1',f'-DFUSED_MUTANT={mutant}','-I'+str(src/'firmware/hal'),d/'arithmetic.c','-lm','-o',bin])
 step(name,[bin],7 if mutant else 0)
for name,engine,count,mutation in [('reference',sc,0,0),('candidate',d/'s1c.c',0,0),('counted',d/'instrumented.c',1,0),('fused',d/'instrumented.c',1,1)]:
    exe=d/(name+'.exe');trace=d/(name+'.bin')
    step(name+'-build',[*flags,f'-DTEST_ENGINE_SOURCE="{engine}"',f'-DENGINE_DRIVER="{driver}"',f'-DCOUNT_HELPERS={count}',f'-DFUSED_MUTANT={mutation}',d/'engine.c',su,*srcs,'-Wl,--gc-sections','-lm','-o',exe])
    o=step(name,[exe,pack,trace])
    r[name]={'bytes':trace.stat().st_size,'sha256':h(trace),'tu':h(engine),'phaser':h(su)}
    if count:r[name]['site_counts']=list(map(int,o.split('generic helper site totals:')[1].split()))
    save()
a=(d/'reference.bin').read_bytes()
assert len(a)==9116528 and r['reference']['sha256']=='1b8ca50b6249ff67c7ff9a7d9735aeb53038b0223f7bb9198ceba4bc9ba0b663'
assert a==(d/'candidate.bin').read_bytes()==(d/'counted.bin').read_bytes()
bad=(d/'fused.bin').read_bytes();r['first_fused_mismatch_offset']=next(i for i,(x,y) in enumerate(zip(a,bad)) if x!=y)
r['status']='HOST_PASS_NATIVE_UNMEASURED';save()
print(r['counted'],r['first_fused_mismatch_offset'])
