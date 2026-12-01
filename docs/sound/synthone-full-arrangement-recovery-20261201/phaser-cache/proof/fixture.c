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
    float pcm[1100];
    s1c state;
    uint16_t widen[S1C_WAP_WORDS];
    unsigned char arena[S1C_ARENA_BYTES];
    s1c_commit_tile tile[2];
} snapshot;
typedef struct { unsigned done, words, cases, fault; snapshot take[2]; } report;
#define out ((report *)0x01c80000)
#define active (*(volatile unsigned *)0x01cbfff0)
typedef char output_fits[(sizeof(report) < 0x3fff0 && sizeof(report)%4==0)?1:-1];
typedef char shared_fits[(sizeof(*shared)<0x10000 && 2*sizeof(*owners)<0x10000 && 2*S1C_ARENA_BYTES<0x10000)?1:-1];
static void copy_bytes(void *dest, const void *src, unsigned len)
{
    unsigned char *d=dest; const unsigned char *s=src;
    while(len--) *d++=*s++;
}
static unsigned relocated(unsigned p)
{
    if(opt->copy && p>=A__s1_hot_load && p<(opt->copy==2?A__delay_lease_load_end:A__s1_hot_load_end))
        return p+A__s1_hot_start-A__s1_hot_load;
    return p;
}
#define CALL(name,type) ((type)relocated(A_##name))
int micro_run(void (*job)(uint32_t),uint32_t arg)
{
    snapshot *r=&out->take[active]; r->launch++;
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
    out->take[active].waits++;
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
static void direct_phaser(s1c *s,snapshot *r,unsigned owner)
{
    typedef void (*public_fn)(s1u_phaser*,float*,float*,float,float,float,float,float);
    typedef void (*cached_fn)(s1u_phaser*,float*,float*,float,float,float,float,float,float*);
    public_fn public_entry=CALL(s1u_phaser_run,public_fn);
#if CANDIDATE_CACHE
    cached_fn cache_entry=CALL(s1u_phaser_run_cached,cached_fn);
#endif
    typedef char assert_phaser_size[(sizeof(s1u_phaser)==108)?1:-1];
    unsigned pos=0;
    s->ph.ph=owner?2.25f:-.875f;
    fixture_begin();
    for(unsigned sign=0;sign<2;sign++){
        float mix=from_raw(sign<<31),poison=from_raw(0x7fc12345u);
        float *bad=(float*)1;
#if CANDIDATE_CACHE
        if(opt->shape!=19)cache_entry((s1u_phaser*)1,bad,bad,mix,poison,poison,poison,poison,opt->shape==20?bad:0);
        else
#endif
        public_entry((s1u_phaser*)1,bad,bad,mix,poison,poison,poison,poison);
    }
    for(unsigned block=0;block<2;++block){
        float width=block?423.9484558f:315.9954529f,sr=block?48000.f:44100.f;
        float coeff[2]={-1.f,from_raw(0x7fc54321u)};
        float g=CALL(fm_expf,float(*)(float))(-3.14159f*width/sr);
        float expect[2]={g*g,-2.f*g};
        for(unsigned k=0;k<18;k++){
            float l=(float)((int)k-8)*.042f,rr=.375f-l,*right=owner?&l:&rr;
            float mix=k<2?from_raw(k<<31):.625f,poison=from_raw(0x7fc12345u);
            float a=k<2?poison:(k&1?.75f:-.25f),b=k<2?poison:width;
            float c=k<2?poison:(k&1?-.375f:.125f),d=k<2?poison:sr;
            s1u_phaser before;copy_bytes(&before,&s->ph,sizeof before);
#if CANDIDATE_CACHE
            if(opt->shape!=19)cache_entry(&s->ph,&l,right,mix,a,b,c,d,opt->shape==20?coeff:0);
            else
#endif
            public_entry(&s->ph,&l,right,mix,a,b,c,d);
            if(k<2 && !equal_words((unsigned)&s->ph,(unsigned)&before,sizeof before))out->fault|=256;
            if(opt->shape==20){
                if(k<2 && (raw(coeff[0])!=0xbf800000u || raw(coeff[1])!=0x7fc54321u))out->fault|=512;
#if CANDIDATE_CACHE
                if(k>=2 && !equal_words((unsigned)coeff,(unsigned)expect,sizeof expect))out->fault|=1024;
#else
                if(k>=2)copy_bytes(coeff,expect,sizeof coeff);
#endif
            }
            copy_bytes(r->pcm+pos,&s->ph,sizeof s->ph);pos+=27;
            r->pcm[pos++]=l;r->pcm[pos++]=rr;
            if(k==2 && opt->shape==20){r->pcm[pos++]=coeff[0];r->pcm[pos++]=coeff[1];}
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
        if(opt->shape>=12){
            s->t[PARAM_PHMIX]=.625f;s->t[PARAM_PHW]=315.9954529f;
            s->t[PARAM_PHRATE]=1.5f;s->t[PARAM_PHFB]=.125f;
        }
        for(unsigned i=0;i<46;i++) s->c[i]=s->t[smid[i]];
        for(unsigned i=0;i<6;i++)
            CALL(s1_part_note,int(*)(s1_dry_part*,unsigned,unsigned))(p,45+3*i+a,96+i);
    }
    for(unsigned a=0;a<2;a++) {
        s1c *s=&owners[a].e; snapshot *r=&out->take[a]; active=a;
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
        if(opt->shape==13 || opt->shape==14){
            s->port_c2=.5f;s->t[opt->shape==13?PARAM_PHW:PARAM_I1]=opt->shape==13?1800.f:.875f;
        }
        if(opt->shape==15)n=257;
        if(opt->shape==18)n=0;
        if(opt->shape>=19)direct_phaser(s,r,a);
        else {
            CALL(s1c_split_enable,void(*)(void*,unsigned))(opt->worker?shared:0,opt->worker?sizeof(*shared):0);
            float *left=r->pcm,*right=left+(opt->alias==1?0:opt->alias==2?1:n+1);
            if(opt->shape==16)left=s->t+PARAM_PHW;
            if(opt->shape==17)right=s->t+PARAM_PHW;
            fixture_begin();
            if(opt->shape==18)
                CALL(s1c_render,void(*)(s1c*,float*,float*,unsigned))(s,left,right,n);
            else CALL(s1_part_render,void(*)(s1_dry_part*,float*,float*,unsigned))(owners+a,left,right,n);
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
        if(n && opt->shape!=4 && opt->shape!=8 && opt->shape!=9 && opt->shape!=10) {unsigned nz=0;for(unsigned i=0;i<34;i++)nz|=((word_float){.f=r->pcm[i]}).word&0x7fffffff;
               if(!nz)out->fault|=4u<<a;}
        out->cases++;
    }
    if(!ring_ok(opt->copy==2))out->fault|=0x80;
    out->words=sizeof(*out)/4;
    out->done=0x534f4e45u;
}
