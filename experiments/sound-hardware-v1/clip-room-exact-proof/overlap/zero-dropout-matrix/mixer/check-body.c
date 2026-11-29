#include <stdio.h>
#include <string.h>
#include "drum808.h"
static drum808_t a,b;
static float x[4][256],y[4][256];
static unsigned rnd=0xacc7bca5u;
static unsigned r(void){rnd^=rnd<<13;rnd^=rnd>>17;rnd^=rnd<<5;return rnd;}
int main(void){
 unsigned frames=0, blocks=0;
 for(unsigned c=0;c<100;c++){
  drum808_init(&a); drum808_init(&b);
  for(unsigned j=0;j<300;j++){
   int tr=r()%D8_NUM, p=r()%drum808_nparams(tr), v=r()%128, n=r()%256+1;
   uint16_t m=j%5?(uint16_t)0x7ffu:(uint16_t)(r()&0x7ffu);
   if(j%7==0){drum808_set(&a,tr,p,v);drum808_set(&b,tr,p,v);}
   if(j%3==0){float vel=(r()%127+1)/127.f;drum808_trigger(&a,tr,vel);drum808_trigger(&b,tr,vel);}
   memset(x,0,sizeof x); memset(y,0,sizeof y);
   drum808_render_st_masked(&a,x[0],x[1],x[2],x[3],n,m);
   drum808_render_st_lanes(&b,y[0],y[1],y[2],y[3],n,m,D8_LANES_BODY);
   drum808_render_st_lanes(&b,y[0],y[1],y[2],y[3],n,m,D8_LANES_MID|D8_LANES_METAL);
   if(memcmp(&a,&b,sizeof a)||memcmp(x,y,sizeof x)){
    fprintf(stderr,"FAIL case %u block %u length %d state=%d buses=%d\n",c,j,n,memcmp(&a,&b,sizeof a),memcmp(x,y,sizeof x));return 1;
   }
   frames+=n;blocks++;
  }
 }
 printf("PASS %u blocks, %u frames, 4 buses and %zu state bytes\n",blocks,frames,sizeof a);
 return 0;
}
