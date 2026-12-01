/* The engine source is unchanged; optional spies replace only helper calls. */
#include <stdint.h>
#include <setjmp.h>
#include <string.h>
#include "s1c.h"
#include "fm_mac.h"
#include "fastmath.h"

static volatile uint64_t floor_calls[2];
static volatile unsigned route_mode;
static volatile uint32_t observed_word;
static jmp_buf route_escape;
static uint32_t word_of(float x) { uint32_t v; memcpy(&v,&x,4); return v; }
static float from_word(uint32_t v) { float x; memcpy(&x,&v,4); return x; }
#if TEST_INSTRUMENT
static float counted_legacy(float x)
{
    ++floor_calls[0]; observed_word=word_of(x);
    if(route_mode)longjmp(route_escape,1);
    return fm_floorf(x);
}
#if DNBOX_DIAG_S1_NATIVE_FLOOR
static float counted_whole(float x)
{
    ++floor_calls[1]; observed_word=word_of(x);
    if(route_mode)longjmp(route_escape,1);
    return fm_floor_whole(x);
}
#endif
#define fm_floorf counted_legacy
#define fm_floor_whole counted_whole
#endif
#include TEST_ENGINE_SOURCE
#if TEST_INSTRUMENT
#undef fm_floorf
#undef fm_floor_whole
#endif

#define EXPORT __attribute__((visibility("default")))
EXPORT uint32_t probe_step(uint32_t bits,unsigned prepared)
{
    float x=from_word(bits);
    return prepared ? prepared_phase_inc(x) : ph_inc(x);
}
EXPORT uint32_t probe_floor(uint32_t bits,unsigned whole)
{
    float x=from_word(bits);
#if DNBOX_DIAG_S1_NATIVE_FLOOR
    if(whole)return word_of(fm_floor_whole(x));
#else
    (void)whole;
#endif
    return word_of(fm_floorf(x));
}
EXPORT void probe_reset(void) { floor_calls[0]=floor_calls[1]=0; observed_word=0xffffffffu; }
EXPORT uint64_t probe_count(unsigned which) { return floor_calls[which]; }
EXPORT unsigned probe_flag(void) { return DNBOX_DIAG_S1_NATIVE_FLOOR; }
EXPORT void probe_route(uint32_t bits,unsigned prepared,uint32_t out[3])
{
    probe_reset();
#if TEST_INSTRUMENT
    route_mode=1;
    if(setjmp(route_escape)==0) {
        volatile uint32_t value=probe_step(bits,prepared);
        (void)value;
    }
    route_mode=0;
#else
    (void)bits;(void)prepared;
#endif
    out[0]=(uint32_t)floor_calls[0];out[1]=(uint32_t)floor_calls[1];out[2]=observed_word;
}
