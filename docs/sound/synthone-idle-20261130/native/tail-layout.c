#include <stddef.h>
#include "app/original_runtime.h"
#define D(field) offsetof(original_runtime_part, dsp.synthone.e.field)
#define S(field) sizeof(((s1c *)0)->field)
const unsigned tail_regions[] = {
    D(crush.v), S(crush.v), D(dlp), S(dlp), D(hp_y), S(hp_y),
    D(ra), 6*sizeof(float), D(da), 6*sizeof(float), D(rv.lp), S(rv.lp),
    D(cmp[0][0]), 3*sizeof(float), D(cmp[0][1]), 3*sizeof(float),
    D(cmp[1][0]), 3*sizeof(float), D(cmp[1][1]), 3*sizeof(float),
    D(cmp[2][0]), 3*sizeof(float), D(cmp[2][1]), 3*sizeof(float),
    D(ph.out), S(ph.out),
    D(ph.rec[0][0][1]), 2*sizeof(float), D(ph.rec[0][1][1]), 2*sizeof(float),
    D(ph.rec[0][2][1]), 2*sizeof(float), D(ph.rec[0][3][1]), 2*sizeof(float),
    D(ph.rec[1][0][1]), 2*sizeof(float), D(ph.rec[1][1][1]), 2*sizeof(float),
    D(ph.rec[1][2][1]), 2*sizeof(float), D(ph.rec[1][3][1]), 2*sizeof(float),
    D(dl[0].prev), sizeof(float), D(dl[1].prev), sizeof(float), D(dl[3].prev), sizeof(float),
};
