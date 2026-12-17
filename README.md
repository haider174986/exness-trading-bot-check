# Exness trading bot check

Can a trading bot trade gold on your Exness account? This Python script reads the MetaTrader 5 that is open on your PC and prints what would stop a bot: the gold symbol name, the Algo Trading button, trading rights, the spread, filling modes, the distance a stop needs, overnight cost and the server clock.

It only reads. It places no order, changes no setting and sends nothing to anyone. Your account number, name and balance are left out, so you can paste the output into a forum or a support chat.

## Run it

You need Windows, 64-bit Python 3.8 or newer, and MetaTrader 5 logged in to your account.

```
pip install MetaTrader5
python exness_bot_check.py
```

For another symbol, add `--symbol BTCUSDm`. With more than one MetaTrader 5 on the PC, add `--path "C:\Program Files\MetaTrader 5\terminal64.exe"`.

## What it prints

This is a run on an Exness Standard demo account on 17 December 2026:

```
OK    Connected to Exness Technologies Ltd, demo account.
OK    Algo Trading is on.
OK    Programs may trade on this account.
OK    Hedging account: every trade stays separate.
INFO  Gold is called XAUUSDm (Standard account). A bot that looks for another name never trades. Also here: XAUUSD247m.
OK    Trading in XAUUSDm is open.
OK    The broker reports no smallest distance for a stop.
INFO  Filling modes: FOK, IOC. Any other mode gives error 10030.
INFO  Smallest trade: 0.01 lot. When the price moves by 1, that trade moves by 1.00 USD.
OK    Spread now 0.20, usually 0.20 (middle of the last 120 hours). The smallest trade pays 0.20 USD.
INFO  Overnight, the smallest trade changes by -0.60 USD for a buy and +0.00 USD for a sell, unless the account is swap-free.
INFO  The server clock is UTC. Trading hours in a bot's settings often mean this clock and not yours.

0 to fix, 0 to look at.
```

`FIX` means that no bot can trade until you change it. `LOOK` means that some bots cannot, so ask the seller.

## Gold has five names at Exness

| Account | Gold is called |
|---|---|
| Standard | XAUUSDm |
| Standard Cent | XAUUSDc |
| Pro | XAUUSD |
| Raw Spread | XAUUSD or XAUUSDr |
| Zero | XAUUSD or XAUUSDz |

The list comes from Exness's help page on [account type suffixes](https://get.exness.help/hc/en-us/articles/360014560220-Account-type-suffixes) ([copy of 3 October 2026](https://web.archive.org/web/20261003143521/https://get.exness.help/hc/en-us/articles/360014560220-Account-type-suffixes)). A bot that looks for XAUUSD finds nothing on a Standard account and may wait without any message.

## The bot still does not trade

| What MetaTrader says | Line to read | What to do |
|---|---|---|
| 10027, AutoTrading disabled by client | Algo Trading | [Turn Algo Trading on](https://techkick.me/help/autotrading-disabled) |
| 10017, trade is disabled | Programs may trade | [Find out who switched it off](https://techkick.me/help/trade-disabled) |
| 10030, unsupported filling mode | Filling modes | [Pick a mode the symbol allows](https://techkick.me/help/unsupported-filling-mode) |
| Symbol not found | Gold is called | [Set the right symbol name](https://techkick.me/help/wrong-symbol) |
| Nothing, the bot skips every trade | Spread now | [Compare the spread with the bot's limit](https://techkick.me/help/spread-too-high) |
| Trades at the wrong hours | The server clock | [Server time and your time](https://techkick.me/help/mt5-time-vs-local-time) |

Every return code is in the [table of MetaTrader 5 error codes](https://techkick.me/help/mt5-error-codes).

## Choosing a trading bot for Exness

The script tells you whether a bot can run on your account. It cannot tell you whether the bot makes money. Before you pay for one, ask for its losing months and for the lot size behind each profit figure, and run it on an Exness demo account for a week. Seven checks, with our own answers to them, are in [how to choose the best trading bot for Exness](https://techkick.me/exness-trading-bot).

## Tests

`python -m unittest` runs 12 tests. They use a stand-in for MetaTrader, so they also run on Linux and Mac.

## Who made this

[Tech Kick](https://techkick.me), which sells a gold trading bot for MetaTrader 5. The script works without it. We are not affiliated with Exness or MetaQuotes.

Trading gold on margin can cost you the whole deposit. Licence: [MIT](LICENSE).
