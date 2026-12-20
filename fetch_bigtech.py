import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import polars as pl
from t_tech.invest import CandleInterval, Client

BIGTECH_TICKERS = ["YDEX", "OZON", "VKCO", "POSI", "T", "HNFG", "ASTR"]
API_KEY = os.environ["INVEST_TOKEN"]

def run_job():
    # Забираем минутные бары за предыдущие сутки (UTC)
    end_dt = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start_dt = end_dt - timedelta(days=1)
    day_label = start_dt.strftime("%Y-%m-%d")

    with Client(API_KEY) as sdk:
        all_shares = sdk.instruments.shares().instruments
        uid_map = {
            s.ticker: s.uid
            for s in all_shares
            if s.class_code == "TQBR" and s.ticker in BIGTECH_TICKERS
        }

        for code, inst_uid in uid_map.items():
            rows = []
            for bar in sdk.get_all_candles(
                instrument_id=inst_uid,
                from_=start_dt,
                to=end_dt,
                interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
            ):
                rows.append({
                    "ts": bar.time,
                    "o": bar.open.units + bar.open.nano / 1e9,
                    "h": bar.high.units + bar.high.nano / 1e9,
                    "l": bar.low.units + bar.low.nano / 1e9,
                    "c": bar.close.units + bar.close.nano / 1e9,
                    "vol": bar.volume,
                })

            if rows:
                folder = Path(f"logs/{code}")
                folder.mkdir(parents=True, exist_ok=True)
                pl.DataFrame(rows).write_parquet(folder / f"{day_label}.parquet")

if __name__ == "__main__":
    run_job()
