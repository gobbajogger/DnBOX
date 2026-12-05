#include <stdint.h>
#include <stdio.h>
#include <string.h>
uint32_t reference(uint32_t);
uint32_t candidate(uint32_t);
int main(int argc,char **argv){
 uint64_t count=0;
 uint32_t p=0;
 do {
  if(argc>1 || p<2048 || !(p&1023) ||
    (p&0x1fffffff)<300 || (p&0x1fffffff)>0x1fffffff-300) {
   uint32_t a=reference(p), b=candidate(p);
   if(a!=b){printf("mismatch at %08x: %08x != %08x\n",p,a,b);return 1;}
   ++count;
  }
 } while(++p);
 printf("%llu exact phase conversions\n",(unsigned long long)count);
}
