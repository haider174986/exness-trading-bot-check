"""Run:  python -m unittest   (needs no MetaTrader and no Windows)"""
import time
import unittest
from types import SimpleNamespace as NS

import exness_bot_check as c


def symbol(name="XAUUSDm", **kw):
    d = dict(name=name, currency_base="XAU", currency_profit="USD", visible=True, trade_mode=4, trade_stops_level=0, point=0.001,
             filling_mode=3, trade_exemode=2, volume_min=0.01, spread=200, swap_long=-602.4, swap_short=0.0, swap_mode=1, ask=4300.0)
    d.update(kw)
    return NS(**d)


class FakeMT5:
    TIMEFRAME_H1 = ORDER_TYPE_BUY = 0

    def __init__(self, symbols=(), terminal=None, account=None, live=True, ounces=100, hour_spread=200, offset=0):
        self.symbols, self.live, self.ounces, self.hour_spread, self.offset = symbols, live, ounces, hour_spread, offset
        self.terminal = NS(**{**dict(connected=True, trade_allowed=True, tradeapi_disabled=False), **(terminal or {})})
        self.account = None if account is False else NS(**{**dict(company="Exness Technologies Ltd", trade_mode=0, trade_allowed=True,
                                                                  trade_expert=True, margin_mode=2, currency="USD", login=12345678,
                                                                  name="A Person", balance=987.65), **(account or {})})
        self.ticks = 0

    def terminal_info(self): return self.terminal
    def account_info(self): return self.account
    def symbols_get(self): return self.symbols
    def symbol_info(self, n): return next((s for s in self.symbols if s.name == n), None)
    def order_calc_profit(self, _side, _n, lot, a, b): return round((b - a) * lot * self.ounces, 2)
    def copy_rates_from_pos(self, *_): return [{"spread": self.hour_spread}] * 120

    def symbol_info_tick(self, _n):
        self.ticks += self.live
        return NS(time=int(time.time()) + self.offset, time_msc=self.ticks, ask=4300.0)


def report(mt5, **kw):
    return c.run(mt5, wait=0.5, **kw)


def line(result, word):
    found = [r for r in result if word in r[1]]
    assert len(found) == 1, (word, result)
    return found[0]


class Good(unittest.TestCase):
    def test_a_normal_standard_account_has_nothing_to_fix(self):
        r = report(FakeMT5([symbol("XAUUSD247m"), symbol()]))
        self.assertFalse([x for x in r if x[0] in (c.FIX, c.LOOK)])
        self.assertIn("XAUUSDm (Standard account)", line(r, "Gold is called")[1])
        self.assertIn("Also here: XAUUSD247m", line(r, "Gold is called")[1])
        self.assertIn("moves by 1.00 USD", line(r, "Smallest trade")[1])
        self.assertIn("Spread now 0.20, usually 0.20", line(r, "Spread now")[1])
        self.assertIn("-0.60 USD for a buy and +0.00 USD for a sell", line(r, "Overnight")[1])
        self.assertIn("server clock is UTC.", line(r, "server clock")[1])

    def test_nothing_personal_is_printed(self):
        text = " ".join(t for _, t in report(FakeMT5([symbol()])))
        for secret in ("12345678", "A Person", "987"):
            self.assertNotIn(secret, text)


class Problems(unittest.TestCase):
    def test_switches(self):
        for change, word, level in (({"connected": False}, "No connection", c.FIX), ({"trade_allowed": False}, "Algo Trading is off", c.FIX),
                                    ({"tradeapi_disabled": True}, "Python programs", c.LOOK)):
            self.assertEqual(line(report(FakeMT5([symbol()], terminal=change)), word)[0], level)

    def test_account_rights(self):
        self.assertEqual(line(report(FakeMT5([symbol()], account={"trade_allowed": False})), "investor")[0], c.FIX)
        self.assertEqual(line(report(FakeMT5([symbol()], account={"trade_expert": False})), "does not let programs")[0], c.FIX)
        self.assertEqual(line(report(FakeMT5([symbol()], account={"margin_mode": 0})), "Netting")[0], c.LOOK)

    def test_no_account(self):
        r = report(FakeMT5([symbol()], account=False))
        self.assertEqual((len(r), r[0][0]), (1, c.FIX))

    def test_symbol(self):
        self.assertEqual(line(report(FakeMT5([])), "No gold symbol")[0], c.FIX)
        self.assertEqual(line(report(FakeMT5([symbol()]), symbol="XAUUSD"), "does not exist")[0], c.FIX)
        self.assertEqual(line(report(FakeMT5([symbol(trade_mode=3)])), "close only")[0], c.FIX)
        self.assertEqual(line(report(FakeMT5([symbol(visible=False)])), "Market Watch")[0], c.LOOK)
        self.assertIn("0.05 away", line(report(FakeMT5([symbol(trade_stops_level=50)])), "at least")[1])
        self.assertEqual(line(report(FakeMT5([symbol()])), "no smallest distance")[0], c.OK)

    def test_wide_spread(self):
        self.assertEqual(line(report(FakeMT5([symbol(spread=401)])), "Spread now")[0], c.LOOK)
        self.assertEqual(line(report(FakeMT5([symbol(spread=400)])), "Spread now")[0], c.OK)

    def test_closed_market(self):
        r = report(FakeMT5([symbol()], live=False))
        self.assertEqual(line(r, "No new price")[0], c.LOOK)
        self.assertFalse([x for x in r if "server clock" in x[1]])


class OtherAccounts(unittest.TestCase):
    def test_names(self):
        for name, kind in (("XAUUSDc", "Standard Cent"), ("XAUUSDr", "Raw Spread"), ("XAUUSDz", "Zero"), ("XAUUSD", "Pro, Raw Spread or Zero")):
            self.assertIn(f"{name} ({kind} account)", line(report(FakeMT5([symbol(name)])), "Gold is called")[1])

    def test_another_broker(self):
        there = {"company": "Another Broker Ltd"}
        self.assertIn("Gold is called XAUUSD. ", line(report(FakeMT5([symbol("XAUUSD")], account=there)), "Gold is called")[1])
        gold = symbol("GOLD", currency_base="GOLD", trade_exemode=1, filling_mode=1, swap_long=0, swap_short=0)
        r = report(FakeMT5([gold], account=there, offset=7200))
        self.assertIn("Gold is called GOLD. ", line(r, "Gold is called")[1])
        self.assertIn("UTC+2", line(r, "server clock")[1])
        self.assertIn("No overnight cost", line(r, "overnight")[1])

    def test_filling_modes_follow_the_execution_type(self):
        """MQL5 reference, order properties: instant and request allow all three, market never RETURN, exchange always RETURN."""
        for execution, bits, modes, rest in ((0, 0, "FOK, IOC, RETURN.", False), (1, 1, "FOK, IOC, RETURN.", False),
                                             (2, 1, "FOK. ", True), (3, 2, "IOC, RETURN. ", True)):
            text = line(report(FakeMT5([symbol(trade_exemode=execution, filling_mode=bits)])), "Filling modes")[1]
            self.assertTrue(text.startswith(f"Filling modes: {modes}"), text)
            self.assertEqual("error 10030" in text, rest, text)

    def test_half_hour_clock(self):
        self.assertIn("UTC-3.5", c.check_clock(1000000 - 12600, 1000000)[1])


if __name__ == "__main__":
    unittest.main()
