#[derive(Default)]
struct Twin {
    enabled:bool,
    open:[Option<Entry>;2],
    prior:Option<Final>,
    debit_tick:Option<u64>,
}
struct Entry { n:u32, l:u32, r:u32, sp:u32, state:Vec<u8> }
struct Final { e:Entry, state:Vec<u8>, l:Vec<u8>, r:Vec<u8> }
thread_local! {
    static TWIN:std::cell::RefCell<Twin>=Default::default();
    static TWIN_CHARGE:std::cell::Cell<u64>=const {std::cell::Cell::new(0)};
}
fn twin_charging()->bool {TWIN_CHARGE.with(|x|x.get()!=0)}
fn twin_take_charge()->u64 {TWIN_CHARGE.with(|x|x.replace(0))}

fn ranges(i:usize)->[(u32,u32);3]{
    [(PAIR_ARM_A+PAIR_ARM_N*i as u32,PAIR_ARM_N),
     ([0x01c6d750,0x01c6e7ec][i],2100),([0x01c6df84,0x01c6f020][i],2152)]
}
fn snapshot(s:&Soc,i:usize)->Option<Vec<u8>> {
    let [(p,_),(m,_),(d,_)]=ranges(i);
    let word=|a|s.ram.read32(a-RAM_BASE);
    if PAIR_ARM_PTRS.map(|o|word(p+o))!=[m,m+1856,m+1972,p+2856,d,d+832,d+1664,d,m]
       || word(p+2840)!=2152 || word(p+2664)!=0
       || word(p+3336)&0xffff!=826 { return None; }
    let byte=|a|s.ram.read8(p+a-RAM_BASE);
    if word(p+5338)!=0x01020000 || byte(3720)!=0 || byte(3829)!=0 || byte(3876)!=0 { return None; }
    Some(ranges(i).iter().enumerate().flat_map(|(j,&(a,n))|
       (0..n).filter(move|i|j!=0||!PAIR_ARM_PTRS.iter().any(|k|*k<=*i&&*i<*k+4))
        .map(move|i|s.ram.read8(a+i-RAM_BASE))).collect())
}
fn twin(s:&mut Soc,pc:u32,q:&mut[u32;16],rets:u32,sp:u32)->Option<u32> {
    static MODE:std::sync::OnceLock<String>=std::sync::OnceLock::new();
    let mode=MODE.get_or_init(||std::env::var("FM1_TWIN_ORACLE").unwrap_or_default()).as_str();
    if !matches!(mode,"observe"|"route"|"replay") { return None; }
    static BEGIN:std::sync::OnceLock<u64>=std::sync::OnceLock::new();
    let begin=*BEGIN.get_or_init(||{
        let ms=std::env::var("FM1_TWIN_BEGIN_MS").ok().map(|v|v.parse::<u64>().unwrap()).unwrap_or(4450);
        assert!((4250..=4450).contains(&ms));
        ms*2_880_000
    });
    static END:std::sync::OnceLock<u64>=std::sync::OnceLock::new();
    let end=*END.get_or_init(||{
        let ms=std::env::var("FM1_TWIN_END_MS").ok().map(|v|v.parse::<u64>().unwrap()).unwrap_or(8600);
        assert!((6200..=24100).contains(&ms));
        ms*2_880_000
    });
    static COST:std::sync::OnceLock<u64>=std::sync::OnceLock::new();
    let cost=*COST.get_or_init(||{
        let us=std::env::var("FM1_TWIN_CHARGE_US").ok().map(|v|v.parse::<u64>().unwrap()).unwrap_or(0);
        assert!(matches!(us,0|100|200|400));
        us*2_880
    });
    let t=s.periph.cycles;
    TWIN.with(|slot| {
        let mut z=slot.borrow_mut();
        if matches!(pc,0x0200d3fe|0x01c1527e) {
            assert!(z.open.iter().all(Option::is_none), "unretired probe");
            z.prior=None;
            assert!(z.debit_tick.take().is_none(),"unconsumed charge");
            z.enabled=(begin..end).contains(&t)
              && snapshot(s,0).zip(snapshot(s,1)).is_some_and(|(a,b)|a==b);
            if z.enabled && mode!="observe" { q[0]=3; }
            return None;
        }
        if !z.enabled {return None;}
        if matches!(pc,0x0200d41a|0x01c1529a) {
            if mode!="observe" { q[0]=0; }
            return None;
        }
        let span=|a:u32,n:u32|a>=RAM_BASE && a.checked_add(n).is_some_and(|e|e<=0x01c80000);
        if pc==0x0206655e {
            if rets!=0x0206a53a { return None; }
            let i=if q[0]==PAIR_ARM_A {0} else if q[0]==PAIR_ARM_A+PAIR_ARM_N{1}else{return None;};
            let n=q[3]; let l=q[1]; let r=q[2];
            let low=0x01c75200+0x800*i as u32;
            if !(1..=256).contains(&n)|| !span(l,n*4)||!span(r,n*4)
                 || l.min(r)!=low || l.max(r)!=low+0x400 {return None;}
            if let Some(state)=snapshot(s,i) {
                if i==1 && mode=="replay" && s.ram.read8(0x01c3b5f4-RAM_BASE)==3
                     && s.ram.read8(0x01c3b5f5-RAM_BASE)==0
                     && s.ram.read8(0x01c3b5f6-RAM_BASE)==1 {
                    if let Some(a)=z.prior.take() {
                        if n==a.e.n && state==a.e.state && l.abs_diff(a.e.l)>=n*4 && r.abs_diff(a.e.r)>=n*4 {
                            if cost!=0 {
                                if let Some(then)=z.debit_tick.take() {
                                    assert!(t-then>=cost, "lost debit accounting: start={then} end={t} required={cost}");
                                    eprintln!("twin-charge-finish,{then},{t},{cost}");
                                } else {
                                    assert!(!s.core1_charging && !twin_charging());
                                    z.debit_tick=Some(t);
                                    z.prior=Some(a);
                                    TWIN_CHARGE.with(|x|x.set(cost));
                                    return Some(pc);
                                }
                            }
                            let mut k=0; let mut changed=0;
                            for (j,(addr,len)) in ranges(i).into_iter().enumerate() {
                                for o in 0..len {
                                    if j==0 && PAIR_ARM_PTRS.iter().any(|p|*p<=o&&o<*p+4) {continue;}
                                    if a.state[k]!=state[k] {
                                        s.ram.write8(addr+o-RAM_BASE,a.state[k]); changed+=1;
                                    }
                                    k+=1;
                                }
                            }
                            for o in 0..(n*4) { s.ram.write8(l+o-RAM_BASE,a.l[o as usize]); s.ram.write8(r+o-RAM_BASE,a.r[o as usize]); }
                            eprintln!("twin-replayed,{t},{n},{changed}");
                            return Some(rets);
                        }
                    }
                }
                assert!(z.open[i].is_none());
                z.open[i]=Some(Entry{n,l,r,sp,state});
            }
        } else if pc==0x0206a53a {
            let Some(i)=z.open.iter().position(|e|e.as_ref().is_some_and(|e|e.sp==sp)) else {return None;};
            let e=z.open[i].take().unwrap();
            let Some(state)=snapshot(s,i) else { return None; };
            let read=|a,n|(0..n).map(|o|s.ram.read8(a+o-RAM_BASE)).collect::<Vec<_>>();
            let l=read(e.l,e.n*4); let r=read(e.r,e.n*4);
            if i==1 {
                if let Some(a)=z.prior.take() {
                    let changed=state.iter().zip(&e.state).filter(|(a,b)|a!=b).count();
                    eprintln!("twin-audit,{t},{},{changed},{},{},{}",e.n,
                      (a.e.n==e.n&&a.e.state==e.state) as u8,(a.state==state) as u8,(a.l==l&&a.r==r) as u8);
                }
            } else { z.prior=Some(Final{e,state,l,r}); }
        }
        None
    })
}
