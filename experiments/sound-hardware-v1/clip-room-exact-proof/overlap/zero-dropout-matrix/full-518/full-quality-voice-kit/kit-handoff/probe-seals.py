"""Interleaving model of private-plane seal vs ordered renderer commit.
Not the native timeout implementation and not a DSP comparison.
"""
from itertools import product

def run(n, fail, poll):
    # C0 computes the deterministic 808 prefix; its pre-prefix state exists
    # in the journal, not storing corrupted suffix writes in any prefix copy.
    d = [0, 0]
    bus = [0] * n
    out = [0] * n
    raw = [0, 0]
    stage = 0
    next_job = 0
    committed = [0, 0]
    def commit():
        nonlocal stage
        while stage < 2 and raw[stage]:
            if stage == 1:
                for i in range(n): bus[i] += out[i]
            committed[stage] += 1
            stage += 1
    for i in range(n):
        out[i] = 2 * i + 6  # original 808 prefix
        d[1] += 1
    t = 0
    def advance():
        nonlocal t
        t += 1
        if (poll >> (t % 16)) & 1:
            commit()
        return t == fail
    retired = False
    aborted = False
    for j in range(2):
        next_job = j
        for i in range(n):
            if j==0: bus[i] = 171 - i
            else: out[i] += i * 7 - 12
            d[j] += 1
            if advance():
                aborted = True
                break
        if aborted: break
        raw[j] = 1
        if advance():  # producer fault immediately after data seal
            aborted = True
            break
        next_job = j+1
        if advance(): # predecessor done but command not yet acknowledged
            aborted = True
            break
    retired = True
    assert retired
    commit()
    for j in range(next_job,2):
        if stage > j:
            continue
        d[j] = 0
        if j == 0:
            for i in range(n):
                bus[i] = 171-i
                d[0] += 1
        else:
            for i in range(n):
                out[i] = 2*i+6
                d[1] += 1
            for i in range(n):
                out[i] += i*7-12
                d[1] += 1
        raw[j] = 1
        commit()
    assert bus == [(171-i)+(2*i+6)+(i*7-12) for i in range(n)]
    assert d == [n,2*n] and committed == [1,1]

count=0
for n in (1,2,3,7,16,32,64,128,256):
    for f,p in product(range(2*n+5),(0,0xffff,0xaaaa,0x5555,0x0001,0x1000,0xf1e0,0x00fe)):
        run(n,f,p); count+=1
print(f"{count} abstract interleavings with partial plane writes, raw seals before/after retire, exactly-once mix and fallback")
