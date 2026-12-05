#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define S1_GENERIC_CODE(x)
#include "osc-body.inc"
static float oracle(int k,float f,float t,float dt) {
  const float b=blep(t,dt), y=shape(k,t,dt,1,b);
  return f>0.0f ? y+f*(shape(k+1,t,dt,1,b)-y):y;
}
extern unsigned s1c_blep_kind12_ticks;
static unsigned runs;
static void check(float t,float dt,float f) {
 for (int k=1;k<=2;k++) {
  const float a=oracle(k,f,t,dt), b=shape_morph(k,f,t,dt);
  if(memcmp(&a,&b,4)){fprintf(stderr,"%d f=%a t=%a dt=%a want=%a got=%a\n",k,f,t,dt,a,b);exit(1);}
  ++runs;
 }
}
int main(void) {
 uint32_t v=0x9e3779b9;
 for(unsigned i=0;i<2000000;i++){
  v=v*1664525u+1013904223u; float t=(float)v*0x1p-32f;
  v=v*1664525u+1013904223u; float dt=(float)v*(i%9==0?0x1p-34f:0x1p-36f);
  v=v*1664525u+1013904223u; float f=i%13==0?1.0f:i%17==0?0.0f:i%19==0?-1.0f:(float)v*0x1p-32f;
  check(t,dt,f);
 }
 float phases[]={0,.0625f,.125f,.1875f,.3125f,.4375f,.5f,.5625f,.75f,.9375f,1};
 float steps[]={-0.0f,0.0f,0x1p-32f,0x1p-16f,0.003f,0.016f,nextafterf(.0625f,0),.0625f,nextafterf(.0625f,1),.125f,.25f};
 float fs[]={-1,0,0x1p-24f,.1f,.5f,.875f,1};
 for(unsigned i=0;i<sizeof phases/sizeof *phases;i++) for(unsigned j=0;j<sizeof steps/sizeof *steps;j++) for(unsigned m=0;m<sizeof fs/sizeof *fs;m++) {
  float down=phases[i],up=phases[i]; check(up,steps[j],fs[m]);
  for(int n=0;n<64;n++) {down=nextafterf(down,-1);up=nextafterf(up,2);check(down,steps[j],fs[m]);check(up,steps[j],fs[m]);}
 }
 if(!s1c_blep_kind12_ticks || s1c_blep_kind12_ticks>=runs)return 2;
 printf("%u exact comparisons; %u small-step admissions\n",runs,s1c_blep_kind12_ticks);
}
