"""Offline advisory model for DnBOX core placement; never controls the firmware.

Callers must attest comparable, independently measured counterfactuals for
the SAME full callback (logical sample span, equal audio workload/state, same
board/build/service context and guard state). They must also establish that
the exact alternative plan is legal for the firmware branch: the eligibility
bitmask alone cannot describe restrictions on combinations of jobs. A pair ID
identifies an independent training repeat, not a row number in a duplicated
run. Never include the callback being evaluated in its own training inputs.
"""
from dataclasses import dataclass
from typing import Iterable


DEADLINE_US = 10809
MIN_MARGIN_US = 100
MIN_PAIRS = 3
JOB_MASK = 0x1F  # engine.c JOB order: 909, 808, bass A, bass B, BREAK


@dataclass(frozen=True)
class RouteSample:
    state_key: str
    mask: int
    callback_us: float
    guard_active: bool
    dma_miss: bool


@dataclass(frozen=True)
class PairedObservation:
    pair_id: str
    stock: RouteSample
    alternative: RouteSample
    comparable: bool = False


@dataclass(frozen=True)
class ShadowDecision:
    # None signals unusable stock metadata. Otherwise refusal preserves stock.
    mask: int | None
    reason: str
    pairs: int = 0
    min_gain_us: float | None = None
    alternative_headroom_us: float | None = None


def _positive_number(value: object) -> bool:
    # Keep whole-microsecond precision and reject NaN/inf or malformed huge ints.
    return type(value) in (int, float) and 0 < value <= 2**53


def _valid_mask(mask: int, allowed_mask: int) -> bool:
    return type(mask) is int and mask >= 0 and not (mask & ~allowed_mask)


def _valid_token(token: str) -> bool:
    return isinstance(token, str) and bool(token.strip())


def recommend(
    *,
    state_key: str,
    allowed_mask: int,
    stock_mask: int,
    alternative_mask: int,
    guard_active: bool,
    observations: Iterable[PairedObservation],
    deadline_us: float = DEADLINE_US,
    margin_us: float = MIN_MARGIN_US,
    min_pairs: int = MIN_PAIRS,
) -> ShadowDecision:
    """Compare same-state callbacks conservatively; keep stock on uncertainty."""
    if not _valid_mask(allowed_mask, JOB_MASK) or not _valid_mask(stock_mask, allowed_mask):
        return ShadowDecision(None, "invalid_stock")
    if not _valid_mask(alternative_mask, allowed_mask):
        return ShadowDecision(stock_mask, "illegal_alternative")
    if alternative_mask == stock_mask:
        return ShadowDecision(stock_mask, "same_route")
    if not _valid_token(state_key) or type(guard_active) is not bool:
        return ShadowDecision(stock_mask, "incomparable")
    if guard_active:
        return ShadowDecision(stock_mask, "guard_active")
    if not (
        _positive_number(deadline_us)
        and deadline_us <= DEADLINE_US
        and _positive_number(margin_us)
        and MIN_MARGIN_US <= margin_us < deadline_us
        and type(min_pairs) is int
        and min_pairs >= MIN_PAIRS
    ):
        return ShadowDecision(stock_mask, "invalid_policy")

    try:
        records = iter(observations)
    except TypeError:
        return ShadowDecision(stock_mask, "incomparable")
    unique = {}
    for pair in records:
        if not isinstance(pair, PairedObservation):
            return ShadowDecision(stock_mask, "incomparable")
        stock, alt = pair.stock, pair.alternative
        if not isinstance(stock, RouteSample) or not isinstance(alt, RouteSample):
            return ShadowDecision(stock_mask, "incomparable")
        if state_key not in (stock.state_key, alt.state_key):
            continue
        if not (
            pair.comparable is True
            and _valid_token(pair.pair_id)
            and stock.state_key == alt.state_key == state_key
            and type(stock.mask) is int and stock.mask == stock_mask
            and type(alt.mask) is int and alt.mask == alternative_mask
            and stock.guard_active is alt.guard_active is guard_active
            and type(stock.dma_miss) is type(alt.dma_miss) is bool
            and _positive_number(stock.callback_us)
            and _positive_number(alt.callback_us)
        ):
            return ShadowDecision(stock_mask, "incomparable")
        if pair.pair_id in unique and unique[pair.pair_id] != pair:
            return ShadowDecision(stock_mask, "incomparable")
        unique[pair.pair_id] = pair

    count = len(unique)
    if count < min_pairs:
        return ShadowDecision(stock_mask, "insufficient_pairs", count)
    pairs = unique.values()
    alt_upper = max(pair.alternative.callback_us for pair in pairs)
    stock_lower = min(pair.stock.callback_us for pair in pairs)
    headroom = deadline_us - alt_upper
    min_gain = min(pair.stock.callback_us - pair.alternative.callback_us for pair in pairs)
    if any(pair.alternative.dma_miss for pair in pairs):
        reason = "alternative_dma_miss"
    elif headroom <= margin_us:
        reason = "alternative_no_headroom"
    elif any(not pair.stock.dma_miss and pair.stock.callback_us < deadline_us - margin_us
             for pair in pairs):
        reason = "stock_not_at_risk"
    # Enclose across all runs, not just paired averages or peak of one route.
    # Preserve the second-synth stock 1/16 hysteresis on top of absolute margin.
    elif stock_lower - alt_upper <= margin_us or alt_upper * 16 >= stock_lower * 15:
        reason = "insufficient_savings"
    else:
        return ShadowDecision(alternative_mask, "shadow_alternative", count, min_gain, headroom)
    return ShadowDecision(stock_mask, reason, count, min_gain, headroom)
