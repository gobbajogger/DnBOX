#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>
float s1u_sin(uint32_t);
float candidate_s1u_sin(uint32_t);
static void compare(uint32_t p){
  float a=s1u_sin(p),b=candidate_s1u_sin(p);
  if(memcmp(&a,&b,4)){fprintf(stderr,"phase %08x\n",p);assert(0);}
}
int main(void){
  uint64_t n=0;
  for(uint64_t p=0;p<=UINT32_MAX;p+=257) {compare((uint32_t)p);++n;}
  for(unsigned i=0;i<256;i++) for(int j=-64;j<=64;j++){compare((i<<24)+(uint32_t)j);++n;}
  printf("PASS %llu exact float sine outputs, including all 256 quadrant/segment edges\n",(unsigned long long)n);
}
