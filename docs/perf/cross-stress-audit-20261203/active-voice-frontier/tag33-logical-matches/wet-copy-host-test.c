#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "fxbus.h"
extern void stock_fxbus_process_st(fxbus_t *,const float *,const float *,const float *,const float *,float *,float *,int);
extern void stock_fxbus_process(fxbus_t *,const float *,const float *,const float *,float *,int);
static fxbus_t a,b;
static int16_t da[4096],db[4096];
static float dl[256],dr[256],r[256],d[256],la[256],lb[256],ra[256],rb[256];
static unsigned ulong_rng=7;
static uint32_t rng(void){return ulong_rng=ulong_rng*1664525u+1013904223u;}
static float val(void){return ((int)(rng()>>16)-32768)*0x1p-16f;}
static void seed(unsigned state,unsigned conf){
 fxbus_init(&a,da,4096);
 fxbus_set(&a,FX_RV_LEVEL,99); fxbus_set(&a,FX_DL_LEVEL,72);
 fxbus_set(&a,FX_DL_TYPE,conf&1);
 fxbus_set(&a,FX_COMP,(conf&2)?51:0);
 fxbus_set(&a,FX_DIST,(conf&4)?2:0);
 fxbus_set(&a,FX_VOLUME,(conf&8)?98:127);
 a.muted=(conf&16)?1:0;
 a.rv_quiet=(state&1)?9548:0;
 a.cpos[0]=1115; a.cpos[1]=1187; a.cpos[2]=1276; a.cpos[3]=1355;
 a.apos[0]=555; a.apos[1]=440; a.aposr[0]=578; a.aposr[1]=456;
 a.w=4095;
 if(state&2){
  for(unsigned i=0;i<FX_RV_COMB_TOTAL;i++)a.comb[i]=(int)(rng()>>24)-128;
  for(unsigned i=0;i<FX_RV_AP_TOTAL;i++)a.ap[i]=val();
  for(unsigned i=0;i<FX_RV_APR_TOTAL;i++)a.apr[i]=val();
  for(unsigned i=0;i<4096;i++)da[i]=(int)(rng()>>24)-128;
 }
 memcpy(&b,&a,sizeof b); memcpy(db,da,sizeof db); b.dbuf=db;
}
int main(void){
 const int ns[]={0,1,23,24,31,32,255,256};unsigned blocks=0;
 for(unsigned state=0;state<4;state++)for(unsigned conf=0;conf<32;conf++)for(unsigned mono=0;mono<2;mono++)for(unsigned len=0;len<8;len++){
   const int n=ns[len]; seed(state,conf);
   for(unsigned step=0;step<3;step++){ 
    for(int i=0;i<256;i++){
     dl[i]=(i&3)==0?-0.f:(i&3)==1?0.f:val();dr[i]=(i&3)==1?-0.f:(i&3)==0?0.f:val();
     r[i]=step==1 && n && i==n-1?.3125f:((i&1)?-0.f:0.f);
     d[i]=step==2?val():0.f;
     la[i]=lb[i]=ra[i]=rb[i]=77.f;
    }
    if(mono){stock_fxbus_process(&a,dl,r,d,la,n);fxbus_process(&b,dl,r,d,lb,n);}
    else {stock_fxbus_process_st(&a,dl,dr,r,d,la,ra,n);fxbus_process_st(&b,dl,dr,r,d,lb,rb,n);}
    assert(memcmp(la,lb,sizeof la)==0 && memcmp(ra,rb,sizeof ra)==0);
    assert(memcmp(da,db,sizeof da)==0);
    b.dbuf=da; assert(memcmp(&a,&b,sizeof a)==0); b.dbuf=db;
    blocks++;
   }
 }
 printf("%u raw PCM and state-matched subblocks\n",blocks);
}
