"""Pure metric rules mirrored by the SQL transformations."""

def is_fully_cancelled_order(cancellation_flags: list[bool]) -> bool:
    """Mixed invoices remain orders; only invoices with all cancellation lines are cancelled."""
    return bool(cancellation_flags) and all(cancellation_flags)

def line_amounts(quantity: float, unit_price: float, is_cancellation: bool) -> tuple[float, float, float]:
    amount = quantity * unit_price
    gross = amount if not is_cancellation and quantity > 0 and unit_price >= 0 else 0.0
    cancellation = abs(amount) if is_cancellation else 0.0
    return gross, cancellation, gross - cancellation

def proportion_confidence_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Return a clipped normal-approximation confidence interval for a proportion."""
    if total <= 0:
        return 0.0, 0.0
    proportion = successes / total
    margin = z * (proportion * (1 - proportion) / total) ** 0.5
    return max(0.0, proportion - margin), min(1.0, proportion + margin)

def rfm_band(value: float, quantiles: tuple[float, float]) -> int:
    """Map a value to a stable three-band descriptive RFM score."""
    low, high = quantiles
    return 1 if value <= low else 2 if value <= high else 3
