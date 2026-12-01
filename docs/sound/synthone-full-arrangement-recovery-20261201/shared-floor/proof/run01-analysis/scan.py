"""Bounded static classifier for adjacent instructions with explicit single-rN assignments."""
from pathlib import Path
import hashlib,json,re,subprocess
HERE=Path(__file__).resolve().parent
root=HERE.parents[2]
od=root/'recovery-runtime/jieli-linux-toolchains-20260730.1/pi32v2/bin/objdump'
files={'failed diagnostic':HERE.parent/'run01/0/fixture.elf',
       'passing reference diagnostic':HERE.parent/'run02/0/fixture.elf',
       'passing candidate diagnostic':HERE.parent/'run02/1/fixture.elf',
       'FMAC reference':root/'fmac-native-source/build/recovery-fmac-elite/smk37-elite/x0x.elf',
       'shared floor':root/'shared-floor-native-source/build/recovery-shared-floor-elite/smk37-elite/x0x.elf'}
report={}
for name,elf in files.items():
    args=[str(od),'-d','--mcpu=r3',str(elf)]
    listing=subprocess.check_output(args);previous=None;hits=[];heads=0
    for line in listing.decode().splitlines():
        m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$',line)
        if not m:continue
        addr=int(m[1],16);opcode=bytes.fromhex(m[2]);cur=m[3].strip()
        if previous:
            pc,data,head=previous
            h=re.match(r'(r\d+)\s*=',head);t=re.match(r'(r\d+)\s*=',cur)
            if pc+len(data)==addr and h and t and h[1]==t[1]:
                hits.append({'pc':hex(pc),'head':head,'tail':cur,'bytes':(data+opcode).hex()})
        previous=(addr,opcode,cur) if cur.endswith('#') else None
        if previous:heads+=1
    report[name]={'args':args,'elf_sha256':hashlib.sha256(elf.read_bytes()).hexdigest(),
        'listing_sha256':hashlib.sha256(listing).hexdigest(),'pair_heads':heads,'same_explicit_rN_dest':hits}
assert any(h['bytes']=='e0f000a47062' for h in report['failed diagnostic']['same_explicit_rN_dest'])
print(json.dumps(report,indent=2))
