/* SPDX-License-Identifier: GPL-3.0-only */
/* Offline source-loader replay with the actual old and new package bytes.
 * Build/run instructions and the limits of this check are in README.md. */
#define main original_loader_test_main
#include "../../../tests/ldr_test.c"
#undef main
#include "../../../firmware/src/app/xdata.h"

typedef struct { int8_t top, bot; } capm_t;
typedef struct {
    uint8_t h, pad, first, last;
    const uint8_t *adv, *bw;
    const uint16_t *off;
    const uint8_t *data;
    capm_t cap;
} felucca_font_t;
#include "felucca_font.h"

static void reset_flash(const uint8_t *old, unsigned old_flash, unsigned mode,
                        const uint8_t *old_xdata)
{
    memset(nor, 255, sizeof nor);
    memcpy(nor, old + old_flash, T_APP_HI);
    protect_fill();
    if (mode == 1) memset(nor + T_XD_LO, 0xA5, T_XD_HI - T_XD_LO);
    if (mode == 2) memcpy(nor + T_XD_LO, old_xdata, T_XD_HI - T_XD_LO);
    put_record_at(T_REC);
    requests = erases = bad_range = record_cleared = f0_asked = 0;
    tear_at = finish_fault = rx_full = rx_len = now_ms = 0;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s OLD.fwsc NEW.fwsc\n", argv[0]);
        return 2;
    }
    size_t old_len;
    uint8_t *old = load_logical(argv[1], &old_len);
    logical = load_logical(argv[2], &logical_len);
    unsigned old_flash = flash_off(old), old_font_len = 0, font_len = 0;
    unsigned old_xoff = entry_of(old, 101, &old_font_len);
    unsigned xoff = entry_of(logical, 101, &font_len);
    assert(old_xoff && old_font_len == 8192 && old_xoff + old_font_len <= old_len);
    assert(old_flash + T_APP_HI <= old_len);
    assert(xoff && font_len == 8192 && xoff + font_len <= logical_len);
    assert(FONT_XDATA_LEN == 8062 && FONT_XDATA_CRC32 == 0x94000519u);
    assert(!memcmp(logical + xoff + 16, FONT_XDATA_BLOB, FONT_XDATA_LEN));
    printf("expected len=%u id=%08x\n", FONT_XDATA_LEN, FONT_XDATA_CRC32);

    const char *names[] = {"erased XDATA", "corrupt XDATA", "older valid XDATA"};
    for (unsigned mode = 0; mode < 3; mode++) {
        reset_flash(old, old_flash, mode, old + old_xoff);
        int before = xdata_valid(nor + T_XD_LO, 8192, FONT_XDATA_LEN, FONT_XDATA_CRC32);
        int rc = ldr_session();
        int equal = !memcmp(nor + T_XD_LO, logical + xoff, 8192);
        int after = xdata_valid(nor + T_XD_LO, 8192, FONT_XDATA_LEN, FONT_XDATA_CRC32);
        printf("%s: before=%d rc=%d reads=%u erases=%u bad_range=%u exact_XDATA=%d valid_after=%d\n",
               names[mode], before, rc, requests, erases, bad_range, equal, after);
        assert(!before && rc == 0 && !bad_range && equal && after && protect_ok());
        requests = erases = bad_range = record_cleared = f0_asked = 0;
        rc = ldr_session();
        assert(rc == 0 && !erases && !memcmp(nor + T_XD_LO, logical + xoff, 8192));
        puts("  reinstall: rc=0, erases=0, exact_XDATA=1");
    }
    free(old);
    free(logical);
    return 0;
}
