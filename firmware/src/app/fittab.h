/* SPDX-License-Identifier: GPL-3.0-only */
/* The external FITTAB region (FL_FITTAB, 0xFE000..0xFEFFF) holds the Synth One
 * fit table with a 16 B header
 * (tools/build.py fittab_image), the same layout as XDATA:
 *   +0 magic FITTAB_MAGIC  +4 blob length  +8 zlib CRC-32 of the blob  +12 build id
 * The blob is 1,388 B (694 little-endian uint16 words, one per Synth One program). Synths
 * owns the real content (replace firmware/src/app/fittab_blob.bin; the build writes the
 * matching FITTAB_LEN / FITTAB_CRC32) and the engine fallback. This file is pure: host
 * tests call it. The stock vendor loader and mask-ROM rescue never write the sector, so a
 * missing or foreign header is the normal absent case.
 *
 * In the in-app clone only, the original placeholder is represented by its logical
 * header. An FTR1 header and its CRC-covered factory names and program tables follow. */
#ifndef X0X_FITTAB_H
#define X0X_FITTAB_H
#include <stdint.h>
#include "asset_blob.h"

#define FITTAB_MAGIC    0x31425446u             /* "FTB1" */
#define FITTAB_HDR      16u
#if X0X_FITTAB_IN_APP
#define FITTAB_READ_OFF 0x9BC00u
#define FITTAB_READ_SIZE 0x1300u
#if defined(FL_APP_HI) && defined(FL_APP_SLOT_END)
_Static_assert(FITTAB_READ_OFF >= FL_APP_SLOT_END && FITTAB_READ_OFF + FITTAB_READ_SIZE < FL_APP_HI,
               "in-app FITTAB stays within the stock app partition");
#endif
#else
#define FITTAB_READ_OFF FL_FITTAB_LO
#define FITTAB_READ_SIZE (FL_FITTAB_HI - FL_FITTAB_LO)
#endif
#define FITTAB_PROGRAMS 694u
#define FITTAB_BYTES    (FITTAB_PROGRAMS * 2u)  /* 1,388 */
#ifdef FL_FITTAB_MAGIC
_Static_assert(FL_FITTAB_MAGIC == FITTAB_MAGIC && FL_FITTAB_HDR == FITTAB_HDR,
               "FITTAB header: flash map and fittab.h agree");
#endif
#ifdef FITTAB_LEN
_Static_assert(FITTAB_LEN == FITTAB_BYTES, "FITTAB_LEN is 694 programs x 2 B");
#endif

/* Pointer to the want_len-byte blob at p + FITTAB_HDR when the header is valid and matches
 * want_len / want_id; otherwise NULL (absent: erased, damaged, or a different build). The
 * caller falls back. Read only at program load, never on the audio path. */
static const uint8_t *fittab_blob(const uint8_t *p, uint32_t room, uint32_t want_len, uint32_t want_id)
{
    return asset_blob_valid(p, room, FITTAB_MAGIC, want_len, want_id) ? p + FITTAB_HDR : 0;
}

/* FTR1 is independent of the program fit header. Its content identity is compiled into the app. */
#define FITTAB_RODATA_OFFSET 0x580u
#define FITTAB_IN_APP_RODATA_OFFSET FITTAB_HDR
#define FITTAB_RODATA_MAGIC  0x31525446u

static inline int fittab_rodata_valid(const uint8_t *sector, uint32_t room, uint32_t len, uint32_t identity)
{
    return sector && room >= FITTAB_RODATA_OFFSET &&
           asset_blob_valid(sector + FITTAB_RODATA_OFFSET, room - FITTAB_RODATA_OFFSET,
                            FITTAB_RODATA_MAGIC, len, identity);
}

static inline int fittab_in_app_valid(const uint8_t *sector, uint32_t room, uint32_t fit_id,
                                     uint32_t table_len, uint32_t table_id)
{
    return sector && room >= FITTAB_HDR &&
           asset_rd32(sector) == FITTAB_MAGIC && asset_rd32(sector + 4) == FITTAB_BYTES &&
           asset_rd32(sector + 8) == fit_id && asset_rd32(sector + 12) == fit_id &&
           asset_blob_valid(sector + FITTAB_IN_APP_RODATA_OFFSET, room - FITTAB_IN_APP_RODATA_OFFSET,
                            FITTAB_RODATA_MAGIC, table_len, table_id);
}

#if defined(FITTAB_LEN) && defined(FL_XIP) && BOARD_SMK37 && !X0X_FITTAB_IN_APP
/* Live region after fl_plain_window_init: the installed table, or NULL (absent). */
static const uint8_t *fittab_load(void)
{
    return fittab_blob((const uint8_t *)FL_XIP(FITTAB_READ_OFF), FITTAB_READ_SIZE,
                       FITTAB_LEN, FITTAB_CRC32);
}
#endif
#endif
