"""Fail-closed callback transcript validation for a separately scored native run."""
import hashlib
import json
from pathlib import Path

ARTIFACTS = ("elf", "fixture", "runner", "dma", "pcm")
TICKS_PER_US = 2880
PERIOD = 33_423_360
BANK = 4096
PCM_HALF = 2048

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def integer(row, field):
    v = row.get(field)
    check(type(v) is int and v >= 0, f"invalid {field}")
    return v

def same(row, field, expected):
    check(integer(row, field) == expected, f"wrong {field}")

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def validate(timing, paths, expected, *, failed_edges, max_open_lag_ticks=80 * TICKS_PER_US):
    """Return original scored records only after independent artifact binding.

    expected: trusted receipt/artifact digests after pin checks.
    failed_edges: independently scored IDs from paths["dma"] and paths["pcm"].
    timing producer admission, including exact parity, remains external.
    """
    check(isinstance(timing.get("binding"), dict), "missing callback binding")
    binding = timing["binding"]
    paths = {k: Path(paths[k]) for k in ARTIFACTS}
    for k, p in paths.items():
        key = k + "_sha256"
        check(digest(p) == expected.get(key) == binding.get(key), f"wrong {k} digest")
    trace = [json.loads(l) for l in paths["dma"].read_text().splitlines()]
    check(len(trace) >= 6, "incomplete physical witness")
    head, arm, *edges, end = trace
    check(head.get("event") == "dma_witness" and end.get("event") == "dma_end"
          and arm.get("event") == "dma_epoch" and arm.get("reason") == "arm"
          and arm.get("enabled") is True and arm.get("geometry_ok") is True
          and arm.get("trace_gap") is False, "missing valid physical arm")
    claim = binding.get("arm")
    check(isinstance(claim, dict) and claim == arm and all(type(claim[k]) is type(v)
          for k, v in arm.items()), "wrong physical arm")
    same(head, "hz", 2_880_000_000)
    same(head, "bank_bytes", BANK)
    epoch, at, base = (integer(arm, k) for k in ("epoch", "tick", "address"))
    same(head, "abuf_address", base)
    same(arm, "words", BANK // 4)
    same(end, "epoch", epoch)
    same(end, "edges", len(edges))
    same(end, "last_seq", len(edges))
    check(paths["pcm"].stat().st_size == len(edges) * PCM_HALF, "PCM geometry mismatch")
    footer = integer(end, "tick")
    prev = at
    prior_bank = None
    for i, d in enumerate(edges, 1):
        check(d.get("event") == "dma_edge" and d.get("trace_gap") is False
              and d.get("geometry_ok") is True, "invalid physical edge")
        same(d, "seq", i)
        same(d, "epoch", epoch)
        same(d, "scheduled_tick", at + i * PERIOD)
        observed, bank = (integer(d, k) for k in ("observed_tick", "active_half"))
        check(d["scheduled_tick"] <= observed and prev < observed <= footer,
              "invalid physical clock ordering")
        check(bank in (0, 1) and bank != prior_bank, "invalid physical bank sequence")
        same(d, "active_address", base + bank * BANK)
        prev, prior_bank = observed, bank
    check(all(type(x) is int and 0 <= x <= len(edges) for x in failed_edges),
          "invalid independently scored failures")
    callbacks = timing.get("scored_callbacks")
    check(isinstance(callbacks, list) and len(callbacks) == len(edges) - 2,
          "missing exact callback coverage; absent callback cannot be compared")
    last_irq = last_close = None
    for i, cb in enumerate(callbacks, 3):
        check(isinstance(cb, dict), "invalid callback record")
        d, prev = edges[i - 1], edges[i - 2]
        for k, v in dict(edge=i, scheduled_tick=d["scheduled_tick"], observed_tick=d["observed_tick"],
                         bank=d["active_half"], bank_address=d["active_address"]).items():
            same(cb, k, v)
        irq, start, close = (integer(cb, k) for k in ("irq_ordinal", "open_tick", "close_tick"))
        check(last_irq is None or irq > last_irq, "nonmonotonic IRQ ordinal")
        check(last_close is None or start >= last_close, "overlapping callback intervals")
        check(prev["observed_tick"] <= start < min(d["scheduled_tick"], d["observed_tick"])
              and start < close <= footer, "unbound measured callback boundaries")
        check(start - prev["observed_tick"] <= max_open_lag_ticks,
              "ambiguous callback dispatch latency")
        covered = integer(d, "covered_bytes")
        check(covered <= BANK, "invalid DMA write coverage")
        if covered:
            first, last = (integer(d, k) for k in ("first_write_tick", "last_write_tick"))
            check(start <= first <= last <= close, "callback does not enclose observed bank writes")
        else:
            check(i in failed_edges, "missing bank writes without independent failure")
        same(cb, "render_us", (close - start) // TICKS_PER_US)
        for k in ("guard_activations", "firmware_xruns"):
            integer(cb, k)
        last_irq, last_close = irq, close
    return callbacks
