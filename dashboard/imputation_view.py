"""Interactive, reproducible comparisons on held-out observations."""
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from batch.annual_features import OUTPUT
from dashboard.design import chart, MODEL_COLORS
from dashboard.model_lab import train_station
from wq import contracts, tuning


NAMES = {"locf": "LOCF", "ewm": "Trung bình mũ", "rolling_median": "Trung vị trượt",
         "kalman": "Kalman", "annual": "Theo năm", "gan": "GAN có điều kiện",
         "gain": "GAIN", "pgain": "PGAIN · Pearson"}


def show_imputation(station, split, lake=None):
    from dashboard.station_catalog import station_profile
    cfg = tuning.load()
    try:
        windows, channels = station_profile(station, lake)
    except (ValueError, OSError) as exc:
        st.warning(f"Không đọc được kỳ huấn luyện của trạm {station}. {exc}")
        return
    if windows != contracts.SPLITS:
        st.info("Trạm bắt đầu đo muộn. Dữ liệu được chia theo ngày riêng và chấm tách khỏi nhóm trạm chuẩn.")
    if not channels:
        st.info("Chưa đủ số đo để huấn luyện tại trạm này.")
        return
    missing = [contracts.LABELS_VI[c] for c in contracts.CORE_VARIABLES if c not in channels]
    if missing:
        st.caption("Chưa đủ 32 số đo trong tập huấn luyện cho " + ", ".join(missing) + ".")
    start, stop = map(date.fromisoformat, windows[split])
    end = stop - timedelta(days=1)
    dates = st.date_input("Khoảng đánh giá (UTC)", (start, end), min_value=start,
                          max_value=end, format="DD/MM/YYYY", key=f"imp_dates_{split}_{start}_{end}")
    available = [name for name in NAMES if name != "annual" or OUTPUT.is_file()]
    selected = st.multiselect("Mô hình so sánh", available, default=["locf", "kalman", "gan", "gain", "pgain"],
                              format_func=NAMES.get)
    left, right = st.columns(2)
    target = left.selectbox("Thông số trên biểu đồ", channels,
                            index=channels.index("dissolved_oxygen") if "dissolved_oxygen" in channels else 0,
                            format_func=contracts.LABELS_VI.get)
    kind = right.radio("Kiểu che", ["block", "random"], horizontal=True,
                       format_func={"block": "Mất liên tục", "random": "Ngẫu nhiên"}.get)
    rate = left.slider("Tỷ lệ che (%)", 1, 50, 10)
    duration = right.slider("Độ dài đoạn che (giờ)", 1, 24, 6, disabled=kind != "block")
    seed = int(st.number_input("Seed để lặp lại thí nghiệm", 0, 999999, 42))
    st.caption(f"Huấn luyện từ {windows['train'][0]} đến trước {windows['train'][1]} · {len(channels)} thông số. "
               f"Dùng chung các ô che để đánh giá. GAN chạy {cfg.gan_steps} bước, "
               f"learning rate {cfg.gan_lr:g}. PGAIN chọn tối đa {cfg.pearson_k} thông số liên quan theo Pearson.")
    if len(dates) != 2 or not selected:
        st.info("Chọn đủ hai ngày và ít nhất một mô hình.")
        return
    period = (dates[0].isoformat(), (dates[1] + timedelta(days=1)).isoformat())
    signature = (lake, station, split, period, target, selected, kind, rate, duration, seed, cfg.model_dump_json())
    if st.button("Huấn luyện và so sánh", type="primary", disabled=station is None):
        st.session_state.pop("imputation_run", None)
        status = st.progress(0, text="Đang đọc Silver…")
        try:
            scores, preview, artifacts = train_station(
                station, split, "imputation", kind, rate / 100, target, selected=selected, seed=seed,
                block_steps=duration * 4, period=period, lake=lake,
                progress=lambda i, n, name: status.progress(i / n, text=f"{i+1}/{n} · {NAMES[name]}"))
            st.session_state.imputation_run = (signature, scores, preview, artifacts)
        except Exception as exc:
            st.error(f"Không hoàn tất thí nghiệm. {exc}")
        finally:
            status.empty()
    saved = st.session_state.get("imputation_run")
    if not saved:
        return
    config, scores, preview, artifacts = saved
    if config != signature:
        st.info("Bạn đã đổi cấu hình. Chạy lại để xem kết quả tương ứng.")
        return
    table = scores[scores.variable == target].sort_values("rmse")
    unit = contracts.UNITS[target]
    st.subheader(f"{contracts.LABELS_VI[target]} · {station}")
    if table.n_scored.any():
        metric = st.radio("So sánh theo", ["RMSE", "MAE", "Độ phủ (%)", "Thời gian fit (s)"], horizontal=True)
        col = {"RMSE": "rmse", "MAE": "mae", "Độ phủ (%)": "coverage_pct", "Thời gian fit (s)": "fit_s"}[metric]
        ordered = table.sort_values(col, ascending=col != "coverage_pct")
        fig = go.Figure(go.Bar(x=ordered.model.map(NAMES), y=ordered[col], marker_color="#177caa",
                               texttemplate="%{y:.4g}", textposition="auto"))
        st.plotly_chart(chart(fig, 250, unit if col in ("rmse", "mae") else metric), theme=None, width="stretch")
        st.caption("Sai số chỉ tính trên các ô có kết quả. Xem cả độ phủ khi so sánh mô hình.")
        st.dataframe(table[["model", "n_masked", "n_scored", "coverage_pct", "rmse", "mae", "r2", "fit_s",
                            "transform_s"]], hide_index=True, width="stretch")
        masked = preview[preview.masked]
        days = sorted(masked.ts.dt.date.unique())
        day = st.selectbox("Ngày có dữ liệu bị che", days, format_func=lambda t: t.strftime("%d/%m/%Y"))
        view = preview[preview.ts.dt.date == day]
        series = st.multiselect("Đường hiển thị", list(artifacts), default=list(artifacts), format_func=NAMES.get)
        fig = go.Figure(go.Scatter(x=view.ts, y=view.observed, name="Đo thật", mode="lines",
                                   line=dict(color="#24324a", width=2)))
        for index, name in enumerate(series):
            fig.add_trace(go.Scatter(x=view.ts, y=view[name], name=NAMES[name], mode="markers+lines",
                                     line=dict(color=MODEL_COLORS[index % len(MODEL_COLORS)]), connectgaps=False))
        st.plotly_chart(chart(fig, 330, unit), theme=None, width="stretch")
        st.download_button("Tải các điểm bị che và giá trị điền", masked.to_csv(index=False),
                           f"{station}-{target}-{split}-masked.csv", "text/csv")
    else:
        st.info("Thông số này chưa có ô để chấm. Xem kết quả các thông số khác trong CSV.")
    model = st.selectbox("Mô hình cần tải", list(artifacts), format_func=NAMES.get)
    left, right = st.columns(2)
    left.download_button("Tải chỉ số tất cả thông số", scores.to_csv(index=False),
                         f"{station}-{split}-scores.csv", "text/csv")
    right.download_button(f"Tải {NAMES[model]}", artifacts[model], f"{station}-{model}.joblib")
    st.caption("Mô hình tải xuống chỉ được huấn luyện cho trạm đã chọn. Mô hình đang phục vụ được quản lý riêng.")
