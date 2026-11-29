#!/usr/bin/env python3
import json,struct,sys
from pathlib import Path
for name in sys.argv[1:]:
 p=Path(name); b=(p/'work/audio.raw').read_bytes()
 assert len(b)==352941*4
 samples=struct.unpack('<352941I',b)
 out={}
 for label,low,high in [('pre-transport',0,3550),('kits-chicago-break',3550,4400),('note-ingress',4400,4420),('six-notes-held',4420,8000)]:
    l=min(len(samples),low*44100//1000);h=min(len(samples),high*44100//1000)
    out[label]={'repeated_frames':0,'overlaps':0}
    start=None
    for i in range(1024,len(samples)+1):
      if i<len(samples) and samples[i]==samples[i-1024]:
       if start is None: start=i
      elif start is not None:
       if i-start>=512 and any(samples[start:i]) and min(i,h)>max(start,l):
        out[label]['overlaps']+=1;out[label]['repeated_frames']+=min(i,h)-max(start,l)
       start=None
 print(json.dumps({'run':str(p),'phases':out}))
