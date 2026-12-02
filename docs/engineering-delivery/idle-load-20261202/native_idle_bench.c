/* Native standalone DSP-only timing, no production callback or hardware IO. */
#include <stdint.h>
#include "dsp/master.h"
#define X0X_DRUM_TABLES_DEFINE
#include "dsp/fxbus.h"
#include "fm1_time.h"
uintptr_t s1_hot_delta;
volatile uintptr_t fm1_delay_code_delta;
int16_t _delay_ring_start[4096];
const char *const x0x_dist_names[8] = {"Off", "Diode", "Clip", "SAT", "BFZ", "PDIST", "Fold", "Crush"};
static master_t m;
static fxbus_t f;
static float dry_l[256], dry_r[256], z[256], l[256], r[256];
extern unsigned char _data_start[], _data_end[], _data_load[], _bss_start[], _bss_end[];
#define CASES 14
#define REPS 128
volatile uint32_t bench_magic;
volatile uint32_t bench_result[CASES][7];
static uint32_t digest(const void *p, unsigned n, uint32_t h) { const unsigned char *b=p; for(unsigned i=0;i<n;++i) h=(h^b[i])*16777619u; return h; }
static void zero(void) { for(unsigned i=0;i<256;++i) l[i]=r[i]=dry_l[i]=dry_r[i]=0; }
static void signal(unsigned n,unsigned phase) {for(unsigned i=0;i<n;++i) {int k=(int)((i+phase)&31u)-16;l[i]=dry_l[i]=k*0.1f;r[i]=dry_r[i]=-k*0.053f;}}
__attribute__((noinline)) static void do_case(unsigned mode,unsigned n) {
 if(mode<=2) master_process_st(&m,l,r,n,1.0f);
 else if(mode<=4) fxbus_process_st(&f,dry_l,dry_r,z,z,l,r,n);
 else {fxbus_process_st(&f,dry_l,dry_r,z,z,l,r,n);master_process_st(&m,l,r,n,1.0f);}
}
void bench_main(void) {
 for(unsigned i=0;_data_start+i<_data_end;++i) _data_start[i]=_data_load[i];
 for(unsigned i=0;_bss_start+i<_bss_end;++i) _bss_start[i]=0;
 fm1_time_init();
 for(unsigned c=0;c<CASES;++c) {
  unsigned n=c&1u?256:24, mode=c/2;
  master_init(&m);fxbus_init(&f,_delay_ring_start,4096);fxbus_set(&f,FX_COMP,64);zero();
  if(mode==1 || mode==2) {
   for(unsigned i=0;i<256;++i){l[i]=1.6f;r[i]=-0.9f;}
   master_process_st(&m,l,r,256,1.0f);
   for(unsigned b=0;b<(mode==1?345u:5168u);++b){zero();master_process_st(&m,l,r,256,1.0f);}
  } else do_case(mode,n);
  uint32_t h=2166136261u, min=~0u,max=0,sum=0;
  for(unsigned rep=0;rep<=REPS;++rep){
   zero(); if(mode==4 || mode==6) signal(n,rep);
   __asm__ volatile("":::"memory");
   uint32_t t=fm1_ticks();do_case(mode,n);uint32_t dt=fm1_ticks()-t;
   if(rep){if(dt<min)min=dt;if(dt>max)max=dt;sum+=dt;}
   h=digest(l,n*sizeof(float),h);h=digest(r,n*sizeof(float),h);
  }
  bench_result[c][0]=min;bench_result[c][1]=max;bench_result[c][2]=sum;bench_result[c][3]=REPS;bench_result[c][4]=h;
  bench_result[c][5]=digest(&m,sizeof m,2166136261u);
  f.dbuf=0;bench_result[c][6]=digest(&f,sizeof f,digest(_delay_ring_start,sizeof _delay_ring_start,2166136261u));
 }
 bench_magic=0x49444c45u;
}
