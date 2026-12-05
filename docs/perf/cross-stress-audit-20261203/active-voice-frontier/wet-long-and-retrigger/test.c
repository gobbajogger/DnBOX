#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
#define ORIGINAL_INPUT_COUNT 5
#define ORIGINAL_INPUT_KEYS 3
#define ORIGINAL_INPUT_SEQUENCE 4
#define ORIGINAL_RUNTIME_OK 1
#define ORIGINAL_STALE_GRACE_TICKS 16
#define X0X_ARP_ENGINE 1
#define BS_ACCENT 1
#define SEQ_REC_LEGATO 2
#define X0X_HOST 1
typedef struct { uint8_t vel,nheld; struct {int previousHeldNoteNumbersAECount;}seq; } Arp;
typedef struct {
 int status, arp_on, fault;
 uint8_t keys[5][128],stale[3][128],stale_ttl[3][128];
 uint32_t stale_pending[3][4];
 unsigned stale_timers,stale_tick_frames;
 Arp arp;
} original_runtime_part;
typedef struct { int own_ok; } Rec;
typedef struct { Rec rec_bass[2]; int poly[2], legato[2]; } Seq;
typedef struct {
 original_runtime_part parts[2]; Seq seqq;
 uint8_t last[2],source[2],count[2],attacked[2];
 uint16_t held[3];
 unsigned events[128];unsigned ne,probes;
} State;
static State *s;
#define original_bass (s->parts)
#define seq (s->seqq)
#define bass_held (s->last)
#define bass_held_src (s->source)
#define bass_held_count (s->count)
#define bass_attacked (s->attacked)
#define src_held (s->held)
static void event(unsigned v){ if(s->ne<128)s->events[s->ne++]=v; }
static uint8_t probe(uint8_t v){s->probes++;return v;}
static int runtime_result(original_runtime_part *p,int ok){return ok?1:(p->status=2);}
static int runtime_note(original_runtime_part *p,unsigned key,unsigned velocity){event(0x100000|key<<8|velocity);return runtime_result(p,!p->fault);}
static int arp_source(original_runtime_part *p,unsigned source){(void)p;return source!=2;}
static int arp_engaged(original_runtime_part *p){return p->arp_on;}
static void arp_hold(original_runtime_part *p,unsigned key,unsigned vel){p->arp.nheld=1;event(0x200000|key<<8|vel);}
static int live_off(original_runtime_part *p,unsigned source,unsigned key){if(arp_source(p,source)&&arp_engaged(p)){arp_hold(p,key,0);return 1;}return runtime_note(p,key,0);}
#undef seq
#include "key.inc"
#define seq (s->seqq)
static int live_rec_legato(int k,int src){(void)src;return seq.legato[k];}
static int seq_bass_poly(Seq *q,int k){return q->poly[k];}
static void seq_rec_bass(Seq *q,int k,int key,int vel,int on,int src,int flags){(void)q;event(0x300000|k<<17|src<<15|key<<8|vel|(on<<7)|flags);}
static void live_rec_accept(int k,int src,int key){event(0x400000|k<<16|src<<8|key);}
static void old(unsigned k,unsigned src,unsigned d1,unsigned d2,unsigned ty) {
#include "old.inc"
}
static void new(unsigned k,unsigned src,unsigned d1,unsigned d2,unsigned ty) {
#include "new.inc"
}
static unsigned checks, avoided;
static void step(State *a,State *b,unsigned k,unsigned src,unsigned d1,unsigned vel,unsigned ty) {
 unsigned before=a->probes; a->ne=b->ne=0;
 memset(a->events,0,sizeof a->events);memset(b->events,0,sizeof b->events);
 s=a; old(k,src,d1,vel,ty);
 s=b; new(k,src,d1,vel,ty);
 unsigned delta=a->probes-before;
 assert(b->probes==((ty==0x90&&vel)?0:delta) && "accepted Note On must not scan held keys; OFF unchanged");
 avoided+=delta-b->probes; a->probes=b->probes=0;
 assert(!memcmp(a,b,sizeof *a) && "MIDI ownership or ordered events changed"); checks++;
}
int main(void){
 for(unsigned setup=0;setup<128;setup++){
  State a={0},b; for(int k=0;k<2;k++){
   a.parts[k].status=1;a.parts[k].arp_on=(setup>>k)&1;a.seqq.poly[k]=(setup>>(k+2))&1;
   a.seqq.legato[k]=(setup>>(k+4))&1;a.parts[k].keys[1][17]=7;a.parts[k].stale[2][46]=1;
   a.parts[k].keys[0][127]=255;
  }
  b=a;
  for(unsigned i=0;i<24;i++)step(&a,&b,i&1,i%3,40+i%8,78+i,0x90);
  step(&a,&b,1,1,17,100,0x90);step(&a,&b,1,1,17,90,0x90);
  for(unsigned i=0;i<10;i++)step(&a,&b,1,1,17,0,0x80);
  step(&a,&b,1,0,127,100,0x90);
  step(&a,&b,0,2,46,110,0x90);step(&a,&b,0,2,46,0,0x80);step(&a,&b,0,2,46,0,0x80);
  if(setup&64)a.parts[0].fault=b.parts[0].fault=1;
  step(&a,&b,0,2,47,110,0x90);
 }
 printf("%u ordered note steps exact; %u key probes removed\n",checks,avoided);
}
