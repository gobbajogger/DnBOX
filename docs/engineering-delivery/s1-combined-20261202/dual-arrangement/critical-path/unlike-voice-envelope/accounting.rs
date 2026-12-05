#[derive(Default,Debug)]
pub struct Credit { pub nominal:u64, pub removed:u64, pub calls:u64, remainder:u64 }
pub fn range(pc:u32, delta:u32)->Option<usize> {
    const R:[(u32,u32);3]=[(0x02006d70,0x02006eea),(0x02006eea,0x020070c6),(0x020070c6,0x02007d68)];
    for (i,(lo,hi)) in R.into_iter().enumerate() {
        if (lo..hi).contains(&pc) { return Some(i); }
        if delta==0xffc07e80 && (lo.wrapping_add(delta)..hi.wrapping_add(delta)).contains(&pc) {
            return Some(i);
        }
    }
    None
}
impl Credit {
 pub fn extra(&mut self,total:u64,paid:u64,pct:u64)->u64 {
    assert!(total>=paid && pct<=40);
    let scaled=total*pct+self.remainder;
    self.remainder=scaled%100;
    let extra=total-paid;
    let save=(scaled/100).min(extra);
    self.calls+=1;
    self.nominal+=total;
    self.removed+=save;
    extra-save
 }
}
#[cfg(test)]
mod tests {
 use super::*;
 #[test] fn fractional_credit_preserves_base(){
  for pct in [0,20,30,40] {
   let mut c=Credit::default();
   let baseline: u64=(1..=1000).map(|i|match i%3{0=>7,1=>8,_=>42}).sum();
   let mut discounted=0;
   for i in 1..=1000 {
    let total=match i%3{0=>7,1=>8,_=>42};
    let extra=c.extra(total,1,pct);
    assert!(extra<total);
    discounted+=extra+1;
   }
   assert_eq!(baseline-discounted,baseline*pct/100);
  }
 }
 #[test] fn insufficient_extra_never_credit_paid_tick() {
  let mut c=Credit::default();
  assert_eq!(c.extra(1,1,40),0);
  assert_eq!(c.extra(2,2,40),0);
  assert_eq!(c.removed,0);
  assert_eq!(c.extra(10,2,40),4); // clips stay local; not repay unremovable ticks later
 }
 #[test] fn exact_ranges_and_aliases(){
  assert_eq!(range(0x02006d70,0),Some(0));
  assert_eq!(range(0x02006eea,0),Some(1));
  assert_eq!(range(0x020070c6,0),Some(2));
  assert_eq!(range(0x02007d67,0),Some(2));
  assert_eq!(range(0x02007d68,0),None);
  assert_eq!(range(0x020070c6u32.wrapping_add(0xffc07e80),0),None);
  assert_eq!(range(0x020070c6u32.wrapping_add(0xffc07e80),0xffc07e80),Some(2));
  assert_eq!(range(0x02006b28,0xffc07e80),None); // shared trigonometry never discounted
 }
}
