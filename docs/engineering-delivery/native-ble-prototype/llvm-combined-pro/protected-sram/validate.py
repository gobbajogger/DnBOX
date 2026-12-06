import os, subprocess, pathlib
root=pathlib.Path('.')
def check(name, sizes, expected, message=None):
    text=''
    for sec, size in zip(('radio','boot','hot','delay','queue'), sizes):
        if not size: continue
        flags='ax' if sec in ('boot','hot') else 'aw'
        typ='progbits' if flags=='ax' else 'nobits'
        text+=f'.section .test_{sec},"{flags}",@{typ}\n.zero {size}\n'
    s=root/f'{name}.S'; s.write_text(text)
    o=root/f'{name}.o'
    subprocess.run([os.environ['CC'],'-target','pi32v2','-mcpu=r3','-c',str(s),'-o',str(o)],check=True)
    r=subprocess.run([os.environ['LD'],'-T','native-sram-layout.ld',str(o),'-o',f'{name}.elf'],text=True,capture_output=True)
    assert (r.returncode==0)==expected, (name,r.stderr)
    if message: assert message in r.stderr, (name,r.stderr)
    print(name, 'accepted' if expected else 'rejected')
    if not expected:return
    t=subprocess.check_output([os.environ['NM'],f'{name}.elf'],text=True)
    syms={w[2]:int(w[0],16) for ln in t.splitlines() if len(w:=ln.split())==3 and w[2].startswith('__')}
    for k in ('__radio_end','__exec_start','__boot_end','__hot_start','__exec_end','__delay_start','__delay_end','__queue_end'):
        print(f'  {k}: {syms[k]:#010x}')
    assert syms['__exec_start']==0x1c08000 and syms['__hot_start']==0x1c09400
    assert syms['__radio_end']<=0x1c07800
    assert syms['__exec_end']==syms['__delay_start'] and syms['__queue_end']<=0x1c3b2c0
    assert syms['__delay_end']-syms['__delay_start']==158400
    print('  bytes before CRT status:',0x1c3b2c0-syms['__queue_end'])
# Private bytes and hot volume are from different measured predecessor maps.
# This test proves the address geometry, not an actual firmware link.
check('measured-volumes', (9520, 0x1000, 39264, 158400, 0), True)
check('radio-full', (0x5000, 0x1400, 39264, 158400, 0), True)
check('radio-overflow', (0x5004, 0x1000, 39264, 158400, 0), False, 'radio exceeds its own SRAM')
check('prefix-overflow', (9520, 0x1404, 39264, 158400, 0), False, 'protected code prefix overlaps')
check('delay-length', (9520, 0x1000, 39264, 158396, 0), False, 'full Delay ring is required')
check('status-overlap', (9520, 0x1000, 39264, 158400, 6820), False, 'audio writes reach CRT status')
