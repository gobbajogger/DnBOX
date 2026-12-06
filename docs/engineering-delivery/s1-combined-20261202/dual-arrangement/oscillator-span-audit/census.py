M=(1<<32)-1
def edges(k,morph):
 return (0,0x80000000) if k==0 else (0,0x80000000,0x20000000) if k==1 and morph else (0,0x80000000) if k==1 else (0,0x20000000)

def quiet(p,s,k,morph):
 if s>1<<28:return False
 r=s+1024
 return all(((p+r-e)&M)>2*r for e in edges(k,morph))

def span_ok(p,s,k,morph,n):
 if s>1<<28 or not 1<=n<=15:return False
 r=s+1024
 travel=(n-1)*s
 return all(2*r<((p+r-e)&M)<=M-travel for e in edges(k,morph))

def census(snapshot, samples=12000):
 # Uniform phase-start grid, no claim about native hit rates.
 for label,preset in zip(('#657','#900'),snapshot):
  for osc,k in enumerate(preset['kinds']):
   f=preset['frac'][osc]
   steps=[int(row[osc]*(1<<32)) for row in preset['dt']]
   print(label,osc+1,k,steps)
   for n in (1,4,8,15):
    count=sum(span_ok(v*(1<<32)//samples,step,k,f>0,n)
              for step in steps for v in range(samples))
    frac=count/(len(steps)*samples)
    print(f'  n={n:2}  admitted={frac:7.3%}; optimistic guard removals={frac*(1-1/n):7.3%}')

if __name__=='__main__':
 import json,sys
 census(json.loads(open(sys.argv[1]).readline()))
