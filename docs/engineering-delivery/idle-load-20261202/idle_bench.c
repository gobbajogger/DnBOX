/* SPDX-License-Identifier: GPL-3.0-only */
/* Component microbenchmark; host timing, not SMK callback/load timing. */
#define _POSIX_C_SOURCE 200809L
#include <time.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "master.h"
#define X0X_DRUM_TABLES_DEFINE
#include "fxbus.h"
const char *const x0x_dist_names[8] = {"Off", "Diode", "Clip", "SAT", "BFZ", "PDIST", "Fold", "Crush"};
static master_t m;
static fxbus_t fx;
static int16_t delay[88200];
static float l[256],r[256],z[256],o[256],p[256];
static uint64_t ns(void) { struct timespec t; clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t); return (uint64_t)t.tv_sec*1000000000+t.tv_nsec; }
int main(void) {
 for(int trial=0;trial<5;trial++) for(int frame=0;frame<2;frame++) for(int mode=0;mode<3;mode++) {
  int n=frame?256:24; int loops=frame?40000:200000;
  memset(l,0,sizeof l);memset(r,0,sizeof r);
  if(mode<2){
   master_init(&m);
   if(mode==1){for(int i=0;i<256;i++){l[i]=1.6f;r[i]=-0.9f;}master_process_st(&m,l,r,256,1);memset(l,0,sizeof l);memset(r,0,sizeof r);for(int i=0;i<345;i++){master_process_st(&m,l,r,256,1);memset(l,0,sizeof l);memset(r,0,sizeof r);}}
   else master_process_st(&m,l,r,n,1);
   uint64_t t=ns();for(int i=0;i<loops;i++)master_process_st(&m,l,r,n,1);uint64_t d=ns()-t;
   printf("%d,%s,%d,%.3f\n",trial,mode?"master-after-release":"master-cold",n,(double)d/loops);
  }else{
   fxbus_init(&fx,delay,88200);fxbus_set(&fx,FX_COMP,64);fxbus_process_st(&fx,z,z,z,z,o,p,n);
   uint64_t t=ns();for(int i=0;i<loops;i++)fxbus_process_st(&fx,z,z,z,z,o,p,n);uint64_t d=ns()-t;
   printf("%d,glue-enabled-cold,%d,%.3f\n",trial,n,(double)d/loops);
  }
 }
 return 0;
}
