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