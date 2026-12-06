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
P.Path('soc/lib.rs').write_text(s)
