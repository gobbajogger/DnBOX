"""Compare a complete actual PCM byte stream to a retained gzip capture."""
import gzip,hashlib,json,pathlib,sys
ref=pathlib.Path(sys.argv[1])
h=hashlib.sha256(); r=hashlib.sha256()
count=expected=0;first=None
with gzip.open(ref,'rb') as f:
    while b:=sys.stdin.buffer.read(65536):
        c=f.read(len(b))
        if first is None and b!=c:
            first=count+next((i for i,(x,y) in enumerate(zip(b,c)) if x!=y),len(c))
        count+=len(b);expected+=len(c);h.update(b);r.update(c)
    while c:=f.read(65536):
        if first is None:first=count
        expected+=len(c);r.update(c)
print(json.dumps(dict(equal=first is None and count==expected,pcm_bytes=count,reference_bytes=expected,
                      pcm_sha256=h.hexdigest(),reference_pcm_sha256=r.hexdigest(),first_difference_byte=first)))
