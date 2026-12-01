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
    float pcm[180];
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
static float linked_scalar(s1c *s, s1c_voice *v)
{
#if CANDIDATE_BATCH
    typedef float (*fn)(s1c*,s1c_voice*,unsigned,float*,float);
    return CALL(voice_run_generic,fn)(s,v,513u,0,0.f);
#else
    typedef float (*fn)(s1c*,s1c_voice*);
    return CALL(voice_run_generic,fn)(s,v);
#endif
}
_Static_assert(__builtin_offsetof(s1c_voice,fenv)==12, "watch location");
static void linked_steps(s1c *s,snapshot *r,unsigned owner,unsigned kind)
{
    typedef float (*leaf)(s1c*,s1c_voice*);
    leaf run=linked_scalar;
    const signed char *s1c_smap=(const signed char*)A_s1c_smap;
    const int initial[6]={1,2,8,0,-2,7};
    const float filters[4]={.75f,1.75f,2.75f,-1.75f};
    s->t[PARAM_MONO]=owner?.5f:0.f;s->monos=330.f;
    s->t[PARAM_FTYPE]=filters[kind];
    s->t[PARAM_LCUT]=s->t[PARAM_LFENV]=0.f;
    s->c[s1c_smap[PARAM_CUT]]=6000.f;s->c[s1c_smap[PARAM_FENV]]=.875f;
    for(unsigned i=0;i<6;i++){
        s1c_voice *v=&s->v[i];v->kc=initial[i];
        v->stage=(i&1)?1:2;
        v->gate=v->ea.prev=v->ef.prev=(i&1)?1.f:0.f;
        v->ea.mode=v->ef.mode=(i&1)?S1U_E_DEC:S1U_E_REL;
        v->ea.a=v->ef.a=.875f;v->ea.y=v->amp=.25f;
        v->ef.y=.5f;v->fenv=-7.f;
    }
    fixture_begin();
    unsigned pos=0;
    if(opt->alias==1){
        s->v[0].kc=8;
        r->pcm[pos++]=run(s,&s->v[0]);r->pcm[pos++]=s->v[0].fenv;
        s->v[0].kc=1;
        r->pcm[pos++]=run(s,&s->v[0]);r->pcm[pos++]=s->v[0].fenv;
    }else for(unsigned frame=0;frame<9;frame++)for(unsigned i=0;i<6;i++){
        r->pcm[pos++]=run(s,s->v+i);r->pcm[pos++]=s->v[i].fenv;
    }

}
static void linked_prepared(s1c *s,snapshot *r,unsigned kind,unsigned variant)
{
    const signed char *map=(const signed char*)A_s1c_smap;
    typedef float (*leaf)(s1c*,s1c_voice*);
    leaf generic=linked_scalar,prepared=CALL(voice_run_prepared_edge,leaf);
    typedef int (*prep)(s1c*,float,float,unsigned);
    prep admit=CALL(prepare_voice,prep);
    const unsigned ids[]={PARAM_MONO,PARAM_FTYPE,PARAM_BLE,PARAM_SUBSQ,PARAM_LPITCH,PARAM_LFM,PARAM_LCUT,PARAM_LDET,PARAM_LMIX,PARAM_LRES,PARAM_LFENV,PARAM_LNOISE,PARAM_LDEC,PARAM_KTRK,
        PARAM_I1,PARAM_I2,PARAM_SEMI1,PARAM_SEMI2,PARAM_BAL,PARAM_VOL1,PARAM_VOL2,PARAM_SUBV,PARAM_FMV,PARAM_FMA,PARAM_NOISEV,PARAM_CUT,PARAM_RES,PARAM_FMIX,PARAM_FENV,
        PARAM_L1I,PARAM_L1A,PARAM_L1R,PARAM_L2I,PARAM_L2A,PARAM_L2R,PARAM_AA,PARAM_AD,PARAM_AS,PARAM_AR,PARAM_FA,PARAM_FD,PARAM_FS,PARAM_FR,PARAM_DET2,PARAM_PITCH_SCALE};
    const float values[]={0,0,0,0,1,3,3,0,0,0,0,0,0,0,
        .8f,.9f,12,-12,.25f,.5f,.5f,.125f,.25f,2.f,.01f,500.f,.125f,1.f,.5f,
        1,.5f,1,0,0,0,.25f,.5f,.75f,.5f,.25f,.25f,.75f,.5f,.125f,1};
    _Static_assert(sizeof ids/sizeof *ids==sizeof values/sizeof *values,"fixture controls");
    for(unsigned i=0;i<sizeof ids/sizeof *ids;i++){unsigned id=ids[i];s->t[id]=values[i];if(map[id]>=0)s->c[map[id]]=values[i];}
    s->monos=330.f;s->mono_prev=0;s->port_c2=0;s->lfo_c2=1;
    s->lfo[0]=(s1u_lfo){.ph=.25f,.sm=-1,.o01=0,.o10=.5f};
    s->lfo[1]=(s1u_lfo){.ph=.25f,.sm=0,.o01=0,.o10=1};
    for(unsigned i=0;i<6;i++) {
        s1c_voice *v=s->v+i;v->freq=220.f+5.f*i;v->stage=1;v->gate=1;v->root=48+i;
        v->ea.prev=v->ef.prev=1;v->ea.mode=v->ef.mode=S1U_E_DEC;
        v->ea.y=v->ef.y=v->amp=v->fenv=.25f;v->ea.a=v->ef.a=.9995f;
        v->kbal=.25f;v->kc=1;
    }
    if(!admit(s,1.f,0.f,16) || s->prepared_voice.active!=2 ||
       s->prepared_voice.late_fold_frames!=16 || s->prepared_voice.kr16!=1){out->fault|=256;return;}
    s1c_voice *v=s->v;
    if(variant==0){
        v->fold_stage=0;v->folded_pole=0;v->kc=1;
        if(kind==1){v->ea.mode=v->ef.mode=S1U_E_ATK;v->ea.y=v->ef.y=v->amp=v->fenv=.984375f;v->ea.a=v->ef.a=.5f;}
        if(kind==2){v->stage=2;v->gate=v->ea.prev=v->ef.prev=0;v->ea.mode=v->ef.mode=S1U_E_REL;}
        if(kind==3)v->freq=451;
        if(kind==4)v->ef.a=.998f;
        if(kind==5)s->prepared_voice.late_fold_frames=0;
        if(kind==6)v->freq=513;
        /* Prepared paths do not cast the global type. */
        s->t[PARAM_MONO]=((word_float){.word=0x7fc12345}).f;
        s->t[PARAM_FTYPE]=((word_float){.word=0x7fc23456}).f;
        fixture_begin();r->pcm[0]=prepared(s,v);r->pcm[1]=v->fenv;
        const unsigned late=(kind==0||kind==1||kind==3||kind==4);
        if(v->kc!=(kind<2?16:8) || v->fold_stage!=(int)late)out->fault|=512;
        if(kind==1 && (((word_float){.f=v->fenv}).word!=0x3f7e0000u || v->ef.mode!=S1U_E_DEC))out->fault|=1024;
    }else if(variant==1){
        const int initial[]={1,2,8,0,-2,7},modes[]={0,1,2,0,1,2};
        const float ft[]={1,2,0,0,-1,0};
        s->prepared_voice.late_fold_frames=0;s->prepared_voice.kr16=0;
        for(unsigned j=0;j<6;j++)s->v[j].kc=initial[j];
        fixture_begin();unsigned pos=0;
        for(unsigned f=0;f<9;f++)for(unsigned j=0;j<6;j++){
            if(modes[j]==2){s->t[PARAM_MONO]=((word_float){.word=0x7fc12345}).f;s->t[PARAM_FTYPE]=((word_float){.word=0x7fc23456}).f;}
            else{s->t[PARAM_MONO]=modes[j]==1?.5f:-.5f;s->t[PARAM_FTYPE]=ft[j];}
            r->pcm[pos++]=(modes[j]==2?prepared:generic)(s,s->v+j);r->pcm[pos++]=s->v[j].fenv;
        }
    }else if(variant==3){
        CALL(s1c_split_enable,void(*)(void*,unsigned))(shared,sizeof *shared);
        fixture_begin();
        CALL(s1c_render,void(*)(s1c*,float*,float*,unsigned))(s,r->pcm,r->pcm+17,16);
    }else{
        const unsigned words[]={0,0x80000000,0x3f000000,0xbf000000,0x7f800000,0xff800000,0x7fc12345};
        s->prepared_voice.late_fold_frames=0;s->prepared_voice.kr16=0;
        fixture_begin();
        for(unsigned j=0;j<7;j++){
            s->t[PARAM_MONO]=((word_float){.word=words[j]}).f;s->t[PARAM_FTYPE]=1.f;
            v->kc=1;v->ea.mode=v->ef.mode=j&1?S1U_E_ATK:S1U_E_DEC;
            v->ea.y=v->ef.y=v->amp=v->fenv=j&1?.984375f:.25f;v->ea.a=v->ef.a=.5f;
            r->pcm[2*j]=generic(s,v);r->pcm[2*j+1]=v->fenv;
            unsigned want=j&1?0x3f7e0000u:0x3f000000u;
            if(((word_float){.f=v->fenv}).word!=want || v->ef.mode!=S1U_E_DEC)out->fault|=2048;
        }
    }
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
    const signed char *s1c_smap=(void*)A_s1c_smap;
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
        if(opt->shape!=4)for(unsigned i=0;i<6;i++) {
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
        if(opt->shape==9)linked_prepared(s,r,opt->worker,opt->alias);
        else if(opt->shape==8)linked_steps(s,r,a,opt->worker);
        else {
        CALL(s1c_split_enable,void(*)(void*,unsigned))(opt->worker?shared:0,opt->worker?sizeof(*shared):0);
        float *right=r->pcm+(opt->alias==1?0:opt->alias==2?1:17);
        fixture_begin();
        CALL(s1_part_render,void(*)(s1_dry_part*,float*,float*,unsigned))(owners+a,r->pcm,right,n);
        }
        copy_bytes(&r->state,s,sizeof(*s));
        s1c *state=&r->state; state->rv.off=0;state->rv.m=state->rv.e=0;state->rv.st=0;
        state->wid.buf=0;state->wid.len=0;state->pool=state->dly_spare=0;
        for(unsigned i=0;i<4;i++){state->dl[i].buf=0;state->dl[i].m=state->dl[i].ex=0;}
        copy_bytes(r->widen,owners[a].wbuf,sizeof(r->widen));
        copy_bytes(r->arena,areas[a],sizeof(r->arena));
        copy_bytes(r->tile,shared->tile,sizeof(r->tile));
        unsigned expected=(n && (opt->shape==0 || (opt->shape==9 && opt->alias==3)) && opt->worker)?1:0;
        unsigned frames=expected?(opt->worker==1?16:opt->worker==2?8:0):0;
        if(r->launch!=expected || r->published!=frames || r->wrong_callback ||
           r->waits!=(expected && opt->worker!=4))out->fault|=1u<<a;
        if(n && opt->shape!=4 && opt->shape!=8) {unsigned nz=0;for(unsigned i=0;i<34;i++)nz|=((word_float){.f=r->pcm[i]}).word&0x7fffffff;
               if(!nz)out->fault|=4u<<a;}
        out->cases++;
    }
    if(!ring_ok(opt->copy==2))out->fault|=0x80;
    out->words=sizeof(*out)/4;
    out->done=0x534f4e45u;
}
