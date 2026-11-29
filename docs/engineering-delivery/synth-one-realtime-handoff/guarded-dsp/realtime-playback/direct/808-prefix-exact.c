/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include "drum808.h"
static drum808_t a, b;
static float x[4][256], y[4][256];
int main(void) {
 const unsigned prefixes[] = {0, 1, 3, 7};
 unsigned r = 7296;
 for (unsigned mode=0;mode<4;mode++) {
  drum808_init(&a);
  b=a;
  for (unsigned tick=0;tick<6000;tick++) {
   r=r*1664525u+1013904223u;
   unsigned n=1+(r>>24), aud=r&0x7ffu;
   if (tick%29<11) {
    int k=(int)(tick%29);
    float v=(float)((r>>16)&31)/31.f;
    drum808_trigger(&a,k,v);
    drum808_trigger(&b,k,v);
   }
   memset(x,0,sizeof(x));
   memset(y,0,sizeof(y));
   drum808_render_st_lanes(&a,x[0],x[1],x[2],x[3],n,aud,7);
   drum808_render_st_lanes(&a,x[0],x[1],x[2],x[3],n,aud,D8_LANES_ALL^7u);
   if (prefixes[mode]) drum808_render_st_lanes(&b,y[0],y[1],y[2],y[3],n,aud,prefixes[mode]);
   drum808_render_st_lanes(&b,y[0],y[1],y[2],y[3],n,aud,D8_LANES_ALL^prefixes[mode]);
   assert(memcmp(x,y,sizeof x)==0);
   assert(memcmp(&a,&b,sizeof a)==0);
  }
 }
 puts("24,000 four-bus/full-kit spans exact across 0/1/2/3 lane prefixes");
}
