import yfinance as yf
import pandas as pd

from ta.trend import EMAIndicator, MACD, ADXIndicator
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange

TIMEFRAME = "1d"

SYMBOLS = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "SBIN.NS",
    "LT.NS",
    "ITC.NS",
    "BHARTIARTL.NS",
    "TATAMOTORS.NS",
    "TATASTEEL.NS",
    "HINDALCO.NS",
    "MARUTI.NS",
    "AXISBANK.NS",
    "BAJFINANCE.NS",
    "ULTRACEMCO.NS",
    "ASIANPAINT.NS",
    "SUNPHARMA.NS",
    "NTPC.NS",
    "POWERGRID.NS"
]

print("Downloading NIFTY Data...")

nifty = yf.download(
    "^NSEI",
    period="300d",
    interval="1d",
    progress=False
)

if isinstance(nifty.columns, pd.MultiIndex):
    nifty.columns = nifty.columns.get_level_values(0)

nifty["EMA50"] = EMAIndicator(
    nifty["Close"],
    window=50
).ema_indicator()

nifty_uptrend = (
    float(nifty.iloc[-1]["Close"])
    >
    float(nifty.iloc[-1]["EMA50"])
)

print("NIFTY Trend :", "UPTREND" if nifty_uptrend else "DOWNTREND")


def backtest(symbol):

    print("\nChecking :", symbol)

    df = yf.download(
        symbol,
        period="6mo",
        interval=TIMEFRAME,
        progress=False,
        auto_adjust=False
    )

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    if len(df) < 120:
        return

    close = df["Close"].squeeze()
    high = df["High"].squeeze()
    low = df["Low"].squeeze()
    volume = df["Volume"].squeeze()

    df["EMA70"] = EMAIndicator(
        close,
        window=70
    ).ema_indicator()

    df["SMA50"] = close.rolling(50).mean()

    df["RSI"] = RSIIndicator(
        close,
        window=14
    ).rsi()

    macd = MACD(close)

    df["MACD"] = macd.macd()
    df["MACD_SIGNAL"] = macd.macd_signal()
    df["MACD_HIST"] = macd.macd_diff()

    adx = ADXIndicator(
        high,
        low,
        close,
        window=14
    )

    df["ADX"] = adx.adx()

    df["ATR"] = AverageTrueRange(
        high,
        low,
        close,
        window=14
    ).average_true_range()

    df["VOL20"] = volume.rolling(20).mean()
    df["VOL_RATIO"] = volume / df["VOL20"]

    wins = 0
    losses = 0
    trades = 0

    i = 70
     while i < len(df) - 10:

        last = df.iloc[i]
        prev = df.iloc[i - 1]

        last_close = float(last["Close"])
        last_ema = float(last["EMA70"])
        last_sma50 = float(last["SMA50"])
        last_atr = float(last["ATR"])

        buy_signal = (

            last["Close"] > last_ema
            and last["RSI"] > 60
            and last["MACD"] > last["MACD_SIGNAL"]
            and last["MACD_HIST"] > 0
            and last["ADX"] > 25
            and last_close > last_sma50
            and last["Close"] > prev["High"]
            and last["Close"] > last["Open"]
            and last["VOL_RATIO"] > 1.0
            and nifty_uptrend

        )

        if buy_signal:

            trades += 1

            entry = round(last_close, 2)
            sl = round(entry - (1.5 * last_atr), 2)
            target = round(entry + (entry - sl) * 3, 2)

            result = "OPEN"

            for j in range(i + 1, min(i + 11, len(df))):

                future = df.iloc[j]

                if future["Low"] <= sl:
                    losses += 1
                    result = "LOSS"
                    break

                if future["High"] >= target:
                    wins += 1
                    result = "WIN"
                    break

            print(f"\n{symbol}")
            print(f"Entry : {entry}")
            print(f"SL    : {sl}")
            print(f"Target: {target}")
            print(f"Result: {result}")

            i += 10

        else:
            i += 1
        print("\n==============================")
        print(f"{symbol} FINAL RESULT")
        print(f"Trades : {trades}")
        print(f"Wins   : {wins}")
        print(f"Losses : {losses}")

        if trades > 0:
            print(f"Win Rate : {wins / trades * 100:.2f}%")
        else:
            print("No Trades")

            print("==============================")

for symbol in SYMBOLS:
    try:
        backtest(symbol)
    except Exception as e:
        print(symbol, e) 