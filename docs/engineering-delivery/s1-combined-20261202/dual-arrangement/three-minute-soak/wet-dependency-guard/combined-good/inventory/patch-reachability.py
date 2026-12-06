#!/usr/bin/env python3
"""Read-only patch application checks in both directions. No patch is applied."""
from pathlib import Path
import concurrent.futures,json,subprocess,sys
def check(src,patch,reverse):
    args=['git','apply','--check','--unsafe-paths']+(['--reverse'] if reverse else [])+[str(patch)]
    p=subprocess.run(args,cwd=src,capture_output=True,text=True,timeout=10)
    return p.returncode==0
d=Path(sys.argv[1]).resolve(); src=Path(sys.argv[2]).resolve()
a=json.loads(Path(sys.argv[3]).read_text())
def run(row):
    name=row['patch']; p=d/name
    return {'patch':name,'forward_context_matches':check(src,p,False),
                        'reverse_context_matches':check(src,p,True)}
with concurrent.futures.ThreadPoolExecutor(4) as ex:
    print(json.dumps(list(ex.map(run,a['records'])),indent=2))
