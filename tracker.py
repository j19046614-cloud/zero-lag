"""Sigue cada señal hasta su cierre (operación virtual) y aprende de los resultados.

state = {"open": {simbolo: operacion}, "closed": [operaciones]}
"""
import json
import logging
import os

FEE = 0.0005  # comisión estimada por lado
log = logging.getLogger("tracker")


def load_state(path):
    try:
        with open(path) as f:
            state = json.load(f)
    except FileNotFoundError:
        state = {}
    except (OSError, ValueError) as exc:
        # No sobrescribir un historial que existe pero no se puede leer
        raise SystemExit(f"No se pudo leer {path}: {exc}")
    return {"open": state.get("open", {}), "closed": state.get("closed", [])}


def save_state(path, state):
    try:
        with open(path + ".tmp", "w") as f:
            json.dump(state, f)
        os.replace(path + ".tmp", path)
    except OSError as exc:
        log.warning("No se pudo guardar el estado: %s", exc)


def open_trade(state, signal, rr, sent):
    state["open"][signal.symbol] = {
        "symbol": signal.symbol, "side": signal.side, "time": signal.time,
        "entry": signal.entry, "sl": signal.sl, "rr": rr, "sent": sent}


def check_close(state, symbol, candles):
    """Si la operación tocó SL u objetivo, la cierra y la devuelve."""
    t = state["open"].get(symbol)
    if not t:
        return None
    side = 1 if t["side"] == "LONG" else -1
    risk = abs(t["entry"] - t["sl"])
    target = t["entry"] + side * t["rr"] * risk
    for c in candles:
        if c["time"] <= t["time"]:
            continue
        # Si la vela toca los dos, cuenta como stop (conservador)
        if (c["low"] <= t["sl"]) if side == 1 else (c["high"] >= t["sl"]):
            price, gross = t["sl"], -1.0
        elif (c["high"] >= target) if side == 1 else (c["low"] <= target):
            price, gross = target, t["rr"]
        else:
            continue
        del state["open"][symbol]
        closed = {**t, "exit": price, "closed": c["time"],
                  "r": gross - 2 * FEE * t["entry"] / risk}
        state["closed"] = (state["closed"] + [closed])[-5000:]
        return closed
    return None


def is_blocked(state, symbol, side, window, min_trades):
    """Bloquea moneda+dirección si su resultado reciente es negativo.

    Las señales bloqueadas se siguen en silencio: si vuelven a ir bien,
    se desbloquean solas.
    """
    recent = [t["r"] for t in state["closed"]
              if t["symbol"] == symbol and t["side"] == side][-window:]
    return len(recent) >= min_trades and sum(recent) < 0


def summary(state):
    results = [t["r"] for t in state["closed"] if t["sent"]]
    if not results:
        return "Sin operaciones cerradas"
    wins = sum(r > 0 for r in results)
    return (f"Acumulado: {len(results)} cerradas | {wins / len(results):.0%} aciertos | "
            f"{sum(results):+.1f} R")
