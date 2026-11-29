"""Offline checks. Supply the canonical original_synth directory, including private inputs."""
import ctypes
import hashlib
import re
import shutil
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import build
import fittab_factory as ft
import fm1_install as install
import fm1pkg_make as pkg
import gen_chicago_factory_col

synth = Path(sys.argv[1]).resolve()
asset = ft.expected_payload(synth)
legacy = build.fittab_image()
sector = build.fittab_image(asset)
assert hashlib.sha256(asset).hexdigest() == '91bb4cd128dcea5d420251654e8a5ad1c2d7a5e6377494aeca806a25720cd9c5'
assert sector[:1404] == legacy[:1404] and sector[3865:] == b'\xff' * 231
assert not build.fittab_problems(sector, asset)
assert build.fittab_problems(legacy, asset) and build.fittab_problems(sector)
for k in range(4096):
    bad = bytearray(sector)
    bad[k] ^= 1
    assert build.fittab_problems(bad, asset), k
logical = install.logical_image(pkg.ufw(bytes(0x9d000), bytes(2048), 'SMK-37 Elite_900', fittab=sector))
assert install.package_damage(logical) is None and install.package_fittab(logical) == sector
# Simulate the post-reboot editor. Old implementations ignore selector 1.
class Link:
    def __init__(self, installed, extension, valid=True):
        self.region,self.extension,self.valid = installed,extension,valid
        self.calls=[]
    def drain(self): pass
    def send(self, frame):
        args=bytes(frame[len(install.ED_HDR)+1:-1])
        self.calls.append(args)
        off=ft.HEADER if args==b'\1' and self.extension else 0
        body=bytes(x for b in self.region[off:off+16] for x in (b&127,b>>7))
        self.reply=install.ED_HDR+bytes([install.ED_FITTAB,self.valid])+body+b'\xf7'
        return True
    def read(self,timeout):return self.reply

link=Link(sector,True)
assert install.fittab_readback(link,sector)==legacy[:16] and link.calls==[b'',b'\1']
assert install.fittab_readback(Link(legacy,False),legacy)==legacy[:16]
for mock in (Link(legacy,False),Link(legacy,True),Link(sector,True,False)):
    try: install.fittab_readback(mock,sector)
    except install.InstallError: pass
    else: raise AssertionError('invalid post-install readback accepted')

def check_preset_values(array_bytes):
    """Compare decoded factory cells with the independent original binary32 metadata."""
    def fword(value):
        return struct.unpack('<I', struct.pack('<f', value))[0]

    chicago_source = (synth / 'chicago_program_private.h').read_text()
    dict_text = re.search(r'original_chicago_factory_dictionary\[309\]\s*=\s*\{([^}]+)\}', chicago_source)[1]
    dictionary = [fword(float.fromhex(s.strip().removesuffix('f'))) for s in dict_text.split(',') if s.strip()]
    old_codes_text = re.search(r'original_chicago_factory_codes\[2005\]\s*=\s*\{([^}]+)\}', chicago_source)[1]
    old_codes = int.from_bytes(bytes(int(s.strip()) for s in old_codes_text.split(',') if s.strip()), 'little')
    descriptors = struct.unpack('<22H', array_bytes['chi_factory_cols'])
    grid = int.from_bytes(array_bytes['chi_factory_grid'], 'little')
    raw_words = struct.unpack('<67I', array_bytes['chi_factory_raw'])
    codes = array_bytes['chi_factory_codes']
    chicago_compares = 0
    for factory in range(81):
        for parameter in range(22):
            descriptor = descriptors[parameter]
            width, offset = descriptor >> 12, descriptor & 4095
            column = codes[offset:]
            if width == 9:
                rank = (int.from_bytes(column, 'little') >> (factory*9)) & 511
            else:
                ranks = int.from_bytes(column[1+2*column[0]:], 'little')
                index = (ranks >> (factory*width)) & ((1<<width)-1) if width else 0
                rank = struct.unpack_from('<H', column, 1+2*index)[0]
            if rank < 128:
                actual = fword(rank/127)
            elif rank < 242:
                actual = fword(((grid >> ((rank-128)*10)) & 1023)/1000)
            else:
                actual = raw_words[rank-242]
            expected = dictionary[(old_codes >> (9*(factory*22+parameter))) & 511]
            assert actual == expected, ('Chicago',factory,parameter)
            chicago_compares += 1

    miami_source = (synth / 'miami_program_private.h').read_text()
    macro = re.search(r'original_miami_factory_macro\[30\]\[18\]\s*=\s*\{(.*?)\};', miami_source,re.S)[1]
    macro_values = [fword(float.fromhex(s[:-1])) for s in re.findall(r'[-+]?0x[\da-f]+\.[\da-f]*p[-+]?\d+f',macro)]
    assert len(macro_values) == 540
    words_text = re.search(r'original_program_value_words\[227\]\s*=\s*\{([^}]+)\}',(synth / 'program_values_compact.h').read_text())[1]
    words = [int(s.strip().removesuffix('u'),0) for s in words_text.split(',') if s.strip()]
    miami_compares = 0
    for factory in range(30):
        for parameter in range(18):
            actual = (words[array_bytes['compact_miami_factory_codes'][factory*16+parameter]]
                      if parameter<16 else 0x3f000000 if parameter==16 else 0)
            assert actual == macro_values[factory*18+parameter], ('Miami',factory,parameter)
            miami_compares += 1
    assert chicago_compares == 1782 and miami_compares == 540

with tempfile.TemporaryDirectory() as temp:
    t=Path(temp); ft.write_declarations(t)
    web=synth.parents[1]/'web'
    (t/'package.json').write_text('{"type":"module"}')
    shutil.copyfile(ROOT/'web/fm1ota.js',t/'fm1ota.js')
    shutil.copyfile(web/'fm1pkg.js',t/'fm1pkg.js')
    (t/'sector.bin').write_bytes(sector)
    subprocess.run(['node',Path(__file__).with_name('fittab_factory_web.mjs'),t/'fm1ota.js',t/'sector.bin'],check=True)
    gen_chicago_factory_col.generate(synth/'chicago_program_private.h',t/'original_chicago_factory_col.inc')
    # Compile both real readers under the header-injection arrangement and inspect every byte.
    for unit in ('chicago_program','miami_program'):
        subprocess.run(['cc','-O2','-fno-fast-math','-ffp-contract=off','-DX0X_CHI_FACTORY_COL=1',
                        '-I',t,'-I',synth,'-include',t/(unit+'_placement.h'),
                        '-c',synth/(unit+'.c'),'-o',t/(unit+'.o')],check=True)
    actual=b''
    extracted={}
    for name,_,n in ft.ARRAYS:
        unit='miami_program' if name.startswith('compact_miami') else 'chicago_program'
        subprocess.run(['objcopy','--dump-section',f'.fittab_const.{name}={t/name}',t/(unit+'.o'),t/'copy.o'],check=True)
        extracted[name]=(t/name).read_bytes()
        actual+=extracted[name]
    assert actual==asset
    check_preset_values(extracted)
    # Test the live C gate directly, including bounds and stale build identity.
    c=t/'validate.c'; lib=t/'validate.so'
    c.write_text(f'#define FITTAB_LEN 1388u\n#define FITTAB_CRC32 {zlib.crc32(legacy[16:1404])}u\n'
                 f'#define FITTAB_FACTORY_CRC {zlib.crc32(asset)}u\n#include "app/fittab.h"\n'
                 'int validate(const unsigned char *p, unsigned n){return fittab_factory_valid(p,n);}\n')
    subprocess.run(['cc','-shared','-fPIC','-O2','-I',ROOT/'firmware/src',c,'-o',lib],check=True)
    valid=ctypes.CDLL(str(lib)).validate
    valid.argtypes=(ctypes.c_char_p,ctypes.c_uint)
    assert valid(sector,4096) and not valid(legacy,4096) and not valid(sector,3864)
    for k in [*range(1404),*range(ft.HEADER,ft.DATA+ft.LENGTH)]:
        bad=bytearray(sector);bad[k]^=1;assert not valid(bytes(bad),4096),k
    stale=bytearray(sector);stale[ft.DATA]^=1
    crc=zlib.crc32(stale[ft.DATA:ft.DATA+ft.LENGTH])
    struct.pack_into('<II',stale,ft.HEADER+8,crc,crc)
    assert not valid(bytes(stale),4096)
print('PASS: 2441 host object bytes, 1782 Chicago and 540 Miami factory words, 4096 sector bit flips, 3861 live-validator bit flips, bounds and stale CRC, FWSC type102 round trip, legacy/current/old-firmware installer challenges.')
