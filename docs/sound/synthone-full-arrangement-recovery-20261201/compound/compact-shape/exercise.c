#include <stdio.h>
#include <stdlib.h>
#include <string.h>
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
int main(int argc,char **argv){
    if(argc!=3)return 1;FILE *in=fopen(argv[1],"rb");trace=fopen(argv[2],"wb");
    if(!in||!trace||fread(pack,1,sizeof pack,in)!=sizeof pack||s1_part_set_pack(pack,sizeof pack)!=906)return 2;
    fclose(in);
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
    return fclose(trace)!=0;
}
