# Dự báo pH, WQI và COD trên tập test

Spark đọc trực tiếp Silver trên HDFS. Tập mã trạm khớp đủ 235 mã trong danh mục USGS. Mỗi trạm có 105.216 ô 15 phút từ đầu năm 2023 đến hết năm 2025. Giá trị còn thiếu sau QC được giữ nguyên khi tạo nhãn. Có 234 trạm ghi nhận pH ít nhất một lần. COD dùng nguồn quan trắc biển độc lập vì Silver USGS gồm nhiệt độ, độ dẫn điện, pH, DO, độ đục và lưu lượng. [Kiểm kê theo trạm](three_targets/silver_stations.csv) · [Thống kê QC và đơn vị](three_targets/qc.csv)

## Độ phủ

| Chỉ số | Tập test | Quan trắc có giá trị | Cửa sổ đủ lịch sử và nhãn | Trạm đóng góp |
|---|---|---:|---:|---:|
| pH trước 1 giờ | 07–12/2025 | 914.106 ô theo giờ | 866.220 (94,76%) | 226/235 trạm USGS |
| WQI ngày kế tiếp | 07–12/2025 | 38.639 trạm–ngày | 37.553 (97,19%) | 229/235 trạm USGS |
| COD trước 3 tháng | 2022 | 2.521 trạm–tháng | 682 (27,05%) | 682 trạm biển |

pH cần 24 giá trị theo giờ liên tiếp. Một ngày có WQI khi ít nhất bốn biến đều có đủ bốn lần đo. Dự báo WQI còn cần bảy ngày lịch sử liên tiếp. COD dùng ba lần quan trắc quá khứ tại cùng trạm và ghép nhãn đúng ba tháng sau kỳ phát. Tỷ lệ phần trăm trong bảng lấy số cửa sổ chia cho số quan trắc có giá trị của chính chỉ số đó. [Độ phủ từng tập](three_targets/coverage.csv) · [Tra từng trạm, kể cả trạm USGS có 0 mẫu](three_targets/coverage_stations.csv)

## Kết quả mô hình

| Chỉ số | Mô hình | MAE | RMSE | R² |
|---|---|---:|---:|---:|
| pH | Persistence | **0,03103** | 0,06599 | 0,98725 |
| pH | Random Forest | 0,03249 | **0,05609** | **0,99079** |
| pH | GRU | 0,03348 | 0,05614 | 0,99077 |
| WQI | Persistence | **2,0158** | 5,0722 | 0,6646 |
| WQI | Random Forest | 2,6102 | **4,6842** | **0,7139** |
| WQI | GRU | 2,6314 | 4,7236 | 0,7091 |
| COD (mg/L) | Persistence | 0,4157 | 0,5946 | 0,0382 |
| COD (mg/L) | Random Forest | 0,3802 | 0,5866 | 0,0638 |
| COD (mg/L) | GRU | **0,3389** | **0,4996** | **0,3209** |

Mỗi mô hình được chấm trên cùng các mốc test trong từng chỉ số. Với pH và WQI, hai mô hình học dùng chung 20.000 cửa sổ train, có đại diện của mọi trạm đủ điều kiện. COD dùng cả 2.166 cửa sổ train. Độ sâu cây và epoch GRU được chọn theo RMSE validation. [Điểm validation từng cấu hình](three_targets/validation.csv) · [Điểm test đầy đủ](three_targets/scores.csv)

## Diễn giải

- **pH.** RMSE của Random Forest và GRU chỉ chênh khoảng 0,00004 đơn vị pH. Giữ giá trị gần nhất cho MAE thấp hơn cả hai mô hình học. Vì vậy, bảng điểm đưa đến lựa chọn khác nhau tùy mức phạt dành cho sai số lớn.
- **WQI.** Ngày 19/12/2025 tại trạm USGS-14210000, WQI từ 100 giảm xuống 55,87. Random Forest dự báo 99,47. Đây là sai số tuyệt đối lớn nhất của Random Forest trong tập test. Kết quả minh họa giới hạn của việc dùng chuỗi WQI quá khứ để phát hiện một đợt suy giảm đột ngột.
- **COD.** GRU giảm RMSE khoảng 16% so với Persistence. Mỗi trạm chỉ có một nhãn test nên R² đánh giá trên 682 cặp gộp. Dữ liệu này chưa cho biết mô hình theo sát biến động nhiều kỳ tại cùng một trạm đến đâu.

Silver là dữ liệu QC batch, trong đó các luật spike và flatline có thể sử dụng mốc đo sau thời điểm quan trắc. Các kết quả trên đánh giá hồi cứu. PDF có đồ thị dự báo–thực đo, độ phủ train/validation/test và phân vị sai số giữa các trạm. [Báo cáo PDF](../../output/pdf/du_bao_chat_luong_nuoc.pdf)
