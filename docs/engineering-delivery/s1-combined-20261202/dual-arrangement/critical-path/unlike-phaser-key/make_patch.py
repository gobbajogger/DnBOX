#!/usr/bin/env python3
"""Print a unified patch for precisely the inspected emulator tree, without changing it."""
import difflib, hashlib, sys
from pathlib import Path
root=Path(sys.argv[1])
mod=Path(__file__).with_name("observer.rs")
core="crates/fm1-core/src/lib.rs"
soc="crates/fm1-soc/src/lib.rs"
machine="crates/fm1-soc/src/machine.rs"
pins={
    core:"6e75d56bdd7934aa98df084c84332d77f08cec5b25ad8c4cb08e9c888c0c59f0",
    soc:"d31066c440c713096295a8211ad23e00a3ce3612f36d6e13fdf4161a687dc666",
    machine:"fff05d8bacd66d47d9a8af513a9e96fe5d5d3867e464ac7e60f9a8760ffbb752",
}
def replace(src, old, new, count=1):
    if src.count(old)!=count:
        raise ValueError(f"unexpected anchor count: {old!r}")
    return src.replace(old,new)
def addcore(s):
    anchor="    fn observe_dnbox_entry(&mut self, _pc: u32, _regs: &[u32; 16]) {}"
    s=replace(s,anchor,anchor+"""
    fn observe_phaser(&mut self, _pc: u32, _regs: &[u32;16], _rets:u32, _sp:u32) {}
""".rstrip())
    anchor="        bus.fetch_cost(pc);\n"
    # Exact three observer call sites (fast plain, fast careful, single step).
    import re
    sites=list(re.finditer(r"(?m)^([ ]*)bus.fetch_cost\(pc\);\n(?=[ ]*if matches!\(pc, 0x0200a240)",s))
    if len(sites)!=3:
        raise ValueError("unexpected instruction observer sites")
    pcs=[0xd370,0x6655e,0x6a53a,0xc54c,0xc58e,0xc596,0xc35c,0xc376,0xc394,0xc3b2,
         0xc3c6,0xc3d2,0xc3ec,0xc406,0xc592,0xc59a,0xc360,0xc37a,0xc398,0xc3b6,
         0xc3ca,0xc3d6,0xc3f0,0xc40a,0xc5d6,0xc5fa]
    pcs=[0x02000000+x for x in pcs]
    pcs=sorted(set(pcs+[p-0x003f8180 for p in pcs if 0x02000180<=p<0x0200c974]+[0x01c151f0]))
    check=" |\n{p}    ".join(" | ".join(f"0x{x:08x}" for x in pcs[i:i+6]) for i in range(0,len(pcs),6))
    for hit in reversed(sites):
        p=hit[1]
        code=f"{p}if matches!(pc, {check.format(p=p)}) {{\n{p}    bus.observe_phaser(pc, &self.regs, self.rets, self.sp);\n{p}}}\n"
        s=s[:hit.end()]+code+s[hit.end():]
    return s
def addsoc(s):
    s=replace(s,"pub mod machine;","pub mod machine;\nmod phaser_keys;")
    a="    fn observe_dnbox_entry(&mut self, pc:u32, regs:&[u32;16]) {"
    return replace(s,a,"""    fn observe_phaser(&mut self, pc:u32, r:&[u32;16], rets:u32, sp:u32) {
        self.phaser_key_observe(pc,r,rets,sp,None);
    }

    #[inline(always)]
"""+a)
def addmachine(s):
    a="    fn observe_dnbox_entry(&mut self, pc: u32, regs: &[u32; 16]) {"
    s=replace(s,a,"""    fn observe_phaser(&mut self, pc:u32, r:&[u32;16], rets:u32, sp:u32) {
        self.soc.phaser_key_observe(pc,r,rets,sp,Some(self.spent + self.soc.core1_ticks));
    }
"""+a)
    a="        left = left.saturating_sub(k);\n        probing = probing.saturating_sub(k);"
    return replace(s,a,"        crate::phaser_keys::c1_advance(k);\n"+a)
def diff(path,a,b):
    return difflib.unified_diff(a.splitlines(True),b.splitlines(True),
         fromfile="a/"+path if a else "/dev/null",tofile="b/"+path)
parts=[]
for path, transform in ((core,addcore),(soc,addsoc),(machine,addmachine)):
    raw=(root/path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pins[path]:
        raise ValueError(f"unrecognized emulator file {path}")
    s=raw.decode()
    parts.extend(diff(path,s,transform(s)))
parts.extend(diff("crates/fm1-soc/src/phaser_keys.rs","",mod.read_text()))
sys.stdout.writelines(parts)
