"""Draft check of observed provenance; not a receipt signature or a DMA scorer."""
from dataclasses import dataclass

PERIOD = 33_423_360
HALF_FRAMES = 512
HALF_BYTES = 2048


@dataclass(frozen=True)
class Event:
    # callback numbers are one-based; frame zero is before rendering its first sample.
    callback: int
    frame: int
    order: int
    kind: str
    payload: str


@dataclass(frozen=True)
class Observed:
    event: Event
    tick: int


@dataclass(frozen=True)
class Window:
    callback: int
    edge: int
    start: int
    last_bank_write: int
    snapshot: int
    next_edge: int
    published_fp: str
    next_active_fp: str


@dataclass(frozen=True)
class Receipt:
    fixture: str
    model: str
    source: str
    runner: str
    schema: str
    phase: int
    duration: int
    clock: int
    reference_only: bool
    overrides: tuple[str, ...]
    claimed_clean: bool  # supplied by independent DMA scorer, not self-assertion
    guard: int
    xruns: int
    arm: int
    edge_count: int
    pcm_bytes: int
    pcm_sha: str
    state_sha: str
    windows: tuple[Window, ...]
    events: tuple[Observed, ...]


def validate(receipt: Receipt, expected: tuple[Event, ...], *,
             identity: tuple, minimum_edges: int, release_reference: bool = True):
    r = receipt
    if (r.fixture, r.model, r.source, r.runner, r.schema, r.phase, r.duration) != identity:
        raise ValueError("unpinned source, fixture, runner, schema or replay scope")
    if release_reference and (r.clock != 360 or r.reference_only or r.overrides):
        raise ValueError("diagnostic clock/override is not release-reference evidence")
    if not r.claimed_clean or r.guard != 0 or r.xruns != 0:
        raise ValueError("unqualified DMA or compromised DSP")
    if r.edge_count < minimum_edges or r.pcm_bytes != r.edge_count * HALF_BYTES:
        raise ValueError("truncated or mis-sized PCM")
    if not all(len(h) == 64 and all(c in "0123456789abcdef" for c in h)
               for h in (r.pcm_sha, r.state_sha)):
        raise ValueError("missing digests")

    # Present every scored render window. Two startup edges aren't scored and the
    # next active edge must actually have been observed after each publication.
    if tuple(w.edge for w in r.windows) != tuple(range(2, r.edge_count)):
        raise ValueError("missing, duplicate, or reordered callback/edge evidence")
    if not r.windows or any(b.callback != a.callback + 1
                             for a, b in zip(r.windows, r.windows[1:])):
        raise ValueError("callback count is not contiguous")
    by_callback = {w.callback: w for w in r.windows}
    for w in r.windows:
        left = r.arm + w.edge * PERIOD
        if not (left <= w.start <= w.last_bank_write < w.snapshot
                < w.next_edge == left + PERIOD):
            raise ValueError("snapshot not aligned to completed bank publication")
        if (len(w.published_fp) != 16 or w.published_fp != w.next_active_fp
                or any(c not in "0123456789abcdef" for c in w.published_fp)):
            raise ValueError("published bank fingerprint differs from next DMA edge")

    keys = [(e.callback, e.frame, e.order) for e in expected]
    if keys != sorted(set(keys)) or any(not 0 <= e.frame < HALF_FRAMES for e in expected):
        raise ValueError("invalid pinned applied-event schedule")
    if tuple(o.event for o in r.events) != expected:
        raise ValueError("applied-event schedule differs from the pin")
    prior = -1
    for obs in r.events:
        w = by_callback.get(obs.event.callback)
        if w is None or not (w.start <= obs.tick <= w.last_bank_write) or obs.tick < prior:
            raise ValueError("applied-event timestamp outside its source callback")
        prior = obs.tick
    return True


def require_exact(reference: Receipt, candidate: Receipt, expected: tuple[Event, ...], *,
                  reference_id: tuple, candidate_id: tuple, minimum_edges: int):
    for receipt, identity in ((reference, reference_id), (candidate, candidate_id)):
        validate(receipt, expected, identity=identity, minimum_edges=minimum_edges)
    if (reference.fixture, reference.model, reference.schema, reference.phase,
        reference.duration, reference.edge_count, reference.pcm_sha, reference.state_sha) != (
        candidate.fixture, candidate.model, candidate.schema, candidate.phase,
        candidate.duration, candidate.edge_count, candidate.pcm_sha, candidate.state_sha):
        raise ValueError("PCM/state, scope, or callback count differs")
    return True
