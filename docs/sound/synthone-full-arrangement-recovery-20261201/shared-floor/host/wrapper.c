/* MODEL_R3 supplies only the primitive via the host; the header chooses the
 * real target branch. Plain host runs keep the production host branch. */
#include "firmware/hal/fm_mac.h"
#if MODEL_R3
#if DNBOX_DIAG_NATIVE_EXP_FLOOR
static inline int32_t fm_floor_i32(float x) { return (int32_t)__builtin_floorf(x); }
#endif
#define __PI32V2__ 1
#endif
#include "firmware/src/dsp/fastmath.h"
#include <string.h>
uint32_t ROLE(uint32_t word)
{
    float x,y;
    memcpy(&x,&word,4);
    y=fm_floorf(x);
    memcpy(&word,&y,4);
    return word;
}
