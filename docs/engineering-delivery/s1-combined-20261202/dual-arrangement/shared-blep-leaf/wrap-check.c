#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef union { float f; uint32_t u; } word;
int main(void) {
 for(uint32_t bits=0x3f800000;bits<=0x40000000;bits++){
  const float shifted=((word){.u=bits}).f;
  float old=shifted-0.5f;
  if(old>=1.0f) old-=1.0f;
  const float reduced=shifted-(shifted>=1.5f?1.5f:0.5f);
  if(((word){.f=old}).u!=((word){.f=reduced}).u) abort();
 }
 puts("8388609 rounded binary32 values in [1,2] match bitwise");
}
