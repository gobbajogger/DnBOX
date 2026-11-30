#!/usr/bin/env python3
"""Read-only release review with a parser independent of the package composer."""
import argparse
import binascii
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import zlib


def digest(b):
    return hashlib.sha256(b).hexdigest()


def crc16(b):
    return binascii.crc_hqx(b, 0)


def cipher(b, key=0xffff):
    out = bytearray(b)
    for i in range(len(out)):
        out[i] ^= key & 0xff
        key = ((key << 1) ^ (0x1021 if key & 0x8000 else 0)) & 0xffff
    return bytes(out)


def sfc(b, key, relative=0):
    return b''.join(cipher(b[i:i+32], key ^ ((i+relative) >> 2))
                    for i in range(0, len(b), 32))


def u16(b, off=0):
    return struct.unpack_from('<H', b, off)[0]


def u32(b, off=0):
    return struct.unpack_from('<I', b, off)[0]


def parse(path, model):
    raw = path.read_bytes()
    marks = [raw[48*i+47] for i in range(20)]
    used = next((i for i, x in enumerate(marks) if x == 0x7d), 20)
    assert all(x == 0x7d for x in marks[used:])
    product = ''.join(chr((marks[i]-i-1) & 0xff) for i in range(used))
    assert product == f'SMK-37 {model.title()}_900', product
    logical = b''.join(raw[48*i:48*i+47] for i in range(20)) + raw[960:]
    head = cipher(logical[:64])
    assert crc16(head[2:]) == u16(head)
    assert u32(head, 4) == len(logical)
    assert head[16:22] == b'AC791N'
    count = u16(head, 8)
    assert count == 7
    file_list = logical[64:64+80*count]
    assert crc16(file_list) == u16(head, 2)
    want = [(0, 'flash.bin', 0x9d000), (100, 'ota.bin', None),
            (101, 'xdata.bin', 0x2000), (104, 's1-head.bin', 0x11000),
            (105, 's1-tail.bin', 0x4000), (106, 'break1.bin', 60237),
            (107, 'break2.bin', 50061)]
    sections = {}
    previous = 64+80*count
    for i, (typ, name, size) in enumerate(want):
        entry = cipher(file_list[80*i:80*(i+1)])
        assert (u16(entry), u16(entry, 2)) == (typ, i)
        assert entry[64:80].split(b'\0')[0].decode() == name
        off, n, padded = struct.unpack_from('<III', entry, 8)
        assert off % 256 == 0 and off >= previous and off+n <= len(logical)
        assert n > 0 and (size is None or size == n) and padded == (n+31) & ~31
        data = logical[off:off+n]
        assert crc16(data) == u16(entry, 4), name
        sections[typ] = dict(name=name, data=data, offset=off, crc16=f'{crc16(data):04x}')
        previous = off+n
    assert previous == len(logical)
    flash = sections[0]['data']
    flash_head = cipher(flash[:32])
    assert crc16(flash_head[2:]) == u16(flash_head)
    entries = [cipher(flash[32+i*32:64+i*32]) for i in range(4)]
    for e in entries:
        assert crc16(e[2:]) == u16(e)
    isd = entries[1]
    assert isd[16:32].startswith(b'isd_config.ini')
    off, n = struct.unpack_from('<II', isd, 4)
    assert off >= 0xa0 and off+n <= 0x4000
    blob = flash[off:off+n]
    assert crc16(blob) == u16(isd, 2) and crc16(blob[:32]) == u16(blob, 32)
    key_blob = blob[:32]
    threshold = sum(key_blob[:16]) & 0xff
    threshold = 0xaa if threshold >= 0xe0 else 0x55 if threshold <= 0x10 else threshold
    key = sum(1 << i for i in range(16) if (key_blob[16+i] ^ key_blob[15-i]) < threshold)
    area_head = sfc(flash[0x4000:0x4020], key)
    assert u32(area_head, 4) == 0x02000120
    assert area_head[16:32].startswith(b'app_area_head')
    block = u32(area_head, 8)
    n = (block+31) & ~31
    area = sfc(flash[0x4000:0x4000+n], key)
    assert crc16(area[2:32]) == u16(area)
    assert crc16(area[32:block]) == u16(area, 2)
    assert struct.unpack_from('<II', area, 36) == (0x120, 0x97400)
    assert area[48:64].startswith(b'app.bin')
    assert crc16(area[34:64]) == u16(area, 32)
    assert crc16(area[0x120:0x97520]) == u16(area, 34)
    versions = set(re.findall(rb'DnBOX ([0-9.]+)  MEM ', area[0x120:0x87000]))
    assert versions == {b'0.0.31'}
    for image in (area, flash, logical):
        for enc in ('ascii', 'utf-16-le', 'utf-16-be'):
            assert 'DnBOX DEV'.encode(enc) not in image
    slot_map = flash[0x9cf00:0x9cf30]
    assert slot_map[:16] == b'X0X-SLOTMAP-1\0\0\0'
    assert u32(slot_map, 16) == 3 and zlib.crc32(slot_map[:44]) == u32(slot_map, 44)
    slots = [struct.unpack_from('<II', slot_map, 20+8*i) for i in range(3)]
    assert slots == [(0xc2000, 0x10000), (0xd6000, 0xd000), (0xb3000, 0x8000)]
    return dict(raw=raw, logical=logical, product=product, sections=sections,
                flash=flash, area=area, n=n, key=key, slots=slots)


def verify_controller(area):
    block = area[0x87000:0x97000]
    values = struct.unpack_from('<IHHIIIIIIIIIIII', block)
    magic, ver, head_size, fw, size, crc, abi, init, poll, slo, shi, rlo, rhi, ilo, ihi = values
    assert (magic, ver, head_size, abi, size) == (0x43423058, 2, 68, 2, 61552)
    image = block[:size]
    assert block[size:] == b'\xff'*(0x10000-size)
    assert zlib.crc32(image[:16]+b'\0'*4+image[20:]) == crc
    assert digest(image) == 'a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984'
    assert 0x02087000+68 <= init < 0x02087000+size
    assert 0x02087000+68 <= poll < 0x02087000+size
    assert 0x01c01800 <= rlo <= slo < shi <= rhi <= 0x01c07f00 and shi % 8 == 0
    assert not any((ilo if n < 32 else ihi) >> (n & 31) & 1 for n in (1,11,16,20,24,37,62,63))
    return dict(size=size, sha256=digest(image), crc32=f'{zlib.crc32(image):08x}',
                block_crc32=f'{zlib.crc32(block):08x}', header_crc32=f'{crc:08x}')


def verify_font(data, header):
    magic, size, crc, identity = struct.unpack_from('<4sIII', data)
    want_len = int(re.search(r'#define FONT_XDATA_LEN (\d+)u', header).group(1))
    want_crc = int(re.search(r'#define FONT_XDATA_CRC32 0x([0-9a-fA-F]+)u', header).group(1), 16)
    assert (magic, size, crc, identity) == (b'XXD1', want_len, want_crc, want_crc)
    assert zlib.crc32(data[16:16+size]) == crc
    assert data[16+size:] == b'\xff'*(8192-16-size)
    return dict(length=size, identity=f'{identity:08x}', spare_bytes=8192-16-size)


def verify_fittab(flash, key):
    data = sfc(flash[0x9bc00:0x9cf00], key, 0x9bc00-0x4000)
    assert struct.unpack_from('<4sIII', data) == (b'FTB1', 1388, 0x0119720c, 0x0119720c)
    magic, size, crc, identity = struct.unpack_from('<4sIII', data, 16)
    assert magic == b'FTR1' and size == 4785
    assert crc == identity == zlib.crc32(data[32:32+size])
    assert data[32+size:] == b'\xff'*47
    return dict(payload_bytes=size, sha256=digest(data), spare_bytes=47)


def verify_elf(path, app, tail, font, flash, key):
    elf = path.read_bytes()
    assert elf[:6] == b'\x7fELF\x01\x01'
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', elf)
    assert h[1] == 2 and h[9] == 32 and h[11] == 40
    sections = [struct.unpack_from('<IIIIIIIIII', elf, h[6]+i*h[11]) for i in range(h[12])]
    names = sections[h[13]]
    strings = elf[names[4]:names[4]+names[5]]
    sections = {strings[s[0]:].split(b'\0')[0].decode(): s for s in sections}
    tail_section = sections['.app_tail']
    assert tail_section[3] == 0x02097000
    assert elf[tail_section[4]:tail_section[4]+tail_section[5]] == tail
    fittab = sfc(flash[0x9bc00:0x9cf00], key, 0x9bc00-0x4000)
    for i in range(h[10]):
        typ, off, va, pa, size, memsize, flags, align = struct.unpack_from('<IIIIIIII', elf, h[5]+i*h[9])
        if typ != 1 or size == 0: continue
        data = elf[off:off+size]
        if 0x02000120 <= pa < 0x02087000:
            offset = pa-0x02000120
            assert offset+size <= len(app)
            assert app[offset:offset+size] == data
        elif pa == 0x020a9000:
            assert data == font[:size]
        elif 0x02097c00 <= pa < 0x02098f00:
            offset = pa-0x02097c00
            assert data == fittab[offset:offset+size]
    bss, pool = sections['.bss'], sections['.pool']
    assert pool[3] == 0x01c53900 and bss[3]+bss[5] <= pool[3]
    ram_free = pool[3]-bss[3]-bss[5]
    pool_margin = 0x01c74000-pool[3]-pool[5]-8192
    assert pool_margin >= 512
    return dict(tail_section_matches=True, load_segments_match=True,
                ordinary_ram_free_bytes=ram_free, pool_margin_bytes=pool_margin)


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()


def check_hash(path, wanted):
    assert digest(Path(path).read_bytes()) == wanted, str(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--validation', type=Path, default=Path('/workspace/scratch/97e11fc05be8/validation'))
    parser.add_argument('--source', default='8de950cef9358805f79a0e0811f947d8e2b99512')
    parser.add_argument('--published-source', default='e747e874cffb3c0fd96d5a06f3e719d0243768e6')
    parser.add_argument('--final', action='store_true')
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('package-review-initial.json'))
    args = parser.parse_args()
    root, source = args.validation, args.validation/'source'
    repo = root.parent/'firmware'
    tree = git(repo, 'rev-parse', args.source+'^{tree}')
    assert tree == git(repo, 'rev-parse', args.published_source+'^{tree}')
    assert git(source, 'rev-parse', 'HEAD') == args.source
    assert git(source, 'rev-parse', 'HEAD^{tree}') == tree
    assert not git(source, 'status', '--porcelain')
    result = json.loads((root/'result.json').read_text())
    manifest = json.loads((root/'package-manifest.json').read_text())
    native = json.loads((root/'native-build.json').read_text())
    checks = json.loads((root/'package-checks.json').read_text())
    loader = json.loads((root/'preserved-loader-build.json').read_text())
    emulator = json.loads((root/'emulator-results.json').read_text())
    assert result['source_commit'] == native['source']['commit'] == args.source
    assert result['source_tree'] == native['source']['tree'] == tree
    for item in result['evidence'].values(): check_hash(item['path'], item['sha256'])
    for item in native['inputs'].values():
        check_hash(item['source'], item['sha256'])
        check_hash(item['copy'], item['sha256'])
    for rel, sha in native['build_sources'].items(): check_hash(source/rel, sha)
    for rel, sha in loader['sources_sha256'].items(): check_hash(source/rel, sha)
    for item in checks['checks']:
        assert item['exit'] == 0, item['name']
        check_hash(item['log'], item['sha256'])
    assert 'DNBOX_SAFE_MODE_RECOVERY=1' in loader['compiler_defines']
    receipt = dict(source_commit=args.source, published_source_commit=args.published_source,
                   source_tree=tree, independent_parser=True, package_log_hashes_verified=len(checks['checks']), models={})
    for model in ('elite', 'pro'):
        rec = manifest[model]
        assert rec['source_commit'] == args.source and rec['source_tree'] == tree
        current = parse(root/'packages'/f'DnBOX-0.0.31-SMK37-{model.title()}.fwsc', model)
        previous = parse(root/'inputs'/f'published-{model}.fwsc', model)
        assert digest(current['raw']) == rec['candidate']['sha256'] == result['models'][model]['package_sha256']
        assert digest(previous['raw']) == rec['published_sha256']
        assert len(current['raw']) == rec['candidate']['size'] == 857761
        nrec = native['models'][model]
        for item in nrec['artifacts'].values(): check_hash(item['path'], item['sha256'])
        check_hash(nrec['log'], nrec['log_sha256'])
        mdir = Path(nrec['artifacts']['app']['path']).parent
        app, tail = (mdir/'x0x.bin').read_bytes(), (mdir/'app-tail.bin').read_bytes()
        assert current['area'][0x120:0x87000] == app.ljust(0x86ee0, b'\xff')
        assert current['area'][0x97000:0x97520] == tail.ljust(0x520, b'\xff')
        assert args.source[:8].encode() in app
        assert len(tail) == rec['app_tail_size'] == 1266
        assert digest(tail) == rec['app_tail_sha256']
        assert current['area'][0x97000:0x97520] != previous['area'][0x97000:0x97520]
        assert current['n'] == previous['n']
        assert current['flash'][:0x4000] == previous['flash'][:0x4000]
        assert current['flash'][0x4000+current['n']:] == previous['flash'][0x4000+previous['n']:]
        diffs = [i for i,(a,b) in enumerate(zip(current['area'], previous['area'])) if a != b]
        assert all(i < 4 or 32 <= i < 36 or 0x120 <= i < 0x87000 or 0x97000 <= i < 0x97520 for i in diffs)
        for typ, sec in current['sections'].items():
            if typ == 0: continue
            assert sec['data'] == previous['sections'][typ]['data'], sec['name']
        assert current['sections'][100]['data'] == (source/'build/safe-mode-recovery-loader'/model/'ota.bin').read_bytes()
        assert current['sections'][101]['data'] == (mdir/'xdata.img').read_bytes()
        assert current['sections'][106]['data'] == (root/'inputs/slot1.img').read_bytes()
        assert current['sections'][107]['data'] == (root/'inputs/slot2.img').read_bytes()
        pack = (root/'inputs/s1-906.pack').read_bytes()
        assert current['sections'][104]['data'] == pack[:0x11000]
        assert current['sections'][105]['data'] == pack[0x11000:].ljust(0x4000, b'\xff')
        controller = verify_controller(current['area'])
        font = verify_font(current['sections'][101]['data'], (mdir/'gen/felucca_font.h').read_text())
        fittab = verify_fittab(current['flash'], current['key'])
        elf = verify_elf(mdir/'x0x.elf', app, tail, current['sections'][101]['data'], current['flash'], current['key'])
        estage = root/'emulator'/f'{model}-stage'
        erun = root/'emulator'/f'{model}-play24'
        invocation = json.loads((erun/'invocation.json').read_text())
        provenance = json.loads((estage/'provenance.json').read_text())
        seed = (estage/'seed.bin').read_bytes()
        assert invocation['package_sha256'] == provenance['package_sha256'] == digest(current['raw'])
        assert invocation['source_commit'] == args.source
        assert invocation['elf_sha256'] == nrec['artifacts']['elf']['sha256']
        assert (estage/'bench.fwsc').read_bytes() == current['raw']
        assert seed[:0x9d000] == current['flash']
        assert seed[0xad000:0xaf000] == current['sections'][101]['data']
        check_hash(estage/'seed.bin', provenance['final_seed_sha256'])
        check_hash(Path(provenance['baseline_stage'])/'seed.bin', provenance['baseline_seed_sha256'])
        check_hash(invocation['command'][0], invocation['runner_sha256'])
        for rel, sha in emulator[model]['artifact_sha256'].items(): check_hash(erun/rel, sha)
        assert emulator[model] == result['models'][model]['emulator']
        assert emulator[model]['status'] == 'PASS' and all(emulator[model]['criteria'].values())
        assert invocation['environment']['FM1_STRICT'] == invocation['environment']['FM1_NO_SKIP'] == '1'
        receipt['models'][model] = dict(
            sha256=digest(current['raw']), size=len(current['raw']), crc32=f"{zlib.crc32(current['raw']):08x}",
            product=current['product'], app_bytes=len(app), app_xip_spare=0x86ee0-len(app),
            tail_bytes=len(tail), tail_spare=0x520-len(tail), tail_differs_from_published=True,
            all_nonapp_regions_preserved=True, actual_loader_rebuild_matches=True,
            controller=controller, font=font, fittab=fittab, elf=elf, slots=current['slots'],
            emulator_fixture_and_artifact_hashes_verified=True,
            changed_app_area_bytes=len(diffs),
            sections={v['name']:dict(bytes=len(v['data']), sha256=digest(v['data']), crc16=v['crc16']) for v in current['sections'].values()})
    receipt['result'] = 'PASS'
    receipt['limits'] = ['No device boot or writes', 'No full factory parity or product-gate claim',
                         'Installer/catalog review is separate' if args.final else
                         'Final source/package pin and installer review pending']
    args.out.write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
