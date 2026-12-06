"""Offline PI32v2 call/goto.l displacement test for a dual-address code image."""
import struct

CALL, GOTO = 0xEA80, 0xEAC0
MASK = 0xFFC0
LO, HI = -(1 << 22), (1 << 22) - 2

def decode(encoded, pc):
    first, second = struct.unpack("<HH", encoded)
    if pc & 1 or first & MASK not in (CALL, GOTO):
        raise ValueError("not aligned call/goto.l")
    n = ((first & 63) << 16) | second
    if n & (1 << 21):
        n -= 1 << 22
    return first & MASK, pc + 4 + 2 * n

def encode(opcode, pc, destination):
    n = destination - (pc + 4)
    if opcode not in (CALL, GOTO) or (pc | destination) & 1 or not LO <= n <= HI:
        raise ValueError("unsupported or out-of-range direct transfer")
    u = (n // 2) & ((1 << 22) - 1)
    return struct.pack("<HH", opcode | (u >> 16), u & 0xffff)

def relocate(encoded, loadpc, runpc, expected, destination):
    opcode, linked = decode(encoded, loadpc)
    if linked != expected:
        raise ValueError("unexpected release instruction or destination")
    return encode(opcode, runpc, destination)
