"""Bounded native stopped-project measurement; this is not a workload qualification gate."""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import statistics
import struct
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
LAYOUT_KEYS = ('part_size kind status keys keys_bytes arp_on arp_nheld program parameters voices '
               'voice_size voice_count voice_gate voice_stage voice_sustained nheld nlast pool_bytes '
               'seq_playing seq_size phaser_id pan_id delay_on_id delay_mix_id room_on_id room_mix_id').split()
DEBUG_KEYS = 'magic halves max_us nested in_audio late timer_irqs ui_frames last_us cpu_q8 boots stage crash_seen'.split()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('model', choices=('elite', 'pro'))
    parser.add_argument('preset', choices=('init', 'factory0'))
    parser.add_argument('output', type=Path)
    parser.add_argument('--toolchain', type=Path, required=True)
    parser.add_argument('--payloads', type=Path, required=True, help='directory with pinned bank, controller and slot images')
    parser.add_argument('--project-file', type=Path, required=True)
    parser.add_argument('--runner', type=Path, required=True)
    parser.add_argument('--flags', type=Path, default=HERE / 'nightly-direct-flags.txt')
    parser.add_argument('--duration-ms', type=int, default=6000)
    parser.add_argument('--stock', action='store_true')
    parser.add_argument('--after-note', action='store_true', help='MIDI ch2 note60 at2s, off3s; inspect after release')
    parser.add_argument('--expected-source-sha', help='require this s1c.c SHA-256 before snapshotting artifacts')
    args = parser.parse_args()
    source, out = args.source.resolve(), args.output.resolve()
    TOOLCHAIN = args.toolchain.resolve()
    payloads = args.payloads.resolve()
    out.mkdir(parents=True, exist_ok=False)
    (out / 'work').mkdir()
    source_s1c_sha = sha((source / 'firmware/src/dsp/s1c/s1c.c').read_bytes())
    if args.expected_source_sha:
        assert source_s1c_sha == args.expected_source_sha
    source_head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()
    source_diff = subprocess.check_output(['git','diff','HEAD','--'],cwd=source)
    (out/'source.diff').write_bytes(source_diff)
    tag = 'smk37-elite' if args.model == 'elite' else 'smk37'
    build = source / 'build' / f'nightly-direct-{args.model}'
    model = build / tag
    elf = out / 'firmware.elf'
    elf.write_bytes((model / 'x0x.elf').read_bytes())
    app = (model / 'x0x.bin').read_bytes()
    (out/'app.bin').write_bytes(app)
    raw_package = (build / f'x0x-{tag}.fwsc').read_bytes()
    sys.path.insert(0, str(source / 'tools'))
    import add_ctl
    from fm1_rescue import package_flash_image
    controller = (payloads / 'published-controller.bin').read_bytes()
    assert sha(controller) == 'a334208b51f62bc7231ebb76a6de0dfa260033d7f7316e5b92053c540bc1d984'
    package = add_ctl.add(raw_package, controller)
    package_path = out / 'firmware.fwsc'
    package_path.write_bytes(package)
    protected = package_flash_image(package)
    assert len(protected) == 0x9d000
    nor = bytearray(b'\xff' * 0x100000)
    nor[:len(protected)] = protected
    xdata = (model / 'xdata.img').read_bytes()
    assert len(xdata) == 8192
    nor[0xad000:0xaf000] = xdata
    nor[0xaf000:0xaf010] = b'SMK37DATAX0X\0\0\0\0'
    pack = (payloads / 's1-906.pack').read_bytes()
    assert len(pack) == 85380 and sha(pack) == 'd5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43'
    nor[0xe3000:0xf4000] = pack[:0x11000]
    nor[0xd2000:0xd6000] = pack[0x11000:].ljust(0x4000, b'\xff')
    for slot, lo, hi in ((1, 0xc2000, 0xd2000), (2, 0xd6000, 0xe3000)):
        image = (payloads / f'slot{slot}.img').read_bytes()
        assert len(image) <= hi - lo
        nor[lo:hi] = image.ljust(hi-lo, b'\xff')
    project = args.project_file.read_bytes()
    position = 0
    for object_id in range(7):
        size, = struct.unpack_from('<I', project, position)
        position += 4
        payload = project[position:position+size]
        position += size
        assert len(payload) == size <= 3840
        start = 0x9d000 + object_id * 8192
        if payload:
            header = struct.pack('<IHH5I', 0x30583058, object_id, 0, 1, size,
                                 zlib.crc32(payload), 0xffffffff, 0xffffffff)
            nor[start:start+32] = header + struct.pack('<I', zlib.crc32(header))
            nor[start+256:start+256+size] = payload
    assert position == len(project)
    assert nor[:len(protected)] == protected
    seed = bytes(nor)
    (out / 'seed.bin').write_bytes(seed)
    flash = out / 'virtual-nor.bin'
    flash.write_bytes(seed)

    symbols_text = subprocess.check_output([str(TOOLCHAIN / 'pi32v2/bin/nm'), '-S', str(elf)], text=True)
    symbols = {}
    for line in symbols_text.splitlines():
        fields = line.split()
        if len(fields) == 4:
            symbols[fields[3]] = (int(fields[0], 16), int(fields[1], 16))
    assert symbols['abuf'][1] == 8192 and symbols['x0x_dbg'][1] == 52
    flags = shlex.split(args.flags.read_text())
    command = [str(TOOLCHAIN / 'pi32v2/bin/clang'), '-target', 'pi32v2', '-mcpu=r3', '-mfprev1',
               '-Iexperiments/original_synth', '-Ifirmware/src', '-idirafter', str(TOOLCHAIN / 'pi32v2/include'),
               '-DBOARD_SMK37=1', '-DX0X_S1C=1', '-DX0X_SYNTHONE_PATCH=1', *flags,
               '-DX0X_CORE_PLAN=3', '-DDNBOX_S1_SKIP_FIXED=1', '-DDNBOX_S1_LAZY_PEER=1',
               '-DDNBOX_S1_WORK_SPLIT=1', '-DDNBOX_S1_SPLIT_START=2', '-DS1C_SPLIT_SPAN=256u',
               '-c', str(HERE / 'layout.c'), '-o', str(out / 'layout.o')]
    subprocess.run(command, cwd=source, check=True)
    subprocess.run([str(TOOLCHAIN / 'common/bin/objcopy'), '-O', 'binary', '-j', '.rodata',
                    str(out / 'layout.o'), str(out / 'layout.bin')], check=True)
    layout_bytes = (out / 'layout.bin').read_bytes()
    assert len(layout_bytes) == 4 * len(LAYOUT_KEYS)
    layout = dict(zip(LAYOUT_KEYS, struct.unpack(f'<{len(LAYOUT_KEYS)}I', layout_bytes)))
    assert symbols['original_bass'][1] == 2 * layout['part_size']
    assert symbols['seq'][1] == layout['seq_size']
    if args.after_note:
        tail_command = command.copy()
        tail_command[tail_command.index('-c')+1] = str(HERE / 'tail-layout.c')
        tail_command[tail_command.index('-o')+1] = str(out / 'tail-layout.o')
        subprocess.run(tail_command, cwd=source, check=True)
        subprocess.run([str(TOOLCHAIN / 'common/bin/objcopy'), '-O', 'binary', '-j', '.rodata',
                        str(out / 'tail-layout.o'), str(out / 'tail-layout.bin')], check=True)
    runner = args.runner.resolve()
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('FM1_', 'DNBOX_IDLE_'))}
    env.update(FM1_STRICT='1', FM1_NO_SKIP='1', FM1_BENCH_KEYS='', FM1_DUMPRAM=str(out / 'ram.bin'),
               FM1_DNBOX_PCM=str(out / 'stereo.s16le'), FM1_DNBOX_DMA_TRACE=str(out / 'dma.jsonl'),
               FM1_DNBOX_ABUF=f'{symbols["abuf"][0]:x}')
    if args.after_note:
        env['FM1_USB_SEND'] = '2000:913c64;3000:813c00'
    if not args.stock:
        env.update(DNBOX_IDLE_DBG_ADDRESS=f'{symbols["x0x_dbg"][0]:x}', DNBOX_IDLE_CSV=str(out / 'callbacks.csv'))
    command = [str(runner), '--fwsc', str(package_path), '--mhz', '360', '--shot', str(args.duration_ms),
               '--lcd-only', '--flash', str(flash)]
    if args.after_note:
        command.append('--usb')
    with (out / 'run.log').open('w') as log:
        subprocess.run(command, cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    ram = (out / 'ram.bin').read_bytes()
    pcm = (out / 'stereo.s16le').read_bytes()
    debug = dict(zip(DEBUG_KEYS, struct.unpack_from('<13I', ram, symbols['x0x_dbg'][0] - 0x1c00000)))
    parts = []
    for part_index in range(2):
        start = symbols['original_bass'][0] - 0x1c00000 + part_index * layout['part_size']
        part = ram[start:start+layout['part_size']]
        row = {'kind': part[layout['kind']], 'status': struct.unpack_from('<b', part, layout['status'])[0],
               'key_bytes_nonzero': sum(v != 0 for v in part[layout['keys']:layout['keys']+layout['keys_bytes']]),
               'arp_on': part[layout['arp_on']], 'arp_nheld': part[layout['arp_nheld']]}
        if row['kind'] == 2:
            row.update(program=struct.unpack_from('<H', part, layout['program'])[0],
                       nheld=part[layout['nheld']], nlast=part[layout['nlast']],
                       pool_bytes=struct.unpack_from('<I', part, layout['pool_bytes'])[0])
            row['voices'] = [
                {'gate': struct.unpack_from('<f', part, layout['voices'] + voice * layout['voice_size'] + layout['voice_gate'])[0],
                 'stage': part[layout['voices'] + voice * layout['voice_size'] + layout['voice_stage']],
                 'sustained': part[layout['voices'] + voice * layout['voice_size'] + layout['voice_sustained']]}
                for voice in range(layout['voice_count'])]
            for name in ('phaser', 'pan', 'delay_on', 'delay_mix', 'room_on', 'room_mix'):
                row[name] = struct.unpack_from('<f', part, layout['parameters'] + 4 * layout[f'{name}_id'])[0]
        parts.append(row)
    playing = ram[symbols['seq'][0] - 0x1c00000 + layout['seq_playing']]
    fixture = source / 'docs/engineering-delivery/synth-one-realtime-handoff/fixture'
    sys.path.insert(0, str(fixture))
    from dma_score import score_dma_trace
    dma = score_dma_trace(out / 'dma.jsonl', symbols['abuf'][0], pcm_halves=len(pcm)//2048)
    trace = [json.loads(line) for line in (out / 'dma.jsonl').read_text().splitlines()]
    hz = trace[0]['hz']
    assert hz == 360000000 * trace[0]['cycle_ticks']
    assert debug['magic'] == 0x44424731 and debug['boots'] == 1 and debug['crash_seen'] == 0
    assert parts[0]['kind'] == 2 and parts[0]['status'] == 1 and parts[1]['status'] == 1
    assert parts[0]['program'] == (65535 if args.preset == 'init' else 0)
    assert not playing and all(row['key_bytes_nonzero'] == 0 and row['arp_nheld'] == 0 for row in parts)
    assert parts[0]['nheld'] == 0 and all(not voice['gate'] and not voice['stage'] and not voice['sustained'] for voice in parts[0]['voices'])
    assert pcm
    assert any(pcm) if args.after_note else not any(pcm)
    result = {'preset': args.preset, 'model': args.model, 'source_head': source_head,
              'source_s1c_sha256': source_s1c_sha, 'source_diff_sha256': sha(source_diff),
              'duration_ms': args.duration_ms, 'clock_hz': 360000000, 'emulator_ticks_per_cycle': trace[0]['cycle_ticks'],
              'runner_sha256': sha(runner.read_bytes()), 'app_sha256': sha(app),
              'elf_sha256': sha(elf.read_bytes()), 'package_sha256': sha(package), 'project_sha256': sha(project),
              'input_seed_sha256': sha(seed), 'user_region_sha256': sha(seed[0x9d000:]),
              'seed_unchanged': flash.read_bytes() == seed, 'seq_playing': playing, 'parts': parts,
              'debug': debug, 'dma': dma, 'pcm_bytes': len(pcm), 'pcm_all_zero': not any(pcm),
              'artifacts_sha256': {name: sha((out/name).read_bytes()) for name in ('ram.bin','stereo.s16le','dma.jsonl','virtual-nor.bin','work/lcd.ppm')}}
    if 'dnbox_s1_silent_frames' in symbols:
        address, size = symbols['dnbox_s1_silent_frames']
        assert size == 4
        result['s1_silent_frames'] = struct.unpack_from('<I', ram, address - 0x1c00000)[0]
    if not args.stock:
        with (out / 'callbacks.csv').open() as stream:
            callbacks = [{key: int(value) for key,value in row.items()} for row in csv.DictReader(stream)]
        window_start = args.duration_ms-3000 if args.after_note else 3000
        window = [row for row in callbacks if window_start*hz//1000 <= row['tick'] < (args.duration_ms-40)*hz//1000]
        assert window and all(b['halves'] == a['halves']+1 for a,b in zip(window, window[1:]))
        values = [row['last_us'] for row in window]
        result['callback_window'] = {'start_ms': window_start, 'end_ms': args.duration_ms-40,
            'samples': len(values), 'mean_us': statistics.mean(values), 'min_us': min(values),
            'max_us': max(values), 'median_us': statistics.median(values),
            'mean_pct_nominal_11609us': statistics.mean(values)*100/11609,
            'late_delta': window[-1]['late']-window[0]['late'],
            'first_half': window[0]['halves'], 'last_half': window[-1]['halves']}
    if args.after_note:
        region_names = ['crush_v','dlp','hp_y','ra_r0_r1','da_d0_d1','rv_lp',
                        *[f'cmp_{i}_{c}' for i in range(3) for c in range(2)], 'ph_out',
                        *[f'ph_rec_{c}_{q}_history' for c in range(2) for q in range(4)],
                        'dl0_prev','dl1_prev','dl3_prev']
        tail_bytes = (out/'tail-layout.bin').read_bytes()
        offsets = struct.unpack(f'<{len(tail_bytes)//4}I', tail_bytes)
        assert len(offsets) == 2*len(region_names)
        start = symbols['original_bass'][0] - 0x1c00000
        residuals = {}
        for index,name in enumerate(region_names):
            offset,length = offsets[2*index:2*index+2]
            words = struct.unpack_from(f'<{length//4}I',ram,start+offset)
            nonzero = []
            for word_index,word in enumerate(words):
                if word:
                    nonzero.append({'index':word_index,'bits':f'{word:08x}',
                                    'value':struct.unpack('<f',struct.pack('<I',word))[0],
                                    'subnormal':0<(word&0x7fffffff)<0x00800000})
            if nonzero:
                residuals[name] = nonzero
        tail_pcm=pcm[-44118*4:]
        result['after_note'] = {'input_events':env['FM1_USB_SEND'], 'input_transport':'USB MIDI', 'seconds_after_release':(args.duration_ms-3000)/1000,
                               'last_second_pcm_all_zero':not any(tail_pcm),
                               'nonzero_guard_regions':residuals}
    (out / 'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({key: result[key] for key in ('preset','model','seq_playing','pcm_all_zero','debug','callback_window') if key in result}, indent=2))


if __name__ == '__main__':
    main()
