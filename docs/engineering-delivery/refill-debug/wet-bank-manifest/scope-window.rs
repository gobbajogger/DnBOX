#[derive(Debug, PartialEq, Eq)]
pub(crate) struct ScopeWindow { pub end_callback: u32, pub first_tick: u64, pub last_tick: u64 }
impl ScopeWindow {
    pub(crate) fn parse(text: &str) -> Option<Self> {
        let mut fields=text.split(',');
        let end_callback=fields.next()?.parse::<u32>().ok()?;
        let first_tick=fields.next()?.parse::<u64>().ok()?;
        let last_tick=fields.next()?.parse::<u64>().ok()?;
        let span=last_tick.checked_sub(first_tick)?;
        if fields.next().is_some() || end_callback==0 || span==0 || span>288_000_000 { return None; }
        Some(Self{end_callback,first_tick,last_tick})
    }
}
#[cfg(test)]
mod tests {
    use super::ScopeWindow;
    #[test]
    fn accepts_an_explicit_callback_for_an_arbitrary_fixture() {
        assert_eq!(ScopeWindow::parse("735,35000000051,35033500073"),
            Some(ScopeWindow{end_callback:735,first_tick:35000000051,last_tick:35033500073}));
    }
    #[test]
    fn rejects_empty_wide_reversed_and_out_of_range() {
        for s in ["", "0,1,2", "400,90,20", "300,6,6", "300,1,300000000",
                  "400,10,20,30", "4294967296,1,2", "foo,1,2"] {
            assert_eq!(ScopeWindow::parse(s),None,"{s}");
        }
    }
}
