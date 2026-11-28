#include "s1u.h"
#include "fastmath.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
static unsigned prng=0x8de3119u;
static unsigned rng(void){prng^=prng<<13;prng^=prng>>17;return prng^=prng<<5;}
static float old(float *st,float x,const s1u_cc*k,int upd) {
    float ax=fabsf(x), a=st[0]>ax?k->s4:k->s3;
    st[0]=st[0]*a+(1.f-a)*ax;
    if(upd){
        float over=st[0]>0.f ? 6.02059991f*fm_log2f(st[0])-k->thr : 0.f;
        st[2]=over>0.f?over:0.f;
        st[3]=st[1]!=0.f?fm_exp2f(0.166096405f*st[1]):1.f;
    }
    st[1]=k->s1*st[1]+k->s2*st[2];
    return x*st[3];
}
int main(void) {
 unsigned skipped=0;
 for(unsigned i=0;i<2500000u;++i) {
    const float constant=6.02059991f;
    int n=-(int)(rng()%11);
    float thr=(i&1)?-(60.f*(float)(rng()%100001)/100000.f):constant*(float)n;
    if((i&6)==2)thr=nextafterf(thr,-INFINITY);
    if((i&6)==4)thr=nextafterf(thr,INFINITY);
    if((i%251)==0) thr=-80.f;
    s1u_cc k;
    s1u_comp_coef(&k,1.f+(rng()%200)*.05f,thr,(i&1)?.1f:0.f,(i&2)?.2f:0.f,44100.f);
    fm_bits_t x;
    x.i=(i&8)?(int)((rng()&0x3fffffff)):((127+n)<<23)+(int)(rng()%413)-206;
    if(i%11==0)x.f=0.f;
    if(i%13==0)x.f=-0.f;
    if(i%2==0)x.f=-x.f;
    float a[4]={i%5==0 ? .12f : 0.f,(i&8)?-3.f:-0.f,0.f,1.f}, b[4];
    memcpy(b,a,sizeof a);
    float p=old(a,x.f,&k,1),q=s1u_comp(b,x.f,&k,1);
    if(memcmp(a,b,sizeof a)||memcmp(&p,&q,sizeof p)){
      fprintf(stderr,"case %u thr=%a x=%a\n",i,(double)thr,(double)x.f); return 1;
    }
    skipped+=b[0]>0.f&&b[0]<=k.log_floor;
 }
 printf("PASS 2500000 compressor threshold/state checks, %u admitted\n",skipped);
 assert(skipped>0);
}
