#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments
"""Build an FM-1 update package (.fwsc) from the Felucca app and update loader.

  flash.bin  head [0, 0x4000): flash header (JieLi SDK default values), JLFS
             entries, the SDK SPL (uboot.boot, Apache-2.0) and an isd_config
             blob that decodes to the chip key. The update loader never writes
             the head.
             app area 0x4000..: app_area_head, app.bin, the SDK cfg_tool.bin and
             eq_cfg_hw.bin, the region descriptors; SFC-encrypted with the chip key
  ota.bin    the Felucca update loader (firmware/loader)

The SDK files come from the JieLi AC79 SDK (AC79_SDK, or --sdk).
All integrity checks in the format are CRC16 (poly 0x1021, init 0).

  fm1pkg_make.py APP.bin OTA.bin OUT.fwsc [--board fm1|smk37] [--product FM-1_9XY] [--sdk DIR]

--board smk37 (M-Vave SMK-37 Pro, same AC791N, SPL and loader) selects the SMK flash layout: PRCT
0x9D000 and the stock v016 region table (VM, BTIF, USRTRIM, USRFLASH, USR). The app code must end below
the Bluetooth block (flash 0x8B000-0x9AFFF, 64 KiB, inside the stock APP_SLOT; firmware/hal/fm1_flash_map.h
FL_BLE_LO): APP_CODE_MAX 0x86EE0. The SMK package also carries its sample slot map (SLOTMAP below) as plain
bytes at flash.bin 0x9CF00, after the cfg: the installers read it to see if an install keeps the slots.
"""
import argparse
import zlib
import os
import struct
from pathlib import Path

APP_SLOT = 0x8DFBC
APP_CODE_MAX = 0x8DFBC
FLASH_SIZE = 0x93000
BOARD = "fm1"
# the region descriptors after app.bin / cfg_tool.bin: (offset, size, flags, resvd, index, name16 or name).
# The offsets are ABSOLUTE flash offsets. The 16 name bytes after the names are SDK packer fields.
REGIONS = {
    "fm1": [(0x93000, 352256, 0x12, 0x80, 0, bytes.fromhex("564d00ffffffffffffffffff00800000")),     # VM
            (0, None, 0x92, 0x82, 0, bytes.fromhex("5052435400ffffffffffffff434f4445")),         # PRCT = FLASH_SIZE
            (0xE9000, 0x1000, 0x92, 0x80, 0, bytes.fromhex("4254494600ffffffffffffff4155544f")),  # BTIF
            (0xEA000, 0x12000, 0x92, 0x81, 1, "USR")],
    # SMK-37 Pro v016, exactly as the stock package (decrypted flash 0x4060..0x4100)
    "smk37": [(0x9D000, 0x23000, 0x12, 0x81, 0, bytes.fromhex("564d00ffffffffffffffffff00800000")),    # VM
              (0, None, 0x92, 0x82, 0, bytes.fromhex("5052435400ffffffffffffff434f4445")),        # PRCT = FLASH_SIZE
              (0xC0000, 0x1000, 0x92, 0x82, 0, bytes.fromhex("4254494600ffffffffffffff4155544f")), # BTIF
              (0xC1000, 0x1000, 0x92, 0x81, 0, bytes.fromhex("5553525452494d00ffffffffffffffff")), # USRTRIM
              (0xC2000, 0x29000, 0x92, 0x81, 0, bytes.fromhex("555352464c41534800ffffffffffffff")), # USRFLASH
              (0xF4000, 0xA000, 0x92, 0x81, 1, "USR")],
}
# per board: (FLASH_SIZE = PRCT = the end of what the update loader writes, APP_SLOT, default product,
# APP_CODE_MAX = the app code limit: app.bin offset of the Bluetooth block on the SMK, else APP_SLOT)
BOARDS = {"fm1": (0x93000, 0x8DFBC, "FM-1_900", 0x8DFBC),
          "smk37": (0x9D000, 0x97400, "SMK-37 Pro_900", 0x86EE0)}   # SMK: the stock app is 0x974B8; build.py sets app.ld XIP
BLE_LO, BLE_HI = 0x8B000, 0x9B000              # SMK: flash range of the Bluetooth block (FL_BLE_LO / FL_BLE_HI)
# SMK sample slot map (firmware/src/app/slots.c SMP_USER_OFF / SMP_USER_SIZE): (flash offset, size) per slot
def fdata_region(header=None):
    """(FL_FDATA_LO, FL_FDATA_HI) from firmware/hal/fm1_flash_map.h (SMK: the end of sample slot 3 in
    FL_SMPV, 0xB9000-0xBB000; owner 2026-12-02 00:24). (0, 0) without an FDATA region."""
    import re
    header = header or Path(__file__).resolve().parents[1] / "firmware" / "hal" / "fm1_flash_map.h"
    t = Path(header).read_text()
    lo = re.search(r"#define FL_FDATA_LO\s+0x([0-9A-Fa-f]+)u", t)
    hi = re.search(r"#define FL_FDATA_HI\s+0x([0-9A-Fa-f]+)u", t)
    if not lo or not hi:
        raise SystemExit(f"{header}: no literal FL_FDATA_LO / FL_FDATA_HI")
    lo, hi = int(lo.group(1), 16), int(hi.group(1), 16)
    size = fdata_size(header)
    if size and (hi - lo != size or lo % 0x1000 or hi % 0x1000):
        raise SystemExit(f"FL_FDATA {lo:#x}-{hi:#x} is not FL_FDATA_SIZE {size:#x} of whole sectors")
    return (lo, hi) if size else (0, 0)


def fdata_size(header=None):
    """FL_FDATA_SIZE from firmware/hal/fm1_flash_map.h: the DNR3 region taken from the end of slot 3"""
    import re
    header = header or Path(__file__).resolve().parents[1] / "firmware" / "hal" / "fm1_flash_map.h"
    m = re.search(r"#define FL_FDATA_SIZE\s+0x([0-9A-Fa-f]+)u", Path(header).read_text())
    if not m:
        raise SystemExit(f"{header}: no FL_FDATA_SIZE")
    n = int(m.group(1), 16)
    if n % 0x1000 or n > 0x1E000 - 0x1000:
        raise SystemExit(f"FL_FDATA_SIZE {n:#x}: whole 4 KiB sectors, at most 0x1D000")
    return n


FDATA_SIZE = fdata_size()
FDATA_LO, FDATA_HI = fdata_region()
S1_SPLIT_MAP = ((0xC2000, 0x10000), (0xD6000, 0xD000), (0xB3000, 0x8000))
S1_SPLIT_TYPES = (104, 105)
S1_SPLIT_SIZES = (0x11000, 0x4000)
S1_SPLIT_SHA256 = "d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43"

def s1_split_images(pack):
    import hashlib
    if len(pack) != 85380 or hashlib.sha256(pack).hexdigest() != S1_SPLIT_SHA256:
        raise ValueError("not the authenticated 906-preset Synth One bank")
    h, t = S1_SPLIT_SIZES
    return pack[:h], pack[h:].ljust(t, b"\xff")

SLOTMAP = {"smk37": [(0xC2000, 0x14000), (0xD6000, 0x1E000), (0xB3000, 0x6000)],
           "fm1": [(0xA0000, 0x14000), (0xB4000, 0x14000)]}
# Complete maps the live installer pkHasSlotMap allow-list accepts (flash 0x9CF00, CRC required).
# Two-slot; older 44 KiB slot 3 at 0xB0000; current 32 KiB slot 3 at 0xB3000 after the shadows.
SLOTMAP_ALLOWED = (
    ((0xC2000, 0x14000), (0xD6000, 0x1E000)),
    ((0xC2000, 0x14000), (0xD6000, 0x1E000), (0xB0000, 0xB000)),
    ((0xC2000, 0x14000), (0xD6000, 0x1E000), (0xB3000, 0x8000)),
    ((0xC2000, 0x14000), (0xD6000, 0x0F000), (0xB3000, 0x8000)),  # old S1PK diagnostic packages
)
if FDATA_SIZE:
    # Slot 3 shortened by FL_FDATA (0xB9000-0xBB000, owner 2026-12-02 00:24 "Use slot 3 space").
    # The live installer's pkHasSlotMap allow-list (nightly repo) must list this same map before such a
    # package is published.
    if FDATA_LO + FDATA_SIZE != FDATA_HI or SLOTMAP["smk37"][2][0] + SLOTMAP["smk37"][2][1] != FDATA_LO:
        raise SystemExit("SMK slot 3 must end at FL_FDATA_LO")
    SLOTMAP_ALLOWED += (tuple(SLOTMAP["smk37"]),)
# Plain bytes after the encrypted cfg, scanned by the installers. SMK: just below 0x9D000.
# FM-1: in the gap at the end of the 0x93000 image. Older packages have no record and stay on the
# three-slot fallback.
SLOTMAP_OFF, FM1_SLOTMAP_OFF = 0x9CF00, 0x92F00
SLOTMAP_MAGIC = b"X0X-SLOTMAP-1\0\0\0"
# Immutable factory tables in the stock SMK app region after SDK config/EQ.
APP_FITTAB_OFF = 0x9BC00
APP_FITTAB_SIZE = SLOTMAP_OFF - APP_FITTAB_OFF


def slotmap_offset(board=None):
    return FM1_SLOTMAP_OFF if (board or BOARD) == "fm1" else SLOTMAP_OFF


def slotmap_blob(slots):
    """the slot map record: magic (16), u32 count, per slot u32 offset + u32 size, u32 CRC-32 of all before"""
    import zlib
    b = SLOTMAP_MAGIC + struct.pack("<I", len(slots)) + b"".join(struct.pack("<II", o, n) for o, n in slots)
    return b + struct.pack("<I", zlib.crc32(b))


def slotmap_of(logical):
    """the slot map in a package's logical image -> [(offset, size)], or None (no map: an older package)"""
    import zlib
    i = bytes(logical).find(SLOTMAP_MAGIC)
    if i < 0:
        return None
    n = struct.unpack_from("<I", logical, i + 16)[0]
    if n > 16:
        return None
    end = i + 20 + 8 * n
    if struct.unpack_from("<I", logical, end)[0] != zlib.crc32(bytes(logical[i:end])):
        return None
    return [struct.unpack_from("<II", logical, i + 20 + 8 * k) for k in range(n)]


def set_board(board):
    """select the flash layout of a board ("fm1" default, "smk37")"""
    global BOARD, FLASH_SIZE, APP_SLOT, APP_CODE_MAX
    if board not in BOARDS:
        raise SystemExit(f"fm1pkg_make: unknown board {board!r} (fm1, smk37)")
    BOARD = board
    FLASH_SIZE, APP_SLOT, _, APP_CODE_MAX = BOARDS[board]
KEY = 0x980F
# flash header: JieLi SDK defaults (burner_size 544, VID "0.01", flash_size 0xFF000,
# fs_ver 0x10, PID "AC791N_STORY"), plain, without its CRC
FLASH_HDR = bytes.fromhex("20022f104cc900f00f001010a4ff4e5d0b41e0cd781dc856417fb367cf9f")
UFW_CHIP = b"AC791N"
SDK = None


def _crc_table():
    t = []
    for i in range(256):
        c = i << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) if c & 0x8000 else (c << 1)
        t.append(c & 0xFFFF)
    return t


_T = _crc_table()


def crc16(data, crc=0):
    for b in data:
        crc = ((crc << 8) & 0xFFFF) ^ _T[((crc >> 8) ^ b) & 0xFF]
    return crc


def enc(buf, off, size, key=0xFFFF):
    """JieLi ENC stream cipher (in place)"""
    for i in range(size):
        buf[off + i] ^= key & 0xFF
        key = ((key << 1) ^ (0x1021 if key & 0x8000 else 0)) & 0xFFFF


def sfc(buf, off, size, base, key):
    """SFC cipher: ENC per 32-byte block, key mixed with the block address"""
    for i in range(0, size, 32):
        enc(buf, off + i, min(size - i, 32), key ^ ((off + i - base) >> 2))


def chipkey_decode(d):
    """chip key from the 32-byte isd_config blob"""
    thesum = sum(d[:16]) & 0xFF
    thesum = 0xAA if thesum >= 0xE0 else 0x55 if thesum <= 0x10 else thesum
    return sum(1 << i for i in range(16) if (d[16 + i] ^ d[15 - i]) < thesum)


def entry(dcrc, offset, size, flags, resvd, index, name, fill=0xFF):
    if isinstance(name, bytes):                     # 16 raw bytes: name + the packer's trailing fields
        nm = name
    else:
        nm = name.encode() + b"\0"
        nm = nm + bytes([fill]) * (16 - len(nm))
    body = struct.pack("<HIIBBH16s", dcrc, offset & 0xFFFFFFFF, size & 0xFFFFFFFF, flags, resvd, index, nm)
    return struct.pack("<H", crc16(body)) + body


def key_blob(key):
    """32 bytes that chipkey_decode() turns into `key` (+ CRC16)"""
    d = bytearray([0x10] * 16) + bytearray(16)        # sum 0 -> threshold 0x55
    for i in range(16):
        d[16 + i] = d[15 - i] ^ (0x00 if key >> i & 1 else 0xFF)
    assert chipkey_decode(bytes(d)) == key
    return bytes(d) + struct.pack("<H", crc16(d))


def sdk_file(rel):
    root = Path(SDK or os.environ.get("AC79_SDK", ""))
    path = root / "cpu" / "wl82" / "tools" / rel
    try:
        return path.read_bytes()
    except OSError as e:
        raise SystemExit(f"fm1pkg_make: {path}: {e.strerror}. Set AC79_SDK to a JieLi AC79 SDK checkout.")


def flash_image(app, key, app_fittab=None, *, app_tail=b""):
    spl = sdk_file("uboot.boot")                         # SDK SPL, BANKCB-encoded as in the SDK
    cfg_tool = sdk_file("cfg_tool.bin")
    eq = sdk_file("cfg/eq_cfg_hw.bin")
    isd = key_blob(key) + b"[FELUCCA]\r\n"
    f = bytearray(b"\xFF" * FLASH_SIZE)
    # ---- head
    spl_off = 0xA0
    isd_off = spl_off + len(spl)
    assert isd_off + len(isd) <= 0x4000
    f[spl_off:spl_off + len(spl)] = spl
    f[isd_off:isd_off + len(isd)] = isd
    top = (entry(crc16(spl), spl_off, len(spl), 0x00, 0x00, 0, "uboot.boot") +
           entry(crc16(isd), isd_off, len(isd), 0x02, 0x80, 0, "isd_config.ini") +
           entry(0xFFFF, 0x4000, 0xFFFFFFFF, 0x81, 0xFF, 0, "app_dir_head") +
           entry(0xFFFF, 0xFF000, 0x1000, 0x12, 0x01, 0xFFFF, "key_mac"))
    hdr = struct.pack("<H", crc16(FLASH_HDR)) + FLASH_HDR
    head = bytearray(hdr + top)
    for o in range(0, len(head), 32):                   # header and each JLFS entry: ENC 0xFFFF
        enc(head, o, 32)
    f[0:len(head)] = head
    # ---- app area (plain first, then SFC)
    if len(app) > APP_CODE_MAX:
        raise SystemExit(f"app is {len(app)} B, the app code area is {APP_CODE_MAX} B"
                         + (" (the Bluetooth block follows)" if APP_CODE_MAX < APP_SLOT else ""))
    if app_tail:
        tail = BLE_HI - 0x4120                 # app.bin starts at flash 0x4120
        if BOARD != "smk37" or tail < APP_CODE_MAX or len(app_tail) > APP_SLOT - tail:
            raise ValueError("app tail exceeds the SMK-37 space after the controller")
        app = app.ljust(tail, b"\xff") + app_tail
    app = app + b"\xFF" * (APP_SLOT - len(app))
    blk = 0x120 + APP_SLOT + len(cfg_tool)              # app_area_head block size
    area = bytearray(b"\xFF" * blk)
    area[0x120:0x120 + APP_SLOT] = app
    area[0x120 + APP_SLOT:blk] = cfg_tool
    ents = [entry(crc16(app), 0x120, APP_SLOT, 0x82, 0xFF, 0, "app.bin"),
            entry(crc16(cfg_tool), 0x120 + APP_SLOT, len(cfg_tool), 0x82, 0xFF, 0, "cfg_tool.bin"),
            # region descriptors; the bytes after the names are SDK packer fields (VM size, "CODE", "AUTO")
            *(entry(0xFFFF, o, FLASH_SIZE if sz is None else sz, fl, rs, ix, nm)
              for o, sz, fl, rs, ix, nm in REGIONS[BOARD])]
    area[32:32 + len(b"".join(ents))] = b"".join(ents)
    area[0:32] = entry(crc16(area[32:blk]), 0x02000120, blk, 0x83, 0xFF, 0, "app_area_head")
    # nested cfg directory right after the block: SDK default EQ table
    eq_e = entry(crc16(eq), 0x40, len(eq), 0x82, 0xFF, 1, "eq_cfg_hw.bin")
    cfg_body = eq_e + eq
    cfg = entry(crc16(cfg_body), 0x20, 0x20 + len(cfg_body), 0x83, 0xFF, 1, "cfg") + cfg_body
    region = bytearray(area + cfg)
    sfc(region, 0, len(region), 0, key)
    f[0x4000:0x4000 + len(region)] = region
    if BOARD in SLOTMAP:                                # plain, after the cfg: read by the installers only
        blob = slotmap_blob(SLOTMAP[BOARD])
        off = slotmap_offset()
        if 0x4000 + len(region) > off or off + len(blob) > FLASH_SIZE:
            raise SystemExit("fm1pkg_make: no room for the slot map after the cfg")
        f[off:off + len(blob)] = blob
    if app_fittab is not None:
        off = APP_FITTAB_OFF
        if (BOARD != "smk37" or len(app_fittab) != APP_FITTAB_SIZE
                or 0x4000 + len(region) > off or off + len(app_fittab) > slotmap_offset()):
            raise SystemExit("in-app FITTAB overlaps the stock image or slot map")
        fit = bytearray(app_fittab)
        sfc(fit, 0, len(fit), 0x4000 - off, key)
        f[off:off + len(fit)] = fit
    return bytes(f)


def valid_fdata(data, size=FDATA_SIZE):
    """The DNR3 Remote blob (fm1_flash_map.h FL_FDATA_DNR3, app.ld .dnr3) fills exactly its reserved
    partition: header {"DNR3", link id, trailer address, version 1} at FL_FDATA_LO, the code, the trailer
    {~"DNR3", the same id} inside the region, then an erased tail. Not a Synth One pack."""
    if not size or len(data) != size or len(data) < 24:
        return False
    base = 0x02000000 + FDATA_LO - 0x4000                  # FL_XIP(FL_FDATA_LO), from fm1_flash_map.h
    magic, lid, trailer, version = struct.unpack_from("<IIII", data, 0)
    end = trailer - base + 8
    if magic != 0x33524E44 or version != 1 or lid in (0, 0xFFFFFFFF) or trailer % 4 or not 24 <= end <= size:
        return False
    return struct.unpack_from("<II", data, end - 8) == (0xCCADB1BB, lid) and all(x == 0xff for x in data[end:])


def _hits_bank(lo, hi):
    """[lo, hi) touches a 906 bank extent (fm1_flash_map.h DNBOX_S1_906_BANK_HEAD/TAIL)"""
    return any(lo < b + n and b < hi for b, n in ((0xE3000, S1_SPLIT_SIZES[0]), (0xD2000, S1_SPLIT_SIZES[1])))


def bundled_breaks(images):
    """Exact five-BREAK payloads, consumed only by the verified browser path."""
    import hashlib
    accepted = ("77ae0a208740797b35f5a92164980e8a48b1529e5c003ff9e706481719500cf8",
                "5c87d668124fff63d092acb0493c94515a9010463c148c0fc9bf522bea0ee947")
    if tuple(hashlib.sha256(x).hexdigest() for x in images) != accepted:
        raise ValueError("requires the exact approved five BREAKs")
    return tuple(images)


def ufw(flash, ota, product, xdata=None, fittab=None, fdata=None, s1_split=None, break_images=None):
    """xdata: the SMK XDATA region (8 KiB, tools/build.py xdata_image) as a type-101 entry, that the
    update loader writes to flash 0xAD000 (loader/ldr_core.c ldr_xdata).
    fittab: the SMK FITTAB region (4 KiB, tools/build.py fittab_image) as a type-102 entry, that the
    update loader writes to flash 0xFE000 (ldr_fittab).
    fdata: the SMK FDATA region (FDATA_SIZE B, tools/build.py fdata_image: the DNR3 Remote code blob) as a
    type-103 entry, that the update loader writes to FL_FDATA, the end of sample slot 3 (ldr_fdata).
    None of them is part of flash.bin: a mask-ROM rescue of flash.bin and the stock vendor loader never
    touch them."""
    files = [(0, "flash.bin", flash), (100, "ota.bin", ota)]
    if xdata is not None:
        if len(xdata) != 0x2000:
            raise SystemExit(f"xdata is {len(xdata)} B, the region is 8192 B")
        files.append((101, "xdata.bin", xdata))
    if fittab is not None:
        if len(fittab) != 0x1000:
            raise SystemExit(f"fittab is {len(fittab)} B, the region is 4096 B")
        files.append((102, "fittab.bin", fittab))
    if fdata is not None:
        if not FDATA_SIZE or len(fdata) != FDATA_SIZE:
            raise SystemExit(f"fdata is {len(fdata)} B, the region (FL_FDATA_SIZE) is {FDATA_SIZE} B")
        files.append((103, "fdata.bin", fdata))
    if s1_split is not None:
        # FL_FDATA (0xB9000-0xBB000) no longer overlaps the bank extents (head 0xE3000-0xF4000, tail
        # 0xD2000-0xD6000), so a DNR3 type 103 of exactly FDATA_SIZE may accompany 104/105.
        if fdata is not None and (len(fdata) != FDATA_SIZE or not valid_fdata(fdata) or
                                  _hits_bank(FDATA_LO, FDATA_HI)):
            raise ValueError("906-preset bank: type 103 must be the exact FL_FDATA DNR3 region, clear of the bank")
        if slotmap_of(flash) != SLOTMAP["smk37"]:
            raise ValueError("906-preset bank requires the authorized SMK slot map")
        h, t = s1_split_images(s1_split)
        files.extend(((104, "s1-head.bin", h), (105, "s1-tail.bin", t)))
    if break_images is not None:
        if s1_split is None:
            raise ValueError("bundled BREAK images require the 906-preset layout")
        first, second = bundled_breaks(break_images)
        files.extend(((106, "break1.bin", first), (107, "break2.bin", second)))
    off, ents, data = 0x400, [], bytearray()
    for i, (typ, name, d) in enumerate(files):
        off = (off + 0xFF) & ~0xFF
        e = bytearray(0x50)
        struct.pack_into("<HHHHIII", e, 0, typ, i, crc16(d), 0, off, len(d), (len(d) + 31) & ~31)
        e[0x40:0x40 + len(name)] = name.encode()
        ents.append((e, off, d))
        off += len(d)
    total = off
    hdr = bytearray(0x40)
    struct.pack_into("<IH", hdr, 4, total, len(files))
    struct.pack_into("<HHH", hdr, 10, 0x0004, 0x0200, 0)     # header fields as written by the SDK packer
    hdr[16:16 + len(UFW_CHIP)] = UFW_CHIP
    lst = bytearray()
    for e, _, _ in ents:
        x = bytearray(e)
        enc(x, 0, 0x50)
        lst += x
    struct.pack_into("<H", hdr, 2, crc16(lst))
    struct.pack_into("<H", hdr, 0, crc16(hdr[2:0x40]))
    enc(hdr, 0, 0x40)
    logical = bytearray(b"\xFF" * total)
    logical[0:0x40] = hdr
    logical[0x40:0x40 + len(lst)] = lst
    for e, o, d in ents:
        logical[o:o + len(d)] = d
    # .fwsc: one marker byte after each of the first 20 0x2F-byte blocks (the identity)
    if len(product) > 20 or any((ord(c) + i + 1) & 0xFF == 0x7D for i, c in enumerate(product)):
        raise SystemExit(f"product {product!r}: at most 20 characters, none encoding to the unused marker")
    raw = bytearray()
    for i in range(20):
        ch = product[i] if i < len(product) else None
        m = (ord(ch) + i + 1) & 0xFF if ch else 0x7D
        raw += logical[i * 0x2F:(i + 1) * 0x2F] + bytes([m])
    raw += logical[20 * 0x2F:]
    return bytes(raw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app", type=Path)
    ap.add_argument("ota", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--board", choices=sorted(BOARDS), default="fm1")
    ap.add_argument("--product", help="package identity (default: FM-1_900; smk37: SMK-37 Pro_900)")
    ap.add_argument("--key", type=lambda s: int(s, 0), default=KEY)
    ap.add_argument("--sdk", type=Path, help="JieLi AC79 SDK checkout (default: $AC79_SDK)")
    ap.add_argument("--xdata", type=Path, help="SMK: the 8 KiB XDATA region image (build/<board>/xdata.img)")
    ap.add_argument("--fittab", type=Path, help="SMK: the 4 KiB FITTAB region image (build/<board>/fittab.img)")
    ap.add_argument("--fdata", type=Path, help="SMK: the FDATA region image (build/<board>/fdata.img)")
    ap.add_argument("--app-tail", type=Path, help="SMK: immutable constants after the Bluetooth block")
    a = ap.parse_args()
    global SDK
    SDK = a.sdk
    set_board(a.board)
    a.product = a.product or BOARDS[a.board][2]
    tail = a.app_tail.read_bytes() if a.app_tail else b""
    pkg = ufw(flash_image(a.app.read_bytes(), a.key, app_tail=tail), a.ota.read_bytes(), a.product,
              xdata=a.xdata.read_bytes() if a.xdata else None,
              fittab=a.fittab.read_bytes() if a.fittab else None,
              fdata=a.fdata.read_bytes() if a.fdata else None)
    a.out.write_bytes(pkg)
    print(f"package {a.out}: {len(pkg)} B, identity {a.product}, chip key {a.key:#06x}")


if __name__ == "__main__":
    main()
