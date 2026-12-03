"""List deployed UI references to verify via descriptor and audio-boundary readback."""
import csv,re,sys
from pathlib import Path
src=Path(sys.argv[1]).read_text()
s=src.split('#define S1_EDITOR_CONTROLS(GROUP, BANK, CONTROL)',1)[1].split('\n\n',1)[0]
group=bank=''
found=set()
wr=csv.writer(sys.stdout)
wr.writerow(('direct_editor_row','factory_id','group','bank','control','format',
             'usb_address_7bit','descriptor','apply','active_dsp'))
for rowno, (kind, body) in enumerate(re.findall(r'(GROUP|BANK|CONTROL)\(([^()]*)\)',s)):
 args=[x.strip() for x in body.split(',')]
 if kind=='GROUP':
  group=args[1];continue
 if kind=='BANK':
  bank=args[1];continue
 ident,unit,name=args
 assert group and bank and ident not in found
 found.add(ident)
 wr.writerow((rowno,ident,group,bank,name,unit,
              'eligible to probe' if rowno<128 else 'UI or typed interface required',
              'unverified','unverified','unverified'))
assert len(found)>60
