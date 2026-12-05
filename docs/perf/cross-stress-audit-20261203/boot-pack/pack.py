#!/usr/bin/env python3
from collections import defaultdict
from pathlib import Path
import sys
def pack(data):
    out=bytearray(); literal=bytearray(); seen=defaultdict(list)
    def flush():
        while literal:
            n=min(128,len(literal))
            out.append(n-1);out.extend(literal[:n]); del literal[:n]
    i=0
    while i<len(data):
        matches=seen[data[i:i+3]] if i+3<=len(data) else ()
        max_n,j=0,0
        for y in reversed(matches):
            if i-y>65535:break
            m=0
            while m<130 and i+m<len(data) and data[y+m]==data[i+m]:m+=1
            if m>max_n and m>=4:
                max_n,j=m,y
                if m==130:break
        if max_n>=4:
            flush()
            out.extend((0x80|(max_n-3), (i-j)&255, (i-j)>>8))
        else:
            literal.append(data[i]);max_n=1
            if len(literal)>=128:flush()
        for k in range(i,min(i+max_n,len(data)-2)):
            seen[data[k:k+3]].append(k)
        i+=max_n
    flush()
    return bytes(out)
if __name__=='__main__':
    inp=Path(sys.argv[1]).read_bytes()
    Path(sys.argv[2]).write_bytes(pack(inp))
