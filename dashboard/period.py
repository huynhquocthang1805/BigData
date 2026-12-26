"""Date and time inputs are UTC, like the charts and station timestamps."""
import datetime as dt

import pandas as pd
import streamlit as st


def period(first, last, days, key):
    if pd.isna(last) or pd.isna(first):
        return {}, "Chưa có dữ liệu"
    lo, hi = pd.to_datetime(first, utc=True), pd.to_datetime(last, utc=True)
    st.sidebar.caption(f"Dữ liệu từ {lo:%d/%m/%Y %H:%M} đến {hi:%d/%m/%Y %H:%M} UTC")
    custom = st.sidebar.radio("Thời gian", ["Gần nhất", "Tùy chọn"], horizontal=True)
    if custom == "Gần nhất":
        count = st.sidebar.slider("Số ngày dữ liệu", 1, 90, days)
        st.session_state["selected_days"] = count
        return {"days": count}, f"{count} ngày gần nhất"
    initial = max(lo, hi - pd.Timedelta(days=days))
    dates = st.sidebar.date_input("Khoảng ngày (UTC)", (initial.date(), hi.date()), min_value=lo.date(),
                                  max_value=hi.date(), format="DD/MM/YYYY", key=f"dates-{key}")
    left, right = st.sidebar.columns(2)
    start_time = left.time_input("Từ giờ", dt.time(0), step=900, key=f"begin-{key}")
    end_time = right.time_input("Đến giờ", hi.time(), step=900, key=f"end-{key}")
    if len(dates) != 2:
        st.info("Chọn thêm ngày kết thúc.")
        st.stop()
    start = dt.datetime.combine(dates[0], start_time, tzinfo=dt.timezone.utc)
    end = dt.datetime.combine(dates[1], end_time, tzinfo=dt.timezone.utc)
    if end < start or start > hi or end < lo or end - start > dt.timedelta(days=180):
        st.warning("Chọn khoảng có dữ liệu, tối đa 180 ngày, với giờ bắt đầu trước giờ kết thúc.")
        st.stop()
    return {"start": start.isoformat(), "end": end.isoformat()}, f"{start:%d/%m/%Y %H:%M} – {end:%d/%m/%Y %H:%M}"
