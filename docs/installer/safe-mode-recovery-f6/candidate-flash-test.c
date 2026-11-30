/* SPDX-License-Identifier: GPL-3.0-only */
/* Actual portable OTA/loader code, an instrumented upstream host adapter, and
 * the application's actual FITTAB predicate. No target hardware is accessed. */
#include DNBOX_AUDIT_ADAPTER
#include DNBOX_FITTAB_HEADER
#include <assert.h>

static uint8_t audit_before[sizeof nor];
static uint8_t audit_refusal[sizeof nor];
static uint8_t expected_fittab[4096], actual_fittab[4096];
static const unsigned keep_ranges[][2] = {
    {0x9D000u, 0xAD000u}, {0xAF000u, 0xBB000u},
    {0xC2000u, 0xD2000u}, {0xD6000u, 0xE3000u}
};

static void read_sample(const char *path, unsigned off, unsigned length)
{
    FILE *f = fopen(path, "rb");
    assert(f && fread(nor + off, 1, length, f) == length && fgetc(f) == EOF);
    fclose(f);
}

static int expected_write(unsigned off)
{
    return (off >= 0x4000u && off < 0x9D000u) ||
           (off >= 0xAD000u && off < 0xAF000u) ||
           (off >= 0xD2000u && off < 0xD6000u) ||
           (off >= 0xE3000u && off < 0xF4000u) ||
           (off >= 0xBF000u && off < 0xC0000u);
}

static void read_app_fittab(uint8_t *out, const uint8_t *flash, uint32_t key)
{
    memcpy(out, flash + 0x9BE00u, 4096);
    ldr_sfc(out, 4096, 0x9BE00u - LDR_APP_LO, key);
}

static void reset_audit(void)
{
    memset(audit_erases, 0, sizeof audit_erases);
    memset(audit_programs, 0, sizeof audit_programs);
    requests = erases = bad_range = record_cleared = f0_asked = tear_at = finish_fault = 0;
    rx_full = rx_len = now_ms = 0;
}

static void print_ranges(const char *name, const unsigned *map, unsigned count, unsigned width)
{
    printf("  %s:", name);
    for (unsigned i = 0; i < count;) {
        if (!map[i]) { ++i; continue; }
        unsigned start = i++;
        while (i < count && map[i]) ++i;
        printf(" [0x%x,0x%x)", start * width, i * width);
    }
    putchar('\n');
}

int main(int argc, char **argv)
{
    assert(argc == 6);
    size_t old_length;
    uint8_t *old = load_logical(argv[1], &old_length);
    logical = load_logical(argv[2], &logical_len);
    uint32_t n, app = entry_of(logical, 0, &n);
    assert(app && n == 0x9D000u);
    uint32_t xd = entry_of(logical, 101, &n); assert(xd && n == 8192);
    assert(!entry_of(logical, 102, &n));
    uint32_t head = entry_of(logical, 104, &n); assert(head && n == 69632);
    uint32_t tail = entry_of(logical, 105, &n); assert(tail && n == 16384);
    uint32_t break1 = entry_of(logical, 106, &n); assert(break1 && n == 60237);
    uint32_t break2 = entry_of(logical, 107, &n); assert(break2 && n == 50061);
    const int old_external_fittab = entry_of(old, 102, &n) != 0;
    assert(FITTAB_READ_OFF == 0x9BE00u);
    memcpy(nor, old + flash_off(old), T_APP_HI);
    uint32_t key;
    assert(!ldr_chip_key(&key));
    read_app_fittab(expected_fittab, logical + app, key);
    assert(fittab_rodata_valid(expected_fittab, 4096, DNBOX_EXPECT_FTR_LENGTH, DNBOX_EXPECT_FTR_CRC));

    for (unsigned mode = 0; mode < 2; ++mode) {
        for (unsigned i = 0; i < sizeof nor; ++i) nor[i] = (uint8_t)(i * 13u + 5u);
        memcpy(nor, old + flash_off(old), T_APP_HI);
        protect_fill();
        read_sample(argv[3], 0xC2000u, 60237u);
        read_sample(argv[4], 0xD6000u, 50061u);
        read_sample(argv[5], 0xB3000u, 16512u);
        /* Both active samples fit. Arbitrary unsupported recovery headers are
         * retained, exercising the corrected loader's admission branch. */
        assert(!memcmp(nor + 0xC2000u, "FSMP", 4));
        assert(!memcmp(nor + 0xD6000u, "FSMP", 4));
        assert(!memcmp(nor + 0xB3000u, "FSMP", 4));
        assert(memcmp(nor + 0xC2000u, logical + break1, 60237));
        assert(memcmp(nor + 0xD6000u, logical + break2, 50061));
        unsigned misleading_records = 0;
        for (unsigned r = 0; r < sizeof keep_ranges / sizeof keep_ranges[0]; ++r)
            for (unsigned sector = keep_ranges[r][0]; sector < keep_ranges[r][1]; sector += 4096u) {
                put_record_at(sector + 0xF00u);
                ++misleading_records;
            }
        assert(misleading_records == 57);
        /* The record-shaped bytes are legitimate arbitrary sample contents.
         * Keep each synthetic sample's data CRC consistent after injecting them. */
        const unsigned sample_offsets[] = {0xC2000u, 0xD6000u, 0xB3000u};
        for (unsigned i = 0; i < 3u; ++i) {
            uint8_t *header = nor + sample_offsets[i];
            ota_wr32(header + 20, x0x_crc32(header + 512, ota_rd32(header + 16)));
        }
        put_record_at(T_REC);
        if (old_external_fittab) {
            if (!mode) memset(nor + 0xFE000u, 255, 4096);
            else {
                memcpy(nor + 0xFE000u, expected_fittab, 4096);
                nor[0xFE000u + FITTAB_RODATA_OFFSET + 16u] ^= 1;
            }
            memcpy(actual_fittab, nor + 0xFE000u, 4096);
        } else {
            if (!mode) memset(nor + 0x9BE00u, 255, 4096);
            else nor[0x9BE00u + FITTAB_RODATA_OFFSET + 16u] ^= 1;
            read_app_fittab(actual_fittab, nor, key);
        }
        assert(!fittab_rodata_valid(actual_fittab, 4096, DNBOX_EXPECT_FTR_LENGTH, DNBOX_EXPECT_FTR_CRC));
        memcpy(audit_before, nor, sizeof nor);
        /* A new entry count/no external FITTAB must not weaken active or
         * restorable-shadow size refusals. Each refusal preserves the entire NOR. */
        const unsigned guards[] = {0xC2000u, 0xD6000u, 0xB0000u, 0xB1000u};
        for (unsigned guard = 0; guard < 4u; ++guard) {
            memcpy(nor, audit_before, sizeof nor);
            const unsigned source = guard & 1u ? 0xD6000u : 0xC2000u;
            const unsigned capacity = guard & 1u ? 0xD000u : 0x10000u;
            memcpy(nor + guards[guard], audit_before + source, 32);
            ota_wr32(nor + guards[guard] + 16, capacity - 511u);
            memcpy(audit_refusal, nor, sizeof nor);
            reset_audit();
            assert(ldr_session() == -20 && requests == 19 && !erases && !record_cleared && !f0_asked);
            assert(!memcmp(nor, audit_refusal, sizeof nor));
            for (unsigned i = 0; i < 4096; ++i) assert(!audit_programs[i]);
        }
        memcpy(nor, audit_before, sizeof nor);
        reset_audit();
        int rc = ldr_session();
        assert(rc == 0 && requests == 1780 && record_cleared == 1 && f0_asked == 1 && !bad_range);
        read_app_fittab(actual_fittab, nor, key);
        assert(fittab_rodata_valid(actual_fittab, 4096, DNBOX_EXPECT_FTR_LENGTH, DNBOX_EXPECT_FTR_CRC));
        assert(!memcmp(actual_fittab, expected_fittab, 4096));
        assert(!memcmp(nor + 0x4000u, logical + app + 0x4000u, 0x99000u));
        assert(!memcmp(nor + 0xAD000u, logical + xd, 8192));
        assert(!memcmp(nor + 0xFE000u, audit_before + 0xFE000u, 4096));
        assert(!memcmp(nor + 0xE3000u, logical + head, 69632));
        assert(!memcmp(nor + 0xD2000u, logical + tail, 16384));
        /* Exact active capacities, shadows, third slot, store and flash head. */
        assert(!memcmp(nor, audit_before, 0x4000));
        assert(!memcmp(nor + 0xC2000u, audit_before + 0xC2000u, 65536));
        assert(!memcmp(nor + 0xD6000u, audit_before + 0xD6000u, 53248));
        assert(!memcmp(nor + 0xB0000u, audit_before + 0xB0000u, 45056));
        assert(!memcmp(nor + 0x9D000u, audit_before + 0x9D000u, 65536));
        assert(!memcmp(nor + 0xAF000u, audit_before + 0xAF000u, 4096));
        assert(protect_ok());
        for (unsigned r = 0; r < sizeof keep_ranges / sizeof keep_ranges[0]; ++r)
            assert(!memcmp(nor + keep_ranges[r][0], audit_before + keep_ranges[r][0],
                           keep_ranges[r][1] - keep_ranges[r][0]));
        for (unsigned i = 0; i < 112; ++i) assert(nor[T_REC + i] == 255u);
        assert(audit_erases[T_REC / 4096u] == 1);
        for (unsigned i = 0; i < sizeof nor; ++i)
            assert(nor[i] == audit_before[i] || expected_write(i));
        for (unsigned i = 0; i < 256; ++i)
            if (audit_erases[i]) assert(expected_write(i * 4096) && expected_write(i * 4096 + 4095));
        for (unsigned i = 0; i < 4096; ++i)
            if (audit_programs[i]) assert(expected_write(i * 256) && expected_write(i * 256 + 255));
        printf("PASS %s %s FITTAB -> embedded app validator true after SFC decode; requests=%u erases=%u; app/controller/XDATA/embedded-FITTAB/bank exact; bundled BREAKs not written; 3 samples/store/shadows/head/protected/external-FITTAB bytes unchanged; %u outside-OTA record patterns preserved; own record retired; 4 oversized active/shadow refusals at request19 preserve all NOR\n",
               old_external_fittab ? "old-d42 external" : "new-f6 embedded", mode ? "corrupt" : "erased", requests, erases, misleading_records);
        print_ranges("erase ranges", audit_erases, 256, 4096);
        print_ranges("program ranges", audit_programs, 4096, 256);
    }
    free(logical);
    free(old);
    return 0;
}
