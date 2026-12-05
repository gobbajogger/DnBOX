"""The 8.5-second stress guest has a packet clock independent of ALNK arm."""
DMA_PERIOD=33_423_360
GUEST_END=24_480_000_000 # 8.5 s at 2.88 GHz emulator-tick units
def expected_flips(arm,footer):
    # The simulator stops after the instruction/slice that crosses the shot.
    if not GUEST_END<=footer<GUEST_END+2_880_000:
        raise ValueError('guest did not finish the pinned 8.5-second shot')
    n=(footer-arm)//DMA_PERIOD
    if arm<0 or not 660<=n<=690:
        raise ValueError('DMA did not run continuously for the expected playback window')
    return n
