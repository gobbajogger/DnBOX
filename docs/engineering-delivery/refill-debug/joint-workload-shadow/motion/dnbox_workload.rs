// DnBOX Pro stock ELF 2f2783bfefcd60ca7f96fa760d2ca8bdd564785bfe04903f9e399c49b23ebe69 only.
// Host trace module: no guest stores, bus/MMIO reads, register, timing or policy changes.
#[cfg(test)]
#[path = "observer_tests.rs"]
mod tests;

pub(super) fn at_plan(pc: u32, core1: bool) -> bool {
    !core1 && matches!(pc, 0x0200d350 | 0x01c151d0)
}

struct VoiceCounts {
    held: u8,
    damper: u8,
    release: u8,
    roots: [i8; 6],
}
fn voice_counts(v: [(i8, u8, f32, u8); 6]) -> Option<VoiceCounts> {
    let mut x = VoiceCounts { held: 0, damper: 0, release: 0, roots: [-1; 6] };
    for (i, (root, stage, gate, sustained)) in v.into_iter().enumerate() {
        match (root, stage, gate.to_bits(), sustained) {
            (-1, 0, 0, _) => (), // voice_clear can leave stale sustain in an idle slot.
            (0..=127, 1, 0x3f800000, 0) => x.held += 1,
            (0..=127, 1, 0x3f800000, 1) => x.damper += 1,
            (0..=127, 2, 0, 0) => x.release += 1,
            _ => return None,
        }
        x.roots[i] = root;
    }
    Some(x)
}
fn fixed(current: f32, target: f32, c2: f32) -> bool {
    current.is_finite() && target.is_finite() && c2.is_finite()
        && (0.0..=1.0).contains(&c2)
        && c2.mul_add(current, (1.0 - c2) * target).to_bits() == current.to_bits()
}

// Extracted via layout.c with pinned vendor flags; tuple is (target ID,
// CSM current slot), with -1 for discrete controls read directly from t[].
// The proof concerns route-related control stability, not oscillator phase, LFO
// output, filter coefficients, effect tails, or the dynamic per-voice leaf.
const CONTROL: [(&str, u32, i32); 29] = [
    ("osc1",0,0),("osc2",1,1),("balance",2,2),("vol1",5,3),("vol2",6,4),
    ("sub_volume",7,5),("sub_octave",8,-1),("sub_square",9,-1),
    ("fm_volume",10,6),("fm_amount",11,7),("noise",12,8),("cutoff",16,10),
    ("resonance",17,11),("filter_mix",18,12),("filter_env",19,13),
    ("filter_type",115,-1),("mono",20,-1),("lfo_cutoff",48,-1),
    ("lfo_resonance",49,-1),("lfo_filter_mix",50,-1),("lfo_fm",54,-1),
    ("phaser",116,38),("widen",121,42),("room_enable",37,29),("room_mix",40,32),
    ("delay_enable",41,33),("delay_mix",44,36),("pan_amount",35,27),("crush_rate",34,26),
];
const BASS: [u32;2] = [0x01c61e88,0x01c63368];
const D8: u32 = 0x01c66604;
const D9: u32 = 0x01c64848;
const BREAK: u32 = 0x01c6bd00;
const CB: u32 = 0x01c7c0dc;
const ARG: u32 = 0x01c3b8f0;
const FRAME: u32 = 0x01c3b868;
const MASK: u32 = 0x01c3b5f4;

use super::{ram::Ram, RAM_BASE, Soc};

struct Read<'a>(&'a Ram);

impl Read<'_> {
    fn b(&self, a:u32) -> u8 { self.0.read8(a-RAM_BASE) }
    fn h(&self, a:u32) -> u16 { self.0.read16(a-RAM_BASE) }
    fn w(&self, a:u32) -> u32 { self.0.read32(a-RAM_BASE) }
    fn f(&self, a:u32) -> f32 { f32::from_bits(self.w(a)) }

    fn controls(&self, p: u32) -> Option<(String, Vec<&'static str>)> {
        use std::fmt::Write as _;
        let mut out = String::new();
        let mut moving = Vec::new();
        let c2 = self.f(p+788);
        for (i,(name,t,c)) in CONTROL.into_iter().enumerate() {
            let ta=self.f(p+184+4*t);
            let cu=if c<0 {ta} else {self.f(p+4*c as u32)};
            if !ta.is_finite() || !cu.is_finite() || (c>=0 && (!c2.is_finite() || !(0.0..=1.0).contains(&c2))) {
                return None;
            }
            if c>=0 && !fixed(cu,ta,c2) { moving.push(name); }
            if i>0 { out.push(','); }
            write!(&mut out,"\"{name}\":\"{:08x}:{:08x}\"",cu.to_bits(),ta.to_bits()).unwrap();
        }
        Some((out,moving))
    }

    fn lane(&self, n:usize) -> String {
        let p=BASS[n];
        let kind=self.b(p+5340);
        let status=self.b(p+5341);
        let arp=self.b(p+3720);
        let program=self.h(p+3344);
        let mut out=format!("{{\"lane\":{n},\"kind\":{kind},\"status\":{status},\"arp\":{arp},\"program\":{program}");
        let v = std::array::from_fn(|i| {
            let a = p+840+i as u32*184;
            (self.b(a+100) as i8, self.b(a+101), self.f(a+96), self.b(a+102))
        });
        if let Some(q)=voice_counts(v) {
            out.push_str(&format!(",\"held\":{},\"damper\":{},\"release\":{},\"roots\":{:?}",q.held,q.damper,q.release,q.roots));
        }
        if let Some((c,moving))=self.controls(p) { out.push_str(&format!(",\"controls\":{{{c}}},\"moving\":{moving:?}")); }
        out.push('}');
        out
    }

    fn services(&self) -> String {
        let mut d8=0u32;
        let mut d9=0u32;
        let mut valid = true;
        for (i,a) in [1556,1700,1800,1900,2000,2193,2240,2417,2356,2640,2799,2955,3233].into_iter().enumerate() {
            let gain = self.f(D8+3240+i as u32*32);
            valid &= gain.is_finite();
            if gain > 0.0 && self.b(D8+a) != 0 { d8 |= 1<<i; }
        }
        for (i,a) in [400,836,2460,2752,3044,3268,3492,3628,3764,3900,4036].into_iter().enumerate() {
            if self.w(D9+a) as i32 > 0 && (i<7 || self.w(D9+a-48)!=0) { d9 |= 1<<i; }
        }
        let g=self.f(BREAK+5656);
        let to=self.f(BREAK+5660);
        valid &= g.is_finite() && to.is_finite();
        let b0 = self.b(BREAK+3416)!=0;
        let b1 = self.b(BREAK+4504)!=0;
        let bactive=b0 || b1 || g!=0.0 || to!=0.0 || self.w(BREAK+5640)!=0
            || u16::from(self.b(BREAK+5647))+1<u16::from(self.b(BREAK+5646))
            || self.h(BREAK+5676)!=self.h(BREAK+5678)
            || self.w(BREAK+5668)!=self.w(BREAK+5672);
        let reverse = (b0 && self.b(BREAK+3417)!=0) as u8 | (((b1 && self.b(BREAK+4505)!=0) as u8)<<1);
        let bc = b0 as u8 + b1 as u8;
        let split=self.b(0x01c3b5f5);
        let body=self.b(0x01c3b5f6);
        let prefix=self.h(0x01c3b64e);
        let peer=self.b(0x01c3b5f7);
        let solo=self.b(0x01c3b5ef);
        let project_revision=self.b(0x01c3b59c);
        let request_a=self.w(0x01c3ba34);
        let request_b=self.w(0x01c3ba38);
        // eng_job_cost units are native 24 MHz ticks / 256 frames, not wall time.
        let cost: [u32;5]=std::array::from_fn(|i| self.w(0x01c3bb80+i as u32*4));
        format!("\"services\":{{\"valid\":{valid},\"kit808\":{d8},\"kit909\":{d9},\"break_active\":{bactive},\"break_voices\":{bc},\"break_reverse_mask\":{reverse},\"split808\":{split},\"body808\":{body},\"prefix808\":{prefix},\"peer_chicago\":{peer},\"solo\":{solo},\"project_revision\":{project_revision},\"preset_requests\":[{request_a},{request_b}],\"job_cost24\":{cost:?}}}")
    }
}

pub(super) fn capture(s: &Soc, pc:u32, spent:u64) {
    let plan=at_plan(pc,s.core1_charging);
    let mark=if plan {"plan"} else {
        match super::dnbox_bass_boundary::name(pc) {
            Some(m @ ("render_start" | "render_done")) => m,
            _ => return,
        }
    };
    static ENABLE: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    if !*ENABLE.get_or_init(|| std::env::var("FM1_DNBOX_WORKLOAD").as_deref()==Ok("pro-stock-v1")) { return; }
    let Some(win)=super::dnbox_stage_scope().as_ref() else { return; };
    let t=s.periph.cycles;
    if !(win.first_tick..win.last_tick).contains(&t) || s.ram.len()<=0x0007c0ec { return; }
    let r=Read(&s.ram);
    let cb=r.w(CB);
    if cb!=win.end_callback-1 || r.w(0x01c7c0e8)!=1 { return; }
    let arg=r.w(ARG);
    let frame=r.w(FRAME);
    let guard=r.w(0x01c3b870);
    let applied=r.b(0x01c3b600);
    let mask=r.b(MASK);
    // Natural dual-S1 routes only; do not generate records suggesting route
    // eligibility for a diagnostic policy/intervention or partial render.
    if guard!=0 || applied!=0 || arg&255!=0 || !matches!(mask,6|7|10|11) || BASS.into_iter().any(|a|r.b(a+5340)!=2 || r.b(a+5341)!=1) { return; }
    let core=s.core1_charging as u8;
    let lane=if ((mask&4)!=0)==s.core1_charging {0} else {1};
    let fields=if plan {
        if r.w(0x01c3b8f4)!=0 || r.b(0x01c3b5f1)!=0 { return; }
        format!("\"lanes\":[{},{}],{}", r.lane(0),r.lane(1),r.services())
    } else {
        format!("\"lane_state\":{}",r.lane(lane))
    };
    let stage=r.w(0x01c3b8f4);
    eprintln!("dnbox-workload-v1,{{\"mark\":\"{mark}\",\"tick\":{t},\"spent\":{spent},\"core\":{core},\"pc\":\"{pc:08x}\",\"callback_before\":{cb},\"frame\":{frame},\"arg\":{arg},\"mask\":{mask},\"stage\":{stage},\"guard\":{guard},\"applied\":{applied},{fields}}}");
}
