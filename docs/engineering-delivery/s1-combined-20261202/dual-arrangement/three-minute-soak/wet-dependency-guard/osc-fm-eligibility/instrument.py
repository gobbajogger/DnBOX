from pathlib import Path
src=Path('base/firmware/src/dsp/s1c/s1c.c')
s=src.read_text()
a=s.index('/* Both generic oscillators in one call:')
s=s[:a]+'''/* Host diagnostic only; no changes to voice state or math. */
static struct {
    uint64_t voices, same, equal_phase, muted[2], wave[2][2][3], edge[2], both_edge;
    uint64_t fm, fm_mod, fm_same_phase, fm_same_index, fm_same_sub, fm_repeat_step_input, fm_repeat_pitch_control;
} meter;
static struct { uint32_t mp; float ff, idx; int valid; } last_fm[S1C_VOICES];
'''+s[a:]
a=s.index('    const float vol[2] = {P(VOL1), P(VOL2)};')
b=a+len('    const float vol[2] = {P(VOL1), P(VOL2)};')
s=s[:b]+'''
    ++meter.voices;
    const float t0=(float)v->ph[0]*(1.0f/Q32), t1=(float)v->ph[1]*(1.0f/Q32);
    meter.equal_phase += t0 == t1;
    meter.same += t0 == t1 &&
        s->prepared_voice.osc_kind[0] == s->prepared_voice.osc_kind[1] &&
        memcmp(s->prepared_voice.osc_frac,s->prepared_voice.osc_frac+1,sizeof(float)) == 0 &&
        (!bl || memcmp(v->osc_dt,v->osc_dt+1,sizeof(float)) == 0);
    int edge[2]={0};
    for (unsigned j=0; j<2; ++j) {
        const int k=s->prepared_voice.osc_kind[j];
        const float f=s->prepared_voice.osc_frac[j];
        assert(k >= 0 && k <= 2);
        ++meter.wave[j][!!bl][k];
        meter.muted[j] += vol[j] == 0.0f;
        const float t=j ? t1 : t0, dt=v->osc_dt[j];
        if (bl && (k!=0 || f>0.0f)) {
            edge[j]=t < dt || t > 1.0f-dt;
            for (int w=k; w<=k+(f>0.0f); ++w) {
                if (w!=1 && w!=2) continue;
                float u=t + 1.0f - (w==1 ? 0.5f : 0.125f);
                if (u>=1.0f) u-=1.0f;
                edge[j] |= u < dt || u > 1.0f-dt;
            }
        }
        meter.edge[j] += edge[j];
    }
    meter.both_edge += edge[0] && edge[1];'''+s[b:]
a=s.index('        uint32_t carrier_step = v->fm_step;')
b=a+len('        uint32_t carrier_step = v->fm_step;')
s=s[:b]+'''
        if (!prepared) {
            ++meter.fm;
            meter.fm_same_phase += v->mph==v->cph;
            meter.fm_same_index += (v->mph>>24)==(v->cph>>24);
            meter.fm_same_sub += v->cph==v->ph[2]-v->sub_step;
        }'''+s[b:]
a=s.index('            float mod = VOICE_SINE(v->mph) * v->kff;')
s=s[:a]+'''            if (!prepared) {
                ++meter.fm_mod;
                uintptr_t off=(uintptr_t)v-(uintptr_t)s->v;
                /* A split worker can also use its own copied s1c instance.
                 * Keep optimistic slot-local equality separate from proof. */
                if (off<sizeof s->v && off%sizeof *v==0) {
                    unsigned vi=off/sizeof *v;
                    meter.fm_repeat_pitch_control += last_fm[vi].valid &&
                        memcmp(&v->kff,&last_fm[vi].ff,sizeof(float))==0 &&
                        memcmp(&v->kidx,&last_fm[vi].idx,sizeof(float))==0;
                    meter.fm_repeat_step_input += last_fm[vi].valid &&
                        v->mph==last_fm[vi].mp && memcmp(&v->kff,&last_fm[vi].ff,sizeof(float))==0 &&
                        memcmp(&v->kidx,&last_fm[vi].idx,sizeof(float))==0;
                    last_fm[vi].mp=v->mph;last_fm[vi].ff=v->kff;last_fm[vi].idx=v->kidx;
                    last_fm[vi].valid=1;
                }
            }
'''+s[a:]
src.write_text(s)
q=Path('fixture/meter.c');s=Path('fixture/check-with-coverage.c').read_text()
s=s.replace('#include "dsp/s1c/s1c.c"','#include <assert.h>\n#include "dsp/s1c/s1c.c"')
a=s.index('        double power=0;')
s=s[:a]+'''        memset(&meter,0,sizeof meter);
        memset(last_fm,0,sizeof last_fm);
'''+s[a:]
a=s.index('        assert(power >= 0.0);')
s=s[:a]+'''        fprintf(stderr,"osc-meter %u ",k+1);
        const uint64_t fields[]={meter.voices,meter.same,meter.equal_phase,meter.muted[0],meter.muted[1],
            meter.edge[0],meter.edge[1],meter.both_edge,meter.fm,meter.fm_mod,meter.fm_same_phase,
            meter.fm_same_index,meter.fm_same_sub,meter.fm_repeat_step_input,meter.fm_repeat_pitch_control};
        for (unsigned j=0;j<sizeof fields/sizeof *fields;++j) fprintf(stderr,"%llu ",(unsigned long long)fields[j]);
        for (unsigned j=0;j<2;++j) for (unsigned bl=0;bl<2;++bl) for (unsigned z=0;z<3;++z)
            fprintf(stderr,"%llu ",(unsigned long long)meter.wave[j][bl][z]);
        fputc('\\n',stderr);
'''+s[a:]
q.write_text(s)
