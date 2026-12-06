#[path = "emu/crates/fm1-soc/src/dnbox_pair4_route.rs"]
mod route;
use route::choose;
#[test]
fn only_the_pro_pair4_second_full_span_can_move_one_synth() {
    let call = (false, 0x01c14fb0, 361, 1, 185088, 1048064, 10);
    let apply = |(peer,pc,cb,busy,frame,job,mask)| choose(peer,pc,cb,busy,frame,job,mask);
    assert_eq!(apply(call), Some(6));
    assert_eq!(apply((false, 0x0200d130, 361, 1, 185088, 1048064, 10)),Some(6));
    assert_eq!(apply((true,call.1,call.2,call.3,call.4,call.5,call.6)),None);
    assert_eq!(apply((call.0,0x0200d12c,call.2,call.3,call.4,call.5,call.6)),None);
    assert_eq!(apply((call.0,call.1,362,call.3,call.4,call.5,call.6)),None);
    assert_eq!(apply((call.0,call.1,call.2,0,call.4,call.5,call.6)),None);
    assert_eq!(apply((call.0,call.1,call.2,call.3,184832,call.5,call.6)),None);
    assert_eq!(apply((call.0,call.1,call.2,call.3,call.4,1048065,call.6)),None);
    assert_eq!(apply((call.0,call.1,call.2,call.3,call.4,call.5,11)),None);
}
