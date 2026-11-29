#!/usr/bin/env python3
"""Count long nonzero DMA repeat starts before the first scripted USB note."""
import itertools
from pathlib import Path
import struct
import sys
for s in sys.argv[1:]:
    p=[a[0] for a in struct.iter_unpack('<I',(Path(s)/'work/audio.raw').read_bytes())]
    first=next(i for i,x in enumerate(p) if x)
    at=[run[0] for same, rows in itertools.groupby(range(first+1024,len(p)),lambda i:p[i]==p[i-1024])
        if same and len(run:=list(rows))>=512 and any(p[run[0]:run[-1]+1])]
    pre=sum(i<194040 for i in at)  # 4400 ms at 44.1 kHz
    print(Path(s).name,len(at),pre,len(at)-pre)
