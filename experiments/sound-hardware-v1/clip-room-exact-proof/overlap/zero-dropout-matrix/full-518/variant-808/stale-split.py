import struct,sys,json
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
p=[v[0] for v in struct.iter_unpack('<I',raw)]
start=next((i for i,v in enumerate(p) if v),len(p))
runs=[]; first=None
for i in range(max(start+1024,1024),len(p)+1):
    match=i<len(p) and p[i]==p[i-1024]
    if match:
        if first is None:first=i
    elif first is not None:
        if i-first>=512 and any(p[first:i]):
            runs.append((first,i))
        first=None
# Sixth MIDI message arrives at 4415 ms, 44.1k nominal frames/s.
on=4415*441//10
print(json.dumps(dict(stale=len(runs),before=sum(x<on for x,y in runs),after=sum(x>=on for x,y in runs))))
