# SPDX-License-Identifier: GPL-3.0-only
"""Offline-only split-bank recovery ticket feasibility experiment."""
import struct
from build import crc16
from lz4blk import decompress

CANARY = bytes.fromhex('1b62a19fbe1792166e277a50a77c9169f83efc2652ad4958b37c1742c729ddea')

def _decode(ota):
    if len(ota) < 73 or len(ota) > 0x4e20:
        raise ValueError("loader wrapper length")
    wanted, address = struct.unpack_from("<II", ota, 36)
    outer_start, outer_body = struct.unpack_from("<II", ota, 4)
    if (outer_start, outer_body, address) != (32, len(ota) - 32, 0x01c0a800):
        raise ValueError("loader wrapper format")
    if not 0 < wanted <= 0x14000 or ota[12] != 0x41:
        raise ValueError("loader image dimensions")
    out = bytearray()
    at = 64
    while at < len(ota):
        if at + 8 > len(ota):
            raise ValueError("short loader block header")
        c, d = struct.unpack_from("<II", ota, at)
        at += 8
        if not (0 < c <= 4096 and 0 < d <= 4096 and at+c <= len(ota)):
            raise ValueError("loader block dimensions")
        if at + c < len(ota) and d != 4096:
            raise ValueError("short non-final loader block")
        try:
            part = decompress(ota[at:at+c])
        except IndexError as exc:
            raise ValueError("bad loader block") from exc
        if len(part) != d:
            raise ValueError("loader block decoded length")
        out.extend(part)
        at += c
    if len(out) != wanted:
        raise ValueError("loader body length")
    return bytes(out)

def retag(ota, ticket):
    """Retag only the verified, terminal data field. No code bytes can change."""
    if len(ticket) != 32 or ticket == CANARY or not any(ticket):
        raise ValueError("invalid ticket")
    native = _decode(ota)
    if not native.endswith(CANARY) or not ota.endswith(CANARY) or ota.count(CANARY) != 1:
        raise ValueError("cannot prove literal ticket field")
    for off, body in [(0, ota[32:]), (32, native)]:
        if (struct.unpack_from("<HH", ota, off) !=
                (crc16(ota[off+2:off+32]), crc16(body))):
            raise ValueError("original loader checksum")
    out = bytearray(ota)
    out[-32:] = ticket
    decoded = _decode(out)
    if decoded != native[:-32] + ticket:
        raise ValueError("ticket changes loader code or data")
    for off, body in [(32, decoded), (0, None)]:
        struct.pack_into("<H", out, off+2, crc16(out[32:] if body is None else body))
        struct.pack_into("<H", out, off, crc16(out[off+2:off+32]))
    return bytes(out)

def stamp_fwsc(raw, ticket):
    """Construct a same-length transport image; preserve the downloaded original."""
    from fm1pkg_make import enc
    if len(raw) < 1024:
        raise ValueError("truncated package")
    logical = bytearray(b"".join(raw[i*48:i*48+47] for i in range(20)) + raw[960:])
    header = bytearray(logical[:64])
    enc(header, 0, len(header))
    header_crc, dir_crc, declared, count = struct.unpack_from("<HHIH", header)
    if declared != len(logical) or not 2 <= count <= 11 or crc16(header[2:]) != header_crc:
        raise ValueError("bad package header")
    direction = bytearray(logical[64:64+80*count])
    if crc16(direction) != dir_crc:
        raise ValueError("bad package table")
    metadata = []
    last = 64 + 80*count
    for i in range(count):
        e = bytearray(direction[i*80:(i+1)*80])
        enc(e, 0, len(e))
        kind, _, body_crc, _, off, sz = struct.unpack_from("<HHHHII", e)
        if off < last or sz == 0 or off+sz > len(logical):
            raise ValueError("invalid package entry")
        last = off+sz
        if kind == 100:
            if not e[64:].startswith(b"ota.bin\0") or crc16(logical[off:last]) != body_crc:
                raise ValueError("invalid loader entry")
            metadata.append((i, e, off, last))
    if len(metadata) != 1:
        raise ValueError("wrong number of loader entries")
    i, entry, off, end = metadata[0]
    tagged = retag(logical[off:end], ticket)
    logical[off:end] = tagged
    struct.pack_into("<H", entry, 4, crc16(tagged))
    enc(entry, 0, len(entry))
    direction[i*80:(i+1)*80] = entry
    logical[64:64+len(direction)] = direction
    struct.pack_into("<H", header, 2, crc16(direction))
    struct.pack_into("<H", header, 0, crc16(header[2:]))
    enc(header, 0, len(header))
    logical[:64] = header
    return b"".join(logical[i*47:(i+1)*47] + raw[i*48+47:i*48+48] for i in range(20)) + logical[940:]
