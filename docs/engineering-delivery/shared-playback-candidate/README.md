# Shared playback test candidate: Room + generic frame grouping

The shared opt-in stack now adds generic **per-frame** voice grouping alongside the retained Room tiles. Grouping keeps one voice kernel, calls it once per frame for the serial generic poly lane, preserves active slot order, RNG order, mono behavior, prepared admission and partial lower-worker fallbacks. Voice-major tiling and the separate control cache are not included. Firmware source includes the opt-in grouping gate; diagnostic flags alone enable it.

With Room constant, same stock-Bluetooth fallback and same code-placement control on both arms:

| Pro held order | Room control | Room + grouping | Failed active refills |
| --- | ---: | ---: | ---: |
| #867/#900 | 13.730 ms | 13.517 ms | 350/353 both |
| #900/#867 | 13.617 ms | 13.430 ms | 350/353 both |

Peak improves **213/187 µs**, while the already saturated held counts stay flat. Historically grouping also reduced missed refills on both boards and unlike plus authored cases under a different, specifically matched parent; keep those receipts distinct. A current host full-bank and edited capsule both match their control digest (`e81fb5e…`, `88704be…`), and the mirrored current heavy capture is bit-identical. The forward current capture is not identical; DMA arm shifts and both captures drop audio. No audible degradation has been demonstrated. A matched cleaner mixed replay and the broad natural/one-minute matrix are next. Not a claim of release readiness.

Build exact shared diagnostic flags from the adjacent file; use the existing AC79 V1.2.14/JieLi legacy replay recipe and same recovered Room candidate source. Reproduction from that historical recovered source must apply the source delta in `frame-group-source.patch`; checkouts with the new grouping gate already in source must not apply it a second time. Diagnostic fit leaves the Chicago backend in XIP in both A/B arms; room, delay, guard and stock controller stay unchanged. Current tests are radio-inactive XIP fallback; shipping integration remains gated on a supported controller run and both boards, with no production/default change here.
