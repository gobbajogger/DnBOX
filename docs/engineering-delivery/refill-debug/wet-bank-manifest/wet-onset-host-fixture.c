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

/* Factory parameter 20 is MONO, as in the production Synth One table. */
enum { STRESS_MONO_ID = 20 };
static const unsigned stress_ids[] = {STRESS_MONO_ID,S1C_P_DLON,S1C_P_DLMIX,S1C_P_RVON,S1C_P_RVMIX};

static void check_stress(unsigned lane) {
    for (unsigned i=0;i<sizeof(stress_ids)/sizeof(*stress_ids);++i) {
        s1_patch_value v;
        assert(engine_s1_patch_read(lane,stress_ids[i],&v));
        assert((i ? v.physical>0.0f : v.physical==0.0f) && "saved project is not polyphonic and wet");
    }
}

static void set_stress(unsigned lane, int32_t buffer[512]) {
    const float target[]={0.0f,1.0f,0.35f,1.0f,0.35f};
    for (unsigned i=0;i<sizeof(stress_ids)/sizeof(*stress_ids);++i) {
        const unsigned id=stress_ids[i];
        s1_patch_value v;
        assert(engine_s1_patch_read(lane,id,&v));
        if ((i && v.physical>0.0f) || (!i && v.physical==0.0f)) continue;
        int slot=s1_patch_slot(id);
        unsigned pos;
        if (slot>=0) {
            const s1_patch_descriptor *d=s1_patch_at((unsigned)slot);
            pos=(unsigned)((target[i]-d->minimum)*S1_PATCH_STEPS/(d->maximum-d->minimum)+0.5f);
        } else {
            assert(s1_extra_index(id)>=0);
            pos=s1_extra_position(id,target[i]);
        }
        assert(engine_s1_patch_set(lane,v.revision,id,pos)==S1_EDIT_QUEUED);
        engine_render(buffer,256);
        assert(!engine_s1_patch_pending());
    }
    check_stress(lane);
}

typedef struct {
    uint8_t fields[8];
    uint16_t on_mask,oct_mask;
    int8_t offsets[ARP_STEPS];
    float fx[5];
} authored_profile;

static void capture_authored(unsigned lane, authored_profile *out) {
    engine_arp_settings a;
    engine_arp_steps b;
    assert(engine_arp_settings_read(lane,&a) && engine_arp_steps_read(lane,&b));
    uint8_t fields[]={a.on,a.mode,a.range,a.speed,a.length,a.interval,a.gate,a.s1_rate};
    memcpy(out->fields,fields,sizeof(fields));
    out->on_mask=b.on_mask;out->oct_mask=b.oct_mask;
    memcpy(out->offsets,b.offset,sizeof(out->offsets));
    for (unsigned i=0;i<5;++i) {
        s1_patch_value v;
        assert(engine_s1_patch_read(lane,stress_ids[i],&v));
        out->fx[i]=v.physical;
    }
}

static void check_authored(unsigned lane, const authored_profile *expected) {
    authored_profile got;
    capture_authored(lane,&got);
    assert((memcmp(got.fields,expected->fields,sizeof(got.fields))==0 &&
            got.on_mask==expected->on_mask && got.oct_mask==expected->oct_mask &&
            memcmp(got.offsets,expected->offsets,sizeof(got.offsets))==0 &&
            memcmp(got.fx,expected->fx,sizeof(got.fx))==0) && "factory voicing, FX or arp changed");
}

extern unsigned engine_dnbox_host_active_probe(unsigned lane);
extern void engine_dnbox_host_wet_probe(unsigned lane,float out[4]);
static void probe_wet(unsigned n)
{
    int32_t pcm[512];
    for(unsigned i=0;i<16;i++) engine_render(pcm,256);
    for(unsigned l=0;l<2;l++) {
        float f[4]={0};
        engine_dnbox_host_wet_probe(l,f);
        for(unsigned k=0;k<4;k++) assert(f[k]==0);
        if(n) engine_bass_on_velocity(l,48,0,0,88);
        if(n>1) engine_bass_on_velocity(l,52,0,0,88);
    }
    unsigned first[2][4]={{0}};
    unsigned at1250=(44100*1250+999)/1000,at1350=(44100*1350+999)/1000;
    unsigned at1[2]={0},at2[2]={0};
    for(unsigned i=1;i<=690;i++) {
        engine_render(pcm,256);
        for(unsigned l=0;l<2;l++) {
            if(i==1) assert(engine_dnbox_host_active_probe(l)==n);
            float f[4];
            engine_dnbox_host_wet_probe(l,f);
            unsigned bits=0;
            for(unsigned k=0;k<4;k++) {
                assert(isfinite(f[k]));
                if(f[k]!=0) { bits|=1u<<k; if(!first[l][k]) first[l][k]=i*256; }
            }
            if(i*256>=at1250 && (i-1)*256<at1250) at1[l]=bits;
            if(i*256>=at1350 && (i-1)*256<at1350) at2[l]=bits;
        }
    }
    for(unsigned l=0;l<2;l++) {
        if(!n) assert(!(first[l][0]|first[l][1]|first[l][2]|first[l][3]));
        printf("wet-onset notes=%u lane=%u program=%u first_frames=%u,%u,%u,%u active_masks_at_1250_1350ms=%u,%u\n",
             n,l,engine_bass_preset_index(l),first[l][0],first[l][1],first[l][2],first[l][3],at1[l],at2[l]);
    }
}
int main(int argc, char **argv)
{
    assert(argc == 8 || argc == 9);
    const unsigned kind[2] = {(unsigned)atoi(argv[1]), (unsigned)atoi(argv[2])};
    const int kit = atoi(argv[3]); /* -1 bass/BREAK, 0/1 isolated kit, 2 all parts. */
    assert(kit >= -1 && kit <= 2);
    const int notes = kit < 0 || kit == 2;
    const int six_held = atoi(argv[6]);
    const int preset = atoi(argv[7]);
    assert(preset > 0 && preset <= 906);
    const char *preset_b_input = getenv("DNBOX_FIXTURE_PRESET_B");
    const int preset_b = preset_b_input ? atoi(preset_b_input) : preset;
    assert(preset_b > 0 && preset_b <= 906);
    const char *arp_input = getenv("DNBOX_FIXTURE_AUTHORED_ARP");
    const int own_arp = arp_input && !strcmp(arp_input, "1");
    const int stress = getenv("DNBOX_FIXTURE_STRESS_POLYWET") != NULL;
    const int preserve = getenv("DNBOX_FIXTURE_PRESERVE_FACTORY") != NULL;
    authored_profile factory[2];
    assert(!preserve || (!stress && !own_arp && six_held && kind[0]==ORIGINAL_SOUND_SYNTHONE && kind[1]==ORIGINAL_SOUND_SYNTHONE));
    assert(!stress || (six_held && !own_arp && kind[0]==ORIGINAL_SOUND_SYNTHONE && kind[1]==ORIGINAL_SOUND_SYNTHONE));
    assert(!own_arp || six_held); /* Leave sequencer roots empty; feed both lanes by MIDI. */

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
    engine_arp_cfg authored_arp;
    engine_arp_cfg_default(&authored_arp);
    for (unsigned parameter = 60; parameter <= 114; ++parameter)
        (void)engine_arp_from_s1(&authored_arp, parameter, parameters[parameter]);
    authored_arp.on = !six_held; /* The six-voice scene holds direct MIDI keys. */
    if (!own_arp) printf("stored preset %d, factory pack index %u, name %s, ARP on=%u, delay=%g mix=%g, Room=%g mix=%g\n",
        preset, program, s1_part_program_name(program), authored_arp.on,
        parameters[S1C_P_DLON], parameters[S1C_P_DLMIX], parameters[S1C_P_RVON], parameters[S1C_P_RVMIX]);
    assert(authored_arp.on == !six_held);
    pattern_t *pat = &proj.pat[0];
    for (int voice = 0; voice < 2; ++voice) {
        int32_t buffer[512];
        const int synthone = kind[voice] == ORIGINAL_SOUND_SYNTHONE;
        const unsigned first_note = synthone ? 48u : 60u;
        const int selected = voice ? preset_b : preset;
        assert(engine_bass_select_preset(voice, kind[voice], synthone ? selected : 0, &proj.sound) == 0);
        for (int i = 0; i < 1000 && engine_bass_preset_pending(voice); ++i)
            engine_render(buffer, 256);
        assert(!engine_bass_preset_pending(voice));
        assert(engine_bass_bank(voice) == (int)kind[voice]);
        if (synthone) {
            assert(engine_bass_preset_index(voice) == selected);
            if (preserve) {
                capture_authored(voice,&factory[voice]);
            } else {
            engine_arp_cfg settings = authored_arp;
            if (own_arp) {
                /* Read each live-ARP patch's own stored route and settings. */
                assert(original_sound_init(wet_cell, ORIGINAL_SOUND_SYNTHONE, selected));
                assert(original_runtime_init(&wet_reference, wet_cell, 120, NULL, &arena_owner) == ORIGINAL_RUNTIME_OK);
                const float *stored = wet_reference.dsp.synthone.e.t;
                engine_arp_cfg_default(&settings);
                for (unsigned parameter = 60; parameter <= 114; ++parameter)
                    (void)engine_arp_from_s1(&settings, parameter, stored[parameter]);
                assert(settings.on && stored[S1C_P_DLON] > 0 && stored[S1C_P_DLMIX] > 0);
                assert(stored[S1C_P_RVON] > 0 && stored[S1C_P_RVMIX] > 0);
                printf("lane %d preset %d, authored ARP/SEQ, name %s\n",
                       voice, selected, s1_part_program_name(wet_reference.dsp.synthone.program));
            }
            assert(engine_arp_preset(voice, &settings) == S1_EDIT_QUEUED);
            engine_render(buffer, 256);
            engine_arp_settings arp;
            assert(engine_arp_settings_read(voice, &arp) && arp.on == settings.on);
            if (stress) set_stress(voice, buffer);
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
    if (argc == 9) {
        const int delay_send = atoi(argv[8]);
        assert(delay_send >= 0 && delay_send <= 127);
        proj.sound.v[T_MIX][PART_909][MX_DLY] = (uint8_t)delay_send;
    }
    assert(project_save() == 0);
    if (stress || preserve) {
        boot();
        for (unsigned lane=0;lane<2;++lane) {
            int32_t buffer[512];
            for (int i=0;i<1000 && engine_bass_preset_pending(lane);++i) engine_render(buffer,256);
            assert(!engine_bass_preset_pending(lane));
            assert(engine_bass_preset_index(lane)==(lane ? preset_b : preset));
            if (stress) {
                check_stress(lane);
                s1_patch_value dt, mix;
                assert(engine_s1_patch_read(lane,S1C_P_DLT,&dt));
                assert(engine_s1_patch_read(lane,S1C_P_DLMIX,&mix));
                printf("delay-readback lane=%u program=%u seconds=%0.9f mix=%0.9f\n",
                    lane,engine_bass_preset_index(lane),(double)dt.physical,(double)mix.physical);
                printf("lane %u preset %u reloaded with polyphony and wet Delay/Room\n",lane,engine_bass_preset_index(lane));
            } else {
                check_authored(lane,&factory[lane]);
                printf("lane %u preset %u reloaded with factory voicing, FX and arp=%u\n",lane,engine_bass_preset_index(lane),factory[lane].fields[0]);
            }
        }
    }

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
    const char *probe=getenv("DNBOX_WET_PROBE_NOTES");
    if(probe) probe_wet((unsigned)atoi(probe));
    return 0;
}
