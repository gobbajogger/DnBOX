/* Passive compiler ABI metadata. Never linked into firmware. */
#include <stddef.h>
#include "app/original_runtime.h"
#if !S1C_LIVE_DELAY || !S1C_EXT || !S1C_CSM || !S1C_RVB || !defined(S1C_RVB_BFP) || S1C_DLN != 5 || !S1C_DLMONO || S1C_BUSFX
#error The snapshot scorer must be updated for a different effects engine layout
#endif
#define O(f) offsetof(original_runtime_part,f)
#define S(f) O(dsp.synthone.e.f)
#define L(f) offsetof(s1c_dline,f)
#define R(f) S(rv.f)
const unsigned wet_layout[] = {
    0x57455431u, sizeof(original_runtime_part), O(dsp.synthone.arena),
    O(s1_delay_spare), O(dsp.synthone.delay_spare),
    S(sr), S(c), S(t), S(pool), S(pool_bytes), S(dly_spare), S(ddec), S(dmono), S(dk),
    S(dl), sizeof(s1c_dline), L(buf), L(len), L(w),
    R(m), R(e), R(st), R(ln), R(w), R(bn), R(fb), S(rk), S(r1), S(d1),
    S1C_P_DLT, S1C_P_DLON, S1C_P_DLMIX, S1C_P_RVON, S1C_P_RVMIX,
    S1C_RVA(RVB_L0), S1C_RVA(RVB_L1), S1C_RVA(RVB_L2), S1C_RVA(RVB_L3),
    S1C_RVB_BYTES, S1C_ARENA_BYTES, S1C_RVB_DEC,
    RVB_L0, RVB_L1, RVB_L2, RVB_L3
};
