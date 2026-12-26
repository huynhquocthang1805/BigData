"""Build the Vietnamese Markdown report from measured scores. Run from the repository root."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from wq import contracts

ROOT = Path("docs/report")
DATA = Path("data/report")
RUN = DATA / "network-benchmark"
TABLES = ROOT / "tables"
THREE = ROOT / "three_targets"
OUT = ROOT / "bao_cao_tat_ca_mo_hinh.md"
DO = "dissolved_oxygen"
NAMES = {
    "locf": "LOCF", "linear": "Nội suy tuyến tính", "kalman": "Kalman", "knn": "KNN",
    "iterative": "Iterative", "ewm": "Trung bình mũ", "rolling_median": "Trung vị trượt",
    "annual": "Theo năm", "gan": "GAN", "gain": "GAIN", "pgain": "PGAIN",
    "persistence": "Persistence", "seasonal_naive": "Seasonal Naive", "ridge": "Ridge",
}
LABELS = {
    "water_temp": "Nhiệt độ (°C)", "specific_conductance": "Độ dẫn điện (µS/cm ở 25 °C)",
    "ph": "pH", DO: "DO (mg/L)", "turbidity": "Độ đục (FNU)", "discharge": "Lưu lượng (ft³/s)",
}
TYPES = {"block": "Theo đoạn", "random": "Ngẫu nhiên"}
SETS = {"valid": "Validation", "test": "Test"}
RATES = (.05, .1, .2, .3)
HOURS = (60, 180, 360, 1440)
lines = []


def put(text):
    lines.append(text.strip() + "\n")


def table(headers, rows, left=1):
    def row(values):
        cells = [str(v) for v in values]
        if len(cells) != len(headers) or any("|" in cell or "\n" in cell for cell in cells):
            raise ValueError(f"Invalid Markdown row {cells}")
        return "| " + " | ".join(cells) + " |"
    put("\n".join([row(headers), row(["---"] * left + ["---:"] * (len(headers) - left)),
                   *(row(values) for values in rows)]))


def number(x, digits=4):
    if pd.isna(x):
        return "—"
    return f"{x:,.{digits}f}".translate(str.maketrans(",.", ".,"))


def count(x):
    return number(x, 0)


def percent(fraction, digits=2):
    if pd.isna(fraction):
        return "—"
    if 0 < fraction < 1 and round(fraction * 100, digits) == 100:
        return "<100%"
    return number(100 * fraction, digits) + "%"


def best(x, ref, digits=4):
    s = number(x, digits)
    return f"**{s}**" if x == ref else s


def fold(title):
    put(f"<details>\n<summary>{title}</summary>")


def close():
    put("</details>")


def mean_scores(frame):
    key = ["group", "split", "variable", "missing_type", "missing_rate", "method"]
    grouped = frame.groupby(key)
    if not grouped.seed.nunique().eq(3).all() or not grouped.size().eq(3).all():
        raise ValueError("Need one row for each of three mask seeds")
    result = grouped.agg(mae=("mae", "mean"), rmse=("rmse", "mean"), r2=("r2", "mean"),
                         n_masked=("n_masked", "sum"), n_scored=("n_scored", "sum"),
                         causal=("causal", "first")).reset_index()
    result["coverage"] = result.n_scored / result.n_masked.where(result.n_masked > 0)
    return result


def pick(data, group="standard", split="test", variable=DO, kind="block"):
    return data[(data.group == group) & (data.split == split) & (data.variable == variable)
                & (data.missing_type == kind)]


def forecast_rows(sensors, target, split):
    f = sensors[(sensors.target == target) & (sensors.split == split)]
    for h in HOURS:
        q = f[f.horizon_min == h].set_index("model")
        if set(q.index) != {"persistence", "seasonal_naive", "ridge"}:
            raise ValueError("Missing predictions")
        if q.n_scored.nunique() != 1 or q.n_stations.nunique() != 1:
            raise ValueError("Mismatched forecast windows")
        yield h // 60, q


def validate(scores, sensor, target):
    if len(scores) != 2 * 2 * 2 * 4 * 3 * 5 * 11 or len(sensor) != 144:
        raise ValueError("Unexpected experiment size")
    if (scores.n_scored > scores.n_masked).any() or set(scores.seed) != {42, 43, 44}:
        raise ValueError("Invalid counts or seeds")
    if scores.groupby(["group", "split", "variable", "missing_type", "missing_rate", "seed"]).n_masked.nunique().max() != 1:
        raise ValueError("Inconsistent mask sizes")
    for group, name in [("standard", "imputation-adversarial-234-valid"), ("late", "imputation-late-valid")]:
        old = pd.read_csv(DATA / (name + ".csv"))
        current = scores[(scores.group == group) & (scores.split == "valid") & (scores.seed == 42)
                         & (scores.missing_rate == .1) & scores.method.isin(old.method.unique())]
        key = ["method", "variable", "missing_type"]
        columns = ["n_masked", "n_scored", "mae", "rmse", "r2"]
        pd.testing.assert_frame_equal(current.set_index(key)[columns].sort_index(),
                                      old.set_index(key)[columns].sort_index(), check_dtype=False,
                                      rtol=1e-7, atol=1e-7)
    preds = pd.read_parquet(THREE / "predictions.parquet")
    for row in target.itertuples():
        sample = preds[preds.target == row.target]
        y = sample.actual
        err = y - sample[row.model]
        if len(sample) != row.n or sample.station_id.nunique() != row.stations or err.isna().any():
            raise ValueError("Forecast coverage differs from the published report")
        np.testing.assert_allclose([err.abs().mean(), np.sqrt((err**2).mean()),
                                    1 - (err**2).sum() / ((y - y.mean())**2).sum()],
                                   [row.mae, row.rmse, row.r2], atol=1e-6)


def intro(data, sensors, targets):
    q = pick(data)
    block20 = q[q.missing_rate == .2]
    ridge = sensors[(sensors.split == "test") & (sensors.target == DO) & (sensors.model == "ridge")]
    put("# WaterScope · Báo cáo thực nghiệm các mô hình")
    put("**235 trạm USGS · 11 phương pháp điền khuyết · 5 mô hình dự báo**\n\n"
        "Dữ liệu nước mặt từ tháng 1/2023 đến hết tháng 12/2025. COD dùng bộ quan trắc biển riêng từ năm 2017 đến 2022.")
    put("## Kết quả chính")
    coverage = block20.set_index("method")
    median, locf = coverage.loc["rolling_median"], coverage.loc["locf"]
    put(f"**Khi mất 20% số đo oxy hòa tan (DO) theo đoạn**, trung vị trượt có RMSE thấp nhất nhưng chỉ điền được "
        f"{percent(median.coverage)} số ô đã che. LOCF đạt độ phủ **{percent(locf.coverage)}** với RMSE "
        f"**{number(locf.rmse)} mg/L**. GAN, GAIN và PGAIN đều điền đủ {count(locf.n_masked)} lượt che. "
        "Cả ba có RMSE cao hơn LOCF trong phép đo này.")
    rows = []
    for label, subset in [
        ("Điền DO, mất theo đoạn 10%", q[q.missing_rate == .1]),
        ("Điền DO, mất theo đoạn 20%", block20),
        ("DO 20%, trực tuyến và độ phủ ≥ 99%", block20[block20.causal & (block20.coverage >= .99)]),
        ("DO 20%, trong ba mạng đối kháng", block20[block20.method.isin(["gan", "gain", "pgain"])]),
    ]:
        r = subset.nsmallest(1, "rmse").iloc[0]
        rows.append([label, NAMES[r.method], number(r.rmse), number(r.mae), f"{percent(r.coverage)} ô đã che"])
    for r in ridge.sort_values("horizon_min").itertuples():
        rows.append([f"Dự báo DO sau {r.horizon_min//60} giờ", "Ridge", number(r.rmse),
                     number(r.mae), f"{count(r.n_scored)} điểm"])
    for target, name in [("pH", "pH sau 1 giờ"), ("WQI", "WQI ngày kế tiếp"), ("COD", "COD sau 3 tháng")]:
        r = targets[targets.target == target].nsmallest(1, "rmse").iloc[0]
        rows.append([name, r.model, number(r.rmse, 5), number(r.mae, 5), f"{count(r.n)} điểm"])
    table(["Bài toán trên tập test", "Mô hình có RMSE thấp nhất", "RMSE", "MAE", "Độ phủ hoặc số điểm"], rows, 2)
    put("DO và COD tính bằng mg/L. WQI tính bằng điểm. Sai số pH theo thang pH. So sánh trong từng bài toán và cùng kỳ dự báo. "
        "Phần điền DO dùng 234 trạm cùng kỳ. Trong đó, 229 trạm có điểm DO được chấm trên test. "
        "Các kết quả đứng đầu mô tả tập test. Việc lựa chọn cấu hình dùng tập validation.")
    put("**Tra nhanh** · [Điền khuyết](#dien-khuyet) · [Dự báo DO](#du-bao-do) · [pH, WQI, COD](#ba-chi-so) · "
        "[Tác động lên Ridge](#anh-huong) · [Trạm đo muộn](#tram-muon) · [Bảng chi tiết](#chi-tiet) · [Nguồn số liệu](#nguon)")
    put("## 1. Dữ liệu và cách chấm")
    cov = pd.read_csv(DATA / "network-coverage.csv")
    qc = pd.read_csv(THREE / "qc.csv").set_index("indicator")
    silver = pd.read_csv(THREE / "silver_stations.csv")
    if len(cov) != 235 or set(cov.station_id) != set(silver.station_id):
        raise ValueError("Station catalog mismatch")
    put(f"Silver có **{count(silver.rows.sum())} dòng** trên lưới 15 phút. Mỗi trạm có 105.216 mốc. "
        "Một dòng có thể chứa nhiều thông số hoặc thiếu toàn bộ số đo. "
        "Ba mạng đối kháng được huấn luyện riêng cho từng trạm, tổng cộng **705 mô hình**. "
        "Một mạng xử lý nhiều thông số, chỉ học kênh có ít nhất 32 số đo trong tập train.")
    table(["Thông số", "Ô có giá trị sau QC", "Tỷ lệ sử dụng", "Trạm đủ dữ liệu train cho ba mạng"],
          [[LABELS[c], count(qc.loc[c, "usable"]), percent(qc.loc[c, "usable"] / qc.loc[c, "input"]),
            f"{cov[c].sum()}/235"] for c in contracts.CORE_VARIABLES])
    table(["Nhóm", "Train", "Validation", "Test"],
          [["234 trạm cùng kỳ, điền khuyết", "2023–2024", "01–06/2025", "07–12/2025"],
           ["USGS-06893100, điền khuyết", "17–26/12/2025", "27–28/12/2025", "29–31/12/2025"],
           ["Dự báo cảm biến và WQI", "2023–2024", "01–06/2025", "07–12/2025"],
           ["COD biển", "2017–2020", "2021", "2022"]], 4)
    put("**Cách đọc các bảng**\n\n"
        "- MAE là sai số tuyệt đối trung bình. RMSE phạt sai số lớn mạnh hơn. Cả hai càng thấp càng tốt. R² càng gần 1 càng tốt. R² âm nghĩa là sai số bình phương lớn hơn khi dùng trung bình của mẫu chấm.\n"
        "- Với mỗi thông số, che 5%, 10%, 20% hoặc 30% số đo có thật theo hai kiểu. Che ngẫu nhiên chọn từng ô. Che theo đoạn chọn các khối 4–96 mốc, có thể ngắn hơn khi hết đoạn quan trắc hoặc đủ số ô.\n"
        "- Với từng seed 42, 43, 44, các phương pháp cùng nhận một bộ ô bị che theo trạm. Gộp sai số theo ô trước khi tính chỉ số cho từng seed, rồi lấy trung bình ba chỉ số. Độ phủ bằng tổng số ô điền được chia tổng số ô đã che qua ba lượt. Một ô có thể được che ở nhiều lượt.\n"
        "- Bảng dự báo gộp theo số điểm chấm được. Không lấy trung bình RMSE giữa các trạm. Dấu — biểu thị không có số liệu để tính.")



def imputation(data, scores):
    put('<a id="dien-khuyet"></a>\n\n## 2. So sánh 11 phương pháp điền khuyết')
    put("### 2.1. Oxy hòa tan khi mất liên tục 10%")
    put("Đơn vị MAE và RMSE là mg/L. Bảng xếp theo RMSE validation. Cột trực tuyến cho biết phương pháp "
        "có thể tính tại thời điểm nhận số đo, chỉ dùng dữ liệu đã có đến mốc đó.")
    valid, test = [pick(data, split=s).query("missing_rate == 0.1").set_index("method") for s in SETS]
    rows = []
    for m, v in valid.sort_values("rmse").iterrows():
        t = test.loc[m]
        rows.append([NAMES[m], "Có" if v.causal else "Không", best(v.rmse, valid.rmse.min()), percent(v.coverage),
                     best(t.rmse, test.rmse.min()), number(t.mae), number(t.r2), percent(t.coverage), count(t.n_scored)])
    table(["Phương pháp", "Trực tuyến", "RMSE val", "Phủ val", "RMSE test", "MAE test", "R² test",
           "Phủ test", "Lượt chấm test"], rows, 2)
    networks = test.loc[["gan", "gain", "pgain"]]
    winner = networks.rmse.idxmin()
    locf = test.loc["locf"]
    put(f"Trên {count(locf.n_masked)} lượt che ở test, LOCF điền được **{count(locf.n_scored)}** lượt. "
        f"Trong ba mạng, **{NAMES[winner]}** có RMSE thấp nhất ({number(networks.loc[winner, 'rmse'])} mg/L) "
        f"và điền được {count(networks.loc[winner, 'n_scored'])} lượt. "
        "Vì các phương pháp có thể bỏ trống những đoạn khó, cần xem độ phủ trước khi kết luận từ RMSE.")
    wide = valid[(valid.causal) & (valid.coverage >= .99)].sort_values("rmse")
    put(f"**Khi cần phủ ít nhất 99%** trên validation và xử lý trực tuyến, {NAMES[wide.index[0]]} có RMSE thấp nhất "
        f"({number(wide.iloc[0].rmse)} mg/L) trong nhóm đạt điều kiện. "
        "Mốc 99% dùng để minh họa cách cân nhắc độ phủ trong báo cáo này. Cấu hình vận hành hiện tại giữ LOCF.")
    put("### 2.2. DO thiếu theo đoạn 20% · Bảng đối chiếu với Chương 5")
    put("Cùng kịch bản với bảng chi tiết trong Chương 5, mở rộng lên 11 phương pháp trên 234 trạm cùng kỳ. "
        "Các cột sai số dùng đơn vị mg/L. Độ lệch chuẩn mẫu của RMSE đo biến động giữa ba lần che, "
        "không phản ánh biến động do huấn luyện lại mạng.")
    by_seed = pick(scores).query("missing_rate == 0.2")
    spread = by_seed.groupby("method").rmse.std()
    example = pick(data).query("missing_rate == 0.2").sort_values("rmse")
    rows = [[NAMES[r.method], number(r.mae), best(r.rmse, example.rmse.min()), number(spread[r.method]),
             number(r.r2), percent(r.coverage), count(r.n_scored)] for r in example.itertuples()]
    table(["Phương pháp", "MAE", "RMSE", "Độ lệch chuẩn RMSE", "R²", "Độ phủ", "Lượt chấm"], rows)
    put("Trung vị trượt và trung bình mũ cùng dừng điền khi cửa sổ 12 mốc không còn số đo. "
        "Vì vậy, điểm của hai phương pháp này chủ yếu phản ánh phần đầu các đoạn thiếu. "
        "Khoảng cách RMSE giữa GAN và GAIN nhỏ hơn độ lệch chuẩn của từng mạng qua ba lần che. "
        "Bảng này chưa đủ để khẳng định một mạng luôn tốt hơn mạng còn lại.")
    put("### 2.3. Sai số DO khi thay đổi tỷ lệ mất dữ liệu")
    put("RMSE test theo mg/L. Mỗi cột in đậm giá trị thấp nhất. Xem độ phủ tương ứng ở phần bảng chi tiết.")
    frame = data[(data.variable == DO) & (data.group == "standard") & (data.split == "test")]
    mat = frame.pivot(index="method", columns=["missing_type", "missing_rate"], values="rmse")
    cols = [(k, r) for k in TYPES for r in RATES]
    table(["Mô hình"] + [("Đoạn " if k == "block" else "Ngẫu nhiên ") + percent(r, 0) for k, r in cols],
          [[NAMES[m]] + [best(mat.loc[m, c], mat[c].min()) for c in cols] for m in mat.sort_values(("block", .2)).index])
    put("### 2.4. Cả năm thông số trên tập test")
    put("Mỗi ô ghi phương pháp có RMSE thấp nhất và giá trị tương ứng theo đơn vị ở tiêu đề. "
        "Để tránh ưu tiên phương pháp bỏ qua nhiều đoạn khó, bảng này chỉ xét các phương pháp trực tuyến có độ phủ từ 99% ở kịch bản đang xem.")
    rows = []
    for kind in TYPES:
        for rate in RATES:
            values = []
            for var in LABELS:
                if var not in contracts.CORE_VARIABLES:
                    continue
                q = pick(data, variable=var, kind=kind)
                q = q[(q.missing_rate == rate) & q.causal & (q.coverage >= .99)]
                if len(q):
                    row = q.nsmallest(1, "rmse").iloc[0]
                    values.append(f"{NAMES[row.method]} · {number(row.rmse)}")
                else:
                    values.append("—")
            rows.append([TYPES[kind], percent(rate, 0), *values])
    table(["Kiểu mất", "Tỷ lệ", *[LABELS[v] for v in contracts.CORE_VARIABLES]], rows, 2)
    put("### 2.5. Đối chiếu đúng phạm vi của báo cáo cũ")
    put("Báo cáo trước xét đủ danh mục 235 trạm cùng một lịch, gồm cả số đo tháng 12 của USGS-06893100 trong test. "
        "Bảng này giữ cách tính cũ cho 5 phương pháp để đối chiếu. Bảng 2.1–2.4 tách trạm đó vì ba mạng cần lịch huấn luyện riêng.")
    source = pd.read_csv(DATA / "imputation-test.csv").assign(group="original", split="test")
    q = mean_scores(source)
    q = q[(q.variable == DO) & (q.missing_type == "block")]
    rows = []
    for m, sub in q.groupby("method"):
        r = sub.set_index("missing_rate")
        rows.append([NAMES[m], *[number(r.loc[rate, "rmse"]) for rate in RATES], number(r.loc[.2, "mae"]),
                     number(r.loc[.2, "r2"]), percent(r.loc[.2, "coverage"])])
    table(["DO theo đoạn", "RMSE 5%", "RMSE 10%", "RMSE 20%", "RMSE 30%", "MAE 20%", "R² 20%", "Phủ 20%"], rows)
    put("### 2.6. Cấu hình")
    table(["Phương pháp", "Thông tin dùng để điền"],
          [["LOCF", "Giữ số đo gần nhất tối đa 8 mốc, sau đó tìm cùng giờ hôm trước và dùng số đo quá khứ nếu còn thiếu."],
           ["Nội suy tuyến tính", "Nội suy giữa hai biên quan sát. Cần biên ở tương lai nên chỉ dùng khi xử lý lại lịch sử."],
           ["Kalman", "Ước lượng trạng thái AR(1) theo trạm và thông số."],
           ["KNN", "5 láng giềng trong tối đa 1.024 hàng tham chiếu của trạm."],
           ["Iterative", "Ước lượng từng thông số từ các thông số khác bằng Bayesian Ridge, tối đa 10 vòng."],
           ["Trung bình mũ", "Hệ số làm mượt theo 12 mốc. Cần ít nhất một số đo trong 12 mốc gần nhất."],
           ["Trung vị trượt", "Trung vị của các số đo có trong cửa sổ 12 mốc."],
           ["Theo năm", "Trung vị theo tháng của các năm trước, trọng số giảm theo hệ số 0,8. Dùng LOCF cho phần còn thiếu."],
           ["GAN", "Bộ phân biệt đánh giá cả hàng dữ liệu."],
           ["GAIN", "Bộ phân biệt đánh giá từng ô, nhận một phần thông tin về mặt nạ thiếu."],
           ["PGAIN", "Biến thể dùng tương quan Pearson trên train để chọn tối đa hai thông số khác trong cùng trạm."]], 2)
    put("Ba mạng dùng 300 bước huấn luyện, lớp ẩn rộng 32, tốc độ học 0,002 và seed huấn luyện 42. "
        "Ba seed đánh giá thay đổi vị trí che, giữ nguyên trọng số. Không dùng giá trị điền làm nhãn chuẩn.")


def forecast_table(sensors, target, split):
    rows = []
    for h, q in forecast_rows(sensors, target, split):
        baseline = q.drop(index="ridge").rmse.min()
        reduction = 1 - q.loc["ridge", "rmse"] / baseline
        scores = [best(q.loc[m, "rmse"], q.rmse.min()) + " / " + number(q.loc[m, "mae"])
                  for m in ("persistence", "seasonal_naive", "ridge")]
        rows.append([f"{h} giờ", *scores, count(q.n_stations.iloc[0]), count(q.n_scored.iloc[0]), percent(reduction)])
    table(["Kỳ", "Persistence", "Seasonal Naive", "Ridge", "Trạm", "Điểm chấm", "Giảm RMSE của Ridge"], rows)


def forecast(sensors):
    put('<a id="du-bao-do"></a>\n\n## 3. Dự báo DO trên lưới 15 phút')
    put("Mỗi ô mô hình ghi **RMSE / MAE** theo mg/L. Phần trăm giảm RMSE được tính từ điểm chưa làm tròn, "
        "so Ridge với phương pháp tốt hơn giữa Persistence và Seasonal Naive. Giá trị âm nghĩa là Ridge có RMSE cao hơn.")
    for split, label in SETS.items():
        put("### " + label)
        forecast_table(sensors, DO, split)
    put("**Ridge có RMSE thấp nhất ở cả bốn kỳ trên cả hai tập.** Hiệu quả rõ nhất khi dự báo trước 3 giờ. "
        "Ở kỳ 24 giờ, tham chiếu cùng giờ hôm trước của thời điểm đích trùng với thời điểm phát nên hai phương pháp cơ sở cho cùng kết quả. "
        "Ridge dùng hệ số phạt 1, đặc trưng hiện tại, trễ 1, 3, 24 giờ và giá trị tại mốc đích lùi 24 giờ. Mỗi trạm cần ít nhất 48 cửa sổ train.")
    put("Trên test, 5 trạm thiếu toàn bộ số đo DO. USGS-06893100 có DO trong test nhưng thiếu dữ liệu train theo lịch chuẩn. "
        "Vì vậy 229/235 trạm đóng góp vào bảng dự báo DO. Cách chia riêng theo ngày ở phần 6 chỉ áp dụng cho thí nghiệm điền khuyết.")
    put("### Ridge theo loại thủy vực trên test")
    sites = pd.DataFrame(json.loads(Path("config/stations_large.json").read_text(encoding="utf-8"))["stations"])
    kinds = {"Stream": "Sông, suối", "Tidal stream": "Sông chịu triều", "Lake, Reservoir, Impoundment": "Hồ và hồ chứa",
             "Estuary": "Cửa sông", "Canal": "Kênh", "Spring": "Suối nguồn"}
    source = pd.read_csv(DATA / "forecast-test-stations.csv")
    rows = []
    for key, name in kinds.items():
        ids = sites.loc[sites.site_type == key, "station_id"]
        sub = source[(source.model == "ridge") & source.station_id.isin(ids)]
        metrics = []
        for h in HOURS:
            frame = sub[sub.horizon_min == h]
            metrics.append(number(np.sqrt(np.average(frame.rmse**2, weights=frame.n_scored))))
        rows.append([name, f"{sub.station_id.nunique()}/{len(ids)}", *metrics])
    table(["Thủy vực", "Trạm chấm được", "RMSE 1 giờ", "3 giờ", "6 giờ", "24 giờ"], rows)
    put("Hồ và hồ chứa có sai số cao nhất ở cả bốn kỳ. Kết quả cho kênh và suối nguồn chỉ đại diện cho một trạm mỗi nhóm.")
    put("### Ví dụ tại trạm USGS-01184000")
    put("API phát bốn dự báo lúc 23 giờ 45 UTC ngày 03/07/2025. "
        "Mỗi dự báo được ghép với số đo tại chính trạm này vào ngày 04/07/2025. "
        "[Bảng đối chiếu dự báo với quan trắc](tables/forecast-01184000-2025-07-04.csv).")
    sample = pd.read_csv(TABLES / "forecast-01184000-2025-07-04.csv")
    np.testing.assert_allclose((sample.y_pred - sample.y_true).abs(), sample.abs_error_mg_l)
    table(["Kỳ", "Giờ đích UTC", "DO dự báo (mg/L)", "DO đo (mg/L)", "Sai số tuyệt đối (mg/L)"],
          [[f"{r.horizon_min//60} giờ", pd.Timestamp(r.target_ts).strftime("%H:%M"), number(r.y_pred),
            number(r.y_true, 1), number(r.abs_error_mg_l)] for r in sample.itertuples()], 2)



def three_targets(results):
    put('<a id="ba-chi-so"></a>\n\n## 4. Dự báo pH, WQI và COD theo giao thức của Chương 5')
    put("Thí nghiệm pH này lấy mẫu theo giờ, còn bảng cảm biến ở phụ lục dùng lưới 15 phút. Số trạm chấm được lần lượt là "
        "226 và 225. Các con số có cùng mốc dự báo 1 giờ nhưng khác tập điểm và đặc trưng đầu vào. WQI cần lịch sử bảy ngày. "
        "COD dùng ba quan trắc quá khứ tại mỗi trạm biển và một nhãn đúng ba tháng sau.")
    cov = pd.read_csv(THREE / "coverage.csv")
    table(["Chỉ số", "Tập", "Quan trắc", "Cửa sổ hợp lệ", "Đưa vào mô hình", "Số trạm"],
          [[r.target, SETS.get(r.split, "Train"), count(r.observed), count(r.eligible), count(r.used), count(r.stations)]
           for r in cov.itertuples()], 2)
    put("### Chọn siêu tham số trên validation")
    val = pd.read_csv(THREE / "validation.csv")
    rows = []
    for target in ["pH", "WQI", "COD"]:
        for model in ["Random Forest", "GRU"]:
            group = val[(val.target == target) & (val.model == model)]
            r = group.nsmallest(1, "valid_rmse").iloc[0]
            setting = f"{r.parameter}={r.value}"
            expected = results.loc[(results.target == target) & (results.model == model), "setting"].item()
            if setting != expected:
                raise ValueError(f"Unexpected {target} setting {setting}")
            rows.append([target, model, "Độ sâu 5, 10" if model == "Random Forest" else "Epoch 1–12",
                         setting, number(r.valid_rmse, 5)])
    table(["Chỉ số", "Mô hình", "Phạm vi thử", "Chọn", "RMSE validation"], rows, 4)
    put("### Kết quả test trên cùng các điểm trong từng chỉ số")
    rows = []
    for r in results.itertuples():
        g = results[results.target == r.target]
        rows.append([r.target, r.horizon, r.model, count(r.stations), count(r.n),
                     best(r.mae, g.mae.min(), 5), best(r.rmse, g.rmse.min(), 5), best(r.r2, g.r2.max(), 5)])
    table(["Chỉ số", "Kỳ", "Mô hình", "Trạm", "Điểm", "MAE", "RMSE", "R²"], rows, 3)
    co = results[results.target == "COD"].set_index("model")
    put("Random Forest có RMSE thấp nhất cho pH và WQI, còn Persistence có MAE thấp nhất ở cả hai chỉ số. "
        f"Với COD, GRU giảm RMSE {percent(1-co.loc['GRU', 'rmse']/co.loc['Persistence', 'rmse'])} so với Persistence. "
        "Mỗi trạm biển chỉ có một nhãn test, nên R² đo sự khác biệt giữa các trạm trong mẫu gộp. "
        "Cần thêm kỳ quan trắc để kiểm tra khả năng theo dõi biến động theo thời gian tại từng trạm.")
    fold("Xem RMSE validation của toàn bộ 42 cấu hình")
    mat = val.pivot(index=["model", "parameter", "value"], columns="target", values="valid_rmse")
    table(["Mô hình", "Tham số", "Giá trị", "pH", "WQI", "COD"],
          [[name, param, value, *[number(r[t], 5) for t in ["pH", "WQI", "COD"]]]
           for (name, param, value), r in mat.iterrows()], 2)
    close()


def impact():
    put('<a id="anh-huong"></a>\n\n## 5. Điền khuyết ảnh hưởng thế nào đến dự báo DO')
    put("### 5.1. Mất liên tục 10% · Ridge dùng LOCF hoặc Kalman")
    put("Chấm trên cùng thời điểm của 229 trạm, trung bình qua ba seed. ΔRMSE bằng RMSE sau Kalman trừ RMSE sau LOCF. "
        "Số dương cho biết LOCF có sai số thấp hơn. Đơn vị mg/L.")
    delta = pd.read_csv(TABLES / "ridge-imputation-impact-test.csv")
    rows = []
    for h, group in delta.groupby("horizon_min"):
        rows.append([f"{h//60} giờ", *[number(group[c].mean(), 6) for c in
                     ("rmse_locf", "rmse_kalman", "delta_rmse_kalman_minus_locf", "mae_locf", "mae_kalman")]])
    table(["Kỳ", "RMSE LOCF", "RMSE Kalman", "ΔRMSE", "MAE LOCF", "MAE Kalman"], rows)
    put("### 5.2. Mất liên tục 20% · Ridge trong ba tình huống")
    put("Ở thí nghiệm này Ridge phát dự báo vào đầu mỗi giờ. Mốc đích phải có DO thật và nằm ngoài mặt nạ. "
        "Bảng ghi trung bình ba seed. Số điểm được làm tròn đến đơn vị. RMSE trên phần giao chỉ dùng các mốc cả ba tình huống đều dự báo được.")
    cases = pd.read_csv(TABLES / "ridge-scenarios-test.csv")
    labels = {"original": "Lịch sử gốc", "masked": "Che thêm, giữ trống", "locf": "Che thêm, điền LOCF"}
    rows = []
    for h in HOURS:
        for name, label in labels.items():
            g = cases[(cases.horizon_min == h) & (cases.scenario == name)]
            rows.append([f"{h//60} giờ", label, count(g.n_scored.mean()), percent(g.coverage.mean()),
                         number(g.mae.mean()), number(g.rmse.mean()), number(g.rmse_common.mean())])
    table(["Kỳ", "Đầu vào", "Điểm chấm", "Độ phủ", "MAE", "RMSE", "RMSE phần giao"], rows, 2)
    hh = cases[cases.horizon_min == 60].groupby("scenario").coverage.mean()
    put(f"Ở kỳ 1 giờ, điền LOCF nâng tỷ lệ phát được dự báo từ **{percent(hh['masked'])} lên {percent(hh['locf'])}**. "
        "Các điểm khó được khôi phục làm thay đổi tập chấm. Vì vậy RMSE trên tất cả dự báo có thể tăng cùng với độ phủ. "
        "Thí nghiệm này chỉ kiểm tra Ridge trên ba loại đầu vào nêu trong bảng. Chưa có phép đo tác động của GAN, GAIN hoặc PGAIN lên Ridge.")


def late(data):
    put('<a id="tram-muon"></a>\n\n## 6. Trạm USGS-06893100 bắt đầu đo muộn')
    put("Trạm chỉ có 15 ngày quan trắc chất lượng nước ở cuối năm 2025. Sau 10 ngày train và 2 ngày validation, "
        "test chỉ còn 3 ngày. Kết quả dưới đây minh họa DO khi mất liên tục 10%. Mẫu nhỏ nên không gộp vào kết quả 234 trạm cùng kỳ.")
    rows = []
    for split in SETS:
        sub = pick(data, group="late", split=split)
        part = sub[sub.missing_rate == .1].sort_values("rmse")
        for r in part.itertuples():
            rows.append([SETS[split], NAMES[r.method], count(r.n_masked), count(r.n_scored), percent(r.coverage),
                         number(r.mae), number(r.rmse), number(r.r2)])
    table(["Tập", "Phương pháp", "Lượt che", "Lượt chấm", "Độ phủ", "MAE", "RMSE", "R²"], rows, 2)


def infra():
    put("## 7. Thời gian xử lý đã đo")
    put("Các phép đo dưới đây trích từ thử nghiệm hạ tầng của Chương 5. Thời gian ETL, độ trễ của luồng và thời gian dự báo "
        "đo những công đoạn khác nhau. Các số này không đại diện cho thời gian tải trang hay độ trễ riêng của ba mạng đối kháng.")
    batch = pd.read_csv("benchmarks/results/batch_large.csv")
    rows = []
    for r in batch[batch.stations == 235].itertuples():
        rows.append([r.engine, r.mode, r.storage, count(r.cores),
                     number(r.total_s, 2) if pd.notna(r.total_s) else "Dừng sau 88 giây", count(r.values_per_s)])
    table(["Công cụ", "Chế độ", "Lưu trữ", "Core", "ETL 235 trạm (s)", "Giá trị/s"], rows, 3)
    put("Spark xử lý 129.664.155 giá trị đầu vào. Lượt pandas trên 235 trạm dừng khi giới hạn bộ nhớ là 12 GB. "
        "Hai lượt Spark đều dùng 4 core. Dòng cluster ghi chế độ chạy Spark, chưa xác nhận số máy vật lý.")
    stream = pd.read_csv("benchmarks/results/stream_stations.csv")
    table(["Trạm phát lại", "Bản ghi", "Bản ghi/s", "p50 (s)", "p95 (s)", "Số batch"],
          [[r.stations, count(r.processed_rows), count(r.throughput_rows_s), number(r.latency_p50_ms/1000, 3),
            number(r.latency_p95_ms/1000, 3), r.batches] for r in stream.itertuples()])
    put("Luồng phát lại với tốc độ đặt 1.000 bản ghi/s trong 45 giây, bật xử lý mô hình. "
        "p95 là ngưỡng mà 95% bản ghi có độ trễ thấp hơn hoặc bằng. Số trạm trong bảng biểu thị nguồn phát, không phải số người dùng đồng thời.")
    latency = pd.read_csv(TABLES / "ridge-stream-latency.csv")
    table(["Batch Ridge", "Trạm", "Dòng", "Xử lý ML (ms)", "Toàn batch (ms)", "p50 (ms)", "p95 (ms)"],
          [[r.batch_id, r.n_stations, r.n_rows, *[number(x, 1) for x in
            (r.ml_ms, r.total_ms, r.latency_p50_ms, r.latency_p95_ms)]] for r in latency.itertuples()])



def appendix(data, sensors):
    put('<a id="chi-tiet"></a>\n\n## 8. Bảng chi tiết')
    put("### 8.1. Dự báo sáu thông số")
    put("Điểm test của Ridge theo từng kỳ, cùng đơn vị với thông số. Trên 24 tổ hợp thông số và kỳ dự báo, "
        "Ridge đạt RMSE thấp nhất trong ba phương pháp. Số trạm là số có cửa sổ hợp lệ cho cả ba mô hình.")
    rows = []
    for target in LABELS:
        q = list(forecast_rows(sensors, target, "test"))
        rows.append([LABELS[target], count(q[0][1].loc["ridge", "n_stations"]),
                     *[number(f.loc["ridge", "rmse"]) for _, f in q]])
    table(["Thông số", "Trạm test", "RMSE 1 giờ", "3 giờ", "6 giờ", "24 giờ"], rows)
    put("Mở từng bảng để xem RMSE / MAE của cả ba phương pháp. DO đã trình bày ở phần 3. "
        "Cột giảm RMSE dùng cùng cách tính với phần 3. [Tải 144 dòng kết quả](tables/waterscope_du_bao_cam_bien.csv).")
    for target in LABELS:
        if target == DO:
            continue
        fold(LABELS[target] + " · Validation và test")
        for split, label in SETS.items():
            put(f"**{label}**")
            forecast_table(sensors, target, split)
        close()

    put("### 8.2. Điền khuyết theo thông số, kiểu mất và tỷ lệ")
    put("Mỗi mục có 44 dòng, gồm 4 mức thiếu và 11 phương pháp. MAE, RMSE theo đơn vị của thông số. "
        "Ký hiệu <100% chỉ tỷ lệ gần 100% nhưng còn ô chưa điền khi làm tròn đến hai chữ số. "
        "Cột lượt che và lượt chấm cộng gộp ba seed. In đậm RMSE thấp nhất tại cùng tỷ lệ, kể cả nội suy ngoại tuyến. "
        "[Tải bảng tổng hợp](tables/waterscope_dien_khuyet.csv) · [Tải điểm từng seed](tables/waterscope_dien_khuyet_theo_seed.csv).")
    for group, title in [("standard", "234 trạm cùng kỳ"), ("late", "USGS-06893100")]:
        for split, label in SETS.items():
            put(f"#### {title} · {label}")
            for target in [DO, "water_temp", "specific_conductance", "ph", "turbidity"]:
                for kind in TYPES:
                    q = pick(data, group, split, target, kind)
                    fold(f"{LABELS[target]} · {TYPES[kind]} · {label} · {title}")
                    rows = []
                    for rate in RATES:
                        sub = q[q.missing_rate == rate].sort_values("rmse")
                        for r in sub.itertuples():
                            rows.append([percent(rate, 0), NAMES[r.method], number(r.mae), best(r.rmse, sub.rmse.min()),
                                         number(r.r2), percent(r.coverage), count(r.n_scored), count(r.n_masked)])
                    table(["Tỷ lệ", "Phương pháp", "MAE", "RMSE", "R²", "Độ phủ", "Lượt chấm", "Lượt che"], rows, 2)
                    close()
    put("### 8.3. Đối chiếu với bộ 10 trạm ban đầu")
    put("Đây là các lượt đánh giá riêng của bộ 10 trạm. Cách lấy mẫu che trên cả bảng khác cách tạo seed theo từng trạm của bộ lớn. "
        "Điểm validation của ba mạng dùng một seed, còn bảng test cũ dùng ba seed. Hai bảng cùng đo RMSE của DO, đơn vị mg/L.")
    for file, title in [(DATA / "imputation-adversarial-valid.csv", "Validation · Seed 42"),
                        (Path("models/results_imputation.csv"), "Test · Seed 42, 43, 44")]:
        df = pd.read_csv(file)
        put("**" + title + "**")
        mat = df[df.variable == DO].pivot_table(index="method", columns=["missing_type", "missing_rate"],
                                                values="rmse", aggfunc="mean")
        cols = [(k, r) for k in TYPES for r in RATES]
        table(["Mô hình"] + [("Đoạn " if k == "block" else "Ngẫu nhiên ") + percent(r, 0) for k, r in cols],
              [[NAMES[m]] + [best(mat.loc[m, c], mat[c].min()) for c in cols] for m in mat.index])


def sources():
    put('<a id="nguon"></a>\n\n## 9. Nguồn số liệu và cách tạo lại')
    put("- [Điền khuyết trong Chương 5](ch5_dien_khuyet_tv3.md) và [báo cáo DO](validation_va_test_do.md). "
        "Nhóm cùng kỳ dùng lại điểm theo trạm của KNN, Iterative, Kalman và nội suy từ hai tệp "
        "`data/report/imputation-{valid,test}-stations.csv`. Đã chạy lại LOCF, đối chiếu số ô, tổng sai số và tổng giá trị đích theo từng trạm, seed và thông số trước khi ghép.\n"
        "- [Điểm pH, WQI và COD](three_targets/scores.csv), [độ phủ](three_targets/coverage.csv), "
        "[chọn cấu hình](three_targets/validation.csv) và [QC](three_targets/qc.csv). Đã đối chiếu ba chỉ số sai số với 904.455 dòng dự báo của [bản báo cáo](ch5_du_bao_ba_chi_so.md).\n"
        "- [Ridge sau điền khuyết](tables/ridge-imputation-impact-test.csv), [ba tình huống](tables/ridge-scenarios-test.csv), "
        "[độ trễ Ridge](tables/ridge-stream-latency.csv), [ETL](../../benchmarks/results/batch_large.csv) và [phát lại theo số trạm](../../benchmarks/results/stream_stations.csv).\n"
        "- [Huấn luyện ba mạng](../../batch/train_network.py), [chấm điền khuyết](../../benchmarks/bench_network_report.py), "
        "[chấm dự báo cảm biến](../../benchmarks/bench_sensor_report.py) và [tạo báo cáo](../../benchmarks/model_report.py).")
    put("Chạy tại thư mục gốc với môi trường Python của dự án. Hai lệnh đầu cần kho `data/lake_235`, bảng đặc trưng năm, "
        "ba tệp mô hình đã huấn luyện của dự án, danh sách `network-coverage.csv` và các CSV benchmark gốc trong `data/report`. "
        "Lệnh cuối cũng cần các tệp imputation-adversarial-234-valid.csv, imputation-late-valid.csv, "
        "imputation-adversarial-valid.csv trong data/report và predictions.parquet trong docs/report/three_targets "
        "để đối chiếu. Bản clone có sẵn báo cáo Markdown và các bảng CSV tổng hợp để đọc ngay.")
    put("```powershell\npython -m benchmarks.bench_network_report --workers 6\n"
        "python -m benchmarks.bench_sensor_report --workers 4\npython -m benchmarks.model_report\n```")
    put("Kết quả phản ánh các giai đoạn đã quan sát. Một phương pháp điền tốt trên các ô che mô phỏng có thể cho sai số khác khi "
        "cảm biến hỏng trong một đợt biến động lớn. Chưa có nhãn sự kiện để đánh giá độ chính xác của cảnh báo thiên tai.")


def main():
    lines.clear()
    scores = pd.read_csv(RUN / "scores.csv")
    sensors = pd.read_csv(RUN / "sensors.csv")
    targets = pd.read_csv(THREE / "scores.csv")
    validate(scores, sensors, targets)
    data = mean_scores(scores)
    intro(data, sensors, targets)
    imputation(data, scores)
    forecast(sensors)
    three_targets(targets)
    impact()
    late(data)
    infra()
    appendix(data, sensors)
    sources()
    body = "\n".join(lines)
    if body.count("<details>") != body.count("</details>") or "| nan |" in body.lower():
        raise ValueError("Malformed report")
    scores.to_csv(TABLES / "waterscope_dien_khuyet_theo_seed.csv", index=False)
    data.to_csv(TABLES / "waterscope_dien_khuyet.csv", index=False)
    sensors.to_csv(TABLES / "waterscope_du_bao_cam_bien.csv", index=False)
    OUT.write_text(body, encoding="utf-8")
    print(OUT, len(data), "imputation summaries,", len(sensors), "sensor results")


if __name__ == "__main__":
    main()
