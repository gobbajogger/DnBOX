use fm1_core::{Bus, Cpu};
use std::collections::BTreeMap;
#[derive(Default)]
struct Tiny(BTreeMap<u32,u8>);
impl Tiny {
  fn put(&mut self,start:u32,data:&[u8]){
    for(i,b) in data.iter().enumerate(){ self.0.insert(start+i as u32,*b); }
  }
}
impl Bus for Tiny {
  fn read8(&mut self,a:u32)->u8 { *self.0.get(&a).unwrap_or(&0) }
  fn read16(&mut self,a:u32)->u16 { u16::from_le_bytes([self.read8(a),self.read8(a+1)]) }
  fn read32(&mut self,a:u32)->u32 { u32::from_le_bytes([self.read8(a),self.read8(a+1),self.read8(a+2),self.read8(a+3)]) }
  fn write8(&mut self,_a:u32,_v:u8) { panic!("unexpected guest store"); }
  fn write16(&mut self,_a:u32,_v:u16) { panic!("unexpected guest store"); }
  fn write32(&mut self,_a:u32,_v:u32) { panic!("unexpected guest store"); }
}
fn main() {
   let mut bus=Tiny::default();
   bus.put(0x020097f0,&[0x80,0xea,0xa9,0x3d]);
   bus.put(0x01c11670,&[0x80,0xea,0xa9,0x3d]);
   let mut flash=Cpu::new(0x020097f0);
   let mut wrong=Cpu::new(0x01c11670);
   flash.step(&mut bus).unwrap();
   wrong.step(&mut bus).unwrap();
   assert_eq!((flash.pc,flash.rets),(0x02011346,0x020097f4));
   assert_eq!((wrong.pc,wrong.rets),(0x01c191c6,0x01c11674));
   bus.put(0x01c11670,&[0x9f,0xea,0x69,0xfe]);
   let mut fixed=Cpu::new(0x01c11670);
   fixed.step(&mut bus).unwrap();
   assert_eq!((fixed.pc,fixed.rets),(0x02011346,0x01c11674));
   bus.put(0x01c0804a,&[0x9f,0xea,0x89,0xc0]);
   bus.put(0x02000160,&[0xc3,0xea,0x4e,0x4f]);
   bus.put(0x0206a000,&[0x80,0]);
   let mut far=Cpu::new(0x01c0804a);
   far.step(&mut bus).unwrap();
   assert_eq!((far.pc,far.rets),(0x02000160,0x01c0804e));
   far.step(&mut bus).unwrap();
   assert_eq!((far.pc,far.rets),(0x0206a000,0x01c0804e));
   far.step(&mut bus).unwrap();
   assert_eq!(far.pc,0x01c0804e);
   assert!(bus.0.range(0x020097f0..0x020097f4).map(|(_,v)|*v).eq([0x80,0xea,0xa9,0x3d]));
   println!("PI32 guest reproduced bad SRAM relocation, corrected the near call, and returned from a far XIP call through a veneer");
}
