/* Independent public-function oracle: loads separately compiled real sources. */
#include <dlfcn.h>
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "s1u.h"

typedef void (*phaser_fn)(s1u_phaser *, float *, float *, float, float, float, float, float);
typedef float (*cos_fn)(float);
typedef uint64_t (*path_fn)(unsigned);
typedef struct { void *handle; phaser_fn run; cos_fn cosine; path_fn path; const char *name; } unit;
typedef struct { uint32_t pre[4]; s1u_phaser ph; float audio[2]; uint32_t post[4]; } arena;
typedef struct { float pm, rate, width, feedback, sr; } controls;
static unit units[8];
static unsigned nunit;
static uint64_t calls, byte_compares, idle_calls, null_calls, trajectory_calls, aliases[10];
static uint64_t digest = UINT64_C(14695981039346656037);
static uint32_t rng = 0x681e37d9u;
static const char *phase = "initial";
static uint32_t next_word(void) { rng = rng * 1664525u + 1013904223u; return rng; }
static float from_word(uint32_t u) { float x; memcpy(&x, &u, 4); return x; }
static uint32_t word(float x) { uint32_t u; memcpy(&u, &x, 4); return u; }
static float small(void) { return (float)(int32_t)next_word() * 0x1p-38f; }
static void hash(const void *p, size_t n)
{
    const unsigned char *s = p;
    while (n--) { digest ^= *s++; digest *= UINT64_C(1099511628211); }
}
static void mismatch(unsigned variant, uint64_t index, const char *kind,
                     uint64_t offset, uint32_t expected, uint32_t actual)
{
    printf("{\"status\":\"MISMATCH\",\"phase\":\"%s\",\"variant\":%u,"
           "\"case\":%" PRIu64 ",\"kind\":\"%s\",\"offset\":%" PRIu64 ","
           "\"expected_word\":\"%08x\",\"actual_word\":\"%08x\"}\n",
           phase, variant, index, kind, offset, expected, actual);
    exit(2);
}
static void init(arena *a, float ph)
{
    memset(a, 0, sizeof *a);
    for (unsigned i = 0; i < 4; ++i) { a->pre[i] = 0x1234a000u + i; a->post[i] = 0xbcda5000u + i; }
    a->ph.ph = ph;
    for (unsigned ch = 0; ch < 2; ++ch)
        for (unsigned k = 0; k < 4; ++k)
            for (unsigned j = 0; j < 3; ++j) a->ph.rec[ch][k][j] = small();
    a->ph.out[0] = small(); a->ph.out[1] = small();
    a->audio[0] = small(); a->audio[1] = small();
}
static void pointers(arena *a, unsigned layout, float **l, float **r)
{
    *l = &a->audio[0]; *r = &a->audio[1];
    switch (layout) {
    case 1: *r = *l; break;
    case 2: *l = &a->ph.out[0]; *r = &a->ph.out[1]; break;
    case 3: *l = &a->ph.out[1]; *r = &a->ph.out[0]; break;
    case 4: *l = &a->ph.ph; break;
    case 5: *r = &a->ph.ph; break;
    case 6: *l = &a->ph.rec[0][1][1]; *r = &a->ph.rec[1][2][2]; break;
    case 7: *l = &a->ph.rec[1][1][1]; *r = &a->ph.rec[0][2][2]; break;
    case 8: *l = &a->ph.rec[0][0][1]; *r = *l; break;
    case 9: *l = &a->ph.out[0]; *r = &a->ph.rec[0][1][1]; break;
    }
}
static void one(arena a[8], controls c, unsigned layout, uint64_t index)
{
    for (unsigned j = 0; j < nunit; ++j) {
        float *l, *r; pointers(&a[j], layout, &l, &r);
        units[j].run(&a[j].ph, l, r, c.pm, c.rate, c.width, c.feedback, c.sr);
    }
    for (unsigned j = 1; j < nunit; ++j) {
        byte_compares += sizeof(arena);
        if (memcmp(&a[0], &a[j], sizeof(arena))) {
            for (unsigned k = 0; k < sizeof(arena) / 4; ++k) {
                uint32_t u, v; memcpy(&u, (char *)&a[0] + 4*k, 4); memcpy(&v, (char *)&a[j] + 4*k, 4);
                if (u != v) {
                    fprintf(stderr, "controls words pm=%08x rate=%08x width=%08x feedback=%08x sr=%08x layout=%u\n",
                            word(c.pm), word(c.rate), word(c.width), word(c.feedback), word(c.sr), layout);
                    mismatch(j, index, "arena_word", k, u, v);
                }
            }
        }
    }
    hash(&a[0], sizeof a[0]); ++calls; ++aliases[layout];
}
static void repeat(arena a[8]) { for (unsigned j = 1; j < nunit; ++j) a[j] = a[0]; }
static void public_cases(void)
{
    arena a[8];
    static const float phs[] = {0.f, -0.f, 0x1p-20f, -.01f, .125f, .7f, 1.57079637f,
        3.14159274f, 6.28318501f, 6.28318548f, 6.28318596f, -6.28318548f, 99.f, -99.f};
    static const float rates[] = {0.f, -0.f, -1.f, .001f, .5f, 1.f, 30.f, 100.f, 10000.f};
    static const float widths[] = {-1.f, -0.f, 0.f, 0x1p-20f, 1.f, 10.f, 100.f, 424.f, 1000.f, 20000.f};
    static const float sr[] = {8000.f, 22050.f, 44100.f, 48000.f, 96000.f, 192000.f, -8000.f, -44100.f};
    static const float feedback[] = {-.99f, -.5f, -0.f, 0.f, .224f, .5f, .99f};
    static const float mix[] = {-1.f, -0.f, 0.f, 0x1p-20f, .2225f, .5f, 1.f, 1.5f};
    phase = "directed";
    for (unsigned i = 0; i < 30240; ++i) {
        init(&a[0], phs[i % 14]); repeat(a);
        controls c = {mix[(i / 7) % 8], rates[(i / 11) % 9], widths[(i / 13) % 10],
                      feedback[(i / 17) % 7], sr[(i / 19) % 8]};
        one(a, c, (i / 23) % 10, i);
    }
    phase = "defined_raw_single_call";
    const uint32_t special[] = {0x00000000u,0x80000000u,0x7f800000u,0xff800000u,0x7fc01234u,0xffc54321u};
    for (unsigned id = 0; id < 4; ++id) for (unsigned k = 0; k < 6; ++k) {
        /* NaN width feeds a pre-existing fastmath invalid integer conversion.
         * Zero sample rate makes the stage cosine infinite. Do not invoke either. */
        if (id == 2 && k >= 4) continue;
        if (id == 3 && (k < 2 || k >= 4)) continue;
        init(&a[0], .7f); repeat(a);
        controls c = {.2225f, 1.f, 424.f, .224f, 44100.f};
        if (id == 0) c.pm = from_word(special[k]);
        if (id == 1) c.rate = from_word(special[k]);
        if (id == 2) c.width = from_word(special[k]);
        if (id == 3) c.sr = from_word(special[k]);
        one(a, c, 0, id * 6 + k);
    }
    phase = "zero_mix_poison";
    for (unsigned i = 0; i < 1024; ++i) {
        for (unsigned k = 0; k < sizeof(arena) / 4; ++k) {
            uint32_t u = next_word(); memcpy((char *)&a[0] + 4*k, &u, 4);
        }
        arena original = a[0]; repeat(a);
        controls c = {from_word((i & 1) << 31), from_word(next_word()), from_word(next_word()),
                      from_word(next_word()), from_word(next_word())};
        one(a, c, i % 10, i); ++idle_calls;
        if (memcmp(&a[0], &original, sizeof original)) mismatch(0, i, "idle_modified", 0, 0, 1);
        for (unsigned j = 0; j < nunit; ++j) {
            units[j].run(NULL, NULL, NULL, c.pm, c.rate, c.width, c.feedback, c.sr); ++null_calls;
        }
    }
    phase = "stable_and_edited_trajectories";
    for (unsigned track = 0; track < 4; ++track) {
        init(&a[0], .125f * track); repeat(a);
        for (unsigned frame = 0; frame < 48000; ++frame) {
            const unsigned section = frame / 4000;
            controls c = {.2225f, 1.f, 424.f, .224f, 44100.f};
            if (track >= 2) {
                const float ww[] = {424.f, 64.f, 100.f, 800.f, 300.f, 600.f};
                const float rr[] = {.5f, 1.f, 2.f, 0.f, -0.5f, 30.f};
                c.width = ww[section % 6]; c.rate = rr[section % 6];
                c.pm = (section == 3 || section == 7) ? 0.f : .4f;
                c.feedback = section & 1 ? -.25f : .25f;
            }
            float l = frame < 20000 ? small() : 0.f;
            float r = frame < 20000 ? small() : -0.f;
            for (unsigned j = 0; j < nunit; ++j) { a[j].audio[0] = l; a[j].audio[1] = r; }
            one(a, c, track & 1, ((uint64_t)track << 32) | frame); ++trajectory_calls;
        }
    }
    printf("{\"status\":\"PASS\",\"mode\":\"public\",\"variants\":%u,\"calls\":%" PRIu64
           ",\"compared_bytes\":%" PRIu64 ",\"state_bytes\":%zu,\"arena_bytes\":%zu,"
           "\"idle_calls\":%" PRIu64 ",\"null_calls\":%" PRIu64 ",\"trajectory_calls\":%" PRIu64
           ",\"fnv64\":\"%016" PRIx64 "\",\"alias_calls\":[",
           nunit, calls, byte_compares, sizeof(s1u_phaser), sizeof(arena), idle_calls, null_calls, trajectory_calls, digest);
    for (unsigned k=0;k<10;++k) printf("%s%" PRIu64, k ? "," : "", aliases[k]);
    printf("]}\n");
}
static void cosine_one(uint32_t bits, uint64_t index)
{
    float x = from_word(bits); uint32_t ref = word(units[0].cosine(x));
    for (unsigned j=1;j<nunit;++j) {
        uint32_t actual = word(units[j].cosine(x));
        if (actual != ref) mismatch(j, index, "cosine_word", bits, ref, actual);
    }
    hash(&ref, sizeof ref); ++calls;
}
static void cosine_cases(int exhaustive)
{
    phase = "cosine_directed";
    const uint32_t edge[] = {0u,0x80000000u,1u,0x80000001u,0x007fffffu,0x807fffffu,
        0x3c7fffffu,0x3c800000u,0x3c800001u,0x3f7fffffu,0x3f800000u,0x3f800001u,
        0xbc800000u,0xbf800000u,0x3fc90fdbu,0x40490fdbu,0x40800000u,0x41000000u,
        0xc0800000u,0xc1000000u,0x42c80000u,0xc2c80000u};
    for (unsigned i=0;i<sizeof(edge)/sizeof(edge[0]);++i) cosine_one(edge[i],i);
    phase = "cosine_random_defined";
    for (unsigned i=0;i<1000000;++i) {
        uint32_t u=next_word(), mag=(u & 0x7fffffffu) % 0x42c80001u;
        cosine_one(mag | (u & 0x80000000u),i);
    }
    if (exhaustive) {
        phase = "cosine_exhaustive_admitted";
        for(uint32_t u=0x3c800000u;u<=0x3f800000u;++u) cosine_one(u,u-0x3c800000u);
    }
    printf("{\"status\":\"PASS\",\"mode\":\"cosine\",\"variants\":%u,\"cases\":%" PRIu64
           ",\"admitted_exhaustive_cases\":%u,\"fnv64\":\"%016" PRIx64 "\"}\n",
           nunit,calls,exhaustive ? 0x03000001u : 0u,digest);
}
int main(int argc,char **argv)
{
    if(argc<4 || argc>10) return 1;
    for(int i=2;i<argc;++i) {
        unit *u=&units[nunit++]; u->name=argv[i]; u->handle=dlopen(argv[i],RTLD_NOW|RTLD_LOCAL);
        if(!u->handle){fprintf(stderr,"dlopen: %s\n",dlerror());return 1;}
        *(void **)(&u->run)=dlsym(u->handle,"probe_phaser");
        *(void **)(&u->cosine)=dlsym(u->handle,"probe_cosine");
        *(void **)(&u->path)=dlsym(u->handle,"probe_path");
        if(!u->run || !u->cosine || !u->path)return 1;
    }
    if(!strcmp(argv[1],"public")) public_cases();
    else cosine_cases(!strcmp(argv[1],"cosine-exhaustive"));
    for(unsigned i=0;i<nunit;++i) printf("{\"variant\":%u,\"guard_hits\":%" PRIu64 ",\"guard_fallbacks\":%" PRIu64 "}\n",i,units[i].path(0),units[i].path(1));
    return 0;
}
