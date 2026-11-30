/* SPDX-License-Identifier: GPL-3.0-only */
/* Real input/audio paths: an unchanged navigation target must not reload edits. */
#if X0X_S1C && DNBOX_DIAG_S1_906_SPLIT
#define _POSIX_C_SOURCE 200809L
#define BOARD_SMK37 1
#include "../../firmware/hal/fm1_flash_map.h"
#include "app/s1c_part.h"
#endif
#define CHICAGO_PRESENTATION_NO_MAIN
#include "chicago_presentation_test.c"
static void detent(int role,int direction)
{now_ms+=1000;enc_acc[role]=direction;ui_input_only();}
static void await_ready(int v)
{
    for(int i=0;i<5000 && engine_bass_preset_pending(v);i++)audio();
    CHECK(!engine_bass_preset_pending(v));
}
static void selected(int v,int bank,int preset)
{
    fixture(v,bank);CHECK(!engine_bass_select_preset(v,bank,preset,&proj.sound));await_ready(v);
    CHECK(!engine_bass_preset_pending(v));CHECK(engine_bass_preset_index(v)==preset);
    int param=bank?1:ORIGINAL_CHICAGO_CUTOFF;
    pref_t ref=PR(R_ENG,T_303,v,param);int value=pref_get(ref);
    pref_set(ref,value==127?126:value+1);
    /* The removal-only Synth One init exposes performance controls only;
     * these must not become persistent preset edits. Other banks still must. */
    CHECK(engine_bass_preset_edited(v)==(bank!=ORIGINAL_SOUND_SYNTHONE));
    audio(); /* Drain the accepted edit before isolating wheel-deferred requests. */
    ui.dirty=save_wait=0;
}
static void unchanged_detent(int v,int role,int direction,int pending)
{
    sound_t before=proj.sound;unsigned calls=engine_bass_choice_serial();uint32_t rev=song_structure_revision;
    int preset=engine_bass_requested_preset(v),bank=engine_bass_requested_bank(v),page=cur_page();
    int edited=engine_bass_preset_edited(v);
    detent(role,direction);
    CHECK(engine_bass_choice_serial()==calls);CHECK(engine_bass_preset_pending(v)==pending);
    CHECK(engine_bass_requested_preset(v)==preset && engine_bass_requested_bank(v)==bank);
    CHECK(!memcmp(&before,&proj.sound,sizeof before));CHECK(ui.dirty==0 && save_wait==0);
    CHECK(song_structure_revision==rev && cur_page()==page);
    for(int i=0;i<3;i++)audio();
    CHECK(engine_bass_preset_pending(v)==pending);CHECK(!memcmp(&before,&proj.sound,sizeof before));
    CHECK(engine_bass_preset_edited(v)==edited);
}
#if X0X_S1C && DNBOX_DIAG_S1_906_SPLIT
static unsigned char split_pack[84 * 1024];

static void load_synthone_banks(void)
{
    const char *path = getenv("S1_PACK");
    CHECK(path);
    FILE *file = fopen(path, "rb");
    CHECK(file);
    memset(split_pack, 255, sizeof split_pack);
    CHECK(fread(split_pack, 1, sizeof split_pack, file) == 85380 && !ferror(file));
    CHECK(fclose(file) == 0);
    CHECK(s1_part_set_split_pack(split_pack, 68 * 1024, split_pack + 68 * 1024, 16 * 1024) == 906);
}

static void synthone_banks(void)
{
    static const int first[] = {1, 136, 182, 210, 253, 279, 367,
                                467, 518, 619, 680, 695, 737};
    for (int voice = 0; voice < 2; ++voice) {
        fixture(voice, ORIGINAL_SOUND_SYNTHONE);
        engine_bass_wheel_owners(1u << voice);
        for (unsigned bank = 0; bank < sizeof first / sizeof first[0]; ++bank) {
            detent(EN_K2, 1);
            CHECK(engine_bass_requested_preset(voice) == first[bank]);
            CHECK(engine_bass_preset_index(voice) == 0);
        }
        detent(EN_K2, 1);
        CHECK(engine_bass_requested_preset(voice) == 737);
        detent(EN_K3, 1);
        CHECK(engine_bass_requested_preset(voice) == 738);
        engine_bass_cancel_preset(voice);
        CHECK(engine_bass_requested_preset(voice) == 0);
        detent(EN_K2, 1);
        CHECK(engine_bass_requested_preset(voice) == 1);
        engine_bass_wheel_owners(0);
        await_ready(voice);
        CHECK(original_sound_s1_program(proj.sound.v[T_303][voice]) == 1);

        CHECK(!engine_bass_select_preset(voice, ORIGINAL_SOUND_SYNTHONE, 135, &proj.sound));
        await_ready(voice);
        detent(EN_K3, 1);
        CHECK(engine_bass_requested_preset(voice) == 135);
        CHECK(!engine_bass_preset_pending(voice));
        detent(EN_K2, 1);
        await_ready(voice);
        CHECK(engine_bass_preset_index(voice) == 136);
        CHECK(!engine_bass_select_preset(voice, ORIGINAL_SOUND_SYNTHONE, 906, &proj.sound));
        await_ready(voice);
        detent(EN_K3, 1);
        CHECK(engine_bass_requested_preset(voice) == 906);
        CHECK(!engine_bass_preset_pending(voice));
        const char *capture = getenv("S1_CAPTURE");
        if (capture && !voice) shot(capture, "synth-one-banks");
    }
    split_pack[10] ^= 1;   /* Bank count is in the first sector, outside the legacy CRC. */
    CHECK(!s1_part_set_split_pack(split_pack, 68 * 1024, split_pack + 68 * 1024, 16 * 1024));
    split_pack[10] ^= 1;
    split_pack[85379] ^= 1;
    CHECK(!s1_part_set_split_pack(split_pack, 68 * 1024, split_pack + 68 * 1024, 16 * 1024));
    CHECK(engine_bass_preset_index(1) == 906 && !strcmp(matrix_preset_name(1), "INIT"));
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    detent(EN_K2, 1);
    detent(EN_K3, 1);
    CHECK(engine_bass_requested_preset(0) == 0 && !engine_bass_preset_pending(0));
}

static void synthone_full_patch(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    CHECK(!engine_bass_select_preset(1, ORIGINAL_SOUND_SYNTHONE, 0, &proj.sound));
    await_ready(1);
    s1_patch_value a, b;
    CHECK(engine_s1_patch_read(0, 44, &a));
    CHECK(engine_s1_patch_read(1, 44, &b));
    undo_start();
    CHECK(engine_s1_patch_set(0, a.revision, 44, 98) == S1_EDIT_QUEUED);
    audio();
    CHECK(engine_s1_patch_read(0, 44, &a) && a.position == 98);
    s1_patch_value other;
    CHECK(engine_s1_patch_read(1, 44, &other) && other.physical == b.physical);
    CHECK(engine_bass_preset_edited(0) && !engine_bass_preset_edited(1));
    CHECK(!engine_bass_sound_validate(&proj.sound));
    CHECK(undo_commit_stable() == 1);
    do_undo(0);
    audio();
    CHECK(engine_s1_patch_read(0, 44, &a) && a.physical == b.physical);
    do_undo(1);
    audio();
    CHECK(engine_s1_patch_read(0, 44, &a) && a.position == 98);
    CHECK(!project_save());
    CHECK(!engine_bass_select_preset(0, ORIGINAL_SOUND_SYNTHONE, 0, &proj.sound));
    await_ready(0);
    CHECK(engine_s1_patch_read(0, 44, &a) && a.physical == b.physical);
    CHECK(!project_load());
    engine_apply_sound(&proj.sound);
    audio();
    CHECK(engine_s1_patch_read(0, 44, &a) && a.position == 98);
    CHECK(!engine_bass_sound_validate(&proj.sound));

    undo_start();
    CHECK(engine_s1_patch_set(0, a.revision, 44, 24) == S1_EDIT_QUEUED);
    CHECK(ui_project_begin() == UI_PROJECT_BUSY);
    audio();
    CHECK(engine_s1_patch_read(0, 44, &a) && a.position == 24);
    CHECK(undo_commit_stable() == 1);
    do_undo(0);
    audio();
    CHECK(engine_s1_patch_read(0, 44, &a) && a.position == 98);
    do_undo(1);
    audio();
    CHECK(engine_s1_patch_read(0, 44, &a) && a.position == 24);

    sound_t legacy = proj.sound;
    uint8_t *extra = (uint8_t *)s1_sound_extra(&legacy, 0);
    extra[s1_extra_index(44)] = 129;
    CHECK(engine_bass_sound_validate(&legacy) < 0);
    legacy.v[T_303][0][25] &= (uint8_t)~(S1_EXTRA_MASK >> 24);
    engine_bass_sound_refresh(&legacy, 0);
    memset(extra, 0xa5, S1_EXTRA_BYTES);
    CHECK(!engine_bass_sound_validate(&legacy));
    proj.sound = legacy;
    engine_apply_sound(&proj.sound);
    audio();
    CHECK(engine_s1_patch_read(0, 44, &a) && a.physical == b.physical);
    CHECK(engine_s1_patch_set(0, a.revision, 44, 67) == S1_EDIT_QUEUED);
    audio();
    CHECK(!engine_bass_sound_validate(&proj.sound));
    CHECK(s1_sound_extra(&proj.sound, 0)[s1_extra_index(44)] == 68);
}

static void synthone_editor_menu(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    open_list_of_pages();
    unsigned group = 0;
    while (group < ui.list_n && (list_rows[group].kind != R_SECTION ||
           strcmp(pref_name(list_rows[group]), "DELAY"))) ++group;
    CHECK(group < ui.list_n);
    ui.list_sel = (uint8_t)group;
    list_enter();
    unsigned control = 0;
    while (control < ui.list_n && strcmp(pref_name(list_rows[control]), "MIX")) ++control;
    CHECK(control < ui.list_n);
    ui.list_sel = (uint8_t)control;
    s1_patch_value before, after;
    CHECK(engine_s1_patch_read(0, 44, &before));
    detent(EN_ALGO, 1);
    detent(EN_ALGO, 1);
    audio();
    CHECK(engine_s1_patch_read(0, 44, &after) && after.position == before.position + 2);
    CHECK(ui_menu_arrow(-1) && list_rows[ui.list_sel].kind == R_SECTION);
}

static void synthone_panel_controls(void)
{
    for (int voice = 0; voice < NBASS; ++voice) {
        fixture(voice, ORIGINAL_SOUND_SYNTHONE);
        unsigned seen = 0;
        for (unsigned page = 0; page < pg.n; ++page) {
            *page_of(V_PART) = (uint8_t)page;
            for (unsigned knob = 0; knob < 4; ++knob) {
                const pref_t ref = pg.r[page][knob];
                if (ref.kind != R_S1PATCH) continue;
                const s1_patch_descriptor *patch = s1_patch_at(ref.c);
                CHECK(patch && ref.b == voice && !ref.a);
                CHECK(!(seen & (1u << ref.c)));
                seen |= 1u << ref.c;
                CHECK(s1_ref_id(ref) == patch->factory_id);
                CHECK(!strcmp(pref_desc(ref)->name, patch->label));
                s1_patch_value before, after;
                CHECK(engine_s1_patch_read((unsigned)voice, patch->factory_id, &before));
                const int delta = before.position == S1_PATCH_STEPS ? -1 : 1;
                detent(EN_K1 + (int)knob, delta);
                audio();
                CHECK(engine_s1_patch_read((unsigned)voice, patch->factory_id, &after));
                CHECK(after.position == before.position + delta);
            }
        }
        CHECK(seen == (1u << S1_PATCH_COUNT) - 1u);
    }
}

static void synthone_all_controls(void)
{
    for (unsigned voice = 0; voice < NBASS; ++voice) {
        fixture((int)voice, ORIGINAL_SOUND_SYNTHONE);
        edges(1u << B_SEL, 0);
        edges(0, 0);
        CHECK(ui.overlay == O_LIST);
        pref_t groups[14];
        unsigned group_count = 0, control_count = 0;
        uint8_t seen[150] = {0};
        for (unsigned i = 0; i < ui.list_n; ++i) {
            if (list_rows[i].kind != R_SECTION) continue;
            CHECK(group_count < sizeof groups / sizeof groups[0]);
            groups[group_count++] = list_rows[i];
        }
        CHECK(group_count == sizeof groups / sizeof groups[0]);
        for (unsigned group = 0; group < group_count; ++group) {
            for (unsigned i = 0; i < ui.list_n; ++i) {
                if (list_rows[i].kind == R_SECTION && list_rows[i].a == groups[group].a &&
                    list_rows[i].c == groups[group].c) {
                    ui.list_sel = (uint8_t)i;
                    break;
                }
            }
            CHECK(ui_menu_arrow(1));
            for (unsigned i = 0; i < ui.list_n; ++i) {
                const pref_t r = list_rows[i];
                CHECK(r.b == voice);
                CHECK(r.kind == R_S1PATCH ||
                      (r.kind == R_ENG && r.a == T_303 && r.c == ORIGINAL_SYNTHONE_CRUSH));
                unsigned id = r.kind == R_S1PATCH ? s1_ref_id(r) : S1C_P_BCSR;
                CHECK(id < sizeof seen && !seen[id]++);
                CHECK(pref_desc(r) && pref_desc(r)->max && *pref_name(r));
                ui.list_sel = (uint8_t)i;
                int position = pref_get(r), delta = position == pref_desc(r)->max ? -1 : 1;
                if (r.kind == R_S1PATCH && (position == 0 || position == pref_desc(r)->max)) {
                    const sound_t before = proj.sound;
                    ui.dirty = 0;
                    detent(EN_ALGO, -delta);
                    CHECK(!engine_s1_patch_pending() && !ui.dirty);
                    CHECK(!memcmp(&before, &proj.sound, sizeof before));
                }
                detent(EN_ALGO, delta);
                audio();
                CHECK(pref_get(r) == position + delta);
                ++control_count;
            }
            CHECK(ui_menu_arrow(-1));
        }
        CHECK(control_count == 91);
        for (unsigned id = 0; id < sizeof seen; ++id) {
            const int expected = (id < 60 && id != 33) ||
                (id >= 115 && id <= 137) || id == S1_EXTRA_TEMPO_SYNC || id == S1_EXTRA_SYNC_BPM ||
                (id >= 141 && id <= 144) || id == 146 || id >= 148;
            CHECK(seen[id] == expected);
        }
        s1_patch_value disabled, restored;
        const unsigned rate = 15;
        CHECK(engine_s1_patch_read(voice, rate, &disabled));
        CHECK(engine_s1_patch_set(voice, disabled.revision, S1_EXTRA_TEMPO_SYNC, 0) == S1_EDIT_QUEUED);
        audio();
        CHECK(engine_s1_patch_read(voice, rate, &disabled));
        CHECK(!project_save() && !project_load());
        engine_apply_sound(&proj.sound);
        audio();
        CHECK(engine_s1_patch_read(voice, rate, &restored));
        CHECK(restored.position == disabled.position && restored.physical == disabled.physical);
    }
}

static void synthone_sync_rates(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    CHECK(!engine_bass_select_preset(0, ORIGINAL_SOUND_SYNTHONE, 17, &proj.sound));
    await_ready(0);
    s1_patch_value sync, original, changed, restored;
    CHECK(engine_s1_patch_read(0, S1_EXTRA_TEMPO_SYNC, &sync) && sync.position == 0);
    CHECK(engine_s1_patch_read(0, 43, &original));
    CHECK(engine_s1_patch_set(0, sync.revision, S1_EXTRA_TEMPO_SYNC, 1) == S1_EDIT_QUEUED);
    audio();
    CHECK(engine_s1_patch_read(0, 43, &changed));
    CHECK(engine_s1_patch_set(0, sync.revision, S1_EXTRA_SYNC_BPM, 17) == S1_EDIT_QUEUED);
    audio();
    CHECK(engine_s1_patch_read(0, 43, &restored) && restored.physical != changed.physical);
    CHECK(engine_s1_patch_set(0, sync.revision, S1_EXTRA_TEMPO_SYNC, 0) == S1_EDIT_QUEUED);
    audio();
    CHECK(engine_s1_patch_read(0, 43, &restored) && restored.physical == original.physical);
    CHECK(!project_save() && !project_load());
    engine_apply_sound(&proj.sound);
    audio();
    CHECK(engine_s1_patch_read(0, 43, &restored) && restored.physical == original.physical);
}

static void synthone_preset_arp(void)
{
    fixture(0, ORIGINAL_SOUND_SYNTHONE);
    const pref_t speed = PR(R_ARP, ARP_F_SPEED, 0, 0);
    CHECK(pref_desc(speed)->max == ARP_S1_RATE_COUNT - 1);
    for (unsigned rate = 0; rate < ARP_S1_RATE_COUNT; ++rate) {
        engine_arp_settings edited;
        ui.dirty = 0;
        pref_set(speed, (int)rate);
        CHECK(ui.dirty && engine_arp_pending());
        CHECK(project_save() == -8 && ui_project_begin() == UI_PROJECT_BUSY);
        audio();
        CHECK(engine_arp_settings_read(0, &edited) && edited.s1_rate == rate + 1);
        if (!rate) CHECK(edited.speed == 0);  /* the longest legacy fallback */
    }
    proj.set.bpm_x10 = 1200;
    seq.bpm = 120.0f;
    CHECK(!engine_bass_select_preset(0, ORIGINAL_SOUND_SYNTHONE, 906, &proj.sound));
    await_ready(0);
    engine_arp_settings settings;
    engine_arp_steps steps;
    CHECK(engine_arp_settings_read(0, &settings));
    CHECK(settings.on && settings.mode == ARP_SEQ && settings.length == 8 && settings.range == 2);
    CHECK(engine_arp_steps_read(0, &steps) && steps.offset[0] == 12 && steps.offset[1] == 7);
    CHECK(seq_tempo(&seq) == 120);
    unsigned step;
    uint32_t age;
    engine_bass_on(0, 48, 0, 0);
    audio();
    CHECK(engine_arp_view(0, &step, &age) && step == 0);
    audio();
    CHECK(engine_arp_view(0, &step, &age) && step == 1);
    engine_bass_off(0);
    audio();
    CHECK(engine_arp_set(0, settings.revision, ARP_F_LENGTH, 5) == S1_EDIT_QUEUED);
    audio();
    CHECK(project_save() == 0);
    CHECK(project_load() == 0);
    engine_apply_sound(&proj.sound);
    audio();
    CHECK(engine_arp_settings_read(0, &settings) && settings.on && settings.length == 5);
    CHECK(engine_arp_steps_read(0, &steps) && steps.offset[1] == 7);
    engine_bass_on(0, 48, 0, 0);
    audio();
    audio();
    CHECK(engine_arp_view(0, &step, &age) && step == 1);
    engine_bass_off(0);
    audio();
    /* Simulate a project saved before factory arp state was stored. */
    memset(proj.sound.v[T_303][ARP_BLOCK_VOICE0], 0, NPARAMS_MAX);
    CHECK(project_save() == 0);
    CHECK(project_load() == 0);
    engine_apply_sound(&proj.sound);
    audio();
    undo_start();
    CHECK(engine_arp_settings_read(0, &settings) && settings.on && settings.length == 8);
    CHECK(engine_arp_set(0, settings.revision, ARP_F_LENGTH, 5) == S1_EDIT_QUEUED);
    audio();
    CHECK(undo_commit_stable() == 1);
    uint32_t lo, hi;
    CHECK(undo_undo(&undo, undo_changed, &lo, &hi));
    audio();
    CHECK(engine_arp_settings_read(0, &settings) && settings.on && settings.length == 8);
    CHECK(undo_redo(&undo, undo_changed, &lo, &hi));
    audio();
    CHECK(engine_arp_settings_read(0, &settings) && settings.on && settings.length == 5);
    CHECK(!engine_bass_select_preset(0, ORIGINAL_SOUND_SYNTHONE, 2, &proj.sound));
    await_ready(0);
    CHECK(engine_arp_settings_read(0, &settings) && !settings.on);
    /* The source truncates authored intervals such as 7.71 and 3.78 semitones. */
    CHECK(!engine_bass_select_preset(0, ORIGINAL_SOUND_SYNTHONE, 35, &proj.sound));
    await_ready(0);
    CHECK(engine_arp_settings_read(0, &settings) && settings.on && settings.interval == 7);
    CHECK(!engine_bass_select_preset(0, ORIGINAL_SOUND_SYNTHONE, 272, &proj.sound));
    await_ready(0);
    CHECK(engine_arp_settings_read(0, &settings) && settings.on && settings.interval == 3);
}
#endif
int main(void)
{
    boot();run_ms(50);engine_guard_enable(0);
#if X0X_S1C && DNBOX_DIAG_S1_906_SPLIT
    load_synthone_banks();
    synthone_full_patch();
    synthone_panel_controls();
    synthone_editor_menu();
    synthone_all_controls();
    synthone_sync_rates();
    synthone_preset_arp();
    synthone_banks();
    printf("PASS %u bank, preset and factory arp checks\n", checks);
#endif
    for(int v=0;v<2;v++)for(int bank=0;bank<=ORIGINAL_SOUND_JUNO;bank++)for(int last=0;last<2;last++) {
        int choices=bank==ORIGINAL_SOUND_SYNTHONE?1:(int)original_sound_factories(bank);
        int target=last?choices-1:0,d=last?1:-1;
        {
            int encoder=EN_K2; /* SOUND K6 only; K4 belongs to patterns. */
            selected(v,bank,target);sound_t before=proj.sound;
            for(int i=0;i<3;i++)audio();
            CHECK(!memcmp(&before,&proj.sound,sizeof before));
            unchanged_detent(v,encoder,d,0);
            if(choices==1) {
                /* Single init has no adjacent preset in either direction.
                 * A deferred explicit reload must also remain unpublished. */
                unchanged_detent(v,encoder,-d,0);
                engine_bass_wheel_owners(1u<<v);
                CHECK(!engine_bass_select_preset(v,bank,target,&proj.sound));
                CHECK(engine_bass_preset_pending(v)==3);
                unchanged_detent(v,encoder,d,3);
                unchanged_detent(v,encoder,-d,3);
                engine_bass_wheel_owners(0);await_ready(v);
                CHECK(engine_bass_preset_index(v)==target);
                continue;
            }
            /* A subsequent real adjacent target must still request and apply. */
            unsigned calls=engine_bass_choice_serial();detent(encoder,-d);CHECK(engine_bass_choice_serial()==calls+1);
            CHECK(engine_bass_requested_preset(v)==target-d);await_ready(v);
            CHECK(!engine_bass_preset_pending(v) && engine_bass_preset_index(v)==target-d);
            CHECK(!engine_bass_preset_edited(v));
            /* Preserve a pending endpoint without republishing or changing its
             * old edited cell; the existing request applies when wheels return. */
            selected(v,bank,target-d);engine_bass_wheel_owners(1u<<v);
            CHECK(!engine_bass_select_preset(v,bank,target,&proj.sound));CHECK(engine_bass_preset_pending(v)==3);
            unchanged_detent(v,encoder,d,3);engine_bass_wheel_owners(0);await_ready(v);
            CHECK(!engine_bass_preset_pending(v) && engine_bass_preset_index(v)==target);
            CHECK(!engine_bass_preset_edited(v));
        }
        /* ENGINE clamps only at actual endpoints; Miami/Synth One are interior. */
        if(bank==ORIGINAL_SOUND_CHICAGO || bank==ORIGINAL_SOUND_JUNO) {
            int outward=bank==ORIGINAL_SOUND_CHICAGO?-1:1;
            int neighbor=bank-outward;
            selected(v,bank,target);unchanged_detent(v,EN_K1,outward,0);
            unsigned calls=engine_bass_choice_serial();detent(EN_K1,-outward);
            CHECK(engine_bass_choice_serial()==calls+1);
            CHECK(engine_bass_requested_bank(v)==neighbor);await_ready(v);
            CHECK(engine_bass_bank(v)==neighbor);
            /* Pending endpoint is authoritative even while neighbor is active. */
            selected(v,neighbor,0);engine_bass_wheel_owners(1u<<v);
            CHECK(!engine_bass_select_preset(v,bank,1,&proj.sound));
            CHECK(engine_bass_preset_pending(v)==3);
            unchanged_detent(v,EN_K1,outward,3);
            engine_bass_wheel_owners(0);await_ready(v);
            CHECK(engine_bass_bank(v)==bank && engine_bass_preset_index(v)==1);
        } else {
            for(int direction=-1;direction<=1;direction+=2) {
                selected(v,bank,target);unsigned calls=engine_bass_choice_serial();
                detent(EN_K1,direction);CHECK(engine_bass_choice_serial()==calls+1);
                CHECK(engine_bass_requested_bank(v)==bank+direction);await_ready(v);
                CHECK(engine_bass_bank(v)==bank+direction);
            }
        }
        /* Explicit API same-preset reload remains an intentional factory reset. */
        selected(v,bank,target);uint8_t expected[NPARAMS_MAX];
        CHECK(original_sound_init(expected,bank,target));unsigned calls=engine_bass_choice_serial();
        CHECK(!engine_bass_select_preset(v,bank,target,&proj.sound));CHECK(engine_bass_choice_serial()==calls+1);await_ready(v);
        CHECK(!engine_bass_preset_edited(v));CHECK(!memcmp(expected,proj.sound.v[T_303][v],sizeof expected));
    }
    /* USER (ffff) and out-of-range factory identities are not valid OS cells.
     * Invalid API navigation must not publish or overwrite an edited sound. */
    for(int v=0;v<2;v++)for(int bank=0;bank<=ORIGINAL_SOUND_JUNO;bank++) {
        selected(v,bank,0);sound_t before=proj.sound;
        unsigned serial=engine_bass_choice_serial();
        CHECK(engine_bass_select_preset(v,bank,-1,&proj.sound)==-1);
        CHECK(engine_bass_select_preset(v,bank,original_sound_factories(bank),&proj.sound)==-1);
        CHECK(engine_bass_choice_serial()==serial && !engine_bass_preset_pending(v));
        CHECK(!memcmp(&before,&proj.sound,sizeof before));
    }
    printf("PASS %u preset navigation no-op checks: both voices/all four engines/preset edges, K4/K6/K5, edits, pending, adjacent requests, invalid targets and explicit API reload\n",checks);return 0;
}
