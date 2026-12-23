"""Indicadores en Python puro."""


def ema(src, length):
    alpha = 2 / (length + 1)
    out = [src[0]]
    for value in src[1:]:
        out.append(out[-1] + alpha * (value - out[-1]))
    return out


def zlema(src, length):
    """Zero-Lag EMA (método de Ehlers)."""
    lag = (length - 1) // 2
    data = [2 * v - src[max(i - lag, 0)] for i, v in enumerate(src)]
    return ema(data, length)


def t3(src, length, v):
    """Media T3 de Tillson."""
    e = [src]
    for _ in range(6):
        e.append(ema(e[-1], length))
    c1 = -v ** 3
    c2 = 3 * v ** 2 + 3 * v ** 3
    c3 = -6 * v ** 2 - 3 * v - 3 * v ** 3
    c4 = 1 + 3 * v + v ** 3 + 3 * v ** 2
    return [c1 * a + c2 * b + c3 * c + c4 * d
            for a, b, c, d in zip(e[6], e[5], e[4], e[3])]


def direction(line):
    """+1 verde (sube), -1 rojo (baja). Si queda plana conserva el color."""
    out = [0]
    for prev, cur in zip(line, line[1:]):
        out.append(1 if cur > prev else -1 if cur < prev else out[-1])
    return out


def atr(high, low, close, length):
    tr = [high[0] - low[0]]
    for i in range(1, len(close)):
        tr.append(max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1])))
    out = [tr[0]]
    for value in tr[1:]:
        out.append(out[-1] + (value - out[-1]) / length)
    return out
