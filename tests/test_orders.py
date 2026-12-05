"""The read-only order listing (5 Dec 2026): what the broker did, to check the diary against.
Orders are built the way alpaca-py returns them, enums included."""
from types import SimpleNamespace

from alpaca.trading.enums import OrderSide, OrderStatus

from desk import broker, log, run


def _order(t, symbol, side, avg, legs=None):
    return SimpleNamespace(submitted_at=t, filled_at=t, symbol=symbol, side=side, qty="1", filled_qty="1",
                           limit_price="0.11", filled_avg_price=avg, status=OrderStatus.FILLED,
                           id="o-" + (symbol or "mleg"), legs=legs)


def test_orders_lists_each_closed_order_oldest_first_and_writes_no_row(monkeypatch, capsys):
    monkeypatch.setattr(broker, "closed_orders_since", lambda since: [
        _order("2026-12-02 14:55:56+00:00", "UBER261204P00063000", OrderSide.BUY, "0.10"),
        _order("2026-11-30 14:51:00+00:00", "BAC261204P00046500", OrderSide.SELL, "0.15")])
    monkeypatch.setattr(log, "record", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no row")))
    run.orders()
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 2
    assert out[0].startswith("2026-11-30") and "BAC261204P00046500 sell" in out[0] and "avg 0.15" in out[0]
    assert "UBER261204P00063000 buy" in out[1] and "filled" in out[1] and "id o-UBER261204P00063000" in out[1]


def test_a_two_leg_order_is_named_by_its_legs(monkeypatch, capsys):
    legs = [SimpleNamespace(symbol="GM261204P00080000"), SimpleNamespace(symbol="GM261204P00077000")]
    monkeypatch.setattr(broker, "closed_orders_since",
                        lambda since: [_order("2026-12-01 15:00:00+00:00", None, OrderSide.BUY, "0.20", legs)])
    run.orders()
    assert "GM261204P00080000,GM261204P00077000 buy" in capsys.readouterr().out
