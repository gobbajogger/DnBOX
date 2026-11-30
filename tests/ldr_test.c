/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments */
/* Host test of the Felucca update loader (firmware/loader/ldr_core.c): a fake
 * host serves a package over the SysEx protocol, the "device" flash starts as
 * another package's flash.bin (as if that firmware were installed).
 *   ldr_test OLD.fwsc NEW.fwsc */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#if BOARD_SMK37                          /* -DBOARD_SMK37=1: SMK-37 Pro packages (fm1pkg_make.py --board smk37) */
#define FELUCCA_ID "ota-SMK-37 Pro_900"
#define T_APP_HI 0x9D000u                   /* end of the app area the loader writes */
#define T_REC 0xBFF00u                      /* the update record (ota.c OTA_RES) */
#define T_ERASE_HI 0xC0000u                 /* nothing erased at or above except FDATA and the FITTAB sector */
#define T_XD_LO 0xAD000u                    /* XDATA: the font region, from the package's xdata.bin (type 101) */
#define T_XD_HI 0xAF000u
#define T_FT_LO 0xFE000u                    /* FITTAB: the fit-table sector, from fittab.bin (type 102) */
#define T_FT_HI 0xFF000u
#define T_FD_LO 0xE5000u                    /* FDATA: the Synth One factory pack, from fdata.bin (type 103) */
#define T_FD_HI 0xF4000u
#else
#define FELUCCA_ID "ota-FM-1_900"
#define T_APP_HI 0x93000u
#define T_REC 0xE4F00u
#define T_ERASE_HI 0xFC000u
#endif
#define FELUCCA_OTA_DRYRUN 0

static uint8_t nor[0x100000], *logical;
static size_t logical_len;
#if DNBOX_INSTALL_S1_906
static uint32_t tear_at, finish_fault;
#define SPLIT_WRITE(off,n) (((off)>=0xD2000u && (off)+(n)<=0xD6000u) || \
                            ((off)>=0xE3000u && (off)+(n)<=0xF4000u))
#else
#define SPLIT_WRITE(off,n) 0
#endif
static uint8_t rx[1024];
static uint32_t rx_len, rx_full, now_ms, requests, erases, bad_range, record_cleared, f0_asked;

static uint32_t pack7(const uint8_t *in, uint32_t n, uint8_t *out)
{
    uint32_t acc = 0, nb = 0, o = 0;
    while (n--) {
        acc |= (uint32_t)*in++ << nb;
        nb += 8;
        while (nb >= 7) { out[o++] = acc & 0x7F; acc >>= 7; nb -= 7; }
    }
    if (nb) out[o++] = acc & 0x7F;
    return o;
}
static uint32_t unpack7h(const uint8_t *in, uint32_t n, uint8_t *out)
{
    uint32_t acc = 0, nb = 0, o = 0;
    while (n--) {
        acc |= (uint32_t)*in++ << nb;
        nb += 7;
        if (nb >= 8) { out[o++] = (uint8_t)acc; acc >>= 8; nb -= 8; }
    }
    return o;
}

static int ota_wire_send(const uint8_t *p, uint32_t n)
{
    uint8_t u[64], m[600];
    uint32_t addr, len, i, s = 0;
    unpack7h(p + 1, n - 2, u);
    if (u[2] == 0x11) return 0;
    addr = u[7] | u[8] << 8 | u[9] << 16 | (uint32_t)u[10] << 24;
    len = u[11] | u[12] << 8 | u[13] << 16;
    requests++;
    memcpy(m, "\x00\x59\x30", 3);
    m[3] = (uint8_t)(len + 8); m[4] = (uint8_t)((len + 8) >> 8); m[5] = 0; m[6] = 0;
    memcpy(m + 7, &addr, 4);
    m[11] = (uint8_t)len; m[12] = (uint8_t)(len >> 8); m[13] = 0;
    if (addr >= 0xE0000000u) {
        f0_asked += addr == 0xF0000000u;
        memset(m + 14, 0, len);
        memcpy(m + 14, "success", 8);
#if DNBOX_INSTALL_S1_906
        if (addr == 0xF0000000u && finish_fault == 1) return 0; /* unplugged */
        if (addr == 0xF0000000u && finish_fault == 2) m[14] ^= 1;
#endif
    } else {
        if (addr + len > logical_len) { printf("read past the package %#x\n", addr); exit(1); }
        memcpy(m + 14, logical + addr, len);
    }
    for (i = 6; i < 14 + len; i++) s += m[i];
    m[14 + len] = (uint8_t)~s;
    rx_len = pack7(m, 15 + len, rx);
    rx_full = 1;
    return 0;
}
static int ota_frame_get(const uint8_t **p, uint32_t *n) { if (!rx_full) return 0; *p = rx; *n = rx_len; return 1; }
static void ota_frame_done(void) { rx_full = 0; }
static uint32_t ota_now_ms(void) { return now_ms; }
static void ota_idle(void) { now_ms++; }
static int ota_erase(uint32_t off) { (void)off; return -1; }
static int ota_prog(uint32_t off, const void *p, uint32_t n) { (void)off; (void)p; (void)n; return -1; }
static int ota_fread(uint32_t off, void *p, uint32_t n) { memcpy(p, nor + off, n); return 0; }
static void ota_show(uint32_t step, int32_t code) { (void)step; (void)code; }
static void ota_commit(const uint8_t *parm) { (void)parm; }
#include "../firmware/src/ota.c"

static int ldr_fread(uint32_t off, void *p, uint32_t n) { memcpy(p, nor + off, n); return 0; }
static int ldr_erase(uint32_t off)
{
    if ((off & 0xFFFu) || off < 0x4000u ||
        (off >= T_ERASE_HI
#if BOARD_SMK37
         && !(off >= T_FT_LO && off < T_FT_HI) && !(off >= T_FD_LO && off < T_FD_HI) && !SPLIT_WRITE(off,4096u)
#endif
        )) bad_range++;
    if (off < 0x4000u || off >= 0xFF000u) { printf("ERASE IN A PROTECTED RANGE %#x\n", off); exit(1); }
    erases++;
    memset(nor + off, 0xFF, 0x1000);
    return 0;
}
static int ldr_prog(uint32_t off, const void *p, uint32_t n)
{
    const uint8_t *s = p;
    uint32_t i;
    if (off < 0x4000u || ((off & 0xFFu) + n) > 256u) bad_range++;
#if BOARD_SMK37
    if (off + n > T_APP_HI &&
        !(off >= T_XD_LO && off + n <= T_XD_HI) &&
        !(off >= T_FT_LO && off + n <= T_FT_HI) &&
        !(off >= T_FD_LO && off + n <= T_FD_HI) && !SPLIT_WRITE(off,n)) bad_range++;   /* app area, XDATA, FITTAB or FDATA */
#else
    if (off + n > T_APP_HI) bad_range++;
#endif
#if DNBOX_INSTALL_S1_906
    if (tear_at && off == tear_at) {
        for (i = 0; i < n/2u; i++) nor[off + i] &= s[i];
        return -1;
    }
#endif
    for (i = 0; i < n; i++) nor[off + i] &= s[i];
    return 0;
}
static void ldr_record_clear(void) { record_cleared++; }
static void ldr_progress(uint32_t done, uint32_t total) { (void)done; (void)total; }
#include "../firmware/loader/ldr_core.c"

static uint8_t *load_logical(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    uint8_t *raw = malloc(0x200000), *lg;
    size_t n, i;
    if (!f) { perror(path); exit(2); }
    n = fread(raw, 1, 0x200000, f);
    fclose(f);
    lg = malloc(n);
    for (i = 0; i < 20; i++) memcpy(lg + i * 47, raw + i * 48, 47);
    memcpy(lg + 20 * 47, raw + 20 * 48, n - 20 * 48);
    *len = n - 20;
    free(raw);
    return lg;
}

static uint32_t flash_off(const uint8_t *lg)        /* flash.bin offset in the logical image */
{
    uint8_t h[0x400];
    uint32_t i, n;
    memcpy(h, lg, sizeof h);
    ota_jl_enc(h, 0x40);
    n = ota_rd16(h + 8);
    for (i = 0; i < n; i++) {
        uint8_t *e = h + 0x40 + i * 0x50u;
        ota_jl_enc(e, 0x50);
        if (ota_rd16(e) == 0) return ota_rd32(e + 8);
    }
    return 0;
}

static uint32_t entry_of(const uint8_t *lg, uint32_t type, uint32_t *len)  /* a file's offset, 0 = none */
{
    uint8_t h[0x400];
    uint32_t i, n;
    memcpy(h, lg, sizeof h);
    ota_jl_enc(h, 0x40);
    n = ota_rd16(h + 8);
    for (i = 0; i < n; i++) {
        uint8_t *e = h + 0x40 + i * 0x50u;
        ota_jl_enc(e, 0x50);
        if (ota_rd16(e) == type) { *len = ota_rd32(e + 12); return ota_rd32(e + 8); }
    }
    return 0;
}

static int check(const char *what, int ok) { printf("%-56s %s\n", what, ok ? "ok" : "FAIL"); return ok ? 0 : 1; }

static void put_record_at(uint32_t at)
{
    uint8_t r[112] = {0};
    r[2] = 0x0D; r[3] = 0x5A; r[4] = 0x01; r[5] = 0x5A; r[6] = 0x41; r[7] = 0x54;
    ota_wr16(r, ota_crc16(r + 2, 78, 0));
    memcpy(nor + at, r, sizeof r);
}

#if BOARD_SMK37
/* the SMK's protected ranges: a pattern, and a valid-looking record in the USRTRIM sector and above it */
static const uint32_t PROT[][2] = {{0xC0000u, 0xC2000u}, {0xF4000u, 0xFE000u}, {0xFF000u, 0x100000u}};
static uint8_t prot_img[sizeof nor];
static void protect_fill(void)
{
    uint32_t i, k;
    for (k = 0; k < sizeof PROT / sizeof PROT[0]; k++)
        for (i = PROT[k][0]; i < PROT[k][1]; i++)
            nor[i] = (uint8_t)(i * 13u + 5u);
    memcpy(nor + 0xC1224u, "trimdat", 8);
    put_record_at(0xC1F00u);                       /* USRTRIM sector: must never be erased */
    put_record_at(0xC0F00u);                       /* BTIF */
    put_record_at(0xF4F00u);                       /* USR */
    memcpy(prot_img, nor, sizeof nor);
}
static int protect_ok(void)
{
    uint32_t k;
    for (k = 0; k < sizeof PROT / sizeof PROT[0]; k++)
        if (memcmp(nor + PROT[k][0], prot_img + PROT[k][0], PROT[k][1] - PROT[k][0]))
            return 0;
    return 1;
}
#else
static void protect_fill(void) {}
static int protect_ok(void) { return 1; }
#endif

#if DNBOX_INSTALL_S1_906
#include <assert.h>
static uint8_t baseline[sizeof nor];
static void sample_from_file(const char *path, unsigned address, unsigned expected)
{
    FILE *f = fopen(path, "rb");
    assert(f && fread(nor + address, 1, expected, f) == expected && fgetc(f) == EOF);
    fclose(f);
}
static void reset_counters(void)
{
    erases = bad_range = record_cleared = f0_asked = tear_at = 0;
}
static void sample_ok(void)
{
    assert(!memcmp(nor+0xC2000u, baseline+0xC2000u, 65536u));
    assert(!memcmp(nor+0xD6000u, baseline+0xD6000u, 53248u));
    assert(!memcmp(nor+0xB0000u, baseline+0xB0000u, 45056u));
    assert(protect_ok() && bad_range == 0);
}
int main(int argc, char **argv)
{
    assert(argc == 5);
    size_t olen;
    uint8_t *old = load_logical(argv[1], &olen);
    logical = load_logical(argv[2], &logical_len);
    uint32_t plen, tlen;
    uint32_t po = entry_of(logical, 104, &plen), to = entry_of(logical, 105, &tlen);
    assert(po && to && plen == 69632 && tlen == 16384);
    memset(nor, 255, sizeof nor);
    memcpy(nor, old + flash_off(old), T_APP_HI);
    protect_fill();
    sample_from_file(argv[3],0xC2000u,60237u);
    sample_from_file(argv[4],0xD6000u,50061u);
    put_record_at(T_REC);
    memcpy(baseline, nor, sizeof nor);
    logical[to+31] ^= 1;
    assert(ldr_session() == -19 && !erases && !memcmp(nor, baseline, sizeof nor));
    logical[to+31] ^= 1;
    {
        uint8_t *save = logical;
        const size_t sl = logical_len;
        logical = old; logical_len = olen;
        assert(ldr_session() == -18 && !erases && !memcmp(nor, baseline, sizeof nor));
        logical = save; logical_len = sl;
    }
    for (unsigned i = 0; i < 2; i++) {
        unsigned off = i ? 0xB0000u : 0xC2000u;
        memcpy(nor+off, baseline+0xC2000u, 512);
        nor[off+16] = 0; nor[off+17] = 255;
        assert(ldr_session() == -20 && !erases && !record_cleared);
        memcpy(nor+off, baseline+off, 512);
    }
    /* The application never treats non-FSMP shadow bytes as a recovery image.
     * Exercise install with leftover non-sample metadata and preserve it exactly. */
    for (unsigned slot = 0; slot < 2; slot++) {
        const uint32_t shadow = 0xB0000u + slot * 4096u;
        memcpy(nor, baseline, sizeof nor);
        memcpy(nor + shadow, "OLD!", 4);
        reset_counters();
        requests = 0;
        const int rc = ldr_session();
        if (rc) fprintf(stderr,"unused shadow %u blocked: rc=%d after %u requests\n", slot+1,rc,requests);
        assert(rc == 0 && record_cleared && f0_asked);
        assert(!memcmp(nor + shadow, "OLD!", 4));
        assert(!memcmp(nor + shadow+4, baseline + shadow+4, 4092u));
        uint32_t fitlen;
        const uint32_t fit = entry_of(logical, 102, &fitlen);
        if (fit) assert(fitlen == 4096u && !memcmp(nor+0xFE000u, logical+fit, fitlen));
        else {
            uint8_t hdrfit[32];
            uint32_t key;
            assert(!ldr_chip_key(&key));
            const uint32_t embedded_fit = 0x9BC00u;
            memcpy(hdrfit, nor + embedded_fit, sizeof hdrfit);
            ldr_sfc(hdrfit, sizeof hdrfit, embedded_fit - LDR_APP_LO, key);
            assert(!memcmp(hdrfit, "FTB1", 4));
            if (memcmp(hdrfit + 16, "FTR1", 4)) {
                const uint32_t legacy_tables = embedded_fit + 0x580u;
                memcpy(hdrfit, nor + legacy_tables, sizeof hdrfit);
                ldr_sfc(hdrfit, sizeof hdrfit, legacy_tables - LDR_APP_LO, key);
                assert(!memcmp(hdrfit, "FTR1", 4));
            }
        }
        assert(!memcmp(nor+0xC2000u, baseline+0xC2000u, 65536u));
        assert(!memcmp(nor+0xD6000u, baseline+0xD6000u, 53248u));
        assert(protect_ok() && bad_range == 0);
    }
    for (unsigned slot = 0; slot < 2; slot++) {
        const uint32_t shadow = 0xB0000u + slot * 4096u;
        memcpy(nor, baseline, sizeof nor);
        memcpy(nor + shadow, baseline + 0xC2000u, 32);
        nor[shadow+17] = 255;
        reset_counters();
        assert(ldr_session() == -20 && !erases && !record_cleared);
    }
    memcpy(nor, baseline, sizeof nor);
    memcpy(nor + 0xC2000u, "OLD!", 4);
    reset_counters();
    assert(ldr_session() == -20 && !erases && !record_cleared);
    for (unsigned sector = 0; sector < 21; sector++) {
        memcpy(nor, baseline, sizeof nor);
        reset_counters();
        const unsigned start = sector < 4 ? 0xD2000u + sector*4096u : 0xE3000u + (sector-4)*4096u;
        tear_at = start + 256u;
        assert(ldr_session() == -10 && !record_cleared && !f0_asked);
        sample_ok();
        tear_at = 0;
        assert(ldr_session() == 0 && record_cleared && f0_asked);
        assert(!memcmp(nor+0xE3000u, logical + po, plen));
        assert(!memcmp(nor+0xD2000u, logical + to, tlen));
        sample_ok();
    }
    for (unsigned fault = 1; fault <= 2; fault++) {
        memcpy(nor, baseline, sizeof nor);
        reset_counters();
        finish_fault = fault;
        assert(ldr_session() != 0 && f0_asked && !record_cleared);
        assert(!memcmp(nor + T_REC, baseline + T_REC, 112));
        sample_ok();
        finish_fault = 0;
        reset_counters();
        assert(ldr_session() == 0 && f0_asked && record_cleared && erases == 1);
        sample_ok();
    }
    puts("PASS: 21 interrupted-sector and 2 final-handshake resumes; unchanged five BREAKs, recovery shadows and protected regions; corrupt, missing and oversized inputs refused before writes");
    return 0;
}
#else
int main(int argc, char **argv)
{
    size_t olen;
    uint8_t *old, head[0x4000];
    uint32_t ofo, nfo;
    int bad = 0, rc;
    if (argc < 3) { printf("usage: ldr_test OLD.fwsc NEW.fwsc\n"); return 2; }
    old = load_logical(argv[1], &olen);
    logical = load_logical(argv[2], &logical_len);
    ofo = flash_off(old);
    nfo = flash_off(logical);
    /* device: OLD installed, plus a valid update record (FM-1 0xE4F00, SMK 0xBFF00) */
    memset(nor, 0xFF, sizeof nor);
    memcpy(nor, old + ofo, T_APP_HI);
    protect_fill();
    memcpy(head, nor, sizeof head);
    put_record_at(T_REC);
    rc = ldr_session();
    printf("  rc %d, %u requests, %u sector erases\n", rc, requests, erases);
    bad += check("install completes", rc == 0);
    bad += check("app area == the new package's flash.bin", !memcmp(nor + 0x4000, logical + nfo + 0x4000, T_APP_HI - 0x4000));
    bad += check("flash head [0, 0x4000) untouched", !memcmp(nor, head, sizeof head));
    bad += check("finish asked (0xF0000000)", f0_asked >= 1);
    bad += check("update record cleared (RAM + flash)", record_cleared && nor[T_REC + 6u] == 0xFF);
    bad += check("no write outside the allowed windows", bad_range == 0);
    /* same package again: nothing to erase */
    erases = 0; requests = 0;
    rc = ldr_session();
    bad += check("re-run with the same package erases nothing", rc == 0 && erases == 0);
    /* a package for another chip key is refused before any erase */
    {
        uint8_t save = logical[nfo + 0x4000 + 5];
        logical[nfo + 0x4000 + 5] ^= 0x5A;           /* app area head no longer decrypts */
        memcpy(nor, old + ofo, T_APP_HI);
        erases = 0;
        rc = ldr_session();
        bad += check("foreign key / damaged app head refused, nothing erased", rc == -6 && erases == 0);
        logical[nfo + 0x4000 + 5] = save;
    }
#if BOARD_SMK37
    {   /* XDATA: written from xdata.bin when the package has one, else left; the store around it never */
        static uint8_t store[0x13000];
        uint32_t xlen = 0, xo = entry_of(logical, 101u, &xlen), k;
        memcpy(nor, old + ofo, T_APP_HI);
        for (k = 0; k < sizeof store; k++)
            nor[0x9D000u + k] = (uint8_t)(k * 7u + 3u);
        memcpy(store, nor + 0x9D000u, sizeof store);
        put_record_at(T_REC);
        erases = 0; bad_range = 0;
        rc = ldr_session();
        bad += check("install with XDATA state completes", rc == 0 && bad_range == 0);
        if (xo) {
            bad += check("XDATA 0xAD000..0xAEFFF == the package's xdata.bin", xlen == T_XD_HI - T_XD_LO &&
                         !memcmp(nor + T_XD_LO, logical + xo, xlen));
            bad += check("store 0x9D000..0xACFFF and owner tag 0xAF000 untouched",
                         !memcmp(nor + 0x9D000u, store, T_XD_LO - 0x9D000u) &&
                         !memcmp(nor + 0xAF000u, store + (0xAF000u - 0x9D000u), 0x1000u));
            erases = 0;
            rc = ldr_session();
            bad += check("re-run: XDATA already equal, nothing erased", rc == 0 && erases == 0);
            logical[xo + 100] ^= 0x01;                   /* damaged xdata.bin: refused before any erase */
            memcpy(nor, old + ofo, T_APP_HI);
            erases = 0;
            rc = ldr_session();
            bad += check("damaged xdata.bin refused (CRC), nothing erased", rc == -13 && erases == 0);
            logical[xo + 100] ^= 0x01;
        } else {
            bad += check("no xdata.bin: store and XDATA sectors untouched",
                         !memcmp(nor + 0x9D000u, store, sizeof store));
        }
    }
    {   /* FITTAB: written from fittab.bin when the package has one, else left; USR and key_mac never */
        uint32_t flen = 0, fo = entry_of(logical, 102u, &flen), k;
        uint8_t usr[0xA000], key[0x1000], gap[0x1000];
        memcpy(usr, nor + 0xF4000u, sizeof usr);
        memcpy(key, nor + 0xFF000u, sizeof key);
        for (k = 0; k < sizeof gap; k++)
            nor[T_FT_LO + k] = (uint8_t)(k * 11u + 9u);
        memcpy(gap, nor + T_FT_LO, sizeof gap);
        put_record_at(T_REC);
        erases = 0; bad_range = 0;
        rc = ldr_session();
        bad += check("install with FITTAB state completes", rc == 0 && bad_range == 0);
        if (fo) {
            bad += check("FITTAB 0xFE000..0xFEFFF == the package's fittab.bin", flen == T_FT_HI - T_FT_LO &&
                         !memcmp(nor + T_FT_LO, logical + fo, flen));
            bad += check("USR 0xF4000..0xFDFFF and key_mac 0xFF000 untouched",
                         !memcmp(nor + 0xF4000u, usr, sizeof usr) && !memcmp(nor + 0xFF000u, key, sizeof key));
            erases = 0;
            rc = ldr_session();
            bad += check("re-run: FITTAB already equal, nothing erased", rc == 0 && erases == 0);
            logical[fo + 100] ^= 0x01;                   /* damaged fittab.bin: refused before any erase */
            memcpy(nor + T_FT_LO, gap, sizeof gap);
            erases = 0;
            rc = ldr_session();
            bad += check("damaged fittab.bin refused (CRC), nothing erased", rc == -15 && erases == 0);
            logical[fo + 100] ^= 0x01;
        } else {
            bad += check("no fittab.bin: FITTAB sector untouched",
                         !memcmp(nor + T_FT_LO, gap, sizeof gap));
        }
    }
    {   /* FDATA: written from fdata.bin when the package has one, else left; the sample slots below and
         * USR above never */
        static uint8_t slots[T_FD_LO - 0xC2000u], gap[T_FD_HI - T_FD_LO];
        uint32_t dlen = 0, dof = entry_of(logical, 103u, &dlen), k;
        uint8_t usr[0xA000];
        for (k = 0; k < sizeof slots; k++)
            nor[0xC2000u + k] = (uint8_t)(k * 5u + 1u);
        memcpy(slots, nor + 0xC2000u, sizeof slots);
        for (k = 0; k < sizeof gap; k++)
            nor[T_FD_LO + k] = (uint8_t)(k * 3u + 7u);
        memcpy(gap, nor + T_FD_LO, sizeof gap);
        memcpy(usr, nor + 0xF4000u, sizeof usr);
        put_record_at(T_REC);
        erases = 0; bad_range = 0;
        rc = ldr_session();
        bad += check("install with FDATA state completes", rc == 0 && bad_range == 0);
        bad += check("sample slots 0xC2000..0xE4FFF and USR 0xF4000.. untouched",
                     !memcmp(nor + 0xC2000u, slots, sizeof slots) && !memcmp(nor + 0xF4000u, usr, sizeof usr));
        if (dof) {
            bad += check("FDATA 0xE5000..0xF3FFF == the package's fdata.bin", dlen == T_FD_HI - T_FD_LO &&
                         !memcmp(nor + T_FD_LO, logical + dof, dlen));
            erases = 0;
            rc = ldr_session();
            bad += check("re-run: FDATA already equal, nothing erased", rc == 0 && erases == 0);
            logical[dof + 100] ^= 0x01;                  /* damaged fdata.bin: refused before any erase */
            memcpy(nor + T_FD_LO, gap, sizeof gap);
            erases = 0;
            rc = ldr_session();
            bad += check("damaged fdata.bin refused (CRC), nothing erased", rc == -17 && erases == 0);
            logical[dof + 100] ^= 0x01;
        } else {
            bad += check("no fdata.bin: FDATA region untouched", !memcmp(nor + T_FD_LO, gap, sizeof gap));
        }
    }
#endif
    bad += check("protected ranges untouched (SMK: BTIF, USRTRIM, USR, key_mac)", protect_ok());
    printf("%s\n", bad ? "LOADER TEST FAILED" : "loader test passed");
    return bad != 0;
}

#endif
