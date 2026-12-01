from pathlib import Path
import hashlib,json,subprocess as sp,sys
d=Path(__file__).resolve().parent;f=d.parent/'phase-floor-native-source'
baseline_only='--baseline-only' in sys.argv
prior=json.loads((f/'docs/sound/synthone-idle-20261130/host-final/engine-candidate-command.json').read_text())
flags=[x for x in prior if x.startswith('-D') and not x.startswith('-DORIGINAL_USE_SOFT_FMA')]
common=['cc','-std=c11','-O2','-fno-fast-math','-ffp-contract=off','-ffunction-sections','-fdata-sections','-Werror=implicit-function-declaration','-Ifirmware/src','-Ifirmware/src/dsp/s1c','-Iexperiments/original_synth','-include','firmware/src/dsp/s1c/s1c_config.h']
deps=['firmware/src/dsp/s1c/s1u.c','firmware/src/dsp/s1c/s1c_front.c','firmware/src/dsp/s1pack/s1pack.c','firmware/src/app/s1c_part.c','firmware/src/dsp/dnbx_s1_envelope.c']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt={'cwd':str(f),'commands':[],'sources':{},'runs':{},'status':'IN_PROGRESS'}
out=d/('baseline-receipt.json' if baseline_only else 'host-receipt.json')
def save():out.write_text(json.dumps(receipt,indent=2)+'\n')
for name in ['base'] if baseline_only else ['base','candidate']:
    target=d/name;text=(target/'s1c.c').read_text();receipt['sources'][name]=sha(target/'s1c.c')
    mark='static __attribute__((noinline)) S1_GENERIC_CODE(voice_run_generic) float voice_run_generic('
    assert text.count(mark)==1
    pos=text.index('{',text.index(mark))+1
    counted=text[:pos]+'\n    ++test_generic_entries;\n    if (s == test_worker_engine) ++test_worker_entries;'+text[pos:]
    (target/'counted-s1c.c').write_text(counted)
    cmd=[*common,*flags,'-DCANDIDATE_BATCH='+str(int(name=='candidate')),'-DTEST_ENGINE_SOURCE="'+str(target/'counted-s1c.c')+'"',str(d/'exercise.c'),*deps,'-Wl,--gc-sections','-lm','-o',str(target/'exercise')]
    result=sp.run(cmd,cwd=f,capture_output=True,text=True)
    (target/'build.log').write_text(result.stdout+result.stderr)
    receipt['commands'].append({'argv':cmd,'exit_code':result.returncode});save();result.check_returncode()
    receipt['runs'][name]={}
    for suffix,extra in [('trace',[]),('cost',['--cost'])]:
        cmd=[str(target/'exercise'),str(d/'factory.pack'),str(target/(suffix+'.bin')),*extra]
        result=sp.run(cmd,capture_output=True,text=True)
        (target/(suffix+'.log')).write_text(result.stdout+result.stderr)
        receipt['commands'].append({'argv':cmd,'exit_code':result.returncode})
        receipt['runs'][name][suffix]={'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr}
        print(name,suffix,result.returncode,result.stdout,result.stderr,flush=True)
        save()
        if suffix=='trace':result.check_returncode()
        elif name=='base':assert result.returncode==10,'baseline must fail the entry-count requirement, not error'
        else:result.check_returncode()
if baseline_only:
    receipt['status']='BASELINE_SEMANTIC_CORPUS_AND_EXPECTED_COST_FAILURE'
else:
    a=d/'base/trace.bin';b=d/'candidate/trace.bin'
    assert a.read_bytes()==b.read_bytes(),'exact PCM/state/arena/term mismatch'
    receipt['trace']={'bytes':a.stat().st_size,'sha256':sha(a),'bit_exact':True}
    receipt['status']='HOST_PASS_NATIVE_UNTESTED'
save();print(receipt['status'],flush=True)
