/* Diagnostic input builder only; compiled against the unchanged production host closure. */
#define main simulator_main
#include "host/x0x_host.c"
#undef main
#include <assert.h>
#include "app/original_runtime.h"

int main(int argc, char **argv)
{
    assert(argc == 4);
    const unsigned selector = (unsigned)atoi(argv[1]);
    assert(selector <= 906);
    FILE *f = fopen(argv[2], "rb");
    assert(f);
    static uint8_t pack[85380];
    assert(fread(pack, 1, sizeof pack, f) == sizeof pack);
    assert(fgetc(f) == EOF && fclose(f) == 0);
    boot();
    assert(s1_part_set_pack(pack, sizeof pack) == 906);
    int32_t buffer[512];
    assert(engine_bass_select_preset(0, ORIGINAL_SOUND_SYNTHONE, selector, &proj.sound) == 0);
    for (unsigned i = 0; i < 1000 && engine_bass_preset_pending(0); ++i)
        engine_render(buffer, 256);
    assert(!engine_bass_preset_pending(0));
    assert(engine_bass_bank(0) == ORIGINAL_SOUND_SYNTHONE);
    assert(engine_bass_preset_index(0) == (int)selector);
    assert(!seq.playing);
    for (unsigned p = 0; p < NPAT; ++p) {
        for (unsigned k = 0; k < NKIT; ++k)
            memset(proj.pat[p].drum[k].hit, 0, sizeof proj.pat[p].drum[k].hit);
        for (unsigned v = 0; v < NBASS; ++v)
            for (unsigned s = 0; s < NSTEPS; ++s)
                proj.pat[p].bass[v].step[s].flags = G_REST;
        proj.pat[p].brk.steps = 0;
    }
    assert(project_save() == 0);
    f = fopen(argv[3], "wbx");
    assert(f);
    for (unsigned i = 0; i < OBJ_NOBJ; ++i) {
        uint32_t n = store_len[i] < 0 ? 0 : (uint32_t)store_len[i];
        const uint8_t le[4] = {(uint8_t)n, (uint8_t)(n >> 8), (uint8_t)(n >> 16), (uint8_t)(n >> 24)};
        assert(fwrite(le, 1, sizeof le, f) == sizeof le);
        assert(fwrite(store[i], 1, n, f) == n);
    }
    assert(fclose(f) == 0);
    printf("Stopped project, Synth One A selector %u, all pattern triggers clear\n", selector);
    return 0;
}
