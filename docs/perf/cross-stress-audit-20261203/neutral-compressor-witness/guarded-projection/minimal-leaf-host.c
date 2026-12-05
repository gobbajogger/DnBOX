#include <stdint.h>
#include <string.h>
#include <assert.h>
#include <stdio.h>
#include "s1u.h"
typedef union {float f; uint32_t u;} FB;
extern uint64_t s1u_comp_pair_advance(float[2][4],float,float,const s1u_cc *);
extern uint64_t s1u_comp_pair_refresh(float[2][4],float,float,const s1u_cc *);
#include "leaf.inc"
int main(void) {
 uint32_t x[]={0,0x80000000,0x3f800000,0xbf800000,0x3f800001,0xff7fffff,1,0x80000001,0x7f800000,0x7fc00000,0x3f000000};
 unsigned n=0;
 const s1u_cc k={.below=1};
 for(unsigned i=0;i<11;i++)for(unsigned j=0;j<11;j++)for(unsigned phase=0;phase<4;phase++) {
  float a[2][4]={{0,0,2,1},{0,0,3,1}},b[2][4];memcpy(b,a,sizeof a);
  for(unsigned h=0;h<19;h++) {
   float l=(FB){.u=x[h==0?i:h==2?j:(h%2?10:0)]}.f,r=(FB){.u=x[h==0?j:h==2?i:(h%2?0:10)]}.f;
   int up=((phase+h)&3)==0; 
   uint64_t A=(up?s1u_comp_pair_refresh:s1u_comp_pair_advance)(a,l,r,&k);
   uint64_t B=(up?nr:na)(b,l,r,&k);
   assert(A==B && memcmp(a,b,sizeof a)==0);n++;
  }
 }
 printf("%u stereo calls exact\n",n);
}
