/* SPDX-License-Identifier: GPL-3.0-only */
/* Exact-package replay for the DnBOX application-only recovery profile.
 * A valid-looking update record inside user data must not erase that sector.
 * cc -std=c11 -O2 -DBOARD_SMK37=1 -DDNBOX_INSTALL_S1_906=1 \
 *    -DDNBOX_SAFE_MODE_RECOVERY=1 tests/ldr_safe_recovery_test.c \
 *    -o /tmp/ldr-safe-recovery-test
 * /tmp/ldr-safe-recovery-test OLD.fwsc RECOVERY.fwsc
 * Run with matching Elite and Pro pairs. No device interfaces are opened. */
#define main original_loader_test_main
#include "ldr_test.c"
#undef main

static uint8_t recovery_pristine[sizeof nor], recovery_before[sizeof nor];
static unsigned recovery_failures;
static unsigned recovery_refusal_reads, recovery_success_reads;

static void recovery_reset(void)
{
    memcpy(nor, recovery_pristine, sizeof nor);
    requests = erases = bad_range = record_cleared = f0_asked = 0;
    tear_at = finish_fault = rx_full = rx_len = now_ms = 0;
}

static void recovery_header(unsigned off, unsigned length)
{
    memset(nor + off, 0, 32);
    memcpy(nor + off, "FSMP", 4);
    nor[off + 4] = 1;
    nor[off + 6] = 1;
    ota_wr32(nor + off + 16, length);
}

static int recovery_data_unchanged(void)
{
    return !memcmp(nor, recovery_before, 0x4000u) && protect_ok() &&
           !memcmp(nor + 0x9D000u, recovery_before + 0x9D000u, 0x10000u) &&
           !memcmp(nor + 0xAF000u, recovery_before + 0xAF000u, 0xC000u) &&
           !memcmp(nor + 0xC2000u, recovery_before + 0xC2000u, 0x10000u) &&
           !memcmp(nor + 0xD6000u, recovery_before + 0xD6000u, 0xD000u);
}

static void recovery_refused(const char *name)
{
    memcpy(recovery_before, nor, sizeof nor);
    int rc = ldr_session();
    recovery_failures += check(name, rc == -20 && requests == recovery_refusal_reads && !erases &&
        !bad_range && !record_cleared && !f0_asked && !memcmp(nor, recovery_before, sizeof nor));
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
    /* The complete package moves FITTAB into flash.bin and removes type 102:
     * eight fewer preflight reads and sixteen fewer write-pass reads. */
    unsigned fittab = entry_of(logical, 102, &len);
    assert(!fittab || len == 4096u);
    recovery_refusal_reads = fittab ? 27u : 19u;
    recovery_success_reads = fittab ? 1804u : 1780u;
    memset(nor, 255, sizeof nor);
    assert(flash_off(old) + T_APP_HI <= old_len);
    memcpy(nor, old + flash_off(old), T_APP_HI);
    protect_fill();
    for (unsigned off = 0x9D000u; off < 0xC0000u; off++) nor[off] = (uint8_t)(off * 13u + 9u);
    for (unsigned off = 0xC2000u; off < 0xD2000u; off++) nor[off] = (uint8_t)(off * 7u + 3u);
    for (unsigned off = 0xD6000u; off < 0xE3000u; off++) nor[off] = (uint8_t)(off * 11u + 5u);
    recovery_header(0xC2000u, 60000u);
    recovery_header(0xD6000u, 50000u);
    /* Put a valid update signature+CRC in EVERY project/settings/boot/owner,
     * recovery-shadow and slot-3 sector, plus all five staging sectors.
     * XDATA is intentionally replaced by the package, so exclude it. */
    for (unsigned off = 0x9D000u; off < 0xC0000u; off += 0x1000u)
        if (off < 0xAD000u || off >= 0xAF000u) put_record_at(off + 0xF00u);
    memcpy(recovery_pristine, nor, sizeof nor);

    recovery_reset();
    memcpy(recovery_before, nor, sizeof nor);
    int rc = ldr_session();
    recovery_failures += check("recovery completes with user-data update signatures",
        rc == 0 && requests == recovery_success_reads && !bad_range && record_cleared && f0_asked);
    recovery_failures += check("project, boot, owner, shadows and all user slots preserved",
        recovery_data_unchanged());
    int staging_erased = 1;
    for (unsigned off = 0xBB000u; off < 0xC0000u; off++) staging_erased &= nor[off] == 255u;
    recovery_failures += check("only staging records, including BFF00, are retired", staging_erased);

    requests = erases = bad_range = record_cleared = f0_asked = 0;
    rc = ldr_session();
    recovery_failures += check("retry keeps foreign record patterns and erases nothing",
        rc == 0 && !erases && !bad_range && recovery_data_unchanged());

    for (unsigned slot = 0; slot < 2u; slot++) {
        char name[96];
        recovery_reset();
        nor[slot ? 0xD6000u : 0xC2000u] = 0;
        snprintf(name, sizeof name, "invalid active %u still refuses at %u with every byte intact",
                 slot + 1u, recovery_refusal_reads);
        recovery_refused(name);

        recovery_reset();
        recovery_header(slot ? 0xB1000u : 0xB0000u, (slot ? 0xD000u : 0x10000u) - 511u);
        snprintf(name, sizeof name, "oversized shadow %u still refuses before record cleanup", slot + 1u);
        recovery_refused(name);
    }
    free(old);
    free(logical);
    printf("safe recovery: %u failures\n", recovery_failures);
    return recovery_failures ? 1 : 0;
}
