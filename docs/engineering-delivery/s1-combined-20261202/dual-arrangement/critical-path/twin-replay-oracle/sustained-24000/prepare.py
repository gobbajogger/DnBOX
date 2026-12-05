import pathlib as P,sys
base=P.Path(sys.argv[1])/'crates'
def src(c):return (base/f'fm1-{c}'/'src/lib.rs').read_text()
c=src('core').replace('    fn observe_dnbox_entry(', '    fn twin_replay(&mut self,_pc:u32,_regs:&mut [u32;16],_rets:u32,_sp:u32)->Option<u32>{None}\n    fn observe_dnbox_entry(',1)
p='if COST {\n                        bus.fetch_cost(pc);'
hook='''if COST {
                        if matches!(pc,0x0200d3fe|0x01c1527e|0x0200d41a|0x01c1529a|0x0206655e|0x0206a53a) {
                            if let Some(dst)=bus.twin_replay(pc,&mut self.regs,self.rets,self.sp) {
                                pc=dst;
                                sync!();
                                if dst==next_pc-op.len as u32 {return Ok((n,false));}
                                break;
                            }
                        }
                        bus.fetch_cost(pc);'''
assert c.count(p)==2
c=c.replace(p,hook); a,b=c.split('    pub fn step<B: Bus>',1); c=a+'    pub fn step<B: Bus>'+b.replace('        bus.fetch_cost(pc);\n                        if matches!', '''        if matches!(pc,0x0200d3fe|0x01c1527e|0x0200d41a|0x01c1529a|0x0206655e|0x0206a53a) {
            if let Some(dst)=bus.twin_replay(pc,&mut self.regs,self.rets,self.sp) { self.pc=dst; return Ok(()); }
        }
        bus.fetch_cost(pc);
                        if matches!''',1)
P.Path('core/lib.rs').write_text(c)
s=src('soc').replace('use fm1_core::Bus;','use fm1_core::Bus;\ninclude!("../../oracle.rs");' if False else 'use fm1_core::Bus;\ninclude!("../oracle.rs");')
s=s.replace('    fn observe_dnbox_entry(','''    fn twin_replay(&mut self,pc:u32,regs:&mut [u32;16],rets:u32,sp:u32)->Option<u32> {
        twin(self,pc,regs,rets,sp)
    }
    fn observe_dnbox_entry(''',1)
s=s.replace("(0..=8500).contains(&self.periph.ms())","(0..=24100).contains(&self.periph.ms())")
P.Path('soc/lib.rs').write_text(s)

p=base/'fm1-soc/src/machine.rs'
m=p.read_text().replace('    let mut done = 0u32;', '    let mut done = 0u32;', 1)
old="""
            Ok((0, _)) => {
                if let Err(e) = cpu.step(soc) {"""
new="""
            Ok((0, _)) if crate::twin_charging() => break, // exact B entry yielded before retiring an instruction
            Ok((0, _)) => {
                if let Err(e) = cpu.step(soc) {"""
assert m.count(old)==1
m=m.replace(old,new)
old="""        if std::mem::take(&mut cpu.pc_trip) {"""
assert m.count(old)==1
m=m.replace(old,"""        if crate::twin_charging() { break; }
""" + old)
old="""            run_cpu1_on(c1, soc, dt, None)?;"""
assert m.count(old)==1
m=m.replace(old,old+"""
            let mut charge=crate::twin_take_charge();
            if charge!=0 {
                // Debited interval belongs to cpu0; no cpu0 instruction or
                // B memory publication can happen. Advance external event
                // boundaries and run cpu1 alongside each bounded interval.
                let val=charge;
                let before=soc.periph.cycles;
                while charge!=0 {
                    let due=soc.periph.next_due.saturating_sub(soc.periph.cycles);
                    if due==0 { soc.advance(0); }
                    let due=soc.periph.next_due.saturating_sub(soc.periph.cycles).max(1);
                    let step=charge.min(SLICE as u64).min(due);
                    soc.advance(step);
                    run_cpu1_on(c1,soc,step,None)?;
                    charge-=step;
                }
                let after=soc.periph.cycles;
                assert!(after>=before+val);
                eprintln!("twin-scheduler-charge,{before},{after},{val}");
                continue;
            }
""")
P.Path('soc/machine.rs').unlink(missing_ok=True)
P.Path('soc/machine.rs').write_text(m)
