#[path = "emu/crates/fm1-soc/src/dnbox_pair4_route.rs"]
mod route;
use route::choose_near;
#[test]
fn only_the_pinned_first_span_can_switch_bass_lanes() {
    let f = (364,186368);
    let r = (363,185856);
    let choose=|(cb,frame),id|choose_near(id,false,0x0200d130,cb,1,frame,1048064,10);
    assert_eq!(choose(f,"17-346"),Some(6));
    assert_eq!(choose(r,"346-17"),Some(6));
    assert_eq!(choose(f,"346-17"),None);
    assert_eq!(choose(r,"17-346"),None);
    assert_eq!(choose(f,""),None);
    assert_eq!(choose_near("346-17",true,0x01c14fb0,r.0,1,r.1,1048064,10),None);
    assert_eq!(choose_near("346-17",false,0x01c14fb0,r.0,1,r.1,1048064,10),Some(6));
    assert_eq!(choose_near("346-17",false,0x0200d12c,r.0,1,r.1,1048064,10),None);
    assert_eq!(choose_near("346-17",false,0x01c14fb0,r.0,0,r.1,1048064,10),None);
    assert_eq!(choose_near("346-17",false,0x01c14fb0,r.0,1,r.1,1048250,10),None);
    assert_eq!(choose_near("346-17",false,0x01c14fb0,r.0,1,r.1,1048064,11),None);
}
