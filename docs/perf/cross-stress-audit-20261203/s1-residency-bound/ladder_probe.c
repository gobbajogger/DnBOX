/* Design probe only: production ladder algebra with staged input.
 * Runtime owner must prove no KR coefficient change within the block. */
#include "fm_mac.h"
struct lp {float h[5];};
#define STEP(P,Q,R,S,T) do { \
    float prev = (S); \
    float u = fm_mac_sub(x, half_fb, prev + (T)); \
    float a = fm_mac_add(u, A, (P) - u); \
    float b = fm_mac_add(a, A, (Q) - a); \
    float c = fm_mac_add(b, A, (R) - b); \
    float d = fm_mac_add(c, A, prev - c); \
    u = fm_mac_sub(x, half_fb, d + prev); \
    float a2 = fm_mac_add(u, A, a - u); \
    float b2 = fm_mac_add(a2, A, b - a2); \
    float c2 = fm_mac_add(b2, A, c - b2); \
    float d2 = fm_mac_add(c2, A, d - c2); \
    (P)=a2; (Q)=b2; (R)=c2; (S)=d2; (T)=d; \
    y=0.5f*((0.0f+d)+d2); \
} while(0)
__attribute__((noinline)) float scalar(struct lp *s, float x, float A, float fb)
{
    float y,half_fb=fb*0.5f;
    STEP(s->h[0],s->h[1],s->h[2],s->h[3],s->h[4]);
    return y;
}
__attribute__((noinline))
void resident(struct lp *restrict s, const float *restrict in, float *restrict out,
              unsigned n, float A, float fb)
{
    if (!n) return;
    float pa=s->h[0],pb=s->h[1],pc=s->h[2],pd=s->h[3],pe=s->h[4];
    float half_fb=fb*0.5f;
    do {
        float y,x=*in++;
        STEP(pa,pb,pc,pd,pe);
        *out++=y;
    } while (--n);
    s->h[0]=pa; s->h[1]=pb; s->h[2]=pc; s->h[3]=pd; s->h[4]=pe;
}
