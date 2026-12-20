from pathlib import Path
import duckdb

def generate_report():
    parquet_files = list(Path("data/candles_1m").rglob("*.parquet"))
    if not parquet_files:
        return

    query = """
    WITH raw AS (
        SELECT * FROM read_parquet('data/candles_1m/*/*/*.parquet', hive_partitioning=true)
    ),
    stats AS (
        SELECT
            ts,
            ticker,
            sector,
            c AS close_price,
            round((c - o) / o * 100, 2) AS min_return_pct,
            vol,
            avg(vol) OVER (PARTITION BY ticker) AS avg_vol,
            stddev(vol) OVER (PARTITION BY ticker) AS std_vol
        FROM raw
    ),
    anomalies AS (
        SELECT
            strftime(ts, '%Y-%m-%d %H:%M') AS time_msk,
            ticker,
            sector,
            close_price,
            min_return_pct,
            vol,
            round((vol - avg_vol) / nullif(std_vol, 0), 1) AS vol_zscore
        FROM stats
        WHERE ts >= (SELECT max(ts) - INTERVAL '24 hours' FROM raw)
    )
    SELECT *
    FROM anomalies
    WHERE vol_zscore > 3.0
    ORDER BY vol_zscore DESC
    LIMIT 10;
    """

    df = duckdb.sql(query).df()

    lines = [
        "# MOEX Data Lake & Intraday Anomaly Tracker",
        "",
        "Автоматический сбор минутных свечей голубых фишек Мосбиржи (API Т-Инвестиций) в Hive-партиционированный Parquet (`data/candles_1m/`) и поиск внутридневных аномалий объёма через DuckDB.",
        "",
        "## Топ-10 аномальных всплесков объёма (за последние сутки)",
        "",
    ]

    if df.empty:
        lines.append("*Аномальных всплесков (Z-score > 3) за последний день не зафиксировано.*")
    else:
        lines.append("| Время (МСК) | Тикер | Сектор | Цена закрытия | Изм. за мин (%) | Объём (лоты) | Z-score объёма |")
        lines.append("| :--- | :--- | :--- | :---: | :---: | :---: | :---: |")
        for _, r in df.iterrows():
            lines.append(
                f"| {r['time_msk']} | **{r['ticker']}** | {r['sector']} | {r['close_price']:.2f} | {r['min_return_pct']:+.2f}% | {int(r['vol'])} | **{r['vol_zscore']}σ** |"
            )

    Path("README.md").write_text("\n".join(lines), encoding="utf-8")

if __name__ == "__main__":
    generate_report()
