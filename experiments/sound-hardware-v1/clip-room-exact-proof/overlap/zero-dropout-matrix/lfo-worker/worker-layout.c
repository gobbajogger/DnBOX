#include <stddef.h>
#include "s1c.h"
#define D(n,x) const unsigned char n[1+(x)]={0}
D(s1c_size,sizeof(s1c)); D(v_size,sizeof(s1c_voice)); D(full_size,sizeof(s1c_split));
D(t_off,offsetof(s1c,t)); D(sr_off,offsetof(s1c,sr)); D(lfo_off,offsetof(s1c,lfo)); D(v_off,offsetof(s1c,v)); D(rnd_off,offsetof(s1c,rnd)); D(crush_off,offsetof(s1c,crush)); D(lfo_c2_off,offsetof(s1c,lfo_c2));
D(term_off,offsetof(s1c_split,term)); D(ready_off,offsetof(s1c_split,ready));
typedef struct {float p[40];float sr,monos;unsigned rnd; s1u_lfo lfo[2]; s1c_voice v[5];float term[112][5];volatile unsigned ready;unsigned len;} small;
D(small_t,sizeof(small)); D(small_term,offsetof(small,term));
