#include <stdint.h>
typedef union {float f; uint32_t u;} bits;
uint32_t reference(uint32_t phase) {
 return ((bits){.f=(float)phase*0x1p-32f}).u;
}
uint32_t candidate(uint32_t phase) {
 uint32_t u=((bits){.f=(float)phase}).u;
 uint32_t d=u-0x10000000u;
 return d & ((d>>31)-1u);
}
uint32_t conditional(uint32_t phase) {
 uint32_t u=((bits){.f=(float)phase}).u;
 return phase ? u-0x10000000u : 0;
}
uint32_t signed_max(uint32_t phase) {
 int32_t d=(int32_t)(((bits){.f=(float)phase}).u-0x10000000u);
 return d<0 ? 0u : (uint32_t)d;
}
