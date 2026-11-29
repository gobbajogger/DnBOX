/* SPDX-License-Identifier: GPL-3.0-only */
/* XDATA region check (FL_XDATA, 0xAD000..0xAEFFF): the FONT_S/M/XS/B bitmaps sit outside the app image,
 * installed by the update loader with a 16 B header (tools/build.py xdata_image):
 *   +0 magic XDATA_MAGIC  +4 blob length  +8 zlib CRC-32 of the blob  +12 build id (FONT_XDATA_CRC32)
 * The app trusts the region only when every field matches the font set it was built with; otherwise
 * gfx.c draws those faces with FONT_T and the UI asks for a reinstall. Pure: host tests call it. */
#ifndef X0X_XDATA_H
#define X0X_XDATA_H
#include <stdint.h>
#include "asset_blob.h"

#define XDATA_MAGIC 0x31445858u                 /* "XXD1" */
#define XDATA_HDR   16u
#ifdef FL_XDATA_MAGIC
_Static_assert(FL_XDATA_MAGIC == XDATA_MAGIC && FL_XDATA_HDR == XDATA_HDR, "XDATA header: flash map and xdata.h agree");
#endif

/* 1: the region at p (room bytes) holds exactly the blob of want_len bytes with build id want_id */
static uint8_t xdata_valid(const uint8_t *p, uint32_t room, uint32_t want_len, uint32_t want_id)
{
    return (uint8_t)asset_blob_valid(p, room, XDATA_MAGIC, want_len, want_id);
}
#endif
