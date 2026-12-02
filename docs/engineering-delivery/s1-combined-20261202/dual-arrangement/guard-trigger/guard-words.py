import os,subprocess,sys
keys={'eng_guard_count':4,'guard_avg_q8':4,'guard_on':4,'guard_applied':1,
      'eng_job_arg':4,'eng_stage':4,'eng_c1_mask':1,'eng_c1_next':1,'eng_808_body':1,
      'eng_fx_done':4,'eng_fx_n':4,'audio_xruns':4}
w={}
for line in subprocess.check_output([os.environ['JIELI_TOOLCHAIN']+'/pi32v2/bin/nm','-nS',sys.argv[1]],text=True).splitlines():
 p=line.split()
 if len(p)!=4: continue
 a,n=int(p[0],16),int(p[1],16)
 if p[-1] in keys:
  assert n==keys[p[-1]],p
  w[p[-1]]=(a,n)
 if p[-1]=='x0x_dbg':
  assert n==52
  w.update(halves=(a+4,4),last_us=(a+32,4),peak_us=(a+8,4),load_q8=(a+36,4))
 if p[-1]=='bass_render_ok':
  assert n==2
  w.update(bass_A=(a,1),bass_B=(a+1,1))
assert set(keys)<=set(w),keys.keys()-w.keys()
for k,(a,n) in w.items(): print(k,f'{a:x}:{n}')
