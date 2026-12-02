/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments
 * SMK-37 Pro port: Copyright (C) 2026 M. Geisler (genkigenki/makkuro) */
/* The flash map: which ranges the RAM flash driver (fm1_flash.h) may erase / program, per board
 * (BOARD_SMK37, fm1_cc.h). Macros and compile-time checks only, so host tests can include it. */
#pragma once
#include <stdint.h>
#include "fm1_cc.h"

/* [off, off + n) inside [lo, hi), without wrapping: off + n can overflow, and
 * the 1 MiB part ignores the high address bits, so a wrapped range lands low. */
#define FL_IN(off, n, lo, hi) ((uint32_t)(off) >= (lo) && (uint32_t)(off) <= (hi) && \
                               (uint32_t)(n) <= (hi) - (uint32_t)(off))
/* The flash chip the app's storage accepts (JEDEC id from 0x9F; app/main_fm1.c). One place; extend it
 * here for another part. */
#if BOARD_SMK37
/* SMK-37 Pro: 0xEB6014, 1 MiB, read from a unit over mask-ROM UBOOT (2026-10-09; jl-uboot-tool "Online device:
 * ID: 0xeb6014"). The driver uses only generic SPI NOR commands (9F, 05/35, 06, 20, 02, 0B). */
#define FL_JEDEC_OK(id) ((id) == 0xEB6014u || (id) == 0x856014u)
#else
#define FL_JEDEC_OK(id) ((id) == 0x856014u)
#endif

#if BOARD_SMK37
/* ---- SMK-37 Pro flash map (hardware notes: https://github.com/genkigenki/fm1-to-smk37) ----
 *   0x00000-0x03FFF  head (SPL, isd_config)         NEVER
 *   0x04000-0x9CFFF  app area (stock PRCT end), SFC-encrypted   update loader only (FL_APP)
 *     0x04120-0x8AFFF  app code (app.bin offset 0 .. FL_APP_CODE_MAX; build.py links to it)
 *     0x8B000-0x9AFFF  Bluetooth controller block, 64 KiB, one piece (FL_BLE; XIP 0x02087000), in app.bin
 *     0x9B000-0x9CFFF  app slot end (0x9B520, APP_SLOT 0x97400 as stock), cfg_tool, region table, cfg
 *   0x9D000-0xAFFFF  VM: X0X store (storage.c: 7 objects, A/B, 0x9D000-0xAAFFF; boot screen
 *                    copies 0xAB000 and 0xAC000; owner tag 0xAF000)                  FL_DATA
 *     0xAD000-0xAEFFF  XDATA: the FONT_S/M/XS/B bitmaps (16 B header + blob, tools/build.py),
 *                      written by the update loader / installer only; never a store write   FL_XDATA
 *   0xB0000-0xBAFFF  VM spare, 44 KiB, not linker code: the sector-0 shadows of the three sample
 *                    slots (0xB0000-0xB2FFF), user sample slot 3 (0xB3000-0xB8FFF, 24 KiB;
 *                    app/slots.c) and FL_FDATA (0xB9000-0xBAFFF, 8 KiB: the DNR3 Remote code;
 *                    owner 2026-12-02 00:24 "Use slot 3 space"). The app code region ends at the Bluetooth block (0x8B000).
 *                    The settings store, this spare, the update area and calibration sit after
 *                    that. Moving calibration would not join this spare to the code. FL_SMPV
 *   0xBB000-0xBFFFF  VM: M-UPGRADE loader staging + update record (ota.c)          FL_OTA
 *   0xC0000-0xC0FFF  BTIF (BT pairing)              NEVER
 *   0xC1000-0xC1FFF  USRTRIM (key/pad/wheel calibration, "trimdat")   NEVER
 *   0xC2000-0xF3FFF  user sample slots 1 (80 KiB) and 2 (120 KiB; app/slots.c): stock USRFLASH
 *                    0xC2000-0xEAFFF and the unlisted 0xEB000-0xF3FFF                FL_SMP
 *   The legacy FDATA factory bank is not reserved in the stock layout; slot 2 uses the full span.
 *   0xF4000-0xFDFFF  USR (stock resources; kept for a rollback)   NEVER
 *   0xFE000-0xFEFFF  FITTAB: Synth One option-B per-program fit table
 *                    (16 B header + blob, tools/build.py), written by the
 *                    update loader / installer only; never a store write;
 *                    stock vendor loader / mask-ROM rescue never write it   FL_FITTAB
 *   0xFF000-0xFFFFF  key_mac                        NEVER
 * Everything below is an explicit allow-list; the asserts keep each allowed window out of the
 * protected ranges at compile time. */
#define FL_HEAD_HI      0x00004000u                /* protected: [0, FL_HEAD_HI) */
#define FL_CAL_LO       0x000C0000u                /* protected: BTIF + USRTRIM */
#define FL_CAL_HI       0x000C2000u
#define FL_USRRES_LO    0x000F4000u                /* protected: stock USR resources */
#define FL_USRRES_HI    0x000FE000u
#define FL_KEYMAC_LO    0x000FF000u                /* protected: key_mac and above */
#define FL_APP_LO       0x00004000u                /* the update loader: app area */
#define FL_APP_HI       0x0009D000u
#define FL_REC_LO       0x0009D000u                /* the update loader: where it may drop records (VM only) */
#define FL_REC_HI       0x000C0000u
#define FL_PLAIN_LO     0x0009D000u                /* plain XIP window from the VM start */
#define FL_DATA_LO      0x0009D000u                /* X0X store */
#define FL_DATA_HI      0x000B0000u
/* XDATA (app/rodata moved out of the app code area): written only through the update loader with the
 * image, read in place through the plain XIP window. Not a store window (FL_STORE_OK), and the owner
 * check's foreign-store clear stops below it (storage.c). Layout: 16 B header {magic FL_XDATA_MAGIC,
 * blob length, zlib CRC-32 of the blob, build id = FONT_XDATA_CRC32 the app was built with}, then the blob. */
#define FL_XDATA_LO     0x000AD000u
#define FL_XDATA_HI     0x000AF000u
#define FL_XDATA_MAGIC  0x31445858u                /* "XXD1" little endian */
#define FL_XDATA_HDR    16u
/* FITTAB: the 4 KiB spare between stock USR (ends at 0xFE000) and key_mac (starts at
 * 0xFF000). Layout matches XDATA: 16 B header {magic FL_FITTAB_MAGIC, blob length,
 * zlib CRC-32 of the blob, build id}, then the blob. Read in place through the plain
 * XIP window (fl_plain_window_init maps [FL_PLAIN_LO, 0x100000)). */
#define FL_FITTAB_LO    0x000FE000u
#define FL_FITTAB_HI    0x000FF000u
#define FL_FITTAB_MAGIC 0x31425446u                /* "FTB1" little endian */
#define FL_FITTAB_HDR   16u
#define FL_SMPV_LO      0x000B0000u                /* VM spare: slot shadows + sample slot 3 (app/slots.c) */
#define FL_SMPV_HI      0x000BB000u
#define FL_OTA_LO       0x000BB000u                /* M-UPGRADE loader staging, ota.c */
#define FL_OTA_HI       0x000C0000u
#define FL_SMP_LO       0x000C2000u                /* user sample slots (app/slots.c) */
#define FL_SMP_HI       0x000F4000u
/* FL_FDATA (owner 2026-12-02 00:24: "Use slot 3 space", "Make less room for samples to fit dnr3"):
 * the top FL_FDATA_SIZE bytes of the VM spare FL_SMPV, taken from the END of user sample slot 3, so
 * slots 1, 2 and 3 keep their start offsets (no live slot moves) and slots 1 and 2 keep their full
 * sizes (slot 2 0x1E000, clear of the 906 bank extents). Slot 3 shrinks to 0x8000 - FL_FDATA_SIZE.
 * 0 = no region. Read in place through the plain XIP window (>= FL_PLAIN_LO). Set the size once, here
 * (tools/fm1pkg_make.py and tools/gate_flashmap.py read these lines: FL_FDATA_SIZE, FL_FDATA_LO,
 * FL_FDATA_HI). */
#ifndef FL_FDATA_SIZE
#define FL_FDATA_SIZE   0x00002000u                /* DNR3 Remote code (owner 2026-12-01 22:43: slot 2 for DNR3) */
#endif
/* FL_FDATA holds the DNR3 Remote protocol's code and tables (app/remote_dnr3.c, app.ld .dnr3, linked at
 * FL_XIP(FL_FDATA_LO)), not a Synth One pack: a 16 B header {FL_FDATA_DNR3_MAGIC, link id, trailer
 * address, version 1}, the code, then an 8 B trailer {FL_FDATA_DNR3_END, link id}; 0xFF after it.
 * tools/build.py fdata_image / fdata_problems, tools/fm1pkg_make.py valid_fdata. */
#define FL_FDATA_DNR3       1
#define FL_FDATA_DNR3_MAGIC 0x33524E44u            /* "DNR3" little endian */
#define FL_FDATA_DNR3_END   0xCCADB1BBu            /* ~FL_FDATA_DNR3_MAGIC (one instruction from it) */
/* Opt-in emulator seed. This has no loader or installer write path. */
#define DNBOX_S1_906_BANK_HEAD_OFF 0xE3000u
#define DNBOX_S1_906_BANK_HEAD_SIZE 0x11000u
#define DNBOX_S1_906_BANK_TAIL_OFF 0xD2000u
#define DNBOX_S1_906_BANK_TAIL_SIZE 0x4000u
#define DNBOX_S1_906_BREAK1_SIZE 0x10000u
#define DNBOX_S1_906_BREAK2_SIZE 0xD000u
#define FL_FDATA_LO     0x000B9000u                /* FL_SMPV_HI - FL_FDATA_SIZE: the end of sample slot 3 */
#define FL_FDATA_HI     0x000BB000u                /* FL_SMPV_HI */
_Static_assert(FL_FDATA_SIZE == 0x2000u && FL_FDATA_HI == FL_SMPV_HI && FL_FDATA_HI - FL_FDATA_LO == FL_FDATA_SIZE,
               "SMK: FL_FDATA is the top FL_FDATA_SIZE bytes of FL_SMPV (the end of sample slot 3)");
_Static_assert(FL_FDATA_LO % 0x1000u == 0u && FL_FDATA_LO >= 0xB3000u + 0x1000u,
               "SMK: FL_FDATA is whole sectors and leaves slot 3 at least one sector");
_Static_assert(FL_FDATA_HI <= DNBOX_S1_906_BANK_TAIL_OFF && FL_FDATA_HI <= DNBOX_S1_906_BANK_HEAD_OFF,
               "SMK: FL_FDATA is clear of both 906 bank extents");
/* FDATA is written only by the update loader, from the package's "fdata.bin" entry (type 103, exactly
 * FL_FDATA_SIZE bytes: tools/build.py fdata_image). The stock vendor loader and mask-ROM rescue never write it;
 * after them the app finds no DNR3 blob of its own build there (remote_dnr3.c rd_fdata_ok) and DNR3 is off. */
#define FL_FDATA_HDR    32u                        /* the installers read back the first 32 B (the pack header) */
_Static_assert(FL_FDATA_SIZE == 0 || (FL_FDATA_LO >= FL_PLAIN_LO && FL_FDATA_LO > FL_SMPV_LO &&
               FL_FDATA_HI <= FL_SMPV_HI && FL_FDATA_HI <= FL_OTA_LO && FL_FDATA_LO >= FL_DATA_HI &&
               FL_FDATA_LO >= FL_REC_LO && FL_FDATA_HI <= FL_REC_HI),
               "SMK: FDATA is plain, inside FL_SMPV, below the OTA area and clear of every protected range");
/* the Bluetooth controller block (step 5): one 64 KiB piece of the encrypted app area, at the top of the
 * stock app slot (0x4120 + APP_SLOT 0x97400 = 0x9B520), sector aligned. The app code ends below it. */
#define FL_APP_SLOT_END 0x0009B520u
#define FL_BLE_LO       0x0008B000u
#define FL_BLE_HI       0x0009B000u
#define FL_APP_CODE_MAX (FL_BLE_LO - 0x4120u)      /* 0x86EE0 = 552,672 B (tools/fm1pkg_make.py APP_CODE_MAX) */
/* a window [lo, hi) is allowed: sector aligned, non-empty, and clear of every protected range */
#define FL_WIN_SAFE(lo, hi) ((lo) % 0x1000u == 0u && (hi) % 0x1000u == 0u && (lo) < (hi) && \
                             (lo) >= FL_HEAD_HI && (hi) <= FL_KEYMAC_LO && \
                             ((hi) <= FL_CAL_LO || (lo) >= FL_CAL_HI) && \
                             ((hi) <= FL_USRRES_LO || (lo) >= FL_USRRES_HI))
_Static_assert(FL_WIN_SAFE(FL_DATA_LO, FL_DATA_HI), "SMK: FL_DATA overlaps a protected range");
_Static_assert(FL_WIN_SAFE(FL_OTA_LO, FL_OTA_HI), "SMK: FL_OTA overlaps a protected range");
_Static_assert(FL_WIN_SAFE(FL_SMP_LO, FL_SMP_HI), "SMK: FL_SMP overlaps a protected range");
_Static_assert(FL_WIN_SAFE(FL_SMPV_LO, FL_SMPV_HI), "SMK: FL_SMPV overlaps a protected range");
_Static_assert(FL_DATA_HI <= FL_SMPV_LO && FL_SMPV_HI <= FL_OTA_LO, "SMK: FL_SMPV overlaps the store or the OTA area");
_Static_assert(FL_BLE_LO % 0x1000u == 0u && FL_BLE_HI - FL_BLE_LO >= 0x10000u && FL_BLE_LO >= FL_APP_LO + 0x120u &&
               FL_BLE_HI <= FL_APP_SLOT_END && FL_APP_SLOT_END <= FL_APP_HI,
               "SMK: the Bluetooth block must be one 64 KiB piece inside the app slot");
_Static_assert(FL_WIN_SAFE(FL_APP_LO, FL_APP_HI), "SMK: FL_APP overlaps a protected range");
_Static_assert(FL_WIN_SAFE(FL_REC_LO, FL_REC_HI), "SMK: FL_REC overlaps a protected range");
_Static_assert(FL_REC_HI == FL_CAL_LO && FL_OTA_HI <= FL_REC_HI && FL_OTA_LO >= FL_REC_LO,
               "SMK: the update record (OTA area) must lie in the loader's record window, below BTIF");
_Static_assert(FL_DATA_HI <= FL_OTA_LO && FL_APP_HI <= FL_DATA_LO, "SMK: windows overlap");
_Static_assert(FL_XDATA_LO == 0xAD000u && FL_XDATA_HI == 0xAF000u && FL_XDATA_LO >= FL_PLAIN_LO &&
               FL_XDATA_LO >= FL_REC_LO && FL_XDATA_HI <= FL_DATA_HI,
               "SMK: XDATA is the spare above the boot screens, below the owner tag, plain and loader-writable");
_Static_assert(FL_FITTAB_LO == 0xFE000u && FL_FITTAB_HI == 0xFF000u &&
               FL_FITTAB_LO == FL_USRRES_HI && FL_FITTAB_HI == FL_KEYMAC_LO &&
               FL_WIN_SAFE(FL_FITTAB_LO, FL_FITTAB_HI) && FL_FITTAB_HDR == 16u,
               "SMK: FITTAB is the 4 KiB spare between USR and key_mac; never key_mac");
#if defined(DNBOX_INSTALL_S1_906) && DNBOX_INSTALL_S1_906
#define DNBOX_S1_906_LDR_OK(off,n) (FL_IN(off,n, DNBOX_S1_906_BANK_HEAD_OFF, FL_SMP_HI) || \
    FL_IN(off,n, DNBOX_S1_906_BANK_TAIL_OFF, DNBOX_S1_906_BANK_TAIL_OFF + DNBOX_S1_906_BANK_TAIL_SIZE))
#else
#define DNBOX_S1_906_LDR_OK(off,n) 0
#endif
/* the update loader (loader.c): the app area, and records only in the VM below BTIF */
#if defined(X0X_SMC_VENDOR_TEST) && X0X_SMC_VENDOR_TEST
#define FL_LDR_RANGE_OK(off, n) (DNBOX_S1_906_LDR_OK(off,n) || FL_IN(off, n, FL_APP_LO, FL_APP_HI) || \
                               FL_IN(off, n, FL_REC_LO, 0xAB000u) || FL_IN(off, n, 0xAF000u, FL_REC_HI) || \
                               FL_IN(off, n, FL_FITTAB_LO, FL_FITTAB_HI) || \
                               (FL_FDATA_SIZE && FL_IN(off, n, FL_FDATA_LO, FL_FDATA_HI)))
#else
#define FL_LDR_RANGE_OK(off, n) (DNBOX_S1_906_LDR_OK(off,n) || FL_IN(off, n, FL_APP_LO, FL_APP_HI) || FL_IN(off, n, FL_REC_LO, FL_REC_HI) || \
                               FL_IN(off, n, FL_FITTAB_LO, FL_FITTAB_HI) || \
                               (FL_FDATA_SIZE && FL_IN(off, n, FL_FDATA_LO, FL_FDATA_HI)))
#endif
/* TEST profile's external data stay protected independently of BLE state. */
#if defined(X0X_SMC_VENDOR_TEST) && X0X_SMC_VENDOR_TEST
#define FL_STORE_OK(off, n) (FL_IN(off, n, FL_DATA_LO, 0xAB000u) || FL_IN(off, n, 0xAF000u, FL_DATA_HI) || \
                             FL_IN(off, n, FL_SMP_LO, FL_SMP_HI) || FL_IN(off, n, FL_SMPV_LO, FL_FDATA_LO))
#else
/* X0X's own store: FL_DATA less XDATA, the sample slots, and FL_SMPV up to FDATA (the loader's only) */
#define FL_STORE_OK(off, n) (FL_IN(off, n, FL_DATA_LO, FL_XDATA_LO) || FL_IN(off, n, FL_XDATA_HI, FL_DATA_HI) || \
                             FL_IN(off, n, FL_SMP_LO, FL_SMP_HI) || FL_IN(off, n, FL_SMPV_LO, FL_FDATA_LO))
#endif
#ifndef FL_RANGE_OK
#define FL_RANGE_OK(off, n) (FL_STORE_OK(off, n) || FL_IN(off, n, FL_OTA_LO, FL_OTA_HI))
#endif
/* second, independent net in the RAM driver: [off, off + n) touches a protected range (also when a
 * caller supplies its own FL_RANGE_OK, as the update loader does) */
#define FL_HITS(off, n, lo, hi) ((uint32_t)(off) < (hi) && \
                                 ((uint32_t)(off) >= (lo) || (uint32_t)(n) > (lo) - (uint32_t)(off)))
#define FL_PROTECTED(off, n) (FL_HITS(off, n, 0u, FL_HEAD_HI) || FL_HITS(off, n, FL_CAL_LO, FL_CAL_HI) || \
                              FL_HITS(off, n, FL_USRRES_LO, FL_USRRES_HI) || (uint32_t)(off) >= FL_KEYMAC_LO || \
                              (uint32_t)(n) > FL_KEYMAC_LO - (uint32_t)(off))
#define FL_GUARD(off, n) (FL_RANGE_OK(off, n) && !FL_PROTECTED(off, n))
#else /* FM-1 */
/* FM-1 boot screen copies: the 4 KiB gap after the song object (0x9E000 ends at
 * 0x9F000, samples start at 0xA0000) and the unused third globals sector
 * (settings use 0xFC000 and 0xFD000). app/boot_screen.h. Not sample slots. */
#define FL_PLAIN_LO     0x00093000u                /* plain XIP window from the FM-1 VM start */
#define FL_DATA_LO      0x00097000u                /* Felucca main store */
#define FL_DATA_HI      0x000E0000u
#define FL_GLOB_LO      0x000FC000u                /* Felucca superblock / globals */
#define FL_GLOB_HI      0x000FF000u
#define FL_OTA_LO       0x000E0000u                /* M-UPGRADE loader staging, ota.c */
#define FL_OTA_HI       0x000E5000u
/* Felucca's own store (projects, user samples; settings) */
#define FL_STORE_OK(off, n) (FL_IN(off, n, FL_DATA_LO, FL_DATA_HI) || FL_IN(off, n, FL_GLOB_LO, FL_GLOB_HI))
/* Where the RAM driver may erase / program. The app build allows only its own
 * data regions; the update loader (firmware/loader) defines its own window. */
#ifndef FL_RANGE_OK
#define FL_RANGE_OK(off, n) (FL_STORE_OK(off, n) || FL_IN(off, n, FL_OTA_LO, FL_OTA_HI))
#endif
#define FL_GUARD(off, n) FL_RANGE_OK(off, n)
#endif /* BOARD_SMK37 */
/* One word read from the XIP flash window (xip = an FL_XIP() address, i = word index). Volatile: the
 * flash as written now, never a linked initialiser (remote_dnr3.c checks the FDATA header / trailer). */
static inline uint32_t fl_xip_word(uint32_t xip, uint32_t i)
{
    return ((const volatile uint32_t *)(uintptr_t)xip)[i];
}
