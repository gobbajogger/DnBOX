from pathlib import Path
root=Path('source/firmware/src/app')
e=root/'engine.c'; p=e.read_text()
key='static int run_job(int j, int core)\n'
p=p.replace(key,'''#if DNBOX_DIAG_KIT_HANDOFF_TIMING
/* The two workers own disjoint counters. Main resets/reads only outside the
   completed callback, after any outstanding peer job has been retired. */
volatile uint32_t eng_kit_ticks[2][6];
#endif
'''+key)
key='    if (j == JB_909) {\n        PROF_T(p9);'
p=p.replace(key,'''    if (j == JB_909) {
#if DNBOX_DIAG_KIT_HANDOFF_TIMING
        uint32_t stage_start = plat_ticks24();
#endif
        PROF_T(p9);''')
key='            mix_targets(PART_909, mix_level[PART_909], solo_parts);'
p=p.replace(key,'''#if DNBOX_DIAG_KIT_HANDOFF_TIMING
            const uint32_t stage_mix = plat_ticks24();
            eng_kit_ticks[core][0] += stage_mix - stage_start;
#endif
'''+key)
key='            kit_sends(PART_909, mono, n);'
p=p.replace(key,key+'''
#if DNBOX_DIAG_KIT_HANDOFF_TIMING
            eng_kit_ticks[core][1] += plat_ticks24() - stage_mix;
#endif''')
key='    } else if (j == JB_808) {\n        PROF_T(p8);'
p=p.replace(key,'''    } else if (j == JB_808) {
#if DNBOX_DIAG_KIT_HANDOFF_TIMING
        uint32_t stage_start = plat_ticks24();
#endif
        PROF_T(p8);''')
key='        mix_808(left808, right808, n, solo_parts);\n        if (!core)'
p=p.replace(key,'''#if DNBOX_DIAG_KIT_HANDOFF_TIMING
        eng_kit_ticks[core][2] += w0 - stage_start;
        eng_kit_ticks[core][3] += wt;
        const uint32_t stage_mix = plat_ticks24();
#endif
        mix_808(left808, right808, n, solo_parts);
#if DNBOX_DIAG_KIT_HANDOFF_TIMING
        eng_kit_ticks[core][4] += plat_ticks24() - stage_mix;
#endif
        if (!core)''')
key='    if (active)\n        job_cost(j, plat_ticks24() - tk - wt, n);'
p=p.replace(key,'''#if DNBOX_DIAG_KIT_HANDOFF_TIMING
    if(j == JB_A) eng_kit_ticks[core][5] += plat_ticks24() - tk - wt;
#endif
'''+key)
assert p.count('eng_kit_ticks[core]')==6
e.write_text(p)
m=root/'main_fm1.c'; q=m.read_text()
key='static void render_block('
q=q.replace(key,'''#if DNBOX_DIAG_KIT_HANDOFF_TIMING
extern volatile uint32_t eng_kit_ticks[2][6];
struct {uint32_t half_no, us, ticks[2][6];} volatile kit_worst, kit_last_late;
#endif
'''+key)
key='    x0x_dbg.in_audio = 1;'
q=q.replace(key,key+'''
#if DNBOX_DIAG_KIT_HANDOFF_TIMING
    for(unsigned c=0;c<2;c++)for(unsigned k=0;k<6;k++)eng_kit_ticks[c][k]=0;
#endif''',1)
key='    us = (fm1_ticks() - t0) / FM1_TICKS_PER_US;'
q=q.replace(key,key+'''
#if DNBOX_DIAG_KIT_HANDOFF_TIMING
    if(us > kit_worst.us) {
        kit_worst.half_no=x0x_dbg.halves;
        kit_worst.us=us;
        for(unsigned c=0;c<2;c++)for(unsigned k=0;k<6;k++)kit_worst.ticks[c][k]=eng_kit_ticks[c][k];
    }
    if(us > budget) {
        kit_last_late.half_no=x0x_dbg.halves;
        kit_last_late.us=us;
        for(unsigned c=0;c<2;c++)for(unsigned k=0;k<6;k++)kit_last_late.ticks[c][k]=eng_kit_ticks[c][k];
    }
#endif''')
assert q.count('kit_worst.us')==2
m.write_text(q)
