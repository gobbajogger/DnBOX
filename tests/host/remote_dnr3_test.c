/* SPDX-License-Identifier: GPL-3.0-only */
/* DNR3 Remote protocol (REMOTE-FW-PROTOCOL v3.0 section 8, items 1-15) on the whole app: the host
 * simulator (host/x0x_host.c without its script main) with app/remote_dnr3.c in the UI's unit. Frames
 * go to remote_dnr3_frame(); replies and NOTIFYs come back through remote_dnr3_out() (host_remote_sink).
 * The codec here is written from the spec and checked against the Web Remote's byte vectors.
 * Build: tests/host/remote_dnr3_test.sh (needs build/gen from host/build_host.sh). */
#include <stdint.h>
static const uint8_t *usb_test_frame;
static uint32_t usb_test_length, usb_test_arrival, usb_test_room = 192u;
static int usb_test_reset, usb_test_count_credit;
static int ota_frame_get(const uint8_t **p, uint32_t *n)
{
    *p = usb_test_frame; *n = usb_test_length;
    return *p != 0;
}
static void ota_frame_done(void) { usb_test_frame = 0; }
static int remote_dnr3_usb_room(uint32_t n) { return usb_test_room >= n; }
static int remote_dnr3_usb_current(uint32_t now) { return !usb_test_reset && now - usb_test_arrival < 20u; }
static int usb_test_emit(const uint8_t *p, uint32_t n);
#define REMOTE_DNR3_USB_TEST 1
#define REMOTE_DNR3_EMIT usb_test_emit
#define main x0x_host_main
#include "../../host/x0x_host.c"
#undef main

#if BOARD_SMK37
static uint8_t test_clip_mode, test_clip_busy;
uint8_t smk_clip_mode_on(void) { return test_clip_mode; }
uint8_t smk_padcal_on(void) { return 0; }
uint8_t smk_padcal_draw(uint32_t w, uint32_t h) { (void)w; (void)h; return 0; }
void smk_padcal_enter(void) {}
uint8_t smk_clip_lcd_draw(uint32_t w, uint32_t h) { (void)w; (void)h; return 0; }
void smk_clip_lcd_force(void) {}
uint8_t smk_clip_wait(void) { return 0; }
uint8_t smk_ck_ext(void) { return 0; }
uint8_t smk_ck_flash_busy(void) { return test_clip_busy; }
uint8_t smk_ck_knobs_owned(void) { return 0; }
uint8_t smk_ck_panel(uint32_t *last, uint32_t force) { (void)last; (void)force; return 0; }
uint8_t smk_clip_history_button(uint8_t button, uint8_t pressed, uint8_t patch_held)
{ (void)button; (void)pressed; (void)patch_held; return 0; }
uint8_t smk_clip_transport_button(uint8_t button, uint8_t pressed)
{ (void)button; (void)pressed; return 0; }
void smk_play_note_button(uint8_t pressed, uint8_t home_held) { (void)pressed; (void)home_held; }
void smk_apc_transport_led_set(uint8_t note, uint8_t velocity) { (void)note; (void)velocity; }
uint8_t smk_apc_transport_led_state(uint8_t note) { (void)note; return 0; }
void smk_apc_clock_tick(void) {}
void smk_apc_clock_start(void) {}
void smk_apc_clock_position(uint32_t sixteenths) { (void)sixteenths; }
void smk_ck_midi_stop(void) {}
int smc_connected(void) { return 0; }
/* This fixture models disconnected SMC; project_smc_runtime_test.c covers
 * the production SMC project-active/reset implementation. */
/* This link does not include smc_mixer.c. ui.c still asks whether an SMC solo holds the project. */
int smc_project_active(void) { return 0; }
void smc_project_reset(void) {}
void smc_frame(void) {}
void smc_poll(void) {}
int smc_midi_host(uint32_t pkt) { (void)pkt; return 0; }
/* Presentation lives in smc_mixer.c; this fixture is disconnected SMC / live-rec only. */
void smc_ui_cancel(void) {}
int smc_ui_active(void) { return 0; }
void smc_ui_draw(void) {}
void smc_ui_clip_show(int n, const char *name, const char *value)
{ (void)n; (void)name; (void)value; }
#endif

/* Chicago/Miami stay active through release tails; inspect key ownership. */

static int fails, checks;
#define CHECK(c, ...) do { checks++; if (!(c)) { fails++; printf("  FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

/* ---- the wire, from the spec ---- */
#define NF 64
static uint8_t of[NF][256];
static uint32_t on[NF];
static int nof;
static void sink(const uint8_t *f, uint32_t n)
{
    if (nof < NF && n <= 256u) { memcpy(of[nof], f, n); on[nof] = n; }
    nof++;
}
static int usb_test_emit(const uint8_t *p, uint32_t n)
{
    if (!remote_dnr3_usb_room(n))
        return 0;
    if (usb_test_count_credit)
        usb_test_room -= ((n + 2u) / 3u) * 3u;
    remote_dnr3_out(p, n);
    return 1;
}
static uint32_t crc32_ref(const uint8_t *p, uint32_t n)        /* zlib CRC-32, bitwise */
{
    uint32_t c = 0xFFFFFFFFu;
    while (n--) { c ^= *p++; for (int k = 0; k < 8; k++) c = c & 1u ? c >> 1 ^ 0xEDB88320u : c >> 1; }
    return ~c;
}
static uint8_t P[256];
static int pn;
static void p7(uint32_t v) { P[pn++] = (uint8_t)(v & 127u); }
static void pu(uint32_t v, int k) { while (k--) { p7(v); v >>= 7; } }
static uint32_t gu(const uint8_t *a, int k) { uint32_t v = 0; while (k--) v = v << 7 | a[k]; return v; }
static uint32_t frame_mk(uint8_t *f, int major, int op, int sq, const uint8_t *pl, int len)
{
    uint32_t c, n;
    f[0] = 0xF0, f[1] = 0x7D, f[2] = 0x44, f[3] = 0x4E, f[4] = (uint8_t)major, f[5] = (uint8_t)op;
    f[6] = (uint8_t)(sq & 127), f[7] = (uint8_t)(sq >> 7 & 127), f[8] = (uint8_t)(len & 127), f[9] = (uint8_t)(len >> 7);
    memcpy(f + 10, pl, (size_t)len);
    c = crc32_ref(f + 5, 5u + (uint32_t)len);
    n = 10u + (uint32_t)len;
    for (int k = 0; k < 5; k++, c >>= 7) f[n++] = (uint8_t)(c & 127u);
    f[n++] = 0xF7;
    return n;
}
static int tx(const uint8_t *f, uint32_t n) { nof = 0; return remote_dnr3_frame(f + 1, n - 2u); }
typedef struct { int op, seq, len, status; uint32_t rev; const uint8_t *pl, *fl; int ok; } rep_t;
static int parse(int i, rep_t *r)                                /* frame i of the capture: 0 = valid */
{
    const uint8_t *f = of[i];
    uint32_t n = on[i], len;
    memset(r, 0, sizeof *r);
    if (n < 16u || n > 256u || f[0] != 0xF0 || f[1] != 0x7D || f[2] != 0x44 || f[3] != 0x4E || f[4] != 3 || f[n - 1] != 0xF7)
        return -1;
    for (uint32_t k = 1; k + 1 < n; k++) if (f[k] & 0x80u) return -2;
    len = gu(f + 8, 2);
    if (len != n - 16u) return -3;
    if (crc32_ref(f + 5, 5u + len) != gu(f + 10 + len, 5)) return -4;
    r->op = f[5], r->seq = (int)gu(f + 6, 2), r->len = (int)len, r->pl = f + 10;
    if (r->op == 0x7F) r->rev = gu(r->pl, 4), r->status = -1, r->fl = r->pl + 5, r->ok = 1;
    else r->status = r->pl[0], r->rev = gu(r->pl + 1, 4), r->fl = r->pl + 5, r->ok = 1;
    return 0;
}
static uint32_t epoch;
static int sq_next = 1;
static uint8_t F[300];
static uint32_t Fn;
/* one request (P/pn as payload): exactly one reply, valid, to this op and seq */
static rep_t req(int op)
{
    rep_t r;
    int sq = sq_next++ & 0x3FFF;
    Fn = frame_mk(F, 3, op, sq, P, pn);
    pn = 0;
    if (tx(F, Fn) != 0 || nof != 1 || parse(0, &r) || r.op != (op | 0x40) || r.seq != sq) {
        printf("  FAIL op %02X: handled/frames/reply wrong (nof %d)\n", op, nof);
        fails++;
        memset(&r, 0, sizeof r);
        r.status = -9;
    }
    return r;
}
static void ep(void) { pu(epoch, 4); }
static int autokeep = 1;                                           /* KEEPALIVE every second, out of the capture */
static void tick(uint32_t ms)
{
    while (ms--) {
        run_ms(1);
        if (autokeep && epoch && !(now_ms % 1000u)) {
            uint8_t f[32], pl[4] = {(uint8_t)(epoch & 127u), (uint8_t)(epoch >> 7 & 127u), (uint8_t)(epoch >> 14 & 127u), (uint8_t)(epoch >> 21 & 127u)};
            uint32_t n = frame_mk(f, 3, 0x06, 0, pl, 4);
            int was = nof;
            (void)remote_dnr3_frame(f + 1, n - 2u);
            nof = was;
        }
        remote_dnr3_tick(now_ms);
    }
}
static uint32_t rev_now(void) { rep_t r = req(0x30); return r.rev; }
static int notifies(int kind, rep_t *last)                        /* NOTIFYs of a kind in the capture */
{
    int c = 0;
    rep_t r;
    for (int i = 0; i < nof && i < NF; i++)
        if (!parse(i, &r) && r.op == 0x7F && r.fl[-1] == kind) { c++; if (last) *last = r; }
    return c;
}
static uint8_t S[300];
static uint32_t Sn;
static void open_lease(uint32_t mask)
{
    rep_t r;
    pu(0x1234, 4);
    r = req(0x01);
    CHECK(r.status == 0, "OPEN ok (%d)", r.status);
    epoch = gu(r.fl, 4);
    CHECK(gu(r.fl + 4, 2) == 2000u, "lease 2000 ms");
    ep(); pu(mask, 4);
    r = req(0x08);
    CHECK(r.status == 0, "WATCH ok");
}
static void keep(void) { rep_t r; ep(); r = req(0x06); CHECK(r.status == 0, "KEEPALIVE ok"); }
static int pset(int kind, int a, int b, int c, int expect, int v, int *out)
{
    rep_t r;
    ep(); p7(kind); p7(a); p7(b); p7(c); pu(expect, 2); pu(v, 2);
    r = req(0x12);
    if (out && r.status == 0) *out = (int)gu(r.fl + 4, 2);
    return r.status;
}
static int pget(int kind, int a, int b, int c, int *max)
{
    rep_t r;
    p7(1); p7(kind); p7(a); p7(b); p7(c);
    r = req(0x11);
    if (r.status) return -2;
    *max = (int)gu(r.fl + 7, 2);
    return gu(r.fl + 5, 2) == 0x3FFFu ? -1 : (int)gu(r.fl + 5, 2);
}
static int sset(int part, int pat, int step, int expect, const uint8_t *rec, int n, rep_t *out)
{
    rep_t r;
    ep(); p7(part); p7(pat); p7(step); pu(expect, 2);
    for (int i = 0; i < n; i++) p7(rec[i]);
    r = req(0x21);
    if (out) *out = r;
    return r.status;
}
static int sget(int part, int pat, int step, int track, uint8_t *rec)
{
    rep_t r;
    p7(part); p7(pat); p7(step); if (track >= 0) p7(track);
    r = req(0x20);
    if (r.status) return -1;
    memcpy(rec, r.fl + 3, (size_t)(r.len - 8));
    return r.len - 8;
}
static void clksrc(int v) { pref_set(PR(R_CLKSRC, 0, 0, 0), v); tick(60); }   /* GLO > MIDI > CLOCK SOURCE (ui_frame applies it) */
static uint32_t pcrc(int pat) { return crc32_ref((const uint8_t *)&proj.pat[pat], sizeof(pattern_t)) & 0x3FFFu; }
static void unpack7(const uint8_t *s, uint32_t n, uint8_t *d)     /* ed_put7 */
{
    while (n) {
        uint32_t k = n < 7u ? n : 7u;
        for (uint32_t j = 0; j < k; j++) d[j] = (uint8_t)(s[1 + j] | ((s[0] >> j & 1u) << 7));
        s += k + 1, d += k, n -= k;
    }
}
static int hex(const char *h, uint8_t *b) { int n = 0; while (h[0] && h[1]) { unsigned v; sscanf(h, "%2x", &v); b[n++] = (uint8_t)v; h += 2; } return n; }

/* ---- 1 framing ---- */
static void t1_framing(void)
{
    uint8_t v[300];
    int n, before_bpm = (int)rd_bpm10();
    uint32_t rev0;
    rep_t r;
    /* the Web Remote's vectors (dnr3-vectors.json v1): CRC, pack7 and a HELLO request */
    CHECK(x0x_crc32("123456789", 9) == 0xCBF43926u && crc32_ref((const uint8_t *)"DNR3", 4) == 0x786BEE7Cu, "[1] CRC-32 vectors");
    {
        static const uint8_t raw[8] = {0x80, 0x81, 0x82, 0x83, 0x84, 0x85, 0x86, 0x87};
        rd.nout = 0; rd_put7(raw, 8);
        n = hex("7f000102030405060107", v);
        CHECK(rd.nout == n && !memcmp(RD_OUT, v, (size_t)n), "[1] ed_put7 vector");
    }
    n = hex("f07d444e030001000100031e67262301f7", v);
    CHECK(tx(v, (uint32_t)n) == 0 && nof == 1 && !parse(0, &r) && r.op == 0x40 && r.status == 0, "[1] Remote's HELLO vector accepted");
    if (r.ok) {
        /* reply layout = the vector's (42 B: status rev proto minor sha23 board caps4 NPAT NSTEPS 11 2 clip clk hz) */
        CHECK(r.len == 42 && r.fl[0] == 3 && r.fl[1] == 0 && r.fl[25] == 3 && r.fl[30] == 32 && r.fl[31] == 64 &&
              r.fl[32] == 11 && r.fl[33] == 2 && r.fl[36] == 50, "[1] HELLO reply layout as the vector (len %d)", r.len);
    }
    open_lease(0);
    rev0 = rev_now();
    /* a valid TEMPO write, then each malformed copy: BAD, nothing changes, no rev bump */
    ep(); pu(1337, 2);
    {
        uint8_t m[300], F[300];
        uint32_t k, Fn = frame_mk(F, 3, 0x27, 77, P, pn);
        pn = 0;
        memcpy(m, F, Fn); m[4] = 5;                                  /* bad header (major) */
        CHECK(tx(m, Fn) == 0 && nof == 1 && !parse(0, &r) && r.status == 2, "[1] bad major -> BAD");
        memcpy(m, F, Fn); m[8]++;                                    /* bad length field */
        CHECK(tx(m, Fn) == 0 && nof == 1 && !parse(0, &r) && r.status == 2, "[1] bad len -> BAD");
        memcpy(m, F, Fn); m[12] |= 0x80;                             /* a byte >= 0x80 */
        CHECK(tx(m, Fn) == 0 && nof == 1 && !parse(0, &r) && r.status == 2, "[1] byte >= 0x80 -> BAD");
        memcpy(m, F, Fn); m[Fn - 3] ^= 1;                            /* bad CRC */
        CHECK(tx(m, Fn) == 0 && nof == 1 && !parse(0, &r) && r.status == 2, "[1] bad CRC -> BAD");
        memset(m, 0x11, sizeof m);                                   /* over-long: 257 B */
        k = frame_mk(m, 3, 0x27, 78, m + 40, 241);
        CHECK(k == 257 && tx(m, k) == 0 && nof == 1 && !parse(0, &r) && r.status == 2, "[1] over-long -> BAD");
        CHECK(tx(m, 10) == 0 && nof == 1 && !parse(0, &r) && r.status == 2, "[1] too short -> BAD");
        CHECK((int)rd_bpm10() == before_bpm && rev_now() == rev0, "[1] no state change and no rev bump after malformed frames");
        CHECK(tx(F, Fn) == 0 && nof == 1 && !parse(0, &r) && r.status == 0 && rd_bpm10() == 1337u, "[1] the valid frame applies");
    }
}
/* ---- 2 DNR2 and FL ---- */
static void t2_dnr2_fl(void)
{
    uint8_t f[64] = {0xF0, 0x7D, 0x44, 0x4E, 0x02, 0x10, 0x05};
    rep_t r;
    f[50] = 0xF7;
    CHECK(tx(f, 51) == 0 && nof == 1 && !parse(0, &r) && r.op == 0x50 && r.status == 6 && r.len == 5, "[2] DNR2 frame -> UNSUPPORTED");
    {
        static const uint8_t fl[] = {0xF0, 0x7D, 0x46, 0x4C, 0x01, 0xF7};   /* FL INFO */
        static const uint8_t fl9[] = {0xF0, 0x7D, 0x46, 0x4C, 0x09, 0x41, 0x00, 0xF7}; /* FL PROJECT export */
        CHECK(tx(fl, sizeof fl) == -1 && nof == 0, "[2] FL INFO is not DNR3's (left for ed_handle)");
        CHECK(tx(fl9, sizeof fl9) == -1 && nof == 0, "[2] FL PROJECT is not DNR3's");
    }
}
/* ---- 3 lease ---- */
static void t3_lease(void)
{
    rep_t r;
    uint32_t e;
    autokeep = 0;
    tick(2100);                                                      /* the lease of [1] runs out */
    epoch = 0;
    ep(); pu(1300, 2);
    r = req(0x27);
    CHECK(r.status == 8 && r.len == 5, "[3] write without OPEN -> DENIED (%d)", r.status);
    open_lease(0);
    e = epoch;
    pu(0x999, 4);
    r = req(0x01);
    CHECK(r.status == 3, "[3] second client's OPEN while live -> BUSY (%d)", r.status);
    epoch = e + 1; ep(); pu(1300, 2);
    r = req(0x27);
    CHECK(r.status == 4, "[3] wrong epoch -> STALE (%d)", r.status);
    epoch = e;
    tick(1500); keep(); tick(1500);
    ep(); pu(1310, 2);
    r = req(0x27);
    CHECK(r.status == 0, "[3] KEEPALIVE renews (3000 ms after OPEN: %d)", r.status);
    tick(2001);
    ep(); pu(1320, 2);
    r = req(0x27);
    CHECK(r.status == 8, "[3] expiry after 2000 ms -> DENIED (%d)", r.status);
    pu(0x999, 4);
    r = req(0x01);
    CHECK(r.status == 0, "[3] another client may OPEN after expiry");
    epoch = gu(r.fl, 4);
    ep(); r = req(0x07);
    CHECK(r.status == 0, "[3] CLOSE ok");
    pu(0x1234, 4);
    r = req(0x01);
    CHECK(r.status == 0, "[3] CLOSE frees: a new client OPENs");
    epoch = gu(r.fl, 4);
    autokeep = 1;
}
/* ---- 4 PARAM over every pref_t the pages show ---- */
static pref_t refs[1500];
static int nrefs;
static void add_ref(pref_t r)
{
    if (r.kind == R_NONE || r.kind == R_HDR || r.kind == R_SECTION || r.kind == R_ACT) return;
    for (int i = 0; i < nrefs; i++) if (!memcmp(&refs[i], &r, sizeof r)) return;
    if (nrefs < 1500) refs[nrefs++] = r;
}
static void t4_param(void)
{
    static pages_t pgs;
    int v, max, i, k, unsup = 0, sets = 0;
    rep_t r;
    for (int view = 0; view < NVIEWS; view++)
        for (int part = 0; part < NPARTS; part++)
            for (int mix = 0; mix < NPARTS; mix++) {
                if (view == V_GEN && !part_is_303(part)) continue;   /* the panel opens GEN on a 303 only */
                memset(&pgs, 0, sizeof pgs);
                describe_pages(&pgs, 0, view, part, mix, ui.sel);
                for (i = 0; i < pgs.n && i < MAXPAGES; i++) for (k = 0; k < 4; k++) add_ref(pgs.r[i][k]);
                for (i = 0; i < pgs.nmore && i < MAXMORE; i++) add_ref(pgs.more[i]);
            }
    printf("  remote-dnr3: %d page values\n", nrefs);
    CHECK(nrefs > 100, "[4] the page walk finds the panel's values (%d)", nrefs);
    for (i = 0; i < nrefs; i++) {
        pref_t a = refs[i];
        const x0x_param_t *d = pref_desc(a);
        if (!d) continue;
        p7(a.kind); p7(a.a); p7(a.b); p7(a.c);
        r = req(0x10);
        if (r.status) { unsup++; printf("  FAIL [4] DESCRIBE kind %d a %d b %d c %d -> %d\n", a.kind, a.a, a.b, a.c, r.status); fails++; continue; }
        {
            const uint8_t *q = r.fl;
            int nl = (int)strlen((const char *)q);
            int ok = !strncmp((const char *)q, d->name, 6) && (nl == (int)strlen(d->name) || nl == 6);
            q += nl + 1;
            ok = ok && gu(q, 2) == d->max && gu(q + 2, 2) == d->def;
            CHECK(ok, "[4] DESCRIBE == pref_desc for kind %d a %d b %d c %d (%s)", a.kind, a.a, a.b, a.c, d->name);
        }
        v = pget(a.kind, a.a, a.b, a.c, &max);
        CHECK(v == pref_get(a) && max == d->max, "[4] PARAM_GET == pref_get kind %d a %d b %d c %d (%d vs %d)", a.kind, a.a, a.b, a.c, v, pref_get(a));
        if (rd_pref_ok(a.kind, a.a, a.b, a.c) != 1 || pref_read_only(a)) continue;
        {
            int orig = pref_get(a), got = -1, st;
            keep();
            st = pset(a.kind, a.a, a.b, a.c, 0x3FFF, 0, &got);
            CHECK(st == 0 && got == pref_get(a) && pget(a.kind, a.a, a.b, a.c, &max) == got, "[4] PARAM_SET min kind %d a %d b %d c %d", a.kind, a.a, a.b, a.c);
            st = pset(a.kind, a.a, a.b, a.c, 0x3FFF, d->max, &got);
            CHECK(st == 0 && got == pref_get(a) && got <= d->max, "[4] PARAM_SET max kind %d a %d b %d c %d", a.kind, a.a, a.b, a.c);
            st = pset(a.kind, a.a, a.b, a.c, 0x3FFF, d->max + 1, &got);
            CHECK(st == 0 && got <= d->max && got == pref_get(a), "[4] PARAM_SET max+1 clamps kind %d a %d b %d c %d", a.kind, a.a, a.b, a.c);
            (void)pset(a.kind, a.a, a.b, a.c, 0x3FFF, orig, 0);
            sets++;
        }
    }
    printf("  remote-dnr3: %d values set (min, max, max+1)\n", sets);
    CHECK(!unsup && sets > 50, "[4] every page value is DESCRIBEd and the writable ones set");
    /* expect mismatch: CONFLICT, nothing applied */
    {
        int cur = pref_get(PR(R_SWING, 0, 0, 0)), got;
        CHECK(pset(R_SWING, 0, 0, 0, (cur + 1) & 0x3FFF, 10, 0) == 5 && pref_get(PR(R_SWING, 0, 0, 0)) == cur, "[4] expect mismatch -> CONFLICT");
        CHECK(pset(R_SWING, 0, 0, 0, cur, 10, &got) == 0 && got == 10, "[4] expect match applies");
    }
    /* flash-writing / radio / device kinds: UNSUPPORTED, unchanged */
    {
        static const uint8_t ks[] = {R_AUTOSAVE, R_BT, R_USBFULL, R_CLKSRC, R_SMC_ROLE};
        for (i = 0; i < (int)sizeof ks; i++) {
            int was = pref_get(PR(ks[i], 0, 0, 0));
            CHECK(pset(ks[i], 0, 0, 0, 0x3FFF, was ? 0 : 1, 0) == 6 && pref_get(PR(ks[i], 0, 0, 0)) == was, "[4] kind %d -> UNSUPPORTED", ks[i]);
        }
        CHECK(pset(R_MIDICH, 0, 0, 0, 0x3FFF, 3, 0) == 6, "[4] R_MIDICH -> UNSUPPORTED");
        CHECK(pset(R_ENG, 0, 99, 0, 0x3FFF, 3, 0) == 2 && pset(60, 0, 0, 0, 0x3FFF, 3, 0) == 2, "[4] a bad address -> BAD");
    }
    /* one NOTIFY PARAM per write */
    {
        rep_t last;
        int got;
        ep(); pu(1, 4); (void)req(0x08);
        tick(200);
        CHECK(pset(R_ENG, T_909, 0, 0, 0x3FFF, 33, &got) == 0, "[4] PARAM_SET 909 BD");
        nof = 0;
        tick(100);
        CHECK(notifies(0, &last) == 1 && last.fl[0] == R_ENG && last.fl[1] == T_909 && last.fl[2] == 0 && last.fl[3] == 0 &&
              (int)gu(last.fl + 4, 2) == got, "[4] NOTIFY PARAM once with the stored value (%d)", notifies(0, 0));
    }
}
/* ---- 5 STEP ---- */
static int midi_has(FILE *f, int status, int note)                /* the MIDI log: "ms: SS NN VV" */
{
    char line[96];
    unsigned ms, s, n, v;
    int c = 0;
    rewind(f);
    while (fgets(line, sizeof line, f))
        if (sscanf(line, "%u ms: %x %x %x", &ms, &s, &n, &v) == 4 && (int)s == status && (int)n == note && v) c++;
    return c;
}
static void t5_step(void)
{
    uint8_t rec[8], got[8];
    rep_t r;
    int pat = 3;
    keep();
    /* 909: voice 0 and the accent row, first / last / beyond len */
    proj.pat[pat].drum[0].len = 16;
    static const int steps[3] = {0, 63, 40};
    for (int t = 0; t < 2; t++)
        for (int i = 0; i < 3; i++) {
            int tr = t ? NDRUM : 0, s = steps[i];
            uint32_t *w = (tr == NDRUM ? proj.pat[pat].drum[0].accent : proj.pat[pat].drum[0].hit[tr]);
            rec[0] = (uint8_t)tr, rec[1] = 1, rec[2] = 127;
            CHECK(sset(0, pat, s, pcrc(pat), rec, 3, &r) == 0 && sm_get(w, s) && r.fl[3] == tr && r.fl[4] == 1 &&
                  gu(r.fl + 6, 2) == pcrc(pat), "[5] 909 track %d step %d set (reply pattern_crc)", tr, s);
            CHECK(sget(0, pat, s, tr, got) == 3 && got[0] == tr && got[1] == 1, "[5] STEP_GET 909 track %d step %d", tr, s);
            rec[1] = 0;
            CHECK(sset(0, pat, s, 0x3FFF, rec, 3, 0) == 0 && !sm_get(w, s), "[5] 909 track %d step %d clear", tr, s);
        }
    /* drum velocity lane */
    rec[0] = 2, rec[1] = 1, rec[2] = 40;
    CHECK(sset(1, pat, 5, 0x3FFF, rec, 3, 0) == 0 && sget(1, pat, 5, 2, got) == 3 && got[1] == 1 && got[2] == 40, "[5] 808 step velocity 40");
    rec[2] = 0;
    CHECK(sset(1, pat, 5, 0x3FFF, rec, 3, 0) == 0 && sget(1, pat, 5, 2, got) == 3 && got[2] == 0, "[5] velocity 0 = the accent law");
    /* 303: flag packing round trip */
    {
        static const uint8_t b[6] = {36, G_NOTE, 1, 1, 90, 15};
        const bstep_t *st = &proj.pat[pat].bass[1].step[63];
        CHECK(sset(3, pat, 63, 0x3FFF, b, 6, &r) == 0 && st->note == 36 && st->velocity == 90 &&
              st->flags == (G_NOTE | BS_ACCENT | BS_SLIDE | 15u << BS_END_SHIFT), "[5] 303 B step 63 packs gate/accent/slide/end");
        CHECK(sget(3, pat, 63, -1, got) == 6 && !memcmp(got, b, 6), "[5] 303 STEP_GET round trip");
        static const uint8_t t2[6] = {40, G_TIE, 0, 0, 0, 0};
        CHECK(sset(2, pat, 0, 0x3FFF, t2, 6, 0) == 0 && bstep_gate(&proj.pat[pat].bass[0].step[0]) == G_TIE &&
              sget(2, pat, 0, -1, got) == 6 && !memcmp(got, t2, 6), "[5] 303 A tie step 0");
        static const uint8_t bad[6] = {40, 3, 0, 0, 0, 0};
        CHECK(sset(2, pat, 1, 0x3FFF, bad, 6, 0) == 2, "[5] 303 gate 3 -> BAD");
    }
    /* BREAK: step 31, slice on a 16th */
    {
        uint8_t b[2] = {1, 0};
        CHECK(sset(4, pat, 31, 0x3FFF, b, 2, 0) == 0 && (proj.pat[pat].brk.steps >> 31 & 1u), "[5] BREAK step 31 on");
        b[1] = 32;
        CHECK(sset(4, pat, 3, 0x3FFF, b, 2, 0) == 0 && proj.pat[pat].brk.slice[3] == 32 && (proj.pat[pat].brk.steps >> 3 & 1u), "[5] BREAK slice 32 on step 3");
        CHECK(sget(4, pat, 3, -1, got) == 2 && got[0] == 1 && got[1] == 32, "[5] BREAK STEP_GET");
        b[1] = 5;
        CHECK(sset(4, pat, 20, 0x3FFF, b, 2, 0) == 2 && sset(4, pat, 32, 0x3FFF, b, 2, 0) == 2, "[5] BREAK slice past 16 / step 32 -> BAD");
    }
    /* expect_crc conflict: nothing written */
    {
        uint32_t c = pcrc(pat);
        rec[0] = 4, rec[1] = 1, rec[2] = 127;
        CHECK(sset(0, pat, 9, (c + 1) & 0x3FFF, rec, 3, 0) == 5 && pcrc(pat) == c && !sm_get(proj.pat[pat].drum[0].hit[4], 9),
              "[5] expect_crc mismatch -> CONFLICT, nothing written");
    }
    /* the sequencer then plays it: 909 BD on step 4 of an empty pattern, 303 A note 48 on step 2 */
    {
        FILE *log = tmpfile();
        int pp = 9;
        memset(&proj.pat[pp].drum[0], 0, sizeof proj.pat[pp].drum[0]);
        memset(proj.pat[pp].bass[0].step, 0, sizeof proj.pat[pp].bass[0].step);
        proj.pat[pp].drum[0].len = 16; proj.pat[pp].bass[0].len = 16;
        seq.mute = seq.vmute = 0; seq.part_off = 0;
        for (int k = 0; k < NTRACKS; k++) seq.pcue[k] = (uint8_t)pp;
        seq.send_notes = 1;
        clksrc(SEQ_CLK_INT);
        tick(10);
        midi_log = log;
        seq_start(&seq); tick(2500); seq_stop(&seq); tick(20);
        CHECK(midi_has(log, 0x90 | seq.ch[0], 36) == 0 && midi_has(log, 0x90 | seq.ch[2], 48) == 0, "[5] empty pattern: no notes (control)");
        rec[0] = 0, rec[1] = 1, rec[2] = 127;
        CHECK(sset(0, pp, 4, 0x3FFF, rec, 3, 0) == 0, "[5] BD on step 4");
        {
            static const uint8_t n48[6] = {48, G_NOTE, 0, 0, 0, 0};
            CHECK(sset(2, pp, 2, 0x3FFF, n48, 6, 0) == 0, "[5] 303 A note 48 on step 2");
        }
        fflush(log);
        midi_log = 0; log = tmpfile(); midi_log = log;
        seq_start(&seq); tick(2500); keep(); seq_stop(&seq); tick(20);
        fflush(log);
        midi_log = 0;
        CHECK(midi_has(log, 0x90 | seq.ch[0], 36) >= 1, "[5] the sequencer plays the Remote's 909 step");
        CHECK(midi_has(log, 0x90 | seq.ch[2], 48) >= 1, "[5] the sequencer plays the Remote's 303 step");
        fclose(log);
        seq.send_notes = 0;
    }
}
/* ---- 6 PART_SET ---- */
static int part_set(int part, int pat, int field, int v, int *out)
{
    rep_t r;
    ep(); p7(part); p7(pat); p7(field); pu(v, 2);
    r = req(0x22);
    if (out && !r.status) *out = (int)gu(r.fl + 3, 2);
    return r.status;
}
static void t6_part(void)
{
    int got, pat = 4;
    keep();
    CHECK(part_set(0, pat, 0, 64, &got) == 0 && got == 64 && proj.pat[pat].drum[0].len == 64, "[6] 909 len 64");
    CHECK(part_set(1, pat, 0, 1, &got) == 0 && got == 1 && proj.pat[pat].drum[1].len == 1, "[6] 808 len 1");
    CHECK(part_set(1, pat, 0, 0, 0) == 2 && part_set(1, pat, 0, 65, 0) == 2, "[6] len 0 / 65 -> BAD");
    CHECK(part_set(0, pat, 1, RATE_8, &got) == 0 && got == RATE_8 && proj.pat[pat].drum[0].rate == RATE_8, "[6] 909 rate");
    CHECK(part_set(2, pat, 2, DIR_PINGPONG, &got) == 0 && proj.pat[pat].bass[0].dir == DIR_PINGPONG, "[6] 303 A dir");
    CHECK(part_set(3, pat, 3, 30, &got) == 0 && got == 30 && proj.pat[pat].bass[1].transpose == 30, "[6] 303 B transpose");
    CHECK(part_set(3, pat, 0, 48, &got) == 0 && proj.pat[pat].bass[1].len == 48, "[6] 303 B len");
    CHECK(part_set(0, pat, 4, 60, &got) == 0 && got == 60 && proj.pat[pat].swing == 60, "[6] swing on part 0");
    CHECK(part_set(1, pat, 4, 60, 0) == 6 && part_set(2, pat, 4, 60, 0) == 6, "[6] swing only on part 0");
    CHECK(part_set(4, pat, 1, RATE_8, &got) == 0 && got == RATE_8 && proj.pat[pat].brk.rate == RATE_8, "[6] BREAK rate");
    CHECK(part_set(0, pat, 2, 1, 0) == 6, "[6] dir on a drum part -> UNSUPPORTED");
}
/* ---- 7 PATTERN_DUMP ---- */
static void t7_dump(void)
{
    static uint8_t buf[sizeof(pattern_t) + 128];
    uint32_t off = 0, total = 0;
    int pat = 3, ok = 1, frames = 0;
    rep_t r;
    while (1) {
        p7(pat); pu(off, 2); p7(112);
        r = req(0x23);
        if (r.status) { ok = 0; break; }
        total = gu(r.fl + 3, 2);
        uint32_t c = r.fl[5];
        if (r.fl[0] != pat || gu(r.fl + 1, 2) != off) ok = 0;
        unpack7(r.fl + 6, c, buf + off);
        if (gu(r.fl + 6 + c + (c + 6) / 7, 2) != pcrc(pat)) ok = 0;
        off += c; frames++;
        if (!c || off >= total) break;
    }
    CHECK(ok && total == sizeof(pattern_t) && off == total && !memcmp(buf, &proj.pat[pat], sizeof(pattern_t)),
          "[7] concatenated chunks == proj.pat[%d] (%u B, %d frames), CRC matches", pat, total, frames);
    p7(pat); pu(sizeof(pattern_t) + 1, 2); p7(10);
    CHECK(req(0x23).status == 2, "[7] offset past total -> BAD");
    p7(32); pu(0, 2); p7(10);
    CHECK(req(0x23).status == 2, "[7] pattern 32 -> BAD");
    p7(pat); pu(sizeof(pattern_t), 2); p7(10);
    r = req(0x23);
    CHECK(r.status == 0 && r.fl[5] == 0, "[7] offset == total: empty chunk");
}
/* ---- 8 CUE and Program Change ---- */
static void pc(int ch, int pp) { host_midi_put(0xCu | (uint32_t)(0xC0 | ch) << 8 | (uint32_t)pp << 16); }
static void t8_cue(void)
{
    rep_t r, last;
    int k, launched_at = -1;
    keep();
    ep(); pu(1u << 2, 4); (void)req(0x08);
    clksrc(SEQ_CLK_INT);
    for (k = 0; k < NTRACKS; k++) seq.pcue[k] = 0, proj.pat[0].drum[0].len = 16;
    tick(10);
    seq_start(&seq); tick(300);
    CHECK(seq.playing, "[8] playing");
    ep(); p7(0); p7(5);
    r = req(0x24);
    CHECK(r.status == 0 && r.fl[2] == 0 && r.fl[7] == 5 && seq.pcue[0] == 5, "[8] CUE while playing: pcue in the reply");
    nof = 0;
    tick(5);
    CHECK(seq.ppat[0] == 0, "[8] not launched before the bar");
    for (k = 0; k < 4000 && launched_at < 0; k++) {
        int pos = seq.t[0].pos;
        tick(1);
        if (seq.ppat[0] == 5) launched_at = pos;
        if (!(k % 1000)) keep();
    }
    tick(40);
    CHECK(launched_at >= 0 && seq.t[0].pos < 2, "[8] launched at the bar (step %d)", seq.t[0].pos);
    CHECK(notifies(7, &last) >= 1 && last.fl[0] == 5, "[8] NOTIFY PATTERN on the launch");
    ep(); p7(1); p7(7); (void)req(0x24);
    ep(); p7(1); p7(127);
    r = req(0x24);
    CHECK(r.status == 0 && seq.pcue[1] == 0xFF && r.fl[8] == 127, "[8] 127 cancels the cue");
    keep(); tick(1500); keep();
    CHECK(seq.ppat[1] != 7, "[8] a cancelled cue never launches");
    seq_stop(&seq); tick(30);
    ep(); p7(127); p7(9);
    r = req(0x24);
    tick(5);
    CHECK(r.status == 0 && seq.ppat[0] == 9 && seq.ppat[4] == 9, "[8] CUE all while stopped sets ppat");
    /* Program Change on a part's channel */
    pc(seq.ch[2], 12); tick(5);
    CHECK(seq.ppat[2] == 12 && seq.ppat[3] == 9, "[8] PC on 303 A's channel cues 303 A (stopped: now)");
    seq_start(&seq); tick(50);
    pc(seq.ch[3], 13); tick(10);
    CHECK(seq.pcue[3] == 13 && seq.ppat[3] == 9, "[8] PC while playing: cued for the bar");
    pc(seq.ch[3], 127); tick(10);
    CHECK(seq.pcue[3] == 0xFF, "[8] PC 127 cancels");
    pc(seq.ch[3], 40); tick(10);
    CHECK(seq.pcue[3] == 0xFF, "[8] PC 32..126 ignored");
    seq_stop(&seq); tick(30);
    {
        int ch = 15, used = 0;
        for (k = 0; k < NTRACKS; k++) used |= seq.ch[k] == ch;
        CHECK(!used, "[8] channel 16 is no part's");
        uint8_t before[NTRACKS];
        for (k = 0; k < NTRACKS; k++) before[k] = seq.ppat[k];
        pc(ch, 20); tick(5);
        for (k = 0; k < NTRACKS; k++) CHECK(seq.ppat[k] == before[k] && seq.pcue[k] == 0xFF, "[8] PC on a non-part channel ignored (part %d)", k);
    }
#if BOARD_SMK37
    test_clip_mode = 1;
    pc(seq.ch[2], 21); tick(5);
    CHECK(seq.ppat[2] == 12, "[8] PC ignored in clip mode");
    test_clip_mode = 0;
#endif
}
/* ---- 9 TRANSPORT ---- */
static int transport(int a) { rep_t r; ep(); p7(a); r = req(0x26); return r.status ? -r.status : r.fl[0]; }
static void t9_transport(void)
{
    keep();
    clksrc(SEQ_CLK_INT);
    CHECK(seq.clk_src == SEQ_CLK_INT, "[9] clock source INTERNAL");
    host_midi_put(0xFu | 0xFAu << 8); tick(20);
    CHECK(!seq.playing, "[9] INTERNAL drops FA (why TRANSPORT exists)");
    CHECK(transport(1) == 1, "[9] play: playing 1 in the reply");
    tick(20);
    CHECK(seq.playing, "[9] internal clock: play edge");
    tick(500);
    CHECK(transport(0) == 0, "[9] stop reply");
    tick(20);
    CHECK(!seq.playing, "[9] stop edge");
    CHECK(transport(2) == 1, "[9] continue");
    tick(20);
    CHECK(seq.playing, "[9] continue edge");
    CHECK(transport(3) == -2, "[9] action 3 -> BAD");
    transport(0); tick(20);
    /* external clock running: DENIED; FA/FC still run it */
    clksrc(SEQ_CLK_EXT);
    host_midi_put(0xFu | 0xFAu << 8);
    for (int k = 0; k < 48; k++) { host_midi_put(0xFu | 0xF8u << 8); tick(20); }
    CHECK(seq.ext && seq.playing, "[9] FA + clock under EXTERNAL: playing");
    keep();
    CHECK(transport(0) == -8 && seq.playing, "[9] external clock -> DENIED, still playing");
    host_midi_put(0xFu | 0xFCu << 8); tick(20);
    CHECK(!seq.playing, "[9] FC under EXTERNAL stops");
    tick(1000);
    clksrc(SEQ_CLK_AUTO);
}
static rep_t tempo_request(unsigned value, unsigned expect, int expect_bytes)
{
    ep(); pu(value, 2); pu(expect, expect_bytes);
    return req(0x27);
}
static void t9_guarded_tempo(void)
{
    rep_t r;
    p7(3); r = req(0);
    CHECK(r.status == 0 && gu(r.fl + 26, 4) == 0x40FFu,
          "[tempo] HELLO advertises guarded Tempo while keeping the legacy capabilities");
    keep();
    clksrc(SEQ_CLK_INT);
    r = tempo_request(1214, 0, 0);
    CHECK(r.status == 0 && gu(r.fl, 2) == 1214u, "[tempo] legacy Tempo keeps exact tenths");
    r = tempo_request(1217, 1214, 2);
    CHECK(r.status == 0 && gu(r.fl, 2) == 1217u, "[tempo] matching guard applies exact tenths");
    CHECK(tempo_request(1299, 1214, 2).status == 5, "[tempo] stale expected tempo conflicts");
    CHECK(tempo_request(1299, 1217, 1).status == 2, "[tempo] truncated guard is malformed");
    CHECK(tempo_request(1299, 1217, 3).status == 2, "[tempo] trailing bytes are malformed");
    CHECK(tempo_request(1299, 16383, 2).status == 2, "[tempo] there is no unguarded sentinel in the extended form");
    r = req(0x30);
    CHECK(r.status == 0 && gu(r.fl + 4, 2) == 1217u, "[tempo] failed edits left exact STATE tempo untouched");
    clksrc(SEQ_CLK_EXT);
    CHECK(tempo_request(1299, 1217, 2).status == 8, "[tempo] external clock selection denies guarded edits");
    clksrc(SEQ_CLK_AUTO);
    for (int i = 0; i < 16; i++) { host_midi_put(0xFu | 0xF8u << 8); tick(20); }
    CHECK(seq.ext && tempo_request(1299, 1217, 2).status == 8, "[tempo] AUTO following external MIDI clock denies guarded edits");
    r = req(0x30);
    CHECK(r.status == 0 && gu(r.fl + 4, 2) == 1217u, "[tempo] external clock refusal left internal tempo untouched");
    clksrc(SEQ_CLK_INT);
    clksrc(SEQ_CLK_AUTO);
    r = req(0x30);
    CHECK(tempo_request(1231, gu(r.fl + 4, 2), 2).status == 0, "[tempo] idle AUTO accepts a guarded edit");
}

static void usb_queue(int op, uint32_t now)
{
    usb_test_length = frame_mk(F, 3, op, sq_next++, P, pn) - 2u;
    usb_test_frame = F + 1;
    usb_test_arrival = now;
    pn = nof = 0;
}
static void t9_usb_priority(void)
{
    rep_t r;
    uint32_t now;
    usb_test_room = 192u;
    keep();
    ep(); pu(1u << 3, 4);
    CHECK(req(0x08).status == 0, "[USB] subscribe to transport WATCH");
    clksrc(SEQ_CLK_INT);
    r = tempo_request(1214, 0, 0);
    CHECK(r.status == 0, "[USB] baseline Tempo applied");
    now = now_ms + 21u;
    usb_test_count_credit = 1;

    ep(); pu(1217, 2); pu(1214, 2); usb_queue(0x27, now);
    usb_test_room = 10u;
    rd_usb_service(now);
    CHECK(usb_test_frame && !nof && rd_bpm10() == 1214u, "[USB] insufficient reply room leaves one request pending without mutation");
    usb_test_room = 64u;
    rd_usb_service(now + 19u);
    CHECK(!usb_test_frame && nof == 2 && !parse(0, &r) && r.op == 0x67 && r.status == 0
          && rd_bpm10() == 1217u && !parse(1, &r) && r.op == 0x7Fu,
          "[USB] coalesced WATCH follows the solicited reply when capacity returns");

    ep(); pu(1218, 2); pu(1217, 2); usb_queue(0x27, now + 20u);
    usb_test_room = 0;
    rd_usb_service(now + 20u);
    usb_test_room = 192u;
    rd_usb_service(now + 40u);
    CHECK(!usb_test_frame && rd_bpm10() == 1217u, "[USB] no mutation at the 20 ms expiry even when capacity returns");

    ep(); pu(1218, 2); pu(1217, 2); usb_queue(0x27, now + 41u);
    usb_test_reset = 1;
    rd_usb_service(now + 42u);
    CHECK(!usb_test_frame && rd_bpm10() == 1217u, "[USB] pending request is discarded after a USB reset");
    usb_test_reset = 0;

    nof = 0;
    usb_test_room = 10u;
    RD_TOUCH(RN_TRANSPORT, 0);
    rd_usb_service(now + 60u);
    CHECK(!nof, "[USB] rejected WATCH is not sent");
    usb_test_room = 192u;
    rd_usb_service(now + 61u);
    CHECK(notifies(RN_TRANSPORT, 0) == 1, "[USB] rejected WATCH remains due until the ring accepts it");
    usb_test_count_credit = 0;
    usb_test_room = 192u;
    tick(100);
}

static void t9_autosave_quiet(void)
{
    const uint32_t base_bpm = rd_bpm10();
    const int level = pref_get(PR(R_ENG, T_MIX, 0, MX_LEVEL));
    const int new_level = level == 61 ? 62 : 61;
    const uint32_t new_bpm = base_bpm == 1213u ? 1214u : 1213u;
    keep();
    CHECK(!seq.playing && !ui.rec, "[autosave] fixture is stopped");
    ui.overlay = O_NONE;
    proj.set.autosave_off = 0;
    ui.saved_t = 0;
    ui.act_t = now_ms - AUTOSAVE_QUIET;
    CHECK(tempo_request(new_bpm, base_bpm, 2).status == 0, "[autosave] guarded Tempo applies");
    autosave();
    CHECK(ui.dirty && ui.saved_t == 0, "[autosave] stopped Tempo drag postpones a due autosave");

    ui.saved_t = 0;
    ui.act_t = now_ms - AUTOSAVE_QUIET;
    CHECK(pset(R_ENG, T_MIX, 0, MX_LEVEL, level, new_level, 0) == 0, "[autosave] guarded Mix level applies");
    autosave();
    CHECK(ui.dirty && ui.saved_t == 0, "[autosave] stopped Mix drag postpones a due autosave");
    ui.act_t = now_ms - AUTOSAVE_QUIET;
    CHECK(tempo_request(base_bpm, base_bpm, 2).status == 5, "[autosave] stale write refused");
    (void)req(0x30);
    autosave();
    CHECK(!ui.dirty && ui.saved_t == now_ms, "[autosave] one save after quiet, despite rejected edit and STATE read");
}
/* ---- 10 MUTE ---- */
static int mute(int bit, int onoff, int queued) { rep_t r; ep(); p7(bit); p7(onoff); p7(queued); r = req(0x28); return r.status; }
static void t10_mute(void)
{
    keep();
    seq.mute = seq.vmute = seq.mute_q = seq.vmute_q = 0;
    CHECK(mute(MUTE_BASS0, 1, 0) == 0 && (seq.mute >> MUTE_BASS0 & 1u), "[10] immediate part mute");
    CHECK(mute(NDRUM + 3, 1, 0) == 0 && (seq.mute >> (NDRUM + 3) & 1u), "[10] immediate 808 voice mute");
    CHECK(mute(MUTE_BRK + 1, 1, 0) == 2 && mute(32, 1, 0) == 2, "[10] bad bits -> BAD");
    seq_start(&seq); tick(100);
    CHECK(mute(MUTE_BRK, 1, 1) == 0 && !(seq.mute >> MUTE_BRK & 1u), "[10] queued: not yet");
    for (int k = 0; k < 4000 && !(seq.mute >> MUTE_BRK & 1u); k++) { tick(1); if (!(k % 1000)) keep(); }
    CHECK((seq.mute >> MUTE_BRK & 1u) && seq.t[0].pos < 2, "[10] queued mute lands on the next 909 bar (step %d)", seq.t[0].pos);
    seq_stop(&seq); tick(30);
    CHECK(mute(MUTE_BASS0, 0, 0) == 0 && !(seq.mute >> MUTE_BASS0 & 1u), "[10] unmute");
}
/* ---- 11 revision: one bump and one NOTIFY per mutation, from every source; reads bump nothing ---- */
static void t11_rev(void)
{
    uint32_t r0, r1;
    rep_t last;
    keep();
    ep(); pu(0x5F, 4); (void)req(0x08);
    tick(60); keep(); nof = 0;
    r0 = rev_now();
    (void)rev_now(); (void)req(0x30);
    p7(1); p7(R_SWING); p7(0); p7(0); p7(0); (void)req(0x11);
    (void)sget(0, 0, 0, 0, (uint8_t[8]){0});
    tick(60);
    CHECK(rev_now() == r0, "[11] reads (STATE, PARAM_GET, STEP_GET) and time bump nothing");
#define BUMP(what, kind, act) do { int nn_; keep(); r0 = rev_now(); nof = 0; act; tick(60); nn_ = notifies(kind, &last); r1 = rev_now(); \
        CHECK(r1 == ((r0 + 1u) & 0x0FFFFFFFu), "[11] %s: rev %u -> %u (want +1)", what, r0, r1); \
        CHECK(nn_ == 1 && last.rev == r1, "[11] %s: one NOTIFY kind %d at that rev (%d)", what, kind, nn_); } while (0)
    BUMP("DNR3 PARAM_SET", 0, (void)pset(R_SWING, 0, 0, 0, 0x3FFF, 21, 0));
    BUMP("panel pref (pref_set)", 0, pref_set(PR(R_SWING, 0, 0, 0), 22));
    BUMP("DNR3 STEP_SET", 1, (void)sset(0, 2, 7, 0x3FFF, (uint8_t[3]){1, 1, 127}, 3, 0));
    BUMP("panel step edit (mark_dirty)", 1, mark_dirty());
    BUMP("MIDI live recording (rec_dirty)", 1, seq.rec_dirty = 1);
    BUMP("Program Change (stopped: launch)", 7, (pc(seq.ch[0], 6), tick(5)));
    BUMP("DNR3 TEMPO", 3, ({ ep(); pu(1263, 2); (void)req(0x27); }));
    BUMP("panel tempo", 3, pref_set(PR(R_TEMPO, 0, 0, 0), 100));
    BUMP("HOME mute (seq.mute)", 4, seq.mute ^= 1u);
    BUMP("transport edge (PLAY)", 3, (seq_start(&seq), tick(5)));
    {
        /* the cue launch at the bar: CUE (one bump), then the launch (one more) */
        BUMP("DNR3 CUE", 2, ({ ep(); p7(0); p7(8); (void)req(0x24); }));
        keep(); r0 = rev_now(); nof = 0;
        for (int k = 0; k < 4000 && seq.ppat[0] != 8; k++) tick(1);
        tick(60);
        {
            int nn = notifies(7, &last);
            r1 = rev_now();
            CHECK(seq.ppat[0] == 8 && r1 == ((r0 + 1u) & 0x0FFFFFFFu), "[11] cue launch: rev %u -> %u", r0, r1);
            CHECK(nn == 1 && last.rev == r1, "[11] cue launch: one NOTIFY PATTERN (%d)", nn);
        }
    }
    BUMP("transport edge (stop)", 3, (seq_stop(&seq), tick(5)));
    BUMP("undo", 1, do_undo(0));
    /* a failed write changes nothing */
    keep(); r0 = rev_now();
    CHECK(pset(R_SWING, 0, 0, 0, 99, 5, 0) == 5 && rev_now() == r0, "[11] a CONFLICT write bumps nothing");
}
/* ---- 12 busy ---- */
static void t12_busy(void)
{
    uint32_t r0;
    int sw = pref_get(PR(R_SWING, 0, 0, 0)), tempo = (int)rd_bpm10();
    rep_t r;
    keep();
    r0 = rev_now();
    host_remote_busy = 1;
    CHECK(pset(R_SWING, 0, 0, 0, 0x3FFF, sw + 1, 0) == 3, "[12] PARAM_SET while busy -> BUSY");
    ep(); pu(1500, 2);
    CHECK(req(0x27).status == 3, "[12] TEMPO while busy -> BUSY");
    CHECK(sset(0, 0, 1, 0x3FFF, (uint8_t[3]){0, 1, 127}, 3, 0) == 3, "[12] STEP_SET while busy -> BUSY");
    ep(); p7(0); p7(3);
    CHECK(req(0x24).status == 3, "[12] CUE while busy -> BUSY");
    r = req(0x30);
    CHECK(r.status == 0, "[12] reads still answer");
    host_remote_busy = 0;
    project_busy = 1;                                    /* a project transfer (ui_project_begin) */
    CHECK(pset(R_SWING, 0, 0, 0, 0x3FFF, sw + 1, 0) == 3, "[12] PARAM_SET during a project transfer -> BUSY");
    project_busy = 0;
    CHECK(pref_get(PR(R_SWING, 0, 0, 0)) == sw && (int)rd_bpm10() == tempo && !sm_get(proj.pat[0].drum[0].hit[0], 1) &&
          rev_now() == r0, "[12] nothing changed, no rev bump");
}
/* ---- 13 rate ---- */
static void t13_rate(void)
{
    int n, last_v = -1, i, ons0, ons1;
    rep_t r;
    keep();
    ep(); pu(0x5F, 4); (void)req(0x08);
    seq.send_notes = 1;
    seq_start(&seq); tick(100);
    ons0 = (int)note_ons; tick(1000); ons0 = (int)note_ons - ons0;   /* 1 s of notes, no Remote traffic */
    nof = 0; ons1 = (int)note_ons;
    for (i = 0; i < 1000; i++) {                       /* 1000 changes in 1 s */
        pref_set(PR(R_ENG, T_909, 0, 1), i & 127);
        tick(1);
    }
    ons1 = (int)note_ons - ons1;
    n = nof;
    for (i = 0; i < nof && i < NF; i++)
        if (!parse(i, &r) && r.op == 0x7F && r.fl[-1] == 0) last_v = (int)gu(r.fl + 4, 2);
    tick(100);
    for (i = 0; i < nof && i < NF; i++)
        if (!parse(i, &r) && r.op == 0x7F && r.fl[-1] == 0) last_v = (int)gu(r.fl + 4, 2);
    CHECK(n <= 52, "[13] 1000 changes in 1 s -> %d frames (<= watch_max_hz 50)", n);
    CHECK(last_v == pref_get(PR(R_ENG, T_909, 0, 1)), "[13] the last NOTIFY carries the latest value (%d vs %d)", last_v, pref_get(PR(R_ENG, T_909, 0, 1)));
    CHECK(abs(ons1 - ons0) <= 1, "[13] MIDI note output unchanged under the NOTIFY load (%d vs %d notes)", ons1, ons0);
    seq_stop(&seq); tick(30);
    seq.send_notes = 0;
}
/* ---- 14 idempotent retry ---- */
static void t14_retry(void)
{
    uint8_t first[256], f2[300];
    uint32_t n1, r0, n2;
    keep();
    ep(); pu(1300, 2);
    n2 = frame_mk(f2, 3, 0x27, 4242, P, pn); pn = 0;
    CHECK(tx(f2, n2) == 0 && nof == 1, "[14] TEMPO");
    memcpy(first, of[0], on[0]); n1 = on[0];
    pref_set(PR(R_TEMPO, 0, 0, 0), 140 - 20);          /* the panel moves it on */
    tick(30);
    r0 = rev_now();
    CHECK(tx(f2, n2) == 0 && nof == 1 && on[0] == n1 && !memcmp(of[0], first, n1), "[14] the same seq again: the same reply bytes");
    CHECK(rd_bpm10() == 1400u && rev_now() == r0, "[14] one mutation: the retry applied nothing (bpm %u)", rd_bpm10());
    ep(); pu(1300, 2);
    n2 = frame_mk(f2, 3, 0x27, 4243, P, pn); pn = 0;
    CHECK(tx(f2, n2) == 0 && nof == 1 && rd_bpm10() == 1300u, "[14] a new seq applies again");
}
/* ---- 15 budgets (the build's limits gate measures .text / RAM; here: the handler's own RAM) ---- */
static void t15_budget(void)
{
    printf("  remote-dnr3: state %u B RAM (+%u B host frame buffer; the device builds in the editor's ed_out)\n",
           (unsigned)sizeof rd, (unsigned)sizeof rd_outbuf);
    CHECK(sizeof rd <= 160u, "[15] handler state <= 160 B RAM (%u)", (unsigned)sizeof rd);
}

int main(void)
{
    host_remote_sink = sink;
    boot();
    tick(300);
    t1_framing();
    t2_dnr2_fl();
    t3_lease();
    t4_param();
    t5_step();
    t6_part();
    t7_dump();
    t8_cue();
    t9_transport();
    t9_guarded_tempo();
    t9_usb_priority();
    t9_autosave_quiet();
    t10_mute();
    t11_rev();
    t12_busy();
    t13_rate();
    t14_retry();
    t15_budget();
    printf("remote-dnr3: %d checks, %d failed\n", checks, fails);
    return fails ? 1 : 0;
}
