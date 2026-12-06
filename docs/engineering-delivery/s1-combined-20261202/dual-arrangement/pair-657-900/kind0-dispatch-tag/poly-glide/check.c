/* Compare exact rendered PCM across the same production-engine inputs. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
#include "dsp/s1c/s1c.c"
#if !DNBOX_DIAG_S1_GLIDE_FIXED
static unsigned s1c_glide_fixed_frames;
#endif
#include "dsp/s1c/s1c_front.h"
#include "app/s1c_part.h"
#include <assert.h>
#include <stddef.h>

extern unsigned dnbox_s1_silent_frames;
int plat_cpu2_run(void (*fn)(uint32_t), uint32_t arg) {(void)fn;(void)arg;return 0;}
int plat_cpu2_wait(void) {return 0;}
int plat_cpu2_busy(void) {return 0;}
void plat_cpu2_sync(void) {}
uint32_t plat_ticks24(void) {return 0;}
static s1_dry_part owner;
static unsigned kind0_tag_seen;
static _Alignas(8) uint8_t arena[S1C_ARENA_BYTES];
static uint16_t spare[S1C_DLY_WORDS];

#if defined(DNBOX_TEST_PLAIN_MORPH)
static int verify_plain_morph(void)
{
    uint32_t word = 0x8bef235u;
    unsigned count = 0;
    for (int kind = 0; kind < 3; ++kind)
        for (unsigned fidx = 0; fidx <= 32; ++fidx)
            for (unsigned i = 0; i < 18000; ++i) {
                word = word * 1664525u + 1013904223u;
                const uint32_t p = i < 64 ? (i & 7u) + ((i >> 3) << 29) - 4u : word;
                const float f = fidx == 32 ? -0.5f : fidx * (1.0f / 31.0f);
                const float t = (float)p * (1.0f / Q32);
                float y = shape(kind, t, 0.0f, 0, 0.0f);
                if (f > 0.0f) y += f * (shape(kind + 1, t, 0.0f, 0, 0.0f) - y);
                const float actual = shape_morph_plain(kind, f, t);
                assert(memcmp(&actual, &y, sizeof y) == 0);
                ++count;
            }
    fprintf(stderr, "plain morph exact samples %u\n", count);
    return 0;
}
#endif
#if TEST_EDGEFREE
static float oracle(int k, float f, float t, float dt)
{
    if (k==0 && !(f>0.0f)) return t<0.5f ? 4.0f*t-1.0f : 3.0f-4.0f*t;
    const float b=blep(t,dt);
    const float y=shape(k,t,dt,1,b);
    return f>0.0f ? y+f*(shape(k+1,t,dt,1,b)-y) : y;
}
static void check_edges(void)
{
    uint32_t p=0xe3aa12b1, hits=0, fall=0;
    for (unsigned i=0;i<500000;++i) {
        p=p*1664525u+1013904223u;
        uint32_t phase=(i%7==0)?((i%5==0?0u:i%5==1?0x80000000u:0x20000000u)+(p&63u)-32u):p;
        const float t=(float)phase*0x1p-32f, dt=(float)((p>>5)&0xffffffu)*0x1p-25f;
        const float f=i%13==0?1.0f:i%17==0?0.0f:(float)(p&1023u)*(1.0f/1023.0f);
        const int k=i%3;
        const float ref=oracle(k,f,t,dt);
        const float got=shape_morph(k,f,t,dt);
        assert(!memcmp(&ref,&got,sizeof ref));
        if (morph_edge_free(k,f,t,dt)) ++hits; else ++fall;
    }
    fprintf(stderr,"500,000 edge probes; %u bypass, %u full polyBLEP\n",hits,fall);
    assert(hits>0 && fall>0);
}
#endif
/* Proof only: compare scalar sample-major with exact voice-major tile
 * arithmetic on copies of initialized live patch states. No DSP is elided. */
static unsigned generic_tiles, generic_frames, tile_per_patch[907];
enum { test_prefix_end=offsetof(s1c,prepared_voice)+sizeof(((s1c*)0)->prepared_voice) };
static unsigned char warm_fixture[907][test_prefix_end];
static unsigned warm_ready[907];
#if DNBOX_DIAG_S1_GENERIC_NOKR_TILE
#define GENERIC_PROBE(s,v) voice_run_generic(s,v,0)
#else
#ifndef PHASE_GROUP_NULL
#define PHASE_GROUP_NULL
#endif
#define GENERIC_PROBE(s,v) voice_run_generic(s,v,0,0.0f PHASE_GROUP_NULL)
#endif

static void generic_tile_probe(const s1c *src, unsigned program)
{
    static s1c ref, tile;
    unsigned count=7, active=0;
    if (src->prepared_voice.active || (src->prepared_voice.mode_flags & 1u))
        return;
    for (unsigned j=0;j<S1C_VOICES;j++) {
        const s1c_voice *v=&src->v[j];
        if (!v->stage) continue;
        if (v->root<0 || v->stage!=1 || v->gate!=1.0f ||
            (v->fold_stage & 0x7fu)!=3u || v->kc<1 || v->kc>8)
            return;
        active++;
        const unsigned left=(unsigned)v->kc-1u;
        if (left<count) count=left;
    }
    if (active<3 || count<4) return;
    const s1c *s=src;
    const float ca=1.0f-src->port_c2, cb=src->port_c2;
    for (unsigned j=0;j<sizeof s1c_smid;j++)
        if (!stable_float_equal(src->c[j],fm_mac_add(ca*src->t[s1c_smid[j]],cb,src->c[j]))) return;
    const float l1_step=P(L1R)/s->sr, l2_step=P(L2R)/s->sr;
    const int noisy=P(NOISEV)!=0.0f;
    memcpy(&ref,src,sizeof ref);
    memcpy(&tile,src,sizeof tile);
    s1u_lfo lfo[7][2];
    float y[7]={0}, z[7]={0};
    for(unsigned f=0; f<count; f++) {
        split_lfo_tick(&ref,ref.lfo,l1_step,l2_step);
        copy_lfo_pair(lfo[f],ref.lfo);
        for(unsigned j=0;j<S1C_VOICES;j++)
            if (ref.v[j].stage) y[f]+=GENERIC_PROBE(&ref,&ref.v[j]);
    }
    /* Compose the exact modular LCG stride of all active draws. */
    s1c_noise_jump stride=split_noise_jump(&tile,0,S1C_VOICES);
    uint32_t prior=tile.rnd, last=prior;
    for(unsigned j=0;j<S1C_VOICES;j++) {
        if (!tile.v[j].stage) continue;
        uint32_t frame_seed=prior;
        for(unsigned f=0;f<count;f++) {
            tile.rnd=frame_seed;
            copy_lfo_pair(tile.lfo,lfo[f]);
            z[f]+=GENERIC_PROBE(&tile,&tile.v[j]);
            if (noisy) frame_seed=noise_skip(frame_seed,stride);
        }
        last=tile.rnd;
        if (noisy) prior=noise_next(prior);
    }
    tile.rnd=last;
    assert(!memcmp(y,z,count*sizeof(float)));
    assert(!memcmp(&ref,&tile,sizeof tile));
    generic_tiles++;
    generic_frames+=count;
    tile_per_patch[program+1]++;
}

static void native_tile_fixtures(const char *path)
{
    FILE *fp=fopen(path,"rb");
    assert(fp);
    s1c x=owner.e;
    unsigned program, records=0;
    enum {end=offsetof(s1c,prepared_voice)+sizeof(x.prepared_voice)};
    _Static_assert(end==2024,"pure data prefix must match the pinned target");
    _Static_assert(sizeof(s1c_voice)==184,"native voice ABI mismatch");
    while (fread(&program,sizeof program,1,fp)==1) {
        assert(program==657 || program==867 || program==900);
        assert(fread(&x,1,end,fp)==end);
        if (!warm_ready[program]) memcpy(warm_fixture[program],&x,end);
        warm_ready[program]=1;
        const s1c *s=&x;
        const float l1_step=P(L1R)/x.sr, l2_step=P(L2R)/x.sr;
        unsigned previous=tile_per_patch[program];
        for (unsigned ph=0;ph<8;ph++) {
            generic_tile_probe(&x,program-1);
            split_lfo_tick(&x,x.lfo,l1_step,l2_step);
            for(unsigned j=0;j<S1C_VOICES;j++)
                if(x.v[j].stage) (void)GENERIC_PROBE(&x,&x.v[j]);
        }
        assert(tile_per_patch[program]>previous);
        records++;
    }
    assert(feof(fp) && !ferror(fp));
    fclose(fp);
    assert(records>=3);
    assert(tile_per_patch[657] && tile_per_patch[867] && tile_per_patch[900]);
}

/* A held edit must not make a prior BP scratch key act as a ladder pole. */
static void held_bp_to_prepared_lp(void)
{
    assert(warm_ready[900]);
    s1c x=owner.e;
    memcpy(&x,warm_fixture[900],test_prefix_end);
    x.port_c2=0.0f; x.mono_prev=0; x.sr=44100.0f;
    x.t[MONO]=x.t[BLE]=x.t[SUBSQ]=0.0f;
    x.t[LPITCH]=1.0f; x.t[LFM]=x.t[LCUT]=3.0f;
    x.t[LDET]=x.t[LMIX]=x.t[LRES]=x.t[LFENV]=x.t[LNOISE]=x.t[LDEC]=0.0f;
    x.t[KTRK]=0.0f; x.t[FMV]=x.t[NOISEV]=0.25f;
    x.t[I1]=x.t[I2]=0.875f; x.t[FMIX]=1.0f; x.t[BAL]=0.5f;
    x.t[FTYPE]=1.0f;
    for (unsigned j=0;j<sizeof s1c_smid;j++) x.c[j]=x.t[s1c_smid[j]];
    x.prepared_voice.active=0; x.prepared_voice.mode_flags=0x40000000u;
    for(unsigned j=0;j<S1C_VOICES;j++) {
        s1c_voice *v=&x.v[j];
        v->stage=1;v->root=48+j;v->ea.prev=v->ef.prev=v->gate=1.0f;
        v->ea.mode=v->ef.mode=E_DEC;v->ea.y=v->ef.y=0.75f;
        v->ea.a=v->ef.a=0.9999f;
        voice_update_controls(&x,v,0,0,1);
        v->kc=4;
    }
    /* Reference is what the original generic BP path leaves in this word. */
    s1c ref=x;
    for(unsigned j=0;j<S1C_VOICES;j++) ref.v[j].folded_pole=0.0f;
    x.t[FTYPE]=ref.t[FTYPE]=0.0f;
    if (s1c_smap[FTYPE]>=0) x.c[s1c_smap[FTYPE]]=ref.c[s1c_smap[FTYPE]]=0.0f;
    assert(prepare_voice(&x,1.0f,0.0f,1) && x.prepared_voice.active==2);
    assert(prepare_voice(&ref,1.0f,0.0f,1) && ref.prepared_voice.active==2);
    assert(x.v[0].fold_stage==1 && x.v[0].kc==4);
    float a=voice_run_kr(&x,&x.v[0]), b=voice_run_kr(&ref,&ref.v[0]);
    assert(!memcmp(&a,&b,sizeof a));
    x.v[0].folded_pole=ref.v[0].folded_pole; /* reuse-key is not audio state */
    assert(!memcmp(&x.v[0],&ref.v[0],sizeof x.v[0]));
    x.t[FTYPE]=1.0f;
    if (s1c_smap[FTYPE]>=0) x.c[s1c_smap[FTYPE]]=1.0f;
    x.t[CUT]=(s1c_fb){.u=0x7fc00000u}.f;
    if (s1c_smap[CUT]>=0) x.c[s1c_smap[CUT]]=x.t[CUT];
    x.prepared_voice.active=0; x.prepared_voice.mode_flags=0x40000000u;
    voice_update_controls(&x,&x.v[0],0,0,1);
    assert(x.v[0].folded_pole==0.0f);
    fprintf(stderr,"held BP->prepared LP no-KR transition exact\n");
}

#if TEST_PACK_FOCUS
static void test_packed_edge_cases(void)
{
    static const uint32_t phases[] = {0,1,1023,1024,0x1fffffff,0x20000000,0x3fffffff,0x40000000,
        0x7ffffffd,0x7fffffff,0x80000000,0x80000001,0xbfffffff,0xc0000000,0xfffffffe,UINT32_MAX};
    static const uint32_t steps[] = {0,1,1023,1024,0x00011100,0x0fffffff,0x10000000,0x10000001};
    static const uint32_t fractions[] = {0,0x80000000u,1,0xbf000000u,0x3f000000u,0x3f800000u,0x7fc00001u,0xffc00003u};
    unsigned count=0;
    for (int raw=-1;raw<=2;raw++) for (int bl=0;bl<2;bl++)
        for(unsigned i=0;i<sizeof fractions/sizeof fractions[0];i++)
            for(unsigned j=0;j<sizeof phases/sizeof phases[0];j++)
                for(unsigned k=0;k<sizeof steps/sizeof steps[0];k++) {
                    uint32_t a=phases[j],b=a,step=steps[k];
                    float f=(s1c_fb){.u=fractions[i]}.f, dt=(float)step*(1.0f/Q32);
                    int pack=raw<0?raw:raw==0?(bl && f>0.0f ? S1_KIND0_TAG : 0):(raw<<1)|bl;
                    float x=morph_decoded(&a,dt,raw,f,bl,step,0);
                    float y=morph_decoded(&b,dt,pack,f,bl,step,1);
                    assert(a==b && !memcmp(&x,&y,sizeof x));
                    ++count;
                }
    fprintf(stderr, "exact packed versus raw edge and fallback cases: %u\n",count);
}
#endif
int main(int argc, char **argv)
{
#if TEST_PACK_FOCUS
    test_packed_edge_cases();
#endif
    assert(argc == 3);
#if TEST_EDGEFREE
    check_edges();
#endif
#ifdef DNBOX_TEST_PLAIN_MORPH
    assert(!verify_plain_morph());
#endif
    FILE *p = fopen(argv[1], "rb"), *out = fopen(argv[2], "wb");
    static uint8_t pack[100000];
    assert(p && out);
    assert(s1_part_set_pack(pack, fread(pack, 1, sizeof pack, p)) == 906);
    fclose(p);
    s1_part_init(&owner);
    s1_part_bind_delay_spare(&owner, spare);
    s1_part_bind(&owner, arena);
    const char *tile_fixture=getenv("DNBOX_TILE_FIXTURE");
    if (tile_fixture) { native_tile_fixtures(tile_fixture); held_bp_to_prepared_lp(); }
    unsigned generic_live=0, prepared_live=0, attack_admits=0, saw_attack_edge=0;
    unsigned sparse_attacks=0, pitch657=0;
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
    static const unsigned directed_programs[] = {606,517,866,459,384,293,825,876,898,899,655,656,456};
    const unsigned programs = sizeof directed_programs / sizeof directed_programs[0];
    const unsigned blocks = 100, release_block = 85;
#else
    const unsigned programs = 906, blocks = 42, release_block = 32;
#endif
    for (unsigned k=0;k<programs;k++) {
#if DNBOX_DIAG_S1_DENSE_ATTACK
        const unsigned held = k % 6u + 1u;
#else
        const unsigned held = 6;
#endif
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
        assert(s1_part_program(&owner,directed_programs[k]));
        unsigned edit_mask = 0;
#else
        assert(s1_part_program(&owner,k));
#endif
        double power=0;
        for (unsigned b=0;b<blocks;b++) {
            float l[256],r[256];
            unsigned n=b%5==1?193:b%5==2?31:256;
            if (b==6) {
                /* Inject the same two smoothed values read on both native
                 * models from program 867; the short host test never reaches
                 * them naturally before its live morph changes. */
                if (owner.program == 866) {
                    owner.e.c[0] = 0.15334661304950714f;
                    owner.e.c[1] = 0.6717861294746399f;
                }
                if (owner.program == 656) owner.e.c[S1C_PITCH_CURRENT] = 0.9998103976249695f;
                for (unsigned i=0;i<held;i++) s1c_start(&owner.e,48+i*3,96+i);
            }
            if (b>=12 && b<=26) {
                assert(s1c_front_set(&owner.e,I1,(float)(b-12)/14.0f));
                assert(s1c_front_set(&owner.e,I2,(float)(26-b)/14.0f));
            }
            if (b==28) assert(s1c_front_set(&owner.e,SEMI1,-13.0f));
            if (b==36) assert(s1c_front_set(&owner.e,AS,0.125f));
            if (b==37) assert(s1c_front_set(&owner.e,LDET,2.0f));
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
#define LIVE_EDIT(when, param, value, bit) do { \
            if (b == (when)) { \
                unsigned sounding = 0; \
                for (unsigned q=0;q<S1C_VOICES;q++) sounding += owner.e.v[q].stage == 1; \
                assert(sounding && s1c_front_set(&owner.e, (param), (value))); \
                edit_mask |= 1u << (bit); \
            } \
        } while (0)
            LIVE_EDIT(42, SEMI2, 7.0f, 0);
            LIVE_EDIT(44, LRES, 3.0f, 1);
            LIVE_EDIT(48, LNOISE, 1.0f, 2);
            LIVE_EDIT(52, FS, 0.625f, 3);
            LIVE_EDIT(52, LPITCH, 3.0f, 4);
            LIVE_EDIT(60, AS, 0.75f, 5);
            LIVE_EDIT(61, LDET, 0.0f, 6);
            LIVE_EDIT(65, LPITCH, 0.0f, 7);
            LIVE_EDIT(66, SEMI1, 0.0f, 8);
            LIVE_EDIT(71, FTYPE, 1.0f, 9);
            LIVE_EDIT(73, KTRK, 0.375f, 10);
            LIVE_EDIT(75, DET2, 0.01f, 11);
            LIVE_EDIT(79, SUBOCT, 1.0f, 12);
            if (b==40 || b==47) assert(s1c_front_set(&owner.e,BLE,1.0f));
            if (b==43) assert(s1c_front_set(&owner.e,BLE,0.0f));
            if (b==46 || b==55) {
                assert(s1c_front_set(&owner.e,I1,b==46 ? 0.34f : 0.31f));
                assert(s1c_front_set(&owner.e,I2,b==46 ? 0.36f : 0.29f));
            }
            if (b==47) for (unsigned q=0;q<S1C_VOICES;++q) {
                owner.e.v[q].ph[0] = UINT32_MAX - 7u*q;
                owner.e.v[q].ph[1] = UINT32_MAX - 11u*q;
            }
#undef LIVE_EDIT
#endif
            if (b==release_block) for (unsigned i=0;i<held;i++) s1c_stop(&owner.e,48+i*3);
            int was_attack[S1C_VOICES];
            for (unsigned j=0;j<S1C_VOICES;++j)
                was_attack[j] = owner.e.v[j].ea.mode == E_ATK || owner.e.v[j].ef.mode == E_ATK;
#if DNBOX_TEST_S1_DELAY_EDITS
            if (b == 11) assert(s1c_front_set(&owner.e, DLON, 1.0f));
            if (b == 13) assert(s1c_front_set(&owner.e, DLT, 0.125f));
            if (b == 16) assert(s1c_front_set(&owner.e, DLT, 1.875f));
            if (b == 24) assert(s1c_front_set(&owner.e, DLT, 0.375f));
            if (b == 30) assert(s1c_front_set(&owner.e, DLFB, 0.92f));
            if (b == 36) assert(s1c_front_set(&owner.e, DLT, 0.75f));
#endif
            if (b==8 && warm_ready[owner.program+1])
                memcpy(&owner.e, warm_fixture[owner.program+1], test_prefix_end);
            s1_part_render(&owner,l,r,n);
            if (!owner.e.prepared_voice.active && owner.e.prepared_voice.mode_flags & 2u)
                kind0_tag_seen += (owner.e.prepared_voice.osc_kind[0]==7) + (owner.e.prepared_voice.osc_kind[1]==7);
            if (b>=7 && b<release_block) generic_tile_probe(&owner.e,owner.program);
#if DNBOX_DIAG_S1_SUBPITCH_CACHE
            if (owner.program == 656 && (owner.e.prepared_voice.mode_flags & 0x40000000u))
                ++pitch657;
#endif
            for (unsigned j=0;j<S1C_VOICES;++j) {
                const s1c_voice *vv = &owner.e.v[j];
                if ((vv->fold_stage & 0x7fu) == 3 && (vv->ea.mode == E_ATK || vv->ef.mode == E_ATK)) {
                    ++attack_admits;
                    if (held < 4) ++sparse_attacks;
                }
                if (b < release_block && was_attack[j] && vv->ea.mode == E_DEC && vv->ef.mode == E_DEC)
                    ++saw_attack_edge;
            }
            if (6<=b && b<85) {
                unsigned v=0;
                for (unsigned i=0;i<S1C_VOICES;i++) v+=owner.e.v[i].stage!=0;
                if(v>1) {
                    if(owner.e.prepared_voice.active) prepared_live++;
                    else generic_live++;
            }
            }
            for(unsigned i=0;i<n;i++)power+=(double)l[i]*l[i]+(double)r[i]*r[i];
            assert(fwrite(l,sizeof *l,n,out)==n && fwrite(r,sizeof *r,n,out)==n);
            /* Voice phases and live filter/envelope states must also match. */
            s1c_voice state[S1C_VOICES];
            memcpy(state,owner.e.v,sizeof state);
            for (unsigned j = 0; j < S1C_VOICES; ++j) {
                state[j].fold_stage = 0;
                /* Generic BP's formerly unused scalar becomes a key in
                 * the opt-in build. All real voice state still compares. */
                if (!owner.e.prepared_voice.active && (int)owner.e.t[FTYPE] == 1)
                    state[j].folded_pole = 0.0f;
#if DNBOX_DIAG_S1_BP_CUTOFF_CACHE
                if (!owner.e.prepared_voice.active && (int)owner.e.t[FTYPE] == 1)
                    state[j].folded_pole = 0.0f;
#endif
                state[j].amp_drive = state[j].filter_drive = 0.0f;
            }
            assert(fwrite(state,sizeof state,1,out)==1);
            assert(fwrite(&owner.e.rnd,sizeof owner.e.rnd,1,out)==1);
            assert(fwrite(owner.e.lfo,sizeof owner.e.lfo,1,out)==1);
            assert(fwrite(&owner.e.monos,sizeof owner.e.monos,1,out)==1);
            assert(fwrite(&owner.e.glide_h,sizeof owner.e.glide_h,1,out)==1);
            assert(fwrite(&owner.e.glide_c2,sizeof owner.e.glide_c2,1,out)==1);
            assert(fwrite(&owner.e.mono_prev,sizeof owner.e.mono_prev,1,out)==1);
        }
        assert(power >= 0.0);
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
        assert(edit_mask == 0x1fffu);
#endif
    }
    fprintf(stderr,"generic poly blocks %u; prepared poly blocks %u; silent frames %u\n",generic_live,prepared_live,dnbox_s1_silent_frames);
    fprintf(stderr,"attack voice-span admissions %u; completed attack edges %u\n",attack_admits,saw_attack_edge);
    fprintf(stderr,"sparse attack admissions %u\n",sparse_attacks);
#if DNBOX_DIAG_S1_PHASER_PAIR
    extern unsigned dnbox_phaser_pair_calls;
    assert(dnbox_phaser_pair_calls);
    fprintf(stderr,"paired phaser calls %u\n",dnbox_phaser_pair_calls);
#endif

#if DNBOX_DIAG_S1_SUBPITCH_CACHE
    fprintf(stderr, "#657 partial-pitch admitted spans: %u\n", pitch657);
    assert(pitch657 > 0);
#endif
    fprintf(stderr,"generic tile proof: %u tiles, %u frames, p657/p867/p900=%u/%u/%u\n",
            generic_tiles,generic_frames,tile_per_patch[657],tile_per_patch[867],tile_per_patch[900]);
#if DNBOX_DIAG_S1_GENERIC_NOKR_TILE
    fprintf(stderr,"production tile admissions: %u tiles, %u frames\n",s1c_generic_tiles,s1c_generic_tile_frames);
    assert(s1c_generic_tiles && s1c_generic_tile_frames);
#endif
#if DNBOX_DIAG_S1_BP_SAME_TICK
    fprintf(stderr,"exact same-tick BP coefficient hits: %u\n",s1c_test_bp_same_tick_hits);
    assert(s1c_test_bp_same_tick_hits > 0u);
#endif
    assert(generic_live>0 && saw_attack_edge>0 && sparse_attacks==0);
#if TEST_EDGEFREE
    fprintf(stderr,"full render: %u edge-free morphs\n",s1c_edgefree_ticks);
    assert(s1c_edgefree_ticks>0);
#endif
#if DNBOX_DIAG_S1_PHASE_TILE
    fprintf(stderr,"phase-tile admitted voice-samples: %u\n",s1_phase_tiled_frames);
#if !DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
    assert(s1_phase_tiled_frames>0);
#endif
#endif
#if DNBOX_DIAG_S1_K0_QUIET_EXACT
    fprintf(stderr,"kind0 direct morph admissions: %u\n",s1c_blep_kind0_ticks);
    assert(s1c_blep_kind0_ticks > 0);
#endif
#if TEST_KIND0_TAG
    fprintf(stderr, "decoded kind-0 tag admissions: %u\n",kind0_tag_seen);
    assert(kind0_tag_seen && "sharp band-limited kind-0 tag must be used");
#endif
#if TEST_GLIDE_FIXED
    fprintf(stderr, "exact poly glide admissions: %u frames\n", s1c_glide_fixed_frames);
    assert(s1c_glide_fixed_frames > 0 && "fixed poly glide route must be exercised");
#endif
    return fclose(out)!=0;
}
