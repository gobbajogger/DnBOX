"""Compare exact master inputs/outputs/state at the same logical callsite."""
import collections
import gzip
import json
from pathlib import Path
import sys

FIELDS=(
 (0,16,"parameter pots"),(16,44,"compressor coeffs"),
 (44,68,"compressor detector/gain"),(68,72,"compressor phase"),
 (72,88,"pump"),(88,92,"comp_on"),(92,96,"gr_view display meter"),
 (96,112,"filter coefficients"),(112,128,"filter history"),(128,132,"master volume"),
 (132,144,"limiter envelope and gain"),(144,400,"lookahead left"),
 (400,656,"lookahead right"),(656,664,"limiter cursor and hold"),
)
def fnv_words(data):
    h=0xcbf29ce484222325
    for word in data:
        h=((h^word)*0x100000001b3)&0xffffffffffffffff
    return h

def state_diffs(a,b):
    out=[]
    for start,end,label in FIELDS:
        d=[]
        for i in range(start//4,end//4):
            lhs,rhs=a[i],b[i]
            mask={3:0xffff,17:0xff,22:0xff}.get(i,0xffffffff)
            if (lhs^rhs)&mask:d.append(4*i)
        if d:out.append([label,len(d),d[:5]])
    return out

def read(p):
    parsed=[]
    with gzip.open(p,"rt") as f:
        for line in f:
            cols=line.rstrip().split(",",11)
            assert cols[0]=="dnbox-master-gap",line
            _,i,phase,ordinal,cursor,left,right,n,volume,lh,rh,payload=cols
            s,a,b=json.loads("["+payload+"]")
            (i,h,c,l,r,n,v)=(int(i),int(ordinal),int(cursor),int(left,16),int(right,16),int(n),int(volume,16))
            assert i==len(parsed) and len(s)==166 and len(a)==len(b)==n and phase in ("in","out")
            assert (fnv_words(a),fnv_words(b))==(int(lh,16),int(rh,16))
            parsed.append((phase,(h,c,l,r,n),v,s,[a,b]))
    assert 0<len(parsed)<=192 and len(parsed)%2==0
    pairs=collections.defaultdict(list)
    for a,b in zip(parsed[::2],parsed[1::2],strict=True):
        assert a[0]=="in" and b[0]=="out" and a[1:3]==b[1:3],(a[:3],b[:3])
        pairs[a[1]].append((a,b))
    return pairs

def normalize_known_split(a,b):
    def pick(d):
        return sorted(
            [r for key,v in d.items() if key[:2]==(400,205190) and key[2]>=29687160 for r in v],
            key=lambda r:r[0][1][2])
    def concat(chunks,phase):
        rows=[pair[phase] for pair in chunks]
        for l,r in zip(rows,rows[1:]):
            for ptr in (2,3):
                assert l[1][ptr]+4*l[1][4]==r[1][ptr]
        return [[w for row in rows for w in row[4][channel]] for channel in (0,1)]
    x,y=map(pick,(a,b))
    assert [r[0][1][4] for r in x]==[26] and [r[0][1][4] for r in y]==[24,2]
    assert x[0][0][1][:4]==y[0][0][1][:4]
    assert x[0][0][3]==y[0][0][3]
    assert {v for pair in x+y for r in pair for v in [r[2]]}=={x[0][0][2]}
    assert concat(x,0)==concat(y,0) and concat(x,1)==concat(y,1)
    assert state_diffs(x[-1][1][3],y[-1][1][3])==[["gr_view display meter",1,[92]]]
    return {"key":[400,205190],"chunks":[[26],[24,2]],"identical_stereo_inputs_outputs":True,
            "identical_before_split_state":True,
            "final_meter_word":[hex(x[-1][1][3][23]),hex(y[-1][1][3][23])]}

if __name__=="__main__":
    root=Path(sys.argv[1])
    a,b=(read(root/f"master-gap-{variant}"/"events.gz") for variant in ("observe","fallback"))
    result={"calls":[sum(map(len,x.values())) for x in (a,b)],"matched":[],"unmatched":[]}
    for k in sorted(a.keys()|b.keys()):
        u,v=a.get(k,[]),b.get(k,[])
        if len(u)!=len(v):
            result["unmatched"].append({"key":k,"counts":[len(u),len(v)]})
            continue
        for (p,q),(r,s) in zip(u,v,strict=True):
            pre=state_diffs(p[3],r[3]); post=state_diffs(q[3],s[3])
            eq_input=p[4]==r[4]; eq_out=q[4]==s[4]; vol=p[2]==r[2]
            result["matched"].append({"key":k,"volume_equal":vol,
                 "input_equal":eq_input,"output_equal":eq_out,
                 "semantic_prestate_diffs":pre,"semantic_poststate_diffs":post,
                 "determinism_candidate":eq_input and vol and not pre and (not eq_out or bool(post))})
    assert result["calls"]==[44,45] and len(result["matched"])==43 and len(result["unmatched"])==3
    for r in result["matched"]:
        assert r["input_equal"] and r["output_equal"] and r["volume_equal"]
        assert all(row[0]=="gr_view display meter" for side in ("semantic_prestate_diffs","semantic_poststate_diffs") for row in r[side])
    result["normalized_split"]=normalize_known_split(a,b)
    print(json.dumps(result,indent=2))
