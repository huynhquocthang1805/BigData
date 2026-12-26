"""Streamlit views for recorded and interactive model experiments."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from batch.forecast_vn import estimate, read_observations
from dashboard.design import MODEL_COLORS, chart
from dashboard.model_lab import train_station
from wq import contracts
from wq.config import get_settings


def show_vietnam():
    st.subheader("Ước tính theo dữ liệu trạm Việt Nam")
    target = st.selectbox("Chỉ số trong CSV", contracts.CORE_VARIABLES, format_func=contracts.LABELS_VI.get)
    st.caption(f"Cần ba cột station_id, ts, {target} ({contracts.UNITS[target]}). "
               "Mỗi trạm một dòng mỗi 15 phút. Ví dụ thời gian 2025-01-01 07:15 theo giờ Việt Nam.")
    upload = st.file_uploader("Dữ liệu quan trắc CSV", type="csv", max_upload_size=10)
    if upload is None:
        return
    try:
        upload.seek(0)
        data = read_observations(upload, target)
        station = st.selectbox("Mã trạm trong CSV", data.station_id.unique())
        frame = data[data.station_id == station]
        days = sorted(frame.ts.dt.date.unique())
        if len(days) < 9:
            st.info("Cần ít nhất 9 ngày tại trạm để chia ba tập và đánh giá dự báo trước 24 giờ.")
            return
        st.caption(f"{len(frame):,} dòng · {days[0]} đến {days[-1]} · Chọn mô hình theo RMSE validation, "
                   "sau đó đo sai số trên test. Các ngày trước validation dùng để huấn luyện.")
        left, right = st.columns(2)
        valid = left.date_input("Bắt đầu validation", days[min(len(days) - 6, int(len(days) * .7))],
                                min_value=days[0], max_value=days[-1])
        test = right.date_input("Bắt đầu test", days[min(len(days) - 3, int(len(days) * .85))],
                                min_value=days[0], max_value=days[-1])
        if st.button("Huấn luyện và dự báo tại trạm", type="primary"):
            result = estimate(frame, target, valid, test)
            st.dataframe(result, hide_index=True, width="stretch")
            if result.prediction.isna().any():
                st.warning("Một số kỳ dự báo thiếu dữ liệu đầu vào ở cuối chuỗi.")
            st.download_button("Tải dự báo và sai số", result.to_csv(index=False), "du_bao_tram.csv",
                               "text/csv", on_click="ignore")
    except (ValueError, TypeError, OverflowError) as error:
        st.error(f"Kiểm tra cột dữ liệu, đơn vị và mốc chia tập. {error}")


def show_lab(station_labels, selected_station=None, lake=None):
    recorded, forecast, training, vietnam, yearly = st.tabs(
        ["So sánh điền khuyết", "Benchmark dự báo", "Huấn luyện theo trạm", "Trạm Việt Nam", "Theo năm"])
    with yearly:
        from wq.hydrology import annual
        stats = annual()
        if stats.empty:
            st.info("Chưa có đặc trưng năm. Chạy python -m batch.annual_features với thư mục Silver.")
        else:
            options = sorted(set(station_labels).intersection(stats.station_id))
            if options:
                a, b = st.columns(2)
                sid = a.selectbox("Trạm so sánh", options, format_func=station_labels.get,
                                  index=options.index(selected_station) if selected_station in options else 0)
                var = b.selectbox("Chỉ số theo năm", contracts.VARIABLE_NAMES, format_func=contracts.LABELS_VI.get,
                                  index=contracts.VARIABLE_NAMES.index("discharge"))
                cols = ["year", "month", *(var + suffix for suffix in ("_n", "_p01", "_median", "_p99"))]
                if var == "discharge":
                    cols.append("rise_1h_p99")
                table = stats.loc[stats.station_id == sid, cols].copy()
                table["year"] = table.year.astype(str)
                st.plotly_chart(px.line(table, x="month", y=var + "_median", color="year", markers=True,
                                        labels={"year": "Năm", "month": "Tháng",
                                                var + "_median": f"Trung vị ({contracts.UNITS[var]})"}),
                                width="stretch")
                st.caption("n là số mốc có dữ liệu. P01 và P99 là phân vị 1% và 99% mỗi tháng. "
                           "Cảnh báo lưu lượng chỉ tham chiếu cùng tháng của các năm trước.")
                st.dataframe(table, hide_index=True, width="stretch")
    with vietnam:
        show_vietnam()
    with recorded, st.container(border=True, key="card_imputation_lab"):
        st.subheader("Kết quả điền khuyết đã đo")
        paths = sorted(Path("data/report").glob("imputation-*.csv"))
        paths = [p for p in paths if {"method", "variable", "missing_type", "missing_rate", "causal", "rmse",
                                      "mae", "seed", "n_masked", "n_scored"} <= set(pd.read_csv(p, nrows=0))]
        if paths:
            path = st.selectbox("Tập kết quả điền khuyết", paths, format_func=lambda p: p.stem)
            scores = pd.read_csv(path)
            a, b, c = st.columns(3, vertical_alignment="bottom")
            variables = list(scores["variable"].unique())
            variable = a.selectbox("Thông số", variables, index=variables.index("dissolved_oxygen")
                                   if "dissolved_oxygen" in variables else 0, format_func=contracts.LABELS_VI.get)
            missing_type = b.selectbox("Kiểu khuyết", ["block", "random"],
                                       format_func={"block": "Theo đoạn", "random": "Ngẫu nhiên"}.get)
            causal = c.toggle("Chỉ mô hình dùng được online", value=True)
            selected = scores[(scores.variable == variable) & (scores.missing_type == missing_type)]
            if causal:
                selected = selected[selected.causal]
            summary = selected.groupby(["method", "missing_rate"], as_index=False).agg(
                rmse=("rmse", "mean"), mae=("mae", "mean"), seeds=("seed", "nunique"),
                n_masked=("n_masked", "sum"), n_scored=("n_scored", "sum"),
            )
            summary["missing_pct"] = summary.missing_rate * 100
            summary["coverage_pct"] = 100 * summary.n_scored.div(summary.n_masked.where(summary.n_masked.gt(0)))
            figure = px.line(summary, x="missing_pct", y="rmse", color="method", markers=True,
                             color_discrete_sequence=MODEL_COLORS,
                             labels={"missing_pct": "Tỷ lệ che (%)", "method": "Mô hình"})
            st.plotly_chart(chart(figure, yaxis_title=f"RMSE ({contracts.UNITS[variable]})"), width="stretch", theme=None)
            st.caption("RMSE và MAE trung bình theo seed. Độ phủ là tỷ lệ điểm bị che có dự đoán để chấm.")
            st.dataframe(summary[["method", "missing_pct", "rmse", "mae", "coverage_pct", "seeds"]],
                         hide_index=True, width="stretch",
                         column_config={
                             "method": "Mô hình", "missing_pct": "Tỷ lệ che (%)",
                             "rmse": st.column_config.NumberColumn("RMSE", format="%.4f"),
                             "mae": st.column_config.NumberColumn("MAE", format="%.4f"),
                             "coverage_pct": st.column_config.NumberColumn("Độ phủ (%)", format="%.2f"),
                             "seeds": "Số seed",
                         })
            st.download_button("Tải CSV benchmark điền khuyết", path.read_bytes(), path.name, "text/csv")
        else:
            st.info("Chưa có CSV benchmark. Mở trang Điền khuyết để thử trực tiếp trên một trạm.")

    with forecast, st.container(border=True, key="card_forecast_lab"):
        st.subheader("Benchmark dự báo theo thông số")
        paths = {}
        for variable in contracts.VARIABLE_NAMES:
            prefix = "forecast" if variable == "dissolved_oxygen" else f"forecast-{variable}"
            results = [p for split in ("test", "valid") if (p := Path(f"data/report/{prefix}-{split}.csv")).is_file()]
            if results:
                paths[variable] = results
        if paths:
            variables = list(paths)
            target = st.selectbox("Thông số benchmark", variables, format_func=contracts.LABELS_VI.get,
                                  index=variables.index("dissolved_oxygen") if "dissolved_oxygen" in paths else 0)
            path = st.selectbox("Tập kết quả dự báo", paths[target], format_func=lambda p: p.stem)
            scores = pd.read_csv(path)
            figure = px.line(scores, x="horizon_min", y="rmse", color="model", markers=True,
                             color_discrete_sequence=MODEL_COLORS,
                             labels={"horizon_min": "Khoảng dự báo (phút)", "model": "Mô hình"})
            st.plotly_chart(chart(figure, yaxis_title=f"RMSE ({contracts.UNITS[target]})"), width="stretch", theme=None)
            st.dataframe(scores, hide_index=True, width="stretch")
            st.download_button("Tải CSV benchmark dự báo", path.read_bytes(), path.name, "text/csv")
        else:
            st.info("Chạy benchmark dự báo Spark để tạo bảng kết quả validation và test trong data/report.")

    with training, st.container(border=True, key="card_training"):
        st.subheader("Thí nghiệm trên dữ liệu Silver")
        st.caption(f"{lake or get_settings().lake_path}/silver/measurements · {len(station_labels)} trạm")
        a, b, c = st.columns([2, 1, 1])
        station_ids = list(station_labels)
        station = a.selectbox("Trạm huấn luyện", station_ids, format_func=station_labels.get,
                              index=station_ids.index(selected_station) if selected_station in station_ids else 0)
        task = b.selectbox("Bài toán", ["imputation", "forecast"],
                           format_func={"imputation": "Điền khuyết", "forecast": "Dự báo theo thông số"}.get)
        split = c.selectbox("Tập đánh giá", ["valid", "test"])
        if task == "imputation":
            from dashboard.imputation_view import show_imputation
            show_imputation(station, split, lake)
            return
        from dashboard.station_catalog import station_profile
        try:
            windows, channels = station_profile(station, lake)
        except (ValueError, OSError) as exc:
            st.warning(f"Không đọc được kỳ huấn luyện của trạm {station}. {exc}")
            return
        targets = [c for c in contracts.VARIABLE_NAMES if c in channels or c not in contracts.CORE_VARIABLES]
        target = st.selectbox("Thông số huấn luyện", targets, format_func=contracts.LABELS_VI.get,
                              index=targets.index("dissolved_oxygen") if "dissolved_oxygen" in targets else 0)
        signature = (lake, station, split, task, target)
        st.caption(f"Huấn luyện từ {windows['train'][0]} đến trước {windows['train'][1]}. "
                   "Chọn mô hình trên validation và báo cáo sai số trên test.")
        submit = st.button("Huấn luyện và đánh giá", type="primary", disabled=station is None)
        if submit:
            st.session_state.pop("station_experiment", None)
            try:
                with st.spinner("Đang đọc Silver và đánh giá trên khoảng thời gian đã chọn…"):
                    scores, preview, artifact = train_station(station, split, task, "block", .1, target, lake=lake)
                st.session_state["station_experiment"] = (signature, scores, preview, artifact)
            except Exception as error:
                st.error(f"Không chạy được thí nghiệm. Kiểm tra đường dẫn Silver và dữ liệu của trạm. {error}")
        saved = st.session_state.get("station_experiment")
        if saved and saved[0] == signature:
            _, scores, preview, artifact = saved
            title = contracts.LABELS_VI[target]
            st.markdown(f"**{station} · {split} · {title}**")
            st.dataframe(scores, hide_index=True, width="stretch")
            if preview is not None:
                horizon = st.selectbox("Khoảng dự báo (phút)", sorted(preview.horizon_min.unique()))
                series = preview[preview.horizon_min == horizon]
                figure = px.line(series, x="target_ts", y=["observed", "ridge", "persistence", "seasonal_naive"],
                                 color_discrete_sequence=MODEL_COLORS,
                                 labels={"target_ts": "Thời điểm quan trắc", "variable": "Chuỗi", "value": contracts.LABELS_VI[target]})
                st.plotly_chart(chart(figure, yaxis_title=f"{contracts.LABELS_VI[target]} ({contracts.UNITS[target]})"), width="stretch", theme=None)
            metrics, models = st.columns(2)
            metrics.download_button("Tải CSV thí nghiệm", scores.to_csv(index=False), f"{station}-{task}-{split}.csv",
                                    "text/csv")
            model_name = "ridge"
            suffix = f"-{target}" if task == "forecast" and target != "dissolved_oxygen" else ""
            models.download_button(f"Tải mô hình {model_name}", artifact, f"{station}-{model_name}{suffix}.joblib",
                                   "application/octet-stream")
            st.caption("Tệp mô hình được fit riêng cho trạm đã chọn. Cấu hình streaming được quản lý qua Docker Compose.")
