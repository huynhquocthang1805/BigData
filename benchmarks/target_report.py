"""Render the measured benchmark as a Vietnamese A4 report."""
from pathlib import Path
import textwrap

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd

INK = "#123b43"
TEAL = "#007f73"
ORANGE = "#ce672c"
PURPLE = "#7556ae"
COLORS = {"actual": INK, "Random Forest": TEAL, "GRU": PURPLE, "Persistence": ORANGE}
UNITS = {"pH": "pH", "COD": "mg/L", "WQI": "điểm"}


def fmt(x, digits=3):
    return f"{x:.{digits}f}".replace(".", ",")


def page(number, title, deck):
    fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
    fig.text(.075, .948, "WATERSCOPE   /   KIỂM CHỨNG MÔ HÌNH", size=9, color=TEAL, weight="bold")
    fig.text(.075, .894, title, size=25, color=INK, weight="bold")
    fig.text(.075, .85, textwrap.fill(deck, 94), size=10, color=INK, linespacing=1.5, va="top")
    fig.text(.075, .046, "USGS 2023–2025    /    COD biển 2017–2022", size=8, color="#567177")
    fig.text(.925, .046, str(number), size=8, ha="right", color=TEAL)
    return fig


def note(fig, y, heading, body):
    fig.text(.075, y, heading, size=13, color=TEAL, weight="bold")
    fig.text(.075, y-.025, textwrap.fill(body, 91), size=10, va="top", color=INK, linespacing=1.55)


def result_table(fig, bottom, height, headers, rows):
    ax = fig.add_axes([.075, bottom, .85, height])
    ax.axis("off")
    table = ax.table(cellText=rows, colLabels=headers, cellLoc="center", bbox=[0, 0, 1, 1])
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    for (i, _), cell in table.get_celld().items():
        cell.set_edgecolor("white")
        cell.set_facecolor(INK if i == 0 else ("#eaf4f2" if i % 2 else "#f1f4f5"))
        if i == 0:
            cell.set_text_props(weight="bold", color="white")


def make_report(results, output):
    results, output = Path(results), Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    scores = pd.read_csv(results / "scores.csv")
    cov = pd.read_csv(results / "coverage.csv")
    pred = pd.read_parquet(results / "predictions.parquet")
    n_stations = len(pd.read_csv(results / "silver_stations.csv"))
    best = scores.loc[scores.groupby("target").rmse.idxmin()].set_index("target")
    base = scores[scores.model == "Persistence"].set_index("target")
    improvement = 100 * (1 - best.rmse / base.rmse)
    with PdfPages(output) as pdf:
        fig = page(1, "Sai số trên tập test", "Mỗi hàng được chấm trên cùng cặp trạm và thời điểm với hai mô hình còn lại của chỉ số đó. MAE và RMSE dùng đơn vị của chỉ số. R² không có đơn vị.")
        ax = fig.add_axes([.075, .44, .85, .33])
        ax.axis("off")
        data = [[r.target, r.horizon, r.model, f"{r.n:,}".replace(",", "."), fmt(r.mae, 4), fmt(r.rmse, 4), fmt(r.r2, 4)]
                for r in scores.itertuples()]
        table = ax.table(cellText=data, colLabels=["Chỉ số", "Kỳ dự báo", "Mô hình", "Mẫu", "MAE", "RMSE", "R²"],
                         colWidths=[.1,.13,.22,.15,.13,.13,.14], cellLoc="center", bbox=[0,0,1,1])
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        for (i, j), cell in table.get_celld().items():
            cell.set_edgecolor("white")
            if i == 0:
                cell.set_facecolor(INK)
                cell.set_text_props(color="white", weight="bold")
            else:
                cell.set_facecolor("#eaf4f2" if (i-1)//3 % 2 == 0 else "#f1f4f5")
                r = scores.iloc[i-1]
                if j == 5 and r.model == best.loc[r.target, "model"]:
                    cell.set_text_props(weight="bold", color=TEAL)
        note(fig, .38, "Mức giảm RMSE so với Persistence",
             " · ".join(f"{t}  {fmt(improvement[t], 1)}% ({best.loc[t, 'model']})" for t in ("pH", "WQI", "COD")) + ".")
        wqi_scores = scores[scores.target == "WQI"]
        min_mae = wqi_scores.loc[wqi_scores.mae.idxmin()]
        note(fig, .268, "Chọn mô hình WQI theo loại sai số",
             f"{best.loc['WQI','model']} đạt RMSE thấp nhất ({fmt(best.loc['WQI','rmse'])} điểm). "
             f"{min_mae.model} đạt MAE thấp nhất ({fmt(min_mae.mae)} điểm).")
        note(fig, .16, "Phạm vi kiểm chứng",
             f"Silver gồm {n_stations} trạm USGS. Từ tháng 7 đến tháng 12/2025, pH có {best.loc['pH','stations']} trạm đủ cửa sổ test, WQI có {best.loc['WQI','stations']} trạm. COD dùng nguồn quan trắc biển riêng, test năm 2022.")
        pdf.savefig(fig)
        plt.close(fig)

        fig = page(2, "Dự báo và thực đo", "Hai chuỗi USGS trình bày kết quả tại trạm có nhiều cửa sổ test nhất của từng chỉ số. Với COD, biểu đồ gộp các trạm để nhìn được phân bố sai số.")
        for t, bottom, length, freq in [("pH", .605, 168, "h"), ("WQI", .355, 60, "D")]:
            s = pred[pred.target == t]
            sid = s.station_id.value_counts().index[0]
            s = s[s.station_id == sid].set_index("ts").sort_index().asfreq(freq).iloc[:length]
            ax = fig.add_axes([.13,bottom,.78,.145])
            for model in ["actual", best.loc[t,"model"]]:
                ax.plot(s.index, s[model], lw=1.25, color=COLORS[model], label="Thực đo" if model=="actual" else model)
            ax.set_title(f"{t}   /   {sid}   /   {s.index[0]:%Y}", loc="left", color=INK, size=12, weight="bold")
            ax.legend(loc="upper right", ncol=2, fontsize=8, framealpha=.8)
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
            ax.set_ylabel(UNITS[t])
            ax.grid(alpha=.15)
        ax = fig.add_axes([.13,.105,.78,.15])
        cod = pred[pred.target=="COD"]
        model = best.loc["COD","model"]
        ax.scatter(cod.actual, cod[model], s=10, alpha=.4, color=COLORS[model])
        lim = cod[["actual",model]].max().max()*1.02
        ax.plot([0,lim],[0,lim], ls="--", color=INK, lw=1)
        ax.set(xlabel="COD thực đo (mg/L)", ylabel="COD dự báo (mg/L)", xlim=(0,lim), ylim=(0,lim))
        ax.set_title(f"COD   /   {model}   /   {len(cod)} cặp năm 2022", loc="left", color=INK, size=12, weight="bold")
        ax.grid(alpha=.15)
        pdf.savefig(fig)
        plt.close(fig)

        fig = page(3, "Sai số lớn và độ phủ", "Mẫu có sai số tuyệt đối lớn nhất cho biết mức độ bỏ sót biến động của mô hình. Số mẫu đủ lịch sử cho biết phạm vi mà bảng điểm đại diện.")
        model = best.loc["WQI","model"]
        w = pred[pred.target=="WQI"]
        event = w.loc[(w.actual-w[model]).abs().idxmax()]
        note(fig, .765, "Một ngày WQI biến động mạnh",
             f"Tại {event.station_id}, ngày {event.ts:%d/%m/%Y}, WQI thực đo là {fmt(event.actual,2)} điểm. "
             f"Ngày trước đó ở mức {fmt(event.Persistence,2)}. {model} dự báo {fmt(event[model],2)}, sai lệch {fmt(abs(event[model]-event.actual),2)} điểm. Lịch sử WQI trước kỳ phát chưa phản ánh hết biến động ngày hôm sau.")
        codtest = cov.query("target == 'COD' and split == 'test'").iloc[0]
        note(fig, .61, "COD có lịch lấy mẫu thưa",
             f"Tập test có {codtest.observed} giá trị trạm–tháng. Chỉ {codtest.used} cửa sổ tại {codtest.stations} trạm có đủ ba lần đo lịch sử và nhãn đúng kỳ. R² được tính gộp trên các trạm; mỗi trạm trong lần chạy này chỉ đóng góp một kỳ test.")
        train_sizes = cov[cov.split == "train"].set_index("target").used
        note(fig, .453, "Dữ liệu thực sự dùng để học",
             "Số cửa sổ train đã dùng lần lượt là " + " · ".join(f"{t} {train_sizes[t]:,}".replace(",", ".") for t in ("pH","WQI","COD")) + ". Với tập train lớn, lấy mẫu có đủ các trạm hợp lệ (seed 42). Validation và test dùng toàn bộ cửa sổ hợp lệ. WQI dùng ngưỡng nền của train.")
        settings = scores[scores.model != "Persistence"].pivot(index="target", columns="model", values="setting")
        note(fig, .30, "Cấu hình chọn trên validation",
             "Random Forest dùng 64 cây. GRU có 16 nút ẩn, một lớp, học phần thay đổi từ lần đo gần nhất. " +
             " · ".join(f"{t} ({settings.loc[t,'Random Forest']}, {settings.loc[t,'GRU']})" for t in ("pH","WQI","COD")) + ".")
        note(fig, .15, "Mốc thời gian",
             "USGS huấn luyện 2023–2024 và chọn tham số ở nửa đầu 2025. COD huấn luyện 2017–2020, chọn tham số năm 2021. Cả thời điểm phát và thời điểm đích đều nằm trong khoảng đánh giá tương ứng.")
        pdf.savefig(fig)
        plt.close(fig)

        fig = page(4, "Độ phủ từng tập", "Một quan trắc có thể làm nhãn khi có đủ lịch sử tại chính trạm đó và đúng khoảng dự báo. Số trạm trong bảng đếm những trạm có ít nhất một mẫu được dùng.")
        counts = [[r.target, r.split, f"{r.observed:,}", f"{r.eligible:,}", f"{r.used:,}", r.stations]
                  for r in cov.itertuples()]
        result_table(fig, .44, .34, ["Chỉ số", "Tập", "Có giá trị", "Đủ cửa sổ", "Đã dùng", "Trạm"], counts)
        inventory = pd.read_csv(results / "silver_stations.csv")
        note(fig, .38, "Mẫu số của thống kê USGS",
             f"{len(inventory)} trạm có tổng cộng {inventory.rows.sum():,} ô 15 phút. Có {(inventory.ph > 0).sum()} trạm ghi nhận pH ít nhất một lần trong ba năm. Mỗi trạm phải có đủ 24 mốc theo giờ để tạo cửa sổ pH.")
        note(fig, .235, "Điều kiện của WQI",
             "Một ngày cần ít nhất bốn biến đủ bốn lần đo mỗi biến để tính WQI. Dự báo ngày tiếp theo còn cần bảy ngày có WQI liên tục. Hai điều kiện này làm giảm số trạm đủ mẫu so với danh mục Silver.")
        note(fig, .12, "Cách đọc kết quả", "Độ phủ phản ánh cả lịch đo và yêu cầu về lịch sử. RMSE gộp cho trọng số lớn hơn cho các trạm có nhiều mẫu test.")
        pdf.savefig(fig)
        plt.close(fig)

        fig = page(5, "Sai số giữa các trạm", "Từng trạm được chấm riêng trên các cặp dự báo và quan trắc của trạm. Phân vị trong bảng cho mỗi trạm trọng số bằng nhau.")
        rows = []
        for target in ("pH", "WQI"):
            sub = pred[pred.target == target]
            for model in ("Persistence", "Random Forest", "GRU"):
                per_station = (sub[model] - sub.actual).pow(2).groupby(sub.station_id).mean().pow(.5)
                rows.append([target, model, str(len(per_station)), *[fmt(per_station.quantile(q), 4) for q in (.5, .9)]])
        result_table(fig, .52, .25, ["Chỉ số", "Mô hình", "Trạm test", "RMSE P50", "RMSE P90"], rows)
        note(fig, .44, "Trạm ở phân vị 90", "Khoảng 90% số trạm có RMSE tại trạm thấp hơn hoặc bằng P90. Đơn vị là pH hoặc điểm WQI. Khoảng cách P50–P90 cho thấy sai số thay đổi thế nào giữa các trạm.")
        note(fig, .285, "Phạm vi áp dụng", "Kết quả pH và WQI đánh giá hồi cứu trên Silver đã qua QC batch. Một số quy tắc phát hiện spike và flatline có thể dùng cả mốc sau quan trắc. Việc triển khai trực tuyến cần kiểm chứng lại với dữ liệu sẵn có tại thời điểm phát.")
        note(fig, .14, "COD", "Mỗi trạm COD chỉ có một mẫu test, nên RMSE tại trạm bằng sai số tuyệt đối của mẫu đó. Biểu đồ ở trang 2 và R² gộp mô tả sự khác nhau giữa các quan trắc biển năm 2022.")
        pdf.savefig(fig)
        plt.close(fig)
    return output


if __name__ == "__main__":
    make_report("docs/report/three_targets", "output/pdf/du_bao_chat_luong_nuoc.pdf")
