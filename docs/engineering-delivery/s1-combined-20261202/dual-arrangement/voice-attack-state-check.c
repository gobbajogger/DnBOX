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
int main(int argc, char **argv)
{
    assert(argc == 3);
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
    for (unsigned k=0;k<906;k++) {
        assert(s1_part_program(&owner,k));
        double power=0;
        for (unsigned b=0;b<42;b++) {
            float l[256],r[256];
            unsigned n=b%5==1?193:b%5==2?31:256;
            if (b==6) for (unsigned i=0;i<6;i++) s1c_start(&owner.e,48+i*3,96+i);
            if (b>=12 && b<=26) {
                assert(s1c_front_set(&owner.e,I1,(float)(b-12)/14.0f));
                assert(s1c_front_set(&owner.e,I2,(float)(26-b)/14.0f));
            }
            if (b==36) assert(s1c_front_set(&owner.e,AS,0.125f));
            if (b==52) assert(s1c_front_set(&owner.e,FS,0.625f));
            if (b==60) assert(s1c_front_set(&owner.e,AS,0.75f));
            if (b==37) assert(s1c_front_set(&owner.e,LDET,2.0f));
            if (b==44) assert(s1c_front_set(&owner.e,LRES,3.0f));
            if (b==48) assert(s1c_front_set(&owner.e,LNOISE,1.0f));
            if (b==52) assert(s1c_front_set(&owner.e,LPITCH,3.0f));
            if (b==61) assert(s1c_front_set(&owner.e,LDET,0.0f));
            if (b==65) assert(s1c_front_set(&owner.e,LPITCH,0.0f));
            if (b==71) assert(s1c_front_set(&owner.e,FTYPE,1.0f));
            if (b==73) assert(s1c_front_set(&owner.e,KTRK,0.375f));
            if (b==28) assert(s1c_front_set(&owner.e,SEMI1,-13.0f));
            if (b==42) assert(s1c_front_set(&owner.e,SEMI2,7.0f));
            if (b==66) assert(s1c_front_set(&owner.e,SEMI1,0.0f));
            if (b==32) for (unsigned i=0;i<6;i++) s1c_stop(&owner.e,48+i*3);
            int was_attack[S1C_VOICES];
            for (unsigned j=0;j<S1C_VOICES;++j)
                was_attack[j] = owner.e.v[j].ea.mode == E_ATK || owner.e.v[j].ef.mode == E_ATK;
            s1_part_render(&owner,l,r,n);
            for (unsigned j=0;j<S1C_VOICES;++j) {
                const s1c_voice *vv = &owner.e.v[j];
                if ((vv->fold_stage & 0x7fu) == 3 && (vv->ea.mode == E_ATK || vv->ef.mode == E_ATK))
                    ++attack_admits;
                if (b < 32 && was_attack[j] && vv->ea.mode == E_DEC && vv->ef.mode == E_DEC)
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
        }
        assert(power >= 0.0);
    }
    fprintf(stderr,"generic poly blocks %u; prepared poly blocks %u; silent frames %u\n",generic_live,prepared_live,dnbox_s1_silent_frames);
    fprintf(stderr,"attack voice-span admissions %u; completed attack edges %u\n",attack_admits,saw_attack_edge);
    assert(generic_live>0 && saw_attack_edge>0);
    return fclose(out)!=0;
}
