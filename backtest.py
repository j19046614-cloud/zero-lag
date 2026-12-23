"""Prueba la estrategia con datos históricos. No envía nada ni opera.

  python backtest.py                 -> 30 monedas con más volumen
  python backtest.py --top 0         -> todas
  python backtest.py --tf 1h --rr 3
"""
import argparse

from bot.bingx import BingX
from bot.config import Config
from bot.strategy import find_signals

FEE = 0.0005  # comisión estimada por lado (0,05 %)


def simulate(candles, signals, rr):
    """Resultado de cada operación en R. Una sola operación abierta a la vez."""
    index = {c["time"]: i for i, c in enumerate(candles)}
    results, free_from = [], 0
    for s in signals:
        i = index[s.time]
        if i < free_from:
            continue
        side = 1 if s.side == "LONG" else -1
        risk = abs(s.entry - s.sl)
        target = s.entry + side * rr * risk
        for j in range(i + 1, len(candles)):
            c = candles[j]
            # Si la vela toca SL y TP, se cuenta como SL (conservador)
            if (c["low"] <= s.sl) if side == 1 else (c["high"] >= s.sl):
                gross = -1.0
            elif (c["high"] >= target) if side == 1 else (c["low"] <= target):
                gross = rr
            else:
                continue
            results.append(gross - 2 * FEE * s.entry / risk)
            free_from = j
            break
        else:
            break  # sigue abierta al final de los datos
    return results


def main():
    cfg = Config()
    p = argparse.ArgumentParser()
    p.add_argument("--tf", default=cfg.timeframe)
    p.add_argument("--rr", type=float, default=cfg.tp1_r)
    p.add_argument("--top", type=int, default=30)
    a = p.parse_args()

    api = BingX(cfg.requests_per_second)
    volumes = api.volumes()
    symbols = sorted(api.symbols(cfg.exclude_tradfi), key=lambda s: -volumes.get(s, 0))
    if a.top > 0:
        symbols = symbols[:a.top]

    total = []
    for symbol in symbols:
        try:
            candles = api.klines(symbol, a.tf, limit=1440)
        except RuntimeError as exc:
            print(symbol, exc)
            continue
        r = simulate(candles, find_signals(symbol, candles, cfg), a.rr)
        total += r
        print(f"{symbol:18} ops={len(r):3}  R={sum(r):7.1f}")

    if not total:
        print("Sin operaciones.")
        return
    wins = sum(x > 0 for x in total)
    print(f"\nOperaciones: {len(total)} | Aciertos: {wins / len(total):.1%} | "
          f"R total: {sum(total):.1f} | R medio: {sum(total) / len(total):.3f}")


if __name__ == "__main__":
    main()
