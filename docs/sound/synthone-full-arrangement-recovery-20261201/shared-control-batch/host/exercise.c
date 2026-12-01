#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static unsigned test_generic_entries;
static unsigned test_worker_entries;
static const void *test_worker_engine;
static unsigned test_scope_active,test_control_entries,test_control_voice[6];
static int32_t test_control_log[64][6];
static unsigned test_capture_flip,test_capture_flips;
static unsigned test_visit_active,test_kernel_visits[6];
static void test_scope_record(int voice,int kc,int mono,int ft,float fenv,int prepared) {
    if(voice<0||voice>=6||test_control_entries>=64)abort();
    int32_t *r=test_control_log[test_control_entries++];
    r[0]=voice;r[1]=kc;r[2]=mono;r[3]=ft;memcpy(r+4,&fenv,4);r[5]=prepared;++test_control_voice[voice];
}
#include TEST_ENGINE_SOURCE
#include "app/s1c_part.h"

static _Alignas(8) unsigned char arena[2][S1C_ARENA_BYTES];
static s1_dry_part parts[2];
static FILE *trace;
static unsigned mode, launches, waits, published;
static unsigned char pack[85380];
#if DNBOX_S1_WORK_SPLIT
static s1c_split shared;
void plat_cpu2_sync(void) {}
int plat_cpu2_busy(void) { return 0; }
uint32_t plat_ticks24(void) { return 0; }
int plat_cpu2_wait(void) { ++waits; return (mode==2 || mode==3) ? -1 : 0; }
int plat_cpu2_run(void (*job)(uint32_t), uint32_t arg) {
    ++launches;
    if(mode==4)return 0;
    if(mode==3)return 1;
    unsigned n=shared.len;
    if(mode==2 && n>S1C_COMMIT_N)shared.len=S1C_COMMIT_N;
    if(shared.len>2*S1C_COMMIT_N)abort();
    job(arg); published=shared.ready; shared.len=n;
    return 1;
}
static void peer(unsigned m){mode=m;s1c_split_enable(m ? &shared : NULL,m?sizeof shared:0);launches=waits=published=0;}
#else
static void peer(unsigned m){(void)m;}
#endif
static void emit(const void *ptr,size_t len){if(fwrite(ptr,1,len,trace)!=len)abort();}
static void sample(unsigned owner,unsigned n,unsigned alias){
    s1_dry_part *p=&parts[owner];float lr[66]={0};
    s1c_render(&p->e,lr,alias==1?lr:alias==2?lr+1:lr+33,n);
    emit(lr,sizeof lr);
    s1c state=p->e;
    state.rv.off=NULL;state.rv.m=state.rv.e=NULL;state.rv.st=NULL;
    state.wid.buf=NULL;state.wid.len=NULL;state.pool=state.dly_spare=NULL;
    for(unsigned i=0;i<4;i++){state.dl[i].buf=NULL;state.dl[i].m=state.dl[i].ex=NULL;}
    emit(&state,sizeof state); emit(arena[owner],sizeof arena[owner]);
}
static void setup(unsigned owner,unsigned number){
    memset(&parts[owner],0,sizeof parts[owner]); memset(arena[owner],0,sizeof arena[owner]);
    s1_part_init(&parts[owner]); s1_part_bind(&parts[owner],arena[owner]);
    if(!s1_part_program(&parts[owner],number))abort();
}
static void emit_state(unsigned owner) {
    s1c state=parts[owner].e;
    state.rv.off=NULL;state.rv.m=state.rv.e=NULL;state.rv.st=NULL;
    state.wid.buf=NULL;state.wid.len=NULL;state.pool=state.dly_spare=NULL;
    for(unsigned i=0;i<4;i++){state.dl[i].buf=NULL;state.dl[i].m=state.dl[i].ex=NULL;}
    emit(&state,sizeof state);emit(arena[owner],sizeof arena[owner]);
}
static uint32_t raw(float f){uint32_t u;memcpy(&u,&f,4);return u;}
static float from_raw(uint32_t u){float f;memcpy(&f,&u,4);return f;}
static float test_scalar_generic(s1c *s,s1c_voice *v) {
#if CANDIDATE_BATCH
    return voice_run_generic(s,v,1u|S1_GENERIC_SCALAR,NULL,0.f);
#else
    return voice_run_generic(s,v);
#endif
}
static float run_range(s1c *s,unsigned first,unsigned count,int roots,int scalar,float *terms,float sum) {
#if CANDIDATE_BATCH
    unsigned span=count|(roots?S1_GENERIC_ROOT:0)|(scalar?S1_GENERIC_SCALAR:0);
    return voice_run_generic(s,s->v+first,span,terms,sum);
#else
    if(scalar)return test_scalar_generic(s,s->v+first);
    for(unsigned j=0;j<count;j++) {
        s1c_voice *v=s->v+first+j;
        if(!v->stage||(roots&&v->root==-1))continue;
        float value=test_scalar_generic(s,v);
        if(terms)terms[j]=value;else sum+=value;
    }
    return sum;
#endif
}
static void direct_setup(unsigned owner,unsigned kind) {
    setup(owner,659);peer(0);s1c *s=&parts[owner].e;
    s->t[MONO]=0;s->mono_prev=0;s->port_c2=0;
    for(unsigned i=0;i<46;i++)s->c[i]=s->t[s1c_smid[i]];
    for(unsigned i=0;i<6;i++)s1c_start(s,45+3*i,96+i);
    if(kind==1){s->v[1].stage=0;s->v[3].stage=0;s->v[2].root=-1;}
    if(kind==2) {
        const int kc[]={-2,0,1,2,7,8};
        for(unsigned i=0;i<6;i++) {
            s1c_voice *v=&s->v[i];v->kc=kc[i];v->gate=i%3==0?0.f:i%3==1?.5f:1.f;
            v->ea.prev=i&1?0.f:1.f;v->ef.prev=i&1?1.f:0.f;
            v->ea.mode=i%4;v->ef.mode=(i+1)%4;v->stage=i&1?1:2;
        }
    }
    if(kind==3){s->t[LNOISE]=-1.f;s->t[LPITCH]=-.5f;s->t[LFM]=3.f;s->t[FTYPE]=.25f;s->c[s1c_smap[I1]]=-.25f;s->c[s1c_smap[I2]]=1.875f;}
    if(kind==4) {
        s->c[s1c_smap[VOL1]]=s->c[s1c_smap[VOL2]]=0.f;
        s->c[s1c_smap[SUBV]]=s->c[s1c_smap[FMV]]=s->c[s1c_smap[NOISEV]]=0.f;
        s->c[s1c_smap[I1]]=s->c[s1c_smap[I2]]=0.f;
        s->c[s1c_smap[FMIX]]=from_raw(0x80000000);s->t[SUBSQ]=0.f;
        for(unsigned i=0;i<6;i++) {
            s1c_voice *v=&s->v[i];v->kc=8;v->kbal=.5f;v->kkey=1.f;
            v->vamp=1.f;v->ph[0]=v->ph[1]=0;v->ph[2]=0xc0000000u;
            v->ea.mode=v->ef.mode=E_DEC;v->ea.prev=v->ef.prev=v->gate=1.f;
            v->ea.y=v->ef.y=v->amp=v->fenv=0.f;v->ea.a=v->ef.a=1.f;
        }
    }
    if(kind==5){s->t[MONO]=.5f;s->monos=330.f;}
    if(kind==6){s->t[FTYPE]=__builtin_nanf("");s->t[LFM]=__builtin_nanf("");s->c[s1c_smap[I1]]=__builtin_nanf("");s->c[s1c_smap[I2]]=__builtin_inff();}
    if(kind==7){s->v[2].stage=-1;s->v[2].root=-1;s->v[4].stage=0;}
    if(kind==8){s->v[2].root=-2;s->v[4].stage=-1;s->v[4].root=-2;}
}
static void direct_cases(void) {
    static const unsigned masks[9][5]={
        {63,62,62,4,2},{53,48,52,4,2},{63,62,62,4,2},
        {63,62,62,4,2},{63,62,62,4,2},{63,62,62,4,2},
        {0,0,0,0,0},{47,42,46,4,2},{63,62,62,4,2}};
    for(unsigned owner=0;owner<2;owner++)for(unsigned kind=0;kind<9;kind++)for(unsigned route=0;route<5;route++) {
        direct_setup(owner,kind);s1c *s=&parts[owner].e;
        float terms[6];for(unsigned j=0;j<6;j++)terms[j]=from_raw(j&1?0x7fc01234u+j:0x80000000u+j);
        float before[6];memcpy(before,terms,sizeof terms);
        const unsigned first=route==1||route==2?1:route==3?2:route==4?1:0;
        const int scalar=route>=3&&kind!=6,roots=route==1;
        const unsigned count=kind==6?0:scalar?1:6-first;
        float initial=route==0?from_raw(0x80000000):.125f;
        memset(test_kernel_visits,0,sizeof test_kernel_visits);test_visit_active=1;
        float value=run_range(s,first,count,roots,scalar,route==2?terms:NULL,initial);
        test_visit_active=0;unsigned visited=0;
        for(unsigned j=0;j<6;j++) {
            if(test_kernel_visits[j]>1){fputs("repeated direct kernel entry\n",stderr);exit(12);}
            if(test_kernel_visits[j])visited|=1u<<j;
        }
        if(visited!=masks[kind][route]) {
            fprintf(stderr,"wrong direct kernel-entry mask kind%u route%u got%u expected%u\n",kind,route,visited,masks[kind][route]);exit(12);
        }
        emit(&visited,sizeof visited);
        if(route==2)for(unsigned j=0;j<6;j++) {
            int untouched=j>=count||!s->v[first+j].stage;
            if(untouched&&raw(terms[j])!=raw(before[j]))abort();
        }
        if(kind==6&&(raw(value)!=raw(initial)||memcmp(terms,before,sizeof terms)))abort();
        if(kind==4&&scalar&&raw(value)!=0x80000000u){fprintf(stderr,"signed-zero setup failed: %08x\n",raw(value));abort();}
        emit(&value,sizeof value);emit(terms,sizeof terms);emit_state(owner);
    }
    puts("90 direct ranges: literal visits/dense/holes/mixed-kc-gates/raw-controls/signed-zero/fractional-mono/zero-count/negative-stage/root-below-minus-one");
}
static void scope_reset(void) {
    test_control_entries=0;memset(test_control_voice,0,sizeof test_control_voice);
    memset(test_control_log,0,sizeof test_control_log);test_scope_active=1;
}
static void control_cases(void) {
    const int filter[]={0,1,2,-1},initial[]={1,2,8,0,-2,7};
    const unsigned counts[]={2,1,1,2,2,1};
    const int voices[]={0,3,4,1,5,2,0,3,4},expired[]={0,-1,-3,0,0,0,0,0,0};
    for(unsigned owner=0;owner<2;owner++)for(unsigned kind=0;kind<4;kind++) {
        direct_setup(owner,2);s1c *s=&parts[owner].e;s->t[FTYPE]=(float)filter[kind];
        s->t[MONO]=owner?.5f:0.f;s->monos=330.f;
        scope_reset();s->v[0].kc=8;(void)test_scalar_generic(s,&s->v[0]);
        if(test_control_entries){fputs("held control scope entered\n",stderr);exit(14);}
        s->v[0].kc=1;(void)test_scalar_generic(s,&s->v[0]);
        if(test_control_entries!=1){fputs("expired scope missing\n",stderr);exit(14);}
        test_scope_active=0;emit_state(owner);
        direct_setup(owner,2);s=&parts[owner].e;s->t[FTYPE]=(float)filter[kind];
        s->t[MONO]=owner?.5f:0.f;s->monos=330.f;
        for(unsigned i=0;i<6;i++)s->v[i].kc=initial[i];scope_reset();
        for(unsigned f=0;f<9;f++)for(unsigned i=0;i<6;i++) {
            float value=test_scalar_generic(s,&s->v[i]);emit(&value,sizeof value);
        }
        if(test_control_entries!=9||memcmp(test_control_voice,counts,sizeof counts)) {
            fprintf(stderr,"wrong mixed control schedule: entries=%u counts=%u,%u,%u,%u,%u,%u\n",test_control_entries,test_control_voice[0],test_control_voice[1],test_control_voice[2],test_control_voice[3],test_control_voice[4],test_control_voice[5]);exit(14);
        }
        for(unsigned i=0;i<9;i++)if(test_control_log[i][0]!=voices[i]||test_control_log[i][1]!=expired[i]||test_control_log[i][2]!=(int)owner||test_control_log[i][3]!=filter[kind]) {
            fprintf(stderr,"wrong control arguments/order at %u\n",i);exit(14);
        }
        emit(test_control_log,9*sizeof test_control_log[0]);emit_state(owner);test_scope_active=0;
    }
    puts("control scope: held0 expired1 mixed9; counts2,1,1,2,2,1; both owners and4filter types");
}
#include "shared-cases.inc"
#include "batch-cases.inc"

int main(int argc,char **argv){
    if(argc!=3&&argc!=4)return 1;FILE *in=fopen(argv[1],"rb");trace=fopen(argv[2],"wb");
    if(!in||!trace||fread(pack,1,sizeof pack,in)!=sizeof pack||s1_part_set_pack(pack,sizeof pack)!=906)return 2;
    fclose(in);
    if(argc==4&&!strcmp(argv[3],"--cost")) {
        direct_setup(0,0);test_generic_entries=0;sample(0,1,0);
        printf("six-voice one-frame generic body entries=%u\n",test_generic_entries);
        if(fclose(trace))return 2;
        return test_generic_entries==1?0:10;
    }
    if(argc==4&&!strcmp(argv[3],"--ranges")) { batch_cases();return fclose(trace)!=0; }
    if(argc==4&&!strcmp(argv[3],"--scope")) {
        control_cases();return fclose(trace)!=0;
    }
    if(argc==4&&!strcmp(argv[3],"--shared")) { shared_cases();return fclose(trace)!=0; }
    unsigned hard[]={893,660,289,797,518};
    for(unsigned i=0;i<5;i++){setup(0,hard[i]-1);printf("preset %u LBC %g BCSR %.9g I1 %.9g I2 %.9g\n",hard[i],parts[0].e.t[LBC],parts[0].e.t[BCSR],parts[0].e.t[I1],parts[0].e.t[I2]);}
    for(unsigned i=0;i<=906;i++){
        setup(0,i==906?S1_PART_INIT:i);peer(0);
        for(unsigned j=0;j<6;j++)s1c_start(&parts[0].e,45+3*j,96+j);
        sample(0,17,0);
    }
    for(unsigned m=0;m<5;m++){
        unsigned held[]={893,660};
        for(unsigned a=0;a<2;a++){
            setup(a,held[a]-1);s1c *s=&parts[a].e; s->t[MONO]=0;s->mono_prev=0;
            for(unsigned j=0;j<6;j++)s1c_start(s,45+3*j+a,96+j);
            s->port_c2=0; for(unsigned i=0;i<46;i++)s->c[i]=s->t[s1c_smid[i]];
        }
        for(unsigned a=0;a<2;a++){
            peer(m);sample(a,16,0);
#if DNBOX_S1_WORK_SPLIT
            if((m>0)!=(launches>0) || (m==1 && published!=16) || (m==2 && published!=S1C_COMMIT_N) ||
               (m==3 && published) || (m==4 && waits))abort();
#endif
            printf("worker %u owner %u %u/%u/%u\n",m,a,launches,published,waits);
        }
        for(unsigned turn=0;turn<12;turn++){
            unsigned a=turn&1;s1c *s=&parts[a].e;
            const float positions[]={-.25f,0.f,.33333334f,.6666667f,1.f,1.875f,2.0f,7.5f};
            s->port_c2=.5f;s1c_set(s,I1,positions[turn%8]);s1c_set(s,I2,positions[(turn+1)%8]);
            s1c_set(s,BLE,turn&1);s1c_set(s,FTYPE,turn%3);
            if(turn==4)s1c_stop(s,51);
            if(turn==6){s1c_set(s,MONO,1);s1c_start(s,81,110);}
            if(turn==10){s1c_set(s,MONO,0);s1c_start(s,60,97);}
            peer(m);sample(a,3+turn,turn%3);
        }
    }
    setup(0,892);peer(0);
    s1c *s=&parts[0].e;
    s1c_set(s,AA,.002f);s1c_set(s,FA,.001f);s1c_set(s,AR,.004f);s1c_set(s,FR,.003f);
    static uint16_t spare[S1C_DLY_WORDS]; s1_part_bind_delay_spare(&parts[0],spare);
    s1c_set(s,TSYNC,0);s1c_set(s,PANA,0);s1c_set(s,PHMIX,0);s1c_set(s,DLON,1);s1c_set(s,DLT,.005f);s1c_set(s,DLMIX,.4f);s1c_set(s,DLFB,.4f);
    s1c_set(s,MONO,0);s->port_c2=0;
    for(unsigned i=0;i<46;i++)s->c[i]=s->t[s1c_smid[i]];
    for(unsigned i=0;i<6;i++)s1c_start(s,44+3*i,100);
    unsigned modes[4]={0}, changed_len=0,old_len=0,dirty_seen=0,mixed=0;
    for(unsigned i=0;i<240;i++){
        if(i==60)s1c_start(s,81,110);
        if(i==65)s1c_stop(s,50);
        if(i==70){old_len=(unsigned)s->dl[0].len;s1c_set(s,DLT,.08f);dirty_seen=s->dly_dirty;}
        if(i==150)s1c_stop_all(s);
        sample(0,17,0);
        if(i%60==0 || i==239)emit(spare,sizeof spare);
        if(old_len && old_len!=(unsigned)s->dl[0].len)changed_len=1;
        for(unsigned j=0;j<6;j++)if(s->v[j].stage){++modes[s->v[j].ea.mode];if(s->v[j].ea.mode!=s->v[0].ea.mode)++mixed;}
    }
    if(!modes[E_ATK]||!modes[E_DEC]||!modes[E_REL]||!dirty_seen||!changed_len||!mixed) {
       fprintf(stderr,"uncovered envelope/delay: %u %u %u mixed%u dirty%u moved%u %u/%d\n",modes[E_ATK],modes[E_DEC],modes[E_REL],mixed,dirty_seen,changed_len,old_len,s->dl[0].len);return 3;
    }
    printf("active amp A/D/R %u/%u/%u mixed %u live-retime dirty=%u old=%u final=%d\n",modes[E_ATK],modes[E_DEC],modes[E_REL],mixed,dirty_seen,old_len,s->dl[0].len);
    setup(0,892);peer(0);parts[0].e.t[FTYPE]=__builtin_nanf("");
    parts[0].e.t[I1]=parts[0].e.c[0]=__builtin_nanf("");parts[0].e.t[I2]=parts[0].e.c[1]=__builtin_inff(); sample(0,0,0);
    batch_cases();
    control_cases();
    shared_cases();
    return fclose(trace)!=0;
}
