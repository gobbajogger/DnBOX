#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "fm_mac.h"
#define S1_SETUP_CODE(name)
#include "leaves.inc"
typedef union { float f; uint32_t u; } fb;
typedef struct {float bq[2]; float lp[5]; float kA,kfb,ka1,ka4,ka5;} s1c_voice;
#define S1_GENERIC_HP_ABI3 1
#define P(x) fmix
#define ladder s1u_ladder_inline
#define hp2 s1u_hp2
static unsigned visits;
static float count_hp(float *z,float x,const unsigned char *c){
 ++visits;return s1u_hp2_generic_abi3(z,x,c);
}
#define S1_SETUP_ENTRY(name) count_hp
static float old(s1c_voice *v,int ft,int prepared,float y,float fmix){
 float fo;
#include "old.inc"
}
static float new(s1c_voice *v,int ft,int prepared,float y,float fmix){
 float fo;
#include "new.inc"
}
static unsigned crc=732415;
static uint32_t rng(void){ return crc=1664525u*crc+1013904223u; }
static float val(void){ return (float)(int16_t)(rng()>>16)*0x1p-18f; }
int main(void){
 static const uint32_t bits[]={0,0x80000000,1,0x80000001,0x00800000,0x80800000,0x3f800000,0xbf800000,0x3f800001,0x3f7fffff,0x7f7fffff,0xff7fffff};
 unsigned n=0, negative[4]={0};
 for(unsigned k=0;k<128;++k)for(unsigned phase=0;phase<8;++phase){
  s1c_voice a={0},b; for(int i=0;i<2;i++)a.bq[i]=(fb){.u=bits[(k+i)%10]}.f;
  for(int i=0;i<5;i++)a.lp[i]=val();
  b=a;
  for(unsigned j=0;j<128;++j){
   int ft=(j+phase)%4, prepared=(j%23)==0;
   a.kA=b.kA=.125f+val(); a.kfb=b.kfb=val(); a.ka1=b.ka1=.5f+val(); a.ka4=b.ka4=val(); a.ka5=b.ka5=val();
   float x=j%11?val():(fb){.u=bits[j%12]}.f;
   float mix=(j%3==0)?0:(j%3==1)?1:.625f;
   unsigned before=visits;
   float p=old(&a,ft,prepared,x,mix), q=new(&b,ft,prepared,x,mix);
   assert(visits-before==(unsigned)(ft==2&&!prepared));
   if (visits==before)negative[ft]++;
   assert(memcmp(&p,&q,sizeof p)==0);
   assert(memcmp(&a,&b,sizeof a)==0);
   ++n;
  }
 }
 assert(visits>0 && negative[0]>0 && negative[1]>0 && negative[2]>0);
 printf("%u exact filter/voice-state calls: %u generic HP, %u LP, %u BP, %u prepared-HP fallback, %u other BP\n",n,visits,negative[0],negative[1],negative[2],negative[3]);
}
