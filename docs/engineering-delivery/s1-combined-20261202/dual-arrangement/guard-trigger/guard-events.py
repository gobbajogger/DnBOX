import ast,json,sys
fields=[l.split() for l in open(sys.argv[1])]
keys=[k for k,_ in fields]
addrs={k:int(a.split(':')[0],16) for k,a in fields}
records=[]
for l in open(sys.argv[2]):
 if not l.startswith('dnbox-stage '): continue
 _,tick,addr,edge,data=l.split(maxsplit=4)
 records.append((int(tick),int(addr,16),int(edge),dict(zip(keys,ast.literal_eval(data),strict=True))))
for i,(tick,addr,edge,w) in enumerate(records):
 if addr!=addrs['eng_guard_count'] or not w['eng_guard_count']:continue
 row=next(((t,z) for t,a,e,z in records[i:] if a==addrs['last_us'] and z['halves']==w['halves']+1),None)
 if row is None: raise SystemExit('missing complete half for transition')
 end,z=row
 slices=[(t,a,e,s) for t,a,e,s in records[:i] if s['halves']==w['halves']]
 prior=max((x for x in records[:i] if x[1]==addrs['last_us']),default=None,key=lambda x:x[0])
 budget=512*1000000//44100
 instant=z['last_us']*100//budget
 avg=w['guard_avg_q8']
 p=next(x for x in reversed(records[:i]) if x[1]==addrs['guard_avg_q8'] and x[3]['halves']<w['halves'])
 assert (15*p[3]['guard_avg_q8']+instant*256)//16==avg,(p,instant,avg)
 print(json.dumps(dict(halves_before=w['halves'],ticks=tick,emulated_ms=tick/2880000,
    last_us=z['last_us'],instant_pct=instant,avg_q8=avg,avg_pct=avg/256,
    instantaneous=instant>92,rolling=avg>85*256,prev_instant_us=prior[3]['last_us'],
    prev_avg_pct=p[3]['guard_avg_q8']/256,
    fired_after_us=(end-tick)/2880,
    source_writes=len(slices),
    spans=[dict(offset=(t-slices[0][0])/2880,signal=next((k for k,a0 in addrs.items() if a==a0),'dma'),**{k:s[k] for k in ('eng_job_arg','eng_stage','eng_c1_mask','eng_c1_next','bass_A','bass_B')}) for t,a,e,s in slices
       if a in (addrs['eng_job_arg'],addrs['eng_stage'],addrs['eng_fx_done'],addrs['bass_A'],addrs['bass_B'])])))
 break
else: print(json.dumps({'no_guard_transition':True,'records':len(records)}))
