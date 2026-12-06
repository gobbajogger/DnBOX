def parse_row(line):
    fields=line.strip().split(',')
    if len(fields)!=11 or fields[0]!='dnbox-plan-cost':
        raise ValueError('not a complete scheduler estimate')
    tick,cb,frame,arg,plan,*costs=map(int,fields[1:])
    if min(tick,cb,frame,arg,*costs)<0 or not 0<=plan<32:
        raise ValueError('invalid scheduler estimate')
    return tick,cb,frame,arg,plan,tuple(costs)

def plan_cost(mask,costs):
    totals=[0,240 if mask else 0]
    core=mask&1
    totals[core]+=costs[0]
    committed=totals[core]
    for j in range(1,4):
        core=(mask>>j)&1
        mix=costs[j]>>4
        totals[core]+=costs[j]-mix
        totals[core]=max(totals[core],committed)+mix
        committed=totals[core]
    totals[(mask>>4)&1]+=costs[4]
    return max(totals)
