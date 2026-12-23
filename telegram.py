import logging
import time

import requests

log = logging.getLogger("telegram")


def format_signal(s, tf, volume=0):
    icon = "🟩 LARGO (LONG)" if s.side == "LONG" else "🟥 CORTO (SHORT)"
    p = lambda x: f"{x:.8g}"
    return (f"{icon}\n{s.symbol} · {tf}\n\n"
            f"Entrada: {p(s.entry)}\n"
            f"Stop Loss: {p(s.sl)} ({s.risk_pct:.2f}%)\n"
            f"Objetivo (cierre): {p(s.tp1)}\n"
            f"Referencia 3R: {p(s.tp2)}\n\n"
            f"Volumen 24h: {volume / 1e6:.2f} M USDT\n"
            f"Zero-Lag MA + T3 Velocity alineados. No es consejo financiero.")


def send(token, chat_id, text):
    """Devuelve True si Telegram aceptó el mensaje."""
    for _ in range(3):
        try:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                              json={"chat_id": chat_id, "text": text}, timeout=15)
            if r.status_code == 429:
                time.sleep(r.json().get("parameters", {}).get("retry_after", 5))
                continue
            if r.ok:
                time.sleep(1.1)
                return True
            log.error("Telegram %s: %s", r.status_code, r.text)
            return False
        except requests.RequestException as exc:
            # No se registra la excepción completa: contiene el token en la URL
            log.error("Error de red con Telegram: %s", type(exc).__name__)
            time.sleep(3)
    return False
