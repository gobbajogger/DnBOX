"""Model only: committed order, wrap, reset, and history replay; not a PCM/runtime test."""
from collections import deque

N=8
MASK=(1<<32)-1

def synth(data, at):
    v,lfo,rnd,digest=data
    lfo=(lfo+75)&255
    rnd=(1664525*rnd+1013904223)&MASK
    v=(9*v+2*lfo+(rnd>>11)+at)&MASK
    digest=(33*digest+v)&MASK
    return v,lfo,rnd,digest

def check(depth,max_len):
    states=aborts=wraps=0
    for length in range(1,max_len+1):
        seed=(length,42,84,0)
        audit=[seed]
        for i in range(length):
            audit.append(synth(audit[-1],i))
        replay={}
        for q in range(0,length,N):
            recovered=seed
            for i in range(q):
                recovered=synth(recovered,i)
            assert recovered==audit[q]
            replay[q]=recovered
        start=(0,0,0,(-1,)*depth)
        queue=deque([start])
        seen={start}
        def add(state):
            if state not in seen:
                seen.add(state)
                queue.append(state)
        while queue:
            q,release,ready,slots=queue.popleft()
            states+=1
            if q==length:
                assert ready==length
                # Lost terminal acknowledgement still commits exactly published
                # final state before retirement; no replay of delivered samples.
                assert audit[q]==audit[ready]
            elif q<ready:
                tile=q//N
                assert slots[tile&(depth-1)]==tile*N
                take=q if q%N==0 else release
                add((q+1,take,ready,slots))
            else:
                # No READY means this sample was not delivered, even when
                # computation for a new tile may have started.
                assert q%N==0 and replay[q]==audit[q]
                if q<length:
                    assert synth(replay[q],q)==audit[q+1]
                if q: aborts+=1
            if ready<length and ready-release<depth*N:
                tile=ready//N
                new_slots=list(slots)
                new_slots[tile&(depth-1)]=ready
                add((q,release,min(ready+N,length),tuple(new_slots)))
                wraps+=tile>=depth
    print(f'depth={depth} lengths=1..{max_len} states={states} nonempty-aborts={aborts} wraps={wraps}')

if __name__=='__main__':
    for depth in (2,8):
        check(depth,128)
        check(depth,256)
