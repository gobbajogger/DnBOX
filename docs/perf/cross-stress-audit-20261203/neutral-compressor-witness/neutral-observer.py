from pathlib import Path
import re,sys
base,out=map(Path,sys.argv[1:])
ce=(base/'crates/fm1-core/src/lib.rs').read_text()
so=(base/'crates/fm1-soc/src/lib.rs').read_text()
linked=[0x0200bdea,0x0200bdec,0x0200be18,0x0200be1a,0x0200c262,0x0200c264,0x0200c2b0,0x0200c2b2]
pcs=' | '.join(hex(x) for x in linked+[x-0x003f8180 for x in linked])
ce,n=re.subn(r'if matches!\(pc, ([^\n]*)\) \{\n(\s*bus\.observe_dnbox_entry\(pc, &self\.regs\);)',lambda m:f'if matches!(pc, {pcs} | {m[1]}) {{\n{m[2]}',ce)
assert n>=2
anchor='    fn observe_dnbox_entry(&mut self, pc:u32, regs:&[u32;16]) {'
assert so.count(anchor)==1
body=r'''
        if matches!(pc, PCS) {
            static W: std::sync::OnceLock<Option<(u64,u64)>> = std::sync::OnceLock::new();
            std::thread_local! {static PENDING: std::cell::Cell<[u32;2]> = std::cell::Cell::new([0;2]);}
            let Some((lo,hi))=*W.get_or_init(||{
                let s=std::env::var("FM1_DNBOX_NEUTRAL_WINDOW").ok()?;
                let (l,h)=s.split_once(':')?;Some((l.parse().ok()?,h.parse().ok()?))
            }) else {return};
            let core=usize::from(self.core1_charging);
            let t=self.periph.cycles;
            if !(lo..hi).contains(&t) {return;}
            let x=if pc < 0x02000000 {pc+0x003f8180}else{pc};
            let (i,offset,scalar,target_reg,ret)=match x {
              0x0200bdea=>(1,2240,true,5,false), 0x0200bdec=>(1,2240,true,5,true),
              0x0200be18=>(1,2240,false,10,false),0x0200be1a=>(1,2240,false,10,true),
              0x0200c262=>(2,2272,false,9,false),0x0200c264=>(2,2272,false,9,true),
              0x0200c2b0=>(0,2208,false,9,false),0x0200c2b2=>(0,2208,false,9,true),
              _=>unreachable!()
            };
            let safe=|a:u32,len:u32| a>=RAM_BASE && a&3==0 && a.wrapping_sub(RAM_BASE).saturating_add(len)<=self.ram.len() as u32;
            let read=|a:u32|self.ram.read32(a-RAM_BASE);
            let state=if ret {PENDING.with(|p|p.get()[core])} else{regs[0]};
            if !safe(state,32) {eprintln!("neutral-invalid,{core},{i},{ret},state,{state:x}");return;}
            let owner=state.wrapping_sub(offset);
            let st:[u32;8]=std::array::from_fn(|j|read(state+4*j as u32));
            let (target,coef,refresh,a,b)=if ret{(0,[0;6],0,regs[0],regs[1])} else{
                PENDING.with(|p| {let mut v=p.get();v[core]=state;p.set(v)});
                let kp=if scalar{regs[2]}else{regs[3]};
                if !safe(kp,24) {eprintln!("neutral-invalid,{core},{i},{ret},coef,{kp:x}");return;}
                let target=regs[target_reg];let norm=if target<0x02000000 {target+0x003f8180}else{target};
                let refresh=if scalar {if norm!=0x020021b8 {eprintln!("neutral-target,{norm:x}");return;};regs[3]}
                    else {match norm {0x02002256=>1,0x02002372=>0,_=>{eprintln!("neutral-target,{norm:x}");return;}}};
                let coef:[u32;6]=std::array::from_fn(|j|read(kp+4*j as u32));
                (norm,coef,refresh,regs[1],if scalar{0}else{regs[2]})
            };
            eprintln!("neutral-raw,{core},{i},{},{},{owner:x},{target:x},{refresh},{a:08x},{b:08x},{coef:08x?},{st:08x?}",u8::from(scalar),u8::from(ret));
            return;
        }
'''
so=so.replace(anchor,anchor+body.replace('PCS',pcs))
(out/'core.rs').write_text(ce)
(out/'soc.rs').write_text(so)
