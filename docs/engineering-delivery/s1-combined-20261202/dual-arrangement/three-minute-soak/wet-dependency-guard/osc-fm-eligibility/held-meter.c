/* Compare exact rendered PCM across the same production-engine inputs. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
#if TEST_NEUTRAL_COMP
static unsigned s1c_proj_main_hits, s1c_proj_room_out_hits;
#endif
#include <assert.h>
#include "dsp/s1c/s1c.c"
#include "dsp/s1c/s1c_front.h"
#include "app/s1c_part.h"
#include <assert.h>

extern unsigned dnbox_s1_silent_frames;
int plat_cpu2_run(void (*fn)(uint32_t), uint32_t arg) {(void)fn;(void)arg;return 0;}
int plat_cpu2_wait(void) {return 0;}
int plat_cpu2_busy(void) {return 0;}
void plat_cpu2_sync(void) {}
uint32_t plat_ticks24(void) {return 0;}
static s1_dry_part owner;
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
#ifdef WET_ROUTE_ASSERT
static void check_wet_route(void)
{
    static s1c fixture;
    memset(&fixture,0,sizeof fixture);
    assert(wet_dependency_flags(&fixture,0.5f,0.5f)==3u);
    for (unsigned slot=0;slot<sizeof s1c_smid;++slot) {
        const unsigned id=s1c_smid[slot];
        const unsigned want=id==PHMIX || id==PHRATE || id==PHW ? 2u :
                            id==RVMIX || id==RVON || id==RVHP || id==MVOL || id==WIDEN ? 1u : 3u;
        memset(&fixture,0,sizeof fixture);
        fixture.t[id]=0.5f;
        assert(wet_dependency_flags(&fixture,0.5f,0.5f)==want);
        /* Same target sign without a fixed current word must not pass a
         * bitwise stability test, even when both compare numerically zero. */
        fixture.t[id]=0.0f;
        fixture.c[slot]=-0.0f;
        assert(wet_dependency_flags(&fixture,0.5f,0.5f)==want);
    }
    memset(&fixture,0,sizeof fixture);
    fixture.t[PITCH_SCALE]=2.0f;
    fixture.t[PHW]=0.5f;
    fixture.t[RVHP]=0.5f;
    assert(wet_dependency_flags(&fixture,0.5f,0.5f)==0u);
}
#endif
int main(int argc, char **argv)
{
    assert(argc == 3);
#ifdef WET_ROUTE_ASSERT
    check_wet_route();
#endif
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
    unsigned generic_live=0, prepared_live=0, attack_admits=0, saw_attack_edge=0;
    unsigned sparse_attacks=0;
    static const unsigned selected[]={867,900,657,656,627,827};
    const unsigned programs=sizeof selected/sizeof *selected;
    const unsigned blocks=120, release_block=113;
    for (unsigned k=0;k<programs;k++) {
#if DNBOX_DIAG_S1_DENSE_ATTACK
        const unsigned held = k % 6u + 1u;
#else
        const unsigned held = 6;
#endif
        assert(s1_part_program(&owner,selected[k]-1));
        memset(&meter,0,sizeof meter);
        memset(last_fm,0,sizeof last_fm);
        double power=0;
        for (unsigned b=0;b<blocks;b++) {
            float l[512],r[512];
            unsigned n=256;
            if (b==12) {
                static const uint8_t notes[]={48,52,55,59,62,65};
                for (unsigned i=0;i<held;i++) s1c_start(&owner.e,notes[i],88);
            }
            if (b==release_block) for (unsigned i=0;i<held;i++) s1c_stop(&owner.e,(unsigned[]){48,52,55,59,62,65}[i]);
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
            if (b==21) {
                s1_part_render(&owner,l,l+1,n);
                memcpy(r,l+1,n*sizeof(float));
            } else {
                s1_part_render(&owner,l,r,n);
            }
#define SAVE(field) assert(fwrite(&owner.e.field,sizeof owner.e.field,1,out)==1)
            SAVE(hp_y); SAVE(hpk); SAVE(cmp); SAVE(ra); SAVE(r0); SAVE(r1); SAVE(rk);
            SAVE(wid.w);
            SAVE(rv.bn); SAVE(rv.ln); SAVE(rv.w); SAVE(rv.g);
            SAVE(rv.d); SAVE(rv.lp); SAVE(rv.ph); SAVE(rv.fb); SAVE(rv.fit);
            assert(owner.e.rv.off);
            assert(fwrite(owner.e.rv.off, sizeof *owner.e.rv.off, 5, out) == 5);
            SAVE(da); SAVE(d0); SAVE(d1); SAVE(dk); SAVE(ddec); SAVE(dmono); SAVE(dlp);
            SAVE(ph.ph); SAVE(ph.rec); SAVE(ph.out); SAVE(pan_ph); SAVE(wpos); SAVE(wlen); SAVE(crush);
            assert(!owner.e.wid.buf || owner.e.wid.buf == owner.wbuf);
            assert(fwrite(owner.wbuf, sizeof owner.wbuf, 1, out) == 1);
            for (unsigned j = 0; j < 4; ++j) {
                SAVE(dl[j].len); SAVE(dl[j].w); SAVE(dl[j].prev);
                SAVE(dl[j].ap); SAVE(dl[j].ai); SAVE(dl[j].bn);
#if S1C_EXT
                SAVE(dl[j].stg);
#else
                SAVE(dl[j].acc); SAVE(dl[j].last); SAVE(dl[j].frac);
#endif
            }
#if S1C_LIVE_DELAY
            SAVE(dly_dirty); SAVE(dly_wait);
#if DNBOX_DIAG_S1_SHARED_DELAY
            SAVE(dly_shared);
#endif
#endif
#undef SAVE
            assert(fwrite(arena,sizeof arena,1,out)==1);
            assert(fwrite(spare,sizeof spare,1,out)==1);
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
            for(unsigned vi=0;vi<S1C_VOICES;vi++) {
                state[vi].amp_drive=state[vi].filter_drive=0.0f;
                state[vi].fold_stage&=0x80u;
            }
            assert(fwrite(state,sizeof state,1,out)==1);
            assert(fwrite(&owner.e.rnd,sizeof owner.e.rnd,1,out)==1);
            assert(fwrite(owner.e.lfo,sizeof owner.e.lfo,1,out)==1);
        }

        fprintf(stderr,"osc-meter %u ",selected[k]);
        const uint64_t fields[]={meter.voices,meter.same,meter.equal_phase,meter.muted[0],meter.muted[1],
            meter.edge[0],meter.edge[1],meter.both_edge,meter.fm,meter.fm_mod,meter.fm_same_phase,
            meter.fm_same_index,meter.fm_same_sub,meter.fm_repeat_step_input,meter.fm_repeat_pitch_control};
        for (unsigned j=0;j<sizeof fields/sizeof *fields;++j) fprintf(stderr,"%llu ",(unsigned long long)fields[j]);
        for (unsigned j=0;j<2;++j) for (unsigned bl=0;bl<2;++bl) for (unsigned z=0;z<3;++z)
            fprintf(stderr,"%llu ",(unsigned long long)meter.wave[j][bl][z]);
        fputc('\n',stderr);
        assert(power >= 0.0);
#if DNBOX_DIAG_S1_EXACT_CRUSH_CLOCK
        fprintf(stderr, "crush-cache %u %u %llu %llu\n",
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
                directed_programs[k]+1,
#else
                k+1,
#endif
                (unsigned)initial_filter, (unsigned long long)(dnbox_crush_skips-crush0),
                (unsigned long long)(dnbox_crush_unrelated_log_saves-log0));
#endif
#if DNBOX_DIAG_S1_EXACT_LP_COEFF
        fprintf(stderr,"lp-cache %u %llu %llu\n",
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
                directed_programs[k]+1,
#else
                k+1,
#endif
                (unsigned long long)(dnbox_lp_cache_hit-hit0),
                (unsigned long long)(dnbox_lp_cache_miss-miss0));
#endif
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
        assert(edit_mask == 0x7ffu);
#endif
    }
#if DNBOX_DIAG_S1_EXACT_CRUSH_CLOCK
    fprintf(stderr, "repeated crush clocks skipped %llu\n", (unsigned long long)dnbox_crush_skips);
    assert(dnbox_crush_unrelated_log_saves > 0);
#endif
    fprintf(stderr,"generic poly blocks %u; prepared poly blocks %u; silent frames %u\n",generic_live,prepared_live,dnbox_s1_silent_frames);
    fprintf(stderr,"attack voice-span admissions %u; completed attack edges %u\n",attack_admits,saw_attack_edge);
    fprintf(stderr,"sparse attack admissions %u\n",sparse_attacks);
    assert(generic_live>0 && saw_attack_edge>0 && sparse_attacks==0);
#if TEST_EDGEFREE
    fprintf(stderr,"full render: %u edge-free morphs\n",s1c_edgefree_ticks);
    assert(s1c_edgefree_ticks>0);
#endif
    #if DNBOX_DIAG_S1_ROOM_LFO_TILE && DNBOX_TEST_S1_ROOM_TILE_LOAD
    fprintf(stderr,"%u frames used the exact Room LFO tile\n",room_tile_test_samples);
    assert(room_tile_test_samples > 1000);
#endif
#if TEST_NEUTRAL_COMP
    fprintf(stderr,"main projected %u, Room-out projected %u\n",
           s1c_proj_main_hits,s1c_proj_room_out_hits);
    assert(s1c_proj_main_hits > 100u && s1c_proj_room_out_hits > 100u);
#endif
    return fclose(out)!=0;
}
