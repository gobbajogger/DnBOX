/* SPDX-License-Identifier: GPL-3.0-only */
#define SMC_UI_MAIN inherited_smc_fixture
#include "smc_ui_test.c"
static uint8_t preview_data[2][4096];
static void audio_tick(void){int32_t out[512];engine_render(out,256);}
int main(void){
 setup(V_PART,PART_BRK);int nb=engine_brk_nslots();
 for(int k=0;k<2;k++){memset(preview_data[k],k?0x45:0x10,sizeof preview_data[k]);slot_is_img[k]=0;slot_nz[k]=1;slot_data[k][0]=preview_data[k];slot_n[k][0]=8192;slot_rate[k][0]=22050;}
 engine_brk_loops();CHECK(engine_brk_nslots()==nb+2);
 brkpart_t *bp=&seq.pat[seq.ppat[PART_BRK]].brk;bp->slot_a=nb;bp->slot_b=nb;
 engine_brk_loops();for(int i=0;i<16;i++)audio_tick();brkpart_t before=*bp;
 CHECK(engine_brk_preview(bp->slot_a+1));audio_tick();
 CHECK(!memcmp(bp,&before,sizeof before));CHECK(engine_brk_count(0)==1);CHECK(engine_brk_held()!=0);
 engine_brk_preview_end();audio_tick();engine_brk_flush();CHECK(!memcmp(bp,&before,sizeof before));CHECK(!engine_brk_preview_active());CHECK(!engine_brk_held());
 CHECK(engine_brk_preview(bp->slot_a+1));engine_brk_preview_end();pref_set(PR(R_BRKSLOT,0,0,0),nb+1);audio_tick();engine_brk_flush();CHECK(bp->slot_a==nb+1);CHECK(!engine_brk_held());CHECK(!engine_brk_preview_active());
 engine_brk_live(33,1);CHECK(!engine_brk_preview(nb));audio_tick();engine_brk_live(33,0);audio_tick();
 bp->slice_mode=0;engine_brk_loops();audio_tick();CHECK(engine_brk_count(0)>1);
 seq.ch[PART_BRK]=4;CHECK(engine_brk_preview(bp->slot_a-1));audio_tick();
 host_midi_put(0x29u | (0x94u<<8) | (13u<<16) | (100u<<24));audio_tick();
 CHECK(!engine_brk_preview_active());CHECK(bp->slot_a==nb+1);
 CHECK(engine_brk_count(0)>1); /* performance MIDI must use original slicing, not audition count1 */
 engine_brk_preview_end();host_midi_put(0x28u | (0x84u<<8) | (13u<<16));audio_tick();engine_brk_flush();CHECK(!engine_brk_held());
 CHECK(engine_brk_preview(nb));audio_tick();engine_brk_live(32,1);audio_tick();
 CHECK(engine_brk_count(0)>1);engine_brk_preview_end();audio_tick();CHECK(engine_brk_held()&1u);
 engine_brk_live(32,0);audio_tick();CHECK(!engine_brk_held());
 CHECK(engine_brk_preview(bp->slot_a-1));audio_tick();
 unsigned next=(seq.ppat[PART_BRK]+1)%NPAT;seq.pat[next].brk=*bp;seq.pat[next].brk.slot_a=nb;seq.ppat[PART_BRK]=next;
 engine_brk_loops();audio_tick();CHECK(!engine_brk_preview_active());CHECK(engine_brk_count(0)>1);
 /* Retirement may renumber slots. Stop the audition if its original storage
  * identity has vanished, even before range invalidation. */
 for(int i=0;i<16;i++)audio_tick();bp=&seq.pat[seq.ppat[PART_BRK]].brk;
 bp->slot_a=nb;engine_brk_loops();for(int i=0;i<16;i++)audio_tick();
 CHECK(engine_brk_preview(bp->slot_a+1));audio_tick();
 slot_nz[1]=0;engine_brk_loops();engine_brk_drop_range(preview_data[1],sizeof preview_data[1]);audio_tick();
 CHECK(!engine_brk_preview_active());CHECK(bp->slot_a==nb);
 engine_brk_flush();CHECK(!engine_brk_held());CHECK(engine_brk_count(0)>1);
 /* Adding an earlier empty storage slot renumbers an audition: cancel it,
  * even though there was no retirement/drop callback. */
 slot_nz[0]=0;slot_nz[1]=1;bp->slot_a=nb;engine_brk_loops();for(int i=0;i<16;i++)audio_tick();
 CHECK(engine_brk_nslots()==nb+1);CHECK(engine_brk_preview(nb));audio_tick();
 slot_nz[0]=1;engine_brk_loops();audio_tick();CHECK(engine_brk_nslots()==nb+2);
 CHECK(!engine_brk_preview_active());CHECK(bp->slot_a==nb);
 engine_brk_flush();CHECK(!engine_brk_held());CHECK(engine_brk_count(0)>1);
 /* An addition after the candidate leaves its physical identity unchanged. */
 slot_nz[1]=0;engine_brk_loops();for(int i=0;i<16;i++)audio_tick();
 CHECK(engine_brk_preview(nb));audio_tick();
 slot_nz[1]=1;engine_brk_loops();audio_tick();CHECK(engine_brk_preview_active());
 engine_brk_preview_end();audio_tick();engine_brk_flush();CHECK(bp->slot_a==nb);CHECK(!engine_brk_held());
 puts("BREAK explicit engine audition: queued cancellation, MIDI takeover and storage identity PASS");return 0;
}
