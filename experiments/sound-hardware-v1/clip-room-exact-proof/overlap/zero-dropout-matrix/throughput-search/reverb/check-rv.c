#include <assert.h>
#include <setjmp.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "fxbus.h"
#include "fxbus.c"   /* observe controlled availability at simulated sync boundaries only */
void control_fxbus_process_st(fxbus_t *, const float *, const float *, const float *, const float *, float *, float *, int);
static fxbus_t a,b;
static int16_t a_mem[1024],b_mem[1024];
static float x[4][256],oa[2][256],ob[2][256],t[3][256];
static jmp_buf fault;
static int trial,running,sync_count;
static unsigned launched,safe_completed,safe_faulted,refused;
static void (*run)(uint32_t);
static uint32_t arg;
void plat_cpu2_sync(void)
{
    if(running && trial==2) {
        if(++sync_count==1) rv_tail.ready=16;
        else longjmp(fault,1);
    }
}
int plat_cpu2_run(void (*f)(uint32_t),uint32_t a)
{
    ++launched;
    if(trial==3){++refused;return 0;}
    run=f;arg=a;return 1;
}
int plat_cpu2_wait(void)
{
    sync_count=0;
    if(setjmp(fault)) { running=0; ++safe_faulted; return -1; }
    running=1; run(arg); running=0; ++safe_completed;
    if(trial==1) return -1;  /* all terms written, delayed final mailbox failure */
    return 0;
}
static unsigned r=0xacc7bca5u;
static unsigned rnd(void){r^=r<<13;r^=r>>17;r^=r<<5;return r;}
static float sample(void){return ((int)(rnd()&4095u)-2048)*(1.f/2048.f);}
int main(void)
{
    unsigned frames=0,blocks=0;
    for(unsigned c=0;c<64;c++) {
        memset(a_mem,0,sizeof a_mem);memset(b_mem,0,sizeof b_mem);
        memset(&a,0,sizeof a);memset(&b,0,sizeof b);
        fxbus_init(&a,a_mem,1024);fxbus_init(&b,b_mem,1024);
        for(unsigned j=0;j<257;j++) {
            unsigned n=j%7==0 ? 256 : ((rnd()&255)+1);
            if(j%7==0) {
                int p=rnd()%FX_NPARAMS, v=rnd()%128;
                fxbus_set(&a,p,v);fxbus_set(&b,p,v);
            }
            if(j%11==0) a.muted=b.muted=(uint8_t)(rnd()&7u);
            if(j%13==0) {float bpm=60.f+rnd()%101;fxbus_set_bpm(&a,bpm);fxbus_set_bpm(&b,bpm);}
            for(unsigned i=0;i<n;i++) {
                x[0][i]=j%3 ? sample() : (i&1 ? -0.0f : 0.0f);
                x[1][i]=j%4 ? sample() : (i&1 ? 0.0f : -0.0f);
                x[2][i]=j<190 && j%3 ? sample() : 0.0f;
                x[3][i]=j<180 && j%5 ? sample() : 0.0f;
            }
            trial=(j+c)%4;
            control_fxbus_process_st(&a,x[0],x[1],x[2],x[3],oa[0],oa[1],n);
            fxbus_process_st_rv_tail(&b,x[0],x[1],x[2],x[3],ob[0],ob[1],n,t[0],t[1],t[2]);
            int16_t *hold=b.dbuf;b.dbuf=a.dbuf;
            if(memcmp(&a,&b,sizeof a)||memcmp(a_mem,b_mem,sizeof a_mem)||
               memcmp(oa[0],ob[0],n*sizeof(float))||memcmp(oa[1],ob[1],n*sizeof(float))){
                fprintf(stderr,"mismatch: case %u block %u length %u mode %d\n",c,j,n,trial);return 1;
            }
            b.dbuf=hold;frames+=n;blocks++;
        }
    }
    assert(launched && safe_completed && safe_faulted && refused && safe_completed+safe_faulted+refused==launched);
    printf("%u blocks, %u frames exact stereo and full persistent state; %u launches, %u completed, %u aborted, %u refused\n",
          blocks,frames,launched,safe_completed,safe_faulted,refused);
}
