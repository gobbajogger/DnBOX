/* SPDX-License-Identifier: GPL-3.0-only */
/* Create regular project_save() payloads using the shipping selector and sequencer format. */
#define main simulator_main
#include "host/x0x_host.c"
#undef main
#include <assert.h>
#include "app/original_runtime.h"
#include "chicago_fx2_compact.h"
#ifdef NDEBUG
#error "This fixture requires assertions"
#endif

int main(int argc, char **argv)
{
    assert(argc == 8 || argc == 9 || argc == 10);
    const int enable_wet = argc == 10 ? atoi(argv[9]) : 0;
    assert(enable_wet == 0 || enable_wet == 1);
    const unsigned kind[2] = {(unsigned)atoi(argv[1]), (unsigned)atoi(argv[2])};
    const int kit = atoi(argv[3]); /* -1 bass/BREAK, 0/1 isolated kit, 2 all parts. */
    assert(kit >= -1 && kit <= 2);
    const int notes = kit < 0 || kit == 2;
    const int six_held = atoi(argv[6]);
    const int preset = atoi(argv[7]);
    assert(preset > 0 && preset <= 906);
    FILE *pack_file = fopen(argv[5], "rb");
    assert(pack_file);
    static uint8_t pack[85380];
    assert(fread(pack, 1, sizeof pack, pack_file) == sizeof pack);
    assert(fgetc(pack_file) == EOF && fclose(pack_file) == 0);
    boot();
    assert(s1_part_set_pack(pack, sizeof pack) == 906);
    uint8_t wet_cell[ORIGINAL_SOUND_BYTES];
    static original_runtime_part wet_reference;
    static original_chicago_fx2_compact arena;
    assert(original_chicago_fx2_compact_init(&arena));
    original_chicago_fx2_cold_owner arena_owner = original_chicago_fx2_compact_owner(&arena);
    assert(original_sound_init(wet_cell, ORIGINAL_SOUND_SYNTHONE, preset));
    assert(original_runtime_init(&wet_reference, wet_cell, 120, NULL, &arena_owner) == ORIGINAL_RUNTIME_OK);
    unsigned program = wet_reference.dsp.synthone.program;
    const float *parameters = wet_reference.dsp.synthone.e.t;
    uint32_t factory_parameters[150];
    memcpy(factory_parameters, parameters, sizeof factory_parameters);
    engine_arp_cfg authored_arp;
    engine_arp_cfg_default(&authored_arp);
    for (unsigned parameter = 60; parameter <= 114; ++parameter)
        (void)engine_arp_from_s1(&authored_arp, parameter, parameters[parameter]);
    authored_arp.on = !six_held; /* The six-voice scene holds direct MIDI keys. */
    printf("stored preset %d, factory pack index %u, name %s, ARP on=%u, delay=%g mix=%g, Room=%g mix=%g\n",
        preset, program, s1_part_program_name(program), authored_arp.on,
        parameters[S1C_P_DLON], parameters[S1C_P_DLMIX], parameters[S1C_P_RVON], parameters[S1C_P_RVMIX]);
    assert(authored_arp.on == !six_held);
    pattern_t *pat = &proj.pat[0];
    for (int voice = 0; voice < 2; ++voice) {
        int32_t buffer[512];
        const int synthone = kind[voice] == ORIGINAL_SOUND_SYNTHONE;
        const unsigned first_note = synthone ? 48u : 60u;
        assert(engine_bass_select_preset(voice, kind[voice], synthone ? preset : 0, &proj.sound) == 0);
        for (int i = 0; i < 1000 && engine_bass_preset_pending(voice); ++i)
            engine_render(buffer, 256);
        assert(!engine_bass_preset_pending(voice));
        assert(engine_bass_bank(voice) == (int)kind[voice]);
        if (synthone) {
            assert(engine_bass_preset_index(voice) == preset);
            assert(engine_arp_preset(voice, &authored_arp) == S1_EDIT_QUEUED);
            engine_render(buffer, 256);
            engine_arp_settings arp;
            assert(engine_arp_settings_read(voice, &arp) && arp.on == !six_held);
            if (enable_wet) {
                /* Author a wet stress variant through the real editor and
                 * saved sound rows. Do not change the installed factory pack. */
                const unsigned ids[] = {S1C_P_RVON, S1C_P_DLON};
                for (unsigned i = 0; i < 2; ++i) {
                    s1_patch_value value;
                    assert(engine_s1_patch_read(voice, ids[i], &value));
                    assert(s1_extra_steps(ids[i]) == 1);
                    assert(engine_s1_patch_set(voice, value.revision, ids[i], 1) == S1_EDIT_QUEUED);
                    engine_render(buffer, 256);
                    assert(!engine_s1_patch_pending());
                    assert(engine_s1_patch_read(voice, ids[i], &value) && value.physical == 1.0f);
                }
                const uint8_t *extra = s1_sound_extra(&proj.sound, (unsigned)voice);
                assert(s1_extra_valid(extra));
                s1_part_apply_extra(&wet_reference.dsp.synthone, extra);
            }
        }

        bpart_t *part = &pat->bass[voice];
        part->len = 16;
        for (int i = 0; i < part->len; ++i) {
            part->step[i] = (bstep_t){
                .note = (uint8_t)(first_note + (i % 3) * 3),
                .flags = notes && !(six_held && synthone) ? G_NOTE : G_REST, .velocity = 100,
            };
        }
        memset(pat->drum[voice].hit, 0, sizeof pat->drum[voice].hit);
    }
    assert(parameters[S1C_P_DLON] > 0 && parameters[S1C_P_DLMIX] > 0);
    assert(parameters[S1C_P_RVON] > 0 && parameters[S1C_P_RVMIX] > 0);
    /* The expected target array comes from the real factory and saved-edit
     * loaders. Only the two explicit effect switches may differ from factory. */
    printf("AUTHORED_PARAMS_U32");
    for (unsigned i = 0; i < 150u; ++i) {
        uint32_t word;
        memcpy(&word, &parameters[i], sizeof word);
        assert(word == factory_parameters[i] ||
               (enable_wet && (i == S1C_P_RVON || i == S1C_P_DLON) && word == UINT32_C(0x3f800000)));
        printf(" %08x", (unsigned)word);
    }
    putchar('\n');
    for (int k = 0; k < 2; ++k) {
        if (k != kit && kit != 2) continue;
        dpart_t *drum = &pat->drum[k];
        drum->len = 16;
        for (int step = 0; step < drum->len; ++step) {
            sm_set(drum->hit[step % NDRUM], step);
            sm_set(drum->hit[(step + 5) % NDRUM], step);
        }
    }
    pat->brk.steps = notes ? 0xffff : 0;
    pat->brk.slot_a = pat->brk.slot_b = 0;
    pat->brk.set[BRK_COMPLEX] = 0;
    if (argc >= 9) {
        const int delay_send = atoi(argv[8]);
        assert(delay_send >= 0 && delay_send <= 127);
        if (delay_send)
            proj.sound.v[T_MIX][PART_909][MX_DLY] = (uint8_t)delay_send;
    }
    assert(project_save() == 0);

    FILE *f = fopen(argv[4], "wbx");
    assert(f);
    for (int i = 0; i < OBJ_NOBJ; ++i) {
        uint32_t size = store_len[i] < 0 ? 0 : (uint32_t)store_len[i];
        const uint8_t length_le[4] = {
            (uint8_t)size, (uint8_t)(size >> 8), (uint8_t)(size >> 16), (uint8_t)(size >> 24)
        };
        assert(fwrite(length_le, 1, sizeof length_le, f) == sizeof length_le);
        assert(fwrite(store[i], 1, size, f) == size);
    }
    assert(fclose(f) == 0);
    return 0;
}
