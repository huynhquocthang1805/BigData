"""Offline test results from the multi-target experiment."""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.design import asset_json
from wq.wqi import WQI_CLASSES, wqi_class

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs/report/three_targets"
UNITS = {"pH": "pH", "COD": "mg/L", "WQI": "điểm WQI"}
PALETTE = dict(zip([label for _, label in WQI_CLASSES],
                   ["#007353", "#56a56b", "#ecb735", "#dc702d", "#bd3737"]))


@st.cache_data
def read_files(version):
    catalog = pd.DataFrame(json.loads((ROOT / "config/stations_large.json").read_text("utf-8"))["stations"])
    wqi = pd.read_csv(RESULTS / "wqi_daily.csv.gz", parse_dates=["ts"]).merge(
        catalog[["station_id", "latitude", "longitude", "name"]], on="station_id", validate="many_to_one")
    return pd.read_csv(RESULTS / "scores.csv"), wqi


@st.cache_data
def station_choices(target, version):
    stations = pd.read_parquet(RESULTS / "predictions.parquet", columns=["station_id"], filters=[("target", "==", target)])
    return sorted(stations.station_id.unique())


def show_targets():
    files = [RESULTS / f for f in ("scores.csv", "predictions.parquet", "wqi_daily.csv.gz")]
    if not all(f.is_file() for f in files):
        st.info("Chạy notebook dự báo ba chỉ số để tạo kết quả test.")
        return
    versions = tuple(f.stat().st_mtime_ns for f in files)
    scores, daily = read_files(versions)
    forecast, network = st.tabs(["Dự báo và thực đo", "WQI giữa các trạm"])
    with forecast:
        c1, c2, c3 = st.columns(3)
        target = c1.selectbox("Chỉ số", ["pH", "COD", "WQI"])
        model = c2.selectbox("Mô hình", scores.loc[scores.target == target, "model"], index=1)
        station = c3.selectbox("Trạm có nhãn test", station_choices(target, versions[1]))
        filters = [("target", "==", target)]
        if target != "COD":
            filters.append(("station_id", "==", station))
        sub = pd.read_parquet(RESULTS / "predictions.parquet", filters=filters)
        rows = sub[sub.station_id == station].sort_values("ts")
        err = rows[model] - rows.actual
        row = scores[(scores.target == target) & (scores.model == model)].iloc[0]
        scope = f"Silver USGS · {row.stations}/235 trạm có mẫu test" if target != "COD" else f"COD biển · {row.stations} trạm test"
        st.caption(f"{scope} · Dự báo trước {row.horizon} · {len(rows):,} mẫu tại trạm {station} · {UNITS[target]}")
        a, b, c = st.columns(3)
        a.metric("MAE tại trạm", f"{err.abs().mean():.3f}")
        b.metric("RMSE tại trạm", f"{(err.pow(2).mean()) ** 0.5:.3f}")
        variance = rows.actual.var(ddof=0)
        c.metric("R² tại trạm", f"{1 - err.pow(2).mean()/variance:.3f}" if variance > 0 else "—")
        plot = go.Figure()
        # Keep genuine gaps visible for the regular pH and WQI series.
        series = rows.set_index("ts")
        if target != "COD":
            series = series.asfreq("h" if target == "pH" else "D")
        for col, label in [("actual", "Thực đo"), (model, model)]:
            plot.add_scatter(x=series.index, y=series[col], name=label,
                             mode="markers" if target == "COD" else "lines")
        plot.update_layout(yaxis_title=UNITS[target], xaxis_title="Thời điểm đích", height=340)
        if target == "COD":
            plot.update_xaxes(tickformat="%m/%Y", title_text="Tháng đích")
            if len(series.index) == 1:
                month = series.index[0]
                padding = pd.Timedelta(days=16)
                plot.update_xaxes(range=[month - padding, month + padding],
                                  tickvals=[month], ticktext=[month.strftime("%m/%Y")])
        st.plotly_chart(plot, width="stretch")
        if target == "COD":
            st.caption("Mỗi trạm có thể có rất ít kỳ test. Mỗi điểm dưới đây là một cặp dự báo và thực đo.")
            scatter = px.scatter(sub, x="actual", y=model, hover_data=["station_id", "ts"], opacity=0.55,
                                 labels={"actual": "COD thực đo (mg/L)", model: "COD dự báo (mg/L)"})
            upper = sub[["actual", model]].max().max()
            scatter.add_shape(type="line", x0=0, y0=0, x1=upper, y1=upper, line=dict(dash="dot"))
            st.plotly_chart(scatter, width="stretch")
        st.subheader("Kết quả gộp tất cả trạm")
        st.dataframe(scores[scores.target == target][["model", "stations", "n", "mae", "rmse", "r2"]],
                     hide_index=True, width="stretch")
    with network:
        days = sorted(daily.ts.dt.date.unique())
        date = st.date_input("Ngày quan trắc", days[-1], min_value=days[0], max_value=days[-1], format="DD/MM/YYYY")
        points = daily[daily.ts.dt.date == date].copy()
        fig = go.Figure()
        boundaries = asset_json("north-america.json")
        for kind in ("land", "states"):
            coords = [p for line in boundaries[kind] for p in [*line, (None, None)]]
            xs, ys = zip(*coords)
            fig.add_scatter(x=xs, y=ys, mode="lines", line=dict(color="#b6cbd4", width=0.7),
                            fill="toself" if kind == "land" else None, fillcolor="#ecf4f1",
                            hoverinfo="skip", showlegend=False)
        for cls, g in points.groupby(points.value.map(wqi_class)):
            fig.add_scatter(x=g.longitude, y=g.latitude, mode="markers", name=cls, text=g.name,
                            customdata=g[["station_id", "value"]], marker=dict(size=12, color=PALETTE[cls]),
                            hovertemplate=("%{text}<br>%{customdata[0]} · WQI %{customdata[1]:.2f}<br>"
                                           + str(date) + "<extra></extra>"))
        fig.update_layout(height=340, margin=dict(t=5, b=5),
                          xaxis=dict(range=[daily.longitude.min()-2, daily.longitude.max()+2], visible=False),
                          yaxis=dict(range=[daily.latitude.min()-2, daily.latitude.max()+2], visible=False))
        st.plotly_chart(fig, width="stretch")
        options = sorted(daily.station_id.unique())
        ids = st.multiselect("So sánh trạm", options, default=options[:3])
        period = st.date_input("Khoảng ngày", (days[0], days[-1]), min_value=days[0], max_value=days[-1],
                               format="DD/MM/YYYY")
        if ids and len(period) == 2:
            selected = daily[daily.station_id.isin(ids) & daily.ts.dt.date.between(*period)]
            grid = pd.date_range(*period)
            wide = selected.pivot(index="ts", columns="station_id", values="value").reindex(index=grid, columns=ids)
            chart = px.line(wide, labels={"value": "WQI", "index": "Ngày", "station_id": "Trạm"})
            chart.update_yaxes(range=[0, 101])
            st.plotly_chart(chart, width="stretch")
