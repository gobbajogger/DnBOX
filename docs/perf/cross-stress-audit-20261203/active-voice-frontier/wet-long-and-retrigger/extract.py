import os,sys,re
from pathlib import Path
base=Path(os.environ['FIRMWARE_ROOT'])/'firmware/src/app'
runtime=(base/'original_runtime.c').read_text()
p=runtime.index('int original_runtime_key(')
q=runtime.index('\nint original_runtime_release_source(',p)
Path('key.inc').write_text(runtime[p:q])
for label,path in [('old',base/'engine.c'),('new',Path(sys.argv[1]) if len(sys.argv)>1 else base/'engine.c')]:
 s=path.read_text(); a=s.index('                unsigned velocity = ty == 0x90 ? d2 : 0;'); b=s.index('            } else if (ty == 0xb0 && d1 == 1)',a)
 chunk=s[a:b].replace(' continue;', ' return;')
 chunk=re.sub(r"#if DNBOX_DIAG_MIDI_NOTEOFF_HELD_SCAN\n(.*?)#else\n.*?#endif",r"\1",chunk,flags=re.S)
 assert chunk.count('held |= original_bass[k].keys[src][key]')==1
 chunk=re.sub(r'held \|= original_bass\[k\].keys\[src\]\[key\];',r'held |= probe(original_bass[k].keys[src][key]);',chunk)
 Path(label+'.inc').write_text(chunk)
