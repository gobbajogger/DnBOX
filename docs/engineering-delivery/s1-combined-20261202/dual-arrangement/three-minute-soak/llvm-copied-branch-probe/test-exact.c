#include "copyfix.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void *input(const char *p, uint32_t *n)
{
    FILE *f=fopen(p,"rb"); assert(f);
    assert(fseek(f,0,SEEK_END)==0);
    long pos=ftell(f); assert(0<pos && pos<1000000);
    rewind(f);
    void *v=malloc((size_t)pos);
    assert(v && fread(v,1,(size_t)pos,f)==(size_t)pos);
    assert(!fclose(f));
    *n=(uint32_t)pos;
    return v;
}
int main(int argc,char **argv)
{
    assert(argc==2);
    uint32_t split=(uint32_t)strtoul(argv[1],0,10),sz,n,t;
    uint16_t *image=input("exact-original.bin",&sz);
    uint16_t *want=input("exact-patched.bin",&n);
    uint32_t *tbl=input("exact-fixups.bin",&t);
    assert(sz==n && !(t&3u) && !(sz&1u) && split<sz);
    assert(dnbox_fix_copy(image,0,split,tbl,t/4u,0));
    assert(dnbox_fix_copy(image,split,sz,tbl,t/4u,1));
    assert(!memcmp(image,want,sz));
    free(image);free(want);free(tbl);
    puts("Host copy routine matches independent planned bytes for the entire Pro copied-code span");
}
