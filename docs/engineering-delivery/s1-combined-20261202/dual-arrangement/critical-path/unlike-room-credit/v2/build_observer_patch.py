#!/usr/bin/env python3
"""Emit a reviewable patch; never writes the supplied emulator checkout."""
import difflib
from pathlib import Path
import sys

root = Path(sys.argv[1])
C = "crates/fm1-core/src/lib.rs"
S = "crates/fm1-soc/src/lib.rs"
M = "crates/fm1-soc/src/machine.rs"
points = ("0x0200a240 | 0x0200bbea | 0x0200c2ee | 0x0200b98c | "
          "0x02020162 | 0x0202016c | 0x0200d2b6 | 0x0200d2c8 | "
          "0x01c00f9e | 0x01c00f52 | 0x0200a0fa | 0x0200a07c | 0x0200a0c6")
render_pcs = (0x0200a240,0x0200bbea,0x0200c2ee,0x0200b98c)
aliases = [f"0x{(pc-0x3f8180):08x}" for pc in render_pcs]
points += " | " + " | ".join(aliases)
c_add = f"""
                        if matches!(pc, {points}) {{
                            bus.observe_room_credit(pc, &self.regs, self.rets);
                        }}"""
soc = r'''
    pub(crate) fn room_credit(&self, pc: u32, regs: &[u32;16], rets:u32, peer: Option<(u64,u64,u64)>) {
        static RANGE: std::sync::OnceLock<Option<(u64,u64)>> = std::sync::OnceLock::new();
        let Some((lo,hi)) = *RANGE.get_or_init(|| {
            let s = std::env::var("FM1_DNBOX_ROOM_CREDIT").ok()?;
            let (lo,hi)=s.split_once(':')?;
            Some((lo.parse().ok()?,hi.parse().ok()?))
        }) else {return;};
        let now=self.periph.cycles;
        if !(lo..hi).contains(&now) {return;}
        let word=|a:u32| -> u32 {
            if (RAM_BASE..RAM_BASE+0x7fffc).contains(&a) {self.ram.read32(a-RAM_BASE)} else {0}
        };
        let pc=if matches!(pc,__ROOM_ALIASES__) {
            // Record both raw and linked forms only for the version-pinned
            // SRAM copy. Do not mistake a nearby render-island routine for it.
            if word(0x01c52794)!=0xffc07e80 {return;}
            pc.wrapping_sub(0xffc07e80)
        } else {pc};
        let mb=0x01c3b300;
        let (job,done,bad,poll,park)=(word(mb),word(mb+68),word(mb+72),word(mb+16),word(mb+20));
        if pc==0x01c00f52 {
            if peer.is_none() || regs[3]!=0 || job!=done || bad!=0 || poll!=0 || park!=0 {return;}
            static IDLE: std::sync::atomic::AtomicU32=std::sync::atomic::AtomicU32::new(u32::MAX);
            if IDLE.swap(job,std::sync::atomic::Ordering::Relaxed)==job {return;}
        }
        let (core,ol,oh)=match peer {
            None => (0,0,0),
            // Normal unblocked slices can follow C0 advancement, whereas
            // explicit C0 spin service advances after C1. Keep both origins
            // feasible. Request caps, debt and instruction overhang are
            // intentionally not converted to unjustified point timestamps.
            Some((requested,executed,budget)) => {
                let uncertainty=requested.max(budget);
                (1,executed as i64-uncertainty as i64,executed as i64+budget as i64)
            }
        };
        let (owner,out_l,out_r,first,count)=if pc==0x0200bbea {
            let sp=regs[1].wrapping_sub(636);
            (regs[0],word(sp),word(sp+4),word(sp+8),word(sp+12))
        } else if pc==0x0200a240 {(regs[0],regs[1],regs[2],0,regs[3])} else {(0,0,0,0,0)};
        // At call-site fallback, r1 is already the add_glide input. At
        // direct reads the post-increment has not executed.
        let addr=match pc {0x02020162|0x0200d2b6|0x0200d2c8=>regs[1],0x0202016c=>regs[2],_=>0};
        // Report the caller authentically, including its SRAM alias.
        let raw_return=rets & !1;
        let caller=match raw_return {
            0x0200b8cc|0x0200b8f8|0x0200b936=>raw_return,
            0x01c1374c|0x01c13778|0x01c137b6 if word(0x01c52794)==0xffc07e80
                =>raw_return.wrapping_sub(0xffc07e80),
            _=>0,
        };
        if matches!(pc,0x02020162|0x0202016c|0x0200d2b6|0x0200d2c8)
              && !matches!(addr,0x01c75200|0x01c75600|0x01c75a00|0x01c75e00) {return;}
        let submit=if pc==0x0200a0fa {regs[2]} else {job};
        eprintln!("dnbox-room2,{now},{core},{ol},{oh},{pc:08x},{},{submit},{done},{bad},{poll},{park},{owner:08x},{out_l:08x},{out_r:08x},{first},{count},{addr:08x},{caller:08x}",word(0x01c7c0dc));
    }

'''.replace("__ROOM_ALIASES__", " | ".join(aliases))
for file in (C,S,M):
    before=(root/file).read_text()
    after=before
    if file==C:
        key="    fn observe_dnbox_entry(&mut self, _pc: u32, _regs: &[u32; 16]) {}"
        assert after.count(key)==1
        after=after.replace(key,key+"\n    fn observe_room_credit(&mut self, _pc:u32, _regs:&[u32;16], _rets:u32) {}")
        key="bus.observe_dnbox_entry(pc, &self.regs);\n                        }"
        assert after.count(key)==3
        after=after.replace(key,key+c_add)
    if file==S:
        key="    #[inline(always)]\n    fn observe_dnbox_entry(&mut self, pc:u32, regs:&[u32;16])"
        assert after.count(key)==1
        after=after.replace(key,"    fn observe_room_credit(&mut self, pc:u32, regs:&[u32;16], rets:u32) {\n        self.room_credit(pc, regs, rets, None);\n    }\n\n"+key)
        key="    pub fn finish_dnbox_dma_witness"
        assert after.count(key)==1
        after=after.replace(key,soc+key)
    if file==M:
        key="    pub spent: u64,"
        assert after.count(key)==1
        after=after.replace(key,key+"\n    pub room_slice: Option<(u64,u64,u64)>,")
        key="    fn observe_dnbox_entry(&mut self, pc: u32, regs: &[u32; 16])"
        assert after.count(key)==1
        after=after.replace(key,"    fn observe_room_credit(&mut self, pc:u32, regs:&[u32;16], rets:u32) {\n        if let Some((request, before, budget))=self.room_slice {\n            self.soc.room_credit(pc, regs, rets, Some((request, before+self.spent, budget)));\n        }\n    }\n\n"+key)
        import re
        after,n=re.subn(r"(Core1Bus\s*\{[^{}]*?spent:\s*0)(,?)(\s*\})",r"\g<1>, room_slice: None\g<2>\g<3>",after)
        assert n>=1
        key="budget: budget0, until, spent: 0, room_slice: None"
        assert after.count(key)==1
        after=after.replace(key,"budget: budget0, until, spent: 0, room_slice: Some((cycles, budget-left, budget0))")
    sys.stdout.writelines(difflib.unified_diff(before.splitlines(True),after.splitlines(True),"a/"+file,"b/"+file))
