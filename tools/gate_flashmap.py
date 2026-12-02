#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the SMK-37 flash map in firmware/hal/fm1_flash_map.h (read only).

The check finds overlaps between the regions of the BOARD_SMK37 map.
It also compares the map with the layout that the owner approved (a65 and later):
one Bluetooth block of 64 KiB at 0x8B000, the store at 0x9D000-0xAFFFF (with the owner tag at 0xAF000),
the 44 KiB VM spare at 0xB0000-0xBAFFF (sector-0 shadows, sample slot 3 from 0xB3000, then FL_FDATA), no piece 2 (FL_CTL2) and no FL_BOND.
The owner tag (ST_OWNER_SECTOR in firmware/src/storage.c) must be at 0xAF000, in the last sector of the store.
XDATA (FL_XDATA, the font bitmaps the update loader installs) must be exactly 0xAD000-0xAEFFF, between the boot
screens and the owner tag, and the owner check's foreign-store clear (ST_CLEAR_HI) must stop at its start.
FITTAB (FL_FITTAB, the Synth One option-B fit table the update loader installs) must be exactly 0xFE000-0xFEFFF,
the 4 KiB spare between stock USR and key_mac (FL_KEYMAC_LO 0xFF000), and the loader allow-list may cover only
that one sector above USR (never 0xFF000 or above).
  tools/gate_flashmap.py firmware/hal/fm1_flash_map.h [firmware/src/storage.c]
The last line is "flashmap: PASS" or "flashmap: FAIL <reason>". The exit code is 0 or 1."""
import os
import re
import sys

src = open(sys.argv[1]).read()
start = src.index("#if BOARD_SMK37")
smk = src[start:src.index("#else", src.index("FL_GUARD", start))]
d = {k: int(v, 16) for k, v in re.findall(r"#define (FL_\w+)\s+0x([0-9A-Fa-f]+)u", smk)}
errors = []
regions = [("head", 0, d["FL_HEAD_HI"]), ("app code", 0x4120, d["FL_BLE_LO"]),
           ("Bluetooth block", d["FL_BLE_LO"], d["FL_BLE_HI"]), ("app slot end and cfg", d["FL_BLE_HI"], d["FL_APP_HI"]),
           ("OTA", d["FL_OTA_LO"], d["FL_OTA_HI"]), ("BTIF and USRTRIM", d["FL_CAL_LO"], d["FL_CAL_HI"]),
           ("USR", d["FL_USRRES_LO"], d["FL_USRRES_HI"]),
           ("key_mac", d["FL_KEYMAC_LO"], 0x100000)]
# FITTAB: the 4 KiB spare 0xFE000-0xFEFFF, installed with the image, never a store write
if "FL_FITTAB_LO" in d and "FL_FITTAB_HI" in d:
    regions += [("FITTAB (Synth One B fit table)", d["FL_FITTAB_LO"], d["FL_FITTAB_HI"])]
    if (d["FL_FITTAB_LO"], d["FL_FITTAB_HI"]) != (0xFE000, 0xFF000):
        errors.append(f"FL_FITTAB is {d['FL_FITTAB_LO']:#x}-{d['FL_FITTAB_HI']:#x}, expected 0xfe000-0xff000")
    if d.get("FL_KEYMAC_LO") != 0xFF000:
        errors.append(f"FL_KEYMAC_LO is {d.get('FL_KEYMAC_LO', 0):#x}, expected 0xff000")
    if d["FL_FITTAB_LO"] != d["FL_USRRES_HI"] or d["FL_FITTAB_HI"] != d["FL_KEYMAC_LO"]:
        errors.append("FL_FITTAB must sit exactly between USR and key_mac")
    if "FL_IN(off, n, FL_FITTAB_LO, FL_FITTAB_HI)" not in smk:
        errors.append("FL_LDR_RANGE_OK does not allow the FITTAB sector")
else:
    errors.append("no FL_FITTAB_LO / FL_FITTAB_HI")
# the store, less XDATA (0xAD000-0xAEFFF, installed with the image, never a store write)
if "FL_XDATA_LO" in d and "FL_XDATA_HI" in d:
    regions += [("store objects and boot screens", d["FL_DATA_LO"], d["FL_XDATA_LO"]),
                ("XDATA (font bitmaps)", d["FL_XDATA_LO"], d["FL_XDATA_HI"]),
                ("store owner tag", d["FL_XDATA_HI"], d["FL_DATA_HI"])]
    if (d["FL_XDATA_LO"], d["FL_XDATA_HI"]) != (0xAD000, 0xAF000):
        errors.append(f"FL_XDATA is {d['FL_XDATA_LO']:#x}-{d['FL_XDATA_HI']:#x}, expected 0xad000-0xaf000")
    if "FL_IN(off, n, FL_DATA_LO, FL_XDATA_LO) || FL_IN(off, n, FL_XDATA_HI, FL_DATA_HI)" not in smk:
        errors.append("FL_STORE_OK does not leave XDATA out of the store")
else:
    regions += [("store", d["FL_DATA_LO"], d["FL_DATA_HI"])]
    errors.append("no FL_XDATA_LO / FL_XDATA_HI")
# FL_FDATA (the DNR3 Remote code; owner 2026-12-02 00:24 "Use slot 3 space"): the top FL_FDATA_SIZE bytes
# of the VM spare FL_SMPV, cut from the end of slot 3 (FL_FDATA_LO / FL_FDATA_HI, literal in the header).
# Slots 1, 2 and 3 keep their start offsets; slots 1 (80 KiB) and 2 (120 KiB) keep their full sizes.
fdata = d.get("FL_FDATA_SIZE")
if fdata is None:
    errors.append("no FL_FDATA_SIZE")
    fdata = 0
fdata_lo, fdata_hi = d.get("FL_FDATA_LO", d["FL_SMPV_HI"]), d.get("FL_FDATA_HI", d["FL_SMPV_HI"])
if fdata % 0x1000 or fdata_hi - fdata_lo != fdata or fdata_hi != d["FL_SMPV_HI"] or fdata_lo < 0xB3000 + 0x1000:
    errors.append(f"FL_FDATA {fdata_lo:#x}-{fdata_hi:#x} ({fdata:#x}) is not whole sectors at the end of FL_SMPV "
                  "leaving slot 3 at least 4 KiB")
slot1 = (d["FL_SMP_LO"], d["FL_SMP_LO"] + 0x14000)
slot2 = (slot1[1], d["FL_SMP_HI"])
regions += [("sample slot 1", *slot1), ("sample slot 2", *slot2),
            ("slot shadows and sample slot 3", d["FL_SMPV_LO"], fdata_lo)]
if fdata:
    regions += [("DNR3 Remote code (FL_FDATA)", fdata_lo, fdata_hi)]
    if "(FL_FDATA_SIZE && FL_IN(off, n, FL_FDATA_LO, FL_FDATA_HI))" not in smk:
        errors.append("FL_LDR_RANGE_OK does not allow FL_FDATA (the loader installs the DNR3 blob there)")
    if "FL_IN(off, n, FL_SMPV_LO, FL_FDATA_LO)" not in smk:
        errors.append("FL_STORE_OK does not stop slot 3 at FL_FDATA")
if (slot1[0], slot2[0]) != (0xC2000, 0xD6000):
    errors.append("sample slots 1/2 moved: they must stay at 0xC2000 / 0xD6000")
if "FL_CTL2_LO" in d:
    regions += [("piece 2", d["FL_CTL2_LO"], d["FL_CTL2_HI"])]
    errors.append("piece 2 (FL_CTL2) exists")
if "FL_BOND_LO" in d:
    regions += [("bonds", d["FL_BOND_LO"], d["FL_BOND_HI"])]
    errors.append("FL_BOND exists")
regions.sort(key=lambda r: (r[1], r[2]))
for name, lo, hi in regions:
    print(f"  {lo:#08x}-{hi - 1:#08x} {(hi - lo) // 1024:4d} KiB  {name}")
for a, b in zip(regions, regions[1:]):
    if a[2] > b[1]:
        errors.append(f"overlap {a[0]} / {b[0]}")
expect = {"FL_BLE_LO": 0x8B000, "FL_BLE_HI": 0x9B000, "FL_DATA_LO": 0x9D000, "FL_DATA_HI": 0xB0000,
          "FL_SMPV_LO": 0xB0000, "FL_SMPV_HI": 0xBB000}
for k, v in expect.items():
    if d.get(k) != v:
        errors.append(f"{k} is {d.get(k, 0):#x}, expected {v:#x}")
st_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(sys.argv[1]), "..", "src", "storage.c")
st_src = open(st_path).read() if os.path.exists(st_path) else ""
m = re.search(r"#define ST_OWNER_SECTOR\s+0x([0-9A-Fa-f]+)u?", st_src)
c = re.search(r"#define ST_CLEAR_HI\s+0x([0-9A-Fa-f]+)u?", st_src)
if not c or int(c.group(1), 16) != d.get("FL_XDATA_LO"):
    errors.append(f"ST_CLEAR_HI in {st_path} is not FL_XDATA_LO: the owner check would erase XDATA")
if not m:
    errors.append(f"no ST_OWNER_SECTOR in {st_path}")
else:
    owner = int(m.group(1), 16)
    print(f"owner tag (ST_OWNER_SECTOR): {owner:#x}")
    if owner != 0xAF000:
        errors.append(f"ST_OWNER_SECTOR is {owner:#x}, expected 0xaf000")
    if not (d["FL_DATA_LO"] <= owner and owner + 0x1000 <= d["FL_DATA_HI"]):
        errors.append(f"ST_OWNER_SECTOR {owner:#x} is not in the store")
print(f"sample slot 2: {slot2[0]:#x}-{slot2[1] - 1:#x}, {(slot2[1] - slot2[0]) // 1024} KiB; "
      f"sample slot 3: 0xb3000-{fdata_lo - 1:#x}, {(fdata_lo - 0xB3000) // 1024} KiB; "
      f"DNR3 FL_FDATA: {fdata // 1024} KiB" + (f" at {fdata_lo:#x}-{fdata_hi - 1:#x}" if fdata else ""))
print(f"VM spare: {d['FL_SMPV_LO']:#x}-{d['FL_SMPV_HI'] - 1:#x}, {(d['FL_SMPV_HI'] - d['FL_SMPV_LO']) // 1024} KiB")
print("flashmap: PASS" if not errors else "flashmap: FAIL " + "; ".join(errors))
sys.exit(1 if errors else 0)
