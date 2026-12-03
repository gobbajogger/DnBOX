#include <assert.h>
#include <fenv.h>
#include <float.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "dsp/s1c/s1c.c"
_Static_assert(FLT_RADIX==2 && FLT_MANT_DIG==24 && FLT_MIN_EXP==-125 &&
               FLT_MAX_EXP==128 && FLT_EVAL_METHOD==0, "binary32 nearest-even proof domain");
#if !DNBOX_DIAG_S1_TAG33_PLAIN || !DNBOX_DIAG_S1_KIND0_TAG || !DNBOX_DIAG_S1_INTEDGE
#error "exact tag proof requires pinned oscillator source"
#endif
static unsigned samples,hits;
static uint32_t raw(float f){return ((s1c_fb){.f=f}).u;}
static float flt(uint32_t u){return ((s1c_fb){.u=u}).f;}
#include "candidate.inc"
static void check(s1c *s,const s1c_voice *v){
 s1c_voice a=*v,b=*v;
 float ref=osc_pair(s,&a,1),out=trial(s,&b,1);
 assert(raw(ref)==raw(out));
 assert(!memcmp(&a,&b,sizeof a));
 ++samples;
}
static void setup(s1c *s,s1c_voice *v){
 memset(s,0,sizeof *s);memset(v,0,sizeof *v);
 s->prepared_voice.osc_kind[0]=3;s->prepared_voice.osc_kind[1]=5;
 s->prepared_voice.osc_frac[0]=0.2591013908f;
 s->prepared_voice.osc_frac[1]=0.8833901882f;
 s->c[s1c_smap[VOL1]]=0.7999621f;s->c[s1c_smap[VOL2]]=0.7999621f;
 v->vamp=0.4801290035f;v->kbal=1.0f;
 v->osc_dt[0]=v->osc_dt[1]=0x1p-7f;
 for(unsigned i=0;i<2;++i)v->osc_step[i]=ph_inc_bounded(v->osc_dt[i]);
 v->ph[0]=0x08000000; v->ph[1]=0xA0000000;
}
static void negative_zero(s1c *s,s1c_voice *v){
 s->c[s1c_smap[VOL2]]=-0.f;
 s1c_voice q=*v;
 assert(raw(osc_pair(s,&q,1))==0x80000000u);
 check(s,v); /* Mutating VOL2 proof to always true flips exact sign. */
}
static uint32_t rng=1234567;
static uint32_t random32(void){return rng=rng*1664525u+1013904223u;}
int main(void){
 assert(fegetround()==FE_TONEAREST);
 static s1c synth;
 s1c *s=&synth;
 s1c_voice v;
 setup(s,&v);
 negative_zero(s,&v);
 setup(s,&v);
 const uint32_t phases[]={0,0x8ffffffe,0x8fffffff,0x90000000,0x90000001,0x90000002,
                         0xa0000000,0xdffffffe,0xdfffffff,0xe0000000,0xe0000001,UINT32_MAX};
 const float scales[]={-0.f,0.f,0x1p-149f,0x1p-126f,0x1.fffffep-9f,0x1p-8f,0.5f,1.f};
 const float frac[]={-0.f,0.f,0x1p-149f,0x1p-126f,0.5f,0.8833901882f,0x1.fffffep-1f,1.f};
 const float steps[]={0.f,0x1p-149f,0x1p-126f,0x1p-7f,0x1p-4f,0x1.000002p-4f};
 for(unsigned i=0;i<sizeof phases/sizeof *phases;++i)
 for(unsigned j=0;j<sizeof scales/sizeof *scales;++j)
 for(unsigned k=0;k<sizeof frac/sizeof *frac;++k)
 for(unsigned l=0;l<sizeof steps/sizeof *steps;++l) {
   v.ph[1]=phases[i];v.vamp=scales[j];s->prepared_voice.osc_frac[1]=frac[k];
   v.osc_dt[1]=steps[l];v.osc_step[1]=ph_inc_bounded(steps[l]);
   s->c[s1c_smap[VOL2]]=scales[(i+j)%8];
   check(s,&v);
 }
 setup(s,&v);
 unsigned positive=hits;
 for(unsigned i=0;i<150000u;i++){
  v.ph[0]=random32();v.ph[1]=random32();
  v.kbal=i%4?1.0f:0x1.fffffep-1f;
  v.osc_dt[0]=((float)(random32()>>16)+1.0f)*0x1p-17f;
  v.osc_dt[1]=(float)(random32()>>16)*0x1p-20f;
  v.osc_step[0]=ph_inc_bounded(v.osc_dt[0]);v.osc_step[1]=ph_inc_bounded(v.osc_dt[1]);
  s->prepared_voice.osc_frac[0]=(float)(random32()>>8)*0x1p-24f;
  s->prepared_voice.osc_frac[1]=(float)(random32()>>8)*0x1p-24f;
  s->prepared_voice.osc_kind[1]=i%8?5:3;
  check(s,&v);
 }
 assert(positive>0&&hits-positive>20000);
 setup(s,&v);
 unsigned b4=hits;
 v.osc_dt[0]=0x1p-149f; v.osc_step[0]=ph_inc_bounded(v.osc_dt[0]);
 check(s,&v); assert(hits==b4);
 setup(s,&v);
 v.kbal=-0.f;check(s,&v); assert(hits==b4);
 printf("endpoint pre-certificate: %u exact PCM and whole voice-state cases, %u admissions\n",samples,hits);
}
