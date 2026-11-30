"""Validate DMA replay cadence and shot coverage alongside the archived refill scorer."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

CPU_HZ = 360_000_000
TIMER4_HZ = 24_000_000
DEFAULT_FIXTURE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_clock(records, *, duration_ms, coverage_start_ms):
    require(0 <= coverage_start_ms < duration_ms, "Invalid shot or coverage start")
    header, *body, footer = records
    hz, scale = header["hz"], header["cycle_ticks"]
    require(header["event"] == "dma_witness" and scale in (8, 16) and hz == CPU_HZ * scale,
            "Unexpected witness clock")
    ticks_per_ms = hz // 1000
    dma_period_ticks = 512 * 544 * (hz // TIMER4_HZ)
    require(footer["event"] == "dma_end", "Missing shot footer")
    edges = [row for row in body if row["event"] == "dma_edge"]
    require(bool(edges), "No DMA coverage")
    arms = [row for row in body if row["event"] == "dma_epoch" and row["enabled"]]
    require(len(arms) == 1 and arms[0]["reason"] == "arm", "Expected one audio DMA arm")
    first_edge_tick = edges[0]["scheduled_tick"]
    require(0 <= arms[0]["tick"] < first_edge_tick
            and first_edge_tick <= coverage_start_ms * ticks_per_ms,
            "DMA missing requested coverage start")

    expected_tick = arms[0]["tick"] + dma_period_ticks
    for row in edges:
        scheduled = row["scheduled_tick"]
        observed = row["observed_tick"]
        require(scheduled == expected_tick, f'Unexpected DMA period at edge {row["seq"]}')
        require(scheduled <= observed < scheduled + dma_period_ticks,
                f'DMA edge {row["seq"]} was observed outside its physical half')
        expected_tick += dma_period_ticks

    require(footer["next_scheduled_tick"] == expected_tick, "Unexpected next DMA deadline")
    shot_tick = duration_ms * ticks_per_ms
    end_tick = footer["tick"]
    # The runner's final execution slice can end just past the requested tick.
    require(shot_tick <= end_tick < shot_tick + ticks_per_ms,
            "Witness footer does not match shot duration")
    require(edges[-1]["observed_tick"] <= end_tick < expected_tick, "DMA missing requested coverage end")
    return {
        "dma_period_ticks": dma_period_ticks,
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
    parser.add_argument("--nonzero-after-ms", type=int,
                        help="Require non-silent DAC halves that begin at or after this time")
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
        half_bytes = 512 * 2 * 2
        pcm_halves, trailing = divmod(pcm.stat().st_size, half_bytes)
        require(not trailing, "Incomplete stereo PCM half")
        result = score_dma_trace(trace, int(address, 16), pcm_halves=pcm_halves)
        records = [json.loads(line) for line in trace.read_text().splitlines()]
        result.update(validate_clock(records, duration_ms=args.duration_ms,
                                     coverage_start_ms=args.coverage_start_ms))
        if args.nonzero_after_ms is not None:
            require(args.coverage_start_ms <= args.nonzero_after_ms < args.duration_ms,
                    "Expected a loaded interval within DMA coverage")
            ticks_per_ms = records[0]["hz"] // 1000
            first_end = args.nonzero_after_ms * ticks_per_ms + result["dma_period_ticks"]
            first = sum(row["event"] == "dma_edge" and row["scheduled_tick"] < first_end for row in records)
            require(first < pcm_halves, "No full DAC half in the loaded interval")
            samples = pcm.read_bytes()
            silence = bytes(half_bytes)
            silent_halves = sum(samples[offset:offset + half_bytes] == silence
                                for offset in range(first * half_bytes, len(samples), half_bytes))
            result.update(loaded_audio_halves=pcm_halves - first, loaded_silent_halves=silent_halves)
    except (OSError, StopIteration, subprocess.CalledProcessError, TypeError, ValueError, KeyError) as exc:
        parser.error(str(exc) or "Missing abuf symbol in ELF")
    print(json.dumps(result, indent=2))
    return 0 if result["dma_refill_verified"] and not result.get("loaded_silent_halves") else 1


if __name__ == "__main__":
    sys.exit(main())
