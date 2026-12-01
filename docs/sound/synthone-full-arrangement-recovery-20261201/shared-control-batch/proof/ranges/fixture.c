/* Native diagnostic overlay. All DSP calls go to symbols of the supplied production ELF. */
#include "app/s1c_part.h"
#include "addresses.h"

typedef union { uint32_t word; float f; } word_float;
typedef struct { unsigned copy, worker, shape, alias; } options;
#define opt ((volatile const options *)0x020f0000)
#define shared ((s1c_split *)0x01cc0000)
#define owners ((s1_dry_part *)0x01cd0000)
#define areas ((unsigned char (*)[S1C_ARENA_BYTES])0x01ce0000)
typedef struct {
    unsigned launch, published, waits, wrong_callback;
    float pcm[34];
    s1c state;
    uint16_t widen[S1C_WAP_WORDS];
    unsigned char arena[S1C_ARENA_BYTES];
    s1c_commit_tile tile[2];
} snapshot;
typedef struct { unsigned done, words, cases, fault; snapshot take[2]; } report;
#define out ((report *)0x01c80000)
#define current_owner (*(volatile unsigned *)0x01cbfff0)
typedef char output_fits[(sizeof(report) < 0x3fff0 && sizeof(report)%4==0)?1:-1];
typedef char shared_fits[(sizeof(*shared)<0x10000 && 2*sizeof(*owners)<0x10000 && 2*S1C_ARENA_BYTES<0x10000)?1:-1];
static void copy_bytes(void *dest, const void *src, unsigned len)
{
    unsigned char *d=dest; const unsigned char *s=src;
    while(len--) *d++=*s++;
}
static __attribute__((noinline)) unsigned relocated(unsigned p)
{
    const unsigned copy_mode=opt->copy;
    if(copy_mode && p>=A__s1_hot_load && p<(copy_mode==2?A__delay_lease_load_end:A__s1_hot_load_end))
        return p+A__s1_hot_start-A__s1_hot_load;
    return p;
}
#define CALL(name,type) ((type)relocated(A_##name))
int micro_run(void (*job)(uint32_t),uint32_t arg)
{
    snapshot *r=&out->take[current_owner]; r->launch++;
    if((unsigned)job!=relocated(A_split_upper)) {r->wrong_callback++;return 0;}
    if(opt->worker==4) return 0;
    if(opt->worker==3) return 1;
    unsigned n=shared->len;
    if(opt->worker==2 && n>S1C_COMMIT_N) shared->len=S1C_COMMIT_N;
    job(arg); r->published=shared->ready; shared->len=n;
    return 1;
}
int micro_wait(void)
{
    out->take[current_owner].waits++;
    return opt->worker==2 || opt->worker==3 ? -1 : 0;
}
extern void fixture_begin(void);
static int equal_words(unsigned a, unsigned b, unsigned len)
{
    const volatile unsigned *lhs=(void*)a,*rhs=(void*)b;
    for(unsigned i=0;i<len/4;i++)if(lhs[i]!=(b?rhs[i]:0u))return 0;
    return 1;
}
static int ring_ok(unsigned live)
{
    unsigned start=A__delay_ring_start, cut=A__delay_lease_exec_end, end=A__delay_ring_end;
    unsigned hot=A__s1_hot_load_end-A__s1_hot_load;
    return end-start==158400u && start==A__s1_hot_start+hot &&
           cut-start==A__delay_lease_load_end-A__s1_hot_load_end &&
           (!opt->copy || equal_words(A__s1_hot_start,A__s1_hot_load,hot)) &&
           equal_words(start,live?A__s1_hot_load_end:0,cut-start) &&
           equal_words(cut,0,end-cut);
}
static float from_raw(unsigned value){return ((word_float){.word=value}).f;}
static unsigned raw(float value){return ((word_float){.f=value}).word;}
static void leaf_test(s1c *s, snapshot *r, unsigned kind, unsigned route)
{
    const signed char *s1c_smap=(const signed char*)A_s1c_smap;
    if(kind==1){s->v[1].stage=0;s->v[3].stage=0;s->v[2].root=-1;}
    if(kind==2) {
        const int kc[]={-2,0,1,2,7,8};
        for(unsigned i=0;i<6;i++) {
            s1c_voice *v=&s->v[i];v->kc=kc[i];v->gate=i%3==0?0.f:i%3==1?.5f:1.f;
            v->ea.prev=i&1?0.f:1.f;v->ef.prev=i&1?1.f:0.f;
            v->ea.mode=i%4;v->ef.mode=(i+1)%4;v->stage=i&1?1:2;
        }
    }
    if(kind==3){s->t[PARAM_LNOISE]=-1.f;s->t[PARAM_LPITCH]=-.5f;s->t[PARAM_LFM]=3.f;s->t[PARAM_FTYPE]=.25f;s->c[s1c_smap[PARAM_I1]]=-.25f;s->c[s1c_smap[PARAM_I2]]=1.875f;}
    if(kind==4) {
        s->c[s1c_smap[PARAM_VOL1]]=s->c[s1c_smap[PARAM_VOL2]]=0.f;
        s->c[s1c_smap[PARAM_SUBV]]=s->c[s1c_smap[PARAM_FMV]]=s->c[s1c_smap[PARAM_NOISEV]]=0.f;
        s->c[s1c_smap[PARAM_I1]]=s->c[s1c_smap[PARAM_I2]]=0.f;
        s->c[s1c_smap[PARAM_FMIX]]=from_raw(0x80000000);s->t[PARAM_SUBSQ]=0.f;
        for(unsigned i=0;i<6;i++) {
            s1c_voice *v=&s->v[i];v->kc=8;v->kbal=.5f;v->kkey=1.f;
            v->vamp=1.f;v->ph[0]=v->ph[1]=0;v->ph[2]=0xc0000000u;
            v->ea.mode=v->ef.mode=S1U_E_DEC;v->ea.prev=v->ef.prev=v->gate=1.f;
            v->ea.y=v->ef.y=v->amp=v->fenv=0.f;v->ea.a=v->ef.a=1.f;
        }
    }
    if(kind==5){s->t[PARAM_MONO]=.5f;s->monos=330.f;}
    if(kind==6){s->t[PARAM_FTYPE]=__builtin_nanf("");s->t[PARAM_LFM]=__builtin_nanf("");s->c[s1c_smap[PARAM_I1]]=__builtin_nanf("");s->c[s1c_smap[PARAM_I2]]=__builtin_inff();}
    if(kind==7){
        /* Make the fold observably order-dependent via ordinary BPF history
         * terms. The kernel computes every output; no output is injected. */
        static const float history[]={0.f,1.f,0x1p-25f,-1.f,0x1p-25f,0x1p-25f};
        s->t[PARAM_FTYPE]=1.f;s->c[s1c_smap[PARAM_FMIX]]=1.f;
        for(unsigned i=0;i<6;i++){
            s1c_voice *v=&s->v[i];
            v->kc=8;v->kkey=0.f;v->ka1=1.f;v->ka4=v->ka5=0.f;
            v->bq[0]=0.f;v->bq[1]=-history[i];
        }
    }
    const unsigned first=(route==1||route==2||route==4||route==5)?1:route==3?2:0;
    const int scalar=(route==3||route==4) && kind!=6, roots=route==1;
    unsigned count=kind==6?0:scalar?1:6-first;
    if(kind==8){s->v[1].stage=-1;s->v[2].stage=0;s->v[3].root=-1;s->v[5].root=-2;}
    if(kind==9){for(unsigned j=0;j<6;j++)s->v[j].root=-2;}
    if(kind==1)s->v[4].root=-2; /* The public predicate compares exactly with -1. */
    unsigned selected=0;
    float terms[6];unsigned saved[6];
    for(unsigned j=0;j<6;j++){
        saved[j]=(j&1)?0x7fc01234u+j:0x80000000u+j;
        terms[j]=from_raw(saved[j]);
        if(j<count && (scalar || (s->v[first+j].stage && (!roots || s->v[first+j].root!=-1))))
            selected|=1u<<j;
    }
    float initial=route==0?from_raw(0x80000000):0.125f;
    if(kind==6){
        static const unsigned inputs[]={0,0x80000000,0x3f800000,0xbe000000,0x7f7fffff,0x7f800000,0xff800000,0x7fc12345};
        initial=from_raw(inputs[route]);
    }
    float value=initial;
    fixture_begin();
#if CANDIDATE_BATCH
    typedef float (*batch_fn)(s1c*,s1c_voice*,unsigned,float*,float);
    value=CALL(voice_run_generic,batch_fn)(s,s->v+first,count|(roots?256u:0u)|(scalar?512u:0u),
                                           route==2?terms:0,initial);
#else
    typedef float (*scalar_fn)(s1c*,s1c_voice*);
    scalar_fn fn=CALL(voice_run_generic,scalar_fn);
    for(unsigned j=0;j<count;j++){
        s1c_voice *v=s->v+first+j;
        if(!scalar && (!v->stage || (roots && v->root==-1)))continue;
        float term=fn(s,v);
        if(scalar)value=term;else if(route==2)terms[j]=term;else value+=term;
    }
#endif
    if(kind==4 && scalar && raw(value)!=0x80000000)out->fault|=0x200;
    if((kind==6 || route==2) && raw(value)!=raw(initial))out->fault|=0x400;
    for(unsigned j=0;j<6;j++)
        if((route!=2 || !(selected&(1u<<j))) && raw(terms[j])!=saved[j])out->fault|=0x800;
    copy_bytes(r->pcm,&value,4);
    copy_bytes(r->pcm+1,terms,sizeof(terms));
    copy_bytes(r->pcm+7,&selected,4);
}
static void worker_terms(s1c *s, snapshot *r)
{
    CALL(s1c_split_enable,void(*)(void*,unsigned))(shared,sizeof *shared);
    shared->len=16;shared->ready=shared->released=0;
    copy_bytes(&shared->copy,s,sizeof *s);
    s1c_voice *v=shared->copy.v+DNBOX_S1_SPLIT_START;
    v[0].stage=0;v[1].stage=-1;v[1].root=-1;v[2].root=-2;
    if(shared->copy.prepared_voice.active)out->fault|=0x8000;
    for(unsigned f=0;f<16;f++)for(unsigned j=0;j<S1C_SPLIT_UPPER;j++)
        shared->tile[f/8].term[f%8][j]=from_raw(0x7fc12000u+f*8+j);
    fixture_begin();
    CALL(split_upper,void(*)(unsigned))(0);
    if(shared->ready!=16 || shared->released)out->fault|=0x10000;
    for(unsigned f=0;f<16;f++)for(unsigned j=0;j<S1C_SPLIT_UPPER;j++){
        int unchanged=raw(shared->tile[f/8].term[f%8][j])==(0x7fc12000u+f*8+j);
        if(unchanged!=(j==0))out->fault|=0x20000;
    }
    r->pcm[0]=from_raw(shared->ready);r->pcm[1]=from_raw(shared->released);
    copy_bytes(s,&shared->copy,sizeof *s);
}
void fixture(void)
{
    copy_bytes((void*)A__rt_start,(void*)A__rt_load,A__rt_end-A__rt_start);
    copy_bytes((void*)A__data_start,(void*)A__data_load,A__data_end-A__data_start);
    if(opt->copy) copy_bytes((void*)A__s1_hot_start,(void*)A__s1_hot_load,
        A__delay_lease_load_end-A__s1_hot_load);
    *(volatile unsigned*)A_s1_hot_delta=opt->copy?A__s1_hot_start-A__s1_hot_load:0;
    *(volatile unsigned*)A_fm1_delay_code_delta=opt->copy?A__s1_hot_start-A__s1_hot_load:0;
    if(!ring_ok(opt->copy!=0))out->fault|=0x10;
    if(opt->copy==1){
        CALL(fm1_delay_lease_end,void(*)(void))();
        if(*(volatile unsigned*)A_fm1_delay_code_delta!=0)out->fault|=0x20;
    }
    if(!ring_ok(opt->copy==2))out->fault|=0x40;
    const signed char *s1c_smap=(const signed char*)A_s1c_smap;
    const unsigned char *smid=(const unsigned char*)A_s1c_smid;
    static const unsigned phases[]={0,1,0x07ffffe0,0x08000000,0x08000020,0x20000000,
                                   0x7fffff80,0x80000000,0xf7ffff00,0xf8000000,0xf8000100,0xffffffff};
    static const unsigned positions[]={0x3eaaaaaa,0x3eaaaaab,0x3f2aaaaa,0x3f2aaaab};
    for(unsigned a=0;a<2;a++) {
        s1_dry_part *p=owners+a; s1c *s=&p->e;
        CALL(s1_part_init,void(*)(s1_dry_part*))(p);
        CALL(s1_part_bind,void(*)(s1_dry_part*,void*))(p,areas[a]);
        if(opt->shape==4) {
            float warm[32];
            CALL(s1_part_render,void(*)(s1_dry_part*,float*,float*,unsigned))(p,warm,warm+16,16);
            continue;
        }
        for(unsigned i=0;i<150;i++)
            CALL(s1c_set,void(*)(s1c*,unsigned,float))(s,i,(word_float){.word=targets[i]}.f);
        s->t[PARAM_MONO]=0; s->mono_prev=0; s->port_c2=0; s->t[PARAM_BLE]=1;
        s->t[PARAM_I1]=(word_float){.word=positions[a]}.f;
        s->t[PARAM_I2]=(word_float){.word=positions[a+2]}.f;
        for(unsigned i=0;i<46;i++) s->c[i]=s->t[smid[i]];
        for(unsigned i=0;i<6;i++)
            CALL(s1_part_note,int(*)(s1_dry_part*,unsigned,unsigned))(p,45+3*i+a,96+i);
    }
    for(unsigned a=0;a<2;a++) {
        s1c *s=&owners[a].e; snapshot *r=&out->take[a]; current_owner=a;
        if(opt->shape!=4 && opt->shape!=8)for(unsigned i=0;i<6;i++) {
            s->v[i].ph[0]=phases[2*i+a]; s->v[i].ph[1]=phases[11-2*i-a];
            s->v[i].kc=4;
            for(unsigned j=0;j<2;j++){s->v[i].osc_dt[j]=0.03125f;s->v[i].osc_step[j]=0x08000000u;}
        }
        unsigned n=16;
        if(opt->shape==1 || opt->shape==2) {
            s->port_c2=0.5f;
            s->t[opt->shape==1?PARAM_I1:PARAM_I2]=a?0.191f:0.897f;
        }
        if(opt->shape==3) {
            s->t[PARAM_I1]=s->c[s1c_smap[PARAM_I1]]=(word_float){.word=0x7fc00001u}.f;
            s->t[PARAM_I2]=s->c[s1c_smap[PARAM_I2]]=(word_float){.word=0x7f800000u}.f;
            s->t[PARAM_FTYPE]=(word_float){.word=0x7fc00000u}.f;
            n=0;
        }
        if(opt->shape==11)worker_terms(s,r);
        else if(opt->shape==8)leaf_test(s,r,opt->worker,opt->alias);
        else {
        if(opt->shape==9 || opt->shape==10){
            n=1;
            if(opt->shape==9){s->t[PARAM_MONO]=0.5f;s->monos=330.f;}
        }
        CALL(s1c_split_enable,void(*)(void*,unsigned))(opt->worker?shared:0,opt->worker?sizeof(*shared):0);
        float *right=r->pcm+(opt->alias==1?0:opt->alias==2?1:17);
        if(!n)copy_bytes(&r->state,s,sizeof(*s));
        fixture_begin();
        CALL(s1_part_render,void(*)(s1_dry_part*,float*,float*,unsigned))(owners+a,r->pcm,right,n);
        if(!n && (!equal_words((unsigned)&r->state,(unsigned)s,sizeof(*s)) ||
                  !equal_words((unsigned)r->pcm,0,sizeof(r->pcm))))out->fault|=0x2000;
        }
        if(opt->shape==9){
            if(s->mono_prev!=0)out->fault|=0x1000;
            for(unsigned i=0;i<6;i++)if(s->v[i].stage || s->v[i].root!=-1)out->fault|=0x1000;
        }
        copy_bytes(&r->state,s,sizeof(*s));
        s1c *state=&r->state; state->rv.off=0;state->rv.m=state->rv.e=0;state->rv.st=0;
        state->wid.buf=0;state->wid.len=0;state->pool=state->dly_spare=0;
        for(unsigned i=0;i<4;i++){state->dl[i].buf=0;state->dl[i].m=state->dl[i].ex=0;}
        copy_bytes(r->widen,owners[a].wbuf,sizeof(r->widen));
        copy_bytes(r->arena,areas[a],sizeof(r->arena));
        copy_bytes(r->tile,shared->tile,sizeof(r->tile));
        unsigned expected=(n && opt->shape==0 && opt->worker)?1:0;
        unsigned frames=expected?(opt->worker==1?16:opt->worker==2?8:0):0;
        if(r->launch!=expected || r->published!=frames || r->wrong_callback ||
           r->waits!=(expected && opt->worker!=4))out->fault|=1u<<a;
        if(n && opt->shape!=4 && opt->shape!=8 && opt->shape!=9 && opt->shape!=10 && opt->shape!=11) {unsigned nz=0;for(unsigned i=0;i<34;i++)nz|=((word_float){.f=r->pcm[i]}).word&0x7fffffff;
               if(!nz)out->fault|=4u<<a;}
        out->cases++;
    }
    if(!ring_ok(opt->copy==2))out->fault|=0x80;
    out->words=sizeof(*out)/4;
    out->done=0x534f4e45u;
}
