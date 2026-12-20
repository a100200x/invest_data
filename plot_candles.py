import polars as pl
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 1. Загружаем данные (укажите нужный сектор, тикер и дату)
df = pl.read_parquet("data/candles_1m/sector=bigtech/ticker=YDEX/2026-12-20.parquet")

# Считаем кумулятивный VWAP за день и цвет баров объёма
df = df.with_columns([
    ((pl.col("c") * pl.col("vol")).cum_sum() / pl.col("vol").cum_sum()).alias("vwap"),
    pl.when(pl.col("c") >= pl.col("o")).then(pl.lit("#26a69a")).otherwise(pl.lit("#ef5350")).alias("color"),
])


# Перед построением fig добавьте строковую метку времени:
df = df.with_columns(
    pl.col("ts").dt.strftime("%H:%M").alias("time_str")
)


# 2. Создаём два окна: 75% высоты под цену, 25% под объёмы
fig = make_subplots(
    rows=2, cols=1,
    shared_xaxes=True,
    vertical_spacing=0.03,
    row_heights=[0.75, 0.25],
)

# Японские свечи
fig.add_trace(
    go.Candlestick(
        x=df["ts"],
        open=df["o"],
        high=df["h"],
        low=df["l"],
        close=df["c"],
        name="OHLC",
        increasing_line_color="#26a69a",
        decreasing_line_color="#ef5350",
    ),
    row=1, col=1,
)

# Линия VWAP
fig.add_trace(
    go.Scatter(
        x=df["ts"],
        y=df["vwap"],
        mode="lines",
        line=dict(color="#ffa726", width=1.5),
        name="VWAP",
    ),
    row=1, col=1,
)

# Гистограмма объёмов
fig.add_trace(
    go.Bar(
        x=df["ts"],
        y=df["vol"],
        marker_color=df["color"],
        name="Объём (лоты)",
    ),
    row=2, col=1,
)

# 3. Оформление тёмной темы в стиле TradingView
fig.update_layout(
    title="YDEX — Минутные свечи, VWAP и объём (19.12.2026)",
    template="plotly_dark",
    xaxis_rangeslider_visible=False,
    height=700,
    hovermode="x unified",
)

# Сохраняем в HTML и сразу открываем в браузере
fig.write_html("chart.html", auto_open=True)
