/* SPDX-License-Identifier: GPL-3.0-only */
/* The tuples come from tests/host/gen_arc8_table.c. Drop entries with zero
 * rounded coverage because px_blend does no drawing for them. The last
 * field is the first of the 128 knob values at or above each angle. */
#define ARC8_PIXELS \
    PIXEL(-2, -8,  4,  57) \
    PIXEL(-1, -8,  7,  61) \
    PIXEL( 0, -8,  8,  64) \
    PIXEL( 1, -8,  7,  67) \
    PIXEL( 2, -8,  4,  71) \
    PIXEL(-4, -7,  7,  50) \
    PIXEL(-3, -7, 14,  53) \
    PIXEL(-2, -7, 16,  56) \
    PIXEL(-1, -7, 16,  60) \
    PIXEL( 0, -7, 16,  64) \
    PIXEL( 1, -7, 16,  68) \
    PIXEL( 2, -7, 16,  72) \
    PIXEL( 3, -7, 14,  75) \
    PIXEL( 4, -7,  7,  78) \
    PIXEL(-5, -6, 11,  45) \
    PIXEL(-4, -6, 16,  48) \
    PIXEL(-3, -6, 16,  52) \
    PIXEL(-2, -6, 16,  55) \
    PIXEL(-1, -6, 16,  60) \
    PIXEL( 0, -6, 16,  64) \
    PIXEL( 1, -6, 16,  68) \
    PIXEL( 2, -6, 16,  73) \
    PIXEL( 3, -6, 16,  76) \
    PIXEL( 4, -6, 16,  80) \
    PIXEL( 5, -6, 11,  83) \
    PIXEL(-6, -5, 11,  40) \
    PIXEL(-5, -5, 16,  43) \
    PIXEL(-4, -5, 16,  46) \
    PIXEL(-3, -5, 16,  49) \
    PIXEL(-2, -5, 16,  54) \
    PIXEL(-1, -5, 16,  59) \
    PIXEL( 0, -5, 14,  64) \
    PIXEL( 1, -5, 16,  69) \
    PIXEL( 2, -5, 16,  74) \
    PIXEL( 3, -5, 16,  79) \
    PIXEL( 4, -5, 16,  82) \
    PIXEL( 5, -5, 16,  85) \
    PIXEL( 6, -5, 11,  88) \
    PIXEL(-7, -4,  7,  36) \
    PIXEL(-6, -4, 16,  38) \
    PIXEL(-5, -4, 16,  40) \
    PIXEL(-4, -4, 16,  43) \
    PIXEL(-3, -4, 14,  47) \
    PIXEL(-2, -4,  6,  52) \
    PIXEL( 2, -4,  6,  76) \
    PIXEL( 3, -4, 14,  81) \
    PIXEL( 4, -4, 16,  85) \
    PIXEL( 5, -4, 16,  88) \
    PIXEL( 6, -4, 16,  90) \
    PIXEL( 7, -4,  7,  92) \
    PIXEL(-7, -3, 14,  33) \
    PIXEL(-6, -3, 16,  34) \
    PIXEL(-5, -3, 16,  36) \
    PIXEL(-4, -3, 14,  39) \
    PIXEL(-3, -3,  2,  43) \
    PIXEL( 3, -3,  2,  85) \
    PIXEL( 4, -3, 14,  89) \
    PIXEL( 5, -3, 16,  92) \
    PIXEL( 6, -3, 16,  94) \
    PIXEL( 7, -3, 14,  95) \
    PIXEL(-8, -2,  4,  28) \
    PIXEL(-7, -2, 16,  29) \
    PIXEL(-6, -2, 16,  30) \
    PIXEL(-5, -2, 16,  32) \
    PIXEL(-4, -2,  6,  34) \
    PIXEL( 4, -2,  6,  94) \
    PIXEL( 5, -2, 16,  96) \
    PIXEL( 6, -2, 16,  98) \
    PIXEL( 7, -2, 16,  99) \
    PIXEL( 8, -2,  4, 100) \
    PIXEL(-8, -1,  7,  25) \
    PIXEL(-7, -1, 16,  25) \
    PIXEL(-6, -1, 16,  26) \
    PIXEL(-5, -1, 16,  27) \
    PIXEL( 5, -1, 16, 101) \
    PIXEL( 6, -1, 16, 102) \
    PIXEL( 7, -1, 16, 103) \
    PIXEL( 8, -1,  7, 103) \
    PIXEL(-8,  0,  8,  22) \
    PIXEL(-7,  0, 16,  22) \
    PIXEL(-6,  0, 16,  22) \
    PIXEL(-5,  0, 14,  22) \
    PIXEL( 5,  0, 14, 106) \
    PIXEL( 6,  0, 16, 106) \
    PIXEL( 7,  0, 16, 106) \
    PIXEL( 8,  0,  8, 106) \
    PIXEL(-8,  1,  7,  18) \
    PIXEL(-7,  1, 16,  18) \
    PIXEL(-6,  1, 16,  17) \
    PIXEL(-5,  1, 16,  16) \
    PIXEL( 5,  1, 16, 112) \
    PIXEL( 6,  1, 16, 111) \
    PIXEL( 7,  1, 16, 110) \
    PIXEL( 8,  1,  7, 110) \
    PIXEL(-8,  2,  4,  15) \
    PIXEL(-7,  2, 16,  14) \
    PIXEL(-6,  2, 16,  13) \
    PIXEL(-5,  2, 16,  11) \
    PIXEL(-4,  2,  6,   9) \
    PIXEL( 4,  2,  6, 119) \
    PIXEL( 5,  2, 16, 117) \
    PIXEL( 6,  2, 16, 115) \
    PIXEL( 7,  2, 16, 114) \
    PIXEL( 8,  2,  4, 113) \
    PIXEL(-7,  3, 14,  11) \
    PIXEL(-6,  3, 16,   9) \
    PIXEL(-5,  3, 16,   7) \
    PIXEL(-4,  3, 14,   4) \
    PIXEL(-3,  3,  2,   1) \
    PIXEL( 3,  3,  2, 127) \
    PIXEL( 4,  3, 14, 124) \
    PIXEL( 5,  3, 16, 121) \
    PIXEL( 6,  3, 16, 119) \
    PIXEL( 7,  3, 14, 117) \
    PIXEL(-7,  4,  7,   8) \
    PIXEL(-6,  4, 16,   6) \
    PIXEL(-5,  4, 16,   3) \
    PIXEL(-4,  4, 16,   1) \
    PIXEL( 4,  4, 16, 127) \
    PIXEL( 5,  4, 16, 125) \
    PIXEL( 6,  4, 16, 122) \
    PIXEL( 7,  4,  7, 120) \
    PIXEL(-6,  5, 11,   3) \
    PIXEL(-5,  5, 16,   1) \
    PIXEL( 5,  5, 16, 127) \
    PIXEL( 6,  5, 11, 125)

/* A 16-bit word holds X, Y and alpha, five bits each. The discrete angle
 * thresholds preserve the original float comparisons at all knob positions. */
#define PIXEL(x, y, alpha, threshold) ((x) + 8) | (((y) + 8) << 5) | ((alpha) << 10),
static const uint16_t arc8_pixels[] = { ARC8_PIXELS };
#undef PIXEL
#define PIXEL(x, y, alpha, threshold) threshold,
static const uint8_t arc8_thresholds[] = { ARC8_PIXELS };
#undef PIXEL
#undef ARC8_PIXELS
