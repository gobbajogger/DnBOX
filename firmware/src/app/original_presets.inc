/* SPDX-License-Identifier: GPL-3.0-only */
/* Textually included by engine.c: replacement-only patch publication. */
static int16_t bass_named_preset[NBASS] = {-1, -1};
static void arp_adopt(int v, const sound_t *sound, int preset_change); /* engine_arp.inc */
static volatile uint8_t bass_preview_dirty, bass_wheel_mask, bass_edit_depth;
#if X0X_SYNTHONE_PATCH
/* One main-loop edit per part. A new adoption invalidates its predecessor,
 * even on a project reload or a new choice of the same named preset. */
static volatile uint8_t note_lock_applied[NBASS];
static volatile uint32_t s1_patch_revision[NBASS];
static uint32_t s1_patch_identity(unsigned voice)
{ return (s1_patch_revision[voice] << 1) | voice; }

static volatile struct { uint8_t pending, slot, position; } s1_edit[NBASS];
int engine_s1_patch_pending(void)
{ return s1_edit[0].pending || s1_edit[1].pending; }

static void s1_patch_replaced(int voice)
{
    ++s1_patch_revision[voice];
    if (original_bass[voice].kind == ORIGINAL_SOUND_SYNTHONE) note_lock_applied[voice] = 0;
    s1_edit[voice].pending = 0;
}
#endif

static volatile uint32_t bass_request[NBASS], bass_applied[NBASS];
#if X0X_S1C
/* Foreground owns the inactive copy while publishing. No effect arena is
 * attached until the audio boundary admits the corresponding request. */
static s1_dry_part bass_prepared_s1[NBASS] POOL;
#endif
static uint32_t bass_request_serial;
static volatile uint32_t bass_publish_seq[NBASS], bass_midi_mark[NBASS], bass_cq_mark[NBASS];
typedef struct { uint32_t token, midi, cq; } bass_request_t;
/* Per-pattern preset recall (owner 2026-11-12 02:42): a request may wait for
 * its pattern. 0xFF = no gate (every ordinary preset choice). */
static volatile uint8_t bass_gate_pat[NBASS] = {0xFF, 0xFF};
static void bass_preset_boundary_voice(int v);
static const bass_identity_entry_t BASS_SOUND_REGISTRY[4] = {
    {ORIGINAL_SOUND_CHICAGO_ID, ORIGINAL_SOUND_SCHEMA, 22, 1},
    {ORIGINAL_SOUND_MIAMI_ID, ORIGINAL_SOUND_SCHEMA, 18, 1},
    {ORIGINAL_SOUND_SYNTHONE_ID, ORIGINAL_SOUND_SCHEMA, ORIGINAL_SYNTHONE_NPARAMS, 1},
    {ORIGINAL_SOUND_JUNO_ID, ORIGINAL_SOUND_SCHEMA, ORIGINAL_JUNO_NPARAMS, 1}
};

static int bass_request_snapshot(int voice, bass_request_t *r)
{
    uint32_t serial = bass_publish_seq[voice];
    if (serial & 1u) return 0;
    __asm__ volatile("" ::: "memory");
    r->token = bass_request[voice]; r->midi = bass_midi_mark[voice]; r->cq = bass_cq_mark[voice];
    __asm__ volatile("" ::: "memory");
    return serial == bass_publish_seq[voice];
}
#if X0X_S1C
enum { BASS_REQ_PRESET_BITS = 10 };
#else
enum { BASS_REQ_PRESET_BITS = 7 };
#endif
#define BASS_REQ_PRESET_MASK ((1u << BASS_REQ_PRESET_BITS) - 1u)
#define BASS_REQ_SERIAL_SHIFT (BASS_REQ_PRESET_BITS + 2)
#define BASS_REQ_SERIAL_MASK ((1u << (31 - BASS_REQ_SERIAL_SHIFT)) - 1u)
static void bass_publish_request(int voice, uint32_t token, uint8_t gate)
{
    ++bass_publish_seq[voice];
    __asm__ volatile("" ::: "memory");
    bass_gate_pat[voice] = gate;
    bass_midi_mark[voice] = plat_midi_mark(); bass_cq_mark[voice] = cq_w;
#if X0X_S1C
    if ((token & 0x80000000u) &&
        ((token >> BASS_REQ_PRESET_BITS) & 3u) == ORIGINAL_SOUND_SYNTHONE) {
        unsigned preset = token & BASS_REQ_PRESET_MASK;
        s1_dry_part *next = &bass_prepared_s1[voice];
        memset(next, 0, sizeof *next);
        (void)s1_part_program(next, preset ? preset - 1u : S1_PART_INIT);
    }
#endif
    bass_request[voice] = token;
    __asm__ volatile("" ::: "memory");
    ++bass_publish_seq[voice];
}
#if X0X_SYNTHONE_PATCH
static int s1_snapshot_locked(unsigned voice, s1_patch_snapshot *out)
{
    const original_runtime_part *owner = &original_bass[voice];
    int ready = owner->kind == ORIGINAL_SOUND_SYNTHONE && owner->status == ORIGINAL_RUNTIME_OK;
    if (ready) {
        out->revision = s1_patch_identity(voice);
        out->note_locked = note_lock_applied[voice];
        out->preset = bass_named_preset[voice];
        for (unsigned i = 0; i < S1_PATCH_COUNT; ++i)
            out->physical[i] = s1_part_patch_value(&owner->dsp.synthone, i);
    }
    return ready;
}
X0X_COLD int engine_s1_patch_snapshot(unsigned voice, s1_patch_snapshot *out)
{
    if (voice >= NBASS || !out) return 0;
    uint32_t lock=plat_cq_lock();
    int ready=s1_snapshot_locked(voice,out);
    plat_cq_unlock(lock);
    return ready;
}

static int s1_envelope_locked(unsigned voice, unsigned filter, float *level, unsigned *stage, unsigned *key_down)
{
    const original_runtime_part *owner = &original_bass[voice];
    int selected = -1;
#if X0X_S1C
    if (owner->kind == ORIGINAL_SOUND_SYNTHONE && owner->status == ORIGINAL_RUNTIME_OK)
        selected = s1_part_env_view(&owner->dsp.synthone, filter, level, stage, key_down) ? 0 : -1;
#else
    if (owner->kind == ORIGINAL_SOUND_SYNTHONE && owner->status == ORIGINAL_RUNTIME_OK) {
        const s1_dry_part *part = &owner->dsp.synthone;
        /* Same voice as engine_bass_voice_view: the loudest started one. */
        for (unsigned i = 0; i < S1_CORE_VOICES; ++i)
            if (part->voice[i].started &&
                (selected < 0 || part->voice[i].amp.level > part->voice[selected].amp.level))
                selected = (int)i;
        if (selected >= 0) {
            const dnbx_s1_envelope_state *e = filter ? &part->voice[selected].filter : &part->voice[selected].amp;
            *level = e->level; *stage = e->stage; *key_down = part->down[selected];
        }
    }
#endif
    return selected >= 0;
}

int engine_s1_envelope_view(unsigned voice, unsigned filter, float *level, unsigned *stage, unsigned *key_down)
{
    if (voice >= NBASS || !level || !stage || !key_down) return 0;
    uint32_t lock=plat_cq_lock();
    int ok=s1_envelope_locked(voice,filter,level,stage,key_down);
    plat_cq_unlock(lock);
    return ok;
}

#if X0X_UI_SMALL_CANVAS
X0X_COLD int engine_s1_matrix_snapshot(unsigned voice,s1_matrix_telemetry *out)
{
    if (voice>=NBASS || !out) return 0;
    out->eg[0].level=out->eg[1].level=0;
    out->eg[0].stage=out->eg[1].stage=0;
    out->eg[0].held=out->eg[1].held=0;
    uint32_t lock=plat_cq_lock();
    int ready=s1_snapshot_locked(voice,&out->patch);
    if (ready) {
#if X0X_S1C
        s1_part_matrix_view(&original_bass[voice].dsp.synthone,out);
#else
        for(unsigned f=0;f<2;f++)
            out->eg[f].ok=s1_envelope_locked(voice,f,&out->eg[f].level,&out->eg[f].stage,&out->eg[f].held);
        out->voice_ok=original_runtime_voice_view(&original_bass[voice],&out->voice_amp,&out->voice_mod,
                                                  &out->voice_stage,&out->voice_held);
#endif
    }
    plat_cq_unlock(lock);
    return ready;
}
#endif

int engine_s1_patch_read(unsigned voice, unsigned factory_id, s1_patch_value *out)
{
    s1_patch_snapshot snapshot;
    int slot = s1_patch_slot(factory_id);
    if (slot < 0 || !out || !engine_s1_patch_snapshot(voice, &snapshot)) return 0;
    const s1_patch_descriptor *d = s1_patch_at((unsigned)slot);
    out->revision = snapshot.revision;
    out->note_locked = snapshot.note_locked;
    out->preset = snapshot.preset;
    out->physical = snapshot.physical[slot];
    out->position = (uint8_t)((out->physical - d->minimum) *
        (S1_PATCH_STEPS / (d->maximum - d->minimum)) + .5f);
    return 1;
}

int engine_s1_patch_set(unsigned voice, uint32_t revision, unsigned factory_id, unsigned position)
{
    int slot = s1_patch_slot(factory_id);
    if (voice >= NBASS || slot < 0 || position > S1_PATCH_STEPS) return S1_EDIT_REJECTED;
    uint32_t lock = plat_cq_lock();
    int status = S1_EDIT_REJECTED;
    uint32_t request = bass_request[voice];
    if (original_bass[voice].kind == ORIGINAL_SOUND_SYNTHONE &&
        original_bass[voice].status == ORIGINAL_RUNTIME_OK &&
        s1_patch_identity(voice) == revision &&
        !((request & 0x80000000u) && request != bass_applied[voice])) {
        if (s1_edit[voice].pending || note_lock_applied[voice]) status = S1_EDIT_BUSY;
        else {
            s1_edit[voice].slot = (uint8_t)slot;
            s1_edit[voice].position = (uint8_t)position;
            s1_edit[voice].pending = 1;
            status = S1_EDIT_QUEUED;
        }
    }
    plat_cq_unlock(lock);
    return status;
}
#endif

static void bass_tag_set(sound_t *sound, int voice, int bank, int preset, int edited)
{
    bass_sound_info_t info = {{original_sound_engine_id((unsigned)bank), ORIGINAL_SOUND_SCHEMA,
        (uint8_t)original_sound_count((unsigned)bank), BASS_IDENTITY_KNOWN},
        (uint16_t)preset, (uint8_t)(edited ? BASS_SOUND_EDITED : 0)};
    (void)bass_sound_tag_encode(&sound->bass[voice], &info, BASS_SOUND_REGISTRY, 4);
}
#if X0X_SYNTHONE_PATCH
static void s1_patch_boundary(void)
{
    if (bass_edit_depth || !engine_s1_patch_pending()) return;
    for (unsigned v = 0; v < NBASS; ++v) {
        if (!s1_edit[v].pending || note_lock_applied[v]) continue;
        s1_edit[v].pending = 0;
        if (!mot_base_snd || original_bass[v].kind != ORIGINAL_SOUND_SYNTHONE ||
            original_bass[v].status != ORIGINAL_RUNTIME_OK) continue;
        sound_t *sound = (sound_t *)mot_base_snd;
        uint8_t *cell = sound->v[T_303][v];
        if (!original_sound_s1_set(cell, s1_edit[v].slot, s1_edit[v].position)) continue;
        s1_part_apply_cell(&original_bass[v].dsp.synthone, cell);
        bass_tag_set(sound, v, ORIGINAL_SOUND_SYNTHONE, bass_named_preset[v], 1);
    }
}
#endif
/* Compact Synth One uses the cell's extension bytes for its 10-bit preset.
 * Other engines and stock INIT retain the legacy byte and project encoding. */
static unsigned bass_cell_preset(const uint8_t *cell)
{
#if X0X_S1C
    if (cell[29] == ORIGINAL_SOUND_SYNTHONE) return original_sound_s1_program(cell);
#endif
    return cell[30];
}
static int bass_tagged_cell_validate(uint8_t *cell, bass_sound_tag_t *tag, int *bank)
{
    bass_sound_info_t info;
    int adopted = original_sound_adopt_legacy_cell(cell);
    if (!original_sound_valid(cell)) return -9;
    if (adopted) {
        bass_sound_info_t next = {{ORIGINAL_SOUND_SYNTHONE_ID, ORIGINAL_SOUND_SCHEMA,
            (uint8_t)original_sound_count(ORIGINAL_SOUND_SYNTHONE), BASS_IDENTITY_KNOWN}, 0, 0};
        if (bass_sound_tag_encode(tag, &next, BASS_SOUND_REGISTRY, 4) != BASS_IDENTITY_READY)
            return -9;
        info = next;
    } else if (bass_sound_tag_decode(&info, tag, BASS_SOUND_REGISTRY, 4) != BASS_IDENTITY_READY) {
        return -9;
    }
    *bank = cell[29];
    if (info.identity.engine != original_sound_engine_id((unsigned)*bank) ||
        info.preset != bass_cell_preset(cell) || info.flags != (original_sound_edit_mask(cell) ? BASS_SOUND_EDITED : 0)) return -9;
    return 0;
}
int engine_bass_sound_bank(const sound_t *sound, int voice)
{
    int bank;
    sound_t *mut = (sound_t *)sound;
    return mut && (unsigned)voice < NBASS &&
        !bass_tagged_cell_validate(mut->v[T_303][voice], &mut->bass[voice], &bank) ? bank : -1;
}
X0X_COLD int engine_bass_sound_validate(const sound_t *sound)
{
    if (!sound) return -1;
    for (int v = 0; v < NBASS; ++v) if (engine_bass_sound_bank(sound, v) < 0) return -9;
    return 0;
}
#if X0X_BASS_NOTE_SOUND
/* Per-note bass sound lock (owner 2026-11-12 02:43, 03:12). Capture is ported
 * from 279df014c/76f9f88fd (deleted with bass303 in 18481a63, last tree c4ecd248),
 * adapted to the original Chicago/Miami cell. Playback is new: the locked cell
 * and part mixer are applied at that note's onset, before the key. Capture runs
 * only while NOTE LOCK is on (runtime, not saved); with no lock records the
 * onset path does one flag read. */
#if X0X_SYNTHONE_PATCH
static volatile uint8_t note_lock_capture, note_lock_any;
#else
static volatile uint8_t note_lock_capture, note_lock_any, note_lock_applied[NBASS];
#endif
void engine_note_lock_capture(int on) { note_lock_capture = (uint8_t)(on != 0); }
int engine_note_lock_capture_on(void) { return note_lock_capture; }
int engine_bass_note_validate(const lane_t *l)
{
    int bank;
    lane_t *mut=(lane_t *)l;
    if(l->used!=1 || l->t!=BASS_NOTE_TARGET || l->pat>=NPAT ||
       l->part<PART_303A || l->part>PART_303B || l->v>=NSTEPS ||
       l->i!=BASS_NOTE_VERSION || l->rsv)return -1;
    for(int i=BASS_NOTE_USED;i<NSTEPS;i++)if(l->val[i])return -1;
    int rc=bass_tagged_cell_validate(mut->val,(bass_sound_tag_t *)(mut->val+BASS_NOTE_TAG),&bank);
    if(rc)return rc;
    for(int i=0;i<MX_NPARAMS;i++)if(l->val[BASS_NOTE_MIX+i]>engine_param(T_MIX,l->part,i)->max)return -1;
    return 0;
}
static int bass_note_capture(lane_t *lanes,int pat,int voice,int step,const sound_t *sound,int effective)
{
    if(!lanes || sound!=mot_base_snd || (unsigned)pat>=NPAT ||
       (unsigned)voice>=NBASS || (unsigned)step>=NSTEPS || engine_bass_sound_bank(sound,voice)<0)return -1;
    int k=bass_note_find(lanes,pat,voice,step);
    if(k<0)for(int j=0;j<NLANE;j++)if(!lanes[j].used){k=j;break;}
    if(k<0)return -7;
    lane_t next={0};
    next.used=1;next.gen=(uint8_t)(lanes[k].gen+1);next.t=BASS_NOTE_TARGET;
    next.pat=(uint8_t)pat;next.part=(uint8_t)(PART_303A+voice);next.v=(uint8_t)step;next.i=BASS_NOTE_VERSION;
    __builtin_memcpy(next.val,sound->v[T_303][voice],NPARAMS_MAX);
    __builtin_memcpy(next.val+BASS_NOTE_MIX,sound->v[T_MIX][PART_303A+voice],MX_NPARAMS);
    if(effective) {
        /* Audio owns motion runtime. Capture what this accepted edge hears,
         * including an in-flight ramp, without rewriting the selected base. */
        for(int j=0;j<NLANE;j++) {
            const lane_t *l=&mot.lane[j];
            int value=motion_value(&mot,j);
            if(value<0 || l->part!=PART_303A+voice)continue;
            if(l->t==T_303 && l->v==voice && l->i<NPARAMS_MAX)
                (void)original_sound_set(next.val,l->i,(unsigned)value);
            if(l->t==T_MIX && l->v==PART_303A+voice && l->i<MX_NPARAMS)
                next.val[BASS_NOTE_MIX+l->i]=(uint8_t)value;
        }
    }
    {   /* the tag describes the captured cell (bass_tag_set, into the record) */
        const uint8_t *cell=next.val;
        bass_sound_info_t info = {{original_sound_engine_id((unsigned)cell[29]), ORIGINAL_SOUND_SCHEMA,
            (uint8_t)original_sound_count((unsigned)cell[29]), BASS_IDENTITY_KNOWN},
            (uint16_t)bass_cell_preset(cell), (uint8_t)(original_sound_edit_mask(cell) ? BASS_SOUND_EDITED : 0)};
        if(bass_sound_tag_encode((bass_sound_tag_t *)(next.val+BASS_NOTE_TAG),&info,
                                BASS_SOUND_REGISTRY,4)!=BASS_IDENTITY_READY)return -1;
    }
    if(engine_bass_note_validate(&next))return -1;
    lanes[k].used=0;
    __asm__ volatile("" ::: "memory");
    __builtin_memcpy((uint8_t *)&lanes[k]+1,(const uint8_t *)&next+1,sizeof next-1);
    __asm__ volatile("" ::: "memory");
    lanes[k].used=1;
    return 0;
}
/* 0 captured, 1 NOTE LOCK is off (nothing stored), <0 refused (pool full / sound). */
int engine_bass_note_capture(lane_t *lanes,int pat,int voice,int step,const sound_t *sound)
{return note_lock_capture?bass_note_capture(lanes,pat,voice,step,sound,0):1;}
/* Sequencer calls these only for actual recorder writes, before changing notes.
 * A refusal affects storage only: the accepted live note still auditions. */
int seq_bass_sound_prepare(seq_t *s,int voice,int pat,int step)
{
    if(!note_lock_capture)return 1;
    if(s!=&seq || !mot.lane)return -1;
    return bass_note_capture(mot.lane,pat,voice,step,mot_base_snd,1);
}
void seq_bass_sound_clear(seq_t *s,int voice,int pat,int step)
{if(s==&seq && mot.lane)bass_note_clear(mot.lane,pat,voice,step);}
/* Main loop: whether any lock record exists (the onset path reads only this). */
void engine_note_lock_refresh(void)
{
    uint8_t any=0;
    if(mot.lane)for(int k=0;k<NLANE;k++)if(mot.lane[k].used && mot.lane[k].t==BASS_NOTE_TARGET){any=1;break;}
    note_lock_any=any;
}
static void note_lock_restore(int v)
{
    unsigned n=original_sound_count(original_bass[v].kind);
    note_lock_applied[v]=0;
#if X0X_SYNTHONE_PATCH
    if (original_bass[v].kind == ORIGINAL_SOUND_SYNTHONE)
        s1_part_apply_cell(&original_bass[v].dsp.synthone, mot_base_snd->v[T_303][v]);
#endif
    for(unsigned i=0;i<n;i++)if(!original_sound_is_performance(original_bass[v].kind,i))apply_base(T_303,v,(int)i);
    for(int i=0;i<MX_NPARAMS;i++)apply_base(T_MIX,PART_303A+v,i);
}
/* ISR, a bass onset (s_bon), before the key: the onset's locked sound, or the
 * knobs back after a locked onset. A lock for the other engine is skipped. */
static void note_lock_onset(int v)
{
    const lane_t *l=0;
    if(note_lock_any && mot.lane) {
        int k=bass_note_find(mot.lane,seq.ppat[TRK_BASS0+v],v,eng_step[TRK_BASS0+v]);
        if(k>=0 && mot.lane[k].val[29]==(uint8_t)original_bass[v].kind)l=&mot.lane[k];
    }
    if(!l) { if(note_lock_applied[v])note_lock_restore(v); return; }
#if X0X_SYNTHONE_PATCH
    if (original_bass[v].kind == ORIGINAL_SOUND_SYNTHONE)
        s1_part_apply_cell(&original_bass[v].dsp.synthone, l->val);
#endif
    unsigned n=original_sound_count(original_bass[v].kind);
    for(unsigned i=0;i<n;i++) {
        float value;
        if(original_sound_is_performance(original_bass[v].kind,i))continue;
        if(original_sound_value(l->val,i,&value))(void)original_runtime_param(&original_bass[v],i,value);
    }
    for(int i=0;i<MX_NPARAMS;i++)apply_param(T_MIX,PART_303A+v,i,l->val[BASS_NOTE_MIX+i]);
    note_lock_applied[v]=1;
}
/* ISR, transport stop: no lock outlives playback. */
static void note_lock_stop(void)
{ for(int v=0;v<NBASS;v++)if(note_lock_applied[v])note_lock_restore(v); }
#endif
/* ISR, every sequenced bass onset (s_bon), before the key. */
static void bass_onset(int v)
{
    if (bass_gate_pat[v] < NPAT && !bass_edit_depth) {
        uint32_t before=bass_applied[v];
        bass_preset_boundary_voice(v);
        if (mot_on && before!=bass_applied[v] && original_bass[v].status==ORIGINAL_RUNTIME_OK) {
            int part=PART_303A+v, step=eng_step[part];
            motion_bank_step(&mot,T_303,v,part,seq.ppat[part],step,seq_next_step(&seq,part,step));
        }
    }
#if X0X_BASS_NOTE_SOUND
    note_lock_onset(v);
#endif
}
int engine_bass_sound_adopt(sound_t *sound, int bank0, int bank1)
{ (void)sound; (void)bank0; (void)bank1; return -9; }
void engine_bass_sound_refresh(sound_t *sound, int v)
{
    if (!sound || (unsigned)v >= NBASS || !original_sound_valid(sound->v[T_303][v])) return;
    const uint8_t *cell = sound->v[T_303][v];
    bass_tag_set(sound, v, cell[29], bass_cell_preset(cell), original_sound_edit_mask(cell) != 0);
}
X0X_COLD static int bass_restore_part(const sound_t *sound, int v)
{
    if (engine_bass_sound_bank(sound, v) < 0) return 0;
    if (original_runtime_retire(&original_bass[v]) != ORIGINAL_RUNTIME_OK) return 0;
    int rc = original_runtime_init(&original_bass[v], sound->v[T_303][v], seq_tempo(&seq),
        &original_tuning, &original_fx_owner[v]);
    original_switch_gain[v] = 512u; original_quiet_samples[v] = 0;
#if X0X_SYNTHONE_PATCH
    s1_patch_replaced(v);
#endif
    arp_adopt(v, sound, 0);
    bass_named_preset[v] = (int16_t)bass_cell_preset(sound->v[T_303][v]);
    original_seq_note[v] = -1;
    __builtin_memset(original_key_pitch[v], 0, sizeof original_key_pitch[v]);
    bass_held[v] = bass_held_count[v] = 0;
    for (unsigned s = 0; s < 3; ++s) src_held[s] &= (uint16_t)~(1u << v);
    return rc;
}
X0X_COLD static void bass_restore_sound(const sound_t *sound)
{
    for (int v = 0; v < NBASS; ++v) {
        live_key_context_retire(v, 0);
        (void)bass_restore_part(sound, v);
    }
}
int engine_bass_bank(int v) { return (unsigned)v < NBASS ? original_bass[v].kind : -1; }
int engine_bass_bank_available(int v, int bank)
{
    return (unsigned)v < NBASS && (bank == ORIGINAL_SOUND_JUNO || bank == ORIGINAL_SOUND_SYNTHONE || bank == FACTORY_BANK_MIAMI ||
        (bank == FACTORY_BANK_CHICAGO && original_fx_ready));
}
const x0x_param_t *engine_bass_bank_param(int bank, int parameter)
{ return original_sound_param((unsigned)bank, (unsigned)parameter); }
int engine_bass_preview_changed(void) { return bass_preview_dirty; }
void engine_bass_wheel_owners(uint8_t mask) { bass_wheel_mask = mask; }
int engine_bass_wheel_active(void) { return bass_wheel_mask != 0; }
int engine_bass_preset_index(int v) { return (unsigned)v < NBASS ? bass_named_preset[v] : -1; }
int engine_bass_preset_edited(int v)
{
    return (unsigned)v >= NBASS || !mot_base_snd ||
        original_sound_edit_mask(mot_base_snd->v[T_303][v]) != 0;
}
uint32_t engine_bass_choice_serial(void) { return bass_request_serial; }
int engine_bass_preset_pending(int v)
{
    bass_request_t request;
    if ((unsigned)v >= NBASS) return 0;
    if (!bass_request_snapshot(v, &request)) return 6;
    if (!(request.token & 0x80000000u) || request.token == bass_applied[v]) return 0;
    if (!plat_midi_passed(request.midi) || (int32_t)(cq_r - request.cq) < 0) return 5;
    if (bass_wheel_mask & (1u << v)) return 3;
    if (live_key_owner[v].gate || (bass_held_src[v]==3 && bass_held_count[v]) || original_runtime_owned(&original_bass[v]) || original_quiet_samples[v] < 512u)
        return 2;
    return 1;
}
X0X_COLD int engine_bass_requested_bank(int v)
{ bass_request_t r; return (unsigned)v < NBASS && bass_request_snapshot(v, &r) && engine_bass_preset_pending(v) ? (int)((r.token >> BASS_REQ_PRESET_BITS) & 3u) : engine_bass_bank(v); }
X0X_COLD int engine_bass_requested_preset(int v)
{ bass_request_t r; return (unsigned)v < NBASS && bass_request_snapshot(v, &r) && engine_bass_preset_pending(v) ? (int)(r.token & BASS_REQ_PRESET_MASK) : engine_bass_preset_index(v); }
X0X_COLD void engine_bass_cancel_preset(int v)
{ if ((unsigned)v < NBASS) bass_publish_request(v, 0x40000000u | ((++bass_request_serial & 0x3fffffu) << 8), bass_gate_pat[v]); }
void engine_bass_edit_hold(int hold)
{
    __asm__ volatile("" ::: "memory");
    if (hold) ++bass_edit_depth;
    else if (bass_edit_depth) --bass_edit_depth;
    __asm__ volatile("" ::: "memory");
}
X0X_COLD int engine_bass_base_ready(unsigned mask, const bass_base_state_t *target)
{
    for (int v = 0; v < NBASS; ++v) if (mask & (1u << v)) {
        int bank;
        uint8_t cell[ORIGINAL_SOUND_BYTES];
        bass_sound_tag_t tag = target->tag[v];
        memcpy(cell, target->cell[v], sizeof cell);
        if (bass_tagged_cell_validate(cell, &tag, &bank)) return -5;
        if (!engine_bass_bank_available(v, bank)) return -2;
        /* Typed history restore retains its existing admission contract. Only
         * factory requests own the measured fade/quiescence transition. */
        if ((bass_wheel_mask & (1u << v)) || live_key_owner[v].gate ||
            original_runtime_active(&original_bass[v])) return 2;
    }
    return cq_r != cq_w || live_key_r != live_key_w || live_key_cancel ||
        !plat_midi_passed(plat_midi_mark()) ? 2 : 0;
}
X0X_COLD void engine_bass_base_restore(unsigned mask)
{
    for (int v = 0; v < NBASS; ++v) if (mask & (1u << v)) {
        engine_bass_cancel_preset(v);
        live_key_context_retire(v, 0);
        if (bass_restore_part(mot_base_snd, v)==ORIGINAL_RUNTIME_OK)
            motion_bank_change(&mot,T_303,v,original_bass[v].kind,original_bass[v].kind);
        for (int i = 0; i < MX_NPARAMS; ++i) apply_base(T_MIX, PART_303A + v, i);
    }
}
X0X_COLD int engine_bass_select_preset_at(int v, int bank, int preset, sound_t *sound, int pat)
{
    if ((unsigned)v >= NBASS || !sound || sound != mot_base_snd ||
        (unsigned)preset >= original_sound_factories((unsigned)bank)) return -1;
    if (!engine_bass_bank_available(v, bank)) return -2;
    uint8_t gate = (uint8_t)((unsigned)pat < NPAT ? pat : 0xFF);
    uint32_t token = 0x80000000u | ((++bass_request_serial & BASS_REQ_SERIAL_MASK) << BASS_REQ_SERIAL_SHIFT) |
        ((uint32_t)bank << BASS_REQ_PRESET_BITS) | (uint32_t)preset;
#if X0X_SYNTHONE_PATCH
    s1_edit[v].pending = 0;
#endif
    bass_preview_dirty = 1;
    bass_publish_request(v, token, gate);
    return 0;
}
int engine_bass_select_preset(int v, int bank, int preset, sound_t *sound)
{ return engine_bass_select_preset_at(v, bank, preset, sound, -1); }
int engine_bass_preset_gate(int v) { return (unsigned)v < NBASS && bass_gate_pat[v] < NPAT ? bass_gate_pat[v] : -1; }
static void bass_preset_boundary_voice(int v)
{
    {
        bass_request_t request;
        if (!bass_request_snapshot(v, &request)) return;
        uint32_t token = request.token;
        if (!(token & 0x80000000u)) { bass_applied[v] = token; return; }
        if (engine_bass_preset_pending(v) != 1) return;
        /* A pattern preset waits until its pattern plays (the bar switch). */
        if (bass_gate_pat[v] < NPAT && seq.ppat[TRK_BASS0 + v] != bass_gate_pat[v]) return;
        int bank = (int)((token >> BASS_REQ_PRESET_BITS) & 3u), preset = (int)(token & BASS_REQ_PRESET_MASK);
        uint8_t next[32];
        if (!engine_bass_bank_available(v, bank) || !original_sound_init(next, bank, preset)) return;
        unsigned old_bank=original_bass[v].kind;
        live_key_context_retire(v, 1);
        if (original_runtime_retire(&original_bass[v]) != ORIGINAL_RUNTIME_OK) {
            bass_applied[v] = token;
            return;
        }
        const s1_dry_part *prepared = NULL;
#if X0X_S1C
        if (bank == ORIGINAL_SOUND_SYNTHONE) prepared = &bass_prepared_s1[v];
#endif
        int rc = original_runtime_init_prepared(&original_bass[v], next, seq_tempo(&seq),
            &original_tuning, &original_fx_owner[v], prepared);
        if (rc != ORIGINAL_RUNTIME_OK) {
            /* A failed adoption remains visible and needs a fresh explicit
             * request; do not rerun expensive initialization every block. */
            bass_applied[v] = token;
            return;
        }
        motion_bank_change(&mot,T_303,v,old_bank,original_bass[v].kind);
#if X0X_BASS_NOTE_SOUND
        note_lock_applied[v]=0;
#endif
        original_switch_gain[v] = 512u; original_quiet_samples[v] = 0;
        sound_t *sound = (sound_t *)mot_base_snd;
        __builtin_memcpy(sound->v[T_303][v], next, sizeof next);
        bass_tag_set(sound, v, bank, preset, 0);
#if X0X_SYNTHONE_PATCH
        s1_patch_replaced(v);
#endif
        arp_adopt(v, sound, 1);
        bass_named_preset[v] = (int16_t)preset;
        /* A committed bank/preset replacement, never merely a pending request.
         * parameter -1 identifies the bank; parameter -2 the factory index. */
        PARAM_TRACE(PARAM_PRESET, T_303, v, -1, bank);
        PARAM_TRACE(PARAM_PRESET, T_303, v, -2, preset);
        original_seq_note[v] = -1;
        (void)original_runtime_prepare(&original_bass[v], seq_tempo(&seq));
        __asm__ volatile("" ::: "memory");
        bass_applied[v] = token;
    }
}
static void bass_preset_boundary(void)
{
    if (bass_edit_depth) return;
    for (int v = 0; v < NBASS; ++v) bass_preset_boundary_voice(v);
}

