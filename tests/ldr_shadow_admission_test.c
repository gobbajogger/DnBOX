/* SPDX-License-Identifier: GPL-3.0-only */
/* Offline replay of the RAM update loader with the published 0.0.28 package.
 * Reuse the existing fake MIDI/NOR harness; no device interfaces are opened.
 *
 * cc -std=c11 -O2 -DBOARD_SMK37=1 -DDNBOX_INSTALL_S1_906=1 \
 *    tests/ldr_shadow_admission_test.c -o /tmp/ldr_shadow_admission_test
 * /tmp/ldr_shadow_admission_test OLD.fwsc 0.0.28.fwsc
 * Run once for each matching Elite/Pro package pair.
 */
#define main original_loader_test_main
#include "ldr_test.c"
#undef main

static uint8_t shadow_pristine[sizeof nor], shadow_before[sizeof nor];
static unsigned shadow_failures, shadow_cases;
static unsigned retired_shadow_sector;
static unsigned shadow_refusal_reads, shadow_success_reads;

static void shadow_reset(void)
{
    memcpy(nor, shadow_pristine, sizeof nor);
    requests = erases = bad_range = record_cleared = f0_asked = 0;
    tear_at = finish_fault = rx_full = rx_len = now_ms = 0;
    retired_shadow_sector = 0;
}

static void shadow_header(unsigned off, unsigned length)
{
    memset(nor + off, 0, 32);
    memcpy(nor + off, "FSMP", 4);
    nor[off + 4] = 1;
    nor[off + 6] = 1;
    ota_wr32(nor + off + 16, length);
}

static void fitting_active_headers(void)
{
    shadow_header(0xC2000u, 60000u);
    shadow_header(0xD6000u, 50000u);
}

static void shadow_result(const char *name, int expected)
{
    memcpy(shadow_before, nor, sizeof nor);
    int rc = ldr_session();
    unsigned want_reads = expected ? shadow_refusal_reads : shadow_success_reads;
    int ok = rc == expected && requests == want_reads && !bad_range && protect_ok();
    if (expected) {
        ok = ok && !erases && !record_cleared && !f0_asked &&
             !memcmp(nor, shadow_before, sizeof nor);
    } else {
        /* The inherited cleanup retires valid update records independently
         * of header admission. Otherwise preserve every shadow byte. */
        ok = ok && record_cleared && f0_asked &&
             !memcmp(nor, shadow_before, 0x4000u) &&
             !memcmp(nor + 0xC2000u, shadow_before + 0xC2000u, 0x10000u) &&
             !memcmp(nor + 0xD6000u, shadow_before + 0xD6000u, 0xD000u);
        for (unsigned off = 0xB0000u; off < 0xB3000u; off += 0x1000u) {
            if (off == retired_shadow_sector) {
                for (unsigned i = 0; i < 0x1000u; i++) ok = ok && nor[off + i] == 255u;
            } else {
                ok = ok && !memcmp(nor + off, shadow_before + off, 0x1000u);
            }
        }
    }
    printf("%s %s: rc=%d requests=%u erases=%u records=%u finish=%u\n",
           ok ? "PASS" : "FAIL", name, rc, requests, erases, record_cleared, f0_asked);
    shadow_cases++;
    shadow_failures += !ok;
}

int main(int argc, char **argv)
{
    assert(argc == 3);
    size_t old_len;
    uint8_t *old = load_logical(argv[1], &old_len);
    logical = load_logical(argv[2], &logical_len);
    unsigned len;
    assert(entry_of(logical, 104, &len) && len == 69632u);
    assert(entry_of(logical, 105, &len) && len == 16384u);
    /* Golden request counts for the original external FITTAB package and the
     * complete package with FITTAB inside flash.bin. The latter omits the
     * eight preflight reads and sixteen write-pass reads of type 102. */
    unsigned fittab = entry_of(logical, 102, &len);
    assert(!fittab || len == 4096u);
    shadow_refusal_reads = fittab ? 27u : 19u;
    shadow_success_reads = fittab ? 1804u : 1780u;
    memset(nor, 255, sizeof nor);
    assert(flash_off(old) + T_APP_HI <= old_len);
    memcpy(nor, old + flash_off(old), T_APP_HI);
    protect_fill();
    put_record_at(T_REC);
    memcpy(shadow_pristine, nor, sizeof nor);

    shadow_reset();
    shadow_result("erased active and recovery headers", 0);
    shadow_reset();
    fitting_active_headers();
    shadow_result("fitting active headers, erased recovery headers", 0);

    const unsigned active[] = {0xC2000u, 0xD6000u};
    const unsigned recovery[] = {0xB0000u, 0xB1000u};
    const unsigned capacity[] = {0x10000u, 0xD000u};
    const char *invalid[] = {"zero", "one non-FF byte", "bad magic", "bad version low",
                             "bad version high", "zero zones", "too many zones"};
    for (unsigned slot = 0; slot < 2u; slot++) {
        char name[100];
        for (unsigned kind = 0; kind < sizeof invalid / sizeof *invalid; kind++) {
            for (unsigned is_shadow = 0; is_shadow < 2u; is_shadow++) {
                unsigned off = is_shadow ? recovery[slot] : active[slot];
                shadow_reset();
                fitting_active_headers();
                if (is_shadow) memset(nor + off, 0xA5, 0x1000u);
                shadow_header(off, capacity[slot] - 512u);
                switch (kind) {
                case 0: memset(nor + off, 0, 32); break;
                case 1: memset(nor + off, 255, 32); nor[off] = 0; break;
                case 2: nor[off] = 'X'; break;
                case 3: nor[off + 4] = 2; break;
                case 4: nor[off + 5] = 1; break;
                case 5: nor[off + 6] = 0; break;
                case 6: nor[off + 6] = 17; break;
                }
                snprintf(name, sizeof name, "%s %u, %s header", is_shadow ? "shadow" : "active",
                         slot + 1, invalid[kind]);
                shadow_result(name, is_shadow ? 0 : -20);
            }
        }

        /* A bad CRC or length cannot turn a recognized recovery header into
         * an absent one: editor.c would still try restoring this header. */
        shadow_reset();
        fitting_active_headers();
        shadow_header(recovery[slot], capacity[slot] - 511u);
        memset(nor + recovery[slot] + 20, 0xA5, 4);
        snprintf(name, sizeof name, "shadow %u, recognized oversized with bad CRC", slot + 1);
        shadow_result(name, -20);

        shadow_reset();
        fitting_active_headers();
        shadow_header(recovery[slot], UINT32_MAX);
        snprintf(name, sizeof name, "shadow %u, recognized maximum length", slot + 1);
        shadow_result(name, -20);

        shadow_reset();
        fitting_active_headers();
        shadow_header(active[slot], capacity[slot] - 511u);
        snprintf(name, sizeof name, "active %u, recognized oversized", slot + 1);
        shadow_result(name, -20);

        shadow_reset();
        fitting_active_headers();
        memset(nor + recovery[slot], 0xA5, 0x1000u);
        shadow_header(recovery[slot], capacity[slot] - 512u);
        nor[recovery[slot] + 6] = 16;
        nor[recovery[slot] + 7] = 255; /* rsv is not part of backup_present. */
        snprintf(name, sizeof name, "shadow %u, 16 zones exactly at capacity", slot + 1);
        shadow_result(name, 0);

        shadow_reset();
        fitting_active_headers();
        put_record_at(recovery[slot] + 0xF00u);
        retired_shadow_sector = recovery[slot];
        snprintf(name, sizeof name, "shadow %u, erased header with update record", slot + 1);
        shadow_result(name, 0);

        shadow_reset();
        fitting_active_headers();
        nor[recovery[slot]] = 0;
        put_record_at(recovery[slot] + 0xF00u);
        retired_shadow_sector = recovery[slot];
        snprintf(name, sizeof name, "shadow %u, unknown header with update record", slot + 1);
        shadow_result(name, 0);

        shadow_reset();
        fitting_active_headers();
        shadow_header(recovery[slot], capacity[slot] - 511u);
        put_record_at(recovery[slot] + 0xF00u);
        snprintf(name, sizeof name, "shadow %u, oversized header blocks record cleanup", slot + 1);
        shadow_result(name, -20);
    }

    shadow_reset();
    if (fittab) {
        logical[fittab + 2048u] ^= 1;
        shadow_result("damaged FITTAB still refuses before writes", -15);
        logical[fittab + 2048u] ^= 1;
    } else {
        unsigned xdata = entry_of(logical, 101, &len);
        assert(xdata && len == 8192u);
        logical[xdata + 2048u] ^= 1;
        shadow_result("damaged XDATA still refuses before writes", -13);
        logical[xdata + 2048u] ^= 1;
    }

    free(old);
    free(logical);
    printf("%u cases, %u failures\n", shadow_cases, shadow_failures);
    return shadow_failures ? 1 : 0;
}
