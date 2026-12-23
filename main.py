"""Escanea BingX al cierre de cada vela y envía señales a Telegram."""
import json
import logging
import os
import sys
import time

from bot import telegram
from bot.bingx import BingX, interval_ms
from bot.config import Config
from bot.strategy import find_signals

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                    stream=sys.stdout)
log = logging.getLogger("main")


def load_state(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    try:
        with open(path + ".tmp", "w") as f:
            json.dump(state, f)
        os.replace(path + ".tmp", path)
    except OSError as exc:
        log.warning("No se pudo guardar el estado: %s", exc)


def scan(cfg, api, state):
    symbols = api.symbols(cfg.exclude_tradfi)
    volumes = api.volumes()
    if cfg.min_volume_usdt > 0:
        symbols = [s for s in symbols if volumes.get(s, 0) >= cfg.min_volume_usdt]
    log.info("Analizando %d monedas en %s", len(symbols), cfg.timeframe)

    step = interval_ms(cfg.timeframe)
    found, errors = [], 0
    for symbol in symbols:
        try:
            candles = api.klines(symbol, cfg.timeframe)
            # Ignora mercados sin datos recientes
            if not candles or time.time() * 1000 - candles[-1]["time"] > 3 * step:
                continue
            found += [s for s in find_signals(symbol, candles, cfg, only_last=True)
                      if state.get(symbol) != s.time]
        except Exception as exc:  # una moneda con error no detiene el escaneo
            errors += 1
            log.debug("%s: %s", symbol, exc)

    # Primero las de mayor liquidez
    found.sort(key=lambda s: volumes.get(s.symbol, 0), reverse=True)
    selected = found[:cfg.max_signals] if cfg.max_signals > 0 else found
    sent = 0
    for s in selected:
        text = telegram.format_signal(s, cfg.timeframe, volumes.get(s.symbol, 0))
        if telegram.send(cfg.telegram_token, cfg.telegram_chat_id, text):
            state[s.symbol] = s.time
            sent += 1
            save_state(cfg.state_file, state)
    log.info("Señales: %d | enviadas: %d | errores: %d", len(found), sent, errors)
    return found


def main():
    cfg = Config()
    if not cfg.telegram_token or not cfg.telegram_chat_id:
        sys.exit("Faltan TELEGRAM_BOT_TOKEN y/o TELEGRAM_CHAT_ID")
    api = BingX(cfg.requests_per_second)
    state = load_state(cfg.state_file)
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
