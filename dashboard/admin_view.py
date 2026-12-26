import streamlit as st

from dashboard import admin_auth
from wq import tuning


def show_admin():
    if not admin_auth.CREDENTIAL.is_file():
        st.info("Quản trị chưa được kích hoạt. Chủ máy cần đặt mật khẩu trong terminal.")
        return
    if not admin_auth.valid(st.session_state.get("admin_session")):
        st.session_state.pop("admin_session", None)
        with st.form("login", clear_on_submit=True):
            user = st.text_input("Tên đăng nhập")
            password = st.text_input("Mật khẩu", type="password", max_chars=256)
            if st.form_submit_button("Đăng nhập", type="primary"):
                session = admin_auth.authenticate(user, password)
                if session:
                    st.session_state.admin_session = session
                    st.rerun()
                st.error("Đăng nhập thất bại. Sau 8 lần thử trong một phút, hãy đợi một phút.")
        return
    if st.button("Đăng xuất"):
        st.session_state.pop("admin_session")
        st.rerun()
    cfg = tuning.load()
    st.caption("Phiên quản trị có hiệu lực 15 phút. Cấu hình áp dụng cho toàn hệ thống.")
    with st.form("tune"):
        st.subheader("Điền khuyết và cảnh báo")
        names = {"default": "Theo Docker", "locf": "Giá trị cuối", "ewm": "Trung bình mũ",
                 "rolling_median": "Trung vị trượt", "annual": "Trung vị tháng có trọng số theo năm"}
        imputer = st.selectbox("Phương pháp điền khuyết", list(names), index=list(names).index(cfg.imputer),
                               format_func=names.get)
        window = st.slider("Cửa sổ trung vị hoặc span EWM (mốc 15 phút)", 2, 96, cfg.window)
        decay = st.slider("Trọng số tương đối mỗi năm lùi về trước", .1, 1., cfg.year_decay, .05)
        factor = st.number_input("Hệ số nhân ngưỡng P99 mức tăng lưu lượng trong 1 giờ", .5, 5., cfg.rise_factor, .1)
        st.caption("API và Spark đọc cấu hình mới ở yêu cầu hoặc lô dữ liệu tiếp theo. Lịch sử được giữ nguyên.")
        st.subheader("Huấn luyện Ridge theo trạm")
        alpha = st.number_input("Alpha (mức phạt L2)", .001, 1000., cfg.ridge_alpha, .1, format="%.3f")
        st.caption("Alpha áp dụng cho lần huấn luyện tiếp theo ở trang Mô hình. Hệ số Ridge đang phục vụ được giữ nguyên.")
        if st.form_submit_button("Lưu cấu hình", type="primary"):
            from batch.annual_features import OUTPUT
            if imputer == "annual" and not OUTPUT.is_file():
                st.error("Cần tạo bảng đặc trưng theo năm trước.")
                return
            if not admin_auth.valid(st.session_state.get("admin_session")):
                st.error("Vui lòng đăng nhập lại.")
                return
            tuning.save(tuning.Tuning(imputer=imputer, window=window, year_decay=decay,
                                      rise_factor=factor, ridge_alpha=alpha))
            st.success("Đã lưu cấu hình.")
