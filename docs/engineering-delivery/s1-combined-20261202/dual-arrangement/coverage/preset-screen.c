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

int main(int argc, char **argv)
{
    assert(argc==3);
    FILE *p=fopen(argv[1],"rb"); assert(p);
    static uint8_t pack[100000]; assert(s1_part_set_pack(pack,fread(pack,1,sizeof pack,p))==906); fclose(p);
    int target=atoi(argv[2]);
    puts("program,engine_onset,engine_steady,filter,blep,I1target,I2target,I1live,I2live,FM,FMamt,LFM,noise,LRES,room,delay,ARP,name");
    for(unsigned k=0;k<906;++k){
        if(target && k+1!=(unsigned)target) continue;
        memset(&owner,0,sizeof owner);
        s1_part_init(&owner); s1_part_bind_delay_spare(&owner,spare); s1_part_bind(&owner,arena);
        assert(s1_part_program(&owner,k));
        s1c *s=&owner.e;
        float l[256],r[256];
        unsigned onset=0,steady=0;
        for(unsigned j=0;j<6;++j) s1c_start(s,48+j*3,96+j);
        for(unsigned j=0;j<(target?60:16);++j){
            s1_part_render(&owner,l,r,256);
            unsigned playing=0;
            for(unsigned n=0;n<6;++n)playing+=s->v[n].stage!=0;
            if(!j)onset=playing;
            steady=playing;
        }
        printf("%u,%u,%u,%g,%g,%.9g,%.9g,%.9g,%.9g,%g,%g,%g,%g,%g,%g,%g,%g,%s\n",
            k+1,onset,steady,s->t[FTYPE],s->t[BLE],s->t[I1],s->t[I2],P(I1),P(I2),
            s->t[FMV],s->t[FMA],s->t[LFM],s->t[NOISEV],s->t[LRES],
            s->t[RVON]*s->t[RVMIX],s->t[DLON]*s->t[DLMIX],s->t[ARPON],s1_part_program_name(k));
    }
    return 0;
}