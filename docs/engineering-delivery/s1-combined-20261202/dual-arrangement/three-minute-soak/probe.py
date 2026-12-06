import os,subprocess
from pathlib import Path
w=Path(__file__).parent
fd=os.memfd_create('trace-probe')
env=dict(os.environ,LD_PRELOAD=str(w/'trace_fd.so'),DNBOX_PRIVATE_TRACE_FD=str(fd),DNBOX_PRIVATE_TRACE_PATH=str(w/'trace-marker'))
subprocess.run(['/usr/bin/python3','-c','import os,sys; f=os.open(sys.argv[1], os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600); os.write(f,b"receipt")',str(w/'trace-marker')],env=env,pass_fds=(fd,),check=True)
assert os.pread(fd,7,0)==b'receipt' and not (w/'trace-marker').exists()
print('anonymous trace write reproduced byte-for-byte')
