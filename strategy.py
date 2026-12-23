"""Regla: Zero-Lag MA cambia de color y T3 Velocity ya está en ese color."""
from dataclasses import dataclass

from .indicators import atr, direction, t3, zlema


@dataclass
class Signal:
    symbol: str
    side: str       # LONG / SHORT
    time: int       # apertura de la vela de señal (ms)
    entry: float
    sl: float
    tp1: float
    tp2: float

    @property
    def risk_pct(self):
        return abs(self.entry - self.sl) / self.entry * 100


def min_candles(cfg):
    return max(cfg.zlema_len * 4, cfg.t3_len * 18, 100)


def find_signals(symbol, candles, cfg, only_last=False):
    """candles: velas CERRADAS en orden ascendente."""
    if len(candles) < min_candles(cfg):
        return []
    high = [c["high"] for c in candles]
    low = [c["low"] for c in candles]
    close = [c["close"] for c in candles]

    zl = direction(zlema(close, cfg.zlema_len))
    # T3 Velocity = pendiente de la T3 (verde si sube, rojo si baja)
    vel = direction(t3(close, cfg.t3_len, cfg.t3_vfactor))
    ranges = atr(high, low, close, cfg.atr_len)

    last = len(candles) - 1
    start = last if only_last else min_candles(cfg) - 1
    signals = []
    for i in range(start, last + 1):
        if zl[i] == zl[i - 1] or zl[i] != vel[i] or zl[i] == 0:
            continue
        side = zl[i]
        window = slice(max(0, i - cfg.swing_lookback + 1), i + 1)
        buffer = cfg.atr_buffer * ranges[i]
        entry = close[i]
        sl = min(low[window]) - buffer if side == 1 else max(high[window]) + buffer
        risk = (entry - sl) * side
        if risk <= 0 or not cfg.min_sl_pct <= risk / entry * 100 <= cfg.max_sl_pct:
            continue
        tp1 = entry + side * cfg.tp1_r * risk
        tp2 = entry + side * cfg.tp2_r * risk
        if min(sl, tp1, tp2) <= 0:
            continue
        signals.append(Signal(symbol, "LONG" if side == 1 else "SHORT",
                              candles[i]["time"], entry, sl, tp1, tp2))
    return signals
