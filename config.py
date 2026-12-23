"""Configuración por variables de entorno (ver .env.example)."""
import os
from dataclasses import dataclass, field

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _s(name, default=""):
    return os.getenv(name, "").strip() or default


def _bool(name, default):
    return _s(name, str(default)).lower() in ("1", "true", "yes", "si", "sí")


def _env(name, default, cast):
    return field(default_factory=lambda: cast(_s(name, default)))


@dataclass
class Config:
    telegram_token: str = _env("TELEGRAM_BOT_TOKEN", "", str)
    telegram_chat_id: str = _env("TELEGRAM_CHAT_ID", "", str)
    timeframe: str = _env("TIMEFRAME", "15m", str)
    zlema_len: int = _env("ZLEMA_LENGTH", "34", int)
    t3_len: int = _env("T3_LENGTH", "8", int)
    t3_vfactor: float = _env("T3_VFACTOR", "0.7", float)
    swing_lookback: int = _env("SWING_LOOKBACK", "10", int)
    atr_len: int = _env("ATR_LENGTH", "14", int)
    atr_buffer: float = _env("ATR_BUFFER", "0.2", float)
    tp1_r: float = _env("TP1_R", "2", float)
    tp2_r: float = _env("TP2_R", "3", float)
    min_sl_pct: float = _env("MIN_SL_PCT", "0.3", float)
    max_sl_pct: float = _env("MAX_SL_PCT", "8", float)
    min_volume_usdt: float = _env("MIN_VOLUME_USDT", "0", float)
    exclude_tradfi: bool = field(default_factory=lambda: _bool("EXCLUDE_TRADFI", True))
    max_signals: int = _env("MAX_SIGNALS_PER_SCAN", "20", int)
    requests_per_second: float = _env("REQUESTS_PER_SECOND", "5", float)
    state_file: str = _env("STATE_FILE", "state.json", str)
    learn_window: int = _env("LEARN_WINDOW", "10", int)
    learn_min_trades: int = _env("LEARN_MIN_TRADES", "5", int)
