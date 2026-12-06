#[path="emu/crates/fm1-soc/src/dnbox_bass_boundary.rs"]
mod marker;
#[test]
fn identify_only_the_exact_stock_job_boundaries() {
    for (x,r,name) in [(0x0200cb2a,0x01c149aa,"render_start"),
        (0x0200cb2e,0x01c149ae,"render_done"),(0x0200ce26,0x01c14ca6,"bass_wait_enter"),
        (0x0200ce30,0x01c14cb0,"bass_mix_enter"),(0x0200ceb0,0x01c14d30,"kit808_wait_enter"),
        (0x0200ceba,0x01c14d3a,"kit808_mix_enter")]{
        assert_eq!(marker::name(x),Some(name));
        assert_eq!(marker::name(r),Some(name));
        assert_eq!(marker::name(x+1),None);
    }
    assert_eq!(marker::name(0x0200cea4),None);
}
