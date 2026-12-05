#include "copyfix.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define U UINT32_C
#define SEAL(t) ((t)[3]=dnbox_fix_crc((t),(unsigned)(sizeof(t)/4)))
int main(void) {
    uint16_t base[10]={0,0,0xea80,0x3da9,0,0,0xeac0,0x0202,0,0};
    uint16_t ram[10]; memcpy(ram,base,sizeof(ram));
    uint32_t records[]={0x58494644u,1u,1u,0u,
        4u,U(0x3da9ea80),U(0xfe69ea9f),
        12u,U(0x0202eac0),U(0x4433eac1)};
    SEAL(records);
    records[6]^=4u;
    assert(!dnbox_fix_copy(ram,0,10,records,sizeof(records)/4,0));
    assert(!memcmp(ram,base,sizeof(ram)));
    records[6]^=4u;
    assert(dnbox_fix_copy(ram,0,10,records,sizeof(records)/4,0));
    assert(ram[2]==0xea9f && ram[3]==0xfe69 && ram[6]==0xeac0);
    assert(dnbox_fix_copy(ram,10,20,records,sizeof(records)/4,1));
    assert(ram[6]==0xeac1 && ram[7]==0x4433 && ram[2]==0xea9f);
    memcpy(ram,base,sizeof(ram)); records[7]=8; SEAL(records);
    assert(!dnbox_fix_copy(ram,10,20,records,sizeof(records)/4,1));
    assert(!memcmp(ram,base,sizeof(ram)));
    records[7]=12; records[8]^=1; SEAL(records);
    assert(!dnbox_fix_copy(ram,10,20,records,sizeof(records)/4,1));
    assert(!memcmp(ram,base,sizeof(ram)));
    records[8]^=1; records[9]=0; SEAL(records);
    assert(!dnbox_fix_copy(ram,10,20,records,sizeof(records)/4,1));
    assert(!memcmp(ram,base,sizeof(ram)));
    assert(!dnbox_fix_copy(ram,0,10,records,8,0));
    assert(!dnbox_fix_copy(ram,0,10,records,sizeof(records)/4,2));
    records[0]=0;
    assert(!dnbox_fix_copy(ram,0,10,records,sizeof(records)/4,0));
    uint32_t secondbad[]={0x58494644u,2u,0u,0u,4u,U(0x3da9ea80),U(0xfe69ea9f),
        6u,U(0x00003da9),U(0x4433eac1)};
    secondbad[2]=1u;
    uint32_t overlap[13]={0};
    memcpy(overlap, secondbad, sizeof(secondbad));
    SEAL(overlap);
    assert(!dnbox_fix_copy(ram,0,12,overlap,sizeof(overlap)/4,0));
    assert(!memcmp(ram,base,sizeof(ram)));
    puts("copy-fix records: both slices, exact originals, opcode, overlap, CRC and bounds and partial-write rejection pass");
}

