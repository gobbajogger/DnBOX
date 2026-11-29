import sys,subprocess,collections
E,P=sys.argv[1:]
spans=[]
for row in subprocess.check_output(['nm','-S',E],text=True).splitlines():
 x=row.split()
 if len(x)==4 and ('x0x_smp_' in x[-1] or x[-1]=='x0x_tanh_raw' or 'd9_ima' in x[-1]):
  a=int(x[0],16); n=int(x[1],16); spans.append((a,a+n,x[-1]))
c=collections.Counter()
for row in open(P):
 typ,a,k=row.split()
 if typ not in ('m0','m1'):continue
 a=int(a,16); k=int(k)
 for lo,hi,n in spans:
  if lo<=a<hi:c[typ+' '+n]+=k
print(c)
