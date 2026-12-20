import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import polars as pl
from t_tech.invest import CandleInterval, Client

SECTORS = {
    "bigtech": ["YDEX", "OZON", "VKCO", "POSI", "T", "HNFG", "ASTR"],
    "banks": ["SBER", "SBERP", "VTBR", "BSPB", "MOEX", "CBOM"],
    "oil_gas": ["LKOH", "ROSN", "GAZP", "NVTK", "TATN", "SNGS", "SNGSP"],
    "metals": ["GMKN", "PLZL", "NLMK", "CHMF", "MAGN", "RUAL"],
    "retail": ["MGNT", "X5", "BELU", "LENT"],
}

TICKER_TO_SECTOR = {t: sec for sec, tickers in SECTORS.items() for t in tickers}
API_KEY = os.environ["INVEST_TOKEN"]
MSK = ZoneInfo("Europe/Moscow")

def run_job():
    now_msk = datetime.now(MSK)
    end_msk = now_msk.replace(hour=0, minute=0, second=0, microsecond=0)
    start_msk = end_msk - timedelta(days=1)

    start_utc = start_msk.astimezone(timezone.utc)
    end_utc = end_msk.astimezone(timezone.utc)

    with Client(API_KEY) as sdk:
        all_shares = sdk.instruments.shares().instruments
        uid_map = {
            s.ticker: s.uid
            for s in all_shares
            if s.class_code == "TQBR" and s.ticker in TICKER_TO_SECTOR
        }

        for ticker, inst_uid in uid_map.items():
            sector = TICKER_TO_SECTOR[ticker]
            rows = []
            for bar in sdk.get_all_candles(
                instrument_id=inst_uid,
                from_=start_utc,
                to=end_utc,
                interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
            ):
                rows.append({
                    "ts": bar.time.astimezone(MSK),
                    "o": bar.open.units + bar.open.nano / 1e9,
                    "h": bar.high.units + bar.high.nano / 1e9,
                    "l": bar.low.units + bar.low.nano / 1e9,
                    "c": bar.close.units + bar.close.nano / 1e9,
                    "vol": bar.volume,
                })

            if rows:
                actual_trade_date = rows[0]["ts"].strftime("%Y-%m-%d")
                folder = Path(f"data/candles_1m/sector={sector}/ticker={ticker}")
                folder.mkdir(parents=True, exist_ok=True)
                pl.DataFrame(rows).write_parquet(folder / f"{actual_trade_date}.parquet")

if __name__ == "__main__":
    run_job()
