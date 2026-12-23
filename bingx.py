"""Cliente de datos PÚBLICOS de BingX (futuros perpetuos USDT-M). No usa API key."""
import logging
import time

import requests

BASE = "https://open-api.bingx.com"
UNITS = {"m": 60_000, "h": 3_600_000, "d": 86_400_000}
log = logging.getLogger("bingx")


def interval_ms(tf):
    return int(tf[:-1]) * UNITS[tf[-1]]


class BingX:
    def __init__(self, rps=5):
        self.session = requests.Session()
        self.gap = 1 / rps
        self.last = 0.0

    def _get(self, path, params=None, retries=4):
        error = None
        for attempt in range(retries):
            time.sleep(max(0, self.last + self.gap - time.monotonic()))
            self.last = time.monotonic()
            try:
                r = self.session.get(BASE + path, params=params, timeout=15)
                r.raise_for_status()
                body = r.json()
                if body.get("code", 0) == 0:
                    return body.get("data") or []
                error = f"{body.get('code')}: {body.get('msg')}"
            except (requests.RequestException, ValueError) as exc:
                error = str(exc)
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
        raise RuntimeError(f"BingX {path}: {error}")

    def symbols(self, exclude_tradfi=True):
        out = []
        for c in self._get("/openApi/swap/v2/quote/contracts"):
            s = c.get("symbol", "")
            if not s.endswith("-USDT") or str(c.get("status", 1)) != "1":
                continue
            # Los contratos NC... son acciones, materias primas, forex, etc.
            if exclude_tradfi and s.startswith("NC"):
                continue
            out.append(s)
        return sorted(out)

    def volumes(self):
        """Volumen 24h en USDT por símbolo."""
        return {t["symbol"]: float(t.get("quoteVolume") or 0)
                for t in self._get("/openApi/swap/v2/quote/ticker")}

    def klines(self, symbol, tf, limit=300):
        """Solo velas cerradas, de la más antigua a la más reciente."""
        data = self._get("/openApi/swap/v3/quote/klines",
                         {"symbol": symbol, "interval": tf, "limit": limit})
        step, now = interval_ms(tf), int(time.time() * 1000)
        candles = [{"time": int(k["time"]), "high": float(k["high"]),
                    "low": float(k["low"]), "close": float(k["close"])}
                   for k in data if int(k["time"]) + step <= now]
        return sorted(candles, key=lambda c: c["time"])
