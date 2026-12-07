#!/usr/bin/env python3
"""The standard 808 HANDCLAP page rejects foreign stage text, missing captions, a wrong envelope role and a dead step lane."""
import os,signal,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2]
base=root/'build/host/808-stage-row-mutants';base.mkdir(parents=True,exist_ok=True)
out=Path(tempfile.mkdtemp(prefix='run-',dir=base));(base/'latest-path.txt').write_text(str(out)+'\n')
source=(root/'firmware/src/app/ui.c').read_bytes();inc=(root/'firmware/src/app/ui_drum_voice.inc').read_text()
cap='dv_control_caption(r, center, row_y + 14);'
for name,old,new,marker in [
 ('foreign-stage-text',cap,cap+' if(t==T_808&&v==D8_CP&&k==1)cv_text(13,row_y+40,&FONT_T,"MARACAS AD",gray);','CLAP_FOREIGN_STAGE_TEXT'),
 ('missing-caption',cap,'(void)center;','CLAP_STANDARD_TEXT_MISSING'),
 ('wrong-role','(t==T_808 && v==D8_CP && curve.delay>0))role="TAIL ENV";','(t==T_808 && v==D8_CP && curve.delay>0))role="AMP ENV";','CLAP_STANDARD_TEXT_MISSING'),
 ('dead-step-lane','cv_rect(sx,step_y,11,4,live?C_WHITE:hit?col:SOUND_LINE);','cv_rect(sx,step_y,11,4,hit?col:SOUND_LINE);','STEP_LANE_MISMATCH')]:
 if inc.count(old)!=1:raise SystemExit('missing/duplicate mutation anchor '+name)
 dest=out/name;dest.mkdir();(dest/'ui.c').write_bytes(source);(dest/'ui_drum_voice.inc').write_text(inc.replace(old,new))
 env=dict(os.environ,SMC_UI_OUT=str(dest),SMC_UI_TEST_FILE='tests/host/ui_808_stage_rows_test.c',X0X_HOST_DEFS=f'-I{root}/firmware/src/app -DX0X_HOST_UI_SOURCE="{dest}/ui.c"')
 p=subprocess.Popen(['sh','tests/host/smc_ui_test.sh'],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
 try:log,_=p.communicate(timeout=120)
 except subprocess.TimeoutExpired:
  try:os.killpg(p.pid,signal.SIGKILL)
  except ProcessLookupError:pass
  log,_=p.communicate();(dest/'runtime.log').write_text(log);raise SystemExit('timeout is not a negative pass')
 (dest/'runtime.log').write_text(log)
 if p.returncode==0 or marker not in log or 'FAIL ' not in log:raise SystemExit('missing intended runtime rejection '+name+'\n'+log[-2000:])
print('PASS standard clap page rejects foreign stage text, missing caption, wrong role and dead step lane')
