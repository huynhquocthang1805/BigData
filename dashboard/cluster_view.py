"""Read actual worker allocations and executor task counts on the Compose network."""
import pandas as pd
import requests
import streamlit as st


def _get(url):
    with requests.Session() as client:
        client.trust_env = False
        response = client.get(url, timeout=(1, 3))
        response.raise_for_status()
        return response.json()


@st.cache_data(ttl=8, show_spinner=False)
def snapshot():
    master, executors = None, []
    try:
        master = _get("http://spark-master:8080/json/")
    except (requests.RequestException, ValueError):
        pass
    try:
        base = "http://stream-processor:4040/api/v1/applications"
        apps = _get(base)
        if apps:
            executors = _get(f"{base}/{apps[0]['id']}/executors")
    except (requests.RequestException, ValueError):
        pass
    return master, executors


def show_cluster():
    with st.container(border=True):
        st.subheader("Cụm Spark")
        master, executors = snapshot()
        if master:
            rows = master.get("workers", [])
            alive = [r for r in rows if r["state"] == "ALIVE"]
            a, b, c = st.columns(3)
            a.metric("Worker hoạt động", f"{len(alive)} / {len(rows)}")
            b.metric("Core đã cấp", f"{master['coresused']} / {master['cores']}")
            c.metric("Tác vụ hoàn tất", sum(e["completedTasks"] for e in executors) if executors else "—")
            if rows:
                st.dataframe(pd.DataFrame([{"Worker": r["host"], "Trạng thái": r["state"],
                                            "Core đã cấp": r["coresused"], "Tổng core": r["cores"],
                                            "RAM đã cấp (MiB)": r["memoryused"], "RAM (MiB)": r["memory"]}
                                           for r in rows]), hide_index=True, width="stretch")
        else:
            st.caption("Không có phản hồi từ Spark Master. Spark local chạy trực tiếp trong tiến trình driver.")
        if executors:
            st.caption("Tác vụ của ứng dụng streaming hiện tại. Một máy vật lý có thể chạy nhiều worker.")
            st.dataframe(pd.DataFrame([{"Executor": e["id"], "Địa chỉ": e["hostPort"],
                                        "Đang xử lý": e["activeTasks"], "Hoàn tất": e["completedTasks"],
                                        "Lỗi": e["failedTasks"]} for e in executors]),
                         hide_index=True, width="stretch")
        else:
            st.info("Đang chờ số liệu từ Spark Streaming.")
