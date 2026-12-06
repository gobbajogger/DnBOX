/* Compare exact rendered PCM across the same production-engine inputs. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "dsp/s1c/s1c_config.h"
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
#if TEST_PLAIN_02
static void check_paired_02(void)
{
    s1c s={0};
    uint32_t p=0xe3aa12b1;
    for (unsigned i=0;i<200000;++i) {
        s1c_voice a={0},b;
        s.prepared_voice.osc_frac[0]=(float)((p>>10)&1023u)*(1.0f/1023.0f);
        p=p*1664525u+1013904223u;
        s.prepared_voice.osc_frac[1]=(float)((p>>10)&1023u)*(1.0f/1023.0f);
        a.ph[0]=i<80 ? 0x80000000u+(i-40u) : p;
        p=p*1664525u+1013904223u;
        a.ph[1]=i<80 ? 0x20000000u+(i-40u) : p;
        a.osc_step[0]=p>>1; a.osc_step[1]=p>>2;
        a.vamp=0.93f; a.kbal=(float)(p&255u)*(1.0f/255.0f);
        b=a;
        const float u=morph_decoded(&a.ph[0],0.0f,0,s.prepared_voice.osc_frac[0],0,a.osc_step[0])*a.vamp*0.84f;
        const float v=morph_decoded(&a.ph[1],0.0f,2,s.prepared_voice.osc_frac[1],0,a.osc_step[1])*a.vamp*0.63f;
        const float ref=fm_mac_add((1.0f-a.kbal)*u,a.kbal,v);
        const float got=osc_pair_plain_02(&s,&b,0.84f,0.63f);
        assert(!memcmp(&ref,&got,sizeof ref) && !memcmp(&a,&b,sizeof a));
    }
}
#endif
int main(int argc, char **argv)
{
    assert(argc == 3);
#if TEST_PLAIN_02
    check_paired_02();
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
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
    static const unsigned directed_programs[] = {606,517,866,459,384,293,825,876,898,655,456};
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
            s1_part_render(&owner,l,r,n);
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
#if DNBOX_DIAG_S1_BP_CUTOFF_CACHE
                if (!owner.e.prepared_voice.active && (int)owner.e.t[FTYPE] == 1)
                    state[j].folded_pole = 0.0f;
#endif
                state[j].amp_drive = state[j].filter_drive = 0.0f;
            }
            assert(fwrite(state,sizeof state,1,out)==1);
            assert(fwrite(&owner.e.rnd,sizeof owner.e.rnd,1,out)==1);
            assert(fwrite(owner.e.lfo,sizeof owner.e.lfo,1,out)==1);
        }
        assert(power >= 0.0);
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
        assert(edit_mask == 0x7ffu);
#endif
    }
    fprintf(stderr,"generic poly blocks %u; prepared poly blocks %u; silent frames %u\n",generic_live,prepared_live,dnbox_s1_silent_frames);
    fprintf(stderr,"attack voice-span admissions %u; completed attack edges %u\n",attack_admits,saw_attack_edge);
    fprintf(stderr,"sparse attack admissions %u\n",sparse_attacks);
    assert(generic_live>0 && saw_attack_edge>0 && sparse_attacks==0);
#if TEST_PLAIN_02
    fprintf(stderr,"200,000 paired phase/morph probes; %u specialized voice ticks\n",s1c_plain_02_ticks);
    assert(s1c_plain_02_ticks>0);
#endif
    return fclose(out)!=0;
}
