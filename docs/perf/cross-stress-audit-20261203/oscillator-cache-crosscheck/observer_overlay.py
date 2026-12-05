#!/usr/bin/env python3
"""Generate a passive register observer overlay in an approved temp directory.
Does not edit baseline or build/replay firmware."""
import pathlib,re,sys
base,out=map(pathlib.Path,sys.argv[1:]); out.mkdir(parents=True,exist_ok=True)
ce=(base/'crates/fm1-core/src/lib.rs').read_text()
so=(base/'crates/fm1-soc/src/lib.rs').read_text()
ce,n=re.subn(r'if matches!\(pc, ([^\n]*)\) \{\n(\s*bus\.observe_dnbox_entry\(pc, &self\.regs\);)',
   r'if matches!(pc, 0x020070c6 | 0x01c0ef46 | 0x02007a7a | 0x01c0f8fa | \1) {\n\2',ce)
assert n>=2,n
anchor='    fn observe_dnbox_entry(&mut self, pc:u32, regs:&[u32;16]) {'
assert so.count(anchor)==1
snippet=r'''
        if matches!(pc,0x020070c6|0x01c0ef46|0x02007a7a|0x01c0f8fa) {
            static WINDOW: std::sync::OnceLock<Option<(u64,u64)>> = std::sync::OnceLock::new();
            std::thread_local! { static LAST_OWNER: std::cell::Cell<[u32;2]> = std::cell::Cell::new([0;2]); }
            let Some((lo,hi)) = *WINDOW.get_or_init(|| {
                let s = std::env::var("FM1_DNBOX_BALANCE_WINDOW").ok()?;
                let (a,b)=s.split_once(':')?;
                Some((a.parse().ok()?,b.parse().ok()?))
            }) else {return};
            let core = usize::from(self.core1_charging);
            if matches!(pc,0x020070c6|0x01c0ef46) {
                LAST_OWNER.with(|c| {let mut a=c.get();a[core]=regs[0];c.set(a)});
                return;
            }
            let now=self.periph.cycles;
            if !(lo..hi).contains(&now) {return;}
            let owner=LAST_OWNER.with(|c|c.get()[core]);
            let voice=regs[13]; let bal=regs[4]; let o2=regs[3];
            let safe=|a:u32,n:u32| a>=RAM_BASE && a.wrapping_sub(RAM_BASE).saturating_add(n)<=self.ram.len() as u32;
            if !safe(voice,184)||!safe(owner,2024) {eprintln!("dnbox-balance-invalid,{core},{now},{owner:x},{voice:x}");return;}
            let read=|a:u32|self.ram.read32(a-RAM_BASE);
            let dt=read(voice+108);let vamp=read(voice+4);let vol1=read(owner+12);
            let kind=read(owner+2004);let frac=read(owner+1996);
            let a2=o2&0x7fffffff;
            let mut reason=0u8;
            if bal!=0x3f800000 {reason|=1;}
            if !(0x00800000..0x7f800000).contains(&a2) {reason|=2;}
            if dt>0x3f000000 || (dt!=0 && dt<0x00800000) {reason|=4;}
            if kind>7||frac>0x3f800000||vamp>0x3f800000||vol1>0x3f800000 {reason|=8;}
            eprintln!("dnbox-balance-admit,{core},{reason},{owner:x},{voice:x}");
            return;
        }
'''
so=so.replace(anchor,anchor+snippet)
(out/'core.rs').write_text(ce)
(out/'soc.rs').write_text(so)
