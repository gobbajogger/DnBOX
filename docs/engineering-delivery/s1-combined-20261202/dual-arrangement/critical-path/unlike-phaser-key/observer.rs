// Pinned Pro strict-input diagnostic. Included inside fm1-soc, not firmware.
use std::cell::Cell;
use std::sync::OnceLock;
const HOT_DELTA:u32=0x003f8180;
thread_local!{
    static C1_BASE: Cell<u64> = const {Cell::new(0)};
    static CLOSED: Cell<bool> = const {Cell::new(false)};
}
fn window()->Option<(u64,u64)> {
    static W:OnceLock<Option<(u64,u64)>>=OnceLock::new();
    *W.get_or_init(|| {
        let a=std::env::var("FM1_PHASER_KEY_WINDOW").ok()?;
        let (lo,hi)=a.split_once(':')?;
        let (lo,hi)=(lo.parse().ok()?,hi.parse().ok()?);
        (lo<hi).then_some((lo,hi))
    })
}
pub(super) fn c1_advance(ticks:u64) {
    if window().is_some() { C1_BASE.with(|c| c.set(c.get().checked_add(ticks).unwrap())); }
}
impl super::Soc {
    pub(super) fn phaser_key_observe(&self, pc:u32, r:&[u32;16], rets:u32, sp:u32, c1:Option<u64>) {
        let Some((lo,hi))=window() else {return;};
        let t=self.periph.cycles;
        // Outer serial derives from actual C0 dispatches. Deliberately emit a
        // closing marker even after the range so a truncated stream can't pass.
        if t<lo || CLOSED.with(Cell::get) {return;}
        let a=if (0x01c08000..0x01c147f4).contains(&pc) {pc+HOT_DELTA} else {pc};
        let core=u8::from(c1.is_some());
        let local=c1.map_or(t,|x| C1_BASE.with(|b| b.get().checked_add(x).unwrap()));
        let load=|p:u32| {
            let x=p.checked_sub(super::RAM_BASE)?;
            if x%4!=0 || (x as usize)+4>self.ram.len() {return None;}
            Some(self.ram.read32(x))
        };
        let error=||eprintln!("phk,E,{t},{local},{core},{pc:08x}");
        if self.core1_charging!=c1.is_some() {error();return;}
        let emit=|s:&str|eprintln!("phk,{s},{t},{local},{core}");
        match a {
            // Exact active-delay dispatch in this ELF. Refuse unexpected alias.
            0x0200d370 if core==0 && pc==a => {
                if t>=hi {emit("Z");CLOSED.with(|c| c.set(true));} else {emit("O");}
            }
            0x01c151f0=>error(),
            0x0206655e if rets==0x0206a53a => {
                let lane=match r[0] {0x01c61e88=>0,0x01c63368=>1,_=>{error();return;}};
                let base=0x01c75200 + lane*0x800;
                let (l,rp,n)=(r[1],r[2],r[3]);
                let Some(off)=l.checked_sub(base).filter(|x|x%4==0&&*x<1024) else {error();return;};
                let Some(outer)=load(0x01c3b8f0) else {error();return;};
                let cap=if outer&255==0 {256}else{outer&255};
                if rp!=base+0x400+off || !(1..=256).contains(&n) || off/4+n>cap {error();return;}
                emit(&format!("B,{lane},{},{n},{sp:08x},{}",off/4,(outer>>20)&255));
            }
            0x0206a53a=>emit(&format!("F,{sp:08x}")),
            0x0200c54c => {
                if let (Some(ph), Some(step), Some(sr))=(load(r[0]),load(sp),load(sp.wrapping_add(12))) {
                    emit(&format!("P,{ph:08x},{step:08x},{sr:08x},{:08x}",r[3]));
                }else{error();}
            }
            // Fingerprint each coefficient evaluation by the exact raw input
            // and return bits. Keep reduced and fallback paths distinct.
            0x0200c58e|0x0200c596|0x0200c35c|0x0200c376|0x0200c394|0x0200c3b2|
            0x0200c3c6|0x0200c3d2|0x0200c3ec|0x0200c406 => emit(&format!("K,{a:08x},{:08x}",r[0])),
            0x0200c592|0x0200c59a|0x0200c360|0x0200c37a|0x0200c398|0x0200c3b6|
            0x0200c3ca|0x0200c3d6|0x0200c3f0|0x0200c40a => emit(&format!("R,{a:08x},{:08x}",r[0])),
            0x0200c5d6|0x0200c5fa => emit(&format!("L,{a:08x},{:08x}",r[3])),
            _=>{},
        }
    }
}
