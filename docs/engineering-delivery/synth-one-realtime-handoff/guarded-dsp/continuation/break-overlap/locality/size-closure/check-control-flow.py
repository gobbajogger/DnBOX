"""Fail closed if a branch in the copied SRAM code would leave the copy."""
from pathlib import Path
from subprocess import check_output
import re, sys
elf, objdump = sys.argv[1:]
syms = {p[-1]: int(p[0],16) for row in check_output(['nm','-n',elf],text=True).splitlines()
        if len(p:=row.split())==3}
s,e,b,l=[syms[n] for n in ('_s1_hot_load','_s1_hot_load_end','_s1_hot_start','_s1_hot_limit')]
assert 0 < e-s <= l-b, (s,e,b,l)
target=re.compile(r':\s*([0-9a-f]+)\s*>')
branches=0
errors=[]
for line in check_output([objdump,'-d','--mcpu=r3',f'--start-address={s:#x}',f'--stop-address={e:#x}',elf], text=True).splitlines():
    ins=line.split('\t')[-1]
    if re.search(r'\b(tbb|tbh|tbw|tbd)\b',ins):
        errors.append(line.strip())
        continue
    if not re.search(r'\b(call|goto)\b',ins):
        continue
    branches+=1
    m=target.search(ins)
    if m:
        dest=int(m[1],16)
    else:
        # Vendor objdump omits symbols for direct calls to local labels.
        raw=re.fullmatch(r'\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}\s+)+)call (-?[0-9]+)\s*',line)
        dest=(int(raw[1],16)+len(raw[2].split())+int(raw[3])) if raw else -1
    if not s <= dest < e:
        errors.append(line.strip())
assert branches>100
print(f'{e-s}/{l-b} B, {branches} branch edges, {len(errors)} unresolved/escaping')
for error in errors: print(error)
raise SystemExit(bool(errors))
