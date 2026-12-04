#include "dnbox_copyfix_permanent.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static void seal(uint32_t *table) { table[3]=dnbox_fix_crc(table,10); }
static void rejected(const uint32_t *table,uint32_t words,uint32_t end,const uint16_t *orig)
{
    uint16_t ram[8];
    memcpy(ram,orig,sizeof ram);
    assert(!dnbox_fix_permanent_copy(ram,end,table,words));
    assert(!memcmp(ram,orig,sizeof ram));
}
int main(void)
{
    uint32_t ref[10]={DNBOX_COPYFIX_MAGIC,2,0,0,
        0,0x0001ea80,0x1440ea80,8,0x0003eac0,0x2440eac0};
    uint16_t orig[8]={0xea80,1,9,10,0xeac0,3,111,222}, ram[8];
    seal(ref);
    memcpy(ram,orig,sizeof ram);
    assert(dnbox_fix_permanent_copy(ram,16,ref,10));
    assert(ram[0]==0xea80 && ram[1]==0x1440 && ram[4]==0xeac0 && ram[5]==0x2440);
    assert(ram[2]==9 && ram[3]==10 && ram[6]==111 && ram[7]==222);
    rejected(ref,9,16,orig);
    rejected(ref,10,8,orig);
    rejected(ref,10,14,orig);
    uint32_t t[10];
    const unsigned fields[]={0,1,2,3,4,5,6,7,8,9};
    const uint32_t bad[]={0,0xffffffff,1,1,1,0x199ea80,0xeac0,2,0x4eac0,0xea80};
    for(unsigned i=0;i<sizeof fields/sizeof fields[0];++i) {
        memcpy(t,ref,sizeof t);
        t[fields[i]]=bad[i];
        if(fields[i]!=3) seal(t);
        rejected(t,10,16,orig);
    }
    puts("Permanent-only fixups: valid copy and 13 malformed/no-partial-write cases pass");
}
