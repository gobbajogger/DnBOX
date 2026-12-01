"""Inputs and exact analytical/baseline-independent ABI witnesses, all binary32 words."""
import struct

def bits(x):
    return struct.unpack('<I',struct.pack('<f',x))[0]

def flt(x):
    return struct.unpack('<f',struct.pack('<I',x))[0]

def directed():
    # For each finite width, sample the predecessor/successor phases as well
    # as the exact triangle, pulse, saw and shifted-edge thresholds.
    vectors={}
    fractions=[0xbf800000,0x80000000,0,1,bits(0.125),bits(.5),0x3f7fffff,
               bits(1),0x3f800001,0x7fc01234,0xffc05678,0x7f800001]
    for width in [0,bits(2**-30),bits(.03125),bits(.125),bits(.25),
                  bits(.49999997),bits(.5),bits(1),bits(-.01),0x80000000]:
        dt=flt(width)
        phases={0,0x80000000,1,0x80000001,0x007fffff,0x00800000,0x3f800000}
        for t in [0,.125,.25,.5,.75,1,dt,1-dt,.125-dt,.125+dt,.5-dt,.5+dt]:
            u=bits(t)
            phases.update((u,max(0,u-1),min(0xffffffff,u+1)))
        for k in (-1,0,1,2,3):
            for f in fractions:
                for t in sorted(phases): vectors[k,f,t,width]=None
    # Exceptional inputs go directly to the float-argument shape primitive;
    # no float-to-int conversion of a morph position is involved.
    for k in (-3,0,1,2,3,5):
        for f in fractions:
            for t in (0,bits(.125),bits(.5),bits(1),0x7fc00001,0xff800000):
                for width in (1,0x007fffff,0x00800000,0x7f800000,0xff800000,0x7fc00001):
                    vectors[k,f,t,width]=None
    # Fraction-one shortcut mutant counterexample(s) may be inserted as raw
    # vectors without replacing the original interpolation in either image.
    vectors[2,bits(1),0x3e8d9df6,0x3eafd1f2]=None
    vectors[3,0,0x3e8d9df6,0x3eafd1f2]=None
    return list(vectors)

ANCHORS={
    (0,0,0,0):0xbf800000,
    (0,0,bits(.25),0):0,
    (0,0,bits(.5),0):0x3f800000,
    (0,0,bits(.75),0):0,
    (0,0,bits(1),0):0xbf800000,
    (1,0,bits(.5),0):0x3f800000,
    (2,0,bits(.125),0):0x3f800000,
    (3,0,bits(.5),0):0,
}
