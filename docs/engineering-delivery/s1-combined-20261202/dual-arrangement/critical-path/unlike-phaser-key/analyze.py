#!/usr/bin/env python3
"""Exact coefficient-key inventory and conservative overlap upper bounds."""
from dataclasses import dataclass, field
from collections import Counter
import json, sys

LFO=(0xc58e,0xc596)
LEFT=0xc5d6
RIGHT=0xc5fa
MODES=((0xc35c,0xc376,0xc394,0xc3b2),(0xc3c6,0xc3d2,0xc3ec,0xc406))
def need(ok,why):
    if not ok: raise ValueError(why)
@dataclass(order=True,frozen=True)
class Stamp:
    wall:int
    local:int
    core:int
@dataclass
class Frame:
    state:tuple
    stream:list=field(default_factory=list)
    pending:tuple|None=None
    def append(self,kind,p,w,ts):
        if kind=="K":
            need(self.pending is None,"nested coefficient call")
            self.pending=(p,w,ts)
        elif kind=="R":
            need(self.pending is not None,"return without coefficient call")
            call,arg,start=self.pending
            need(p==call+4 and ts.core==start.core and ts.local>start.local,"bad call/return or local clock")
            self.stream.append(("K",call,arg,w,start,ts))
            self.pending=None
        else:
            need(self.pending is None,"channel marker inside tap evaluation")
            self.stream.append(("L",p,w))
    def finish(self):
        q=self.stream
        if self.pending or len(q)!=12 or tuple(z[1] for z in q[:2])!=LFO or q[2][:2]!=("L",LEFT) or q[7][:2]!=("L",RIGHT):
            return False
        for taps in (q[3:7],q[8:12]):
            if any(x[0]!="K" for x in taps) or tuple(z[1] for z in taps) not in MODES:
                return False
        return True
    def key(self):
        # The raw phase, step and sample rate name the coefficient stream.
        # PM is verified active but not part of the coefficient formula.
        return self.state[:3],tuple(z[:3] for z in self.stream)
    def values(self):
        return tuple(z[3] for z in self.stream if z[0]=="K")
    def cost(self):
        return sum(z[-1].local-z[-2].local for z in self.stream if z[0]=="K")
    def ready(self):
        return self.stream[-1][-1]
    def begins(self):
        return self.stream[0][-2]
@dataclass
class Leaf:
    lane:int
    offset:int
    n:int
    stack:int
    outeroffset:int
    stamp:Stamp
    frames:list=field(default_factory=list)
    def valid(self):
        return len(self.frames)==self.n and all(f.finish() for f in self.frames)
def earlier(producer,consumer):
    if producer.core==consumer.core:
        return producer.local<consumer.local and producer.wall<=consumer.wall
    # C1 can publish within its C0-owned slice, but only a strictly later
    # C0 receive marker gives us a conservative wall ordering. No reciprocal
    # order is credited without tracing C1 slice-start or an actual ACK.
    return producer.core==1 and consumer.core==0 and producer.wall<consumer.wall
def analyze(lines):
    roll=Counter()
    bucket={}
    active={}
    epoch=0
    closed=False
    prev={}
    by_lane={0:Counter(),1:Counter()}
    intervals=[]
    def flush():
        nonlocal bucket
        need(not active,"unclosed renderer at outer boundary")
        if not bucket:
            if epoch: roll["outer_spans_without_renderer"]+=1
            return
        roll["outer_spans_with_renderer"]+=1
        bounds={0:Counter(),1:Counter()}
        extent={0:[],1:[]}
        all_leaves={k[1:] for k in bucket}
        for key in sorted(all_leaves):
            if not (a:=bucket.get((0,*key))) or not (b:=bucket.get((1,*key))):
                roll["missing_geometry_pairs"]+=1
                continue
            if not a.valid() or not b.valid():
                roll["incomplete_or_inactive_pairs"]+=1
                continue
            roll["qualified_pairs"]+=1
            sequence=True
            for lane,leaf in enumerate((a,b)):
                by_lane[lane]["frames"]+=leaf.n
                by_lane[lane]["coefficient_body_ticks"]+=sum(f.cost() for f in leaf.frames)
                extent[lane].append([leaf.stamp.wall,leaf.frames[-1].ready().wall])
            for x,y in zip(a.frames,b.frames):
                roll["compared_frames"]+=1
                if x.key()!=y.key():
                    sequence=False
                    continue
                need(x.values()==y.values(),"equal key produced different result bits")
                roll["equal_frames"]+=1
                for p,q,lane in ((x,y,1),(y,x,0)):
                    if earlier(p.ready(),q.begins()):
                        by_lane[lane]["proven_earlier_producer_frames"]+=1
                        by_lane[lane]["gross_credit_upper_ticks"]+=q.cost()
                        bounds[lane]["credit"]+=q.cost()
            if sequence:roll["equal_full_inner_sequences"]+=1
        intervals.append({"outer_serial":epoch,"lane_wall_extent":extent, "lane_gross_credit_upper_ticks":[bounds[i]["credit"] for i in range(2)]})
        bucket={}
    for ln in lines:
        if not ln.startswith("phk,"):continue
        _,k,*p=ln.rstrip().split(",")
        need(not closed,"records after footer")
        if k=="E": raise ValueError(f"invalid marker {ln.rstrip()}")
        need(k in "OBFPKRLZ","unknown marker")
        t,l,c=map(int,p[-3:])
        need(c in (0,1) and t>=0 and l>=0 and (c==1 or t==l),"malformed clock")
        st=Stamp(t,l,c)
        need(c not in prev or prev[c] <= st,"core time moved backward")
        need(c not in prev or prev[c].local <= l,"local time moved backward")
        prev[c]=st
        p=p[:-3]
        if k in "OZ":
            need(not p and c==0,"bad outer dispatcher")
            flush()
            if k=="Z":
                closed=True
            else:
                epoch+=1
            continue
        if not epoch:
            # Capture may begin partway through an outer span.
            continue
        if k=="B":
            need(len(p)==5,"bad renderer entry")
            lane,off,n,sp,outer=int(p[0]),int(p[1]),int(p[2]),int(p[3],16),int(p[4])
            need(c not in active and lane in (0,1) and 0<=off<256 and 0<n<=256-off and 0<=outer<256,
                 "overlapping or malformed renderer entry")
            need(not any(z.lane==lane for z in active.values()),"double lane ownership")
            active[c]=Leaf(lane,off,n,sp,outer,st)
            continue
        need(c in active,"unscoped phaser or renderer return")
        leaf=active[c]
        if k=="F":
            need(len(p)==1 and int(p[0],16)==leaf.stack and st.local>leaf.stamp.local,"wrong render stack/return")
            key=(leaf.lane,leaf.outeroffset,leaf.offset,leaf.n)
            need(key not in bucket,"duplicate renderer offset/length")
            need(all(a!=leaf.lane or b!=leaf.outeroffset or d+n<=leaf.offset or leaf.offset+leaf.n<=d
                     for a,b,d,n in bucket),"overlapping inner renderer coordinates")
            bucket[key]=active.pop(c)
        elif k=="P":
            state=tuple(int(x,16) for x in p)
            need(len(state)==4,"bad phaser entry")
            leaf.frames.append(Frame(state))
        else:
            need(len(p)==2 and leaf.frames,"bad or unscoped coefficient marker")
            pc,bits=map(lambda x:int(x,16),p)
            leaf.frames[-1].append(k,pc-0x02000000,bits,st)
    need(closed and epoch and roll["qualified_pairs"],"missing footer/outer or no qualified pairs")
    out={"counts":dict(roll),"lane_model":{}}
    for i,d in by_lane.items():
        for k in ("coefficient_body_ticks","proven_earlier_producer_frames","gross_credit_upper_ticks"):
            d.setdefault(k,0)
        out["lane_model"][i]=dict(d)
        out["lane_model"][i]["gross_credit_upper_us"]=round(d["gross_credit_upper_ticks"]/2880,4)
    out["outer_detail"]=intervals
    out["coverage_complete"]=not (roll["missing_geometry_pairs"] or roll["incomplete_or_inactive_pairs"] or roll["outer_spans_without_renderer"])
    out["quality"]="qualified" if out["coverage_complete"] else "partial_unqualified_no_extrapolation"
    out["limits"]="Credit is only the upper bound on removed calls on the consumer lane, not deadline savings; no credit for C0→C1 ordering or cross-core equal global tick."
    return out

if __name__=="__main__":
    try:
        with open(sys.argv[1]) as f:
            print(json.dumps(analyze(f),indent=2))
    except (ValueError,OSError,IndexError) as exc:
        sys.exit(f"UNQUALIFIED: {exc}")
