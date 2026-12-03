#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments
"""Render the bitmap fonts to a C header (assets/fonts/):
  XS / S / B / M / L: Terminus 12, 16, 16 bold, 24 bold, 32 bold (BDF, SIL OFL 1.1); see SIZES. TTF fonts also work through render()
(anti-aliased, tabular figures via the OpenType `tnum` feature).

Glyph format: per glyph an advance width, a bitmap width and an offset; the
bitmap starts FONT_PAD pixels left of the pen position (room for side
bearings); rows top to bottom, 2 pixels per byte (high nibble first),
alpha 0..15. Each glyph's packed bytes use lossless PackBits: a control byte
0..127 introduces that many + 1 literal bytes; 128..255 repeats the following
byte (control & 127) + 1 times. Glyph metrics and all coverage values are unchanged.
"""
import sys
import zlib
from collections import Counter
from heapq import heapify, heappop, heappush
from pathlib import Path

XDATA_FONTS = ("S", "M", "XS", "B")   # bitmaps in the XDATA flash region, in blob order
XDATA_INDEX_FONTS = ("S", "B")
XDATA_BLOB_CAPACITY = 0x2000 - 16    # FL_XDATA_SIZE less the build identity header

from PIL import Image, ImageDraw, ImageFont, features as PILFeatures

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
# (name, file, px, scale, pixel, first, last): pixel fonts are rendered without
# anti-aliasing at their design size and enlarged by an integer factor
# X0X: six roles, T (the footer: capitals, digits), XS (grid labels, units, hints), S (body), B (headers, names, the selected
# row), M (knob values) and L (the big readout: numbers only, space to '9', to keep its size down). Each set gives them a face and a pixel size,
# chosen so the line height stays near the layout's 12 / 16 / 24 / 32. X0X_FONTSET picks one.
# A TTF entry "file.ttf@wght=600" sets a variable font's axis.
FONTSETS = {
    "terminus": [("T", "ter-u12n.bdf", 12, 1, True, 32, 95),
                 ("XS", "ter-u12n.bdf", 12, 1, True, 32, 126),
                 ("S", "ter-u16n.bdf", 16, 1, True, 32, 126),
                 ("B", "ter-u16b.bdf", 16, 1, True, 32, 126),
                 ("M", "ter-u24b.bdf", 24, 1, True, 32, 95),
                 ("L", "ter-u32b.bdf", 32, 1, True, 32, 57)],
    "barlow": [("T", "BarlowSemiCondensed-SemiBold.ttf", 10, 1, False, 32, 95),
               ("XS", "BarlowSemiCondensed-SemiBold.ttf", 12, 1, False, 32, 126),
               ("S", "BarlowSemiCondensed-Medium.ttf", 15, 1, False, 32, 126),
               ("B", "BarlowSemiCondensed-Bold.ttf", 15, 1, False, 32, 126),
               ("M", "BarlowSemiCondensed-SemiBold.ttf", 23, 1, False, 32, 95),
               ("L", "BarlowSemiCondensed-Bold.ttf", 31, 1, False, 32, 57)],
    "inter": [("T", "Inter[opsz,wght].ttf@wght=600", 9, 1, False, 32, 95),
              ("XS", "Inter[opsz,wght].ttf@wght=600", 11, 1, False, 32, 126),
              ("S", "Inter[opsz,wght].ttf@wght=500", 14, 1, False, 32, 126),
              ("B", "Inter[opsz,wght].ttf@wght=700", 14, 1, False, 32, 126),
              ("M", "Inter[opsz,wght].ttf@wght=650", 21, 1, False, 32, 95),
              ("L", "Inter[opsz,wght].ttf@wght=700", 29, 1, False, 32, 57)],
    "rajdhani": [("XS", "Rajdhani-Bold.ttf", 14, 1, False, 32, 126),
                 ("S", "Rajdhani-SemiBold.ttf", 17, 1, False, 32, 126),
                 ("B", "Rajdhani-Bold.ttf", 17, 1, False, 32, 126),
                 ("M", "Rajdhani-Bold.ttf", 26, 1, False, 32, 95),
                 ("L", "Rajdhani-Bold.ttf", 35, 1, False, 32, 95)],
    "chakra": [("XS", "ChakraPetch-SemiBold.ttf", 11, 1, False, 32, 126),
               ("S", "ChakraPetch-Medium.ttf", 14, 1, False, 32, 126),
               ("B", "ChakraPetch-Bold.ttf", 14, 1, False, 32, 126),
               ("M", "ChakraPetch-SemiBold.ttf", 21, 1, False, 32, 95),
               ("L", "ChakraPetch-Bold.ttf", 29, 1, False, 32, 95)],
}
import os  # noqa: E402
FONTSET = os.environ.get("X0X_FONTSET", "barlow")    # the others need X0X_FONT_DIRS (not in assets/)
FONTDIRS = [Path(p) for p in os.environ.get("X0X_FONT_DIRS", "").split(":") if p]
SIZES = FONTSETS[FONTSET]
PAD = 2


def upscale(px_, w, h, scale):
    """integer nearest-neighbour enlargement of a w x h glyph"""
    if scale == 1:
        return px_
    big = []
    for y in range(h):
        row = []
        for x in range(w):
            row += [px_[y * w + x]] * scale
        big += row * scale
    return big


def render_bdf(path, scale, first, last):
    """BDF bitmap font (Terminus 8x16): exact pixels, cell = the font bounding box."""
    lines = path.read_text(errors="replace").splitlines()
    fbb = next(l for l in lines if l.startswith("FONTBOUNDINGBOX")).split()
    cw, ch, fx, fy = int(fbb[1]), int(fbb[2]), int(fbb[3]), int(fbb[4])
    base = ch + fy                                     # rows above the baseline
    glyphs, i = {}, 0
    while i < len(lines):
        if lines[i].startswith("ENCODING"):
            code = int(lines[i].split()[1])
            j = i
            while not lines[j].startswith("BBX"):
                j += 1
            bw, bh, bx, by = map(int, lines[j].split()[1:5])
            dw = cw
            k = i
            while not lines[k].startswith("BITMAP"):
                if lines[k].startswith("DWIDTH"):
                    dw = int(lines[k].split()[1])
                k += 1
            rows = [int(r, 16) for r in lines[k + 1:k + 1 + bh]]
            nbits = ((bw + 7) // 8) * 8
            cell = [0] * (cw * ch)
            top = base - (by + bh)
            for r, bits in enumerate(rows):
                for c in range(bw):
                    if bits >> (nbits - 1 - c) & 1:
                        x, y = bx + c, top + r
                        if 0 <= x < cw and 0 <= y < ch:
                            cell[y * cw + x] = 15
            glyphs[code] = (dw, cell)
            i = k + bh
        i += 1
    if last >= 0xDC and 0xDC not in glyphs and ord("U") in glyphs:      # Ü for "HÜGELTON": U with dots on its top row
        dw, cell = glyphs[ord("U")]
        cell = cell[:]
        lit = [x for y in range(ch) for x in range(cw) if cell[y * cw + x]]
        if lit:
            top = min(y for y in range(ch) for x in range(cw) if cell[y * cw + x])
            for x in range(cw):
                cell[top * cw + x] = 15 if x in (min(lit), max(lit)) else 0
            for x in range(cw):
                cell[(top + 1) * cw + x] = 0
            glyphs[0xDC] = (dw, cell)
    missing = [chr(c) for c in range(first, min(last, 126) + 1) if c not in glyphs]
    if missing:
        print(f"font {path.name}: no glyph for {''.join(missing)!r} (drawn as '?')")
    out = []
    for c in range(first, last + 1):
        dw, cell = glyphs.get(c, glyphs[ord("?")])
        bw = cw + 2 * PAD                              # keep the PAD convention of the TTF path
        px_ = []
        for y in range(ch):
            px_ += [0] * PAD + cell[y * cw:(y + 1) * cw] + [0] * PAD
        out.append((dw * scale, bw * scale, upscale(px_, bw, ch, scale)))
    return ch * scale, out


def font_path(name):
    for d in [FONTS, *FONTDIRS]:
        if (d / name).exists():
            return d / name
    raise SystemExit(f"gen_font: {name} not in {FONTS} or X0X_FONT_DIRS")


def render(ttf, px, scale, pixel, first, last):
    if ttf.endswith(".bdf"):
        return render_bdf(font_path(ttf), scale, first, last)
    name, _, var = ttf.partition("@")
    font = ImageFont.truetype(str(font_path(name)), px)
    if var:                                            # a variable font: "wght=600"
        axes = dict(kv.split("=") for kv in var.split(","))
        names = [a["name"] if isinstance(a["name"], str) else a["name"].decode() for a in font.get_variation_axes()]
        font.set_variation_by_axes([float(axes.get(n.lower()[:4], axes.get(n, 0)) or a["default"])
                                    for n, a in zip(names, font.get_variation_axes())])
    # Pillow only accepts OpenType feature arguments when it was built with
    # libraqm. Keep the default tabular-number layout on lean macOS installs
    # too: center each proportional digit in the widest digit cell.
    raqm = PILFeatures.check("raqm")
    feats = ["tnum"] if not pixel and raqm else None
    tabular_width = (max(int(round(font.getlength(chr(c)))) for c in range(ord("0"), ord("9") + 1))
                     if not pixel and not raqm else None)
    asc, desc = font.getmetrics()
    top = max(0, font.getbbox("A8|(", features=feats)[1] - 1)
    h = asc + desc - top
    glyphs = []
    for c in range(first, last + 1):
        ch = chr(c)
        glyph_adv = int(round(font.getlength(ch, features=feats)))
        adv = tabular_width if tabular_width is not None and ch.isdigit() else glyph_adv
        bw = adv + 2 * PAD
        img = Image.new("L", (bw, asc + desc), 0)
        x = PAD + max(0, (adv - glyph_adv) // 2) if adv != glyph_adv else PAD
        ImageDraw.Draw(img).text((x, 0), ch, font=font, fill=255, features=feats)
        img = img.crop((0, top, bw, top + h))
        px_ = [(15 if v >= 128 else 0) if pixel else min(15, (v + 8) // 17) for v in img.tobytes()]
        glyphs.append((adv * scale, bw * scale, upscale(px_, bw, h, scale)))
    return h * scale, glyphs


# X0X: the characters a face is ever drawn with, where that is fewer than its range: the others are
# empty (no width, no bitmap). M shows knob values that are words (OFF, C#3, FWD, 1/16, LP 40%).
KEEP = {"M": " #%+-./0123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZ"}
# DnBOX keeps lowercase n in its wordmark, alongside the firmware units: Hz dB k ms bpm bar st x.
# In XS, S and B every other lower-case letter (and `{|}~) draws with the upper-case bitmap and width,
# as gfx.c glyph() does for a face without lower case. Identical bitmaps are stored once.
LOWER_KEEP = set("abdkmnprstxz")
LOWER_FOLD = {"XS", "S", "B"}


def pack_glyph(raw):
    """Bounded byte runs, independently decodable at every glyph offset."""
    out, i = [], 0
    while i < len(raw):
        run = 1
        while i + run < len(raw) and run < 128 and raw[i + run] == raw[i]:
            run += 1
        if run >= 3:
            out.extend((127 + run, raw[i]))
            i += run
            continue
        start = i
        i += run
        while i < len(raw) and i - start < 128:
            run = 1
            while i + run < len(raw) and run < 128 and raw[i + run] == raw[i]:
                run += 1
            if run >= 3:
                break
            i += min(run, 128 - (i - start))
        out.extend((i - start - 1, *raw[start:i]))
    return out


def pack_glyph_lz(raw):
    """Shortest per-glyph byte stream with a bounded 255-byte lookback.

    Tokens 0..127 contain 1..128 literal bytes. Tokens 128..255 contain
    3..130 bytes copied from the following nonzero byte distance. Overlap
    is allowed (including distance one runs). No cross-glyph state.
    """
    n = len(raw)
    cost, choice = [0] * (n + 1), [None] * n
    for i in range(n - 1, -1, -1):
        best = min((1 + k + cost[i + k], (0, k))
                   for k in range(1, min(128, n - i) + 1))
        for distance in range(1, min(i, 255) + 1):
            k = 0
            while k < min(130, n - i) and raw[i + k] == raw[i + k - distance]:
                k += 1
            for length in range(3, k + 1):
                best = min(best, (2 + cost[i + length], (distance, length)))
        cost[i], choice[i] = best
    out, i = [], 0
    while i < n:
        distance, length = choice[i]
        out.extend((128 + length - 3, distance) if distance
                   else (length - 1, *raw[i:i + length]))
        i += length
    return out


def crop_glyph(pixels, width, height):
    """Omit transparent borders only; keep original advances and bitmap metrics.

    Return exact positioned alpha nibbles. Empty glyphs use a zero rectangle.
    """
    hits = [(x, y) for y in range(height) for x in range(width)
            if pixels[y * width + x]]
    if not hits:
        return (0, 0, 0, 0), []
    x0, y0 = min(x for x, y in hits), min(y for x, y in hits)
    w = max(x for x, y in hits) + 1 - x0
    h = max(y for x, y in hits) + 1 - y0
    assert all(0 <= v < 64 for v in (x0, y0, w, h))
    return (x0, y0, w, h), [pixels[y * width + x0:y * width + x0 + w] for y in range(y0, y0 + h)]

def pack_cropped_glyph(pixels, width, height):
    coords, rows = crop_glyph(pixels, width, height)
    raw = [(row[x] << 4) | (row + [0])[x + 1] for row in rows for x in range(0, len(row), 2)]
    rectangle = sum(v << (i * 6) for i, v in enumerate(coords))
    return [*rectangle.to_bytes(3, "little"), *pack_glyph_lz(raw)]

def up_context(rows):
    for j, row in enumerate(rows):
        for i, alpha in enumerate(row):
            yield (rows[j-1][i] if j else 0), alpha

def alpha_models(fonts):
    freqs = [Counter({v: 0 for v in range(16)}) for _ in range(16)]
    for name, h, glyphs in fonts:
        if name == "L":  # This face is unlinked on stock; model still encodes all 16 symbols.
            continue
        for bw, pix in {(bw, tuple(g)) for _, bw, g in glyphs}:
            for up, v in up_context(crop_glyph(pix, bw, h)[1]):
                freqs[up][v] += 1
    models = []
    for freq in freqs:
        q = [(n, (v,)) for v, n in freq.items()]
        heapify(q)
        lengths = Counter()
        while len(q) > 1:
            a, left = heappop(q); b, right = heappop(q)
            lengths.update(left + right)
            heappush(q, (a + b, left + right))
        order = sorted(lengths, key=lambda v: (lengths[v], v))
        code, prev, mapping = 0, 0, {}
        for v in order:
            n = lengths[v]
            code <<= n - prev
            mapping[v] = code, n
            code += 1; prev = n
        assert max(lengths.values()) <= 7
        counts = [sum(lengths[v] == i for v in order) for i in range(1, 8)]
        combined = [(order[i] << 4) | order[i + 1] for i in range(0, 16, 2)]
        models.append((mapping, counts + combined))
    return models

def pack_cropped_alpha(pixels, width, height, models):
    (x, y, w, h), rows = crop_glyph(pixels, width, height)
    assert w <= 32
    if x < 4 and y < 16 and w < 32 and h < 32:
        rectangle = x | (y << 2) | (w << 6) | (h << 11)
    else:
        rectangle = 65535
    if rectangle == 65535:
        extended = x | (y << 6) | (w << 12) | (h << 18)
        prefix = [255, 255, *extended.to_bytes(3, "little")]
    else:
        prefix = list(rectangle.to_bytes(2, "little"))
    bits = used = 0
    for up, v in up_context(rows):
        code, n = models[up][0][v]
        bits = (bits << n) | code; used += n
        if used >= 8:
            used -= 8
            prefix.append(bits >> used)
            bits &= (1 << used) - 1
    if used:
        prefix.append(bits << (8-used))
    return prefix


def glyph_index16(offsets, advances):
    """Return lossless index words, or None when legacy tables are required."""
    assert len(offsets) == len(advances)
    if not all(0 <= offset <= 2047 and 0 <= advance <= 31
               for offset, advance in zip(offsets, advances)):
        return None
    return [offset | (advance << 11) for offset, advance in zip(offsets, advances)]


def main(out, compressed=True, codec=None):
    codec = codec or ("crop-alpha" if FONTSET == "barlow" else "crop-lz")
    assert codec in ("crop-alpha", "crop-lz", "packbits")
    if not PILFeatures.check("raqm"):
        print("font renderer: Pillow has no libraqm; using centered tabular-digit metrics")
    lines = [f"/* generated by tools/gen_font.py: font set {FONTSET} */",
             "#pragma once", "#include <stdint.h>", f"#define FONT_PAD {PAD}  /* x scale for L, see below */", ""]
    if compressed:
        lines.append({"crop-alpha": "#define FONT_ALPHA_CROP 1", "crop-lz": "#define FONT_LZ_CROP 1",
                      "packbits": "#define FONT_PACKBITS 1"}[codec])
    configs = []
    roles = []
    for name, ttf, px, scale, pixel, first, last in SIZES:
        h, glyphs = render(ttf, px, scale, pixel, first, last)
        if name in KEEP:
            glyphs = [g if chr(first + i) in KEEP[name] else (0, 0, []) for i, g in enumerate(glyphs)]
        if name in LOWER_FOLD:
            fold = {"`": "?", "{": "?", "|": "?", "}": "?", "~": "?"}
            glyphs = [glyphs[ord(fold.get(chr(first + i), chr(first + i).upper())) - first]
                      if (chr(first + i).islower() and chr(first + i) not in LOWER_KEEP) or chr(first + i) in fold
                      else g for i, g in enumerate(glyphs)]
        configs.append((name, ttf, px, scale, first, last, h, glyphs))
    models = None
    if compressed and codec == "crop-alpha":
        models = alpha_models((name, h, glyphs) for name, _, _, _, _, _, h, glyphs in configs)
        prefixes, subtables = [], []
        for mapping, _ in models:
            direct = [0] * 128
            for value, (code, length) in mapping.items():
                for suffix in range(1 << (7-length)):
                    direct[(code << (7-length)) | suffix] = (length << 4) | value
            prefix = []
            for i in range(16):
                sub = direct[i*8:(i+1)*8]
                if sub[0] >> 4 <= 4:
                    assert len(set(sub)) == 1
                    prefix.append(sub[0])
                else:
                    if sub not in subtables:
                        subtables.append(sub)
                    prefix.append(128 | subtables.index(sub))
            prefixes.append(prefix)
        assert len(subtables) < 128
        # A four-bit prefix can lead to two, four, or eight distinct suffix
        # positions. Length-five leaves need only their two alpha nibbles.
        groups = {2: [], 4: [], 8: []}
        for index, table in enumerate(subtables):
            for width in groups:
                stride = 8 // width
                if all(table[i] == table[(i // stride) * stride] for i in range(8)):
                    break
            values = table[::stride]
            if width == 2:
                assert all(value >> 4 == 5 for value in values)
                values = [(values[0] & 15) << 4 | (values[1] & 15)]
            groups[width].append((index, values))
        ordered = [index for tables in groups.values() for index, _ in tables]
        codes = {index: 128 | new for new, index in enumerate(ordered)}
        prefixes = [[codes[entry & 127] if entry & 128 else entry for entry in row] for row in prefixes]
        five = len(groups[2])
        lines += [f"#define FONT_ALPHA_SUB5_COUNT {five}u",
                  f"#define FONT_ALPHA_SUB6_END {five + len(groups[4])}u"]
        if all(len(set(row[:4])) == 1 and row[4] == row[5] for row in prefixes):
            lines.append("#define FONT_ALPHA_PREFIX_COMPACT 1")
            tables = [("FONT_ALPHA_PREFIX", [[row[0], row[4], *row[6:]] for row in prefixes], 12)]
        else:
            tables = [("FONT_ALPHA_PREFIX", prefixes, 16)]
        tables += [(f"FONT_ALPHA_SUB{length}", [row for _, row in groups[size]] or [[0] * width], width)
                   for length, size, width in ((5, 2, 1), (6, 4, 4), (7, 8, 8))]
        for cname, table, width in tables:
            if cname == "FONT_ALPHA_SUB7" and len(table) == 1:
                lines += ["#if X0X_FITTAB_IN_APP && X0X_S1C && X0X_SYNTHONE_PATCH",
                          '__attribute__((section(".app_tail.font_alpha")))', "#endif"]
            lines.append(f"static const uint8_t {cname}[{len(table)}][{width}] = {{")
            for row in table:
                lines.append("    {" + ", ".join(map(str, row)) + "},")
            lines.append("};")
    for name, ttf, px, scale, first, last, h, glyphs in configs:
        data, offs, seen = [], [], {}
        for adv, bw, g in glyphs:
            key = (bw, tuple(g))
            if key in seen:                                # the same bitmap: store it once
                offs.append(seen[key])
                continue
            seen[key] = len(data)
            offs.append(len(data))
            raw = []
            for y in range(h):
                row = g[y * bw:(y + 1) * bw] + [0]
                for x in range(0, bw, 2):
                    raw.append((row[x] << 4) | row[x + 1])
            data.extend(pack_cropped_alpha(g, bw, h, models) if models is not None
                        else pack_cropped_glyph(g, bw, h) if compressed and codec == "crop-lz"
                        else pack_glyph(raw) if compressed else raw)
        if models is not None:
            data.append(0)  # bounded seven-bit lookahead at the final glyph
        roles.append((name, ttf, px, h, scale, first, last, glyphs, data, offs))
    packed_indexes = {
        role[0]: glyph_index16(role[-1], [a for a, _, _ in role[-3]]) for role in roles
    }
    pack_index = compressed and all(index is not None for index in packed_indexes.values())
    if pack_index:
        lines.append("#define FONT_INDEX16 1")
    # XDATA holds the bitmaps and any indexes that fit after them. The
    # fallback face T never depends on this region (gfx.c font_live).
    xdata = [r for n in XDATA_FONTS for r in roles if r[0] == n] if all(
        any(r[0] == n for r in roles) for n in XDATA_FONTS) else []
    xdata_indexes = {}
    if xdata:
        bitmaps = b"".join(bytes(r[8]) for r in xdata)
        if pack_index and codec == "crop-alpha":
            indexes = {name: packed_indexes[name] for name in XDATA_INDEX_FONTS}
            aligned = bitmaps.ljust(len(bitmaps) + (len(bitmaps) & 1), b"\0")
            if len(aligned) + 2 * sum(map(len, indexes.values())) <= XDATA_BLOB_CAPACITY:
                bitmaps, xdata_indexes = aligned, indexes
        blob = bitmaps + b"".join(word.to_bytes(2, "little") for index in xdata_indexes.values() for word in index)
        lines += ["#ifndef FONT_XDATA_SECTION", "#define FONT_XDATA_SECTION", "#endif",
                  f"#define FONT_XDATA_LEN {len(blob)}u",
                  f"#define FONT_XDATA_CRC32 0x{zlib.crc32(blob):08X}u"]
        if xdata_indexes:
            lines += ["static const struct {", f"    uint8_t bitmaps[{len(bitmaps)}];"]
            for name, index in xdata_indexes.items():
                lines.append(f"    uint16_t index_{name}[{len(index)}];")
            lines += ["} FONT_XDATA_STORAGE FONT_XDATA_SECTION = {", "    .bitmaps = {"]
        else:
            lines.append(f"static const uint8_t FONT_XDATA_BLOB[{len(blob)}] FONT_XDATA_SECTION = {{")
        for i in range(0, len(bitmaps), 24):
            indent = "        " if xdata_indexes else "    "
            lines.append(indent + ", ".join(f"0x{b:02x}" for b in bitmaps[i:i + 24]) + ",")
        if xdata_indexes:
            lines.append("    },")
            for name, index in xdata_indexes.items():
                lines.append(f"    .index_{name} = {{ " + ", ".join(map(str, index)) + " },")
        lines.append("};")
        if xdata_indexes:
            lines += ["#define FONT_XDATA_BLOB ((const uint8_t *)&FONT_XDATA_STORAGE)",
                      '_Static_assert(sizeof(FONT_XDATA_STORAGE) == FONT_XDATA_LEN, "XDATA layout");']
        at = 0
        for r in xdata:
            lines.append(f"#define FONT_{r[0]}_DATA (FONT_XDATA_BLOB + {at})")
            at += len(r[8])
    for name, ttf, px, h, scale, first, last, glyphs, data, offs in roles:
        assert len(data) < 65536
        if not any(r[0] == name for r in xdata):
            lines.append(f"static const uint8_t FONT_{name}_DATA[{len(data)}] = {{")
            for i in range(0, len(data), 24):
                lines.append("    " + ", ".join(f"0x{b:02x}" for b in data[i:i + 24]) + ",")
            lines.append("};")
        advances = [a for a, _, _ in glyphs]
        advance_table = f"FONT_{name}_ADV"
        if pack_index:
            # Eleven exact offset bits plus the original five-bit advance.
            offs = packed_indexes[name]
            advance_table = "0"  # advance is in the same index word
        else:
            lines.append(f"static const uint8_t {advance_table}[{len(advances)}] = {{" +
                         ", ".join(map(str, advances)) + "};")
        if name in xdata_indexes:
            lines.append(f"#define FONT_{name}_OFF (FONT_XDATA_STORAGE.index_{name})")
        else:
            if name == "M":
                lines += ["#if X0X_FITTAB_IN_APP && X0X_S1C && X0X_SYNTHONE_PATCH",
                          '__attribute__((section(".app_tail.font_index")))', "#endif"]
            lines.append(f"static const uint16_t FONT_{name}_OFF[{len(offs)}] = {{" + ", ".join(map(str, offs)) + "};")
        # A packed font may omit a redundant width array, never its metrics.
        # Some BDF/custom faces have independent advances: retain their table.
        derived_bw = compressed and codec in ("crop-alpha", "crop-lz") and all(
            b == (a + 2 * PAD * scale if a else 0) for a, b, _ in glyphs)
        if not derived_bw:
            lines.append(f"static const uint8_t FONT_{name}_BW[{len(glyphs)}] = {{" +
                         ", ".join(str(b) for _, b, _ in glyphs) + "};")
        width_table = "0" if derived_bw else f"FONT_{name}_BW"
        # Match the UI's half-coverage cap-line rule on the source raster.
        # Numeric faces use zero, since they have no capital H.
        metric_char = 'H' if first <= ord('H') <= last else '0'
        _, metric_width, metric_pixels = glyphs[ord(metric_char) - first]
        ink_rows = [y for y in range(h)
                    if any(a >= 8 for a in metric_pixels[y * metric_width:(y + 1) * metric_width])]
        cap_top, cap_bottom = (ink_rows[0], ink_rows[-1]) if ink_rows else (0, 0)
        lines.append(f"static const felucca_font_t FONT_{name} = {{ {h}, {PAD * scale}, {first}, {last}, "
                     f"{advance_table}, {width_table}, FONT_{name}_OFF, FONT_{name}_DATA, {{ {cap_top}, {cap_bottom} }} }};")
        lines.append("")
        print(f"font {name}: {ttf} {px}px h {h}, digit adv {glyphs[ord('0') - first][0]}, {len(data)} B")
    print(f"font set {FONTSET}: {sum(len(role[8]) for role in roles)} B of bitmaps")
    Path(out).write_text("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
