from pathlib import Path
import subprocess, re, json, hashlib, sys
d=Path(__file__).resolve().parent
root=d.parent
sources={name:(root/name/'s1c.c').read_text() for name in ('base','candidate')}
mutant='--fraction-one-mutant' in sys.argv
if mutant:
    old='            y += f * (z - y);'
    assert sources['candidate'].count(old)==1
    sources['candidate']=sources['candidate'].replace(old,'            if (f == 1.0f) return z;\n'+old)
sections=[]
for name,text in sources.items():
    start=text.index('static inline __attribute__((always_inline)) float blep(')
    end=text.index('static inline __attribute__((always_inline)) float morph_body(',start)
    s=text[start:end]
    s=re.sub(r'S1_GENERIC_CODE\(shape\)', '',s)
    for ident in ('blep','shape','shape_morph'):
        s=re.sub(r'\b'+ident+r'\b', name+'_'+ident,s)
    s=s.replace('float '+name+'_blep(float t, float dt)\n{','float '+name+'_blep(float t, float dt)\n{\n    ++'+name+'_calls;')
    sections.append('static unsigned '+name+'_calls;\n'+s)
(d/'functions.inc').write_text('\n'.join(sections))
cmd=['cc','-std=c11','-O2','-fno-fast-math','-ffp-contract=off','-Werror=implicit-function-declaration',str(d/'test.c'),'-lm','-o',str(d/'test')]
r=subprocess.run(cmd,capture_output=True,text=True)
(d/'compile.log').write_text(r.stdout+r.stderr);r.check_returncode()
mode='fraction-one-mutant' if mutant else 'red' if '--red' in sys.argv else 'green'
receipt={'sources':{name:hashlib.sha256(text.encode()).hexdigest() for name,text in sources.items()},'compile_command':cmd,'runs':[]}
for args in ([],['--cost']):
    rr=subprocess.run([str(d/'test'),*args],capture_output=True,text=True)
    receipt['runs'].append({'args':args,'returncode':rr.returncode,'stdout':rr.stdout,'stderr':rr.stderr})
    print(rr.stdout,end='')
(d/(mode+'-receipt.json')).write_text(json.dumps(receipt,indent=2)+'\n')
if mutant:
    assert receipt['runs'][0]['returncode']==1
elif mode=='red':
    assert receipt['runs'][0]['returncode']==0 and receipt['runs'][1]['returncode']==1
else:
    assert all(r['returncode']==0 for r in receipt['runs'])
