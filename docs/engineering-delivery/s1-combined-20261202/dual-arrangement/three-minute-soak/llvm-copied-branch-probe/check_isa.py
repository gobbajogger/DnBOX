"""Compare the narrow offline encoder to the separately pinned public ISA codec."""
import random
from disp import CALL, GOTO, LO, HI, decode, encode
from pi32v2isa import codec, table

t = table.load()
r = random.Random(0xD0B0)
for _ in range(20_000):
    n = 2 * r.randrange(LO // 2, HI // 2 + 1)
    pc = 0x02000100
    op = r.choice((CALL, GOTO))
    b = encode(op, pc, pc + 4 + n)
    ref, args = codec.decode(t, b)[:2]
    assert ref.id == ("call.l" if op == CALL else "goto.l")
    raw = args["n"]
    signed = (raw ^ (1 << 21)) - (1 << 21)
    assert 2 * signed == n
    assert decode(b, pc) == (op, pc + 4 + n)
print("20,000 independent ISA-decoder comparisons passed")
