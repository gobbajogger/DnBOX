"""Reject an ordinary untouched fixture masquerading as the max-stress patch."""
import sys
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines()
edits={}; reloaded={}
for line in lines:
    f=line.split(',')
    if len(f)==5 and f[0] in ('max-stress-set','max-stress-reload'):
        lane,key,pos=map(int,f[1:4]); target=float.fromhex(f[4])
        table=edits if f[0]=='max-stress-set' else reloaded
        assert (lane,key) not in table
        table[lane,key]=(pos,target)
assert edits and edits==reloaded,'stress edits were not applied and recalled exactly'
for lane in (0,1):
    for k in (0,1,7,10,11,12,14,18,40,44,46,116,121,146):
        assert edits[lane,k][1]>0,(lane,k)
    for k in (9,13,20,45,115):
        assert edits[lane,k][1]==0,(lane,k)
    for k in (48,49,50,51,53,54,55,56,57):
        assert edits[lane,k][1]==3,(lane,k)
print(f'{len(edits)} saved parameter edits match exact reload values')
