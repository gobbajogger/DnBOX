#define main unused_wave_main
#include "wave.c"
#undef main
#ifdef __PI32V2__
#include "fm_mac.h"
#define MAC fm_mac_add
#else
#include <math.h>
#define MAC fmaf
#endif
typedef struct {uint32_t p[2],step[2];float dt[2], gain[2], amp, bal;} Voice;
typedef struct {int tags[2]; float f[2];} Patch;
#define MIX(a,b) MAC((1.0f-v->bal)*(a),v->bal,(b))
float stock(Voice*v,const Patch*s) {
    float a=morph_decoded(&v->p[0],v->dt[0],s->tags[0],s->f[0],0,v->step[0],1)*v->amp*v->gain[0];
    float b=morph_decoded(&v->p[1],v->dt[1],s->tags[1],s->f[1],0,v->step[1],1)*v->amp*v->gain[1];
    return MIX(a,b);
}
float proposed(Voice*v,const Patch*s);
#ifndef RED
float proposed(Voice*v,const Patch*s) {
 if(s->tags[0]!=0 || s->tags[1]!=4) return stock(v,s);
 float t0=(float)v->p[0]*0x1p-32f;
 float a=shape_morph_plain(0,s->f[0],t0)*v->amp*v->gain[0];
 v->p[0]+=v->step[0];
 float t1=(float)v->p[1]*0x1p-32f;
 float b=shape_morph_plain(2,s->f[1],t1)*v->amp*v->gain[1];
 v->p[1]+=v->step[1];
 return MIX(a,b);
}
#else
float proposed(Voice*v,const Patch*s) {
 Patch orig=*s;
 if(orig.tags[0]==0 && orig.tags[1]==4) orig.f[0]=0;
 return stock(v,&orig);
}
#endif
#ifndef __PI32V2__
int main(void) {
 for(unsigned i=0;i<1000000;++i){
   Voice a={{rnd(),rnd()},{rnd(),rnd()},{.001f,.002f},{.78f,-0.0f},1.f,0.f};
   if(i%3==0) a.bal=0.5f,a.gain[1]=.97f;
   if(i%5==0) a.p[1]=0x1ffffff0u+(i&31);
   if(i%7==0) a.p[0]=0x7fffffc0u+(i&127);
   if(i%13==0) a.amp=-0.0f;
   Voice b=a;
   Patch x={{0,4},{(float)(rnd()>>8)*0x1p-24f,(float)(rnd()>>8)*0x1p-24f}};
   if(i%11==0) x.f[0]=-0.0f;
   if(i%17==0) x.f[1]=1.f;
   if(i%19==0) x.tags[1]=5;
   float p=stock(&a,&x),q=proposed(&b,&x);
   if(memcmp(&p,&q,4)||memcmp(&a,&b,sizeof a)){
      fprintf(stderr,"pair waveform/state mismatch iteration %u tags %d,%d\n",i,x.tags[0],x.tags[1]); return 1;}
 }
 puts("1000000 pair waveform and state compares passed");
}
#endif
