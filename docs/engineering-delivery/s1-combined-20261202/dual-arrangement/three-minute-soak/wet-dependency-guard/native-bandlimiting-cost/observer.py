from pathlib import Path
import sys
patch=Path(sys.argv[1]).read_text()
a=Path('crates/fm1-core/src/lib.rs')
b=a.read_text()
needle='    fn fetch_cost(&mut self, _pc: u32) {}'
assert b.count(needle)==1
b=b.replace(needle,needle+'\n    fn observe_dnbox_op_cost(&mut self, _pc:u32, _eighth_cycles:u32) {}')
def sub(old,new):
    global b
    assert b.count(old)==1,old
    b=b.replace(old,new)
sub('bus.add_ticks((op_cost8(&op.fast, op.len, pc != next_pc, pc < at) - 1) as u64);','''let cost = op_cost8(&op.fast, op.len, pc != next_pc, pc < at);
                        bus.observe_dnbox_op_cost(at,cost);
                        bus.add_ticks((cost - 1) as u64);''')
sub('op_cost8(&head, hlen, false, false) + op_cost8(&tail, op.len - hlen, pc != next_pc, pc < mid)','''{
                                        let (h,t)=(op_cost8(&head,hlen,false,false),op_cost8(&tail,op.len-hlen,pc!=next_pc,pc<mid));
                                        bus.observe_dnbox_op_cost(at,h);
                                        bus.observe_dnbox_op_cost(mid,t);
                                        h+t
                                    }''')
sub('op_cost8(&head, hlen, pc != mid, pc < at)','''{
                                        let c=op_cost8(&head,hlen,pc!=mid,pc<at);
                                        bus.observe_dnbox_op_cost(at,c);
                                        c
                                    }''')
sub('f => op_cost8(&f, op.len, pc != next_pc, pc < at),','''f => {
                                let c=op_cost8(&f,op.len,pc!=next_pc,pc<at);
                                bus.observe_dnbox_op_cost(at,c);
                                c
                            },''')
sub('        bus.add_ticks(c.saturating_sub(1) as u64);\n        Ok(())','        bus.observe_dnbox_op_cost(pc,c);\n        bus.add_ticks(c.saturating_sub(1) as u64);\n        Ok(())')
a.write_text(b)
a=Path('crates/fm1-soc/src/lib.rs');b=a.read_text()
fn='\n'.join(x[1:] for x in patch[patch.index('+// Attribute'):patch.index(' // Optional native-PC observation')].splitlines() if x.startswith('+'))
assert 'fn dnbox_op_cost' in fn
i=b.index('impl Bus for Soc {')
b=b[:i]+fn+'\n'+b[i:]
i=b.index('    fn fetch_cost(&mut self, pc: u32) {',i)
b=b[:i]+'''    fn observe_dnbox_op_cost(&mut self, pc:u32, cost:u32) {
        dnbox_op_cost(self.periph.cycles,pc,self.core1_charging,cost);
    }

'''+b[i:]
a.write_text(b)
a=Path('crates/fm1-soc/src/machine.rs');b=a.read_text()
mark='        fm1_core::Bus::fetch_cost(&mut *self.soc, pc);\n    }'
assert b.count(mark)==1
a.write_text(b.replace(mark,mark+'''
    fn observe_dnbox_op_cost(&mut self, pc:u32, cost:u32) {
        fm1_core::Bus::observe_dnbox_op_cost(&mut *self.soc,pc,cost);
    }
'''))
