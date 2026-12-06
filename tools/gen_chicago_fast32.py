#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Offline Chicago filter table experiments: exact IEEE words, bounded random access."""
import json
import re
import struct
import sys
from pathlib import Path

from fractions import Fraction
from functools import lru_cache

U32=(1<<32)-1
Q=20
FAST=True
COUNT=16385

def input_words(text,name):
    def array(suffix):
        m=re.search('original_chicago_packed_'+name+'_'+suffix+r'\[\d+\]=\{(.*?)\};',text,re.S)
        return list(map(int,m[1].split(','))) if not m[1].rstrip().endswith(',') else [int(x) for x in m[1].split(',') if x.strip()]
    data=bytes(array('data'));offsets=array('offset')
    v=[]
    for k,p in enumerate(offsets):
        n=min(32,COUNT-32*k)
        x,d,w=struct.unpack_from('<IiB',data,p)
        bits=int.from_bytes(data[p+9:offsets[k+1] if k+1<len(offsets) else len(data)],'little')
        for j in range(n):
            if j==1:
                x+=d
            elif j>=2:
                z=(bits >> ((j-2)*w))&((1<<w)-1)
                d+=(z>>1)^-(z&1)
                x+=d
            v.append(x&U32)
    assert len(v)==COUNT
    return data,offsets,v

@lru_cache(maxsize=None)
def gram_inverse(n, degree):
    # Exact rational Gaussian elimination, at most four rows. Fit on integer
    # sample positions then scale the coefficients to the decoder's i/128.
    m=degree+1
    moments=[sum(i**k for i in range(n)) for k in range(2*m-1)]
    a=[[Fraction(moments[i+j]) for j in range(m)]+[Fraction(i==j) for j in range(m)] for i in range(m)]
    for k in range(m):
        pivot=a[k][k]
        a[k]=[v/pivot for v in a[k]]
        for j in range(m):
            if j!=k:
                scale=a[j][k]
                a[j]=[x-scale*y for x,y in zip(a[j],a[k])]
    return [row[m:] for row in a]

def encoded_segment(words,nmax,fold_lo=False,hint=None):
    n=len(words)
    shift=nmax.bit_length()-1
    assert nmax==1<<shift
    base=words[0]
    stock=None
    shorter=[]
    rhs=[sum(i**j*(w-base) for i,w in enumerate(words)) for j in range(min(n,4))]
    for degree in range(min(n,4)):
        co=[sum(v*x for v,x in zip(row,rhs))*nmax**i for i,row in enumerate(gram_inverse(n,degree))]
        bound=sum(map(abs,co))
        q=next((q for q in range(18,-1,-1) if (bound*(1<<q)+degree+1)*nmax<=(1<<31)-1),0)
        max_q=q
        for q in range(max_q,-1,-1):
            poly=tuple(round(c*(1<<q)) for c in co)
            vals=[]
            admissible=True
            for i,word in enumerate(words):
                v=poly[-1]
                for a in reversed(poly[:-1]):
                    lim=(1<<31) if FAST else (1<<63)
                    if not -lim<=v*i<lim:
                        admissible=False
                        break
                    v=a+((v*i)>>shift)
                    if FAST and not -(1<<31)<=v+(1<<(max(q,1)-1))<(1<<31):
                        admissible=False;break
                if not admissible:break
                vals.append(word-(base+(((v+(1<<(q-1)))>>q) if q else v)))
            if not admissible:continue
            lo=min(vals); hi=max(vals)
            width=(hi-lo).bit_length()
            if width>31 or not -(1<<31)<=lo<(1<<31):continue
            bits=0
            for i,d in enumerate(vals):bits|=(d-lo)<<(i*width)
            # i32 coefficients when possible; exact escape i64 otherwise. Constant
            # term is folded into the base except for the fractional component.
            c=poly[0]>>q
            base2=base+c
            poly=(poly[0]-(c<<q),*poly[1:])
            if not 0<=base2<=U32:continue
            coeff=bytes([q]) if FAST else b''
            for p in poly:
                z=(p<<1) if p>=0 else ((-p<<1)-1)
                while z>=128:
                    coeff+=bytes([(z&127)|128]);z>>=7
                coeff+=bytes([z])
            header=(struct.pack('<BI',(degree<<5)|width,(base2+lo)&U32) if fold_lo
                    else struct.pack('<BIi',(degree<<5)|width,base2,lo))
            record=header+coeff+bits.to_bytes((n*width+7)//8,'little')
            cost=(degree,len(coeff)-int(FAST),bool(q),width)
            if q==max_q and (stock is None or len(record)<len(stock[0])):
                stock=(record,cost)
            shorter.append((record,cost))
    assert stock is not None
    best, stock_cost=stock
    for record,cost in shorter:
        # Keep the existing decoder and reject codewords that add any
        # polynomial, coefficient, rounding, or residual read work.
        if len(record)<len(best) and all(new<=old for new,old in zip(cost,stock_cost)):
            best=record
    if hint is not None and len(hint) < len(best):
        hint_cost = code_cost(hint, n)
        if all(new <= old for new,old in zip(hint_cost, stock_cost)):
            best=hint
    return best

def one(data,start,i,seg,fold_lo=False,fixed64=False):
    if fold_lo:
        h,base=struct.unpack_from('<BI',data,start);lo=0
    else:
        h,base,lo=struct.unpack_from('<BIi',data,start)
    degree=h>>5
    w=h&31
    p=start+(5 if fold_lo else 9)
    q=data[p] if FAST else Q
    p+=int(FAST)
    poly=[]
    for _ in range(degree+1):
        k=z=0
        while True:
            b=data[p];p+=1
            z|=(b&127)<<k;k+=7
            if b<128:break
        poly.append((z>>1)^-(z&1))
    shift=7 if fixed64 else seg.bit_length()-1
    v=poly[-1]
    for a in reversed(poly[:-1]):
        mul=v*(i*2 if fixed64 else i)
        if fixed64 and not -(1<<31)<=mul<(1<<31):
            raise OverflowError("64-word FAST32 product does not fit immediate shift")
        v=a+(mul>>shift)
        if fixed64 and not -(1<<31)<=v<(1<<31):
            raise OverflowError("64-word FAST32 addition overflow")
    if fixed64 and q and not -(1<<31)<=v+(1<<(q-1))<(1<<31):
        raise OverflowError("64-word FAST32 rounding overflow")
    bit=i*w
    if w:
        off=p+bit//8
        byte_count=(bit%8+w+7)//8
        val=(int.from_bytes(data[off:off+byte_count],'little')>>(bit%8))&((1<<w)-1)
    else:val=0
    return (base+(((v+(1<<(q-1)))>>q) if q else v)+lo+val)&U32

def code_cost(record, entries):
    degree, width = record[0] >> 5, record[0] & 31
    if degree > 3 or record[5] > 18:
        raise ValueError("Invalid FAST32 hint header")
    p = 6
    for _ in range(degree + 1):
        start = p
        while record[p] & 128:
            p += 1
        if p - start > 4 or (p - start == 4 and record[p] > 15):
            raise ValueError("Invalid FAST32 hint varint")
        p += 1
    if len(record) != p + (entries * width + 7) // 8:
        raise ValueError("Invalid FAST32 hint length")
    return degree, p - 6, bool(record[5]), width


def trial(words,step,fold_lo=False,hints=None):
    payload=[];offs=[];prev=0
    for i in range(0,len(words),step):
        hint_hex = hints.get(str(i // step)) if hints else None
        hint = bytes.fromhex(hint_hex) if hint_hex is not None else None
        b=encoded_segment(words[i:i+step],step,fold_lo,hint)
        offs.append(prev)
        payload.append(b);prev+=len(b)
    table=struct.pack('<HH',step,len(offs))+struct.pack('<%dH'%len(offs),*offs)+b''.join(payload)
    bs,ns=struct.unpack_from('<HH',table)
    for i,word in enumerate(words):
        start=4+2*ns+struct.unpack_from('<H',table,4+2*(i//bs))[0]
        assert one(table,start,i%bs,bs,fold_lo)==word,(step,i)
    return table,max(map(len,payload)),max(b[0]>>5 for b in payload)

def fold_fixed64(data, words):
    """Split only if exact, safely decodable, and a one-byte local index fits."""
    step,blocks=struct.unpack_from('<HH',data)
    assert FAST and step==128 and blocks==129 and len(words)==16385
    base=4+blocks*2
    old=struct.unpack_from(f'<{blocks}H',data,4)+(len(data)-base,)
    offsets=[]
    payload=bytearray()
    for k in range(blocks):
        record=data[base+old[k]:base+old[k+1]]
        tag=0
        if k+1<blocks:
            l=k*128
            sub=[encoded_segment(words[l+i:l+i+64],64,True) for i in (0,64)]
            if len(sub[0])<=255 and 1+len(sub[0])+len(sub[1])<len(record):
                try:
                    for part,n in zip(sub,(l,l+64)):
                        for i in range(64):
                            if one(part,0,i,64,True,True)!=words[n+i]:
                                raise OverflowError("64-word FAST32 exactness mismatch")
                except OverflowError:
                    pass
                else:
                    record=bytes((len(sub[0]),))+sub[0]+sub[1]
                    tag=0x8000
        assert len(payload)<0x8000
        offsets.append(len(payload)|tag)
        payload.extend(record)
    packed=data[:4]+struct.pack(f'<{blocks}H',*offsets)+payload
    for i,word in enumerate(words):
        offset=offsets[i>>7]
        start=base+(offset&0x7fff)
        ii=i&127
        if offset&0x8000:
            value=one(packed,start+1+(packed[start] if ii>=64 else 0),ii&63,64,True,True)
        else:
            value=one(packed,start,ii,128,True)
        assert value==word,(i,value,word)
    return packed


def generate(source, dest, fold_lo=False, fixed64=False):
    if fixed64 and not (FAST and fold_lo):
        raise ValueError("fixed64 needs folded FAST32")
    text=Path(source).read_text()
    out=Path(dest)
    out.mkdir(parents=True,exist_ok=True)
    # Offline minimax hints are data, not a build dependency. They apply
    # only to folded fixed-128 records. Every used record is decoded below.
    hints_path = Path(__file__).with_name("chicago_fast32_minimax.json")
    hints=json.loads(hints_path.read_text()) if fold_lo and hints_path.exists() else {}
    for name in ('a','e'):
        _,_,words=input_words(text,name)
        data,_,_=trial(words,128,fold_lo,hints.get(name))
        if fixed64:
            data=fold_fixed64(data,words)
        (out/f'p_{name}.h').write_text('static const unsigned char p_'+name+'[]={\n'+
            ''.join(','.join(str(x) for x in data[i:i+32])+',\n' for i in range(0,len(data),32))+'};\n')
        print(f'Chicago FAST32 {name}: {len(words)} bit-exact coefficients in {len(data)} B')

if __name__=='__main__':
    generate(sys.argv[1],sys.argv[2])
