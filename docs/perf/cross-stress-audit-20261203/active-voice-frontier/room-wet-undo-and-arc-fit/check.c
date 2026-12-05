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
static float l[256],r[256],wet_l[256],wet_r[256],want_l[256],want_r[256];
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
#if S1C_RVB_DEC != 2 || !S1C_RVB_NOMOD || (WAP_L0+WAP_L1+WAP_L2)!=235
#error journal sizing is strict
#endif
#define F(X) X(hp_y) X(hpk) X(cmp) X(ra) X(r0) X(r1) X(rk) X(wid.w) X(rv.w) X(rv.bn) X(rv.lp) X(rv.fb) X(rv.g) X(rv.d)
#define FIELD_BYTES(f) +sizeof (((s1c*)0)->f)
enum { LIVE=0 F(FIELD_BYTES), STAGE=128, WIDEN_BYTES=470 };
_Static_assert(LIVE==236,"typed ownership inventory");
typedef struct { unsigned char live[LIVE],st[STAGE],wid[WIDEN_BYTES],blocks[4][8][17]; } journal;
_Static_assert(sizeof(journal)==1378,"payload size excludes metadata");
static journal saved;
static unsigned maxblocks,wraps;
static unsigned blocks(int w,int rk,unsigned n){return ((w&15)+(rk+n)/2)/16;}
static unsigned cell(const s1u_rvb*r,unsigned i,int w,unsigned b){
 unsigned len=r->off[i+1]-r->off[i], k=(w&~15)+b*16;
 if(k>=len)k-=len;
 assert(k<len);
 return r->off[i]+k;
}
/* No effects before complete admission; identity assumed sealed in this host fixture. */
static int valid(const s1c*s,unsigned n){
 const s1u_rvb *r=&s->rv;
 if(!n||n>256||s->rk<0||s->rk>=2||!r->off||!s->wid.len||
    (void *)r->m!=(void *)arena||r->e!=r->m+1856||
    (void *)r->st!=(void *)(r->e+116)||
    s->wid.len[0]!=31||s->wid.len[1]!=73||s->wid.len[2]!=131||
    !s->wid.buf||r->off[0]||r->off[4]!=1856) return 0;
 uintptr_t aw=(uintptr_t)arena, wb=(uintptr_t)s->wid.buf;
 if(wb<aw+S1C_ARENA_BYTES && aw<wb+470u)return 0;
 for(unsigned i=0;i<4;++i){
   int len=r->off[i+1]-r->off[i];
   if(len<128||(len&15)||r->w[i]<0||r->w[i]>=len||
      r->bn[i]!=(r->w[i]&15)||blocks(r->w[i],s->rk,n)>8u) return 0;
 }
 for(unsigned i=0;i<3;++i)
  if(s->wid.w[i]<0||s->wid.w[i]>=s->wid.len[i])return 0;
 return 1;
}
static int save(s1c*s,unsigned n){
 if(!valid(s,n))return 0;
 unsigned char *p=saved.live;
#define SAVE(f) memcpy(p,&s->f,sizeof s->f);p+=sizeof s->f;
 F(SAVE)
#undef SAVE
 memcpy(saved.st,s->rv.st,STAGE);memcpy(saved.wid,s->wid.buf,WIDEN_BYTES);
 for(unsigned i=0;i<4;++i){
  unsigned c=blocks(s->rv.w[i],s->rk,n);
  if(c>maxblocks)maxblocks=c;
  for(unsigned b=0;b<c;++b){
   unsigned j=cell(&s->rv,i,s->rv.w[i],b);
   memcpy(saved.blocks[i][b],s->rv.m+j,16);
   memcpy(saved.blocks[i][b]+16,s->rv.e+j/16,1);
   wraps+=(b&&j==s->rv.off[i]);
  }
 }
 return 1;
}
static void restore(s1c*s,unsigned n){
 const unsigned char *p=saved.live;
#define RESTORE(f) memcpy(&s->f,p,sizeof s->f);p+=sizeof s->f;
 F(RESTORE)
#undef RESTORE
 memcpy(s->rv.st,saved.st,STAGE);memcpy(s->wid.buf,saved.wid,WIDEN_BYTES);
 for(unsigned i=0;i<4;++i){
  unsigned c=blocks(s->rv.w[i],s->rk,n);
  for(unsigned b=0;b<c;++b){
    unsigned j=cell(&s->rv,i,s->rv.w[i],b);
    memcpy(s->rv.m+j,saved.blocks[i][b],16);
    if(!TEST_BAD_UNDO)memcpy(s->rv.e+j/16,saved.blocks[i][b]+16,1);
  }
 }
}
static unsigned char wanted_wid[WIDEN_BYTES];
static void capture_raw(void){
 memcpy(&reference_owner,&owner,sizeof owner);
 memcpy(reference_arena,arena,sizeof arena);
 memcpy(reference_spare,spare,sizeof spare);
 memcpy(wanted_wid,owner.e.wid.buf,WIDEN_BYTES);
}
static void assert_raw(void){
 assert(!memcmp(&reference_owner,&owner,sizeof owner)&&!memcmp(reference_arena,arena,sizeof arena)&&
        !memcmp(reference_spare,spare,sizeof spare)&&!memcmp(wanted_wid,owner.e.wid.buf,WIDEN_BYTES));
}
static void seed_dry(unsigned n,unsigned twin,unsigned zero){
 for(unsigned i=0;i<256;++i){
  l[i]=i<n ? (zero ? -0.f : sample()):987.f;
  r[i]=i<n ? (twin || (i<7) ? l[i] : sample()):-987.f;
  wet_l[i]=777.f;wet_r[i]=-777.f;
 }
}
static void prime(unsigned n,unsigned c){
 s1c *s=&owner.e;
 seed_dry(n,c%2,c==0);
 s1_room_span a=begin(s);
 finish_room_span(s,&a,l,r,wet_l,wet_r,0,n);
 close_parent(s,&a);
 for(unsigned i=0;i<4;++i){
  unsigned base=c%3==0 ? 0 : c%3==1 ? s->rv.off[i+1]-s->rv.off[i]-16 : 16;
  s->rv.w[i]=base+((c+i)&15);s->rv.bn[i]=s->rv.w[i]&15;
  /* Force non-sentinel backing exponent changed by true zero-block commit. */
  if(c==0){
   memset(s->rv.m,0,1856);memset(s->rv.e,1,116);
   memset(s->rv.st,0,STAGE);memset(s->rv.lp,0,sizeof s->rv.lp);
   memset(s->ra,0,sizeof s->ra);memset(s->r0,0,sizeof s->r0);memset(s->r1,0,sizeof s->r1);
   memset(s->hp_y,0,sizeof s->hp_y);
  }
 }
 s->rk=c&1;s->rv.fb=-123.f; /* require feedback/cache undo */
 for(unsigned i=0;i<3;++i)s->wid.w[i]=s->wid.len[i]-1;
}
int main(int argc,char **argv){
 assert(argc==2);
 FILE *f=fopen(argv[1],"rb");assert(f);size_t z=fread(pack,1,sizeof pack,f);fclose(f);
 assert(s1_part_set_pack(pack,z)==906);
 unsigned total=0;
 const unsigned lens[]={20,236,256};
 for(unsigned c=0;c<32;++c)for(unsigned ni=0;ni<3;++ni){
  unsigned n=lens[ni];
  for(unsigned k=0;k<=n;++k){
   setup(c&1?626:655,0x10035f13u+c);prime(256,c);
   s1c *s=&owner.e;
   seed_dry(n,c%4==0,c==0);
   s1_room_span original=begin(s), trial=original;
   const uint8_t bn=s->rv.bn[0];s->rv.bn[0]^=1;assert(!save(s,n));s->rv.bn[0]=bn;
   assert(!save(s,257));
   capture_raw();assert(save(s,n));
   if(k)finish_room_span(s,&trial,l,r,wet_l,wet_r,0,k);
   if(k==n)close_parent(s,&trial);
   restore(s,n);
   assert_raw();
   finish_room_span(s,&original,l,r,want_l,want_r,0,n);
   close_parent(s,&original);capture_raw();
   restore(s,n);
   trial=begin(s);
   finish_room_span(s,&trial,l,r,wet_l,wet_r,0,n);
   close_parent(s,&trial);
   assert(!memcmp(wet_l,want_l,n*sizeof(float))&&!memcmp(wet_r,want_r,n*sizeof(float)));
   assert_raw();
   if(n<256)assert(wet_l[n]==777.f&&wet_r[n]==-777.f);
   ++total;
  }
 }
 assert(maxblocks==8&&wraps>0);
 printf("wet undo/replay: %u boundaries, payload %zu B, max %u blocks per line, %u wrapped block snapshots\n",total,sizeof(journal),maxblocks,wraps);
}
