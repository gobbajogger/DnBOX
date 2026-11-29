"""Validate DMA replay cadence and shot coverage alongside the archived refill scorer."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

TICKS_PER_MS = 5_760_000
DMA_PERIOD_TICKS = 512 * 544 * 240  # Stereo frames, TIMER4 ticks/frame, model ticks/TIMER4 tick.
DEFAULT_FIXTURE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_clock(records, *, duration_ms, coverage_start_ms):
    require(0 <= coverage_start_ms < duration_ms, "Invalid shot or coverage start")
    header, *body, footer = records
    require(header["event"] == "dma_witness" and header["hz"] == TICKS_PER_MS * 1000
            and header["cycle_ticks"] == 16, "Unexpected witness clock")
    require(footer["event"] == "dma_end", "Missing shot footer")
    edges = [row for row in body if row["event"] == "dma_edge"]
    require(bool(edges), "No DMA coverage")
    arms = [row for row in body if row["event"] == "dma_epoch" and row["enabled"]]
    require(len(arms) == 1 and arms[0]["reason"] == "arm", "Expected one audio DMA arm")
    first_edge_tick = edges[0]["scheduled_tick"]
    require(0 <= arms[0]["tick"] < first_edge_tick
            and first_edge_tick <= coverage_start_ms * TICKS_PER_MS,
            "DMA missing requested coverage start")

    expected_tick = arms[0]["tick"] + DMA_PERIOD_TICKS
    for row in edges:
        scheduled = row["scheduled_tick"]
        observed = row["observed_tick"]
        require(scheduled == expected_tick, f'Unexpected DMA period at edge {row["seq"]}')
        require(scheduled <= observed < scheduled + DMA_PERIOD_TICKS,
                f'DMA edge {row["seq"]} was observed outside its physical half')
        expected_tick += DMA_PERIOD_TICKS

    require(footer["next_scheduled_tick"] == expected_tick, "Unexpected next DMA deadline")
    shot_tick = duration_ms * TICKS_PER_MS
    end_tick = footer["tick"]
    # The runner's final execution slice can end just past the requested tick.
    require(shot_tick <= end_tick < shot_tick + TICKS_PER_MS,
            "Witness footer does not match shot duration")
    require(edges[-1]["observed_tick"] <= end_tick < expected_tick, "DMA missing requested coverage end")
    return {
        "dma_period_ticks": DMA_PERIOD_TICKS,
        "first_edge_tick": first_edge_tick,
        "last_edge_tick": edges[-1]["scheduled_tick"],
        "shot_overshoot_ticks": end_tick - shot_tick,
        "duration_ms": duration_ms,
        "coverage_start_ms": coverage_start_ms,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("capture", type=Path, help="Replay shift directory containing dma.jsonl and stereo.s16le")
    parser.add_argument("--duration-ms", type=int, required=True)
    parser.add_argument("--coverage-start-ms", type=int, required=True,
                        help="Latest acceptable first DMA edge, including boot")
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE,
                        help="Directory containing the archived dma_score.py module")
    args = parser.parse_args()
    sys.path.insert(0, str(args.fixture))
    from dma_score import score_dma_trace

    trace = args.capture / "dma.jsonl"
    pcm = args.capture / "stereo.s16le"
    try:
        symbols = subprocess.check_output(["nm", "-S", args.elf], text=True).splitlines()
        address, size, _, _ = next(line.split() for line in symbols if line.endswith(" abuf"))
        require(int(size, 16) == 8192, "ELF is missing the expected double buffer")
        pcm_halves, trailing = divmod(pcm.stat().st_size, 512 * 2 * 2)
        require(not trailing, "Incomplete stereo PCM half")
        result = score_dma_trace(trace, int(address, 16), pcm_halves=pcm_halves)
        records = [json.loads(line) for line in trace.read_text().splitlines()]
        result.update(validate_clock(records, duration_ms=args.duration_ms,
                                     coverage_start_ms=args.coverage_start_ms))
    except (OSError, StopIteration, subprocess.CalledProcessError, TypeError, ValueError, KeyError) as exc:
        parser.error(str(exc) or "Missing abuf symbol in ELF")
    print(json.dumps(result, indent=2))
    return 0 if result["dma_refill_verified"] else 1


if __name__ == "__main__":
    sys.exit(main())
