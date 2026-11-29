#!/usr/bin/env python3
"""Ablation only: test feature cost. Never treat these reduced-feature builds as qualified."""
import hashlib, os, shutil, struct, subprocess, sys, zlib
from pathlib import Path
d, emu = map(Path,sys.argv[1:3]); variant=sys.argv[3]
mode={'delay-only':(True,False),'room-only':(False,True),'neither':(False,False)}
want_delay,want_room=mode[variant]
assert hashlib.sha256(emu.read_bytes()).hexdigest()=='fdd1504d8801a69a95c24226357f4b202bbaa345565c80a1bbf861f69a287017'
run=d/'run'
out=d/variant
out.mkdir()
for x in ('bench.fwsc','inputs.sha256'):
    shutil.copy2(run/x,out/x)
nor=bytearray((run/'flash.bin').read_bytes())
start=0xe5000
pack=bytearray(nor[start:start+61440])
assert hashlib.sha256(pack).hexdigest()=='867381277802511def492ff43db13cc3b59510bc32bc409a49329bda531b7b44'
assert pack[51391]==0x44 and pack[51395]==0x45
if not want_delay: pack[51391]=0x04
if not want_room: pack[51395]=0x41
struct.pack_into('<I',pack,16,zlib.crc32(pack[32:61208]))
expected={'room-only':'6a5846415ff5315feb1a8999f50ddf982cb5e4cb939c4b051bf0edd3191c9ae5','delay-only':'f2a4b82d5f567b4329a347e3fc911076653f2d6c925329dc5b598a2fcd1f049f','neither':'0b56a562b12d9e02bcfbf7bc8a24e50e3cbb567d5c44377426ff0edbd46ceb13'}
assert hashlib.sha256(pack).hexdigest()==expected[variant]
nor[start:start+len(pack)]=pack
(out/'flash.bin').write_bytes(nor)
with (out/'inputs.sha256').open('a') as f: print(hashlib.sha256(nor).hexdigest(),' flash.bin (ablation replacement)',file=f)
env=dict(PATH=os.environ['PATH'],HOME=str(out),TMPDIR=str(out),FM1_STRICT='1',FM1_NO_SKIP='1',FM1_DUMPRAM='ram.bin',FM1_BENCH_KEYS='3550:SEQPLAY,3600:SEQPLAY^',FM1_USB_SEND='4400:913058;4403:913458;4406:913758;4409:913b58;4412:913e58;4415:914158')
with (out/'run.log').open('wb') as log:
    subprocess.run([str(emu),'--fwsc','bench.fwsc','--mhz','360','--usb','--lcd-only','--shot','8000','--record','-','--flash','flash.bin'],env=env,cwd=out,stdout=subprocess.DEVNULL,stderr=log,check=True)
