/* Offline read/write simulation only. Actual d42b9337 loader and protocol sources
 * are included unchanged through the upstream test harness. */
#define main upstream_test_main
#ifndef DNBOX_LDR_TEST_SOURCE
#define DNBOX_LDR_TEST_SOURCE "tests/ldr_test.c"
#endif
#include DNBOX_LDR_TEST_SOURCE
#undef main
#include <assert.h>

static uint8_t pristine[sizeof nor];
static uint8_t before_session[sizeof nor];
static void reset_replay(void) {
    memcpy(nor, pristine, sizeof nor);
    requests = erases = bad_range = record_cleared = f0_asked = tear_at = finish_fault = rx_full = rx_len = now_ms = 0;
}
static void valid_header(unsigned off, unsigned len) {
    memset(nor+off,0,32);
    memcpy(nor+off,"FSMP",4);nor[off+4]=1;nor[off+6]=1;
    ota_wr32(nor+off+16,len);
}
static void result(const char *name,int want,unsigned reads,int no_write) {
    memcpy(before_session,nor,sizeof nor);
    int rc=ldr_session();
    printf("%-36s rc=%d requests=%u erases=%u bad_range=%u record_cleared=%u finish=%u\n",name,rc,requests,erases,bad_range,record_cleared,f0_asked);
    assert(rc==want);
    if(reads) assert(requests==reads);
    if(no_write) assert(!erases && !record_cleared && !f0_asked && !memcmp(nor,before_session,sizeof nor));
    assert(!bad_range);
    assert(protect_ok());
}
int main(int argc,char **argv) {
    assert(argc==3);
    size_t oldlen;
    uint8_t *old=load_logical(argv[1],&oldlen);
    logical=load_logical(argv[2],&logical_len);
    memset(nor,255,sizeof nor);
    memcpy(nor,old+flash_off(old),T_APP_HI);
    protect_fill();put_record_at(T_REC);
    memcpy(pristine,nor,sizeof nor);
    const unsigned addresses[]={0xC2000,0xD6000,0xB0000,0xB1000};
    for(unsigned i=0;i<4;i++) {
        char name[80];
        reset_replay();memset(nor+addresses[i],0,32);
        snprintf(name,sizeof name,"zero header @0x%05x",addresses[i]);result(name,-20,27,1);
        reset_replay();nor[addresses[i]]=0;
        snprintf(name,sizeof name,"one non-FF byte @0x%05x",addresses[i]);result(name,-20,27,1);
        reset_replay();valid_header(addresses[i],i&1?0xD000:0x10000);
        snprintf(name,sizeof name,"oversized FSMP @0x%05x",addresses[i]);result(name,-20,27,1);
    }
    reset_replay();unsigned len,ft=entry_of(logical,102,&len);assert(ft&&len==4096);logical[ft+2048]^=1;
    result("corrupted FITTAB (control)",-15,27,1);logical[ft+2048]^=1;
    reset_replay();result("all headers erased",0,1804,0);assert(record_cleared&&f0_asked&&protect_ok());
    reset_replay();for(unsigned i=0;i<4;i++)valid_header(addresses[i],(i&1?0xD000:0x10000)-512);
    result("all headers exactly fit",0,1804,0);assert(record_cleared&&f0_asked&&protect_ok());
    reset_replay();valid_header(0xC2000,60000);valid_header(0xB0000,0x10000);
    result("valid active, oversized shadow",-20,27,1);
    for(unsigned i=0;i<2;i++) {
        reset_replay();valid_header(0xC2000,60000);valid_header(0xD6000,50000);
        nor[i?0xB1000:0xB0000]=0;
        result(i?"valid active, invalid shadow 2":"valid active, invalid shadow 1",-20,27,1);
    }
    free(old);free(logical);
    puts("PASS: actual loader reproduces request 27 without any erase for every invalid active or shadow header; exact package succeeds with erased/fitting headers.");
    return 0;
}
