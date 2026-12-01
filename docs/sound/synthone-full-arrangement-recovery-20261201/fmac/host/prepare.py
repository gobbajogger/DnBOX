from pathlib import Path
import difflib,hashlib,re
d=Path(__file__).resolve().parent; root=d.parent/'phase-floor-native-source'
path='firmware/src/dsp/s1c/s1c.c'; ref=(root/path).read_text()
assert hashlib.sha256(ref.encode()).hexdigest()=='36eeca125f42aab3405372ee1fd3607c0524bda64da9f2e92dd202a6a01068c1'
at=ref.index('float fenv_atk') if 'float fenv_atk' in ref else ref.index('int ea_atk = v->ea.mode')
end=ref.index('#define voice_run_kernel(s, v, prepared)',at)
base=ref[at:end]
def make(instrument=False):
    s=base
    def op(n,k,args):
        return ('probe_'+k+'('+str(n)+', !prepared, ' if instrument else 'fm_mac_'+k+'(')+args+')'
    first=s.index('#if DNBOX_DIAG_PREPARED_MAC && DNBOX_DIAG_STEADY_VOICE')
    last=s.index('        if (ef_atk',first)
    assert 'v->fenv = v->ef.y' in s[first:last]
    s=s[:first]+'        v->fenv = v->ef.y = '+op(0,'add','(1.0f - v->ef.a) * (ef_atk ? 1.0f : P(FS)),\n                                      v->ef.a, v->ef.y')+';\n'+s[last:]
    first=s.index('#if DNBOX_DIAG_PREPARED_MAC && DNBOX_DIAG_STEADY_VOICE',s.index('float mod = VOICE_SINE'))
    last=s.index('#if DNBOX_DIAG_PREPARED_LEAVES',first)
    s=s[:first]+'            float dt = '+op(1,'add','v->kff, mod, v->kidx')+' / s->sr;\n'+s[last:]
    first=s.index('#if DNBOX_DIAG_PREPARED_MAC && DNBOX_DIAG_STEADY_VOICE',s.index('float carrier = VOICE_SINE'))
    last=s.index('        v->cph += carrier_step;',first)
    s=s[:first]+'        y = '+op(2,'add','y, carrier, P(FMV)')+';\n'+s[last:]
    s=s.replace('y += noise * P(NOISEV) * level;', 'y = '+op(3,'add','y, noise * P(NOISEV), level')+';')
    s=s.replace('float t = y - v->ka4 * v->bq[0] - v->ka5 * v->bq[1];','float t = '+op(4,'sub','y, v->ka4, v->bq[0]')+';\n        t = '+op(5,'sub','t, v->ka5, v->bq[1]')+';')
    s=s.replace('fo = t * v->ka1 - v->ka1 * v->bq[1];','fo = '+op(6,'sub','t * v->ka1, v->ka1, v->bq[1]')+';')
    return ref[:at]+s+ref[end:]
candidate=make()
(d/'s1c.c').write_text(candidate)
(d/'candidate.patch').write_text('diff --git a/'+path+' b/'+path+'\n'+''.join(difflib.unified_diff(ref.splitlines(True),candidate.splitlines(True),fromfile='a/'+path,tofile='b/'+path)))
ins=make(True)
for k in range(7):assert len(re.findall(r'probe_(?:add|sub)\('+str(k)+',',ins))==1
hook='''
static unsigned long long site_counts[7];
static inline float probe_add(int n,int generic,float a,float x,float y){
    site_counts[n]+=(unsigned)generic;
#if FUSED_MUTANT
    if(generic) return __builtin_fmaf(x,y,a);
#endif
    return fm_mac_add(a,x,y);
}
static inline float probe_sub(int n,int generic,float a,float x,float y){
    site_counts[n]+=(unsigned)generic;
#if FUSED_MUTANT
    if(generic) return __builtin_fmaf(-x,y,a);
#endif
    return fm_mac_sub(a,x,y);
}
'''
(d/'instrumented.c').write_text(ins.replace('typedef union { float f; uint32_t u; } s1c_fb;',hook+'\ntypedef union { float f; uint32_t u; } s1c_fb;'))
