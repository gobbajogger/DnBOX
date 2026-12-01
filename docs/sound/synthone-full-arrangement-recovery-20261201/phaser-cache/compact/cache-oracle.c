/* Preserve the independent public108-byte/state/alias oracle, then test cache ABI. */
#define main inherited_public_main
#include PUBLIC_ORACLE
#undef main
typedef void (*cache_fn)(s1u_phaser *, float *, float *, float, float, float, float, float, float *);
typedef uint64_t (*counter_fn)(unsigned);

int main(int argc, char **argv)
{
    if (argc != 4 || strcmp(argv[1], "public")) return 1;
    int rc = inherited_public_main(argc, argv);
    if (rc) return rc;
    cache_fn cache[2]; counter_fn count[2];
    for (unsigned j = 0; j < 2; ++j) {
        *(void **)(&cache[j]) = dlsym(units[j].handle, "probe_cache");
        *(void **)(&count[j]) = dlsym(units[j].handle, "probe_exp_count");
        if (!cache[j] || !count[j]) return 1;
    }
    uint64_t blocks = 0, frames = 0, compared = 0, priming_bypass_pairs = 0;
    phase = "cached_block";
    static const float widths[] = {-1.f, -0.f, 0.f, 0x1p-20f, 1.f, 315.9954529f, 423.9484558f, 20000.f};
    static const float rates[] = {-1.f, 0.f, .5f, 30.f};
    static const float samples[] = {8000.f, 44100.f, 48000.f, 192000.f};
    for (unsigned layout = 0; layout < 10; ++layout)
        for (unsigned w = 0; w < sizeof widths / sizeof *widths; ++w)
            for (unsigned sr = 0; sr < sizeof samples / sizeof *samples; ++sr)
                for (unsigned rate = 0; rate < sizeof rates / sizeof *rates; ++rate) {
                    arena a[8]; init(&a[0], .7f); repeat(a);
                    const uint32_t poison[2] = {0x7fc12345u, 0xffc54321u};
                    float coefficients[2][2] = {{-1, 0}, {-1, 0}};
                    for (unsigned j = 0; j < 2; ++j) {
                        coefficients[j][1] = from_word(poison[j]); count[j](1);
                    }
                    arena before = a[0];
                    for (unsigned sign = 0; sign < 2; ++sign) {
                        for (unsigned j = 0; j < 2; ++j) {
                            float *l, *r; pointers(&a[j], layout, &l, &r);
                            cache[j](&a[j].ph, l, r, from_word(sign << 31),
                                     from_word(0x7fc12345u), from_word(0x7f800000u),
                                     from_word(0xff800000u), from_word(0x7fcabcdeu), coefficients[j]);
                            if (memcmp(&before, &a[j], sizeof before) || count[j](0) ||
                                word(coefficients[j][0]) != 0xbf800000u || word(coefficients[j][1]) != poison[j])
                                return 12;
                        }
                        ++priming_bypass_pairs;
                    }
                    for (unsigned f = 0; f < 32; ++f) {
                        for (unsigned j = 0; j < 2; ++j) {
                            float *l, *r; pointers(&a[j], layout, &l, &r);
                            cache[j](&a[j].ph, l, r, .5f, rates[rate], widths[w], .125f,
                                     samples[sr], coefficients[j]);
                        }
                        if (memcmp(a, a + 1, sizeof(arena)))
                            mismatch(1, frames, "cache_arena", layout, 0, 1);
                        ++frames; compared += sizeof(arena);
                    }
                    uint64_t old = count[0](0), now = count[1](0);
                    if (old != 32 || now != 1) {
                        fprintf(stderr, "cache counts %llu/%llu\n", (unsigned long long)old, (unsigned long long)now);
                        return 10;
                    }
                    ++blocks;
                }
    for (unsigned sign = 0; sign < 2; ++sign)
        for (unsigned j = 0; j < 2; ++j) {
            count[j](1);
            cache[j]((s1u_phaser *)(uintptr_t)1, (float *)(uintptr_t)1, (float *)(uintptr_t)1,
                     from_word(sign << 31), from_word(0x7fc12345u), from_word(0x7f800000u),
                     from_word(0xff800000u), from_word(0x7fcabcdeu), (float *)(uintptr_t)1);
            if (count[j](0)) return 11;
        }
    printf("{\"status\":\"PASS\",\"mode\":\"cache\",\"blocks\":%llu,\"frames\":%llu,\"compared_bytes\":%llu,\"poison_bypasses\":4,\"priming_bypass_pairs\":%llu}\n",
           (unsigned long long)blocks, (unsigned long long)frames, (unsigned long long)compared, (unsigned long long)priming_bypass_pairs);
    return 0;
}
