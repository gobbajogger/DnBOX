typedef unsigned U;
typedef struct {float base,slope;} Span;
extern float lut[257];
extern Span segments[256];
static __attribute__((always_inline)) inline float mac(float a,float b,float c)
{ __asm__("%0 += %1 * %2 (f)" : "+r"(a) : "r"(b), "r"(c)); return a; }
float stock(U ph) {unsigned i=ph>>24;float a=lut[i];return mac(a,(float)(ph&0xffffffu)*0x1p-24f,lut[i+1]-a);}
float prescale(U ph) {const Span *p=&segments[ph>>24];return mac(p->base,(float)(ph&0xffffffu),p->slope);}
