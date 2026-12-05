import subprocess,sys
from pathlib import Path
p=Path(sys.argv[1])
src=p.read_text()
anchor='static inline uint32_t uac_prime_clear(uint32_t *ring, uint32_t read)'
assert anchor in src, 'exact cold prime helper missing'
begin=src.index(anchor)
end=src.index('\n}\n',begin)+3
fn=src[begin:end]
test=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define UA_N 1536u
#define UA_PRIME 460u
FUNCTION
static void compare(uint32_t read) {
    uint32_t a[UA_N], b[UA_N];
    for (uint32_t i=0;i<UA_N;++i) a[i]=b[i]=UINT32_C(0xabc90000)|i;
    for (uint32_t i=0;i<UA_PRIME;++i) a[(read+i)%UA_N]=0;
    assert(uac_prime_clear(b,read)==(read+UA_PRIME)%UA_N);
    assert(memcmp(a,b,sizeof(a))==0);
}
int main(void) {
    for (uint32_t i=0;i<UA_N+UA_PRIME;i++) compare(i);
    for (uint32_t i=0;i<2*UA_PRIME;i++) compare(UINT32_MAX-i);
    puts("All 1536 valid indices and 1380 malformed and wrapping values matched.");
}
'''.replace('FUNCTION',fn)
w=Path(sys.argv[2])
w.write_text(test)
for flag in ('-O0','-O2'):
    exe=w.with_suffix('.'+flag+'.bin')
    subprocess.run(['cc',flag,'-std=c11','-Werror','-Wall',str(w),'-o',str(exe)],check=True)
    subprocess.run([exe],check=True)
