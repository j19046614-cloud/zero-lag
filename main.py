"""Escanea BingX al cierre de cada vela y envía señales a Telegram."""
import logging
import sys
import time

import telegram
import tracker
from bingx import BingX, interval_ms
from config import Config
from strategy import find_signals

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                    stream=sys.stdout)
log = logging.getLogger("main")


def format_closes(closed, state):
    lines = [f"{'✅' if t['r'] > 0 else '❌'} CERRADA {t['symbol']} {t['side']} "
             f"a {t['exit']:.8g} ({t['r']:+.2f} R)" for t in closed]
    # Telegram limita el tamaño de cada mensaje
    for i in range(0, len(lines), 30):
        yield "\n".join(lines[i:i + 30]) + "\n\n" + tracker.summary(state)


def scan(cfg, api, state):
    symbols = api.symbols(cfg.exclude_tradfi)
    volumes = api.volumes()
    if cfg.min_volume_usdt > 0:
        symbols = [s for s in symbols if volumes.get(s, 0) >= cfg.min_volume_usdt]
    # Las operaciones abiertas se revisan aunque la moneda ya no pase el filtro
    symbols = sorted(set(symbols) | set(state["open"]))
    log.info("Analizando %d monedas en %s", len(symbols), cfg.timeframe)

    step = interval_ms(cfg.timeframe)
    found, closed, errors = [], [], 0
    for symbol in symbols:
        try:
            trade = state["open"].get(symbol)
            limit = 300
            if trade and time.time() * 1000 - trade["time"] > 290 * step:
                limit = 1440
            candles = api.klines(symbol, cfg.timeframe, limit)
            done = tracker.check_close(state, symbol, candles)
            if done:
                closed.append(done)
            # Una sola operación por moneda; ignora mercados sin datos recientes
            if (symbol in state["open"] or not candles
                    or time.time() * 1000 - candles[-1]["time"] > 3 * step):
                continue
            found += [s for s in find_signals(symbol, candles, cfg, only_last=True)
                      if not done or s.time > done["closed"]]
        except Exception as exc:  # una moneda con error no detiene el escaneo
            errors += 1
            log.debug("%s: %s", symbol, exc)

    tracker.save_state(cfg.state_file, state)
    for text in format_closes([t for t in closed if t["sent"]], state):
        telegram.send(cfg.telegram_token, cfg.telegram_chat_id, text)

    # Primero las de mayor liquidez
    found.sort(key=lambda s: volumes.get(s.symbol, 0), reverse=True)
    sent = blocked = 0
    for s in found:
        ok = False
        if tracker.is_blocked(state, s.symbol, s.side, cfg.learn_window, cfg.learn_min_trades):
            blocked += 1
        elif cfg.max_signals <= 0 or sent < cfg.max_signals:
            text = telegram.format_signal(s, cfg.timeframe, volumes.get(s.symbol, 0))
            ok = telegram.send(cfg.telegram_token, cfg.telegram_chat_id, text)
            sent += ok
        # Las no enviadas también se siguen, para aprender de ellas
        tracker.open_trade(state, s, cfg.tp1_r, ok)
        tracker.save_state(cfg.state_file, state)
    log.info("Señales: %d | enviadas: %d | bloqueadas: %d | cerradas: %d | errores: %d",
             len(found), sent, blocked, len(closed), errors)
    return found


def main():
    cfg = Config()
    if not cfg.telegram_token or not cfg.telegram_chat_id:
        sys.exit("Faltan TELEGRAM_BOT_TOKEN y/o TELEGRAM_CHAT_ID")
    api = BingX(cfg.requests_per_second)
    state = tracker.load_state(cfg.state_file)
    telegram.send(cfg.telegram_token, cfg.telegram_chat_id,
                  f"🤖 Bot iniciado: Zero-Lag MA + T3 Velocity ({cfg.timeframe})")
    step = interval_ms(cfg.timeframe) / 1000
    while True:
        try:
            scan(cfg, api, state)
        except Exception:
            log.exception("Fallo del escaneo; se reintentará en la próxima vela")
        wait = step - time.time() % step + 5
        log.info("Próximo escaneo en %.0f s", wait)
        time.sleep(wait)


if __name__ == "__main__":
    main()
