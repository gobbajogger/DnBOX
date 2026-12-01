"""Raw input words for linked phaser and stage cosine. Active inputs have defined reductions."""
from vectors import bits

def cosine_inputs():
    edge_low,edge_high=0x3c800000,0x3f800000
    words={0,0x80000000,1,0x80000001,0x007fffff,0x807fffff,0x00800000}
    for edge in (edge_low,edge_high,bits(.125),bits(.5),bits(3.1415927),bits(6.2831855)):
        for offset in range(-6,7):words.update((edge+offset,(edge+offset)|0x80000000))
    x=0x7c57ed13
    for _ in range(4096):
        x=(1664525*x+1013904223)&0xffffffff
        words.add(edge_low+x%(edge_high-edge_low+1))
        words.add(0x3f800001+x%(bits(128)-0x3f800001))
        words.add(0x80000000|(x%bits(128)))
    return sorted(words)

def phaser_frames():
    # flags: initialize recurrence, alias stereo, override phase.
    rows=[]
    rng=0xdc833f72
    for seq in range(6):
        for n in range(64):
            rng=(1664525*rng+1013904223)&0xffffffff
            left=bits(((rng>>8)/2**24-.5)*.5)
            rng=(1664525*rng+1013904223)&0xffffffff
            right=bits(((rng>>8)/2**24-.5)*.5)
            flags=(1 if n==0 else 0)|(2 if ((seq%2)^(n//16%2)) else 0)
            phase=0
            if n in (0,9,32):
                flags|=4
                phase=[0,0x80000000,bits(3.1415927),bits(6.2831855)-1,bits(6.2831855),bits(-.125)][(seq+n)%6]
            sr=bits((44100,48000,32000,8000,96000,22050)[seq])
            width=bits((0,1,20,500,1200,3200)[(seq+n//8)%6])
            fb=bits((-.5,-.125,0,.125,.625,.875)[(n//12+seq)%6])
            rate=bits((0,.125,1,12,70,200)[(n//10+seq)%6])
            mix=bits((.125,.5,1,.875)[(seq+n//6)%4])
            if n in (19,20):
                # Only the bypassed path receives poison phase and coefficients.
                flags|=4;phase=0x7fc12345;mix=(0,0x80000000)[n-19]
                left,right=0x7fcaaa31,0xff800000
                rate,width,fb,sr=0x7f800000,0x7fc12345,0xff800000,0
            if n==21:flags|=4;phase=bits(.375)
            rows.append((flags,left,right,mix,rate,width,fb,sr,phase))
    return rows
