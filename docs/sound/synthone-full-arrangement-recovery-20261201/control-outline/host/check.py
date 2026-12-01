from pathlib import Path
import hashlib,json,subprocess as sp,sys
d=Path(__file__).resolve().parent;f=d.parent/'fmac-native-source'
rev='e21542a9626c6d1c564fac52948190feb90ffe9d'
assert sp.check_output(['git','rev-parse','HEAD'],cwd=f,text=True).strip()==rev
baseline_only='--baseline-only' in sys.argv
prior=json.loads((f/'docs/sound/synthone-idle-20261130/host-final/engine-candidate-command.json').read_text())
flags=[x for x in prior if x.startswith('-D') and not x.startswith('-DORIGINAL_USE_SOFT_FMA')]
common=['cc','-std=c11','-O2','-fno-fast-math','-ffp-contract=off','-ffunction-sections','-fdata-sections','-Werror=implicit-function-declaration','-Ifirmware/src','-Ifirmware/src/dsp/s1c','-Iexperiments/original_synth','-include','firmware/src/dsp/s1c/s1c_config.h']
deps=['firmware/src/dsp/s1c/s1u.c','firmware/src/dsp/s1c/s1c_front.c','firmware/src/dsp/s1pack/s1pack.c','firmware/src/app/s1c_part.c','firmware/src/dsp/dnbx_s1_envelope.c']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r={'status':'IN_PROGRESS','base_commit':rev,'cwd':str(f),'sources':{},'steps':[]}
receipt=d/('baseline-receipt.json' if baseline_only else 'host-receipt.json')
def save():receipt.write_text(json.dumps(r,indent=2)+'\n')
def step(name,cmd,expected=0):
    result=sp.run(cmd,cwd=f,capture_output=True,text=True)
    log=d/(name+'.log');log.write_text(result.stdout+result.stderr)
    r['steps'].append({'name':name,'argv':list(map(str,cmd)),'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr,'log_sha256':sha(log)})
    save();print(name,result.returncode,result.stdout,result.stderr,flush=True)
    assert result.returncode==expected,(name,result.returncode,expected)
def prepare(name,source,mutant=False):
    text=source.read_text();r['sources'][name]=sha(source)
    mark='void voice_update_controls(s1c *s, s1c_voice *v,'
    assert text.count(mark)==1
    pos=text.index('{',text.index(mark))+1
    text=text[:pos]+'\n    if (test_scope_active && !prepared) test_scope_record((int)(v-s->v),v->kc,mono,ft,v->fenv);'+text[pos:]
    if mutant:
        old='if (--v->kc <= 0 && !steady_edge) {'
        assert text.count(old)==1;text=text.replace(old,'if (--v->kc <= 1 && !steady_edge) {')
    target=d/(name+'.c');target.write_text(text)
    exe=d/(name+'.exe')
    cmd=[*common,*flags,'-DTEST_ENGINE_SOURCE="'+str(target)+'"',str(d/'exercise.c'),*deps,'-Wl,--gc-sections','-lm','-o',str(exe)]
    step(name+'-compile',cmd);return exe
base=prepare('base',d/'base/s1c.c')
step('base-scope',[str(base),str(d/'factory.pack'),str(d/'base-scope.bin'),'--scope'])
bad=prepare('early-control-mutant',d/'base/s1c.c',True)
step('early-control-mutant-scope',[str(bad),str(d/'factory.pack'),str(d/'early-control-mutant.bin'),'--scope'],14)
step('base-trace',[str(base),str(d/'factory.pack'),str(d/'base-trace.bin')])
if baseline_only:r['status']='BASELINE_PASS_CADENCE_MUTANT_REJECTED'
else:
    candidate=prepare('candidate',d/'candidate/s1c.c')
    step('candidate-scope',[str(candidate),str(d/'factory.pack'),str(d/'candidate-scope.bin'),'--scope'])
    step('candidate-trace',[str(candidate),str(d/'factory.pack'),str(d/'candidate-trace.bin')])
    r['outputs']={}
    for kind in ['scope','trace']:
        a=d/('base-'+kind+'.bin');b=d/('candidate-'+kind+'.bin')
        assert a.read_bytes()==b.read_bytes(),kind+' exact state/PCM/control-log mismatch'
        r['outputs'][kind]={'bytes':a.stat().st_size,'sha256':sha(a),'bit_exact':True}
    r['status']='HOST_PASS_NATIVE_UNTESTED'
save();print(r['status'],flush=True)
