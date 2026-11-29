/* SPDX-License-Identifier: GPL-3.0-only */
#include "s1u.h"
#include "fastmath.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define S1C_FASTMATH 1
#define S1U_TWO_PI 6.28318530718f
#define expf fm_expf
#define cosf fm_cosf
#define s1u_phaser_block reference_block
#define s1u_phaser_run reference_run
/* Frozen pre-optimization scalar reference. */
/* SPDX-License-Identifier: GPL-3.0-only */
/* ---- phaser ---- */
/* In this interval the original reducer subtracts three positive zeros and
 * adding pi/2 cannot reach pi. Keep the original cosine at other angles. */
static inline float phaser_product(float v, float angle)
{
#ifdef S1C_FASTMATH
    if (fm_fabsf(angle) <= 1.0f)
        return v == 0.0f ? v : v * fm_sin_pi(angle + 0.5f * FM_PI);
#endif
    return v * cosf(angle);
}

static float phaser_ch(float r[4][3], float *fb, float in, float lfo, float f4, float f5, float fbk, float sr)
{
    float w = 0.5f * (S1U_TWO_PI * 800.0f - S1U_TWO_PI * 100.0f) * (1.0f - lfo) + S1U_TWO_PI * 100.0f;
    float m = 1.5f, t[4];
    int k;
    for (k = 0; k < 4; k++) { t[k] = phaser_product(r[k][1], m * w / sr); m *= 1.5f; }
    float r40 = -((f5 * t[0] + f4 * r[0][2]) - (in + fbk * *fb));
    float r30 = f5 * (t[0] - t[1]) + r[0][2] + f4 * (r40 - r[1][2]);
    float r20 = f5 * (t[1] - t[2]) + r[1][2] + f4 * (r30 - r[2][2]);
    float r10 = f5 * (t[2] - t[3]) + r[2][2] + f4 * (r20 - r[3][2]);
    float out = f4 * r10 + f5 * t[3] + r[3][2];
    float nw[4] = {r40, r30, r20, r10};
    for (k = 0; k < 4; k++) { r[k][2] = r[k][1]; r[k][1] = nw[k]; }
    *fb = out;
    return out;
}
void s1u_phaser_block(s1u_phaser *p, float *l, float *r, float pm, float rate, float width, float fbk, float sr, s1u_phaser_width *cache)
{
    if (pm == 0.0f) return;
    /* Both channels use the same width and sample rate for this sample. */
    if (width != cache->width) {
        const float g = expf(-3.14159f * width / sr);
        cache->f4 = g * g;
        cache->f5 = -2.0f * g;
        cache->width = width;
    }
    const float f4 = cache->f4, f5 = cache->f5;
#ifdef S1C_FASTMATH
    float phase = fm_wrap_pi(p->ph), quadrature = phase + 0.5f * FM_PI;
    if (quadrature >= FM_PI) quadrature -= FM_TWO_PI;
    float sl = fm_sin_pi(phase), cl = fm_sin_pi(quadrature);
#else
    float sl = sinf(p->ph), cl = cosf(p->ph);
#endif
    p->ph += 0.10472f * rate / sr;
    if (p->ph > S1U_TWO_PI) p->ph -= S1U_TWO_PI;
    float pl = phaser_ch(p->rec[0], &p->out[0], *l, sl, f4, f5, fbk, sr);
    float pr = phaser_ch(p->rec[1], &p->out[1], *r, cl, f4, f5, fbk, sr);
    *l = (1.0f - pm) * *l + pm * pl; *r = (1.0f - pm) * *r + pm * pr;
}

void s1u_phaser_run(s1u_phaser *p, float *l, float *r, float pm, float rate, float width, float fbk, float sr)
{
    s1u_phaser_width cache = {__builtin_nanf("")};
    s1u_phaser_block(p,l,r,pm,rate,width,fbk,sr,&cache);
}


#undef s1u_phaser_block
#undef s1u_phaser_run
#undef phaser_product
#define phaser_product candidate_product
#define phaser_ch candidate_ch
#include "s1u_phaser.inc"
int main(void){
 unsigned n=0;
 const float rates[]={1000.f,8000.f,32000.f,44100.f,48000.f,96000.f};
 for(unsigned sr=0;sr<sizeof rates/sizeof *rates;sr++)
 for(unsigned mask=0;mask<256;mask++) {
  s1u_phaser a={0}; a.ph=mask*(6.28f/256);
  for(unsigned i=0;i<8;i++) a.rec[i/4][i%4][1]=(mask&(1u<<i))?-0.f:0.f;
  s1u_phaser b=a;
  s1u_phaser_width x={-1,0,0},y=x;
  for(unsigned k=0;k<512;k++){
   float l=k==64?-.4f:k%2?0.f:-0.f, r=k==160?.7f:k%3?-0.f:0.f;
   float v=l,w=r, mix=k%19?0.67f:0.f, width=k<128?790.f:33.f, fb=mask%2?.53f:-.22f;
   reference_block(&a,&l,&r,mix,23.4f,width,fb,rates[sr],&x);
   s1u_phaser_block(&b,&v,&w,mix,23.4f,width,fb,rates[sr],&y);
   assert(!memcmp(&a,&b,sizeof a)&&!memcmp(&x,&y,sizeof x)&&!memcmp(&l,&v,4)&&!memcmp(&r,&w,4));
   n++;
  }
 }
 printf("PASS %u sample transitions, signed-zero histories, impulses, tails, rate fallback, width/mix changes, bit-identical stereo and all phaser/cache state\n",n);
}
