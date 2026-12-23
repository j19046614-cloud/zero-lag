import math
import random
import time

from backtest import simulate
import telegram
import tracker
from config import Config
from strategy import Signal, find_signals
from main import scan


def fake_candles(n=600, seed=1):
    random.seed(seed)
    price, out = 100.0, []
    start = (int(time.time() // 900) - n) * 900_000
    for i in range(n):
        price *= 1 + 0.004 * math.sin(i / 15) + random.uniform(-0.004, 0.004)
        out.append({"time": start + i * 900_000, "high": price * 1.004,
                    "low": price * 0.996, "close": price})
    return out


def test_signals_have_correct_levels():
    signals = find_signals("X-USDT", fake_candles(), Config())
    assert {s.side for s in signals} == {"LONG", "SHORT"}
    for s in signals:
        if s.side == "LONG":
            assert s.sl < s.entry < s.tp1 < s.tp2
        else:
            assert s.sl > s.entry > s.tp1 > s.tp2


def test_no_repaint():
    candles, cfg = fake_candles(), Config()
    for s in find_signals("X-USDT", candles, cfg):
        cut = [c for c in candles if c["time"] <= s.time]
        assert find_signals("X-USDT", cut, cfg, only_last=True) == [s]


def test_simulate_both_hit_counts_as_loss():
    candles = [{"time": 0, "high": 100, "low": 100, "close": 100},
               {"time": 1, "high": 130, "low": 80, "close": 100}]
    r = simulate(candles, [Signal("X", "LONG", 0, 100, 90, 120, 130)], 2)
    assert r[0] < -1


def test_scan_sends_once(tmp_path, monkeypatch):
    cfg = Config()
    cfg.state_file = str(tmp_path / "s.json")
    candles = fake_candles()
    last = find_signals("X-USDT", candles, cfg)[-1]
    candles = [c for c in candles if c["time"] <= last.time]
    shift = (int(time.time() // 900) - 1) * 900_000 - last.time
    candles = [{**c, "time": c["time"] + shift} for c in candles]

    class Api:
        def symbols(self, _): return ["X-USDT"]
        def volumes(self): return {"X-USDT": 1e6}
        def klines(self, *_): return candles

    sent, state = [], {"open": {}, "closed": []}
    monkeypatch.setattr(telegram, "send", lambda *a: sent.append(a) or True)
    scan(cfg, Api(), state)
    scan(cfg, Api(), state)
    assert len(sent) == 1


def test_close_and_learn():
    state = {"open": {}, "closed": []}
    stop = [{"time": 1, "high": 101, "low": 89, "close": 90}]
    for _ in range(5):
        tracker.open_trade(state, Signal("X", "LONG", 0, 100, 90, 120, 130), 2, True)
        assert tracker.check_close(state, "X", stop)["r"] < -1
    assert not state["open"]
    assert tracker.is_blocked(state, "X", "LONG", 10, 5)
    assert not tracker.is_blocked(state, "X", "SHORT", 10, 5)
    win = [{"time": 1, "high": 121, "low": 99, "close": 120}]
    for _ in range(5):
        tracker.open_trade(state, Signal("X", "LONG", 0, 100, 90, 120, 130), 2, False)
        tracker.check_close(state, "X", win)
    assert not tracker.is_blocked(state, "X", "LONG", 10, 5)
