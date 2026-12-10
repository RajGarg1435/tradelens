"""Technical indicators calculated from closing and daily price data."""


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