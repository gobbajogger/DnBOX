/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef X0X_ENDIAN_H
#define X0X_ENDIAN_H
#include <stdint.h>

/* Cold format readers and writers accept unaligned byte buffers. Let the
 * native linker retain a single copy whenever a call is out of line. */
#if defined(__PI32V2__) && defined(__clang__)
#define X0X_ENDIAN_WORD_BODY __attribute__((noinline)) X0X_ENDIAN_BODY
#define X0X_ENDIAN_BODY extern inline __attribute__((gnu_inline, weak, unused))
#else
#define X0X_ENDIAN_WORD_BODY __attribute__((noinline, unused)) static
#define X0X_ENDIAN_BODY static inline
#endif

X0X_ENDIAN_BODY uint32_t x0x_read_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1] << 8;
}

X0X_ENDIAN_BODY void x0x_write_le16(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

X0X_ENDIAN_WORD_BODY uint32_t x0x_read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}

X0X_ENDIAN_WORD_BODY void x0x_write_le32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

#undef X0X_ENDIAN_WORD_BODY
#undef X0X_ENDIAN_BODY
#endif
