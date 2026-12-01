from pathlib import Path
import hashlib, subprocess as sp,json,shlex,sys
d=Path(__file__).resolve().parent; f=d.parent/'placement-native-source';sys.dont_write_bytecode=True;sys.path.insert(0,str(f/'tools'))
import add_ctl,fm1_install
p=next((d.parent/'recovery-runtime/package-archive').glob('*Elite.fwsc'))
pack=fm1_install.package_split_bank(add_ctl.logical_of(p.read_bytes())[1]);assert len(pack)==85380 and hashlib.sha256(pack).hexdigest()=='d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43';(d/'factory.pack').write_bytes(pack)
c=json.loads((f/'docs/sound/synthone-idle-20261130/host-final/engine-candidate-command.json').read_text());flags=[v for v in c if v.startswith('-D') and not v.startswith('-DORIGINAL_USE_SOFT_FMA')]
common=['cc','-std=c11','-O2','-fno-fast-math','-ffp-contract=off','-ffunction-sections','-fdata-sections','-Werror=implicit-function-declaration','-Ifirmware/src','-Ifirmware/src/dsp/s1c','-Iexperiments/original_synth','-include','firmware/src/dsp/s1c/s1c_config.h']
for name in ['base','candidate']:
 t=d/name; flags2=flags if '--simple' not in sys.argv else ['-DX0X_HOST','-DX0X_S1C=1','-DDNBOX_S1_SKIP_FIXED=1']
 src=[t/'s1c.c','firmware/src/dsp/s1c/s1u.c','firmware/src/dsp/s1c/s1c_front.c','firmware/src/dsp/s1pack/s1pack.c','firmware/src/app/s1c_part.c','firmware/src/dsp/dnbx_s1_envelope.c']
 cmd=[*common,*flags2,'-DTEST_ENGINE_SOURCE="'+str(t/'s1c.c')+'"',d/'exercise.c',*src[1:],'-Wl,--gc-sections','-lm','-o',t/'exercise']
 print(name,flush=True)
 z=sp.run(cmd,cwd=f,capture_output=True,text=True);(t/'build.log').write_text(z.stdout+z.stderr);z.check_returncode()
 with (t/'run.log').open('w') as out:sp.run([t/'exercise',d/'factory.pack',t/'trace.bin'],stdout=out,stderr=out,check=True)
a=d/'base/trace.bin';b=d/'candidate/trace.bin'
assert a.read_bytes()==b.read_bytes()
print('bytes',a.stat().st_size,hashlib.sha256(a.read_bytes()).hexdigest())
