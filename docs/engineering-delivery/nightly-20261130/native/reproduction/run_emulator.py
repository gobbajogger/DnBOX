"""Run the final merged TEST packages in the already pinned public strict emulator."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time

OUT=Path(os.environ.get('DNBOX_VALIDATION_OUT', str(Path(__file__).resolve().parent))).resolve()
SOURCE=OUT/'source'
EMU=Path(os.environ.get('DNBOX_EMULATOR_PATH', '/workspace/scratch/c97819977719/emu-baseline/public-build/release/fm1-live'))
EMU_SHA='ed2f411031677c8b0b1d576b5ab23091e607e5b605edfb26fca3f73af612d0e9'
NM=Path(os.environ.get('DNBOX_BUILD_INPUTS', '/workspace/scratch/5783b5fcc0f0/build-inputs'))/'jieli-linux-toolchains-20260730.1/pi32v2/bin/nm'
sys.path.insert(0,str(SOURCE/'docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
from replay_clock import validate_clock

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
assert sha(EMU)==EMU_SHA

def run(model):
    stage=OUT/'emulator'/f'{model}-stage'
    dest=OUT/'emulator'/f'{model}-play24'
    dest.mkdir(exist_ok=False)
    (dest/'work').mkdir()
    shutil.copy2(stage/'seed.bin',dest/'virtual-nor.bin')
    elf=SOURCE/'build'/f'nightly-direct-{model}'/('smk37-elite' if model=='elite' else 'smk37')/'x0x.elf'
    symbols={}
    for line in subprocess.check_output([str(NM),'-S',str(elf)],text=True).splitlines():
        cells=line.split()
        if len(cells)==4:
            symbols[cells[-1]]=(int(cells[0],16),int(cells[1],16))
    env={k:v for k,v in os.environ.items() if not k.startswith('FM1_')}
    env.update(FM1_STRICT='1',FM1_NO_SKIP='1',FM1_DUMPRAM='ram.bin',FM1_DNBOX_PCM='stereo.s16le',
        FM1_DNBOX_ABUF=hex(symbols['abuf'][0]),FM1_DNBOX_DMA_TRACE='dma.jsonl',
        FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^',
        FM1_USB_SEND='4400:913058;4403:913458;4406:913758;4409:913b58;4412:913e58;4415:914158')
    command=[str(EMU),'--fwsc',str(stage/'bench.fwsc'),'--mhz','360','--shot','24000','--lcd-only','--flash','virtual-nor.bin','--usb']
    invocation={'command':command,'environment':{k:v for k,v in env.items() if k.startswith('FM1_')},
        'runner_sha256':EMU_SHA,'elf_sha256':sha(elf),'package_sha256':sha(stage/'bench.fwsc'),
        'source_commit':'8c92eaa1ea45924d7f121b9de7d7db2be8247b0f','stage':json.loads((stage/'provenance.json').read_text()),
        'duration_ms':24000,'model':model,'method':'Public canonical emulator d4afcda with archived DMA witness; same loaded playback-screen-lag fixture'}
    (dest/'invocation.json').write_text(json.dumps(invocation,indent=2)+'\n')
    start=time.monotonic()
    with (dest/'run.log').open('w') as stream:
        completed=subprocess.run(command,cwd=dest,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=900)
    result={'model':model,'exit':completed.returncode,'wall_seconds':round(time.monotonic()-start,3),
            'duration_ms':24000,'runner_sha256':EMU_SHA,'hardware_tested':False,'status':'FAIL'}
    if completed.returncode==0:
        ram=(dest/'ram.bin').read_bytes()
        def sym(name):
            address,length=symbols[name]
            offset=address-0x1c00000
            return ram[offset:offset+length]
        dbg=struct.unpack('<13I',sym('x0x_dbg'))
        assert dbg[0]==0x44424731
        result.update(ui_frame_starts=dbg[7],max_audio_render_us=dbg[2],firmware_late=dbg[5],
            xruns=int.from_bytes(sym('audio_xruns'),'little'),guard_activations=int.from_bytes(sym('eng_guard_count'),'little'),
            xdata_fonts=int.from_bytes(sym('gfx_xdata_ok'),'little'))
        hits=struct.unpack('<22I',sym('eng_hit_ms'))
        result['rows_triggered']=[sum(v!=0 for v in hits[:11]),sum(v!=0 for v in hits[11:])]
        result['drum_last_hit_ms']=list(hits)
        pcm=dest/'stereo.s16le'
        result.update(score_dma_trace(dest/'dma.jsonl',symbols['abuf'][0],pcm.stat().st_size//2048))
        rows=[json.loads(line) for line in (dest/'dma.jsonl').read_text().splitlines()]
        result.update(validate_clock(rows,duration_ms=24000,coverage_start_ms=1000))
        hz=rows[0]['hz']
        edges=[r for r in rows if r['event']=='dma_edge' and not r['priming']]
        result['min_refill_margin_us']=min((r['scheduled_tick']-r['last_write_tick'])*1e6/hz for r in edges)
        loaded=[r for r in edges if r['scheduled_tick']>=6*hz+result['dma_period_ticks']]
        result['completed_banks_nonzero_after_6s']=[sum(r['retired_nonzero_words']>0 for r in loaded),len(loaded)]
        result['criteria']={
            'all_scored_dma_refills_valid':result['dma_refill_verified'],
            'no_firmware_late_xruns_guards':result['firmware_late']==result['xruns']==result['guard_activations']==0,
            'peak_render_under_10809us':0<result['max_audio_render_us']<=10809,
            'fonts_valid':result['xdata_fonts']==1,
            'all_kit_rows_played':result['rows_triggered']==[11,11],
            'all_loaded_banks_nonzero':result['completed_banks_nonzero_after_6s'][0]==result['completed_banks_nonzero_after_6s'][1]>0,
        }
        result['status']='PASS' if all(result['criteria'].values()) else 'FAIL'
        result['artifact_sha256']={name:sha(dest/name) for name in ('run.log','ram.bin','stereo.s16le','dma.jsonl','work/lcd.ppm')}
    (dest/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

results={}
with ThreadPoolExecutor(max_workers=2) as pool:
    futures={pool.submit(run,m):m for m in ('elite','pro')}
    for f in as_completed(futures):
        model=futures[f]
        try: result=f.result()
        except BaseException as exc:
            result={'model':model,'status':'ERROR','error':str(exc)}
        results[model]=result
        (OUT/'emulator-results.json').write_text(json.dumps(results,indent=2)+'\n')
        print(json.dumps(result),flush=True)
if any(r['status']!='PASS' for r in results.values()):
    raise SystemExit(1)
