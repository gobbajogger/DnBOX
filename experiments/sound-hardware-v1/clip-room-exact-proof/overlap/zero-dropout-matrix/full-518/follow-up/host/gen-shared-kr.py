from pathlib import Path
import sys
p=Path(sys.argv[1]); s=p.read_text()
def one(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
one('static float voice_run_kr(s1c *s, s1c_voice *v)', '''#if DNBOX_S1_SHARED_KR
typedef struct { unsigned ready; float pitch, index, cutoff; } s1_kr_small;
#define S1_KR_DECLARE(h) s1_kr_small h={0}
#define S1_KR_ARG(h) , &(h)
#else
#define S1_KR_DECLARE(h)
#define S1_KR_ARG(h)
#endif
static float voice_run_kr(s1c *s, s1c_voice *v
#if DNBOX_S1_SHARED_KR
                         , s1_kr_small *share
#endif
                         )''')
one('        float plfo = 1.0f + lfo01(s, P(LPITCH)) * 0.0594630944f, k = P(DETM) * plfo;', '''#if DNBOX_S1_SHARED_KR
        float k, index, cutoff;
        if (share && share->ready) {
            k=share->pitch; index=share->index; cutoff=share->cutoff;
        } else {
            float plfo = 1.0f + lfo01(s, P(LPITCH)) * 0.0594630944f;
            k=P(DETM)*plfo;
            index=clampf(P(FMA)*lfo10(s,P(LFM)),0.0f,15.0f);
            cutoff=P(CUT)*lfo10(s,P(LCUT));
            if (share) *share=(s1_kr_small){1u,k,index,cutoff};
        }
#else
        float plfo = 1.0f + lfo01(s, P(LPITCH)) * 0.0594630944f, k = P(DETM) * plfo;
#endif''')
one('        v->kidx = clampf(P(FMA) * lfo10(s, P(LFM)), 0.0f, 15.0f);', '''#if DNBOX_S1_SHARED_KR
        v->kidx = index;
#else
        v->kidx = clampf(P(FMA) * lfo10(s, P(LFM)), 0.0f, 15.0f);
#endif''')
one('        v->kcut = P(CUT) * lfo10(s, P(LCUT)); v->kem = P(FENV) * lfo10(s, P(LFENV));', '''#if DNBOX_S1_SHARED_KR
        v->kcut = cutoff;
#else
        v->kcut = P(CUT) * lfo10(s, P(LCUT));
#endif
        v->kem = P(FENV) * lfo10(s, P(LFENV));''')
one('#define voice_run voice_run_kr\n#endif', '''#if DNBOX_S1_SHARED_KR
#define voice_run(s, v) voice_run_kr((s), (v), 0)
#else
#define voice_run voice_run_kr
#endif
#endif
#if DNBOX_S1_SHARED_KR && S1C_KR > 1
#define voice_run_small(s,v,h) voice_run_kr((s),(v) S1_KR_ARG(h))
#else
#ifndef S1_KR_DECLARE
#define S1_KR_DECLARE(h)
#endif
#define voice_run_small(s,v,h) voice_run((s),(v))
#endif''')
one('            for(unsigned j=0;j<S1C_SPLIT_UPPER;++j) {\n                s1c_voice *v=&w->copy.v[DNBOX_S1_SPLIT_START+j];\n                if(v->stage) slot->term[k][j]=voice_run(&w->copy,v);', '''            S1_KR_DECLARE(upper_share);
            for(unsigned j=0;j<S1C_SPLIT_UPPER;++j) {
                s1c_voice *v=&w->copy.v[DNBOX_S1_SPLIT_START+j];
                if(v->stage) slot->term[k][j]=voice_run_small(&w->copy,v,upper_share);''')
one('                float term=0.0f;\n                for(unsigned j=0;j<DNBOX_S1_SPLIT_START;++j)\n                    if(s->v[j].stage) term+=voice_run(s,&s->v[j]);', '''                float term=0.0f;
                S1_KR_DECLARE(lower_share);
                for(unsigned j=0;j<DNBOX_S1_SPLIT_START;++j)
                    if(s->v[j].stage) term+=voice_run_small(s,&s->v[j],lower_share);''')
one('        if (P(MONO) > 0.0f) { if (s->v[0].root != -1 && s->v[0].stage) y = voice_run(s, &s->v[0]); }\n        else for (i =', '''        S1_KR_DECLARE(live_share);
        if (P(MONO) > 0.0f) { if (s->v[0].root != -1 && s->v[0].stage) y = voice_run(s, &s->v[0]); }
        else for (i =''')
one('            if (s->v[i].root != -1 && s->v[i].stage) y += voice_run(s, &s->v[i]);','            if (s->v[i].root != -1 && s->v[i].stage) y += voice_run_small(s, &s->v[i],live_share);')
p.write_text(s)
