"""Can a trading bot trade gold on this Exness account?

Reads the MetaTrader 5 that is open on this PC and checks the things that stop a bot: the gold symbol
name, the Algo Trading switch, trading rights, the smallest trade, the spread, the filling modes, the
stops level, hedging or netting, overnight cost and the server clock.

It only reads. It places no order, changes no setting and sends nothing to anyone. Your account number,
name and balance are never printed, so the output is safe to paste into a forum.

    pip install MetaTrader5
    python exness_bot_check.py
    python exness_bot_check.py --symbol BTCUSDm
    python exness_bot_check.py --path "C:\\Program Files\\MetaTrader 5\\terminal64.exe"

Windows only, like the MetaTrader5 package itself. Works at other MetaTrader 5 brokers too.
MIT licence. Made by Tech Kick (https://techkick.me). Not affiliated with Exness or MetaQuotes.
"""
from __future__ import annotations

import argparse
import statistics
import sys
import time

OK, LOOK, FIX, INFO = "OK", "LOOK", "FIX", "INFO"

# Exness puts the account type at the end of the symbol name.
SUFFIX = {"m": "Standard account", "c": "Standard Cent account", "r": "Raw Spread account", "z": "Zero account",
          "": "Pro, Raw Spread or Zero account"}
TRADE_MODE = {0: "switched off", 1: "buy only", 2: "sell only", 3: "close only", 4: "open"}
FOK, IOC = 1, 2                     # bits of symbol.filling_mode
REQUEST, INSTANT, MARKET = 0, 1, 2  # symbol.trade_exemode
HEDGING = 2                         # account.margin_mode
SWAP_IN_POINTS = 1                  # symbol.swap_mode
BARS = 120                          # hours of history for the usual spread


def is_gold(s):
    """Gold against the dollar: XAUUSDm at Exness, GOLD or XAUUSD.a at other brokers."""
    return s.currency_profit == "USD" and (s.currency_base == "XAU" or s.name.upper().startswith(("XAUUSD", "GOLD")))


def find_gold(symbols):
    """Every gold symbol, shortest name first: XAUUSDm before XAUUSD247m."""
    return sorted(filter(is_gold, symbols), key=lambda s: (len(s.name), s.name))


def check_terminal(terminal, account):
    out = []
    if terminal.connected:
        kind = {0: "demo account", 1: "contest account"}.get(account.trade_mode, "real account")
        out.append((OK, f"Connected to {account.company or 'the broker'}, {kind}."))
    else:
        out.append((FIX, "No connection to the broker. Look at the bottom right corner of MetaTrader."))
    if terminal.trade_allowed:
        out.append((OK, "Algo Trading is on."))
    else:
        out.append((FIX, "Algo Trading is off, so every order of a bot fails (error 10027). Press the Algo Trading button."))
    if getattr(terminal, "tradeapi_disabled", False):
        out.append((LOOK, "Python programs may not trade here (Tools > Options > Expert Advisors). An EA inside MetaTrader is not affected."))
    if not account.trade_allowed:
        out.append((FIX, "This login may not trade. You are probably logged in with the read-only (investor) password."))
    elif not account.trade_expert:
        out.append((FIX, "The broker does not let programs trade on this account. Ask its support."))
    else:
        out.append((OK, "Programs may trade on this account."))
    if account.margin_mode == HEDGING:
        out.append((OK, "Hedging account: every trade stays separate."))
    else:
        out.append((LOOK, "Netting account: all trades in one symbol are one position. Ask the seller whether the bot allows that."))
    return out


def check_symbol(s, others=(), exness=True):
    out = []
    if is_gold(s):
        suffix = s.name[6:] if s.name.startswith("XAUUSD") else None
        kind = f" ({SUFFIX[suffix]})" if exness and suffix in SUFFIX else ""
        also = f" Also here: {', '.join(others)}." if others else ""
        out.append((INFO, f"Gold is called {s.name}{kind}. A bot that looks for another name never trades.{also}"))
    if not s.visible:
        out.append((LOOK, f"{s.name} is not in Market Watch, so a bot may get no prices. Right-click Market Watch > Show All."))
    mode = TRADE_MODE.get(s.trade_mode, "unknown")
    out.append((OK if s.trade_mode == 4 else FIX, f"Trading in {s.name} is {mode}."))
    if s.trade_stops_level:
        out.append((LOOK, f"A stop must stand at least {s.trade_stops_level * s.point:.2f} away from the price."))
    else:
        out.append((OK, "The broker reports no smallest distance for a stop."))
    if s.trade_exemode in (REQUEST, INSTANT):       # here MetaTrader allows all three, whatever filling_mode says
        out.append((INFO, "Filling modes: FOK, IOC, RETURN. All three work on this account."))
    else:
        modes = [n for bit, n in ((FOK, "FOK"), (IOC, "IOC")) if s.filling_mode & bit]
        if s.trade_exemode != MARKET:
            modes.append("RETURN")
        out.append((INFO if modes else LOOK, f"Filling modes: {', '.join(modes) or 'none reported'}. Any other mode gives error 10030."))
    return out


def check_money(s, price, currency, profit, bars_spread):
    """profit(volume, price_from, price_to) gives the result of a buy in the account currency."""
    out = []
    lot = s.volume_min
    one = profit(lot, price, price + 1)
    if one is None:
        return [(LOOK, "MetaTrader could not work out the value of a trade. Run this again while the market is open.")]
    out.append((INFO, f"Smallest trade: {lot:g} lot. When the price moves by 1, that trade moves by {abs(one):.2f} {currency}."))
    now = s.spread * s.point
    cost = abs(one) * now
    if bars_spread:
        usual = statistics.median(bars_spread) * s.point
        level = LOOK if usual and now > 2 * usual else OK
        out.append((level, f"Spread now {now:.2f}, usually {usual:.2f} (middle of the last {len(bars_spread)} hours). "
                           f"The smallest trade pays {cost:.2f} {currency}."))
    else:
        out.append((INFO, f"Spread now {now:.2f}. The smallest trade pays {cost:.2f} {currency}."))
    if not s.swap_long and not s.swap_short:
        out.append((INFO, "No overnight cost on this symbol."))
    elif s.swap_mode == SWAP_IN_POINTS:
        buy, sell = (abs(one) * x * s.point for x in (s.swap_long, s.swap_short))
        out.append((INFO, f"Overnight, the smallest trade changes by {buy:+.2f} {currency} for a buy and {sell:+.2f} {currency} for a sell, "
                          "unless the account is swap-free."))
    else:
        out.append((INFO, "Trades held overnight are charged a swap. See the symbol's Specification window."))
    return out


def check_clock(server_epoch, utc_epoch):
    """MetaTrader stamps ticks in server time. Call this only with a tick that has just arrived."""
    half_hours = round((server_epoch - utc_epoch) / 1800)
    h = half_hours / 2
    name = "UTC" if not h else f"UTC{h:+g}"
    return (INFO, f"The server clock is {name}. Trading hours in a bot's settings often mean this clock and not yours.")


def fresh_tick(mt5, name, wait=15):
    """The next tick that arrives within `wait` seconds, or None when the market is closed."""
    first = mt5.symbol_info_tick(name)
    end = time.time() + wait
    while first is not None and time.time() < end:
        tick = mt5.symbol_info_tick(name)
        if tick is not None and tick.time_msc != first.time_msc:
            return tick
        time.sleep(0.2)
    return None


def run(mt5, symbol=None, wait=15):
    terminal, account = mt5.terminal_info(), mt5.account_info()
    if terminal is None or account is None:
        return [(FIX, "MetaTrader is open but no account is logged in. Log in first.")]
    out = check_terminal(terminal, account)
    if symbol:
        s, others = mt5.symbol_info(symbol), ()
        if s is None:
            return out + [(FIX, f"{symbol} does not exist on this account. Names are case-sensitive.")]
    else:
        gold = find_gold(mt5.symbols_get() or ())
        if not gold:
            return out + [(FIX, "No gold symbol (XAU against USD) on this account.")]
        s, others = gold[0], [g.name for g in gold[1:]]
    out += check_symbol(s, others, "exness" in (account.company or "").lower())

    tick = fresh_tick(mt5, s.name, wait)
    price = tick.ask if tick else s.ask
    if not price:
        return out + [(LOOK, f"No price for {s.name} yet, so the costs were not checked.")]
    bars = mt5.copy_rates_from_pos(s.name, mt5.TIMEFRAME_H1, 1, BARS)
    spreads = [int(b["spread"]) for b in bars] if bars is not None else []

    def profit(volume, start, end):
        return mt5.order_calc_profit(mt5.ORDER_TYPE_BUY, s.name, volume, start, end)

    out += check_money(s, price, account.currency, profit, spreads)
    if tick:
        out.append(check_clock(tick.time, time.time()))
    else:
        out.append((LOOK, f"No new price in {wait} seconds. The market is probably closed."))
    return out


def main():
    p = argparse.ArgumentParser(description="Can a trading bot trade gold on this Exness account? Reads only.")
    p.add_argument("--symbol", help="check this symbol instead of gold, for example BTCUSDm")
    p.add_argument("--path", help="full path of terminal64.exe, if you have more than one MetaTrader 5")
    a = p.parse_args()
    try:
        import MetaTrader5 as mt5
    except ImportError:
        sys.exit("The MetaTrader5 package is missing. Run: pip install MetaTrader5  (Windows only)")
    if not (mt5.initialize(a.path) if a.path else mt5.initialize()):
        sys.exit(f"MetaTrader 5 did not answer {mt5.last_error()}. Open it, log in and run this again.")
    try:
        print(f"MetaTrader 5 build {mt5.terminal_info().build}. Reading only: no order, no change.\n")
        result = run(mt5, a.symbol)
    finally:
        mt5.shutdown()
    for level, text in result:
        print(f"{level:<5} {text}")
    fix, look = (sum(level == x for level, _ in result) for x in (FIX, LOOK))
    print(f"\n{fix} to fix, {look} to look at.")
    return 1 if fix else 0


if __name__ == "__main__":
    sys.exit(main())
