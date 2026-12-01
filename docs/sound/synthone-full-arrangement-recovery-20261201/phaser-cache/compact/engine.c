/* Additional actual-engine cases; the inherited corpus runs unchanged first. */
#include <stdint.h>
#define main inherited_main
#include ENGINE_DRIVER
#undef main

extern uint64_t phaser_test_exp_calls;
static unsigned extra_cases;
static float extra_from_word(uint32_t u) { float f; memcpy(&f, &u, 4); return f; }

static void extra_setup(unsigned owner, unsigned number, unsigned worker)
{
    setup(owner, number - 1); peer(worker);
    s1c *s = &parts[owner].e;
    s1c_set(s, MONO, 0); s->mono_prev = 0;
    s1c_set(s, PHMIX, .5f); s1c_set(s, PHFB, .125f);
    s->port_c2 = 0;
    for (unsigned i = 0; i < sizeof s1c_smid; ++i) s->c[i] = s->t[s1c_smid[i]];
    for (unsigned i = 0; i < 6; ++i) s1c_start(s, 45 + 3*i + owner, 96 + i);
    s->ph.ph = .7f;
    for (unsigned ch = 0; ch < 2; ++ch)
        for (unsigned k = 0; k < 4; ++k) {
            s->ph.rec[ch][k][1] = (float)(1 + ch + k) * 0x1p-8f;
            s->ph.rec[ch][k][2] = -(float)(1 + ch + k) * 0x1p-9f;
        }
}

static int extra_is_fixed(const s1c *s)
{
    const float c2 = s->port_c2, c1 = 1.0f - c2;
    for (unsigned i = 0; i < sizeof s1c_smid; ++i) {
        float next = fm_mac_add(c1 * s->t[s1c_smid[i]], c2, s->c[i]);
        if (memcmp(&next, &s->c[i], 4)) return 0;
    }
    return 1;
}

static int extra_sample(unsigned owner, unsigned n, unsigned alias,
                        const char *name, uint64_t expected)
{
    s1c *s = &parts[owner].e;
    float lr[520] = {0}, *l = lr, *r = lr + 260;
    if (n > 257 || (alias >= 3 && n != 2)) abort();
    if (alias == 1) r = l;
    if (alias == 2) r = l + 1;
    if (alias == 3) l = &s->c[s1c_smap[PHW]];
    if (alias == 4) r = &s->c[s1c_smap[PHW]];
    phaser_test_exp_calls = 0;
    s1c_render(s, l, r, n);
    const uint64_t count = phaser_test_exp_calls;
    emit(lr, sizeof lr);
    s1c state = *s;
    state.rv.off = NULL; state.rv.m = state.rv.e = NULL; state.rv.st = NULL;
    state.wid.buf = NULL; state.wid.len = NULL; state.pool = state.dly_spare = NULL;
    for (unsigned i = 0; i < 4; ++i) {
        state.dl[i].buf = NULL; state.dl[i].m = state.dl[i].ex = NULL;
    }
    emit(&state, sizeof state); emit(arena[owner], sizeof arena[owner]);
    ++extra_cases;
    printf("phaser-cache case=%s owner=%u n=%u alias=%u exp=%llu expected=%llu\n",
           name, owner, n, alias, (unsigned long long)count, (unsigned long long)expected);
    if (count != expected) return 10;
    return 0;
}

static int witness(int argc, char **argv)
{
    (void)argc;
    FILE *in = fopen(argv[1], "rb"); trace = fopen(argv[2], "wb");
    if (!in || !trace || fread(pack, 1, sizeof pack, in) != sizeof pack ||
        s1_part_set_pack(pack, sizeof pack) != 906) return 2;
    fclose(in);
    extra_setup(0, 893, 0);
    if (!extra_is_fixed(&parts[0].e)) return 11;
    int rc = extra_sample(0, 16, 0, "fixed-cost-red-green", 1);
    if (fclose(trace)) return 12;
    return rc;
}

int main(int argc, char **argv)
{
    if (argc == 4 && !strcmp(argv[3], "witness")) return witness(argc, argv);
    if (argc != 3) return 1;
    int rc = inherited_main(argc, argv);
    if (rc) return rc;
    trace = fopen(argv[2], "ab"); if (!trace) return 2;
    if (s1c_smap[PHW] != 41 || PHW != 119) return 13;
    for (unsigned owner = 0; owner < 2; ++owner) {
        for (unsigned worker = 0; worker < 5; ++worker) {
            extra_setup(owner, owner ? 660 : 893, worker);
            s1c *s = &parts[owner].e;
            s->port_c2 = 1.0f;
            s->t[PHW] = owner ? 424.0f : 316.0f;
            s->c[s1c_smap[PHW]] = owner ? 423.9484558f : 315.9954529f;
            if (!extra_is_fixed(s) || P(PHW) == s->t[PHW]) return 14;
            rc = extra_sample(owner, 16, 0, "fixed-current-not-target", CACHE_CANDIDATE ? 1 : 16);
            if (rc) return rc;
        }
        for (unsigned alias = 0; alias < 5; ++alias) {
            extra_setup(owner, owner ? 660 : 893, 0);
            unsigned n = alias >= 3 ? 2 : 32;
            uint64_t expected = CACHE_CANDIDATE && alias < 3 ? 1 : n;
            rc = extra_sample(owner, n, alias, "alias", expected);
            if (rc) return rc;
        }
        static const unsigned lengths[] = {0, 1, 2, 16, 32, 257};
        for (unsigned i = 0; i < sizeof lengths / sizeof *lengths; ++i) {
            extra_setup(owner, owner ? 660 : 893, 0);
            unsigned n = lengths[i];
            uint64_t expected = CACHE_CANDIDATE && n && n <= 256 ? 1 : n;
            rc = extra_sample(owner, n, 0, "length", expected);
            if (rc) return rc;
        }
        for (unsigned control = 0; control < 3; ++control) {
            extra_setup(owner, owner ? 660 : 893, 0);
            s1c *s = &parts[owner].e;
            unsigned id = control == 0 ? PHW : control == 1 ? PHRATE : PHMIX;
            s->port_c2 = .5f; s->t[id] = control == 0 ? 1024.f : control == 1 ? 30.f : .875f;
            s->c[s1c_smap[id]] = control == 0 ? 32.f : control == 1 ? .5f : .125f;
            if (extra_is_fixed(s)) return 15;
            rc = extra_sample(owner, 32, 0, "moving-control", 32);
            if (rc) return rc;
        }
        for (unsigned zero = 0; zero < 2; ++zero) {
            extra_setup(owner, owner ? 660 : 893, 0);
            s1c *s = &parts[owner].e;
            s->t[PHMIX] = s->c[s1c_smap[PHMIX]] = extra_from_word(zero << 31);
            rc = extra_sample(owner, 16, 0, "zero-mix-finite-width", 0);
            if (rc) return rc;
            extra_setup(owner, owner ? 660 : 893, 0);
            s = &parts[owner].e;
            s->t[PHMIX] = s->c[s1c_smap[PHMIX]] = extra_from_word(zero << 31);
            s->t[PHW] = s->c[s1c_smap[PHW]] = extra_from_word(0x7fc12345u);
            rc = extra_sample(owner, 16, 0, "zero-mix-poison-width", 0);
            if (rc) return rc;
        }
        extra_setup(owner, owner ? 660 : 893, 0);
        for (unsigned block = 0; block < 3; ++block) {
            s1c *s = &parts[owner].e;
            s->sr = block == 1 ? 48000.f : 44100.f;
            s1c_set(s, PHW, 50.f + 700.f * block);
            s1c_set(s, PHRATE, .125f + 15.f * block);
            for (unsigned i = 0; i < sizeof s1c_smid; ++i) s->c[i] = s->t[s1c_smid[i]];
            rc = extra_sample(owner, 16, 0, "edited-next-call", CACHE_CANDIDATE ? 1 : 16);
            if (rc) return rc;
        }
    }
    printf("phaser-cache extra cases=%u\n", extra_cases);
    return fclose(trace) != 0;
}
