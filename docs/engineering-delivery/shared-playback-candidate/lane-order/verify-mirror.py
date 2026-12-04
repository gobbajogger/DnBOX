#!/usr/bin/env python3
"""Read-only validator for audited 256-event #867/#900 fixture pairs.

Passing proves static fixture equivalence (subject to explicitly disabled ARP
payload differences), sent packet order, and terminal runtime identity, not
backend event timing, continuous ARP inactivity, audio parity or deadlines.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def objects(path):
    d = path.read_bytes()
    rows = []
    pos = 0
    while pos < len(d):
        require(pos + 4 <= len(d), 'truncated object length')
        n = struct.unpack_from('<I', d, pos)[0]
        require(pos + 4 + n <= len(d), 'truncated object')
        rows.append((pos+4,n))
        pos += 4+n
    require(len(rows) == 7 and rows[1][1] == 2716, 'unrecognized project schema')
    return d, rows


def project(fixture):
    pa, pb = (fixture/(i+'.objects') for i in ('867-900','900-867'))
    (a,ar), (b,br) = objects(pa), objects(pb)
    require(ar == br and ar[1][0] == 52 and len(a) == len(b), 'unexpected object layout')
    # Explicit masks for the audited OBJ_SOUND format: preset cells and
    # identity tags follow the preset; these two legacy ARP blobs do not.
    expected = bytearray(a)
    for x,y,n in ((824,856,32),(2744,2756,12)):
        expected[x:x+n],expected[y:y+n] = a[y:y+n], a[x:x+n]
    for p in (888,920):
        for d in (a,b):
            require(d[p:p+2] == b'A\x01' and not d[p+2]&1, 'stored ARP absent/active')
        expected[p:p+32] = b[p:p+32]
    require(bytes(expected) == b, 'other project bytes differ')
    for d, want in ((a,(867,900)),(b,(900,867))):
        for p,i in zip((2744,2756),want):
            require(d[p:p+4] == b'11SO' and struct.unpack_from('<H',d,p+8)[0] == i,'failed stored preset tag')
    return (sha(pa),sha(pb))


def events(plan):
    p = json.loads(plan.read_text())
    require(p['window_ms'] == [4500,64500] and len(p['events']) == 256, 'wrong minute fixture')
    result=[]
    for t,h in p['events']:
        m=bytes.fromhex(h)
        require(type(t) is int and len(m)==3 and m[0]&15 in (1,2) and m[0]&240 in (128,144,176,224),'invalid MIDI event')
        result.append((t,m))
    return result


def terminal(run, nm, objdump, elf, want):
    require(sha(run/'run.fwsc') == sha(elf.parent.parent/'x0x-smk37.fwsc'),'run package differs from ELF build package')
    def sizes(text):
        result={}
        for ln in text.splitlines():
            fields=ln.split()
            if len(fields)==4:
                at,sz,_,k=fields
                result[k]=(int(at,16),int(sz,16))
        return result
    sy=sizes(subprocess.check_output([nm,'-S',str(elf)],text=True))
    local={}
    for ln in (run/'symbols').read_text().splitlines():
        p=ln.split()
        if len(p) in (3,4):
            local[p[-1]]=int(p[0],16)
    keys=('original_bass','arp_pending_flag','bass_named_preset','x0x_dbg')
    require(all(k in sy and k in local and local[k]==sy[k][0] for k in keys),'missing or mismatched runtime symbols')
    asm=subprocess.check_output([objdump,'-d','--disassemble-symbols=arp_engaged,arp_snapshot',str(elf)],text=True)
    require('<arp_engaged>:' in asm and '<arp_snapshot>:' in asm,'exact ARP accessor is absent')
    en, snap=asm.split('<arp_engaged>:',1)[1].split('<arp_snapshot>:',1)
    on=re.search(r'r0 = r0 \+ (\d+)[^\n]*\n[^\n]*r0 = b\[r0\+0\] \(u\)[^\n]*\n[^\n]*if \(r0 == 0\)',en)
    kind=re.search(r'r1 = r1 \+ (\d+)[^\n]*\n[^\n]*r1 = b\[r1\+0\] \(u\)',en)
    mul=re.search(r'r0 = r6 \* 0x([a-fA-F0-9]+)',snap)
    require(on and kind and mul,'unrecognized terminal ARP accessor disassembly')
    on,kind,stride=int(on[1]),int(kind[1]),int(mul[1],16)
    base,size=sy['original_bass']
    require(size==2*stride and 0<on<kind<stride and re.search(r'r1 = r0 \+ '+str(on)+r'\b',snap)
            and re.search(r'r1 = '+str(base)+r'\b',snap), 'compiled stride/ARP offset not independently confirmed')
    require(sy['bass_named_preset'][1]==4 and sy['arp_pending_flag'][1]==2, 'invalid per-lane symbol sizes')
    ram=(run/'ram').read_bytes()
    require(len(ram)==0x100000,'wrong terminal RAM size')
    def at(addr,n):
        o=addr-0x1c00000
        require(0<=o and o+n<=len(ram),'symbol outside captured RAM')
        return ram[o:o+n]
    require(at(sy['x0x_dbg'][0],4)==b'1GBD','wrong debug signature')
    got=struct.unpack('<2h',at(sy['bass_named_preset'][0],4))
    require(got==want, f'wrong live preset indices {got}')
    config=[at(base+i*stride+on,1)[0] for i in (0,1)]
    kinds=[at(base+i*stride+kind,1)[0] for i in (0,1)]
    require(kinds==[2,2] and config==[0,0] and at(sy['arp_pending_flag'][0],2)==b'\0\0','non-S1, live ARP or pending edit')
    return {'presets':got,'kind':kinds,'terminal_arp_on':config,'arp_offset':on,'owner_stride':stride,'elf_sha':sha(elf)}


def check(run, exp, proj_sha, ns, want):
    stage=dict(zip(*(iter((run.parent/(run.name+'.stage')).read_text().split()),)*2))
    require(stage.get('project')==proj_sha,'stage project digest differs')
    flash=sha(run/'flash.bin')
    require(stage.get('input')==flash==(run/'original.sha').read_text().split()[0],'NOR/stage provenance differs')
    tape=[(int(t),bytes.fromhex(h)) for t,h in (entry.split(':') for entry in (run/'tape.txt').read_text().strip().split(';'))]
    require(tape==exp,'staged tape differs from expected MIDI timestamps/bytes/order')
    log=(run/'run.log').read_text()
    require('flash: 0 erases / programs' in log,'no completed NOR receipt')
    sent=[(int(t),bytes.fromhex(h)) for t,h in re.findall(r'\[ *(\d+) ms\] usb out: +([0-9A-Fa-f ]+)',log)]
    require([m for t,m in sent]==[m for t,m in exp],'sent MIDI not complete/matching')
    delta=[a-b for (a,_),(b,_) in zip(sent,exp)]
    result=terminal(run,ns.nm,ns.objdump,ns.elf,want)
    result.update(stage=stage, sent_count=len(sent),dispatch_delay_logged_ms=[min(delta),max(delta)])
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('fixture',type=Path); p.add_argument('forward',type=Path); p.add_argument('reverse',type=Path)
    p.add_argument('--elf',required=True,type=Path); p.add_argument('--nm',required=True,type=Path)
    p.add_argument('--objdump',required=True,type=Path); p.add_argument('--offset-ms',type=int,choices=(0,4700),default=0)
    ns=p.parse_args()
    pro=project(ns.fixture)
    a=events(ns.fixture/'plan.json'); b=events(ns.fixture/'mirrored-plan.json')
    require(b==[(t,bytes([m[0]^3])+m[1:]) for t,m in a],'mirror is not exact')
    def shift(es):
        return [(t+ns.offset_ms,m) for t,m in es]
    x=check(ns.forward,shift(a),pro[0],ns,(867,900));y=check(ns.reverse,shift(b),pro[1],ns,(900,867))
    require(all(x['stage'][k]==y['stage'][k] for k in ('loader','ctl')),'loader/controller differs')
    print(json.dumps({'forward':x,'reverse':y,'scope':'staged project/tape, emitted MIDI, terminal preset and runtime ARP; not application timing, continuous ARP, sound or deadlines'},indent=2))


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,IndexError,struct.error,subprocess.CalledProcessError) as e:
        sys.exit('UNVERIFIED: '+str(e))
