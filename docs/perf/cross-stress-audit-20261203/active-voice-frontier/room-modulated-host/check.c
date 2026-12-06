#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
#include "dsp/s1c/s1c.c"
#include "app/s1c_part.h"
#if DNBOX_ROOM_LFO_TILE != 8u || !DNBOX_DIAG_S1_ROOM_LFO_TILE || !DNBOX_DIAG_S1_ROOM_SPAN || !DNBOX_DIAG_S1_FIXED_WET_COEFFS || !DNBOX_S1_SKIP_FIXED || !S1C_NO_SEQ || S1C_HFR || S1C_BUSFX
#error "Only the modulated private Room path is in scope"
#endif
int plat_cpu2_run(void (*fn)(uint32_t),uint32_t arg){(void)fn;(void)arg;return 0;}
int plat_cpu2_wait(void){return 0;}
int plat_cpu2_busy(void){return 0;}
void plat_cpu2_sync(void){}
uint32_t plat_ticks24(void){return 0;}
static s1_dry_part owner, reference_owner;
static _Alignas(8) unsigned char arena[S1C_ARENA_BYTES], reference_arena[S1C_ARENA_BYTES];
static uint16_t spare[S1C_DLY_WORDS], reference_spare[S1C_DLY_WORDS];
static float l[256],r[256], want_l[24][256],want_r[24][256];
static uint8_t pack[100000];
static uint32_t bits;
static float sample(void) {
 bits=1664525u*bits+1013904223u;
 return (bits&7u)==0 ? 0.0f : (bits&7u)==1 ? -0.0f :
                          (float)(int16_t)(bits>>16)*0x1p-17f;
}
static unsigned fixed_controls(const s1c *s) {
 const float c2=s->port_c2,c1=1.0f-c2;
 for(unsigned i=0;i<sizeof s1c_smid;++i){
  const float q=fm_mac_add(c1*s->t[s1c_smid[i]],c2,s->c[i]);
  if(memcmp(&q,&s->c[i],sizeof q))return 0;
 }
 return 1;
}
static unsigned tiled(const s1c *s,float *a,float *b,unsigned n){
 uintptr_t x=(uintptr_t)a,y=(uintptr_t)b;
 return n>=16 && n<=256 && (x<y?y-x:x-y)>=n*sizeof(float) &&
        fixed_controls(s) && P(LRVMIX)!=0.0f;
}
static s1_room_span begin(s1c *s) {
 s1_room_span c={0};
 c.wet_coeffs_fixed=1;
 c.room_twin=!memcmp(s->hp_y[0],s->hp_y[1],sizeof s->hp_y[0]);
#if !S1C_NO_RVCOMP
 c.room_twin=c.room_twin&&!memcmp(s->cmp[1][0],s->cmp[1][1],sizeof s->cmp[1][0]);
 comp_coef(&c.cr,P(CRR),P(CRT),P(CRA),P(CRREL),s->sr);
 comp_coef(&c.cw,P(CWR),P(CWT),P(CWA),P(CWREL),s->sr);
#endif
 comp_coef(&c.cm,P(CMR),P(CMT),P(CMA),P(CMREL),s->sr);
#if DNBOX_DIAG_S1_ROOM_COMMITTED
 c.room_committed_only=s1u_rvb_committed_only(&s->rv);
#endif
 return c;
}
static void close_parent(s1c *s,const s1_room_span *c){
 if(c->room_twin){
  memcpy(s->hp_y[1],s->hp_y[0],sizeof s->hp_y[0]);
#if !S1C_NO_RVCOMP
  memcpy(s->cmp[1][1],s->cmp[1][0],sizeof s->cmp[1][0]);
#endif
 }
}
static void setup(unsigned k,unsigned seed){
 memset(&owner,0,sizeof owner);memset(arena,0,sizeof arena);memset(spare,0,sizeof spare);
 memset(l,0,sizeof l);memset(r,0,sizeof r);
 s1_part_init(&owner);s1_part_bind_delay_spare(&owner,spare);s1_part_bind(&owner,arena);
 assert(s1_part_program(&owner,k));
 s1c *s=&owner.e;
 /* Synthetic exact fixed controls using real preset words; no claim that
  * every native capture's smoothing state is identical to this fixture. */
 s->port_c2=0.0f; assert(P(LRVMIX)!=0.0f);
 for(unsigned i=0;i<sizeof s1c_smid;++i)
  s->c[i]=fm_mac_add(s->t[s1c_smid[i]],0.0f,0.0f);
 bits=seed;
 assert(!tiled(s,l,r,15)&&!tiled(s,l,l+1,20));
 assert(s1c_smap[LRVMIX]<0); float wet=s->t[LRVMIX]; s->t[LRVMIX]=0.0f; assert(!tiled(s,l,r,20)); s->t[LRVMIX]=wet;
 s->c[0]=1.0f-s->t[s1c_smid[0]]; assert(!tiled(s,l,r,20)||s->c[0]==s->t[s1c_smid[0]]);
 s->c[0]=fm_mac_add(s->t[s1c_smid[0]],0.0f,0.0f);
}
/* Capture controls conservatively, by bits, not just the admission flag.
 * This is proof-only metadata, not a proposed mailbox transfer size. */
typedef struct { unsigned char t[sizeof (((s1c *)0)->t)], c[sizeof (((s1c *)0)->c)]; float sr,port; } controls;
typedef struct { unsigned first,n; float wet[8]; } tile;
static controls capture(const s1c *s){
 controls q;
 memcpy(q.t,s->t,sizeof q.t); memcpy(q.c,s->c,sizeof q.c);
 q.sr=s->sr;q.port=s->port_c2;
 return q;
}
static int current(const s1c *s,const controls *q){
 return !memcmp(q->t,s->t,sizeof q->t)&&!memcmp(q->c,s->c,sizeof q->c)&&
        !memcmp(&q->sr,&s->sr,sizeof q->sr)&&!memcmp(&q->port,&s->port_c2,sizeof q->port);
}
static int consume(s1c *s,s1_room_span *ctx,const controls *q,const tile *pkt,
                   unsigned *next,unsigned total,const float *whole){
 if(!current(s,q)||*next>=total||pkt->first!=*next||(pkt->first&7u)||
    pkt->n!=((total-*next)<8u ? total-*next : 8u)) return 0;
#if TEST_BAD_WET
 ctx->wet_values=whole; /* WRONG: first eight of whole capture every tile. */
#else
 (void)whole;
 ctx->wet_values=pkt->wet; /* first is absolute; wet pointer is tile-local. */
#endif
 finish_room_span(s,ctx,l+*next,r+*next,l+*next,r+*next,*next,pkt->n);
 *next+=pkt->n;
 return 1;
}
static void render_shape(unsigned n,unsigned staged,unsigned edge){
 s1c *s=&owner.e;
 assert(tiled(s,l,r,n));
 float modulation[256];
 for(unsigned i=0;i<256;++i){
   l[i]=i<n ? sample():987.0f;
   r[i]=i<n ? (i<edge?l[i]:sample()):-987.0f;
   /* Synthetic per-frame LFO results, distinct across original tiles. */
   modulation[i]=(i&15u)==0 ? -0.0f : 0.5f+sample();
 }
 s1_room_span ctx=begin(s);
 if(!staged){
   float reused[8];
   for(unsigned first=0;first<n;first+=8){
      const unsigned w=n-first<8?n-first:8;
      memcpy(reused,modulation+first,w*sizeof(float));
      ctx.wet_values=reused;
      finish_room_span(s,&ctx,l+first,r+first,l+first,r+first,first,w);
   }
 }else{
   controls q=capture(s);
   tile packets[32];
   unsigned k=0,next=0;
   for(unsigned first=0;first<n;first+=8){
     tile *p=&packets[k++];
     p->first=first;p->n=n-first<8?n-first:8;
     memcpy(p->wet,modulation+first,p->n*sizeof(float));
   }
   /* Negative admission: owner snapshot changed after production. */
   const float previous=s->t[LRVMIX];
   s->t[LRVMIX]=0.0f;
   assert(!consume(s,&ctx,&q,&packets[0],&next,n,modulation)&&next==0);
   s->t[LRVMIX]=previous;
   const float rate=s->sr; s->sr=rate+1.0f;
   assert(!consume(s,&ctx,&q,&packets[0],&next,n,modulation)&&next==0);
   s->sr=rate;
   const float coef=s->c[0];s->c[0]=coef+1.0f;
   assert(!consume(s,&ctx,&q,&packets[0],&next,n,modulation)&&next==0);
   s->c[0]=coef;
   assert(k>=2&&!consume(s,&ctx,&q,&packets[1],&next,n,modulation)&&next==0);
   for(unsigned j=0;j<k;++j)assert(consume(s,&ctx,&q,&packets[j],&next,n,modulation));
   assert(next==n);
 }
 close_parent(s,&ctx);
}
int main(int argc,char **argv){
 assert(argc==2);
 FILE *f=fopen(argv[1],"rb");assert(f);
 size_t n=fread(pack,1,sizeof pack,f); fclose(f);
 assert(s1_part_set_pack(pack,n)==906);
 const unsigned lens[]={16,17,20,23,72,184,236,255,256};
 unsigned compared=0;
 for(unsigned seed=0;seed<8;seed++)for(unsigned e=0;e<4;e++){
  for(unsigned mode=0;mode<2;++mode){
   setup(899,0x10035f13u+seed*4+e); /* factory #900, no wet control override */
   for(unsigned b=0;b<24;++b){
    const unsigned frames=lens[(b+seed)%9],edge=e==0?frames:e==1?1:e==2?7:9;
    render_shape(frames,mode,edge);
    if(mode==0){memcpy(want_l[b],l,sizeof l);memcpy(want_r[b],r,sizeof r);}
    else {
      assert(!memcmp(want_l[b],l,sizeof l)&&!memcmp(want_r[b],r,sizeof r));
      ++compared;
    }
    if(b==23&&mode==0){
     memcpy(&reference_owner,&owner,sizeof owner);
     memcpy(reference_arena,arena,sizeof arena);
     memcpy(reference_spare,spare,sizeof spare);
    } else if(b==23){
     assert(!memcmp(&reference_owner,&owner,sizeof owner)&&!memcmp(reference_arena,arena,sizeof arena));
     assert(!memcmp(reference_spare,spare,sizeof spare));
    }
   }
  }
 }
 printf("exact captured-wet tile spans: %u\n",compared);
}
