import ctypes,hashlib,json,sys
from pathlib import Path
from pack import pack
root,out=map(Path,sys.argv[1:])
lib=ctypes.CDLL(str(out/'decoder.so'))
d=lib.decode;d.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]
def check(b,z,n):
    out=ctypes.create_string_buffer(n+8)
    out[n:n+8]=b'G'*8
    ok=d(z,len(z),out,n)
    assert out.raw[n:]==b'G'*8
    if ok and b is not None: assert out.raw[:n]==b
    return ok
rows={}
for model,tag in (('pro','smk37'),('elite','smk37-elite')):
    b=root/f'build/nightly-direct-{model}'/tag
    rows[model]={}
    for name in ('ramtext.bin','c1text.bin','data.bin'):
        p=b/name
        if not p.exists():continue
        raw=p.read_bytes(); z=pack(raw)
        assert check(raw,z,len(raw))
        assert not check(None,z[:-1],len(raw))
        assert not check(None,z,len(raw)-1)
        rows[model][name]={'raw_bytes':len(raw),'packed_bytes':len(z),'saved_gross':len(raw)-len(z),
                           'raw_sha256':hashlib.sha256(raw).hexdigest()}
    a=rows[model]
    a['gross_sum']=sum(v['saved_gross'] for v in a.values())
for z in (b'\x80\x00\x00',b'\x80\x01\x00',b'\xff\x01',b'\x7f\x01'):
    assert not check(None,z,128)
assert check(b'A'*400,pack(b'A'*400),400)
print(json.dumps(rows,indent=2))
