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
static int edge_arc(uint32_t phase,uint32_t radius,uint32_t center,uint32_t len)
{
    const uint32_t u=phase+radius-center;
    return u>2u*radius && len<=UINT32_MAX-u;
}
static int edge_tile(uint32_t phase,uint32_t step,int k,float f,unsigned n)
{
    if ((unsigned)k>2u || step>(1u<<28) || n<1 || n>7) return 0;
    const uint32_t radius=step+1024u, len=(n-1u)*step;
    if (k==0) return edge_arc(phase<<1,radius<<1,0,len<<1);
    if (!edge_arc(phase,radius,0,len)) return 0;
    if (k==1 && !edge_arc(phase,radius,0x80000000u,len)) return 0;
    return (k==1 && !(f>0.0f)) || edge_arc(phase,radius,0x20000000u,len);
}
static void check_tile_edges(void)
{
    uint32_t r=0x91de3ac9u; unsigned eligible=0, frames=0, refused=0;
    static const uint32_t centers[]={0u,0x20000000u,0x80000000u,UINT32_MAX};
    for (unsigned i=0;i<1000000u;++i) {
        r=noise_next(r); const int k=(int)(r%3u);
        r=noise_next(r); const unsigned n=1u+(r%7u);
        r=noise_next(r); const float dt = i%19u==0 ? 0.0f : i%37u==0 ? 0.0625f :
            (float)(r&0x7ffffffu)*0x1p-32f;
        const uint32_t step=ph_inc_bounded(dt);
        r=noise_next(r); const float f=i%11==0 ? 0.0f : i%17==0 ? -0.0f :
            i%23==0 ? 1.0f : i%257==0 ? (s1c_fb){.u=0x7fc00000u}.f : (float)(r&1023u)/1024.0f;
        const uint32_t rad=step+1024u;
        r=noise_next(r);
        uint32_t phase=r;
        if (i&1u) {
            phase=centers[(i>>2)&3u] + ((i&2u)?rad:0u-rad) +
                  ((i&16u)?0u-(n-1u)*step:0u) + (i%7u)-3u;
        }
        uint32_t a=phase,b=phase;
        if (!edge_tile(phase,step,k,f,n)) { refused++; continue; }
        eligible++;
        for (unsigned j=0;j<n;j++) {
            const float ref=morph_decoded(&a,dt,k,f,1,step);
            const float plain=shape_morph_plain(k,f,(float)b*0x1p-32f);
            b+=step;
            assert(a==b && !memcmp(&ref,&plain,sizeof ref));
            frames++;
        }
    }
    assert(!edge_tile(0,1u<<29,0,0.5f,7));
    assert(eligible>1000 && refused>1000);
    fprintf(stderr,"exact morph certificates: %u admitted tiles, %u frames, %u fallbacks\n",eligible,frames,refused);
}
int main(int argc, char **argv)
{
    assert(argc == 3);
    check_tile_edges();
    (void)argv;
    return 0;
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
    unsigned sparse_attacks=0, pitch657=0;
#if DNBOX_TEST_S1_DIRECTED_LIVE_EDITS
    static const unsigned directed_programs[] = {606,517,866,459,384,293,825,876,898,655,656,456};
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
        assert(edit_mask == 0x1fffu);
#endif
    }
    fprintf(stderr,"generic poly blocks %u; prepared poly blocks %u; silent frames %u\n",generic_live,prepared_live,dnbox_s1_silent_frames);
    fprintf(stderr,"attack voice-span admissions %u; completed attack edges %u\n",attack_admits,saw_attack_edge);
    fprintf(stderr,"sparse attack admissions %u\n",sparse_attacks);
#if DNBOX_DIAG_S1_SUBPITCH_CACHE
    fprintf(stderr, "#657 partial-pitch admitted spans: %u\n", pitch657);
    assert(pitch657 > 0);
#endif
    assert(generic_live>0 && saw_attack_edge>0 && sparse_attacks==0);
#if TEST_EDGEFREE
    fprintf(stderr,"full render: %u edge-free morphs\n",s1c_edgefree_ticks);
    assert(s1c_edgefree_ticks>0);
#endif
    return fclose(out)!=0;
}
