#!/usr/bin/env python3
"""909 SD AMP keeps DECAY + the time, and must not regain the leftover D nn%."""
import os,signal,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2];out=root/'build/host/drum-amp-caption';out.mkdir(parents=True,exist_ok=True)
s=(root/'firmware/src/app/ui.c').read_text()
decay='text_r(vx-5,base_y(&FONT_XS,y,&FONT_T),&FONT_T,"DECAY",edited?SOUND_INK:SOUND_GRAY);'
readout='dv_readout(label,r,raw);'
if s.count(decay)!=1: raise SystemExit('missing/duplicate AMP DECAY caption')
if s.count("physical_stage_label(label,0,'D',raw);")!=0: raise SystemExit('leftover D caption returned')
# Isolated draw_adsr_inline is level_time==0. The only remaining D-path owner is the ADSR row.
if s.count(readout)<1: raise SystemExit('missing AMP time readout')
amp_else="    } else {\n    char label[32];\n    int raw=matrix_value(r);\n    dv_readout(label,r,raw);\n"
if s.count(amp_else)!=1: raise SystemExit('AMP level_time==0 owner missing')
mutations=[
 ('missing-amp-decay',decay,'(void)vx;'),
 ('leftover-d-caption',amp_else,amp_else.replace(
     'int raw=matrix_value(r);\n    dv_readout(label,r,raw);\n',
     "int raw=matrix_value(r);\n    physical_stage_label(label,0,'D',raw);\n    text_c(75,y+8,&FONT_T,label,edited?SOUND_INK:SOUND_GRAY);\n    dv_readout(label,r,raw);\n")),
]
for name,old,new in mutations:
 with tempfile.TemporaryDirectory(prefix='amp-caption-negative-') as d:
  f=Path(d)/'ui.c';f.write_text(s.replace(old,new,1))
  env=dict(os.environ,SMC_UI_TEST_FILE='tests/host/ui_drum_amp_graph_test.c',SMC_UI_OUT=str(out/name),X0X_HOST_DEFS=os.environ.get('X0X_HOST_DEFS','')+' -DX0X_HOST_UI_SOURCE="'+str(f)+'"')
  p=subprocess.Popen(['sh','tests/host/smc_ui_test.sh'],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
  try:output,_=p.communicate(timeout=100)
  except subprocess.TimeoutExpired:
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   output,_=p.communicate();(out/(name+'.log')).write_text(output);raise SystemExit('mutant timeout, not an accepted negative')
  (out/(name+'.log')).write_text(output)
  needle='AMP_DECAY_CAPTION_MISSING' if name=='missing-amp-decay' else 'AMP_LEFTOVER_D_CAPTION_PRESENT'
  if p.returncode==0 or needle not in output or 'FAIL ' not in output:raise SystemExit('wrong runtime rejection '+name+'\n'+output[-2000:])
print('PASS missing DECAY and leftover D caption rejected by real pixel oracle')
