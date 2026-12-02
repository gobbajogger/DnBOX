from pathlib import Path
import re,sys,tempfile,subprocess
base,candidate=map(Path,sys.argv[1:])
def extract(p,n):
 s=p.read_text()
 m=re.search(r"static int zero_bytes\(.*?\n\}",s,re.S)
 assert m
 s=m[0].replace('zero_bytes',n)
 return s.replace('while (len >= 16u) {','while (len >= 16u) { b16++;')
c=r'''
#include <stdint.h>
#define DNBOX_DIAG_IDLE_SCAN16 1
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <sys/mman.h>
#include <unistd.h>
static unsigned b16;
BASE
CANDIDATE
int main(void) {
 unsigned count=0;
 size_t ps=sysconf(_SC_PAGESIZE);
 uint8_t *mem=mmap(0,ps*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 assert(mem!=MAP_FAILED && !mprotect(mem+ps,ps,PROT_NONE));
 for(unsigned n=0;n<=1024;n++) {
  uint8_t *p=mem+ps-n;
  memset(p,0,n);
  assert(ref(p,n)==1 && cand(p,n)==1); ++count;
  for(unsigned j=0;j<n;j++) {
   p[j]=(uint8_t)(1u<<(j&7u));
   assert(ref(p,n)==0 && cand(p,n)==0); p[j]=0; ++count;
  }
 }
 unsigned prior=b16;
 assert(cand(mem,1024));
 assert(b16-prior==64 && "aligned idle histories must use the tested grouped workspace scan");
 printf("%u exact scan comparisons\n",count+1);
}
'''.replace('BASE',extract(base,'ref')).replace('CANDIDATE',extract(candidate,'cand'))
with tempfile.TemporaryDirectory() as t:
 p=Path(t);s=p/'test.c';e=p/'test'
 s.write_text(c);subprocess.run(['cc','-O2','-D_GNU_SOURCE','-Werror',str(s),'-o',str(e)],check=True)
 subprocess.run([str(e)],check=True)
