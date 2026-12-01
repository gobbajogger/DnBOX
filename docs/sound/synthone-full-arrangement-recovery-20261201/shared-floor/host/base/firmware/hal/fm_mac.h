/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef DNBOX_FM_MAC_H
#define DNBOX_FM_MAC_H

#include <stdint.h>

#ifdef __PI32V2__
extern uintptr_t s1_hot_delta;
#define FM1_RENDER_ENTRY(fn) ((__typeof__(&(fn)))((uintptr_t)(fn) + s1_hot_delta))
/* Permanent render code uses the checked-controller relocation even after
 * the global delay has reclaimed its temporary code lease. Zero delta keeps
 * the original XIP entry when the controller boundary cannot be verified. */
#define FM1_RENDER_CODE(fn) __attribute__((noinline, section(".text.render_permanent." #fn)))
extern volatile uintptr_t fm1_delay_code_delta;
void fm1_delay_lease_end(void);
#define FM1_DELAY_ENTRY(fn) ((__typeof__(&(fn)))((uintptr_t)(fn) + fm1_delay_code_delta))
#define FM1_DELAY_CODE(fn) __attribute__((noinline, section(".text.delay_lease." #fn)))
/* Deliberately retain the final linked XIP address. A relative call emitted
 * from copied code would move its out-of-island target as well. */
#define FM1_XIP_ENTRY(fn) ({ \
    __typeof__(&(fn)) target; \
    __asm__ volatile("%0 = %1" : "=r"(target) : "i"(&(fn))); \
    target; \
})
#else
#define FM1_RENDER_ENTRY(fn) (fn)
#define FM1_RENDER_CODE(fn)
#define FM1_DELAY_ENTRY(fn) (fn)
#define FM1_DELAY_CODE(fn)
#define FM1_XIP_ENTRY(fn) (fn)
#endif
#if DNBOX_DIAG_SEQ_CONTROL_SRAM
#define FM1_SEQ_CONTROL_ENTRY(fn) FM1_RENDER_ENTRY(fn)
#else
#define FM1_SEQ_CONTROL_ENTRY(fn) (fn)
#endif
#if DNBOX_DIAG_RUNTIME_CONTROL_SRAM
#define FM1_RUNTIME_CONTROL_ENTRY(fn) FM1_RENDER_ENTRY(fn)
#else
#define FM1_RUNTIME_CONTROL_ENTRY(fn) (fn)
#endif
#if DNBOX_DIAG_DRUM_CONTROL_SRAM
#define FM1_DRUM_CONTROL_ENTRY(fn) FM1_RENDER_ENTRY(fn)
#else
#define FM1_DRUM_CONTROL_ENTRY(fn) (fn)
#endif

/* Compiler scheduling boundary for a float accumulator. No hardware
 * instruction is emitted; later memory loads stay after the current stage. */
static inline __attribute__((always_inline)) float fm_stage_fence(float value)
{
    __asm__ volatile("" : "+r"(value) :: "memory");
    return value;
}

/* Clamp a signed predictor to the PCM16 range, sign-extended to int32_t. */
static inline __attribute__((always_inline)) int32_t fm_sat16(int32_t value)
{
#ifdef __PI32V2__
    int32_t result;
    __asm__("%0 = sat16(%1) (s)" : "=r"(result) : "r"(value));
    return result;
#else
    return value < -32768 ? -32768 : value > 32767 ? 32767 : value;
#endif
}

#if DNBOX_DIAG_S1_NATIVE_FLOOR
static inline __attribute__((always_inline)) float fm_floor_whole(float value)
{
#if defined(__PI32V2__)
    float result;
    __asm__("%0 = ftof(%1) (floor)" : "=r"(result) : "r"(value));
    return result;
#else
    return __builtin_floorf(value);
#endif
}
#endif

#if DNBOX_DIAG_S1_NOKR_DRY_TILE
/* Keep state loads for the next recurrence after the preceding stage. */
static inline __attribute__((always_inline)) void fm_stage_memory_fence(void)
{
#ifdef __PI32V2__
    __asm__ __volatile__("" ::: "memory");
#endif
}
#endif

/* The strict PI32 model gives these instructions two roundings, as in a
 * separate float multiply and add or subtract. Keep the machine instruction
 * opt-in until the same behavior is verified on both physical models. */
static inline __attribute__((always_inline)) float fm_mac_add(float acc, float x, float y)
{
#if defined(DNBOX_DIAG_FMAC) && DNBOX_DIAG_FMAC && defined(__PI32V2__)
    __asm__("%0 += %1 * %2 (f)" : "+r"(acc) : "r"(x), "r"(y));
    return acc;
#else
    return acc + x * y;
#endif
}

static inline __attribute__((always_inline)) float fm_mac_sub(float acc, float x, float y)
{
#if defined(DNBOX_DIAG_FMAC) && DNBOX_DIAG_FMAC && defined(__PI32V2__)
    __asm__("%0 -= %1 * %2 (f)" : "+r"(acc) : "r"(x), "r"(y));
    return acc;
#else
    return acc - x * y;
#endif
}

#if DNBOX_DIAG_NATIVE_EXP_FLOOR && defined(__PI32V2__)
/* The range reduction in exp and exp2 uses a small integer exponent. */
static inline __attribute__((always_inline)) int32_t fm_floor_i32(float value)
{
    int32_t result;
    __asm__("%0 = ftoi(%1) (floor)" : "=r"(result) : "r"(value));
    return result;
}
#endif

#endif
