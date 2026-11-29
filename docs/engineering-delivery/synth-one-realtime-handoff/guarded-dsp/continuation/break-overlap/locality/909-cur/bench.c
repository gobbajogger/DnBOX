#define _POSIX_C_SOURCE 200809L
#include "drum909.h"
#include <time.h>
#include <stdio.h>
void ref_drum909_init(drum909_t *);
void ref_drum909_trigger(drum909_t *,int,float);
void ref_drum909_render_st(drum909_t *,float *,float *,float *,float *,int);
static uint64_t ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
static void bench(int ref,int dense){
 static float l[256],r[256],d[256],v[256]; static drum909_t d9;
 void (*init)(drum909_t*)=ref?ref_drum909_init:drum909_init;
 void (*trig)(drum909_t*,int,float)=ref?ref_drum909_trigger:drum909_trigger;
 void (*render)(drum909_t*,float*,float*,float*,float*,int)=ref?ref_drum909_render_st:drum909_render_st;
 init(&d9);
 uint64_t t=ns(),h=0;
 for(int k=0;k<6000;k++){
  if(k%(dense?23:89)==0)trig(&d9,DR_BD,0.85f);
  if(k%(dense?28:79)==0)trig(&d9,DR_SD,0.85f);
  if(k%(dense?19:69)==0)trig(&d9,DR_OH,0.85f);
  render(&d9,l,r,v,d,256);
  h+=(d9.bt[DR_BD].ph+d9.bt[DR_SD].ph+d9.smp[DR_OH-DR_CH].pos);
 }
 printf("%s %s %.1f %llu\n",ref?"base":"fused",dense?"dense":"tails",(ns()-t)/6000.,(unsigned long long)h);
}
int main(void){for(int i=0;i<8;i++)for(int dense=0;dense<2;dense++){bench(i%2,dense);bench(1-i%2,dense);} }
