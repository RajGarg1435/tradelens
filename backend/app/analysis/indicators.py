"""Technical indicators calculated from daily price data."""


def sma(values: list[float], period: int) -> list[float | None]:
    """Simple moving average.

    The result has one entry per input value. Entries are None until
    enough values exist to fill one full window.
    """
    if period < 1:
        raise ValueError("Period must be at least 1.")

    result: list[float | None] = []
    for index in range(len(values)):
        if index + 1 < period:
            result.append(None)
        else:
            window = values[index + 1 - period : index + 1]
            result.append(sum(window) / period)
    return result


def true_range(
    highs: list[float], lows: list[float], closes: list[float]
) -> list[float]:
    """True range of each day.

    The first day has no previous close, so its true range is high minus low.
    """
    if not len(highs) == len(lows) == len(closes):
        raise ValueError("Highs, lows and closes must have the same length.")

    ranges: list[float] = []
    for index in range(len(highs)):
        day_range = highs[index] - lows[index]
        if index == 0:
            ranges.append(day_range)
            continue
        previous_close = closes[index - 1]
        ranges.append(
            max(
                day_range,
                abs(highs[index] - previous_close),
                abs(lows[index] - previous_close),
            )
        )
    return ranges


def atr(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    period: int = 14,
) -> list[float | None]:
    """Average true range using Wilder smoothing.

    The first value is the simple average of the first `period` true ranges.
    Every later value is (previous ATR * (period - 1) + true range) / period.
    Entries before the first full window are None.
    """
    if period < 1:
        raise ValueError("Period must be at least 1.")

    ranges = true_range(highs, lows, closes)
    result: list[float | None] = [None] * len(ranges)
    if len(ranges) < period:
        return result

    value = sum(ranges[:period]) / period
    result[period - 1] = value
    for index in range(period, len(ranges)):
        value = (value * (period - 1) + ranges[index]) / period
        result[index] = value
    return result

def _rsi_value(average_gain: float, average_loss: float) -> float:
    """Convert average gain and loss into an RSI value between 0 and 100."""
    if average_loss == 0:
        return 50.0 if average_gain == 0 else 100.0
    relative_strength = average_gain / average_loss
    return 100 - 100 / (1 + relative_strength)


def rsi(closes: list[float], period: int = 14) -> list[float | None]:
    """Relative Strength Index with Wilder smoothing.

    The first value appears at index ``period`` because ``period`` price
    changes are needed, and ``period`` changes need ``period + 1`` closes.
    Earlier positions are None so the result lines up with the input.
    """
    if period < 1:
        raise ValueError("period must be at least 1")

    result: list[float | None] = [None] * len(closes)
    if len(closes) <= period:
        return result

    changes = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]

    average_gain = sum(gains[:period]) / period
    average_loss = sum(losses[:period]) / period
    result[period] = _rsi_value(average_gain, average_loss)

    for index in range(period, len(changes)):
        average_gain = (average_gain * (period - 1) + gains[index]) / period
        average_loss = (average_loss * (period - 1) + losses[index]) / period
        result[index + 1] = _rsi_value(average_gain, average_loss)

    return result

def ema(values: list[float], period: int) -> list[float | None]:
    """Exponential moving average seeded with a simple average.

    The first value appears at index ``period - 1`` and equals the simple
    average of the first ``period`` values. Each later value gives the newest
    input a weight of ``2 / (period + 1)``. Earlier positions are None so the
    result lines up with the input.
    """
    if period < 1:
        raise ValueError("period must be at least 1")

    result: list[float | None] = [None] * len(values)
    if len(values) < period:
        return result

    weight = 2 / (period + 1)
    value = sum(values[:period]) / period
    result[period - 1] = value

    for index in range(period, len(values)):
        value = weight * values[index] + (1 - weight) * value
        result[index] = value

    return result