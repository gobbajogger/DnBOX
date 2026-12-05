#!/usr/bin/env python3
"""Capture pinned Pro's s1c command only, then compile one unit at a time."""
import os, sys, tempfile, runpy, subprocess, re, json, hashlib
from pathlib import Path
o=Path(__file__).resolve().parent
base=Path('/tmp/dnperf/packed-room-frame-noise')
flags=base.parent/'packed-room-frame-noise-owner/flags.txt'
guard=base/'docs/engineering-delivery/synth-one-realtime-handoff/guarded-dsp'
settings=guard/'realtime-playback/direct-settings.json'
tool=o.parent/'prereqs/toolchain'
os.environ.update(BOARD='smk37',MODEL='pro',X0X_S1C='1',X0X_SYNTHONE_PATCH='1',
  X0X_FITTAB_IN_APP='1',X0X_FITTAB_RODATA='1',X0X_UI_SMALL_CANVAS='1',
  X0X_DEV_PADCAL='0',JIELI_TOOLCHAIN=str(tool),JIELI_DOCKER='0')
sys.dont_write_bytecode=True
sys.path.insert(0,str(base))
os.chdir(base)
from tools import build
assert hashlib.sha256(flags.read_bytes()).hexdigest()=='430d2d6d12f91b12a6b88e901550d5854b1c6cf5d9aff72ab9b0fbf68cdbbbeb'
assert hashlib.sha256(settings.read_bytes()).hexdigest()=='f1751d7d654b7de4a36a4050d85c5379ea0b83615799b8d801a773a1f0a61060'
class PlanCaptured(Exception): pass
def main():
    ordinary=build.app_compile_commands
    build.BOARD='smk37'; build.MODEL='pro'
    build.enable_compact_synthone()
    build.fm1pkg_make.set_board(build.BOARD)
    build.OUT /= 'smk37'
    build.GEN = build.OUT/'gen'
    build.PRODUCT=build.fm1pkg_make.BOARDS['smk37'][2]
    ident=build.nightly_identity('0.0.31','d49d780c24c5f74bcf10a4ff6120127f994a7224')
    build.VERSION=ident['version_macro']; build.GIT_SHA=ident['git_sha']; build.RELEASE_LABEL=None
    def cap(*args):
        units,_=ordinary(*args)
        cmd=next(x for x in units if Path(x[x.index('-c')+1]).name=='s1c.c')
        obtain(cmd)
        raise PlanCaptured()
    build.app_compile_commands=cap
    try: build.build_app()
    except PlanCaptured: return 0
    raise RuntimeError('No compile plan')
def obtain(cmd):
    orig=Path(cmd[cmd.index('-c')+1])
    old=Path(cmd[cmd.index('-o')+1])
    plainbase=o.parent/'dnbox-unlike-voice-cost-worker/native-trial/firmware/src/dsp/s1c/s1c.c'
    rows={}
    with tempfile.TemporaryDirectory(prefix='.pi32.',dir=o) as temp:
        temp=Path(temp)
        plainbase=temp/'plain02.c'
        plainbase.write_bytes(orig.read_bytes())
        subprocess.run(['patch',str(plainbase),'-i',str(o.parent/'dnbox-unlike-voice-cost-worker/plain02-env-xip-minsize-hotpair.patch')],check=True)
        for name, src, add in (
            ('base',orig,[]),('candidate',o/'overlay/dsp/s1c/s1c.c',['-DDNBOX_DIAG_S1_FRAME_ACTIVATION=1']),
            ('plain02_hardened_preview',plainbase,['-DDNBOX_DIAG_S1_PLAIN02=1','-DDNBOX_DIAG_S1_PLAIN02_ENV_XIP=1'])):
            if not src.exists(): continue
            out=temp/'s1c.o'
            argv=list(cmd)
            argv[0]=str(tool/'pi32v2/bin/cc')
            argv[argv.index('-c')+1]=str(src)
            argv[argv.index('-o')+1]=str(out)
            argv += ['-I'+str(orig.parent),*add]
            subprocess.run(argv,check=True)
            raw=out.read_bytes()
            baseline_hash=hashlib.sha256(old.read_bytes()).hexdigest()
            row={'lto_bitcode_bytes':len(raw),'lto_sha256':hashlib.sha256(raw).hexdigest(),
                 'archived_base_bitcode_sha256':baseline_hash}
            subprocess.run([x for x in argv if x!='-flto'],check=True)
            row['nonlto_elf_bytes']=out.stat().st_size
            nmp=subprocess.check_output([tool/'pi32v2/bin/nm','-S',out],text=True)
            syms={}
            for ln in nmp.splitlines():
                m=re.fullmatch(r'[0-9a-f]+ ([0-9a-f]+) [tT] (\w+)',ln)
                if m and m[2] in {'voice_run_generic','osc_pair_plain02','voice_generic_env_slow','s1c_render','osc_pair'}:
                    syms[m[2]]=int(m[1],16)
            row['nonlto_symbols']=syms
            dis=subprocess.check_output([tool/'common/bin/objdump','-d','--mcpu=r3',out],text=True)
            sections=subprocess.check_output([tool/'common/bin/objdump','-h',out],text=True)
            section_sizes={x.group(1):int(x.group(2),16) for x in re.finditer(
              r'^\s*\d+\s+(\S+)\s+(\w+)\s+\w+\s+TEXT',sections,re.M)}
            row['nonlto_text_bytes']=sum(section_sizes.values())
            row['nonlto_generic_sram_bytes']=sum(n for sec,n in section_sizes.items() if sec.startswith('.text.s1_generic_sram.'))
            (o/f'{name}.pi32-sections').write_text(sections)
            def fragment(symbol):
                start=dis.index(f'\n{symbol}:\n')
                end=dis.find('\nDisassembly of section',start)
                return dis[start:end if end>=0 else len(dis)]
            (o/f'{name}.pi32-dis').write_text(fragment('voice_run_generic')+'\n')
            rows[name]=row
    (o/'native-object.json').write_text(json.dumps(rows,indent=2)+'\n')
build.main=main
sys.argv=[str(guard/'build-diagnostic.py'),'pro','--profile','nightly-direct-pro','--flags',str(flags),
    '--settings',str(settings),'--nightly-version','0.0.31']
runpy.run_path(sys.argv[0],run_name='__main__')
