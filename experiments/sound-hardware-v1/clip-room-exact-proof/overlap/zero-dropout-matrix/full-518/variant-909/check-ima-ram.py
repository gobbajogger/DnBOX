import subprocess, struct, sys, re, hashlib
from pathlib import Path
elf,ram,header=map(Path,sys.argv[1:])
rows=header.read_text()
def init(name,n):
  values=re.search(name+r'\['+str(n)+r'\]\s*=\s*\{([^}]*)\}',rows).group(1)
  a=[int(k) for k in re.findall(r'-?\d+',values)]
  assert len(a)==n
  return a
st=init('IMA_STEP_T',89); ix=init('IMA_IDX_T',8); cr=init('IMA_ROUND_CORR',64)
words=[]
for i,s in enumerate(st):
  for c in range(16):
    m=c&7
    delta=((s*(2*m+1))>>3)-cr[((s&7)<<3)|m]
    words.append((-delta if c&8 else delta)*128+max(0,min(88,i+ix[m])))
matches=[l.split() for l in subprocess.check_output(['nm','-S',str(elf)],text=True).splitlines() if l.endswith(' d9_ima_step')]
assert len(matches)==1
a,n=map(lambda x:int(x,16),matches[0][:2]); a-=0x01c00000
actual=ram.read_bytes()[a:a+n]
expect=struct.pack('<1424i',*words)
assert n==len(expect)==5696 and actual==expect
print(f'PASS all {n} native boot-table bytes, RAM address {a+0x01c00000:#x}, SHA256 {hashlib.sha256(actual).hexdigest()}')
