#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "drum808.h"
void t_drum808_init(drum808_t*);
void t_drum808_set(drum808_t*,int,int,int);
void t_drum808_trigger(drum808_t*,int,float);
void t_drum808_all_off(drum808_t*);
void t_drum808_render_st_lanes(drum808_t*,float*,float*,float*,float*,int,uint16_t,uint32_t);
static drum808_t a,b;
static float x[4][256], y[4][256];
static uint32_t state=0x6714d9e3u;
static uint32_t rng(void){state^=state<<13;state^=state>>17;state^=state<<5;return state;}
int main(void){
  unsigned long frames=0, blocks=0;
  for(unsigned c=0;c<96;c++){
    drum808_init(&a);t_drum808_init(&b);
    for(unsigned j=0;j<640;j++){
      if(j%9==0){int tr=rng()%D8_NUM,p=rng()%drum808_nparams(tr),v=rng()&127;
        drum808_set(&a,tr,p,v);t_drum808_set(&b,tr,p,v);}
      if(j<260 && j%3==0){int tr=rng()%D8_NUM;float v=(rng()&127)/127.f;
        drum808_trigger(&a,tr,v);t_drum808_trigger(&b,tr,v);}
      if(j==615 && c%2){drum808_all_off(&a);t_drum808_all_off(&b);}
      int n=1+(rng()&255);uint16_t aud=j%7?0x7ff:(rng()&0x7ff);
      static const uint32_t sub[]={D8_LANES_ALL,D8_LANES_BODY,D8_LANES_MID,D8_LANES_METAL,D8_LANES_BODY|D8_LANES_MID};
      uint32_t lanes=sub[(j+c)%5];
      for(int k=0;k<4;k++)for(int i=0;i<n;i++)x[k][i]=y[k][i]=(i%3)?((i-91)*0.01f):-0.0f;
      drum808_render_st_lanes(&a,x[0],x[1],x[2],x[3],n,aud,lanes);
      t_drum808_render_st_lanes(&b,y[0],y[1],y[2],y[3],n,aud,lanes);
      assert(memcmp(&a,&b,sizeof a)==0&&memcmp(x,y,sizeof x)==0);
      frames+=n;blocks++;
    }
  }
  printf("PASS %lu BLOCKS %lu FRAMES state_bytes=%zu\n",blocks,frames,sizeof a);
}
