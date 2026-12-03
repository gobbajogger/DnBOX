#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
#include "dsp/s1c/s1c.c"
#include "app/s1c_part.h"
#if !DNBOX_DIAG_S1_ROOM_SPAN || !DNBOX_DIAG_S1_FIXED_WET_COEFFS || !DNBOX_S1_SKIP_FIXED || !S1C_NO_SEQ || S1C_HFR || S1C_BUSFX
#error "Only the fixed private deferred Room path is in scope"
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
static unsigned deferred(const s1c *s,float *a,float *b,unsigned n){
 uintptr_t x=(uintptr_t)a,y=(uintptr_t)b;
 return n>=16 && n<=256 && (x<y?y-x:x-y)>=n*sizeof(float) &&
        fixed_controls(s) && P(LRVMIX)==0.0f;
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
 s->port_c2=0.0f; s->t[LRVMIX]=0.0f;
 for(unsigned i=0;i<sizeof s1c_smid;++i)
  s->c[i]=fm_mac_add(s->t[s1c_smid[i]],0.0f,0.0f);
 bits=seed;
 assert(!deferred(s,l,r,15)&&!deferred(s,l,l+1,20));
 assert(s1c_smap[LRVMIX]<0); s->t[LRVMIX]=1.0f;assert(!deferred(s,l,r,20)); s->t[LRVMIX]=0.0f;
 s->c[0]=1.0f-s->t[s1c_smid[0]]; assert(!deferred(s,l,r,20)||s->c[0]==s->t[s1c_smid[0]]);
 s->c[0]=fm_mac_add(s->t[s1c_smid[0]],0.0f,0.0f);
}
static void render_shape(unsigned n,unsigned plan,unsigned edge,unsigned b){
 s1c *s=&owner.e;
 assert(deferred(s,l,r,n));
 for(unsigned i=0;i<256;++i){
  l[i]=i<n ? sample():987.0f;
  r[i]=i<n ? (i<edge?l[i]:sample()):-987.0f;
 }
 s1_room_span c=begin(s);
 for(unsigned j=0;j<n;){
  const unsigned lens[]={1,7,8,15,16,23,31,32,59};
  unsigned w=plan==0?n:plan==1?1:plan==2?8:lens[(j+b)%9];
  if(w>n-j)w=n-j;
  /* The actual unmodified Room consumer. Only its call boundaries differ. */
#if TEST_BAD_START
  const unsigned first=plan ? 0u : j; /* fault: reset real sample index each prefix */
#else
  const unsigned first=j;
#endif
  finish_room_span(s,&c,l+j,r+j,l+j,r+j,first,w);
  j+=w;
 }
 close_parent(s,&c);
}
int main(int argc,char **argv){
 assert(argc==2);
 FILE *f=fopen(argv[1],"rb");assert(f);
 size_t n=fread(pack,1,sizeof pack,f); fclose(f);
 assert(s1_part_set_pack(pack,n)==906);
 const unsigned lens[]={20,236,256}, programs[]={655,626,866,899};
 unsigned compared=0;
 for(unsigned p=0;p<4;++p)for(unsigned plan=1;plan<=3;++plan)for(unsigned e=0;e<3;++e){
  for(unsigned mode=0;mode<2;++mode){
   setup(programs[p],0x10035f13u+p*3+e);
   for(unsigned b=0;b<24;++b){
    unsigned frames=lens[b%3];
    render_shape(frames,mode?plan:0,e==0?frames:e==1?1:7,b);
    if(mode==0){
     memcpy(want_l[b],l,sizeof l);memcpy(want_r[b],r,sizeof r);
    } else {
     assert(!memcmp(want_l[b],l,sizeof l)&&!memcmp(want_r[b],r,sizeof r));
    }
    if(mode==0&&b==23){
     memcpy(&reference_owner,&owner,sizeof owner);
     memcpy(reference_arena,arena,sizeof arena);
     memcpy(reference_spare,spare,sizeof spare);
    } else if(mode==1&&b==23){
     assert(!memcmp(&reference_owner,&owner,sizeof owner)&&!memcmp(reference_arena,arena,sizeof arena));
     assert(!memcmp(reference_spare,spare,sizeof spare));
     ++compared;
    }
   }
  }
 }
 printf("exact ordered Room prefix chains: %u\n",compared);
}
