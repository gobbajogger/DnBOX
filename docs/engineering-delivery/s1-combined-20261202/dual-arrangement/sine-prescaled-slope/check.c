
#include <stdint.h>
#include <stdio.h>
#include <float.h>
typedef union { float f; uint32_t u; } Bits;
typedef struct {float base, slope;} Span;
static const float quarter[65]={0.0f, 0.024541229f, 0.0490676761f, 0.0735645667f, 0.0980171412f, 0.122410677f, 0.146730468f, 0.170961887f,
    0.195090324f, 0.219101235f, 0.242980182f, 0.266712755f, 0.290284663f, 0.313681751f, 0.336889863f, 0.359895051f,
    0.382683426f, 0.405241311f, 0.427555084f, 0.449611336f, 0.471396744f, 0.492898196f, 0.514102757f, 0.534997642f,
    0.555570245f, 0.575808167f, 0.59569931f, 0.615231574f, 0.634393275f, 0.653172851f, 0.671558976f, 0.689540565f,
    0.707106769f, 0.724247098f, 0.740951121f, 0.757208824f, 0.773010433f, 0.78834641f, 0.803207517f, 0.817584813f,
    0.831469595f, 0.84485358f, 0.857728601f, 0.870086968f, 0.881921291f, 0.893224299f, 0.903989315f, 0.914209783f,
    0.923879504f, 0.932992816f, 0.941544056f, 0.949528158f, 0.956940353f, 0.963776052f, 0.970031261f, 0.975702107f,
    0.980785251f, 0.985277653f, 0.989176512f, 0.992479563f, 0.99518472f, 0.997290432f, 0.99879545f, 0.999698818f,
    1.0f};
static float stocktab[257];
static Span spans[256];
__attribute__((noinline)) float baseline(uint32_t ph) {
  const unsigned i = ph >> 24;
  const float f = (float)(ph & 0xffffffu) * 0x1p-24f;
  const float a = stocktab[i]; 
  return a + f * (stocktab[i + 1] - a);
}
__attribute__((noinline)) float candidate(uint32_t ph) {
  const Span *s = &spans[ph >> 24];
  return s->base + (float)(ph & 0xffffffu) * s->slope;
}
static unsigned check(uint32_t p) {
  return ((Bits){.f=baseline(p)}).u != ((Bits){.f=candidate(p)}).u;
}
int main(void) {
  for(unsigned i=0;i<=256;i++) {
    unsigned j=i&127;
    if(j>64)j=128-j;
    Bits t={.f=quarter[j]}; t.u|=(i&128)<<24; stocktab[i]=t.f;
  }
  for(unsigned i=0;i<256;i++) {
    spans[i].base=stocktab[i];
    float d=stocktab[i+1]-stocktab[i];
    if (!(d > 0x1p-20f || d < -0x1p-20f)) return 8;
    spans[i].slope=d * SCALE;
    if (!(spans[i].slope > 0x1p-44f || spans[i].slope < -0x1p-44f)) return 9;
  }
  uint32_t rng=13, bad=0;
  uint64_t count=0;
#ifdef FULL_DOMAIN
  for (uint64_t q=0; q<UINT64_C(0x100000000); ++q) {
    if (check((uint32_t)q)) {
      fprintf(stderr,"phase=%08x mismatch\n",(uint32_t)q);
      return 1;
    }
    ++count;
  }
  printf("exhaustive_phases=%llu mismatches=0 table_delta=%d\n",(unsigned long long)count,
    (int)(sizeof spans - sizeof stocktab));
  return 0;
#endif

  for(unsigned i=0;i<256;i++) for(unsigned j=0;j<65536;j++) {
    rng=rng*1664525u+1013904223u;
    uint32_t q=(i<<24)|((j<<8)|(rng>>24));
    bad+=check(q); ++count;
  }
  for(unsigned i=0;i<256;i++) for(unsigned j=0;j<256;j++) {
    bad+=check((i<<24)|j); bad+=check((i<<24)|(0xffffffu-j)); count+=2;
  }
  printf("samples=%llu mismatches=%u table_delta=%d\n",(unsigned long long)count,bad,
    (int)(sizeof spans - sizeof stocktab));
  return bad!=0;
}