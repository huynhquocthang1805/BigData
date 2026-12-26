# WaterScope · Báo cáo thực nghiệm các mô hình

**235 trạm USGS · 11 phương pháp điền khuyết · 5 mô hình dự báo**

Dữ liệu nước mặt từ tháng 1/2023 đến hết tháng 12/2025. COD dùng bộ quan trắc biển riêng từ năm 2017 đến 2022.

## Kết quả chính

**Khi mất 20% số đo oxy hòa tan (DO) theo đoạn**, trung vị trượt có RMSE thấp nhất nhưng chỉ điền được 32,92% số ô đã che. LOCF đạt độ phủ **99,92%** với RMSE **0,7699 mg/L**. GAN, GAIN và PGAIN đều điền đủ 2.047.569 lượt che. Cả ba có RMSE cao hơn LOCF trong phép đo này.

| Bài toán trên tập test | Mô hình có RMSE thấp nhất | RMSE | MAE | Độ phủ hoặc số điểm |
| --- | --- | ---: | ---: | ---: |
| Điền DO, mất theo đoạn 10% | Trung vị trượt | 0,4966 | 0,2555 | 32,05% ô đã che |
| Điền DO, mất theo đoạn 20% | Trung vị trượt | 0,4798 | 0,2478 | 32,92% ô đã che |
| DO 20%, trực tuyến và độ phủ ≥ 99% | LOCF | 0,7699 | 0,3999 | 99,92% ô đã che |
| DO 20%, trong ba mạng đối kháng | GAN | 0,8965 | 0,5061 | 100,00% ô đã che |
| Dự báo DO sau 1 giờ | Ridge | 0,2438 | 0,1183 | 3.370.537 điểm |
| Dự báo DO sau 3 giờ | Ridge | 0,3950 | 0,2059 | 3.366.701 điểm |
| Dự báo DO sau 6 giờ | Ridge | 0,5106 | 0,2770 | 3.361.510 điểm |
| Dự báo DO sau 24 giờ | Ridge | 0,6166 | 0,3526 | 3.336.447 điểm |
| pH sau 1 giờ | Random Forest | 0,05609 | 0,03249 | 866.220 điểm |
| WQI ngày kế tiếp | Random Forest | 4,68422 | 2,61020 | 37.553 điểm |
| COD sau 3 tháng | GRU | 0,49960 | 0,33892 | 682 điểm |

DO và COD tính bằng mg/L. WQI tính bằng điểm. Sai số pH theo thang pH. So sánh trong từng bài toán và cùng kỳ dự báo. Phần điền DO dùng 234 trạm cùng kỳ. Trong đó, 229 trạm có điểm DO được chấm trên test. Các kết quả đứng đầu mô tả tập test. Việc lựa chọn cấu hình dùng tập validation.

**Tra nhanh** · [Điền khuyết](#dien-khuyet) · [Dự báo DO](#du-bao-do) · [pH, WQI, COD](#ba-chi-so) · [Tác động lên Ridge](#anh-huong) · [Trạm đo muộn](#tram-muon) · [Bảng chi tiết](#chi-tiet) · [Nguồn số liệu](#nguon)

## 1. Dữ liệu và cách chấm

Silver có **24.725.760 dòng** trên lưới 15 phút. Mỗi trạm có 105.216 mốc. Một dòng có thể chứa nhiều thông số hoặc thiếu toàn bộ số đo. Ba mạng đối kháng được huấn luyện riêng cho từng trạm, tổng cộng **705 mô hình**. Một mạng xử lý nhiều thông số, chỉ học kênh có ít nhất 32 số đo trong tập train.

| Thông số | Ô có giá trị sau QC | Tỷ lệ sử dụng | Trạm đủ dữ liệu train cho ba mạng |
| --- | ---: | ---: | ---: |
| Nhiệt độ (°C) | 21.024.492 | 85,03% | 235/235 |
| Độ dẫn điện (µS/cm ở 25 °C) | 20.376.299 | 82,41% | 235/235 |
| pH | 20.235.057 | 81,84% | 232/235 |
| DO (mg/L) | 20.357.161 | 82,33% | 234/235 |
| Độ đục (FNU) | 19.100.294 | 77,25% | 234/235 |

| Nhóm | Train | Validation | Test |
| --- | --- | --- | --- |
| 234 trạm cùng kỳ, điền khuyết | 2023–2024 | 01–06/2025 | 07–12/2025 |
| USGS-06893100, điền khuyết | 17–26/12/2025 | 27–28/12/2025 | 29–31/12/2025 |
| Dự báo cảm biến và WQI | 2023–2024 | 01–06/2025 | 07–12/2025 |
| COD biển | 2017–2020 | 2021 | 2022 |

**Cách đọc các bảng**

- MAE là sai số tuyệt đối trung bình. RMSE phạt sai số lớn mạnh hơn. Cả hai càng thấp càng tốt. R² càng gần 1 càng tốt. R² âm nghĩa là sai số bình phương lớn hơn khi dùng trung bình của mẫu chấm.
- Với mỗi thông số, che 5%, 10%, 20% hoặc 30% số đo có thật theo hai kiểu. Che ngẫu nhiên chọn từng ô. Che theo đoạn chọn các khối 4–96 mốc, có thể ngắn hơn khi hết đoạn quan trắc hoặc đủ số ô.
- Với từng seed 42, 43, 44, các phương pháp cùng nhận một bộ ô bị che theo trạm. Gộp sai số theo ô trước khi tính chỉ số cho từng seed, rồi lấy trung bình ba chỉ số. Độ phủ bằng tổng số ô điền được chia tổng số ô đã che qua ba lượt. Một ô có thể được che ở nhiều lượt.
- Bảng dự báo gộp theo số điểm chấm được. Không lấy trung bình RMSE giữa các trạm. Dấu — biểu thị không có số liệu để tính.

<a id="dien-khuyet"></a>

## 2. So sánh 11 phương pháp điền khuyết

### 2.1. Oxy hòa tan khi mất liên tục 10%

Đơn vị MAE và RMSE là mg/L. Bảng xếp theo RMSE validation. Cột trực tuyến cho biết phương pháp có thể tính tại thời điểm nhận số đo, chỉ dùng dữ liệu đã có đến mốc đó.

| Phương pháp | Trực tuyến | RMSE val | Phủ val | RMSE test | MAE test | R² test | Phủ test | Lượt chấm test |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Trung vị trượt | Có | **0,3534** | 32,17% | **0,4966** | 0,2555 | 0,9600 | 32,05% | 328.126 |
| Trung bình mũ | Có | 0,4233 | 32,17% | 0,5688 | 0,3097 | 0,9476 | 32,05% | 328.126 |
| LOCF | Có | 0,5666 | 99,92% | 0,7423 | 0,3844 | 0,9145 | 99,91% | 1.022.871 |
| Nội suy tuyến tính | Không | 0,5758 | 99,81% | 0,7741 | 0,3852 | 0,9070 | 99,84% | 1.022.146 |
| GAIN | Có | 0,6934 | 100,00% | 0,9063 | 0,5088 | 0,8727 | 100,00% | 1.023.786 |
| GAN | Có | 0,6970 | 100,00% | 0,9037 | 0,5084 | 0,8734 | 100,00% | 1.023.786 |
| PGAIN | Có | 0,7012 | 100,00% | 0,9119 | 0,5196 | 0,8711 | 100,00% | 1.023.786 |
| Kalman | Có | 0,7644 | 99,92% | 0,9843 | 0,5397 | 0,8498 | 99,91% | 1.022.871 |
| Iterative | Có | 1,2051 | 99,44% | 1,5945 | 0,8838 | 0,6052 | 99,63% | 1.019.961 |
| Theo năm | Có | 1,2453 | <100% | 1,3699 | 0,9134 | 0,7091 | <100% | 1.023.779 |
| KNN | Có | 1,3487 | 99,44% | 1,4488 | 0,9262 | 0,6744 | 99,63% | 1.019.961 |

Trên 1.023.786 lượt che ở test, LOCF điền được **1.022.871** lượt. Trong ba mạng, **GAN** có RMSE thấp nhất (0,9037 mg/L) và điền được 1.023.786 lượt. Vì các phương pháp có thể bỏ trống những đoạn khó, cần xem độ phủ trước khi kết luận từ RMSE.

**Khi cần phủ ít nhất 99%** trên validation và xử lý trực tuyến, LOCF có RMSE thấp nhất (0,5666 mg/L) trong nhóm đạt điều kiện. Mốc 99% dùng để minh họa cách cân nhắc độ phủ trong báo cáo này. Cấu hình vận hành hiện tại giữ LOCF.

### 2.2. DO thiếu theo đoạn 20% · Bảng đối chiếu với Chương 5

Cùng kịch bản với bảng chi tiết trong Chương 5, mở rộng lên 11 phương pháp trên 234 trạm cùng kỳ. Các cột sai số dùng đơn vị mg/L. Độ lệch chuẩn mẫu của RMSE đo biến động giữa ba lần che, không phản ánh biến động do huấn luyện lại mạng.

| Phương pháp | MAE | RMSE | Độ lệch chuẩn RMSE | R² | Độ phủ | Lượt chấm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Trung vị trượt | 0,2478 | **0,4798** | 0,0017 | 0,9619 | 32,92% | 674.015 |
| Trung bình mũ | 0,3077 | 0,5613 | 0,0050 | 0,9479 | 32,92% | 674.015 |
| Nội suy tuyến tính | 0,3788 | 0,7515 | 0,0224 | 0,9091 | 99,85% | 2.044.424 |
| LOCF | 0,3999 | 0,7699 | 0,0175 | 0,9047 | 99,92% | 2.045.973 |
| GAN | 0,5061 | 0,8965 | 0,0192 | 0,8708 | 100,00% | 2.047.569 |
| GAIN | 0,5062 | 0,8995 | 0,0191 | 0,8699 | 100,00% | 2.047.569 |
| PGAIN | 0,5155 | 0,9036 | 0,0164 | 0,8687 | 100,00% | 2.047.569 |
| Kalman | 0,5314 | 0,9644 | 0,0234 | 0,8505 | 99,92% | 2.045.973 |
| Theo năm | 0,9071 | 1,3557 | 0,0313 | 0,7045 | <100% | 2.047.524 |
| KNN | 1,0368 | 1,5931 | 0,0116 | 0,5904 | 98,62% | 2.019.396 |
| Iterative | 0,9817 | 1,7300 | 0,1028 | 0,5148 | 98,62% | 2.019.396 |

Trung vị trượt và trung bình mũ cùng dừng điền khi cửa sổ 12 mốc không còn số đo. Vì vậy, điểm của hai phương pháp này chủ yếu phản ánh phần đầu các đoạn thiếu. Khoảng cách RMSE giữa GAN và GAIN nhỏ hơn độ lệch chuẩn của từng mạng qua ba lần che. Bảng này chưa đủ để khẳng định một mạng luôn tốt hơn mạng còn lại.

### 2.3. Sai số DO khi thay đổi tỷ lệ mất dữ liệu

RMSE test theo mg/L. Mỗi cột in đậm giá trị thấp nhất. Xem độ phủ tương ứng ở phần bảng chi tiết.

| Mô hình | Đoạn 5% | Đoạn 10% | Đoạn 20% | Đoạn 30% | Ngẫu nhiên 5% | Ngẫu nhiên 10% | Ngẫu nhiên 20% | Ngẫu nhiên 30% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Trung vị trượt | **0,5010** | **0,4966** | **0,4798** | **0,4756** | 0,3912 | 0,3918 | 0,3936 | 0,3961 |
| Trung bình mũ | 0,5752 | 0,5688 | 0,5613 | 0,5589 | 0,3772 | 0,3869 | 0,4104 | 0,4367 |
| Nội suy tuyến tính | 0,7671 | 0,7741 | 0,7515 | 0,7411 | **0,1145** | **0,1160** | **0,1198** | **0,1237** |
| LOCF | 0,6864 | 0,7423 | 0,7699 | 0,8011 | 0,1633 | 0,1669 | 0,1782 | 0,1896 |
| GAN | 0,9007 | 0,9037 | 0,8965 | 0,8930 | 0,2792 | 0,2820 | 0,2901 | 0,2980 |
| GAIN | 0,9021 | 0,9063 | 0,8995 | 0,8961 | 0,2727 | 0,2768 | 0,2864 | 0,2959 |
| PGAIN | 0,9100 | 0,9119 | 0,9036 | 0,8997 | 0,2674 | 0,2707 | 0,2793 | 0,2883 |
| Kalman | 0,9689 | 0,9843 | 0,9644 | 0,9585 | 0,1659 | 0,1699 | 0,1819 | 0,1947 |
| Theo năm | 1,3746 | 1,3699 | 1,3557 | 1,3451 | 1,3204 | 1,3145 | 1,3172 | 1,3190 |
| KNN | 1,3639 | 1,4488 | 1,5931 | 1,6750 | 1,2230 | 1,2986 | 1,4481 | 1,5823 |
| Iterative | 1,5077 | 1,5945 | 1,7300 | 1,7997 | 1,6475 | 1,5693 | 1,6414 | 1,6793 |

### 2.4. Cả năm thông số trên tập test

Mỗi ô ghi phương pháp có RMSE thấp nhất và giá trị tương ứng theo đơn vị ở tiêu đề. Để tránh ưu tiên phương pháp bỏ qua nhiều đoạn khó, bảng này chỉ xét các phương pháp trực tuyến có độ phủ từ 99% ở kịch bản đang xem.

| Kiểu mất | Tỷ lệ | Nhiệt độ (°C) | Độ dẫn điện (µS/cm ở 25 °C) | pH | DO (mg/L) | Độ đục (FNU) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Theo đoạn | 5% | LOCF · 0,9584 | LOCF · 1.196,4724 | LOCF · 0,1277 | LOCF · 0,6864 | Kalman · 45,1907 |
| Theo đoạn | 10% | LOCF · 0,9815 | LOCF · 1.268,8358 | LOCF · 0,1369 | LOCF · 0,7423 | Kalman · 47,6994 |
| Theo đoạn | 20% | LOCF · 1,0121 | LOCF · 1.383,0394 | LOCF · 0,1416 | LOCF · 0,7699 | Kalman · 50,8563 |
| Theo đoạn | 30% | LOCF · 1,0135 | LOCF · 1.445,0137 | LOCF · 0,1457 | LOCF · 0,8011 | Kalman · 41,1532 |
| Ngẫu nhiên | 5% | LOCF · 0,1322 | Kalman · 372,9897 | Kalman · 0,0423 | LOCF · 0,1633 | Kalman · 10,8741 |
| Ngẫu nhiên | 10% | LOCF · 0,1307 | Kalman · 379,9034 | Kalman · 0,0435 | LOCF · 0,1669 | Kalman · 10,8357 |
| Ngẫu nhiên | 20% | LOCF · 0,1380 | Kalman · 417,6118 | LOCF · 0,0450 | LOCF · 0,1782 | Kalman · 11,5201 |
| Ngẫu nhiên | 30% | LOCF · 0,1507 | Kalman · 457,5697 | LOCF · 0,0470 | LOCF · 0,1896 | Kalman · 13,6161 |

### 2.5. Đối chiếu đúng phạm vi của báo cáo cũ

Báo cáo trước xét đủ danh mục 235 trạm cùng một lịch, gồm cả số đo tháng 12 của USGS-06893100 trong test. Bảng này giữ cách tính cũ cho 5 phương pháp để đối chiếu. Bảng 2.1–2.4 tách trạm đó vì ba mạng cần lịch huấn luyện riêng.

| DO theo đoạn | RMSE 5% | RMSE 10% | RMSE 20% | RMSE 30% | MAE 20% | R² 20% | Phủ 20% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Iterative | 1,5077 | 1,5945 | 1,7300 | 1,7997 | 0,9817 | 0,5148 | 98,58% |
| Kalman | 0,9689 | 0,9843 | 0,9644 | 0,9585 | 0,5314 | 0,8505 | 99,88% |
| KNN | 1,3639 | 1,4488 | 1,5931 | 1,6750 | 1,0368 | 0,5904 | 98,58% |
| Nội suy tuyến tính | 0,7670 | 0,7741 | 0,7515 | 0,7411 | 0,3789 | 0,9093 | 99,85% |
| LOCF | 0,6863 | 0,7423 | 0,7700 | 0,8014 | 0,4000 | 0,9049 | 99,92% |

### 2.6. Cấu hình

| Phương pháp | Thông tin dùng để điền |
| --- | --- |
| LOCF | Giữ số đo gần nhất tối đa 8 mốc, sau đó tìm cùng giờ hôm trước và dùng số đo quá khứ nếu còn thiếu. |
| Nội suy tuyến tính | Nội suy giữa hai biên quan sát. Cần biên ở tương lai nên chỉ dùng khi xử lý lại lịch sử. |
| Kalman | Ước lượng trạng thái AR(1) theo trạm và thông số. |
| KNN | 5 láng giềng trong tối đa 1.024 hàng tham chiếu của trạm. |
| Iterative | Ước lượng từng thông số từ các thông số khác bằng Bayesian Ridge, tối đa 10 vòng. |
| Trung bình mũ | Hệ số làm mượt theo 12 mốc. Cần ít nhất một số đo trong 12 mốc gần nhất. |
| Trung vị trượt | Trung vị của các số đo có trong cửa sổ 12 mốc. |
| Theo năm | Trung vị theo tháng của các năm trước, trọng số giảm theo hệ số 0,8. Dùng LOCF cho phần còn thiếu. |
| GAN | Bộ phân biệt đánh giá cả hàng dữ liệu. |
| GAIN | Bộ phân biệt đánh giá từng ô, nhận một phần thông tin về mặt nạ thiếu. |
| PGAIN | Biến thể dùng tương quan Pearson trên train để chọn tối đa hai thông số khác trong cùng trạm. |

Ba mạng dùng 300 bước huấn luyện, lớp ẩn rộng 32, tốc độ học 0,002 và seed huấn luyện 42. Ba seed đánh giá thay đổi vị trí che, giữ nguyên trọng số. Không dùng giá trị điền làm nhãn chuẩn.

<a id="du-bao-do"></a>

## 3. Dự báo DO trên lưới 15 phút

Mỗi ô mô hình ghi **RMSE / MAE** theo mg/L. Phần trăm giảm RMSE được tính từ điểm chưa làm tròn, so Ridge với phương pháp tốt hơn giữa Persistence và Seasonal Naive. Giá trị âm nghĩa là Ridge có RMSE cao hơn.

### Validation

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 0,2253 / 0,1135 | 0,5438 / 0,3261 | **0,1608** / 0,0859 | 233 | 3.282.620 | 28,64% |
| 3 giờ | 0,5270 / 0,2825 | 0,5447 / 0,3267 | **0,2880** / 0,1611 | 233 | 3.278.940 | 45,35% |
| 6 giờ | 0,8626 / 0,4786 | 0,5469 / 0,3274 | **0,4039** / 0,2317 | 233 | 3.274.047 | 26,14% |
| 24 giờ | 0,5445 / 0,3263 | 0,5445 / 0,3263 | **0,5311** / 0,3248 | 233 | 3.249.540 | 2,46% |

### Test

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 0,3170 / 0,1641 | 0,6491 / 0,3601 | **0,2438** / 0,1183 | 229 | 3.370.537 | 23,08% |
| 3 giờ | 0,6916 / 0,3918 | 0,6498 / 0,3607 | **0,3950** / 0,2059 | 229 | 3.366.701 | 39,21% |
| 6 giờ | 1,1001 / 0,6511 | 0,6514 / 0,3614 | **0,5106** / 0,2770 | 229 | 3.361.510 | 21,61% |
| 24 giờ | 0,6498 / 0,3608 | 0,6498 / 0,3608 | **0,6166** / 0,3526 | 229 | 3.336.447 | 5,11% |

**Ridge có RMSE thấp nhất ở cả bốn kỳ trên cả hai tập.** Hiệu quả rõ nhất khi dự báo trước 3 giờ. Ở kỳ 24 giờ, tham chiếu cùng giờ hôm trước của thời điểm đích trùng với thời điểm phát nên hai phương pháp cơ sở cho cùng kết quả. Ridge dùng hệ số phạt 1, đặc trưng hiện tại, trễ 1, 3, 24 giờ và giá trị tại mốc đích lùi 24 giờ. Mỗi trạm cần ít nhất 48 cửa sổ train.

Trên test, 5 trạm thiếu toàn bộ số đo DO. USGS-06893100 có DO trong test nhưng thiếu dữ liệu train theo lịch chuẩn. Vì vậy 229/235 trạm đóng góp vào bảng dự báo DO. Cách chia riêng theo ngày ở phần 6 chỉ áp dụng cho thí nghiệm điền khuyết.

### Ridge theo loại thủy vực trên test

| Thủy vực | Trạm chấm được | RMSE 1 giờ | 3 giờ | 6 giờ | 24 giờ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sông, suối | 195/201 | 0,2143 | 0,3588 | 0,4756 | 0,5907 |
| Sông chịu triều | 13/13 | 0,2641 | 0,3740 | 0,4316 | 0,3552 |
| Hồ và hồ chứa | 10/10 | 0,5541 | 0,8614 | 1,0679 | 1,2651 |
| Cửa sông | 9/9 | 0,2978 | 0,4375 | 0,5079 | 0,5055 |
| Kênh | 1/1 | 0,1502 | 0,2259 | 0,2930 | 0,4338 |
| Suối nguồn | 1/1 | 0,0163 | 0,0280 | 0,0419 | 0,0921 |

Hồ và hồ chứa có sai số cao nhất ở cả bốn kỳ. Kết quả cho kênh và suối nguồn chỉ đại diện cho một trạm mỗi nhóm.

### Ví dụ tại trạm USGS-01184000

API phát bốn dự báo lúc 23 giờ 45 UTC ngày 03/07/2025. Mỗi dự báo được ghép với số đo tại chính trạm này vào ngày 04/07/2025. [Bảng đối chiếu dự báo với quan trắc](tables/forecast-01184000-2025-07-04.csv).

| Kỳ | Giờ đích UTC | DO dự báo (mg/L) | DO đo (mg/L) | Sai số tuyệt đối (mg/L) |
| --- | --- | ---: | ---: | ---: |
| 1 giờ | 00:45 | 8,5032 | 8,5 | 0,0032 |
| 3 giờ | 02:45 | 8,3769 | 8,1 | 0,2769 |
| 6 giờ | 05:45 | 8,0772 | 7,7 | 0,3772 |
| 24 giờ | 23:45 | 8,6480 | 8,8 | 0,1520 |

<a id="ba-chi-so"></a>

## 4. Dự báo pH, WQI và COD theo giao thức của Chương 5

Thí nghiệm pH này lấy mẫu theo giờ, còn bảng cảm biến ở phụ lục dùng lưới 15 phút. Số trạm chấm được lần lượt là 226 và 225. Các con số có cùng mốc dự báo 1 giờ nhưng khác tập điểm và đặc trưng đầu vào. WQI cần lịch sử bảy ngày. COD dùng ba quan trắc quá khứ tại mỗi trạm biển và một nhãn đúng ba tháng sau.

| Chỉ số | Tập | Quan trắc | Cửa sổ hợp lệ | Đưa vào mô hình | Số trạm |
| --- | --- | ---: | ---: | ---: | ---: |
| pH | Train | 3.626.078 | 3.400.323 | 20.000 | 230 |
| pH | Validation | 888.756 | 834.472 | 834.472 | 231 |
| pH | Test | 914.106 | 866.220 | 866.220 | 226 |
| WQI | Train | 155.511 | 149.956 | 20.000 | 233 |
| WQI | Validation | 37.727 | 36.465 | 36.465 | 232 |
| WQI | Test | 38.639 | 37.553 | 37.553 | 229 |
| COD | Train | 12.993 | 2.166 | 2.166 | 1.087 |
| COD | Validation | 3.759 | 1.578 | 1.578 | 1.086 |
| COD | Test | 2.521 | 682 | 682 | 682 |

### Chọn siêu tham số trên validation

| Chỉ số | Mô hình | Phạm vi thử | Chọn | RMSE validation |
| --- | --- | --- | --- | ---: |
| pH | Random Forest | Độ sâu 5, 10 | depth=10 | 0,04880 |
| pH | GRU | Epoch 1–12 | epoch=12 | 0,04914 |
| WQI | Random Forest | Độ sâu 5, 10 | depth=5 | 3,92534 |
| WQI | GRU | Epoch 1–12 | epoch=10 | 3,96597 |
| COD | Random Forest | Độ sâu 5, 10 | depth=5 | 0,80349 |
| COD | GRU | Epoch 1–12 | epoch=9 | 0,79402 |

### Kết quả test trên cùng các điểm trong từng chỉ số

| Chỉ số | Kỳ | Mô hình | Trạm | Điểm | MAE | RMSE | R² |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| pH | 1 giờ | Persistence | 226 | 866.220 | **0,03103** | 0,06599 | 0,98725 |
| pH | 1 giờ | Random Forest | 226 | 866.220 | 0,03249 | **0,05609** | **0,99079** |
| pH | 1 giờ | GRU | 226 | 866.220 | 0,03348 | 0,05614 | 0,99077 |
| WQI | 1 ngày | Persistence | 229 | 37.553 | **2,01584** | 5,07225 | 0,66457 |
| WQI | 1 ngày | Random Forest | 229 | 37.553 | 2,61020 | **4,68422** | **0,71393** |
| WQI | 1 ngày | GRU | 229 | 37.553 | 2,63144 | 4,72364 | 0,70909 |
| COD | 3 tháng | Persistence | 682 | 682 | 0,41572 | 0,59457 | 0,03821 |
| COD | 3 tháng | Random Forest | 682 | 682 | 0,38017 | 0,58662 | 0,06376 |
| COD | 3 tháng | GRU | 682 | 682 | **0,33892** | **0,49960** | **0,32093** |

Random Forest có RMSE thấp nhất cho pH và WQI, còn Persistence có MAE thấp nhất ở cả hai chỉ số. Với COD, GRU giảm RMSE 15,97% so với Persistence. Mỗi trạm biển chỉ có một nhãn test, nên R² đo sự khác biệt giữa các trạm trong mẫu gộp. Cần thêm kỳ quan trắc để kiểm tra khả năng theo dõi biến động theo thời gian tại từng trạm.

<details>
<summary>Xem RMSE validation của toàn bộ 42 cấu hình</summary>

| Mô hình | Tham số | Giá trị | pH | WQI | COD |
| --- | --- | ---: | ---: | ---: | ---: |
| GRU | epoch | 1 | 0,05435 | 4,00720 | 0,87926 |
| GRU | epoch | 2 | 0,05344 | 3,97970 | 0,86997 |
| GRU | epoch | 3 | 0,05142 | 3,97126 | 0,85970 |
| GRU | epoch | 4 | 0,05014 | 3,97398 | 0,84648 |
| GRU | epoch | 5 | 0,05014 | 3,97317 | 0,82981 |
| GRU | epoch | 6 | 0,05182 | 3,97285 | 0,81388 |
| GRU | epoch | 7 | 0,05129 | 3,96659 | 0,79998 |
| GRU | epoch | 8 | 0,04978 | 3,96602 | 0,79730 |
| GRU | epoch | 9 | 0,04964 | 3,98573 | 0,79402 |
| GRU | epoch | 10 | 0,04938 | 3,96597 | 0,79502 |
| GRU | epoch | 11 | 0,04927 | 3,97588 | 0,79760 |
| GRU | epoch | 12 | 0,04914 | 3,97501 | 0,79970 |
| Random Forest | depth | 5 | 0,05528 | 3,92534 | 0,80349 |
| Random Forest | depth | 10 | 0,04880 | 3,93934 | 0,81595 |

</details>

<a id="anh-huong"></a>

## 5. Điền khuyết ảnh hưởng thế nào đến dự báo DO

### 5.1. Mất liên tục 10% · Ridge dùng LOCF hoặc Kalman

Chấm trên cùng thời điểm của 229 trạm, trung bình qua ba seed. ΔRMSE bằng RMSE sau Kalman trừ RMSE sau LOCF. Số dương cho biết LOCF có sai số thấp hơn. Đơn vị mg/L.

| Kỳ | RMSE LOCF | RMSE Kalman | ΔRMSE | MAE LOCF | MAE Kalman |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 0,333279 | 0,387722 | 0,054443 | 0,149137 | 0,165025 |
| 3 giờ | 0,458745 | 0,497720 | 0,038975 | 0,235776 | 0,253512 |
| 6 giờ | 0,560119 | 0,597888 | 0,037769 | 0,303619 | 0,323582 |
| 24 giờ | 0,655649 | 0,682597 | 0,026948 | 0,372357 | 0,386978 |

### 5.2. Mất liên tục 20% · Ridge trong ba tình huống

Ở thí nghiệm này Ridge phát dự báo vào đầu mỗi giờ. Mốc đích phải có DO thật và nằm ngoài mặt nạ. Bảng ghi trung bình ba seed. Số điểm được làm tròn đến đơn vị. RMSE trên phần giao chỉ dùng các mốc cả ba tình huống đều dự báo được.

| Kỳ | Đầu vào | Điểm chấm | Độ phủ | MAE | RMSE | RMSE phần giao |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | Lịch sử gốc | 716.057 | 98,05% | 0,1136 | 0,2323 | 0,2305 |
| 1 giờ | Che thêm, giữ trống | 547.574 | 74,98% | 0,1138 | 0,2305 | 0,2305 |
| 1 giờ | Che thêm, điền LOCF | 726.648 | 99,50% | 0,1289 | 0,2738 | 0,2305 |
| 3 giờ | Lịch sử gốc | 715.010 | 97,94% | 0,1984 | 0,3785 | 0,3749 |
| 3 giờ | Che thêm, giữ trống | 532.174 | 72,90% | 0,1983 | 0,3749 | 0,3749 |
| 3 giờ | Che thêm, điền LOCF | 726.355 | 99,50% | 0,2275 | 0,4398 | 0,3749 |
| 6 giờ | Lịch sử gốc | 714.066 | 97,87% | 0,2676 | 0,4909 | 0,4859 |
| 6 giờ | Che thêm, giữ trống | 515.944 | 70,71% | 0,2670 | 0,4859 | 0,4859 |
| 6 giờ | Che thêm, điền LOCF | 725.920 | 99,49% | 0,3019 | 0,5566 | 0,4859 |
| 24 giờ | Lịch sử gốc | 710.803 | 97,74% | 0,3427 | 0,5998 | 0,5956 |
| 24 giờ | Che thêm, giữ trống | 504.725 | 69,40% | 0,3410 | 0,5956 | 0,5956 |
| 24 giờ | Che thêm, điền LOCF | 723.195 | 99,44% | 0,3703 | 0,6529 | 0,5956 |

Ở kỳ 1 giờ, điền LOCF nâng tỷ lệ phát được dự báo từ **74,98% lên 99,50%**. Các điểm khó được khôi phục làm thay đổi tập chấm. Vì vậy RMSE trên tất cả dự báo có thể tăng cùng với độ phủ. Thí nghiệm này chỉ kiểm tra Ridge trên ba loại đầu vào nêu trong bảng. Chưa có phép đo tác động của GAN, GAIN hoặc PGAIN lên Ridge.

<a id="tram-muon"></a>

## 6. Trạm USGS-06893100 bắt đầu đo muộn

Trạm chỉ có 15 ngày quan trắc chất lượng nước ở cuối năm 2025. Sau 10 ngày train và 2 ngày validation, test chỉ còn 3 ngày. Kết quả dưới đây minh họa DO khi mất liên tục 10%. Mẫu nhỏ nên không gộp vào kết quả 234 trạm cùng kỳ.

| Tập | Phương pháp | Lượt che | Lượt chấm | Độ phủ | MAE | RMSE | R² |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Validation | Nội suy tuyến tính | 57 | 57 | 100,00% | 0,0408 | 0,0476 | 0,9906 |
| Validation | Theo năm | 57 | 57 | 100,00% | 0,2368 | 0,3123 | 0,7448 |
| Validation | LOCF | 57 | 57 | 100,00% | 0,2368 | 0,3123 | 0,7448 |
| Validation | Kalman | 57 | 57 | 100,00% | 0,2440 | 0,3215 | 0,7320 |
| Validation | GAN | 57 | 57 | 100,00% | 0,3075 | 0,3372 | 0,6942 |
| Validation | GAIN | 57 | 57 | 100,00% | 0,3998 | 0,4350 | 0,3843 |
| Validation | Trung vị trượt | 57 | 57 | 100,00% | 0,3930 | 0,4596 | 0,4066 |
| Validation | Trung bình mũ | 57 | 57 | 100,00% | 0,4627 | 0,5422 | 0,1500 |
| Validation | PGAIN | 57 | 57 | 100,00% | 0,5397 | 0,5832 | -0,1404 |
| Validation | Iterative | 57 | 57 | 100,00% | 0,5580 | 0,6667 | -0,4725 |
| Validation | KNN | 57 | 57 | 100,00% | 0,8229 | 0,9467 | -1,5631 |
| Test | Nội suy tuyến tính | 87 | 87 | 100,00% | 0,0966 | 0,1121 | 0,9689 |
| Test | Trung vị trượt | 87 | 57 | 65,52% | 0,3940 | 0,4574 | -0,6603 |
| Test | Trung bình mũ | 87 | 57 | 65,52% | 0,4805 | 0,5588 | -1,0333 |
| Test | GAN | 87 | 87 | 100,00% | 0,4762 | 0,5927 | 0,6708 |
| Test | GAIN | 87 | 87 | 100,00% | 0,5556 | 0,6585 | 0,6041 |
| Test | Theo năm | 87 | 87 | 100,00% | 0,5529 | 0,6796 | -0,1448 |
| Test | LOCF | 87 | 87 | 100,00% | 0,5529 | 0,6796 | -0,1448 |
| Test | PGAIN | 87 | 87 | 100,00% | 0,5557 | 0,6886 | 0,5799 |
| Test | Kalman | 87 | 87 | 100,00% | 0,5634 | 0,6948 | -0,0654 |
| Test | Iterative | 87 | 87 | 100,00% | 0,8404 | 1,0617 | 0,1748 |
| Test | KNN | 87 | 87 | 100,00% | 1,2801 | 1,4423 | -1,2418 |

## 7. Thời gian xử lý đã đo

Các phép đo dưới đây trích từ thử nghiệm hạ tầng của Chương 5. Thời gian ETL, độ trễ của luồng và thời gian dự báo đo những công đoạn khác nhau. Các số này không đại diện cho thời gian tải trang hay độ trễ riêng của ba mạng đối kháng.

| Công cụ | Chế độ | Lưu trữ | Core | ETL 235 trạm (s) | Giá trị/s |
| --- | --- | --- | ---: | ---: | ---: |
| pandas | single-process | local | 1 | Dừng sau 88 giây | — |
| spark | local | local | 4 | 380,57 | 340.710 |
| spark | cluster | hdfs | 4 | 541,74 | 239.348 |

Spark xử lý 129.664.155 giá trị đầu vào. Lượt pandas trên 235 trạm dừng khi giới hạn bộ nhớ là 12 GB. Hai lượt Spark đều dùng 4 core. Dòng cluster ghi chế độ chạy Spark, chưa xác nhận số máy vật lý.

| Trạm phát lại | Bản ghi | Bản ghi/s | p50 (s) | p95 (s) | Số batch |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 | 45.000 | 938 | 5,520 | 7,878 | 6 |
| 50 | 45.000 | 918 | 6,341 | 8,510 | 6 |
| 100 | 45.000 | 898 | 7,873 | 11,916 | 5 |

Luồng phát lại với tốc độ đặt 1.000 bản ghi/s trong 45 giây, bật xử lý mô hình. p95 là ngưỡng mà 95% bản ghi có độ trễ thấp hơn hoặc bằng. Số trạm trong bảng biểu thị nguồn phát, không phải số người dùng đồng thời.

| Batch Ridge | Trạm | Dòng | Xử lý ML (ms) | Toàn batch (ms) | p50 (ms) | p95 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2 | 374 | 3.237,2 | 5.680,9 | 4.895,2 | 5.231,2 |
| 3 | 2 | 192 | 539,2 | 1.566,2 | 1.835,6 | 2.007,6 |

<a id="chi-tiet"></a>

## 8. Bảng chi tiết

### 8.1. Dự báo sáu thông số

Điểm test của Ridge theo từng kỳ, cùng đơn vị với thông số. Trên 24 tổ hợp thông số và kỳ dự báo, Ridge đạt RMSE thấp nhất trong ba phương pháp. Số trạm là số có cửa sổ hợp lệ cho cả ba mô hình.

| Thông số | Trạm test | RMSE 1 giờ | 3 giờ | 6 giờ | 24 giờ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nhiệt độ (°C) | 230 | 0,1510 | 0,3288 | 0,5242 | 0,9208 |
| Độ dẫn điện (µS/cm ở 25 °C) | 230 | 515,9972 | 872,9760 | 1.137,8388 | 828,1030 |
| pH | 225 | 0,0541 | 0,0793 | 0,0983 | 0,1165 |
| DO (mg/L) | 229 | 0,2438 | 0,3950 | 0,5106 | 0,6166 |
| Độ đục (FNU) | 228 | 20,2490 | 35,7830 | 48,2404 | 71,3111 |
| Lưu lượng (ft³/s) | 172 | 1.634,4187 | 2.229,9728 | 2.448,4159 | 3.106,9518 |

Mở từng bảng để xem RMSE / MAE của cả ba phương pháp. DO đã trình bày ở phần 3. Cột giảm RMSE dùng cùng cách tính với phần 3. [Tải 144 dòng kết quả](tables/waterscope_du_bao_cam_bien.csv).

<details>
<summary>Nhiệt độ (°C) · Validation và test</summary>

**Validation**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 0,2676 / 0,1625 | 1,0721 / 0,7348 | **0,1572** / 0,0948 | 233 | 3.383.789 | 41,25% |
| 3 giờ | 0,7001 / 0,4412 | 1,0725 / 0,7353 | **0,3623** / 0,2279 | 233 | 3.380.640 | 48,25% |
| 6 giờ | 1,1987 / 0,7704 | 1,0732 / 0,7358 | **0,6039** / 0,3835 | 233 | 3.376.460 | 43,73% |
| 24 giờ | 1,0711 / 0,7344 | 1,0711 / 0,7344 | **1,0455** / 0,7070 | 233 | 3.354.735 | 2,38% |

**Test**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 0,2637 / 0,1633 | 0,9417 / 0,6214 | **0,1510** / 0,0934 | 230 | 3.512.342 | 42,74% |
| 3 giờ | 0,6823 / 0,4426 | 0,9421 / 0,6219 | **0,3288** / 0,2125 | 230 | 3.509.010 | 51,81% |
| 6 giờ | 1,1592 / 0,7687 | 0,9428 / 0,6225 | **0,5242** / 0,3432 | 230 | 3.504.532 | 44,40% |
| 24 giờ | 0,9444 / 0,6234 | 0,9444 / 0,6234 | **0,9208** / 0,6037 | 230 | 3.482.980 | 2,50% |

</details>

<details>
<summary>Độ dẫn điện (µS/cm ở 25 °C) · Validation và test</summary>

**Validation**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 917,1755 / 153,2257 | 1.153,9878 / 216,8775 | **568,5299** / 97,3130 | 233 | 3.255.436 | 38,01% |
| 3 giờ | 2.018,1468 / 360,7756 | 1.252,8042 / 230,2283 | **910,3213** / 162,1657 | 233 | 3.250.642 | 27,34% |
| 6 giờ | 2.658,8925 / 496,1329 | 1.366,7241 / 238,6596 | **1.124,8257** / 202,8607 | 233 | 3.244.470 | 17,70% |
| 24 giờ | 1.159,0214 / 217,7181 | 1.159,0214 / 217,7181 | **906,4809** / 170,8737 | 233 | 3.217.414 | 21,79% |

**Test**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 892,9069 / 155,2757 | 1.082,0368 / 202,9415 | **515,9972** / 90,6742 | 230 | 3.396.545 | 42,21% |
| 3 giờ | 2.053,8076 / 378,2117 | 1.176,9604 / 215,6064 | **872,9760** / 155,3465 | 230 | 3.391.856 | 25,83% |
| 6 giờ | 2.774,6273 / 528,9834 | 1.269,1231 / 223,0100 | **1.137,8388** / 205,0111 | 230 | 3.386.012 | 10,34% |
| 24 giờ | 1.088,3156 / 203,6012 | 1.088,3156 / 203,6012 | **828,1030** / 157,1617 | 230 | 3.360.330 | 23,91% |

</details>

<details>
<summary>pH · Validation và test</summary>

**Validation**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 0,0554 / 0,0238 | 0,1169 / 0,0615 | **0,0476** / 0,0266 | 230 | 3.261.658 | 14,00% |
| 3 giờ | 0,1045 / 0,0535 | 0,1171 / 0,0616 | **0,0703** / 0,0425 | 230 | 3.258.068 | 32,78% |
| 6 giờ | 0,1604 / 0,0875 | 0,1174 / 0,0618 | **0,0896** / 0,0542 | 230 | 3.253.416 | 23,73% |
| 24 giờ | 0,1173 / 0,0618 | 0,1173 / 0,0618 | **0,1101** / 0,0653 | 230 | 3.230.235 | 6,11% |

**Test**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 0,0657 / 0,0305 | 0,1235 / 0,0641 | **0,0541** / 0,0311 | 225 | 3.364.929 | 17,71% |
| 3 giờ | 0,1310 / 0,0701 | 0,1235 / 0,0642 | **0,0793** / 0,0483 | 225 | 3.361.400 | 35,78% |
| 6 giờ | 0,2073 / 0,1155 | 0,1237 / 0,0643 | **0,0983** / 0,0596 | 225 | 3.356.700 | 20,56% |
| 24 giờ | 0,1233 / 0,0641 | 0,1233 / 0,0641 | **0,1165** / 0,0689 | 225 | 3.334.932 | 5,53% |

</details>

<details>
<summary>Độ đục (FNU) · Validation và test</summary>

**Validation**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 22,2543 / 3,2004 | 63,3961 / 12,5071 | **19,5993** / 3,1568 | 228 | 3.036.335 | 11,93% |
| 3 giờ | 36,9178 / 5,7041 | 63,4957 / 12,5357 | **33,3049** / 5,7021 | 228 | 3.030.243 | 9,79% |
| 6 giờ | 49,3134 / 8,0103 | 63,5908 / 12,5642 | **43,0438** / 8,0190 | 228 | 3.022.156 | 12,71% |
| 24 giờ | 64,2684 / 12,7022 | 64,2684 / 12,7022 | **52,9261** / 12,9156 | 228 | 2.985.373 | 17,65% |

**Test**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 22,9186 / 2,7926 | 83,9179 / 9,9083 | **20,2490** / 2,8362 | 228 | 3.090.113 | 11,65% |
| 3 giờ | 38,9700 / 4,8873 | 82,7393 / 9,8534 | **35,7830** / 5,2152 | 228 | 3.084.155 | 8,18% |
| 6 giờ | 52,5496 / 6,6199 | 82,1953 / 9,8362 | **48,2404** / 7,3419 | 228 | 3.076.654 | 8,20% |
| 24 giờ | 85,1545 / 9,9685 | 85,1545 / 9,9685 | **71,3111** / 11,8794 | 228 | 3.042.974 | 16,26% |

</details>

<details>
<summary>Lưu lượng (ft³/s) · Validation và test</summary>

**Validation**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 3.032,0274 / 514,7064 | 6.380,7686 / 1.372,7474 | **1.620,4737** / 287,5447 | 173 | 2.692.094 | 46,55% |
| 3 giờ | 6.815,0142 / 1.164,8764 | 6.396,3498 / 1.376,0741 | **2.140,8947** / 423,9232 | 173 | 2.687.772 | 66,53% |
| 6 giờ | 9.610,1689 / 1.715,4896 | 6.426,8425 / 1.380,7637 | **2.400,1452** / 518,8309 | 173 | 2.682.214 | 62,65% |
| 24 giờ | 6.413,5975 / 1.383,8052 | 6.413,5975 / 1.383,8052 | **4.401,3279** / 942,5779 | 173 | 2.663.561 | 31,38% |

**Test**

| Kỳ | Persistence | Seasonal Naive | Ridge | Trạm | Điểm chấm | Giảm RMSE của Ridge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 giờ | 3.162,1689 / 532,1118 | 3.880,2400 / 847,9282 | **1.634,4187** / 281,4295 | 172 | 2.761.394 | 48,31% |
| 3 giờ | 7.082,8481 / 1.220,1345 | 3.905,4441 / 850,7726 | **2.229,9728** / 417,3157 | 172 | 2.757.229 | 42,90% |
| 6 giờ | 9.888,3065 / 1.782,1650 | 3.950,2263 / 854,5722 | **2.448,4159** / 493,2792 | 172 | 2.752.069 | 38,02% |
| 24 giờ | 3.886,6833 / 850,7898 | 3.886,6833 / 850,7898 | **3.106,9518** / 700,1513 | 172 | 2.733.749 | 20,06% |

</details>

### 8.2. Điền khuyết theo thông số, kiểu mất và tỷ lệ

Mỗi mục có 44 dòng, gồm 4 mức thiếu và 11 phương pháp. MAE, RMSE theo đơn vị của thông số. Ký hiệu <100% chỉ tỷ lệ gần 100% nhưng còn ô chưa điền khi làm tròn đến hai chữ số. Cột lượt che và lượt chấm cộng gộp ba seed. In đậm RMSE thấp nhất tại cùng tỷ lệ, kể cả nội suy ngoại tuyến. [Tải bảng tổng hợp](tables/waterscope_dien_khuyet.csv) · [Tải điểm từng seed](tables/waterscope_dien_khuyet_theo_seed.csv).

#### 234 trạm cùng kỳ · Validation

<details>
<summary>DO (mg/L) · Theo đoạn · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Trung vị trượt | 0,1820 | **0,3648** | 0,9787 | 32,25% | 160.736 | 498.441 |
| 5% | Trung bình mũ | 0,2249 | 0,4244 | 0,9711 | 32,25% | 160.736 | 498.441 |
| 5% | LOCF | 0,2925 | 0,5514 | 0,9523 | 99,95% | 498.199 | 498.441 |
| 5% | Nội suy tuyến tính | 0,2738 | 0,5918 | 0,9450 | 99,85% | 497.674 | 498.441 |
| 5% | GAIN | 0,3843 | 0,7036 | 0,9224 | 100,00% | 498.441 | 498.441 |
| 5% | GAN | 0,3939 | 0,7064 | 0,9217 | 100,00% | 498.441 | 498.441 |
| 5% | PGAIN | 0,3933 | 0,7102 | 0,9209 | 100,00% | 498.441 | 498.441 |
| 5% | Kalman | 0,4002 | 0,7557 | 0,9104 | 99,95% | 498.199 | 498.441 |
| 5% | Iterative | 0,7151 | 1,1259 | 0,8012 | 99,73% | 497.071 | 498.441 |
| 5% | KNN | 0,7917 | 1,2390 | 0,7592 | 99,73% | 497.071 | 498.441 |
| 5% | Theo năm | 0,8554 | 1,2514 | 0,7542 | <100% | 498.440 | 498.441 |
| 10% | Trung vị trượt | 0,1758 | **0,3534** | 0,9796 | 32,17% | 320.664 | 996.873 |
| 10% | Trung bình mũ | 0,2223 | 0,4233 | 0,9707 | 32,17% | 320.664 | 996.873 |
| 10% | LOCF | 0,3047 | 0,5666 | 0,9487 | 99,92% | 996.042 | 996.873 |
| 10% | Nội suy tuyến tính | 0,2736 | 0,5758 | 0,9471 | 99,81% | 995.016 | 996.873 |
| 10% | GAIN | 0,3853 | 0,6934 | 0,9232 | 100,00% | 996.873 | 996.873 |
| 10% | GAN | 0,3951 | 0,6970 | 0,9224 | 100,00% | 996.873 | 996.873 |
| 10% | PGAIN | 0,3951 | 0,7012 | 0,9215 | 100,00% | 996.873 | 996.873 |
| 10% | Kalman | 0,4039 | 0,7644 | 0,9067 | 99,92% | 996.042 | 996.873 |
| 10% | Iterative | 0,7751 | 1,2051 | 0,7684 | 99,44% | 991.329 | 996.873 |
| 10% | Theo năm | 0,8518 | 1,2453 | 0,7522 | <100% | 996.848 | 996.873 |
| 10% | KNN | 0,8637 | 1,3487 | 0,7099 | 99,44% | 991.329 | 996.873 |
| 20% | Trung vị trượt | 0,1743 | **0,3529** | 0,9797 | 33,15% | 660.936 | 1.993.752 |
| 20% | Trung bình mũ | 0,2215 | 0,4217 | 0,9710 | 33,15% | 660.936 | 1.993.752 |
| 20% | Nội suy tuyến tính | 0,2729 | 0,5872 | 0,9445 | 99,86% | 1.990.900 | 1.993.752 |
| 20% | LOCF | 0,3166 | 0,6039 | 0,9414 | 99,95% | 1.992.663 | 1.993.752 |
| 20% | GAIN | 0,3910 | 0,7144 | 0,9179 | 100,00% | 1.993.752 | 1.993.752 |
| 20% | GAN | 0,3994 | 0,7155 | 0,9177 | 100,00% | 1.993.752 | 1.993.752 |
| 20% | PGAIN | 0,3982 | 0,7175 | 0,9172 | 100,00% | 1.993.752 | 1.993.752 |
| 20% | Kalman | 0,4055 | 0,7746 | 0,9035 | 99,95% | 1.992.663 | 1.993.752 |
| 20% | Theo năm | 0,8536 | 1,2476 | 0,7499 | <100% | 1.993.655 | 1.993.752 |
| 20% | Iterative | 0,8689 | 1,3410 | 0,7113 | 98,47% | 1.963.245 | 1.993.752 |
| 20% | KNN | 0,9692 | 1,5058 | 0,6360 | 98,47% | 1.963.245 | 1.993.752 |
| 30% | Trung vị trượt | 0,1713 | **0,3510** | 0,9798 | 33,90% | 1.013.820 | 2.990.619 |
| 30% | Trung bình mũ | 0,2210 | 0,4251 | 0,9704 | 33,90% | 1.013.820 | 2.990.619 |
| 30% | Nội suy tuyến tính | 0,2712 | 0,5931 | 0,9436 | 99,88% | 2.987.150 | 2.990.619 |
| 30% | LOCF | 0,3275 | 0,6382 | 0,9347 | 99,94% | 2.988.876 | 2.990.619 |
| 30% | GAIN | 0,3917 | 0,7259 | 0,9155 | 100,00% | 2.990.619 | 2.990.619 |
| 30% | GAN | 0,3996 | 0,7270 | 0,9153 | 100,00% | 2.990.619 | 2.990.619 |
| 30% | PGAIN | 0,3996 | 0,7308 | 0,9144 | 100,00% | 2.990.619 | 2.990.619 |
| 30% | Kalman | 0,4052 | 0,7882 | 0,9004 | 99,94% | 2.988.876 | 2.990.619 |
| 30% | Theo năm | 0,8533 | 1,2563 | 0,7470 | <100% | 2.990.568 | 2.990.619 |
| 30% | Iterative | 0,9580 | 1,4515 | 0,6625 | 96,75% | 2.893.301 | 2.990.619 |
| 30% | KNN | 1,0733 | 1,6487 | 0,5645 | 96,75% | 2.893.301 | 2.990.619 |

</details>

<details>
<summary>DO (mg/L) · Ngẫu nhiên · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0311 | **0,0696** | 0,9992 | 99,98% | 498.366 | 498.441 |
| 5% | LOCF | 0,0443 | 0,1045 | 0,9983 | 99,99% | 498.409 | 498.441 |
| 5% | Kalman | 0,0490 | 0,1120 | 0,9980 | 99,99% | 498.409 | 498.441 |
| 5% | PGAIN | 0,1515 | 0,2523 | 0,9898 | 100,00% | 498.441 | 498.441 |
| 5% | GAIN | 0,1606 | 0,2585 | 0,9893 | 100,00% | 498.441 | 498.441 |
| 5% | GAN | 0,1771 | 0,2771 | 0,9877 | 100,00% | 498.441 | 498.441 |
| 5% | Trung bình mũ | 0,1565 | 0,2851 | 0,9870 | 99,98% | 498.351 | 498.441 |
| 5% | Trung vị trượt | 0,1499 | 0,2922 | 0,9863 | 99,98% | 498.351 | 498.441 |
| 5% | Iterative | 0,6632 | 1,0336 | 0,8292 | 99,86% | 497.756 | 498.441 |
| 5% | KNN | 0,7606 | 1,1669 | 0,7823 | 99,86% | 497.756 | 498.441 |
| 5% | Theo năm | 0,8540 | 1,2500 | 0,7499 | 100,00% | 498.441 | 498.441 |
| 10% | Nội suy tuyến tính | 0,0315 | **0,0705** | 0,9992 | 99,99% | 996.725 | 996.873 |
| 10% | LOCF | 0,0458 | 0,1080 | 0,9981 | 99,99% | 996.802 | 996.873 |
| 10% | Kalman | 0,0506 | 0,1157 | 0,9979 | 99,99% | 996.802 | 996.873 |
| 10% | PGAIN | 0,1538 | 0,2562 | 0,9895 | 100,00% | 996.873 | 996.873 |
| 10% | GAIN | 0,1618 | 0,2611 | 0,9891 | 100,00% | 996.873 | 996.873 |
| 10% | GAN | 0,1782 | 0,2792 | 0,9876 | 100,00% | 996.873 | 996.873 |
| 10% | Trung vị trượt | 0,1503 | 0,2946 | 0,9862 | 99,97% | 996.619 | 996.873 |
| 10% | Trung bình mũ | 0,1617 | 0,2953 | 0,9861 | 99,97% | 996.619 | 996.873 |
| 10% | Iterative | 0,7097 | 1,1061 | 0,8051 | 99,84% | 995.264 | 996.873 |
| 10% | Theo năm | 0,8564 | 1,2555 | 0,7487 | 100,00% | 996.873 | 996.873 |
| 10% | KNN | 0,8136 | 1,2612 | 0,7467 | 99,84% | 995.264 | 996.873 |
| 20% | Nội suy tuyến tính | 0,0326 | **0,0720** | 0,9992 | 99,98% | 1.993.367 | 1.993.752 |
| 20% | LOCF | 0,0494 | 0,1159 | 0,9979 | 99,99% | 1.993.586 | 1.993.752 |
| 20% | Kalman | 0,0544 | 0,1229 | 0,9976 | 99,99% | 1.993.586 | 1.993.752 |
| 20% | PGAIN | 0,1580 | 0,2641 | 0,9889 | 100,00% | 1.993.752 | 1.993.752 |
| 20% | GAIN | 0,1639 | 0,2652 | 0,9888 | 100,00% | 1.993.752 | 1.993.752 |
| 20% | GAN | 0,1797 | 0,2823 | 0,9873 | 100,00% | 1.993.752 | 1.993.752 |
| 20% | Trung vị trượt | 0,1503 | 0,2944 | 0,9862 | 99,94% | 1.992.622 | 1.993.752 |
| 20% | Trung bình mũ | 0,1720 | 0,3122 | 0,9844 | 99,94% | 1.992.622 | 1.993.752 |
| 20% | Iterative | 0,8027 | 1,2434 | 0,7534 | 99,61% | 1.986.020 | 1.993.752 |
| 20% | Theo năm | 0,8551 | 1,2536 | 0,7491 | <100% | 1.993.749 | 1.993.752 |
| 20% | KNN | 0,9176 | 1,4244 | 0,6765 | 99,61% | 1.986.020 | 1.993.752 |
| 30% | Nội suy tuyến tính | 0,0341 | **0,0752** | 0,9991 | 99,98% | 2.990.043 | 2.990.619 |
| 30% | LOCF | 0,0542 | 0,1265 | 0,9974 | 99,99% | 2.990.310 | 2.990.619 |
| 30% | Kalman | 0,0593 | 0,1347 | 0,9971 | 99,99% | 2.990.310 | 2.990.619 |
| 30% | GAIN | 0,1665 | 0,2710 | 0,9883 | 100,00% | 2.990.619 | 2.990.619 |
| 30% | PGAIN | 0,1628 | 0,2735 | 0,9881 | 100,00% | 2.990.619 | 2.990.619 |
| 30% | GAN | 0,1816 | 0,2862 | 0,9869 | 100,00% | 2.990.619 | 2.990.619 |
| 30% | Trung vị trượt | 0,1506 | 0,2958 | 0,9860 | 99,89% | 2.987.309 | 2.990.619 |
| 30% | Trung bình mũ | 0,1839 | 0,3337 | 0,9822 | 99,89% | 2.987.309 | 2.990.619 |
| 30% | Theo năm | 0,8559 | 1,2558 | 0,7484 | <100% | 2.990.607 | 2.990.619 |
| 30% | Iterative | 0,8962 | 1,3660 | 0,7027 | 98,79% | 2.954.444 | 2.990.619 |
| 30% | KNN | 1,0212 | 1,5705 | 0,6070 | 98,79% | 2.954.444 | 2.990.619 |

</details>

<details>
<summary>Nhiệt độ (°C) · Theo đoạn · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Trung vị trượt | 0,2892 | **0,4918** | 0,9964 | 30,23% | 155.019 | 512.871 |
| 5% | Trung bình mũ | 0,3653 | 0,6032 | 0,9946 | 30,23% | 155.019 | 512.871 |
| 5% | Nội suy tuyến tính | 0,4353 | 0,8317 | 0,9899 | 99,83% | 511.985 | 512.871 |
| 5% | LOCF | 0,6368 | 1,0325 | 0,9844 | 99,94% | 512.584 | 512.871 |
| 5% | GAN | 0,6885 | 1,0712 | 0,9832 | 100,00% | 512.871 | 512.871 |
| 5% | GAIN | 0,6982 | 1,0809 | 0,9829 | 100,00% | 512.871 | 512.871 |
| 5% | Kalman | 0,6745 | 1,1583 | 0,9804 | 99,94% | 512.584 | 512.871 |
| 5% | PGAIN | 0,7354 | 1,1853 | 0,9795 | 100,00% | 512.871 | 512.871 |
| 5% | Theo năm | 2,0359 | 2,6197 | 0,8997 | 100,00% | 512.871 | 512.871 |
| 5% | Iterative | 2,6817 | 3,9420 | 0,7736 | 98,35% | 504.418 | 512.871 |
| 5% | KNN | 3,2591 | 5,0459 | 0,6294 | 98,35% | 504.418 | 512.871 |
| 10% | Trung vị trượt | 0,2793 | **0,4776** | 0,9966 | 30,42% | 312.003 | 1.025.634 |
| 10% | Trung bình mũ | 0,3567 | 0,5902 | 0,9947 | 30,42% | 312.003 | 1.025.634 |
| 10% | Nội suy tuyến tính | 0,4300 | 0,8101 | 0,9903 | 99,82% | 1.023.825 | 1.025.634 |
| 10% | LOCF | 0,6380 | 1,0399 | 0,9840 | 99,93% | 1.024.958 | 1.025.634 |
| 10% | GAN | 0,6877 | 1,0673 | 0,9832 | 100,00% | 1.025.634 | 1.025.634 |
| 10% | GAIN | 0,7008 | 1,0817 | 0,9827 | 100,00% | 1.025.634 | 1.025.634 |
| 10% | Kalman | 0,6687 | 1,1456 | 0,9806 | 99,93% | 1.024.958 | 1.025.634 |
| 10% | PGAIN | 0,7351 | 1,1826 | 0,9794 | 100,00% | 1.025.634 | 1.025.634 |
| 10% | Theo năm | 2,0401 | 2,6153 | 0,8991 | <100% | 1.025.622 | 1.025.634 |
| 10% | Iterative | 2,8831 | 4,2248 | 0,7373 | 98,04% | 1.005.508 | 1.025.634 |
| 10% | KNN | 3,4594 | 5,3358 | 0,5814 | 98,04% | 1.005.508 | 1.025.634 |
| 20% | Trung vị trượt | 0,2710 | **0,4655** | 0,9967 | 31,68% | 649.837 | 2.051.298 |
| 20% | Trung bình mũ | 0,3519 | 0,5839 | 0,9948 | 31,68% | 649.837 | 2.051.298 |
| 20% | Nội suy tuyến tính | 0,4207 | 0,7991 | 0,9905 | 99,84% | 2.048.039 | 2.051.298 |
| 20% | LOCF | 0,6398 | 1,0534 | 0,9834 | 99,93% | 2.049.932 | 2.051.298 |
| 20% | GAN | 0,6824 | 1,0619 | 0,9832 | 100,00% | 2.051.298 | 2.051.298 |
| 20% | GAIN | 0,6998 | 1,0847 | 0,9825 | 100,00% | 2.051.298 | 2.051.298 |
| 20% | Kalman | 0,6588 | 1,1313 | 0,9809 | 99,93% | 2.049.932 | 2.051.298 |
| 20% | PGAIN | 0,7314 | 1,1792 | 0,9793 | 100,00% | 2.051.298 | 2.051.298 |
| 20% | Theo năm | 2,0493 | 2,6211 | 0,8976 | <100% | 2.051.277 | 2.051.298 |
| 20% | Iterative | 3,2013 | 4,6596 | 0,6773 | 96,99% | 1.989.622 | 2.051.298 |
| 20% | KNN | 3,7908 | 5,7497 | 0,5088 | 96,99% | 1.989.622 | 2.051.298 |
| 30% | Trung vị trượt | 0,2635 | **0,4535** | 0,9969 | 32,76% | 1.008.129 | 3.076.944 |
| 30% | Trung bình mũ | 0,3477 | 0,5751 | 0,9949 | 32,76% | 1.008.129 | 3.076.944 |
| 30% | Nội suy tuyến tính | 0,4128 | 0,7889 | 0,9906 | 99,86% | 3.072.719 | 3.076.944 |
| 30% | GAN | 0,6772 | 1,0524 | 0,9833 | 100,00% | 3.076.944 | 3.076.944 |
| 30% | LOCF | 0,6392 | 1,0607 | 0,9830 | 99,94% | 3.075.005 | 3.076.944 |
| 30% | GAIN | 0,6975 | 1,0812 | 0,9823 | 100,00% | 3.076.944 | 3.076.944 |
| 30% | Kalman | 0,6512 | 1,1238 | 0,9809 | 99,94% | 3.075.005 | 3.076.944 |
| 30% | PGAIN | 0,7299 | 1,1846 | 0,9788 | 100,00% | 3.076.944 | 3.076.944 |
| 30% | Theo năm | 2,0476 | 2,6176 | 0,8964 | <100% | 3.076.908 | 3.076.944 |
| 30% | Iterative | 3,4769 | 4,9862 | 0,6242 | 95,24% | 2.930.433 | 3.076.944 |
| 30% | KNN | 4,0857 | 6,1008 | 0,4375 | 95,24% | 2.930.433 | 3.076.944 |

</details>

<details>
<summary>Nhiệt độ (°C) · Ngẫu nhiên · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0291 | **0,0680** | 0,9999 | 99,99% | 512.811 | 512.871 |
| 5% | LOCF | 0,0520 | 0,1122 | 0,9998 | <100% | 512.848 | 512.871 |
| 5% | Kalman | 0,0581 | 0,1404 | 0,9997 | <100% | 512.848 | 512.871 |
| 5% | Trung vị trượt | 0,2293 | 0,3749 | 0,9978 | 99,99% | 512.801 | 512.871 |
| 5% | Trung bình mũ | 0,2404 | 0,3790 | 0,9977 | 99,99% | 512.801 | 512.871 |
| 5% | GAIN | 0,3581 | 0,5095 | 0,9959 | 100,00% | 512.871 | 512.871 |
| 5% | GAN | 0,3599 | 0,5115 | 0,9959 | 100,00% | 512.871 | 512.871 |
| 5% | PGAIN | 0,3471 | 0,5936 | 0,9945 | 100,00% | 512.871 | 512.871 |
| 5% | Theo năm | 2,0296 | 2,5942 | 0,8945 | 100,00% | 512.871 | 512.871 |
| 5% | Iterative | 2,3916 | 3,5048 | 0,8081 | 98,74% | 506.429 | 512.871 |
| 5% | KNN | 3,0184 | 4,6606 | 0,6606 | 98,74% | 506.429 | 512.871 |
| 10% | Nội suy tuyến tính | 0,0296 | **0,0693** | 0,9999 | 99,99% | 1.025.497 | 1.025.634 |
| 10% | LOCF | 0,0544 | 0,1163 | 0,9998 | 99,99% | 1.025.567 | 1.025.634 |
| 10% | Kalman | 0,0607 | 0,1467 | 0,9997 | 99,99% | 1.025.567 | 1.025.634 |
| 10% | Trung vị trượt | 0,2292 | 0,3753 | 0,9978 | 99,97% | 1.025.362 | 1.025.634 |
| 10% | Trung bình mũ | 0,2483 | 0,3914 | 0,9976 | 99,97% | 1.025.362 | 1.025.634 |
| 10% | GAN | 0,3622 | 0,5164 | 0,9958 | 100,00% | 1.025.634 | 1.025.634 |
| 10% | GAIN | 0,3622 | 0,5181 | 0,9958 | 100,00% | 1.025.634 | 1.025.634 |
| 10% | PGAIN | 0,3540 | 0,6090 | 0,9942 | 100,00% | 1.025.634 | 1.025.634 |
| 10% | Theo năm | 2,0281 | 2,5926 | 0,8947 | 100,00% | 1.025.634 | 1.025.634 |
| 10% | Iterative | 2,5516 | 3,7551 | 0,7799 | 98,67% | 1.012.032 | 1.025.634 |
| 10% | KNN | 3,1997 | 4,9288 | 0,6209 | 98,67% | 1.012.032 | 1.025.634 |
| 20% | Nội suy tuyến tính | 0,0308 | **0,0712** | 0,9999 | 99,98% | 2.050.949 | 2.051.298 |
| 20% | LOCF | 0,0601 | 0,1269 | 0,9997 | 99,99% | 2.051.130 | 2.051.298 |
| 20% | Kalman | 0,0663 | 0,1559 | 0,9996 | 99,99% | 2.051.130 | 2.051.298 |
| 20% | Trung vị trượt | 0,2294 | 0,3768 | 0,9978 | 99,95% | 2.050.183 | 2.051.298 |
| 20% | Trung bình mũ | 0,2659 | 0,4189 | 0,9973 | 99,95% | 2.050.183 | 2.051.298 |
| 20% | GAN | 0,3655 | 0,5234 | 0,9957 | 100,00% | 2.051.298 | 2.051.298 |
| 20% | GAIN | 0,3701 | 0,5365 | 0,9955 | 100,00% | 2.051.298 | 2.051.298 |
| 20% | PGAIN | 0,3660 | 0,6378 | 0,9936 | 100,00% | 2.051.298 | 2.051.298 |
| 20% | Theo năm | 2,0275 | 2,5912 | 0,8948 | <100% | 2.051.297 | 2.051.298 |
| 20% | Iterative | 2,8644 | 4,1931 | 0,7255 | 98,36% | 2.017.691 | 2.051.298 |
| 20% | KNN | 3,5471 | 5,3968 | 0,5453 | 98,36% | 2.017.691 | 2.051.298 |
| 30% | Nội suy tuyến tính | 0,0322 | **0,0732** | 0,9999 | 99,98% | 3.076.345 | 3.076.944 |
| 30% | LOCF | 0,0677 | 0,1431 | 0,9997 | 99,99% | 3.076.621 | 3.076.944 |
| 30% | Kalman | 0,0739 | 0,1707 | 0,9995 | 99,99% | 3.076.621 | 3.076.944 |
| 30% | Trung vị trượt | 0,2295 | 0,3783 | 0,9978 | 99,89% | 3.073.678 | 3.076.944 |
| 30% | Trung bình mũ | 0,2854 | 0,4496 | 0,9968 | 99,89% | 3.073.678 | 3.076.944 |
| 30% | GAN | 0,3685 | 0,5306 | 0,9956 | 100,00% | 3.076.944 | 3.076.944 |
| 30% | GAIN | 0,3773 | 0,5568 | 0,9951 | 100,00% | 3.076.944 | 3.076.944 |
| 30% | PGAIN | 0,3783 | 0,6668 | 0,9930 | 100,00% | 3.076.944 | 3.076.944 |
| 30% | Theo năm | 2,0279 | 2,5914 | 0,8948 | <100% | 3.076.941 | 3.076.944 |
| 30% | Iterative | 3,1805 | 4,5938 | 0,6705 | 97,46% | 2.998.838 | 3.076.944 |
| 30% | KNN | 3,8712 | 5,7941 | 0,4758 | 97,46% | 2.998.838 | 3.076.944 |

</details>

<details>
<summary>Độ dẫn điện (µS/cm ở 25 °C) · Theo đoạn · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | LOCF | 206,3658 | **1.194,2062** | 0,9617 | 99,96% | 495.726 | 495.903 |
| 5% | Iterative | 367,0380 | 1.516,1666 | 0,9382 | 99,71% | 494.478 | 495.903 |
| 5% | KNN | 390,3948 | 1.749,1821 | 0,9178 | 99,71% | 494.478 | 495.903 |
| 5% | Trung vị trượt | 301,3172 | 1.751,1967 | 0,9196 | 33,41% | 165.681 | 495.903 |
| 5% | Nội suy tuyến tính | 283,7917 | 1.762,7930 | 0,9165 | 99,91% | 495.446 | 495.903 |
| 5% | Trung bình mũ | 325,7105 | 1.791,3346 | 0,9159 | 33,41% | 165.681 | 495.903 |
| 5% | Kalman | 325,5454 | 1.855,7990 | 0,9073 | 99,96% | 495.726 | 495.903 |
| 5% | GAIN | 327,6408 | 1.862,8110 | 0,9066 | 100,00% | 495.903 | 495.903 |
| 5% | PGAIN | 333,0024 | 1.886,2019 | 0,9042 | 100,00% | 495.903 | 495.903 |
| 5% | GAN | 332,3822 | 1.912,7479 | 0,9015 | 100,00% | 495.903 | 495.903 |
| 5% | Theo năm | 493,7053 | 2.233,9466 | 0,8658 | <100% | 495.899 | 495.903 |
| 10% | LOCF | 206,8448 | **1.203,5440** | 0,9609 | 99,96% | 991.369 | 991.752 |
| 10% | Iterative | 374,8113 | 1.552,9989 | 0,9350 | 99,42% | 986.037 | 991.752 |
| 10% | Nội suy tuyến tính | 270,5868 | 1.670,6473 | 0,9249 | 99,87% | 990.488 | 991.752 |
| 10% | Trung vị trượt | 294,6835 | 1.717,9467 | 0,9255 | 33,33% | 330.543 | 991.752 |
| 10% | Trung bình mũ | 316,4076 | 1.736,7762 | 0,9238 | 33,33% | 330.543 | 991.752 |
| 10% | Kalman | 321,9426 | 1.822,2737 | 0,9106 | 99,96% | 991.369 | 991.752 |
| 10% | GAIN | 326,8145 | 1.846,4342 | 0,9082 | 100,00% | 991.752 | 991.752 |
| 10% | KNN | 408,1467 | 1.847,2708 | 0,9080 | 99,42% | 986.037 | 991.752 |
| 10% | PGAIN | 332,7975 | 1.877,6146 | 0,9051 | 100,00% | 991.752 | 991.752 |
| 10% | GAN | 329,5181 | 1.881,1951 | 0,9047 | 100,00% | 991.752 | 991.752 |
| 10% | Theo năm | 493,7895 | 2.242,3095 | 0,8646 | <100% | 991.713 | 991.752 |
| 20% | LOCF | 219,2083 | **1.310,7756** | 0,9538 | 99,94% | 1.982.376 | 1.983.519 |
| 20% | Iterative | 399,1024 | 1.656,0007 | 0,9266 | 98,45% | 1.952.790 | 1.983.519 |
| 20% | Nội suy tuyến tính | 274,9035 | 1.710,6820 | 0,9214 | 99,88% | 1.981.233 | 1.983.519 |
| 20% | Trung vị trượt | 295,3442 | 1.712,9945 | 0,9252 | 34,17% | 677.700 | 1.983.519 |
| 20% | Trung bình mũ | 322,2153 | 1.765,8323 | 0,9205 | 34,17% | 677.700 | 1.983.519 |
| 20% | Kalman | 320,5378 | 1.814,8585 | 0,9115 | 99,94% | 1.982.376 | 1.983.519 |
| 20% | GAIN | 327,1461 | 1.831,3795 | 0,9099 | 100,00% | 1.983.519 | 1.983.519 |
| 20% | PGAIN | 332,4497 | 1.855,5381 | 0,9075 | 100,00% | 1.983.519 | 1.983.519 |
| 20% | GAN | 329,8333 | 1.867,0992 | 0,9063 | 100,00% | 1.983.519 | 1.983.519 |
| 20% | KNN | 439,0275 | 1.981,1588 | 0,8950 | 98,45% | 1.952.790 | 1.983.519 |
| 20% | Theo năm | 496,9230 | 2.263,2153 | 0,8624 | <100% | 1.983.510 | 1.983.519 |
| 30% | LOCF | 230,9379 | **1.391,1440** | 0,9478 | 99,95% | 2.973.887 | 2.975.295 |
| 30% | Nội suy tuyến tính | 270,4951 | 1.690,1242 | 0,9230 | 99,88% | 2.971.864 | 2.975.295 |
| 30% | Trung vị trượt | 289,6302 | 1.693,9336 | 0,9259 | 34,86% | 1.037.079 | 2.975.295 |
| 30% | Iterative | 414,5189 | 1.731,3160 | 0,9193 | 96,68% | 2.876.437 | 2.975.295 |
| 30% | Trung bình mũ | 322,6899 | 1.757,7448 | 0,9202 | 34,86% | 1.037.079 | 2.975.295 |
| 30% | Kalman | 319,1247 | 1.808,3361 | 0,9118 | 99,95% | 2.973.887 | 2.975.295 |
| 30% | GAIN | 325,9915 | 1.830,8005 | 0,9096 | 100,00% | 2.975.295 | 2.975.295 |
| 30% | PGAIN | 330,1374 | 1.846,2802 | 0,9081 | 100,00% | 2.975.295 | 2.975.295 |
| 30% | GAN | 328,7243 | 1.867,2345 | 0,9060 | 100,00% | 2.975.295 | 2.975.295 |
| 30% | KNN | 463,1025 | 2.094,6139 | 0,8819 | 96,68% | 2.876.437 | 2.975.295 |
| 30% | Theo năm | 492,1041 | 2.245,3822 | 0,8641 | <100% | 2.975.225 | 2.975.295 |

</details>

<details>
<summary>Độ dẫn điện (µS/cm ở 25 °C) · Ngẫu nhiên · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 37,8981 | **272,3728** | 0,9980 | 99,99% | 495.829 | 495.903 |
| 5% | Kalman | 65,1499 | 414,8547 | 0,9954 | 99,99% | 495.866 | 495.903 |
| 5% | LOCF | 62,3035 | 425,1438 | 0,9951 | 99,99% | 495.866 | 495.903 |
| 5% | GAIN | 90,5020 | 473,0671 | 0,9940 | 100,00% | 495.903 | 495.903 |
| 5% | GAN | 91,5735 | 492,5277 | 0,9935 | 100,00% | 495.903 | 495.903 |
| 5% | PGAIN | 97,6544 | 501,1333 | 0,9933 | 100,00% | 495.903 | 495.903 |
| 5% | Trung bình mũ | 190,7530 | 1.036,1360 | 0,9712 | 99,97% | 495.759 | 495.903 |
| 5% | Trung vị trượt | 198,3187 | 1.168,2878 | 0,9633 | 99,97% | 495.759 | 495.903 |
| 5% | Iterative | 367,4661 | 1.502,9166 | 0,9393 | 99,92% | 495.482 | 495.903 |
| 5% | KNN | 395,9082 | 1.772,7961 | 0,9156 | 99,92% | 495.482 | 495.903 |
| 5% | Theo năm | 498,1848 | 2.244,2110 | 0,8647 | 100,00% | 495.903 | 495.903 |
| 10% | Nội suy tuyến tính | 38,8969 | **280,9770** | 0,9979 | 99,98% | 991.596 | 991.752 |
| 10% | Kalman | 68,0063 | 429,6232 | 0,9950 | 99,99% | 991.671 | 991.752 |
| 10% | LOCF | 65,0837 | 441,6249 | 0,9948 | 99,99% | 991.671 | 991.752 |
| 10% | GAIN | 93,6651 | 488,5524 | 0,9936 | 100,00% | 991.752 | 991.752 |
| 10% | GAN | 94,4420 | 504,6898 | 0,9931 | 100,00% | 991.752 | 991.752 |
| 10% | PGAIN | 100,3094 | 513,2478 | 0,9929 | 100,00% | 991.752 | 991.752 |
| 10% | Trung bình mũ | 194,4527 | 1.051,1907 | 0,9703 | 99,96% | 991.359 | 991.752 |
| 10% | Trung vị trượt | 197,6914 | 1.160,6419 | 0,9638 | 99,96% | 991.359 | 991.752 |
| 10% | Iterative | 376,0370 | 1.544,4729 | 0,9358 | 99,86% | 990.400 | 991.752 |
| 10% | KNN | 408,8626 | 1.837,9364 | 0,9091 | 99,86% | 990.400 | 991.752 |
| 10% | Theo năm | 497,1789 | 2.238,2399 | 0,8652 | 100,00% | 991.752 | 991.752 |
| 20% | Nội suy tuyến tính | 40,0931 | **285,3522** | 0,9978 | 99,98% | 1.983.211 | 1.983.519 |
| 20% | Kalman | 72,4144 | 456,1530 | 0,9944 | 99,99% | 1.983.370 | 1.983.519 |
| 20% | LOCF | 69,1975 | 466,2746 | 0,9941 | 99,99% | 1.983.370 | 1.983.519 |
| 20% | GAIN | 98,6619 | 512,4284 | 0,9929 | 100,00% | 1.983.519 | 1.983.519 |
| 20% | GAN | 99,0538 | 525,1280 | 0,9926 | 100,00% | 1.983.519 | 1.983.519 |
| 20% | PGAIN | 104,1652 | 533,2509 | 0,9923 | 100,00% | 1.983.519 | 1.983.519 |
| 20% | Trung bình mũ | 203,0869 | 1.097,5850 | 0,9676 | 99,93% | 1.982.140 | 1.983.519 |
| 20% | Trung vị trượt | 197,4069 | 1.162,3225 | 0,9636 | 99,93% | 1.982.140 | 1.983.519 |
| 20% | Iterative | 393,8033 | 1.632,9688 | 0,9282 | 99,57% | 1.975.086 | 1.983.519 |
| 20% | KNN | 434,4428 | 1.969,7779 | 0,8955 | 99,57% | 1.975.086 | 1.983.519 |
| 20% | Theo năm | 494,5984 | 2.231,0381 | 0,8660 | <100% | 1.983.517 | 1.983.519 |
| 30% | Nội suy tuyến tính | 42,3600 | **298,6381** | 0,9976 | 99,98% | 2.974.689 | 2.975.295 |
| 30% | Kalman | 78,6166 | 498,9355 | 0,9933 | 99,99% | 2.975.001 | 2.975.295 |
| 30% | LOCF | 75,3983 | 511,1205 | 0,9930 | 99,99% | 2.975.001 | 2.975.295 |
| 30% | GAIN | 105,4471 | 551,9310 | 0,9918 | 100,00% | 2.975.295 | 2.975.295 |
| 30% | GAN | 105,5301 | 561,8326 | 0,9915 | 100,00% | 2.975.295 | 2.975.295 |
| 30% | PGAIN | 110,0703 | 569,2092 | 0,9913 | 100,00% | 2.975.295 | 2.975.295 |
| 30% | Trung bình mũ | 212,1345 | 1.144,9560 | 0,9647 | 99,87% | 2.971.542 | 2.975.295 |
| 30% | Trung vị trượt | 197,2612 | 1.168,6751 | 0,9633 | 99,87% | 2.971.542 | 2.975.295 |
| 30% | Iterative | 411,8059 | 1.712,2444 | 0,9210 | 98,71% | 2.936.948 | 2.975.295 |
| 30% | KNN | 459,5682 | 2.079,5817 | 0,8835 | 98,71% | 2.936.948 | 2.975.295 |
| 30% | Theo năm | 495,3539 | 2.230,9532 | 0,8660 | <100% | 2.975.289 | 2.975.295 |

</details>

<details>
<summary>pH · Theo đoạn · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Trung vị trượt | 0,0369 | **0,0795** | 0,9772 | 33,07% | 164.210 | 496.488 |
| 5% | Trung bình mũ | 0,0461 | 0,0870 | 0,9727 | 33,07% | 164.210 | 496.488 |
| 5% | Nội suy tuyến tính | 0,0557 | 0,1128 | 0,9570 | 99,85% | 495.732 | 496.488 |
| 5% | LOCF | 0,0573 | 0,1159 | 0,9546 | 99,93% | 496.127 | 496.488 |
| 5% | GAN | 0,0745 | 0,1330 | 0,9403 | 99,73% | 495.129 | 496.488 |
| 5% | GAIN | 0,0747 | 0,1335 | 0,9399 | 99,73% | 495.129 | 496.488 |
| 5% | PGAIN | 0,0752 | 0,1343 | 0,9392 | 99,73% | 495.129 | 496.488 |
| 5% | Kalman | 0,0862 | 0,1468 | 0,9274 | 99,65% | 494.768 | 496.488 |
| 5% | Iterative | 0,1521 | 0,2232 | 0,8318 | 99,54% | 494.196 | 496.488 |
| 5% | KNN | 0,1644 | 0,2351 | 0,8134 | 99,54% | 494.196 | 496.488 |
| 5% | Theo năm | 0,1965 | 0,2794 | 0,7364 | <100% | 496.484 | 496.488 |
| 10% | Trung vị trượt | 0,0368 | **0,0800** | 0,9772 | 33,11% | 328.761 | 992.925 |
| 10% | Trung bình mũ | 0,0465 | 0,0889 | 0,9718 | 33,11% | 328.761 | 992.925 |
| 10% | Nội suy tuyến tính | 0,0561 | 0,1130 | 0,9577 | 99,81% | 991.049 | 992.925 |
| 10% | LOCF | 0,0602 | 0,1233 | 0,9497 | 99,93% | 992.227 | 992.925 |
| 10% | GAN | 0,0760 | 0,1365 | 0,9384 | 99,73% | 990.207 | 992.925 |
| 10% | GAIN | 0,0762 | 0,1370 | 0,9380 | 99,73% | 990.207 | 992.925 |
| 10% | PGAIN | 0,0768 | 0,1376 | 0,9374 | 99,73% | 990.207 | 992.925 |
| 10% | Kalman | 0,0872 | 0,1497 | 0,9259 | 99,66% | 989.510 | 992.925 |
| 10% | Iterative | 0,1555 | 0,2368 | 0,8143 | 99,27% | 985.683 | 992.925 |
| 10% | KNN | 0,1689 | 0,2430 | 0,8050 | 99,27% | 985.683 | 992.925 |
| 10% | Theo năm | 0,1971 | 0,2807 | 0,7393 | <100% | 992.920 | 992.925 |
| 20% | Trung vị trượt | 0,0364 | **0,0787** | 0,9780 | 33,75% | 670.166 | 1.985.838 |
| 20% | Trung bình mũ | 0,0463 | 0,0877 | 0,9726 | 33,75% | 670.166 | 1.985.838 |
| 20% | Nội suy tuyến tính | 0,0550 | 0,1095 | 0,9600 | 99,80% | 1.981.863 | 1.985.838 |
| 20% | LOCF | 0,0618 | 0,1243 | 0,9485 | 99,90% | 1.983.929 | 1.985.838 |
| 20% | GAN | 0,0745 | 0,1314 | 0,9425 | 99,73% | 1.980.402 | 1.985.838 |
| 20% | GAIN | 0,0748 | 0,1318 | 0,9421 | 99,73% | 1.980.402 | 1.985.838 |
| 20% | PGAIN | 0,0752 | 0,1325 | 0,9415 | 99,73% | 1.980.402 | 1.985.838 |
| 20% | Kalman | 0,0851 | 0,1449 | 0,9300 | 99,63% | 1.978.498 | 1.985.838 |
| 20% | Iterative | 0,1568 | 0,2305 | 0,8229 | 98,29% | 1.951.864 | 1.985.838 |
| 20% | KNN | 0,1750 | 0,2504 | 0,7911 | 98,29% | 1.951.864 | 1.985.838 |
| 20% | Theo năm | 0,1941 | 0,2769 | 0,7444 | <100% | 1.985.822 | 1.985.838 |
| 30% | Trung vị trượt | 0,0354 | **0,0769** | 0,9791 | 34,37% | 1.023.797 | 2.978.754 |
| 30% | Trung bình mũ | 0,0456 | 0,0870 | 0,9733 | 34,37% | 1.023.797 | 2.978.754 |
| 30% | Nội suy tuyến tính | 0,0542 | 0,1093 | 0,9605 | 99,85% | 2.974.291 | 2.978.754 |
| 30% | LOCF | 0,0629 | 0,1270 | 0,9466 | 99,94% | 2.977.057 | 2.978.754 |
| 30% | GAN | 0,0734 | 0,1301 | 0,9441 | 99,73% | 2.970.600 | 2.978.754 |
| 30% | GAIN | 0,0738 | 0,1307 | 0,9436 | 99,73% | 2.970.600 | 2.978.754 |
| 30% | PGAIN | 0,0742 | 0,1312 | 0,9431 | 99,73% | 2.970.600 | 2.978.754 |
| 30% | Kalman | 0,0840 | 0,1436 | 0,9318 | 99,67% | 2.968.903 | 2.978.754 |
| 30% | Iterative | 0,1622 | 0,2420 | 0,8053 | 96,54% | 2.875.735 | 2.978.754 |
| 30% | KNN | 0,1829 | 0,2617 | 0,7730 | 96,54% | 2.875.735 | 2.978.754 |
| 30% | Theo năm | 0,1959 | 0,2784 | 0,7436 | <100% | 2.978.730 | 2.978.754 |

</details>

<details>
<summary>pH · Ngẫu nhiên · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0115 | **0,0289** | 0,9972 | 99,98% | 496.412 | 496.488 |
| 5% | Kalman | 0,0145 | 0,0363 | 0,9957 | 99,72% | 495.089 | 496.488 |
| 5% | LOCF | 0,0121 | 0,0364 | 0,9956 | 99,99% | 496.447 | 496.488 |
| 5% | GAIN | 0,0307 | 0,0487 | 0,9922 | 99,73% | 495.129 | 496.488 |
| 5% | GAN | 0,0315 | 0,0496 | 0,9919 | 99,73% | 495.129 | 496.488 |
| 5% | PGAIN | 0,0312 | 0,0508 | 0,9915 | 99,73% | 495.129 | 496.488 |
| 5% | Trung bình mũ | 0,0324 | 0,0592 | 0,9884 | 99,98% | 496.367 | 496.488 |
| 5% | Trung vị trượt | 0,0295 | 0,0646 | 0,9862 | 99,98% | 496.367 | 496.488 |
| 5% | Iterative | 0,1473 | 0,2210 | 0,8385 | 99,70% | 494.996 | 496.488 |
| 5% | KNN | 0,1603 | 0,2272 | 0,8293 | 99,70% | 494.996 | 496.488 |
| 5% | Theo năm | 0,1922 | 0,2736 | 0,7522 | <100% | 496.487 | 496.488 |
| 10% | Nội suy tuyến tính | 0,0116 | **0,0291** | 0,9972 | 99,98% | 992.775 | 992.925 |
| 10% | Kalman | 0,0148 | 0,0368 | 0,9955 | 99,72% | 990.133 | 992.925 |
| 10% | LOCF | 0,0124 | 0,0370 | 0,9955 | 99,99% | 992.850 | 992.925 |
| 10% | GAIN | 0,0310 | 0,0493 | 0,9920 | 99,73% | 990.207 | 992.925 |
| 10% | GAN | 0,0317 | 0,0501 | 0,9917 | 99,73% | 990.207 | 992.925 |
| 10% | PGAIN | 0,0313 | 0,0512 | 0,9913 | 99,73% | 990.207 | 992.925 |
| 10% | Trung bình mũ | 0,0333 | 0,0606 | 0,9878 | 99,97% | 992.619 | 992.925 |
| 10% | Trung vị trượt | 0,0295 | 0,0647 | 0,9861 | 99,97% | 992.619 | 992.925 |
| 10% | Iterative | 0,1501 | 0,2260 | 0,8308 | 99,67% | 989.637 | 992.925 |
| 10% | KNN | 0,1642 | 0,2333 | 0,8197 | 99,67% | 989.637 | 992.925 |
| 10% | Theo năm | 0,1922 | 0,2739 | 0,7512 | <100% | 992.923 | 992.925 |
| 20% | Nội suy tuyến tính | 0,0119 | **0,0296** | 0,9971 | 99,98% | 1.985.503 | 1.985.838 |
| 20% | Kalman | 0,0156 | 0,0381 | 0,9952 | 99,72% | 1.980.240 | 1.985.838 |
| 20% | LOCF | 0,0130 | 0,0381 | 0,9952 | 99,99% | 1.985.676 | 1.985.838 |
| 20% | GAIN | 0,0315 | 0,0503 | 0,9916 | 99,73% | 1.980.402 | 1.985.838 |
| 20% | GAN | 0,0321 | 0,0510 | 0,9914 | 99,73% | 1.980.402 | 1.985.838 |
| 20% | PGAIN | 0,0317 | 0,0521 | 0,9910 | 99,73% | 1.980.402 | 1.985.838 |
| 20% | Trung bình mũ | 0,0352 | 0,0637 | 0,9866 | 99,95% | 1.984.793 | 1.985.838 |
| 20% | Trung vị trượt | 0,0296 | 0,0647 | 0,9861 | 99,95% | 1.984.793 | 1.985.838 |
| 20% | Iterative | 0,1552 | 0,2323 | 0,8214 | 99,45% | 1.974.835 | 1.985.838 |
| 20% | KNN | 0,1716 | 0,2442 | 0,8026 | 99,45% | 1.974.835 | 1.985.838 |
| 20% | Theo năm | 0,1925 | 0,2742 | 0,7511 | <100% | 1.985.834 | 1.985.838 |
| 30% | Nội suy tuyến tính | 0,0123 | **0,0301** | 0,9970 | 99,98% | 2.978.170 | 2.978.754 |
| 30% | Kalman | 0,0166 | 0,0395 | 0,9948 | 99,72% | 2.970.303 | 2.978.754 |
| 30% | LOCF | 0,0137 | 0,0395 | 0,9948 | 99,99% | 2.978.453 | 2.978.754 |
| 30% | GAIN | 0,0321 | 0,0515 | 0,9912 | 99,73% | 2.970.600 | 2.978.754 |
| 30% | GAN | 0,0325 | 0,0519 | 0,9911 | 99,73% | 2.970.600 | 2.978.754 |
| 30% | PGAIN | 0,0322 | 0,0531 | 0,9907 | 99,73% | 2.970.600 | 2.978.754 |
| 30% | Trung vị trượt | 0,0296 | 0,0647 | 0,9862 | 99,89% | 2.975.564 | 2.978.754 |
| 30% | Trung bình mũ | 0,0373 | 0,0668 | 0,9852 | 99,89% | 2.975.564 | 2.978.754 |
| 30% | Iterative | 0,1597 | 0,2373 | 0,8136 | 98,63% | 2.938.085 | 2.978.754 |
| 30% | KNN | 0,1786 | 0,2541 | 0,7862 | 98,63% | 2.938.085 | 2.978.754 |
| 30% | Theo năm | 0,1923 | 0,2738 | 0,7516 | <100% | 2.978.745 | 2.978.754 |

</details>

<details>
<summary>Độ đục (FNU) · Theo đoạn · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 5,2347 | **29,2176** | 0,7515 | 99,83% | 464.369 | 465.177 |
| 5% | Kalman | 7,4878 | 31,5201 | 0,7143 | 99,93% | 464.861 | 465.177 |
| 5% | Trung vị trượt | 4,8713 | 35,2023 | 0,7142 | 37,93% | 176.446 | 465.177 |
| 5% | Trung bình mũ | 5,1423 | 38,7236 | 0,6498 | 37,93% | 176.446 | 465.177 |
| 5% | PGAIN | 11,5862 | 39,1468 | 0,5598 | 100,00% | 465.177 | 465.177 |
| 5% | GAN | 13,2439 | 40,4219 | 0,5311 | 100,00% | 465.177 | 465.177 |
| 5% | GAIN | 14,2411 | 41,6556 | 0,5021 | 100,00% | 465.177 | 465.177 |
| 5% | LOCF | 9,9572 | 44,7449 | 0,4244 | 99,93% | 464.861 | 465.177 |
| 5% | Theo năm | 18,3650 | 57,3225 | 0,0521 | 100,00% | 465.177 | 465.177 |
| 5% | Iterative | 21,7310 | 62,1391 | -0,1190 | 99,81% | 464.281 | 465.177 |
| 5% | KNN | 18,3001 | 65,2395 | -0,2540 | 99,81% | 464.281 | 465.177 |
| 10% | Trung vị trượt | 4,8197 | **34,8530** | 0,7565 | 37,29% | 346.919 | 930.306 |
| 10% | Trung bình mũ | 5,1614 | 36,6930 | 0,7311 | 37,29% | 346.919 | 930.306 |
| 10% | Nội suy tuyến tính | 5,4019 | 38,0797 | 0,7014 | 99,85% | 928.953 | 930.306 |
| 10% | Kalman | 7,6932 | 44,5528 | 0,5954 | 99,93% | 929.684 | 930.306 |
| 10% | PGAIN | 11,9411 | 50,8361 | 0,4792 | 100,00% | 930.306 | 930.306 |
| 10% | GAN | 13,3598 | 51,7854 | 0,4594 | 100,00% | 930.306 | 930.306 |
| 10% | GAIN | 14,3732 | 53,0334 | 0,4332 | 100,00% | 930.306 | 930.306 |
| 10% | LOCF | 10,3014 | 57,3431 | 0,3360 | 99,93% | 929.684 | 930.306 |
| 10% | Theo năm | 18,4359 | 68,0721 | 0,0671 | <100% | 930.305 | 930.306 |
| 10% | Iterative | 22,3980 | 74,2880 | -0,1104 | 99,62% | 926.748 | 930.306 |
| 10% | KNN | 18,7540 | 75,0964 | -0,1393 | 99,62% | 926.748 | 930.306 |
| 20% | Nội suy tuyến tính | 5,0577 | **29,6406** | 0,7896 | 99,86% | 1.858.094 | 1.860.669 |
| 20% | Trung vị trượt | 4,6089 | 30,5481 | 0,7889 | 37,79% | 703.160 | 1.860.669 |
| 20% | Trung bình mũ | 4,9401 | 32,8171 | 0,7577 | 37,79% | 703.160 | 1.860.669 |
| 20% | Kalman | 7,6259 | 38,1451 | 0,6514 | 99,94% | 1.859.524 | 1.860.669 |
| 20% | PGAIN | 12,0474 | 45,8832 | 0,4955 | 100,00% | 1.860.669 | 1.860.669 |
| 20% | GAN | 12,8050 | 46,4397 | 0,4835 | 100,00% | 1.860.669 | 1.860.669 |
| 20% | GAIN | 13,7350 | 47,6457 | 0,4566 | 100,00% | 1.860.669 | 1.860.669 |
| 20% | LOCF | 10,1365 | 55,5635 | 0,2545 | 99,94% | 1.859.524 | 1.860.669 |
| 20% | Theo năm | 18,3688 | 62,1364 | 0,0733 | <100% | 1.860.656 | 1.860.669 |
| 20% | Iterative | 22,0227 | 68,5998 | -0,1238 | 98,75% | 1.837.502 | 1.860.669 |
| 20% | KNN | 19,4399 | 72,0460 | -0,2404 | 98,75% | 1.837.502 | 1.860.669 |
| 30% | Trung vị trượt | 4,4791 | **29,1651** | 0,8095 | 38,21% | 1.066.560 | 2.790.996 |
| 30% | Trung bình mũ | 4,8831 | 31,4974 | 0,7779 | 38,21% | 1.066.560 | 2.790.996 |
| 30% | Nội suy tuyến tính | 5,2255 | 35,0232 | 0,7290 | 99,88% | 2.787.551 | 2.790.996 |
| 30% | Kalman | 7,7177 | 44,3493 | 0,5653 | 99,93% | 2.789.013 | 2.790.996 |
| 30% | PGAIN | 12,4049 | 51,6067 | 0,4095 | 100,00% | 2.790.996 | 2.790.996 |
| 30% | GAN | 12,4006 | 51,9255 | 0,4022 | 100,00% | 2.790.996 | 2.790.996 |
| 30% | GAIN | 13,3203 | 52,8448 | 0,3807 | 100,00% | 2.790.996 | 2.790.996 |
| 30% | LOCF | 10,2367 | 60,0917 | 0,1969 | 99,93% | 2.789.013 | 2.790.996 |
| 30% | Theo năm | 18,2988 | 64,5988 | 0,0784 | 99,99% | 2.790.834 | 2.790.996 |
| 30% | Iterative | 21,9302 | 69,6935 | -0,0735 | 97,14% | 2.711.083 | 2.790.996 |
| 30% | KNN | 20,8218 | 81,8415 | -0,4815 | 97,14% | 2.711.083 | 2.790.996 |

</details>

<details>
<summary>Độ đục (FNU) · Ngẫu nhiên · Validation · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 1,3455 | **7,5911** | 0,9865 | 99,98% | 465.102 | 465.177 |
| 5% | LOCF | 1,8176 | 11,8489 | 0,9669 | 99,99% | 465.142 | 465.177 |
| 5% | Kalman | 1,8792 | 11,9084 | 0,9666 | 99,99% | 465.142 | 465.177 |
| 5% | PGAIN | 7,1729 | 18,4853 | 0,9200 | 100,00% | 465.177 | 465.177 |
| 5% | GAN | 8,9801 | 21,0579 | 0,8961 | 100,00% | 465.177 | 465.177 |
| 5% | Trung bình mũ | 3,2161 | 22,0734 | 0,8859 | 99,95% | 464.965 | 465.177 |
| 5% | GAIN | 10,1574 | 23,7497 | 0,8678 | 100,00% | 465.177 | 465.177 |
| 5% | Trung vị trượt | 3,3783 | 25,4139 | 0,8484 | 99,95% | 464.965 | 465.177 |
| 5% | Theo năm | 17,9244 | 62,2711 | 0,0918 | <100% | 465.176 | 465.177 |
| 5% | Iterative | 21,7578 | 65,8244 | -0,0151 | 99,92% | 464.783 | 465.177 |
| 5% | KNN | 18,0663 | 68,0717 | -0,0865 | 99,92% | 464.783 | 465.177 |
| 10% | Nội suy tuyến tính | 1,3492 | **7,1376** | 0,9876 | 99,98% | 930.135 | 930.306 |
| 10% | Kalman | 1,8757 | 10,3193 | 0,9740 | 99,99% | 930.224 | 930.306 |
| 10% | LOCF | 1,8153 | 10,4776 | 0,9732 | 99,99% | 930.224 | 930.306 |
| 10% | PGAIN | 7,2737 | 17,6866 | 0,9238 | 100,00% | 930.306 | 930.306 |
| 10% | GAN | 8,7084 | 19,8671 | 0,9038 | 100,00% | 930.306 | 930.306 |
| 10% | Trung bình mũ | 3,2253 | 20,1068 | 0,9015 | 99,95% | 929.810 | 930.306 |
| 10% | GAIN | 9,8361 | 22,5950 | 0,8756 | 100,00% | 930.306 | 930.306 |
| 10% | Trung vị trượt | 3,3459 | 23,6611 | 0,8635 | 99,95% | 929.810 | 930.306 |
| 10% | Theo năm | 17,9721 | 61,0292 | 0,0926 | <100% | 930.303 | 930.306 |
| 10% | Iterative | 21,7136 | 64,7213 | -0,0199 | 99,88% | 929.206 | 930.306 |
| 10% | KNN | 18,4948 | 68,2474 | -0,1343 | 99,88% | 929.206 | 930.306 |
| 20% | Nội suy tuyến tính | 1,3858 | **7,5076** | 0,9866 | 99,98% | 1.860.269 | 1.860.669 |
| 20% | Kalman | 1,9849 | 12,0311 | 0,9657 | 99,99% | 1.860.473 | 1.860.669 |
| 20% | LOCF | 1,9204 | 12,2769 | 0,9642 | 99,99% | 1.860.473 | 1.860.669 |
| 20% | PGAIN | 7,6137 | 19,4645 | 0,9102 | 100,00% | 1.860.669 | 1.860.669 |
| 20% | GAN | 8,3311 | 20,3428 | 0,9019 | 100,00% | 1.860.669 | 1.860.669 |
| 20% | Trung bình mũ | 3,4096 | 21,9394 | 0,8859 | 99,92% | 1.859.207 | 1.860.669 |
| 20% | GAIN | 9,3408 | 22,7268 | 0,8775 | 100,00% | 1.860.669 | 1.860.669 |
| 20% | Trung vị trượt | 3,3971 | 24,6226 | 0,8562 | 99,92% | 1.859.207 | 1.860.669 |
| 20% | Theo năm | 17,9776 | 61,9460 | 0,0900 | <100% | 1.860.661 | 1.860.669 |
| 20% | Iterative | 21,6751 | 66,2393 | -0,0395 | 99,71% | 1.855.254 | 1.860.669 |
| 20% | KNN | 19,3623 | 73,5230 | -0,2807 | 99,71% | 1.855.254 | 1.860.669 |
| 30% | Nội suy tuyến tính | 1,4292 | **8,1520** | 0,9841 | 99,98% | 2.790.391 | 2.790.996 |
| 30% | Kalman | 2,0801 | 12,8310 | 0,9606 | 99,99% | 2.790.727 | 2.790.996 |
| 30% | LOCF | 2,0135 | 13,2354 | 0,9581 | 99,99% | 2.790.727 | 2.790.996 |
| 30% | GAN | 8,0053 | 20,3388 | 0,9011 | 100,00% | 2.790.996 | 2.790.996 |
| 30% | PGAIN | 7,8948 | 20,4311 | 0,9002 | 100,00% | 2.790.996 | 2.790.996 |
| 30% | Trung bình mũ | 3,5515 | 22,3062 | 0,8811 | 99,86% | 2.787.152 | 2.790.996 |
| 30% | GAIN | 8,9172 | 22,4768 | 0,8792 | 100,00% | 2.790.996 | 2.790.996 |
| 30% | Trung vị trượt | 3,3943 | 23,9583 | 0,8628 | 99,86% | 2.787.152 | 2.790.996 |
| 30% | Theo năm | 17,9834 | 61,6570 | 0,0908 | <100% | 2.790.985 | 2.790.996 |
| 30% | Iterative | 21,5987 | 66,3016 | -0,0497 | 98,98% | 2.762.492 | 2.790.996 |
| 30% | KNN | 20,1172 | 76,0221 | -0,3802 | 98,98% | 2.762.492 | 2.790.996 |

</details>

#### 234 trạm cùng kỳ · Test

<details>
<summary>DO (mg/L) · Theo đoạn · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Trung vị trượt | 0,2599 | **0,5010** | 0,9583 | 31,54% | 161.470 | 511.893 |
| 5% | Trung bình mũ | 0,3157 | 0,5752 | 0,9450 | 31,54% | 161.470 | 511.893 |
| 5% | LOCF | 0,3607 | 0,6864 | 0,9254 | 99,85% | 511.148 | 511.893 |
| 5% | Nội suy tuyến tính | 0,3865 | 0,7671 | 0,9069 | 99,81% | 510.917 | 511.893 |
| 5% | GAN | 0,5066 | 0,9007 | 0,8714 | 100,00% | 511.893 | 511.893 |
| 5% | GAIN | 0,5068 | 0,9021 | 0,8710 | 100,00% | 511.893 | 511.893 |
| 5% | PGAIN | 0,5181 | 0,9100 | 0,8687 | 100,00% | 511.893 | 511.893 |
| 5% | Kalman | 0,5350 | 0,9689 | 0,8513 | 99,85% | 511.148 | 511.893 |
| 5% | KNN | 0,8641 | 1,3639 | 0,7057 | 99,85% | 511.142 | 511.893 |
| 5% | Theo năm | 0,9116 | 1,3746 | 0,7011 | <100% | 511.881 | 511.893 |
| 5% | Iterative | 0,8153 | 1,5077 | 0,6380 | 99,85% | 511.142 | 511.893 |
| 10% | Trung vị trượt | 0,2555 | **0,4966** | 0,9600 | 32,05% | 328.126 | 1.023.786 |
| 10% | Trung bình mũ | 0,3097 | 0,5688 | 0,9476 | 32,05% | 328.126 | 1.023.786 |
| 10% | LOCF | 0,3844 | 0,7423 | 0,9145 | 99,91% | 1.022.871 | 1.023.786 |
| 10% | Nội suy tuyến tính | 0,3852 | 0,7741 | 0,9070 | 99,84% | 1.022.146 | 1.023.786 |
| 10% | GAN | 0,5084 | 0,9037 | 0,8734 | 100,00% | 1.023.786 | 1.023.786 |
| 10% | GAIN | 0,5088 | 0,9063 | 0,8727 | 100,00% | 1.023.786 | 1.023.786 |
| 10% | PGAIN | 0,5196 | 0,9119 | 0,8711 | 100,00% | 1.023.786 | 1.023.786 |
| 10% | Kalman | 0,5397 | 0,9843 | 0,8498 | 99,91% | 1.022.871 | 1.023.786 |
| 10% | Theo năm | 0,9134 | 1,3699 | 0,7091 | <100% | 1.023.779 | 1.023.786 |
| 10% | KNN | 0,9262 | 1,4488 | 0,6744 | 99,63% | 1.019.961 | 1.023.786 |
| 10% | Iterative | 0,8838 | 1,5945 | 0,6052 | 99,63% | 1.019.961 | 1.023.786 |
| 20% | Trung vị trượt | 0,2478 | **0,4798** | 0,9619 | 32,92% | 674.015 | 2.047.569 |
| 20% | Trung bình mũ | 0,3077 | 0,5613 | 0,9479 | 32,92% | 674.015 | 2.047.569 |
| 20% | Nội suy tuyến tính | 0,3788 | 0,7515 | 0,9091 | 99,85% | 2.044.424 | 2.047.569 |
| 20% | LOCF | 0,3999 | 0,7699 | 0,9047 | 99,92% | 2.045.973 | 2.047.569 |
| 20% | GAN | 0,5061 | 0,8965 | 0,8708 | 100,00% | 2.047.569 | 2.047.569 |
| 20% | GAIN | 0,5062 | 0,8995 | 0,8699 | 100,00% | 2.047.569 | 2.047.569 |
| 20% | PGAIN | 0,5155 | 0,9036 | 0,8687 | 100,00% | 2.047.569 | 2.047.569 |
| 20% | Kalman | 0,5314 | 0,9644 | 0,8505 | 99,92% | 2.045.973 | 2.047.569 |
| 20% | Theo năm | 0,9071 | 1,3557 | 0,7045 | <100% | 2.047.524 | 2.047.569 |
| 20% | KNN | 1,0368 | 1,5931 | 0,5904 | 98,62% | 2.019.396 | 2.047.569 |
| 20% | Iterative | 0,9817 | 1,7300 | 0,5148 | 98,62% | 2.019.396 | 2.047.569 |
| 30% | Trung vị trượt | 0,2444 | **0,4756** | 0,9620 | 33,72% | 1.035.645 | 3.071.343 |
| 30% | Trung bình mũ | 0,3059 | 0,5589 | 0,9476 | 33,72% | 1.035.645 | 3.071.343 |
| 30% | Nội suy tuyến tính | 0,3732 | 0,7411 | 0,9100 | 99,84% | 3.066.282 | 3.071.343 |
| 30% | LOCF | 0,4135 | 0,8011 | 0,8949 | 99,90% | 3.068.305 | 3.071.343 |
| 30% | GAN | 0,5046 | 0,8930 | 0,8694 | 100,00% | 3.071.343 | 3.071.343 |
| 30% | GAIN | 0,5056 | 0,8961 | 0,8685 | 100,00% | 3.071.343 | 3.071.343 |
| 30% | PGAIN | 0,5132 | 0,8997 | 0,8674 | 100,00% | 3.071.343 | 3.071.343 |
| 30% | Kalman | 0,5276 | 0,9585 | 0,8495 | 99,90% | 3.068.305 | 3.071.343 |
| 30% | Theo năm | 0,9063 | 1,3451 | 0,7037 | <100% | 3.071.329 | 3.071.343 |
| 30% | KNN | 1,1137 | 1,6750 | 0,5375 | 96,86% | 2.975.031 | 3.071.343 |
| 30% | Iterative | 1,0476 | 1,7997 | 0,4619 | 96,86% | 2.975.031 | 3.071.343 |

</details>

<details>
<summary>DO (mg/L) · Ngẫu nhiên · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0473 | **0,1145** | 0,9978 | 99,99% | 511.821 | 511.893 |
| 5% | LOCF | 0,0689 | 0,1633 | 0,9954 | 99,99% | 511.858 | 511.893 |
| 5% | Kalman | 0,0735 | 0,1659 | 0,9953 | 99,99% | 511.858 | 511.893 |
| 5% | PGAIN | 0,1659 | 0,2674 | 0,9878 | 100,00% | 511.893 | 511.893 |
| 5% | GAIN | 0,1754 | 0,2727 | 0,9873 | 100,00% | 511.893 | 511.893 |
| 5% | GAN | 0,1757 | 0,2792 | 0,9867 | 100,00% | 511.893 | 511.893 |
| 5% | Trung bình mũ | 0,2172 | 0,3772 | 0,9757 | 99,98% | 511.768 | 511.893 |
| 5% | Trung vị trượt | 0,2109 | 0,3912 | 0,9738 | 99,98% | 511.768 | 511.893 |
| 5% | KNN | 0,8007 | 1,2230 | 0,7442 | 99,99% | 511.823 | 511.893 |
| 5% | Theo năm | 0,8952 | 1,3204 | 0,7018 | 100,00% | 511.893 | 511.893 |
| 5% | Iterative | 0,7642 | 1,6475 | 0,5356 | 99,99% | 511.823 | 511.893 |
| 10% | Nội suy tuyến tính | 0,0480 | **0,1160** | 0,9977 | 99,99% | 1.023.643 | 1.023.786 |
| 10% | LOCF | 0,0709 | 0,1669 | 0,9952 | 99,99% | 1.023.718 | 1.023.786 |
| 10% | Kalman | 0,0756 | 0,1699 | 0,9951 | 99,99% | 1.023.718 | 1.023.786 |
| 10% | PGAIN | 0,1677 | 0,2707 | 0,9874 | 100,00% | 1.023.786 | 1.023.786 |
| 10% | GAIN | 0,1779 | 0,2768 | 0,9869 | 100,00% | 1.023.786 | 1.023.786 |
| 10% | GAN | 0,1775 | 0,2820 | 0,9864 | 100,00% | 1.023.786 | 1.023.786 |
| 10% | Trung bình mũ | 0,2232 | 0,3869 | 0,9743 | 99,97% | 1.023.465 | 1.023.786 |
| 10% | Trung vị trượt | 0,2109 | 0,3918 | 0,9737 | 99,97% | 1.023.465 | 1.023.786 |
| 10% | KNN | 0,8500 | 1,2986 | 0,7111 | 99,95% | 1.023.299 | 1.023.786 |
| 10% | Theo năm | 0,8929 | 1,3145 | 0,7039 | <100% | 1.023.784 | 1.023.786 |
| 10% | Iterative | 0,8030 | 1,5693 | 0,5776 | 99,95% | 1.023.299 | 1.023.786 |
| 20% | Nội suy tuyến tính | 0,0496 | **0,1198** | 0,9975 | 99,98% | 2.047.233 | 2.047.569 |
| 20% | LOCF | 0,0762 | 0,1782 | 0,9946 | 99,99% | 2.047.398 | 2.047.569 |
| 20% | Kalman | 0,0811 | 0,1819 | 0,9943 | 99,99% | 2.047.398 | 2.047.569 |
| 20% | PGAIN | 0,1725 | 0,2793 | 0,9867 | 100,00% | 2.047.569 | 2.047.569 |
| 20% | GAIN | 0,1831 | 0,2864 | 0,9860 | 100,00% | 2.047.569 | 2.047.569 |
| 20% | GAN | 0,1820 | 0,2901 | 0,9856 | 100,00% | 2.047.569 | 2.047.569 |
| 20% | Trung vị trượt | 0,2112 | 0,3936 | 0,9735 | 99,94% | 2.046.393 | 2.047.569 |
| 20% | Trung bình mũ | 0,2373 | 0,4104 | 0,9712 | 99,94% | 2.046.393 | 2.047.569 |
| 20% | Theo năm | 0,8937 | 1,3172 | 0,7033 | <100% | 2.047.568 | 2.047.569 |
| 20% | KNN | 0,9504 | 1,4481 | 0,6414 | 99,71% | 2.041.557 | 2.047.569 |
| 20% | Iterative | 0,8895 | 1,6414 | 0,5393 | 99,71% | 2.041.557 | 2.047.569 |
| 30% | Nội suy tuyến tính | 0,0516 | **0,1237** | 0,9974 | 99,98% | 3.070.723 | 3.071.343 |
| 30% | LOCF | 0,0824 | 0,1896 | 0,9939 | 99,99% | 3.071.012 | 3.071.343 |
| 30% | Kalman | 0,0876 | 0,1947 | 0,9935 | 99,99% | 3.071.012 | 3.071.343 |
| 30% | PGAIN | 0,1777 | 0,2883 | 0,9858 | 100,00% | 3.071.343 | 3.071.343 |
| 30% | GAIN | 0,1882 | 0,2959 | 0,9850 | 100,00% | 3.071.343 | 3.071.343 |
| 30% | GAN | 0,1866 | 0,2980 | 0,9848 | 100,00% | 3.071.343 | 3.071.343 |
| 30% | Trung vị trượt | 0,2117 | 0,3961 | 0,9732 | 99,89% | 3.067.971 | 3.071.343 |
| 30% | Trung bình mũ | 0,2531 | 0,4367 | 0,9674 | 99,89% | 3.067.971 | 3.071.343 |
| 30% | Theo năm | 0,8942 | 1,3190 | 0,7025 | <100% | 3.071.336 | 3.071.343 |
| 30% | KNN | 1,0504 | 1,5823 | 0,5718 | 98,86% | 3.036.337 | 3.071.343 |
| 30% | Iterative | 0,9725 | 1,6793 | 0,5176 | 98,86% | 3.036.337 | 3.071.343 |

</details>

<details>
<summary>Nhiệt độ (°C) · Theo đoạn · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Trung vị trượt | 0,2883 | **0,4856** | 0,9969 | 29,77% | 158.461 | 532.260 |
| 5% | Trung bình mũ | 0,3627 | 0,5928 | 0,9954 | 29,77% | 158.461 | 532.260 |
| 5% | Nội suy tuyến tính | 0,4350 | 0,8138 | 0,9916 | 99,82% | 531.327 | 532.260 |
| 5% | LOCF | 0,5638 | 0,9584 | 0,9883 | 99,90% | 531.736 | 532.260 |
| 5% | GAN | 0,6842 | 1,0698 | 0,9855 | 100,00% | 532.260 | 532.260 |
| 5% | GAIN | 0,6846 | 1,0724 | 0,9854 | 100,00% | 532.260 | 532.260 |
| 5% | PGAIN | 0,7000 | 1,1100 | 0,9844 | 100,00% | 532.260 | 532.260 |
| 5% | Kalman | 0,6712 | 1,1436 | 0,9834 | 99,90% | 531.736 | 532.260 |
| 5% | Theo năm | 1,7199 | 2,2415 | 0,9363 | 100,00% | 532.260 | 532.260 |
| 5% | Iterative | 3,2076 | 4,7783 | 0,7095 | 98,86% | 526.209 | 532.260 |
| 5% | KNN | 3,6073 | 5,5273 | 0,6129 | 98,86% | 526.209 | 532.260 |
| 10% | Trung vị trượt | 0,2811 | **0,4766** | 0,9970 | 30,15% | 320.910 | 1.064.502 |
| 10% | Trung bình mũ | 0,3583 | 0,5894 | 0,9954 | 30,15% | 320.910 | 1.064.502 |
| 10% | Nội suy tuyến tính | 0,4349 | 0,8157 | 0,9914 | 99,83% | 1.062.676 | 1.064.502 |
| 10% | LOCF | 0,5778 | 0,9815 | 0,9876 | 99,92% | 1.063.696 | 1.064.502 |
| 10% | GAN | 0,6828 | 1,0646 | 0,9854 | 100,00% | 1.064.502 | 1.064.502 |
| 10% | GAIN | 0,6824 | 1,0654 | 0,9854 | 100,00% | 1.064.502 | 1.064.502 |
| 10% | PGAIN | 0,7007 | 1,1077 | 0,9842 | 100,00% | 1.064.502 | 1.064.502 |
| 10% | Kalman | 0,6674 | 1,1353 | 0,9834 | 99,92% | 1.063.696 | 1.064.502 |
| 10% | Theo năm | 1,7180 | 2,2407 | 0,9354 | 100,00% | 1.064.502 | 1.064.502 |
| 10% | Iterative | 3,4104 | 4,9067 | 0,6897 | 98,54% | 1.048.972 | 1.064.502 |
| 10% | KNN | 3,7573 | 5,6926 | 0,5832 | 98,54% | 1.048.972 | 1.064.502 |
| 20% | Trung vị trượt | 0,2746 | **0,4644** | 0,9971 | 31,35% | 667.350 | 2.129.037 |
| 20% | Trung bình mũ | 0,3561 | 0,5820 | 0,9955 | 31,35% | 667.350 | 2.129.037 |
| 20% | Nội suy tuyến tính | 0,4259 | 0,8000 | 0,9916 | 99,85% | 2.125.882 | 2.129.037 |
| 20% | LOCF | 0,5936 | 1,0121 | 0,9865 | 99,94% | 2.127.703 | 2.129.037 |
| 20% | GAN | 0,6761 | 1,0457 | 0,9856 | 100,00% | 2.129.037 | 2.129.037 |
| 20% | GAIN | 0,6789 | 1,0509 | 0,9854 | 100,00% | 2.129.037 | 2.129.037 |
| 20% | PGAIN | 0,6987 | 1,0978 | 0,9841 | 100,00% | 2.129.037 | 2.129.037 |
| 20% | Kalman | 0,6582 | 1,1146 | 0,9836 | 99,94% | 2.127.703 | 2.129.037 |
| 20% | Theo năm | 1,7152 | 2,2363 | 0,9341 | 100,00% | 2.129.037 | 2.129.037 |
| 20% | Iterative | 3,8452 | 5,7544 | 0,5603 | 97,48% | 2.075.331 | 2.129.037 |
| 20% | KNN | 4,1555 | 6,1284 | 0,5027 | 97,48% | 2.075.331 | 2.129.037 |
| 30% | Trung vị trượt | 0,2672 | **0,4531** | 0,9972 | 32,40% | 1.034.558 | 3.193.536 |
| 30% | Trung bình mũ | 0,3510 | 0,5737 | 0,9955 | 32,40% | 1.034.558 | 3.193.536 |
| 30% | Nội suy tuyến tính | 0,4164 | 0,7839 | 0,9917 | 99,88% | 3.189.691 | 3.193.536 |
| 30% | LOCF | 0,5968 | 1,0135 | 0,9862 | 99,95% | 3.191.843 | 3.193.536 |
| 30% | GAN | 0,6710 | 1,0313 | 0,9857 | 100,00% | 3.193.536 | 3.193.536 |
| 30% | GAIN | 0,6735 | 1,0377 | 0,9856 | 100,00% | 3.193.536 | 3.193.536 |
| 30% | PGAIN | 0,6955 | 1,0856 | 0,9842 | 100,00% | 3.193.536 | 3.193.536 |
| 30% | Kalman | 0,6489 | 1,0987 | 0,9838 | 99,95% | 3.191.843 | 3.193.536 |
| 30% | Theo năm | 1,7128 | 2,2376 | 0,9328 | 100,00% | 3.193.536 | 3.193.536 |
| 30% | Iterative | 4,1183 | 5,7862 | 0,5466 | 95,59% | 3.052.851 | 3.193.536 |
| 30% | KNN | 4,4204 | 6,4119 | 0,4436 | 95,59% | 3.052.851 | 3.193.536 |

</details>

<details>
<summary>Nhiệt độ (°C) · Ngẫu nhiên · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0309 | **0,0873** | 0,9999 | 99,99% | 532.198 | 532.260 |
| 5% | LOCF | 0,0532 | 0,1322 | 0,9997 | 99,99% | 532.231 | 532.260 |
| 5% | Kalman | 0,0598 | 0,1518 | 0,9997 | 99,99% | 532.231 | 532.260 |
| 5% | Trung vị trượt | 0,2307 | 0,3677 | 0,9980 | 99,98% | 532.171 | 532.260 |
| 5% | Trung bình mũ | 0,2416 | 0,3717 | 0,9980 | 99,98% | 532.171 | 532.260 |
| 5% | PGAIN | 0,3161 | 0,4911 | 0,9965 | 100,00% | 532.260 | 532.260 |
| 5% | GAIN | 0,3754 | 0,5427 | 0,9957 | 100,00% | 532.260 | 532.260 |
| 5% | GAN | 0,3944 | 0,5671 | 0,9953 | 100,00% | 532.260 | 532.260 |
| 5% | Theo năm | 1,7139 | 2,2499 | 0,9262 | 100,00% | 532.260 | 532.260 |
| 5% | Iterative | 2,9715 | 4,4633 | 0,7096 | 98,97% | 526.794 | 532.260 |
| 5% | KNN | 3,3937 | 5,0982 | 0,6212 | 98,97% | 526.794 | 532.260 |
| 10% | Nội suy tuyến tính | 0,0314 | **0,0885** | 0,9999 | 99,99% | 1.064.355 | 1.064.502 |
| 10% | LOCF | 0,0556 | 0,1307 | 0,9998 | 99,99% | 1.064.432 | 1.064.502 |
| 10% | Kalman | 0,0621 | 0,1519 | 0,9997 | 99,99% | 1.064.432 | 1.064.502 |
| 10% | Trung vị trượt | 0,2308 | 0,3684 | 0,9980 | 99,98% | 1.064.242 | 1.064.502 |
| 10% | Trung bình mũ | 0,2494 | 0,3836 | 0,9979 | 99,98% | 1.064.242 | 1.064.502 |
| 10% | PGAIN | 0,3230 | 0,5025 | 0,9963 | 100,00% | 1.064.502 | 1.064.502 |
| 10% | GAIN | 0,3773 | 0,5457 | 0,9957 | 100,00% | 1.064.502 | 1.064.502 |
| 10% | GAN | 0,3954 | 0,5682 | 0,9953 | 100,00% | 1.064.502 | 1.064.502 |
| 10% | Theo năm | 1,7145 | 2,2509 | 0,9262 | 100,00% | 1.064.502 | 1.064.502 |
| 10% | Iterative | 3,1434 | 4,6916 | 0,6794 | 98,90% | 1.052.761 | 1.064.502 |
| 10% | KNN | 3,5675 | 5,3300 | 0,5862 | 98,90% | 1.052.761 | 1.064.502 |
| 20% | Nội suy tuyến tính | 0,0326 | **0,0886** | 0,9999 | 99,98% | 2.128.680 | 2.129.037 |
| 20% | LOCF | 0,0612 | 0,1380 | 0,9997 | 99,99% | 2.128.871 | 2.129.037 |
| 20% | Kalman | 0,0679 | 0,1606 | 0,9996 | 99,99% | 2.128.871 | 2.129.037 |
| 20% | Trung vị trượt | 0,2312 | 0,3705 | 0,9980 | 99,95% | 2.127.961 | 2.129.037 |
| 20% | Trung bình mũ | 0,2670 | 0,4103 | 0,9975 | 99,95% | 2.127.961 | 2.129.037 |
| 20% | PGAIN | 0,3358 | 0,5256 | 0,9960 | 100,00% | 2.129.037 | 2.129.037 |
| 20% | GAIN | 0,3809 | 0,5541 | 0,9955 | 100,00% | 2.129.037 | 2.129.037 |
| 20% | GAN | 0,3971 | 0,5722 | 0,9952 | 100,00% | 2.129.037 | 2.129.037 |
| 20% | Theo năm | 1,7151 | 2,2516 | 0,9262 | 100,00% | 2.129.037 | 2.129.037 |
| 20% | Iterative | 3,4751 | 5,0416 | 0,6297 | 98,53% | 2.097.819 | 2.129.037 |
| 20% | KNN | 3,8994 | 5,7456 | 0,5190 | 98,53% | 2.097.819 | 2.129.037 |
| 30% | Nội suy tuyến tính | 0,0340 | **0,0912** | 0,9999 | 99,98% | 3.192.930 | 3.193.536 |
| 30% | LOCF | 0,0686 | 0,1507 | 0,9997 | 99,99% | 3.193.226 | 3.193.536 |
| 30% | Kalman | 0,0754 | 0,1738 | 0,9996 | 99,99% | 3.193.226 | 3.193.536 |
| 30% | Trung vị trượt | 0,2314 | 0,3725 | 0,9980 | 99,90% | 3.190.389 | 3.193.536 |
| 30% | Trung bình mũ | 0,2865 | 0,4396 | 0,9972 | 99,90% | 3.190.389 | 3.193.536 |
| 30% | PGAIN | 0,3482 | 0,5497 | 0,9956 | 100,00% | 3.193.536 | 3.193.536 |
| 30% | GAIN | 0,3847 | 0,5654 | 0,9953 | 100,00% | 3.193.536 | 3.193.536 |
| 30% | GAN | 0,3989 | 0,5772 | 0,9952 | 100,00% | 3.193.536 | 3.193.536 |
| 30% | Theo năm | 1,7151 | 2,2514 | 0,9262 | <100% | 3.193.535 | 3.193.536 |
| 30% | Iterative | 3,7973 | 5,3910 | 0,5762 | 97,56% | 3.115.669 | 3.193.536 |
| 30% | KNN | 4,2142 | 6,1106 | 0,4555 | 97,56% | 3.115.669 | 3.193.536 |

</details>

<details>
<summary>Độ dẫn điện (µS/cm ở 25 °C) · Theo đoạn · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | LOCF | 202,9946 | **1.196,4724** | 0,9693 | 99,90% | 516.393 | 516.909 |
| 5% | Iterative | 381,6181 | 1.547,5984 | 0,9487 | 99,80% | 515.863 | 516.909 |
| 5% | KNN | 393,6923 | 1.643,6413 | 0,9421 | 99,80% | 515.863 | 516.909 |
| 5% | Trung vị trượt | 313,2409 | 1.765,3209 | 0,9428 | 32,89% | 170.016 | 516.909 |
| 5% | Nội suy tuyến tính | 294,1154 | 1.824,0013 | 0,9285 | 99,85% | 516.115 | 516.909 |
| 5% | Trung bình mũ | 344,3747 | 1.838,8363 | 0,9380 | 32,89% | 170.016 | 516.909 |
| 5% | GAIN | 347,9877 | 1.965,8605 | 0,9170 | 100,00% | 516.909 | 516.909 |
| 5% | PGAIN | 350,0264 | 1.972,0312 | 0,9165 | 100,00% | 516.909 | 516.909 |
| 5% | GAN | 352,3510 | 2.006,4136 | 0,9136 | 100,00% | 516.909 | 516.909 |
| 5% | Kalman | 363,4010 | 2.019,2603 | 0,9125 | 99,90% | 516.393 | 516.909 |
| 5% | Theo năm | 506,6160 | 2.240,9473 | 0,8921 | 100,00% | 516.909 | 516.909 |
| 10% | LOCF | 210,0373 | **1.268,8358** | 0,9653 | 99,88% | 1.032.599 | 1.033.821 |
| 10% | Iterative | 395,6691 | 1.609,9974 | 0,9443 | 99,52% | 1.028.807 | 1.033.821 |
| 10% | KNN | 406,7489 | 1.708,5966 | 0,9372 | 99,52% | 1.028.807 | 1.033.821 |
| 10% | Trung vị trượt | 312,3986 | 1.749,1603 | 0,9413 | 32,74% | 338.481 | 1.033.821 |
| 10% | Trung bình mũ | 338,6983 | 1.784,5514 | 0,9389 | 32,74% | 338.481 | 1.033.821 |
| 10% | Nội suy tuyến tính | 294,7838 | 1.821,9747 | 0,9284 | 99,79% | 1.031.643 | 1.033.821 |
| 10% | GAIN | 347,1358 | 1.946,4887 | 0,9183 | 100,00% | 1.033.821 | 1.033.821 |
| 10% | PGAIN | 348,4614 | 1.952,9297 | 0,9178 | 100,00% | 1.033.821 | 1.033.821 |
| 10% | GAN | 351,5693 | 1.989,0933 | 0,9147 | 100,00% | 1.033.821 | 1.033.821 |
| 10% | Kalman | 363,7811 | 2.007,3531 | 0,9132 | 99,88% | 1.032.599 | 1.033.821 |
| 10% | Theo năm | 497,4779 | 2.193,7620 | 0,8963 | 100,00% | 1.033.821 | 1.033.821 |
| 20% | LOCF | 228,7959 | **1.383,0394** | 0,9590 | 99,93% | 2.066.264 | 2.067.639 |
| 20% | Iterative | 409,0788 | 1.684,3836 | 0,9394 | 98,44% | 2.035.436 | 2.067.639 |
| 20% | Trung vị trượt | 314,2649 | 1.752,1222 | 0,9420 | 33,39% | 690.436 | 2.067.639 |
| 20% | Nội suy tuyến tính | 288,2202 | 1.775,0891 | 0,9325 | 99,85% | 2.064.640 | 2.067.639 |
| 20% | Trung bình mũ | 343,2264 | 1.805,3226 | 0,9384 | 33,39% | 690.436 | 2.067.639 |
| 20% | KNN | 433,8172 | 1.853,0971 | 0,9267 | 98,44% | 2.035.436 | 2.067.639 |
| 20% | GAIN | 346,0285 | 1.931,6590 | 0,9200 | 100,00% | 2.067.639 | 2.067.639 |
| 20% | PGAIN | 347,4892 | 1.936,1866 | 0,9196 | 100,00% | 2.067.639 | 2.067.639 |
| 20% | GAN | 350,0400 | 1.969,9543 | 0,9168 | 100,00% | 2.067.639 | 2.067.639 |
| 20% | Kalman | 361,4262 | 1.992,2695 | 0,9149 | 99,93% | 2.066.264 | 2.067.639 |
| 20% | Theo năm | 502,0984 | 2.238,1466 | 0,8925 | 100,00% | 2.067.639 | 2.067.639 |
| 30% | LOCF | 237,9262 | **1.445,0137** | 0,9552 | 99,92% | 3.098.979 | 3.101.445 |
| 30% | Trung vị trượt | 304,9051 | 1.704,3659 | 0,9444 | 34,26% | 1.062.547 | 3.101.445 |
| 30% | Nội suy tuyến tính | 284,2474 | 1.731,1255 | 0,9357 | 99,85% | 3.096.864 | 3.101.445 |
| 30% | Iterative | 429,1441 | 1.777,2554 | 0,9329 | 96,58% | 2.995.493 | 3.101.445 |
| 30% | Trung bình mũ | 340,3742 | 1.782,0736 | 0,9392 | 34,26% | 1.062.547 | 3.101.445 |
| 30% | GAIN | 345,6144 | 1.913,0795 | 0,9214 | 100,00% | 3.101.445 | 3.101.445 |
| 30% | PGAIN | 346,4808 | 1.914,2666 | 0,9213 | 100,00% | 3.101.445 | 3.101.445 |
| 30% | GAN | 349,2022 | 1.947,3111 | 0,9186 | 100,00% | 3.101.445 | 3.101.445 |
| 30% | Kalman | 356,3799 | 1.956,3075 | 0,9178 | 99,92% | 3.098.979 | 3.101.445 |
| 30% | KNN | 460,4444 | 1.988,2859 | 0,9161 | 96,58% | 2.995.493 | 3.101.445 |
| 30% | Theo năm | 504,8817 | 2.233,7052 | 0,8929 | 100,00% | 3.101.445 | 3.101.445 |

</details>

<details>
<summary>Độ dẫn điện (µS/cm ở 25 °C) · Ngẫu nhiên · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 32,6250 | **220,4017** | 0,9990 | 99,99% | 516.836 | 516.909 |
| 5% | Kalman | 63,1647 | 372,9897 | 0,9970 | 99,99% | 516.872 | 516.909 |
| 5% | LOCF | 59,1066 | 375,4045 | 0,9970 | 99,99% | 516.872 | 516.909 |
| 5% | PGAIN | 93,4955 | 454,3063 | 0,9956 | 100,00% | 516.909 | 516.909 |
| 5% | GAIN | 95,8874 | 467,2174 | 0,9954 | 100,00% | 516.909 | 516.909 |
| 5% | GAN | 100,5335 | 519,5363 | 0,9943 | 100,00% | 516.909 | 516.909 |
| 5% | Trung bình mũ | 199,3704 | 1.042,9997 | 0,9769 | 99,97% | 516.757 | 516.909 |
| 5% | Trung vị trượt | 206,8200 | 1.170,6108 | 0,9709 | 99,97% | 516.757 | 516.909 |
| 5% | Iterative | 385,4032 | 1.591,8897 | 0,9462 | 99,94% | 516.612 | 516.909 |
| 5% | KNN | 401,5669 | 1.678,5139 | 0,9402 | 99,94% | 516.612 | 516.909 |
| 5% | Theo năm | 510,6408 | 2.267,3737 | 0,8909 | 100,00% | 516.909 | 516.909 |
| 10% | Nội suy tuyến tính | 33,0350 | **223,0705** | 0,9989 | 99,98% | 1.033.663 | 1.033.821 |
| 10% | Kalman | 64,2960 | 379,9034 | 0,9969 | 99,99% | 1.033.739 | 1.033.821 |
| 10% | LOCF | 60,3659 | 380,9883 | 0,9969 | 99,99% | 1.033.739 | 1.033.821 |
| 10% | PGAIN | 94,8133 | 459,6857 | 0,9955 | 100,00% | 1.033.821 | 1.033.821 |
| 10% | GAIN | 97,3589 | 474,4619 | 0,9952 | 100,00% | 1.033.821 | 1.033.821 |
| 10% | GAN | 102,0061 | 526,4432 | 0,9941 | 100,00% | 1.033.821 | 1.033.821 |
| 10% | Trung bình mũ | 202,1917 | 1.063,1407 | 0,9761 | 99,96% | 1.033.421 | 1.033.821 |
| 10% | Trung vị trượt | 205,5788 | 1.173,1002 | 0,9709 | 99,96% | 1.033.421 | 1.033.821 |
| 10% | Iterative | 397,3477 | 1.637,8698 | 0,9433 | 99,88% | 1.032.561 | 1.033.821 |
| 10% | KNN | 417,1594 | 1.756,0626 | 0,9349 | 99,88% | 1.032.561 | 1.033.821 |
| 10% | Theo năm | 511,2688 | 2.273,2127 | 0,8908 | 100,00% | 1.033.821 | 1.033.821 |
| 20% | Nội suy tuyến tính | 34,4966 | **231,5695** | 0,9989 | 99,98% | 2.067.310 | 2.067.639 |
| 20% | Kalman | 69,7925 | 417,6118 | 0,9963 | 99,99% | 2.067.473 | 2.067.639 |
| 20% | LOCF | 65,7035 | 420,9080 | 0,9963 | 99,99% | 2.067.473 | 2.067.639 |
| 20% | PGAIN | 99,4630 | 489,2035 | 0,9949 | 100,00% | 2.067.639 | 2.067.639 |
| 20% | GAIN | 101,8224 | 502,3269 | 0,9947 | 100,00% | 2.067.639 | 2.067.639 |
| 20% | GAN | 105,9460 | 548,2599 | 0,9936 | 100,00% | 2.067.639 | 2.067.639 |
| 20% | Trung bình mũ | 212,0753 | 1.111,7975 | 0,9739 | 99,93% | 2.066.205 | 2.067.639 |
| 20% | Trung vị trượt | 205,7312 | 1.175,5040 | 0,9708 | 99,93% | 2.066.205 | 2.067.639 |
| 20% | Iterative | 416,0579 | 1.722,7769 | 0,9373 | 99,55% | 2.058.327 | 2.067.639 |
| 20% | KNN | 443,4207 | 1.893,1576 | 0,9243 | 99,55% | 2.058.327 | 2.067.639 |
| 20% | Theo năm | 509,9655 | 2.259,8932 | 0,8920 | <100% | 2.067.638 | 2.067.639 |
| 30% | Nội suy tuyến tính | 36,3350 | **242,9722** | 0,9987 | 99,98% | 3.100.843 | 3.101.445 |
| 30% | Kalman | 75,9350 | 457,5697 | 0,9956 | 99,99% | 3.101.152 | 3.101.445 |
| 30% | LOCF | 71,8199 | 464,9994 | 0,9954 | 99,99% | 3.101.152 | 3.101.445 |
| 30% | PGAIN | 104,9642 | 519,4762 | 0,9943 | 100,00% | 3.101.445 | 3.101.445 |
| 30% | GAIN | 106,9847 | 531,9910 | 0,9940 | 100,00% | 3.101.445 | 3.101.445 |
| 30% | GAN | 110,4441 | 572,2751 | 0,9931 | 100,00% | 3.101.445 | 3.101.445 |
| 30% | Trung bình mũ | 222,3593 | 1.163,6689 | 0,9713 | 99,88% | 3.097.573 | 3.101.445 |
| 30% | Trung vị trượt | 206,1247 | 1.181,7739 | 0,9704 | 99,88% | 3.097.573 | 3.101.445 |
| 30% | Iterative | 437,1248 | 1.817,8137 | 0,9301 | 98,63% | 3.058.807 | 3.101.445 |
| 30% | KNN | 470,9960 | 2.021,8766 | 0,9135 | 98,63% | 3.058.807 | 3.101.445 |
| 30% | Theo năm | 510,0485 | 2.259,0635 | 0,8919 | 100,00% | 3.101.445 | 3.101.445 |

</details>

<details>
<summary>pH · Theo đoạn · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Trung vị trượt | 0,0465 | **0,0945** | 0,9735 | 32,74% | 168.138 | 513.510 |
| 5% | Trung bình mũ | 0,0589 | 0,1079 | 0,9654 | 32,74% | 168.138 | 513.510 |
| 5% | LOCF | 0,0635 | 0,1277 | 0,9542 | 99,87% | 512.835 | 513.510 |
| 5% | Nội suy tuyến tính | 0,0701 | 0,1364 | 0,9477 | 99,80% | 512.493 | 513.510 |
| 5% | GAN | 0,0915 | 0,1607 | 0,9275 | 99,39% | 510.390 | 513.510 |
| 5% | GAIN | 0,0916 | 0,1608 | 0,9275 | 99,39% | 510.390 | 513.510 |
| 5% | PGAIN | 0,0929 | 0,1620 | 0,9264 | 99,39% | 510.390 | 513.510 |
| 5% | Kalman | 0,1020 | 0,1732 | 0,9159 | 99,26% | 509.715 | 513.510 |
| 5% | KNN | 0,1728 | 0,2443 | 0,8327 | 99,11% | 508.952 | 513.510 |
| 5% | Iterative | 0,1581 | 0,2835 | 0,7695 | 99,11% | 508.952 | 513.510 |
| 5% | Theo năm | 0,2005 | 0,2875 | 0,7677 | 100,00% | 513.510 | 513.510 |
| 10% | Trung vị trượt | 0,0462 | **0,0940** | 0,9741 | 32,46% | 333.332 | 1.027.026 |
| 10% | Trung bình mũ | 0,0590 | 0,1085 | 0,9655 | 32,46% | 333.332 | 1.027.026 |
| 10% | LOCF | 0,0676 | 0,1369 | 0,9479 | 99,85% | 1.025.477 | 1.027.026 |
| 10% | Nội suy tuyến tính | 0,0709 | 0,1404 | 0,9453 | 99,79% | 1.024.828 | 1.027.026 |
| 10% | GAN | 0,0928 | 0,1641 | 0,9253 | 99,39% | 1.020.786 | 1.027.026 |
| 10% | GAIN | 0,0929 | 0,1641 | 0,9253 | 99,39% | 1.020.786 | 1.027.026 |
| 10% | PGAIN | 0,0940 | 0,1648 | 0,9246 | 99,39% | 1.020.786 | 1.027.026 |
| 10% | Kalman | 0,1039 | 0,1787 | 0,9115 | 99,24% | 1.019.261 | 1.027.026 |
| 10% | KNN | 0,1758 | 0,2519 | 0,8243 | 98,89% | 1.015.641 | 1.027.026 |
| 10% | Theo năm | 0,2002 | 0,2897 | 0,7668 | <100% | 1.027.002 | 1.027.026 |
| 10% | Iterative | 0,1609 | 0,2978 | 0,7350 | 98,89% | 1.015.641 | 1.027.026 |
| 20% | Trung vị trượt | 0,0456 | **0,0934** | 0,9741 | 33,41% | 686.268 | 2.054.052 |
| 20% | Trung bình mũ | 0,0592 | 0,1091 | 0,9646 | 33,41% | 686.268 | 2.054.052 |
| 20% | Nội suy tuyến tính | 0,0698 | 0,1381 | 0,9458 | 99,85% | 2.050.903 | 2.054.052 |
| 20% | LOCF | 0,0705 | 0,1416 | 0,9430 | 99,91% | 2.052.187 | 2.054.052 |
| 20% | GAN | 0,0920 | 0,1620 | 0,9255 | 99,39% | 2.041.575 | 2.054.052 |
| 20% | GAIN | 0,0923 | 0,1623 | 0,9252 | 99,39% | 2.041.575 | 2.054.052 |
| 20% | PGAIN | 0,0931 | 0,1629 | 0,9247 | 99,39% | 2.041.575 | 2.054.052 |
| 20% | Kalman | 0,1025 | 0,1756 | 0,9126 | 99,30% | 2.039.734 | 2.054.052 |
| 20% | KNN | 0,1857 | 0,2661 | 0,7995 | 97,94% | 2.011.671 | 2.054.052 |
| 20% | Theo năm | 0,1999 | 0,2878 | 0,7645 | 99,99% | 2.053.946 | 2.054.052 |
| 20% | Iterative | 0,1703 | 0,3717 | 0,6025 | 97,94% | 2.011.671 | 2.054.052 |
| 30% | Trung vị trượt | 0,0447 | **0,0919** | 0,9755 | 34,06% | 1.049.310 | 3.081.057 |
| 30% | Trung bình mũ | 0,0588 | 0,1092 | 0,9654 | 34,06% | 1.049.310 | 3.081.057 |
| 30% | Nội suy tuyến tính | 0,0692 | 0,1375 | 0,9475 | 99,86% | 3.076.702 | 3.081.057 |
| 30% | LOCF | 0,0725 | 0,1457 | 0,9411 | 99,93% | 3.078.813 | 3.081.057 |
| 30% | GAN | 0,0917 | 0,1635 | 0,9259 | 99,39% | 3.062.340 | 3.081.057 |
| 30% | GAIN | 0,0920 | 0,1639 | 0,9256 | 99,39% | 3.062.340 | 3.081.057 |
| 30% | PGAIN | 0,0929 | 0,1644 | 0,9251 | 99,39% | 3.062.340 | 3.081.057 |
| 30% | Kalman | 0,1027 | 0,1773 | 0,9129 | 99,32% | 3.060.121 | 3.081.057 |
| 30% | KNN | 0,1906 | 0,2712 | 0,7964 | 96,18% | 2.963.309 | 3.081.057 |
| 30% | Theo năm | 0,1991 | 0,2869 | 0,7714 | <100% | 3.081.032 | 3.081.057 |
| 30% | Iterative | 0,1748 | 0,3388 | 0,6761 | 96,18% | 2.963.309 | 3.081.057 |

</details>

<details>
<summary>pH · Ngẫu nhiên · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0137 | **0,0332** | 0,9969 | 99,98% | 513.426 | 513.510 |
| 5% | Kalman | 0,0175 | 0,0423 | 0,9950 | 99,38% | 510.349 | 513.510 |
| 5% | LOCF | 0,0148 | 0,0424 | 0,9950 | 99,99% | 513.469 | 513.510 |
| 5% | GAIN | 0,0349 | 0,0584 | 0,9904 | 99,39% | 510.390 | 513.510 |
| 5% | GAN | 0,0353 | 0,0589 | 0,9903 | 99,39% | 510.390 | 513.510 |
| 5% | PGAIN | 0,0359 | 0,0605 | 0,9897 | 99,39% | 510.390 | 513.510 |
| 5% | Trung bình mũ | 0,0421 | 0,0758 | 0,9838 | 99,98% | 513.404 | 513.510 |
| 5% | Trung vị trượt | 0,0383 | 0,0787 | 0,9826 | 99,98% | 513.404 | 513.510 |
| 5% | KNN | 0,1682 | 0,2381 | 0,8411 | 99,34% | 510.133 | 513.510 |
| 5% | Iterative | 0,1539 | 0,2659 | 0,8019 | 99,34% | 510.133 | 513.510 |
| 5% | Theo năm | 0,1998 | 0,2888 | 0,7657 | 100,00% | 513.510 | 513.510 |
| 10% | Nội suy tuyến tính | 0,0139 | **0,0340** | 0,9967 | 99,98% | 1.026.864 | 1.027.026 |
| 10% | Kalman | 0,0180 | 0,0435 | 0,9947 | 99,38% | 1.020.702 | 1.027.026 |
| 10% | LOCF | 0,0152 | 0,0435 | 0,9947 | 99,99% | 1.026.941 | 1.027.026 |
| 10% | GAIN | 0,0352 | 0,0591 | 0,9902 | 99,39% | 1.020.786 | 1.027.026 |
| 10% | GAN | 0,0356 | 0,0597 | 0,9900 | 99,39% | 1.020.786 | 1.027.026 |
| 10% | PGAIN | 0,0362 | 0,0611 | 0,9895 | 99,39% | 1.020.786 | 1.027.026 |
| 10% | Trung bình mũ | 0,0433 | 0,0777 | 0,9831 | 99,97% | 1.026.711 | 1.027.026 |
| 10% | Trung vị trượt | 0,0383 | 0,0785 | 0,9827 | 99,97% | 1.026.711 | 1.027.026 |
| 10% | KNN | 0,1729 | 0,2452 | 0,8316 | 99,30% | 1.019.860 | 1.027.026 |
| 10% | Iterative | 0,1577 | 0,2723 | 0,7923 | 99,30% | 1.019.860 | 1.027.026 |
| 10% | Theo năm | 0,2003 | 0,2896 | 0,7645 | <100% | 1.027.025 | 1.027.026 |
| 20% | Nội suy tuyến tính | 0,0144 | **0,0344** | 0,9967 | 99,98% | 2.053.720 | 2.054.052 |
| 20% | LOCF | 0,0161 | 0,0450 | 0,9943 | 99,99% | 2.053.902 | 2.054.052 |
| 20% | Kalman | 0,0191 | 0,0450 | 0,9943 | 99,39% | 2.041.425 | 2.054.052 |
| 20% | GAIN | 0,0356 | 0,0600 | 0,9899 | 99,39% | 2.041.575 | 2.054.052 |
| 20% | GAN | 0,0360 | 0,0605 | 0,9898 | 99,39% | 2.041.575 | 2.054.052 |
| 20% | PGAIN | 0,0366 | 0,0619 | 0,9893 | 99,39% | 2.041.575 | 2.054.052 |
| 20% | Trung vị trượt | 0,0384 | 0,0787 | 0,9826 | 99,95% | 2.053.001 | 2.054.052 |
| 20% | Trung bình mũ | 0,0459 | 0,0817 | 0,9813 | 99,95% | 2.053.001 | 2.054.052 |
| 20% | KNN | 0,1820 | 0,2594 | 0,8115 | 99,04% | 2.034.292 | 2.054.052 |
| 20% | Theo năm | 0,2001 | 0,2891 | 0,7652 | 100,00% | 2.054.052 | 2.054.052 |
| 20% | Iterative | 0,1657 | 0,3012 | 0,7459 | 99,04% | 2.034.292 | 2.054.052 |
| 30% | Nội suy tuyến tính | 0,0149 | **0,0352** | 0,9965 | 99,98% | 3.080.480 | 3.081.057 |
| 30% | LOCF | 0,0171 | 0,0470 | 0,9938 | 99,99% | 3.080.762 | 3.081.057 |
| 30% | Kalman | 0,0203 | 0,0473 | 0,9937 | 99,38% | 3.062.050 | 3.081.057 |
| 30% | GAIN | 0,0363 | 0,0613 | 0,9895 | 99,39% | 3.062.340 | 3.081.057 |
| 30% | GAN | 0,0365 | 0,0617 | 0,9893 | 99,39% | 3.062.340 | 3.081.057 |
| 30% | PGAIN | 0,0372 | 0,0631 | 0,9889 | 99,39% | 3.062.340 | 3.081.057 |
| 30% | Trung vị trượt | 0,0385 | 0,0791 | 0,9824 | 99,89% | 3.077.807 | 3.081.057 |
| 30% | Trung bình mũ | 0,0486 | 0,0862 | 0,9791 | 99,89% | 3.077.807 | 3.081.057 |
| 30% | KNN | 0,1906 | 0,2723 | 0,7924 | 98,18% | 3.024.930 | 3.081.057 |
| 30% | Theo năm | 0,2002 | 0,2893 | 0,7650 | <100% | 3.081.052 | 3.081.057 |
| 30% | Iterative | 0,1730 | 0,3150 | 0,7222 | 98,18% | 3.024.930 | 3.081.057 |

</details>

<details>
<summary>Độ đục (FNU) · Theo đoạn · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Trung bình mũ | 3,7881 | **29,2236** | 0,8172 | 36,94% | 174.697 | 472.920 |
| 5% | Trung vị trượt | 3,6888 | 30,7618 | 0,7963 | 36,94% | 174.697 | 472.920 |
| 5% | Nội suy tuyến tính | 4,1475 | 31,6364 | 0,7854 | 99,84% | 472.161 | 472.920 |
| 5% | Kalman | 6,9424 | 45,1907 | 0,5987 | 99,89% | 472.423 | 472.920 |
| 5% | PGAIN | 10,1899 | 53,3509 | 0,4025 | 100,00% | 472.920 | 472.920 |
| 5% | GAIN | 10,7774 | 53,8059 | 0,3895 | 100,00% | 472.920 | 472.920 |
| 5% | GAN | 10,6446 | 53,9632 | 0,3909 | 100,00% | 472.920 | 472.920 |
| 5% | LOCF | 7,6783 | 65,6920 | 0,1620 | 99,89% | 472.423 | 472.920 |
| 5% | Theo năm | 11,1576 | 67,5310 | 0,0855 | 100,00% | 472.920 | 472.920 |
| 5% | Iterative | 20,2954 | 77,3934 | -0,3872 | 99,73% | 471.649 | 472.920 |
| 5% | KNN | 15,5127 | 84,5937 | -0,8498 | 99,73% | 471.649 | 472.920 |
| 10% | Trung vị trượt | 3,3905 | **26,8955** | 0,8587 | 36,87% | 348.725 | 945.858 |
| 10% | Trung bình mũ | 3,5558 | 27,4774 | 0,8498 | 36,87% | 348.725 | 945.858 |
| 10% | Nội suy tuyến tính | 4,4841 | 41,4614 | 0,7756 | 99,88% | 944.683 | 945.858 |
| 10% | Kalman | 6,8835 | 47,6994 | 0,7219 | 99,93% | 945.221 | 945.858 |
| 10% | PGAIN | 10,2878 | 54,8766 | 0,6210 | 100,00% | 945.858 | 945.858 |
| 10% | GAN | 10,5202 | 55,0416 | 0,6184 | 100,00% | 945.858 | 945.858 |
| 10% | GAIN | 10,7205 | 55,0761 | 0,6174 | 100,00% | 945.858 | 945.858 |
| 10% | LOCF | 7,7473 | 77,2551 | 0,2456 | 99,93% | 945.221 | 945.858 |
| 10% | Theo năm | 11,8527 | 88,7836 | 0,0500 | 100,00% | 945.858 | 945.858 |
| 10% | Iterative | 20,8833 | 91,9751 | -0,0390 | 99,57% | 941.767 | 945.858 |
| 10% | KNN | 16,2957 | 95,4088 | -0,1396 | 99,57% | 941.767 | 945.858 |
| 20% | Trung vị trượt | 3,3452 | **26,8288** | 0,8596 | 37,27% | 704.929 | 1.891.656 |
| 20% | Trung bình mũ | 3,5482 | 27,7264 | 0,8499 | 37,27% | 704.929 | 1.891.656 |
| 20% | Nội suy tuyến tính | 4,3747 | 37,6619 | 0,8055 | 99,90% | 1.889.814 | 1.891.656 |
| 20% | Kalman | 7,0104 | 50,8563 | 0,6515 | 99,94% | 1.890.565 | 1.891.656 |
| 20% | PGAIN | 10,5258 | 54,8250 | 0,5938 | 100,00% | 1.891.656 | 1.891.656 |
| 20% | GAN | 10,5177 | 55,1849 | 0,5876 | 100,00% | 1.891.656 | 1.891.656 |
| 20% | GAIN | 10,6915 | 55,2129 | 0,5871 | 100,00% | 1.891.656 | 1.891.656 |
| 20% | LOCF | 7,5562 | 70,0202 | 0,3476 | 99,94% | 1.890.565 | 1.891.656 |
| 20% | Theo năm | 11,7994 | 84,7063 | 0,0473 | 100,00% | 1.891.656 | 1.891.656 |
| 20% | Iterative | 20,4472 | 89,0000 | -0,0819 | 98,69% | 1.866.962 | 1.891.656 |
| 20% | KNN | 17,1839 | 97,6901 | -0,3125 | 98,69% | 1.866.962 | 1.891.656 |
| 30% | Trung vị trượt | 3,2208 | **23,5618** | 0,8878 | 37,66% | 1.068.705 | 2.837.526 |
| 30% | Trung bình mũ | 3,4297 | 24,7292 | 0,8772 | 37,66% | 1.068.705 | 2.837.526 |
| 30% | Nội suy tuyến tính | 4,0561 | 31,6131 | 0,8067 | 99,90% | 2.834.776 | 2.837.526 |
| 30% | Kalman | 6,6291 | 41,1532 | 0,6959 | 99,95% | 2.836.001 | 2.837.526 |
| 30% | GAIN | 10,2067 | 47,5028 | 0,5943 | 100,00% | 2.837.526 | 2.837.526 |
| 30% | PGAIN | 10,4180 | 47,5682 | 0,5937 | 100,00% | 2.837.526 | 2.837.526 |
| 30% | GAN | 10,0243 | 47,6116 | 0,5922 | 100,00% | 2.837.526 | 2.837.526 |
| 30% | LOCF | 7,1982 | 60,7576 | 0,3472 | 99,95% | 2.836.001 | 2.837.526 |
| 30% | Theo năm | 11,4044 | 72,4807 | 0,0711 | 100,00% | 2.837.526 | 2.837.526 |
| 30% | Iterative | 19,6916 | 78,8439 | -0,0929 | 96,98% | 2.751.738 | 2.837.526 |
| 30% | KNN | 17,0876 | 91,7115 | -0,4900 | 96,98% | 2.751.738 | 2.837.526 |

</details>

<details>
<summary>Độ đục (FNU) · Ngẫu nhiên · Test · 234 trạm cùng kỳ</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 1,0981 | **6,5105** | 0,9946 | 99,99% | 472.858 | 472.920 |
| 5% | Kalman | 1,6280 | 10,8741 | 0,9849 | 99,99% | 472.887 | 472.920 |
| 5% | LOCF | 1,5394 | 11,1569 | 0,9841 | 99,99% | 472.887 | 472.920 |
| 5% | PGAIN | 6,6758 | 17,6281 | 0,9603 | 100,00% | 472.920 | 472.920 |
| 5% | GAN | 7,1159 | 18,9411 | 0,9541 | 100,00% | 472.920 | 472.920 |
| 5% | GAIN | 7,3106 | 19,3224 | 0,9522 | 100,00% | 472.920 | 472.920 |
| 5% | Trung bình mũ | 2,7560 | 20,9768 | 0,9438 | 99,96% | 472.717 | 472.920 |
| 5% | Trung vị trượt | 2,9101 | 24,5375 | 0,9232 | 99,96% | 472.717 | 472.920 |
| 5% | Iterative | 20,4936 | 84,4036 | 0,0846 | 99,86% | 472.272 | 472.920 |
| 5% | Theo năm | 12,2947 | 85,8880 | 0,0602 | <100% | 472.919 | 472.920 |
| 5% | KNN | 15,9240 | 88,9089 | -0,0158 | 99,86% | 472.272 | 472.920 |
| 10% | Nội suy tuyến tính | 1,1051 | **6,6337** | 0,9942 | 99,98% | 945.687 | 945.858 |
| 10% | Kalman | 1,6439 | 10,8357 | 0,9845 | 99,99% | 945.782 | 945.858 |
| 10% | LOCF | 1,5563 | 12,0178 | 0,9804 | 99,99% | 945.782 | 945.858 |
| 10% | PGAIN | 6,7813 | 17,8382 | 0,9582 | 100,00% | 945.858 | 945.858 |
| 10% | GAN | 7,0857 | 18,9308 | 0,9529 | 100,00% | 945.858 | 945.858 |
| 10% | GAIN | 7,2413 | 19,1897 | 0,9516 | 100,00% | 945.858 | 945.858 |
| 10% | Trung bình mũ | 2,8097 | 21,1512 | 0,9407 | 99,95% | 945.363 | 945.858 |
| 10% | Trung vị trượt | 2,9341 | 24,6307 | 0,9197 | 99,95% | 945.363 | 945.858 |
| 10% | Iterative | 20,3774 | 83,7041 | 0,0704 | 99,83% | 944.284 | 945.858 |
| 10% | Theo năm | 12,2542 | 84,6188 | 0,0622 | <100% | 945.857 | 945.858 |
| 10% | KNN | 16,2831 | 90,0928 | -0,0782 | 99,83% | 944.284 | 945.858 |
| 20% | Nội suy tuyến tính | 1,1429 | **7,3800** | 0,9927 | 99,98% | 1.891.294 | 1.891.656 |
| 20% | Kalman | 1,7222 | 11,5201 | 0,9822 | 99,99% | 1.891.474 | 1.891.656 |
| 20% | LOCF | 1,6182 | 12,3962 | 0,9795 | 99,99% | 1.891.474 | 1.891.656 |
| 20% | PGAIN | 7,0069 | 18,6525 | 0,9535 | 100,00% | 1.891.656 | 1.891.656 |
| 20% | GAN | 7,0608 | 19,4047 | 0,9497 | 100,00% | 1.891.656 | 1.891.656 |
| 20% | GAIN | 7,2020 | 19,5998 | 0,9487 | 100,00% | 1.891.656 | 1.891.656 |
| 20% | Trung bình mũ | 2,9414 | 22,6754 | 0,9310 | 99,92% | 1.890.143 | 1.891.656 |
| 20% | Trung vị trượt | 2,9586 | 25,4350 | 0,9131 | 99,92% | 1.890.143 | 1.891.656 |
| 20% | Iterative | 20,2016 | 83,7699 | 0,0587 | 99,62% | 1.884.530 | 1.891.656 |
| 20% | Theo năm | 12,2091 | 83,8566 | 0,0621 | <100% | 1.891.655 | 1.891.656 |
| 20% | KNN | 17,0143 | 93,8764 | -0,1833 | 99,62% | 1.884.530 | 1.891.656 |
| 30% | Nội suy tuyến tính | 1,1829 | **7,5443** | 0,9922 | 99,98% | 2.836.896 | 2.837.526 |
| 30% | Kalman | 1,8315 | 13,6161 | 0,9748 | 99,99% | 2.837.220 | 2.837.526 |
| 30% | LOCF | 1,7143 | 13,9132 | 0,9737 | 99,99% | 2.837.220 | 2.837.526 |
| 30% | PGAIN | 7,2845 | 20,4344 | 0,9432 | 100,00% | 2.837.526 | 2.837.526 |
| 30% | GAN | 7,0565 | 20,6428 | 0,9421 | 100,00% | 2.837.526 | 2.837.526 |
| 30% | GAIN | 7,1863 | 20,8192 | 0,9411 | 100,00% | 2.837.526 | 2.837.526 |
| 30% | Trung bình mũ | 3,0805 | 23,7650 | 0,9229 | 99,86% | 2.833.693 | 2.837.526 |
| 30% | Trung vị trượt | 2,9678 | 25,1355 | 0,9138 | 99,86% | 2.833.693 | 2.837.526 |
| 30% | Iterative | 20,0219 | 82,7559 | 0,0559 | 98,88% | 2.805.754 | 2.837.526 |
| 30% | Theo năm | 12,2036 | 82,9997 | 0,0633 | 100,00% | 2.837.526 | 2.837.526 |
| 30% | KNN | 17,6212 | 95,2001 | -0,2493 | 98,88% | 2.805.754 | 2.837.526 |

</details>

#### USGS-06893100 · Validation

<details>
<summary>DO (mg/L) · Theo đoạn · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0565 | **0,0648** | 0,8836 | 100,00% | 30 | 30 |
| 5% | Theo năm | 0,3033 | 0,3719 | -1,0452 | 100,00% | 30 | 30 |
| 5% | LOCF | 0,3033 | 0,3719 | -1,0452 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,3221 | 0,3821 | -1,3274 | 100,00% | 30 | 30 |
| 5% | GAN | 0,3960 | 0,4356 | -1,7541 | 100,00% | 30 | 30 |
| 5% | Iterative | 0,4586 | 0,5319 | -3,5716 | 100,00% | 30 | 30 |
| 5% | GAIN | 0,5186 | 0,5628 | -3,8998 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,5450 | 0,5630 | -4,0288 | 100,00% | 30 | 30 |
| 5% | PGAIN | 0,6034 | 0,6314 | -5,3501 | 100,00% | 30 | 30 |
| 5% | Trung bình mũ | 0,6454 | 0,6788 | -6,2504 | 100,00% | 30 | 30 |
| 5% | KNN | 0,9501 | 0,9816 | -13,2448 | 100,00% | 30 | 30 |
| 10% | Nội suy tuyến tính | 0,0408 | **0,0476** | 0,9906 | 100,00% | 57 | 57 |
| 10% | Theo năm | 0,2368 | 0,3123 | 0,7448 | 100,00% | 57 | 57 |
| 10% | LOCF | 0,2368 | 0,3123 | 0,7448 | 100,00% | 57 | 57 |
| 10% | Kalman | 0,2440 | 0,3215 | 0,7320 | 100,00% | 57 | 57 |
| 10% | GAN | 0,3075 | 0,3372 | 0,6942 | 100,00% | 57 | 57 |
| 10% | GAIN | 0,3998 | 0,4350 | 0,3843 | 100,00% | 57 | 57 |
| 10% | Trung vị trượt | 0,3930 | 0,4596 | 0,4066 | 100,00% | 57 | 57 |
| 10% | Trung bình mũ | 0,4627 | 0,5422 | 0,1500 | 100,00% | 57 | 57 |
| 10% | PGAIN | 0,5397 | 0,5832 | -0,1404 | 100,00% | 57 | 57 |
| 10% | Iterative | 0,5580 | 0,6667 | -0,4725 | 100,00% | 57 | 57 |
| 10% | KNN | 0,8229 | 0,9467 | -1,5631 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,2530 | **0,2878** | -0,7026 | 81,58% | 93 | 114 |
| 20% | Trung vị trượt | 0,3689 | 0,4229 | -1,0920 | 61,40% | 70 | 114 |
| 20% | Kalman | 0,3568 | 0,4482 | -0,6167 | 88,60% | 101 | 114 |
| 20% | GAN | 0,4410 | 0,5274 | 0,2118 | 100,00% | 114 | 114 |
| 20% | Trung bình mũ | 0,4712 | 0,5404 | -2,5021 | 61,40% | 70 | 114 |
| 20% | Theo năm | 0,3997 | 0,5585 | -0,6440 | 88,60% | 101 | 114 |
| 20% | LOCF | 0,3997 | 0,5585 | -0,6440 | 88,60% | 101 | 114 |
| 20% | GAIN | 0,4901 | 0,5696 | -0,0312 | 100,00% | 114 | 114 |
| 20% | PGAIN | 0,5439 | 0,6315 | -0,1188 | 100,00% | 114 | 114 |
| 20% | Iterative | 0,7890 | 0,8470 | -3,9842 | 100,00% | 114 | 114 |
| 20% | KNN | 0,9255 | 1,0251 | -2,0628 | 100,00% | 114 | 114 |
| 30% | GAN | 0,4786 | **0,5771** | 0,7111 | 100,00% | 174 | 174 |
| 30% | Nội suy tuyến tính | 0,5095 | 0,5943 | 0,0662 | 94,25% | 164 | 174 |
| 30% | Theo năm | 0,4259 | 0,6109 | 0,6868 | 100,00% | 174 | 174 |
| 30% | LOCF | 0,4259 | 0,6109 | 0,6868 | 100,00% | 174 | 174 |
| 30% | Iterative | 0,5056 | 0,6131 | 0,6256 | 100,00% | 174 | 174 |
| 30% | GAIN | 0,4996 | 0,6182 | 0,6597 | 100,00% | 174 | 174 |
| 30% | Trung vị trượt | 0,5896 | 0,6531 | -3,6026 | 48,85% | 85 | 174 |
| 30% | PGAIN | 0,5356 | 0,6702 | 0,5960 | 100,00% | 174 | 174 |
| 30% | Kalman | 0,6044 | 0,7278 | 0,3495 | 100,00% | 174 | 174 |
| 30% | Trung bình mũ | 0,7670 | 0,8579 | -6,7139 | 48,85% | 85 | 174 |
| 30% | KNN | 0,8868 | 1,1055 | 0,0149 | 100,00% | 174 | 174 |

</details>

<details>
<summary>DO (mg/L) · Ngẫu nhiên · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0339 | **0,0417** | 0,9983 | 100,00% | 30 | 30 |
| 5% | Theo năm | 0,0433 | 0,0643 | 0,9967 | 100,00% | 30 | 30 |
| 5% | LOCF | 0,0433 | 0,0643 | 0,9967 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,0480 | 0,0670 | 0,9963 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,2500 | 0,2862 | 0,9071 | 100,00% | 30 | 30 |
| 5% | Trung bình mũ | 0,2554 | 0,2939 | 0,9108 | 100,00% | 30 | 30 |
| 5% | GAN | 0,3540 | 0,4736 | 0,8807 | 100,00% | 30 | 30 |
| 5% | GAIN | 0,4676 | 0,5858 | 0,8124 | 100,00% | 30 | 30 |
| 5% | Iterative | 0,5132 | 0,6436 | 0,7558 | 100,00% | 30 | 30 |
| 5% | PGAIN | 0,5773 | 0,7355 | 0,7064 | 100,00% | 30 | 30 |
| 5% | KNN | 0,9488 | 1,4177 | -0,1998 | 100,00% | 30 | 30 |
| 10% | Nội suy tuyến tính | 0,0243 | **0,0367** | 0,9993 | 100,00% | 57 | 57 |
| 10% | Theo năm | 0,0491 | 0,0756 | 0,9970 | 100,00% | 57 | 57 |
| 10% | LOCF | 0,0491 | 0,0756 | 0,9970 | 100,00% | 57 | 57 |
| 10% | Kalman | 0,0549 | 0,0806 | 0,9966 | 100,00% | 57 | 57 |
| 10% | Trung vị trượt | 0,2491 | 0,3269 | 0,9443 | 100,00% | 57 | 57 |
| 10% | Trung bình mũ | 0,2873 | 0,3495 | 0,9365 | 100,00% | 57 | 57 |
| 10% | GAN | 0,3524 | 0,5104 | 0,8645 | 100,00% | 57 | 57 |
| 10% | Iterative | 0,4771 | 0,5973 | 0,8147 | 100,00% | 57 | 57 |
| 10% | GAIN | 0,4564 | 0,6248 | 0,7971 | 100,00% | 57 | 57 |
| 10% | PGAIN | 0,6086 | 0,8262 | 0,6469 | 100,00% | 57 | 57 |
| 10% | KNN | 0,9159 | 1,3167 | 0,0966 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,0294 | **0,0401** | 0,9991 | 98,25% | 112 | 114 |
| 20% | Theo năm | 0,0638 | 0,1000 | 0,9945 | 99,12% | 113 | 114 |
| 20% | LOCF | 0,0638 | 0,1000 | 0,9945 | 99,12% | 113 | 114 |
| 20% | Kalman | 0,0696 | 0,1051 | 0,9940 | 99,12% | 113 | 114 |
| 20% | Trung vị trượt | 0,2858 | 0,3528 | 0,9331 | 99,12% | 113 | 114 |
| 20% | Trung bình mũ | 0,3412 | 0,4075 | 0,9106 | 99,12% | 113 | 114 |
| 20% | GAN | 0,3350 | 0,4745 | 0,8799 | 100,00% | 114 | 114 |
| 20% | GAIN | 0,4139 | 0,5628 | 0,8309 | 100,00% | 114 | 114 |
| 20% | PGAIN | 0,5060 | 0,6871 | 0,7473 | 100,00% | 114 | 114 |
| 20% | Iterative | 0,6221 | 0,8215 | 0,6340 | 99,12% | 113 | 114 |
| 20% | KNN | 0,9904 | 1,4209 | -0,0849 | 99,12% | 113 | 114 |
| 30% | Nội suy tuyến tính | 0,0325 | **0,0416** | 0,9989 | 98,85% | 172 | 174 |
| 30% | Theo năm | 0,0832 | 0,1164 | 0,9911 | 98,85% | 172 | 174 |
| 30% | LOCF | 0,0832 | 0,1164 | 0,9911 | 98,85% | 172 | 174 |
| 30% | Kalman | 0,0889 | 0,1209 | 0,9905 | 98,85% | 172 | 174 |
| 30% | Trung vị trượt | 0,2947 | 0,3598 | 0,9173 | 98,85% | 172 | 174 |
| 30% | GAN | 0,3036 | 0,4476 | 0,8754 | 100,00% | 174 | 174 |
| 30% | Trung bình mũ | 0,3844 | 0,4569 | 0,8685 | 98,85% | 172 | 174 |
| 30% | GAIN | 0,3666 | 0,5193 | 0,8326 | 100,00% | 174 | 174 |
| 30% | PGAIN | 0,4510 | 0,6321 | 0,7528 | 100,00% | 174 | 174 |
| 30% | Iterative | 0,6616 | 0,8437 | 0,5617 | 99,43% | 173 | 174 |
| 30% | KNN | 0,9409 | 1,3474 | -0,1180 | 99,43% | 173 | 174 |

</details>

<details>
<summary>Nhiệt độ (°C) · Theo đoạn · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0855 | **0,0983** | 0,4390 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,2300 | 0,2584 | -2,7072 | 100,00% | 30 | 30 |
| 5% | Trung bình mũ | 0,2507 | 0,2791 | -2,7192 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,2483 | 0,2826 | -2,7072 | 100,00% | 30 | 30 |
| 5% | GAIN | 0,5930 | 0,5998 | -15,9002 | 100,00% | 30 | 30 |
| 5% | Theo năm | 0,4300 | 0,6326 | -18,9749 | 100,00% | 30 | 30 |
| 5% | LOCF | 0,4300 | 0,6326 | -18,9749 | 100,00% | 30 | 30 |
| 5% | GAN | 0,7585 | 0,7634 | -20,7017 | 100,00% | 30 | 30 |
| 5% | PGAIN | 0,8881 | 0,8989 | -28,1937 | 100,00% | 30 | 30 |
| 5% | KNN | 1,1775 | 1,2885 | -82,0309 | 100,00% | 30 | 30 |
| 5% | Iterative | 1,3300 | 1,4005 | -58,0947 | 100,00% | 30 | 30 |
| 10% | Nội suy tuyến tính | 0,0576 | **0,0853** | 0,8323 | 100,00% | 57 | 57 |
| 10% | Kalman | 0,1865 | 0,2519 | -0,1760 | 100,00% | 57 | 57 |
| 10% | Trung vị trượt | 0,2590 | 0,3198 | -0,5623 | 94,74% | 54 | 57 |
| 10% | Trung bình mũ | 0,2629 | 0,3268 | -0,6160 | 94,74% | 54 | 57 |
| 10% | LOCF | 0,3719 | 0,6303 | -7,7028 | 100,00% | 57 | 57 |
| 10% | Theo năm | 0,3719 | 0,6303 | -7,7028 | 100,00% | 57 | 57 |
| 10% | GAIN | 0,5560 | 0,6527 | -8,2775 | 100,00% | 57 | 57 |
| 10% | PGAIN | 0,6200 | 0,6753 | -8,1946 | 100,00% | 57 | 57 |
| 10% | GAN | 0,6814 | 0,7515 | -9,6079 | 100,00% | 57 | 57 |
| 10% | Iterative | 1,3040 | 1,5833 | -40,2923 | 100,00% | 57 | 57 |
| 10% | KNN | 1,5096 | 1,9783 | -59,5513 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,0751 | **0,0948** | 0,8788 | 100,00% | 114 | 114 |
| 20% | Trung vị trượt | 0,2088 | 0,2653 | -0,5563 | 66,67% | 76 | 114 |
| 20% | Kalman | 0,1970 | 0,2711 | 0,0291 | 100,00% | 114 | 114 |
| 20% | Trung bình mũ | 0,2246 | 0,3031 | -0,7294 | 66,67% | 76 | 114 |
| 20% | GAIN | 0,5670 | 0,6306 | -6,8949 | 100,00% | 114 | 114 |
| 20% | GAN | 0,6628 | 0,7034 | -7,9800 | 100,00% | 114 | 114 |
| 20% | PGAIN | 0,6703 | 0,7275 | -6,1519 | 100,00% | 114 | 114 |
| 20% | Theo năm | 0,5579 | 0,8391 | -9,8229 | 100,00% | 114 | 114 |
| 20% | LOCF | 0,5579 | 0,8391 | -9,8229 | 100,00% | 114 | 114 |
| 20% | Iterative | 1,5950 | 1,8521 | -42,4557 | 100,00% | 114 | 114 |
| 20% | KNN | 1,5520 | 2,1723 | -58,8104 | 100,00% | 114 | 114 |
| 30% | Nội suy tuyến tính | 0,0870 | **0,1122** | 0,9361 | 100,00% | 174 | 174 |
| 30% | Kalman | 0,1815 | 0,2702 | 0,6199 | 100,00% | 174 | 174 |
| 30% | Trung vị trượt | 0,2219 | 0,2898 | 0,5987 | 53,45% | 93 | 174 |
| 30% | Trung bình mũ | 0,2890 | 0,3592 | 0,3801 | 53,45% | 93 | 174 |
| 30% | GAIN | 0,6483 | 0,7509 | -2,0034 | 100,00% | 174 | 174 |
| 30% | GAN | 0,7170 | 0,8110 | -2,5159 | 100,00% | 174 | 174 |
| 30% | LOCF | 0,5575 | 0,8129 | -2,6587 | 100,00% | 174 | 174 |
| 30% | Theo năm | 0,5575 | 0,8129 | -2,6587 | 100,00% | 174 | 174 |
| 30% | PGAIN | 0,8494 | 0,9497 | -3,5471 | 100,00% | 174 | 174 |
| 30% | Iterative | 1,5096 | 1,7605 | -16,2151 | 100,00% | 174 | 174 |
| 30% | KNN | 1,5017 | 1,9475 | -20,3299 | 100,00% | 174 | 174 |

</details>

<details>
<summary>Nhiệt độ (°C) · Ngẫu nhiên · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0300 | **0,0407** | 0,9939 | 100,00% | 30 | 30 |
| 5% | Theo năm | 0,0433 | 0,0652 | 0,9839 | 100,00% | 30 | 30 |
| 5% | LOCF | 0,0433 | 0,0652 | 0,9839 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,0448 | 0,0659 | 0,9834 | 100,00% | 30 | 30 |
| 5% | Trung bình mũ | 0,1462 | 0,1772 | 0,8745 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,1400 | 0,1781 | 0,8765 | 100,00% | 30 | 30 |
| 5% | GAIN | 0,3655 | 0,4314 | 0,3374 | 100,00% | 30 | 30 |
| 5% | GAN | 0,5502 | 0,5901 | -0,2417 | 100,00% | 30 | 30 |
| 5% | PGAIN | 0,5582 | 0,6200 | -0,4181 | 100,00% | 30 | 30 |
| 5% | KNN | 0,9285 | 1,3290 | -6,4601 | 100,00% | 30 | 30 |
| 5% | Iterative | 1,1554 | 1,3598 | -6,1091 | 100,00% | 30 | 30 |
| 10% | Nội suy tuyến tính | 0,0213 | **0,0351** | 0,9964 | 100,00% | 57 | 57 |
| 10% | Theo năm | 0,0351 | 0,0585 | 0,9896 | 100,00% | 57 | 57 |
| 10% | LOCF | 0,0351 | 0,0585 | 0,9896 | 100,00% | 57 | 57 |
| 10% | Kalman | 0,0376 | 0,0602 | 0,9890 | 100,00% | 57 | 57 |
| 10% | Trung bình mũ | 0,1657 | 0,2032 | 0,8747 | 100,00% | 57 | 57 |
| 10% | Trung vị trượt | 0,1640 | 0,2113 | 0,8609 | 100,00% | 57 | 57 |
| 10% | GAIN | 0,4664 | 0,5268 | 0,1660 | 100,00% | 57 | 57 |
| 10% | PGAIN | 0,6022 | 0,6464 | -0,2431 | 100,00% | 57 | 57 |
| 10% | GAN | 0,6298 | 0,6823 | -0,3864 | 100,00% | 57 | 57 |
| 10% | KNN | 0,8555 | 1,1972 | -3,4419 | 100,00% | 57 | 57 |
| 10% | Iterative | 1,2212 | 1,3815 | -4,7337 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,0264 | **0,0366** | 0,9957 | 99,12% | 113 | 114 |
| 20% | Theo năm | 0,0421 | 0,0674 | 0,9854 | 100,00% | 114 | 114 |
| 20% | LOCF | 0,0421 | 0,0674 | 0,9854 | 100,00% | 114 | 114 |
| 20% | Kalman | 0,0455 | 0,0692 | 0,9847 | 100,00% | 114 | 114 |
| 20% | Trung vị trượt | 0,1776 | 0,2281 | 0,8349 | 100,00% | 114 | 114 |
| 20% | Trung bình mũ | 0,1903 | 0,2367 | 0,8209 | 100,00% | 114 | 114 |
| 20% | GAIN | 0,5049 | 0,5982 | -0,1162 | 100,00% | 114 | 114 |
| 20% | PGAIN | 0,6442 | 0,6992 | -0,5312 | 100,00% | 114 | 114 |
| 20% | GAN | 0,6464 | 0,7105 | -0,5775 | 100,00% | 114 | 114 |
| 20% | KNN | 0,9842 | 1,4664 | -5,7690 | 99,12% | 113 | 114 |
| 20% | Iterative | 1,2214 | 1,4713 | -5,8691 | 99,12% | 113 | 114 |
| 30% | Nội suy tuyến tính | 0,0271 | **0,0378** | 0,9946 | 99,43% | 173 | 174 |
| 30% | Theo năm | 0,0477 | 0,0758 | 0,9780 | 100,00% | 174 | 174 |
| 30% | LOCF | 0,0477 | 0,0758 | 0,9780 | 100,00% | 174 | 174 |
| 30% | Kalman | 0,0508 | 0,0781 | 0,9767 | 100,00% | 174 | 174 |
| 30% | Trung vị trượt | 0,1825 | 0,2406 | 0,7857 | 100,00% | 174 | 174 |
| 30% | Trung bình mũ | 0,2097 | 0,2687 | 0,7312 | 100,00% | 174 | 174 |
| 30% | GAIN | 0,5654 | 0,6715 | -0,6642 | 100,00% | 174 | 174 |
| 30% | PGAIN | 0,6941 | 0,7821 | -1,2424 | 100,00% | 174 | 174 |
| 30% | GAN | 0,7114 | 0,7973 | -1,3446 | 100,00% | 174 | 174 |
| 30% | Iterative | 1,5293 | 1,8399 | -11,5132 | 99,43% | 173 | 174 |
| 30% | KNN | 1,3463 | 1,9461 | -12,8636 | 99,43% | 173 | 174 |

</details>

<details>
<summary>Độ dẫn điện (µS/cm ở 25 °C) · Theo đoạn · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,3076 | **0,3651** | 0,4355 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,5667 | 0,7181 | -0,4167 | 100,00% | 30 | 30 |
| 5% | Trung bình mũ | 0,6986 | 0,7893 | -0,2921 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,9069 | 0,9658 | -0,3571 | 100,00% | 30 | 30 |
| 5% | LOCF | 1,3667 | 2,4289 | -45,2167 | 100,00% | 30 | 30 |
| 5% | Theo năm | 1,3667 | 2,4289 | -45,2167 | 100,00% | 30 | 30 |
| 5% | GAN | 14,2530 | 14,2586 | -1.068,4167 | 100,00% | 30 | 30 |
| 5% | GAIN | 14,9776 | 14,9823 | -1.068,4167 | 100,00% | 30 | 30 |
| 5% | PGAIN | 15,6398 | 15,6474 | -1.080,1174 | 100,00% | 30 | 30 |
| 5% | KNN | 26,7278 | 26,8328 | -3.356,3746 | 100,00% | 30 | 30 |
| 5% | Iterative | 33,1185 | 33,2823 | -4.664,8254 | 100,00% | 30 | 30 |
| 10% | Theo năm | 0,1433 | **0,3655** | 0,5760 | 87,72% | 50 | 57 |
| 10% | LOCF | 0,1433 | **0,3655** | 0,5760 | 87,72% | 50 | 57 |
| 10% | Nội suy tuyến tính | 0,3140 | 0,3838 | 0,6616 | 80,70% | 46 | 57 |
| 10% | Trung vị trượt | 0,2310 | 0,4467 | 0,9891 | 73,68% | 42 | 57 |
| 10% | Trung bình mũ | 0,4827 | 0,5873 | 0,6576 | 73,68% | 42 | 57 |
| 10% | Kalman | 0,8818 | 1,0000 | -2,2561 | 87,72% | 50 | 57 |
| 10% | GAN | 12,3546 | 13,5427 | -65,4859 | 100,00% | 57 | 57 |
| 10% | GAIN | 15,2813 | 16,5023 | -132,1922 | 100,00% | 57 | 57 |
| 10% | PGAIN | 18,9762 | 19,9271 | -255,1979 | 100,00% | 57 | 57 |
| 10% | Iterative | 29,4295 | 34,5147 | -1.492,0688 | 100,00% | 57 | 57 |
| 10% | KNN | 29,2812 | 35,1844 | -768,0890 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,3171 | **0,3985** | 0,9939 | 96,49% | 110 | 114 |
| 20% | Trung vị trượt | 0,5854 | 0,8514 | 0,9788 | 69,30% | 79 | 114 |
| 20% | Trung bình mũ | 0,7873 | 1,0061 | 0,9704 | 69,30% | 79 | 114 |
| 20% | Kalman | 1,5031 | 1,8165 | 0,8357 | 100,00% | 114 | 114 |
| 20% | LOCF | 1,5877 | 2,6071 | 0,5649 | 100,00% | 114 | 114 |
| 20% | Theo năm | 1,5877 | 2,6071 | 0,5649 | 100,00% | 114 | 114 |
| 20% | GAN | 13,5738 | 14,6230 | -8,3226 | 100,00% | 114 | 114 |
| 20% | GAIN | 15,7340 | 16,6528 | -10,6194 | 100,00% | 114 | 114 |
| 20% | PGAIN | 18,9825 | 19,8553 | -16,4217 | 100,00% | 114 | 114 |
| 20% | Iterative | 38,7381 | 43,7808 | -78,5701 | 100,00% | 114 | 114 |
| 20% | KNN | 46,1621 | 51,0384 | -148,1674 | 100,00% | 114 | 114 |
| 30% | Nội suy tuyến tính | 0,6520 | **0,7721** | 0,8970 | 93,68% | 163 | 174 |
| 30% | Trung vị trượt | 0,5817 | 0,7786 | 0,9557 | 44,83% | 78 | 174 |
| 30% | Trung bình mũ | 0,8186 | 0,9527 | 0,9279 | 44,83% | 78 | 174 |
| 30% | Kalman | 2,6699 | 3,0448 | -0,4047 | 93,68% | 163 | 174 |
| 30% | LOCF | 3,2853 | 4,8298 | -6,1577 | 93,68% | 163 | 174 |
| 30% | Theo năm | 3,2853 | 4,8298 | -6,1577 | 93,68% | 163 | 174 |
| 30% | GAN | 14,1079 | 15,1796 | -41,6626 | 100,00% | 174 | 174 |
| 30% | GAIN | 15,7898 | 16,8523 | -47,7419 | 100,00% | 174 | 174 |
| 30% | PGAIN | 18,3547 | 19,2176 | -68,4825 | 100,00% | 174 | 174 |
| 30% | Iterative | 36,3850 | 39,2326 | -312,0422 | 100,00% | 174 | 174 |
| 30% | KNN | 40,6377 | 45,5471 | -518,7308 | 100,00% | 174 | 174 |

</details>

<details>
<summary>Độ dẫn điện (µS/cm ở 25 °C) · Ngẫu nhiên · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,1167 | **0,1891** | 0,9988 | 96,67% | 29 | 30 |
| 5% | Theo năm | 0,1333 | 0,3599 | 0,9967 | 100,00% | 30 | 30 |
| 5% | LOCF | 0,1333 | 0,3599 | 0,9967 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,3323 | 0,4490 | 0,9946 | 100,00% | 30 | 30 |
| 5% | Trung bình mũ | 0,7040 | 0,8708 | 0,9796 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,7500 | 1,0129 | 0,9712 | 100,00% | 30 | 30 |
| 5% | GAN | 11,6492 | 12,7552 | -3,4019 | 100,00% | 30 | 30 |
| 5% | GAIN | 14,1354 | 14,8782 | -5,0601 | 100,00% | 30 | 30 |
| 5% | PGAIN | 16,0080 | 16,5800 | -6,5906 | 100,00% | 30 | 30 |
| 5% | KNN | 28,9981 | 32,9644 | -31,8198 | 100,00% | 30 | 30 |
| 5% | Iterative | 30,4258 | 33,3539 | -31,4175 | 100,00% | 30 | 30 |
| 10% | Nội suy tuyến tính | 0,1053 | **0,2319** | 0,9986 | 100,00% | 57 | 57 |
| 10% | Theo năm | 0,1754 | 0,4564 | 0,9946 | 100,00% | 57 | 57 |
| 10% | LOCF | 0,1754 | 0,4564 | 0,9946 | 100,00% | 57 | 57 |
| 10% | Kalman | 0,3828 | 0,5700 | 0,9916 | 100,00% | 57 | 57 |
| 10% | Trung bình mũ | 1,0318 | 1,4644 | 0,9439 | 100,00% | 57 | 57 |
| 10% | Trung vị trượt | 0,9474 | 1,5580 | 0,9375 | 100,00% | 57 | 57 |
| 10% | GAN | 12,2285 | 13,1643 | -3,4487 | 100,00% | 57 | 57 |
| 10% | GAIN | 14,0202 | 14,6128 | -4,4922 | 100,00% | 57 | 57 |
| 10% | PGAIN | 15,6190 | 15,9834 | -5,5600 | 100,00% | 57 | 57 |
| 10% | KNN | 27,7111 | 30,4537 | -23,3030 | 100,00% | 57 | 57 |
| 10% | Iterative | 30,8015 | 33,5031 | -27,9279 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,1257 | **0,2577** | 0,9983 | 100,00% | 114 | 114 |
| 20% | Theo năm | 0,1140 | 0,3343 | 0,9971 | 100,00% | 114 | 114 |
| 20% | LOCF | 0,1140 | 0,3343 | 0,9971 | 100,00% | 114 | 114 |
| 20% | Kalman | 0,3107 | 0,4259 | 0,9953 | 100,00% | 114 | 114 |
| 20% | Trung vị trượt | 0,5526 | 0,9243 | 0,9778 | 100,00% | 114 | 114 |
| 20% | Trung bình mũ | 0,7295 | 1,0527 | 0,9712 | 100,00% | 114 | 114 |
| 20% | GAN | 12,5439 | 13,4737 | -3,6859 | 100,00% | 114 | 114 |
| 20% | GAIN | 14,3596 | 15,0635 | -4,8482 | 100,00% | 114 | 114 |
| 20% | PGAIN | 16,4602 | 16,9509 | -6,3999 | 100,00% | 114 | 114 |
| 20% | Iterative | 34,0049 | 36,5597 | -33,3873 | 99,12% | 113 | 114 |
| 20% | KNN | 32,9873 | 37,8614 | -35,9622 | 99,12% | 113 | 114 |
| 30% | Nội suy tuyến tính | 0,1301 | **0,2651** | 0,9982 | 99,43% | 173 | 174 |
| 30% | Theo năm | 0,1965 | 0,4432 | 0,9949 | 99,43% | 173 | 174 |
| 30% | LOCF | 0,1965 | 0,4432 | 0,9949 | 99,43% | 173 | 174 |
| 30% | Kalman | 0,4001 | 0,5401 | 0,9922 | 99,43% | 173 | 174 |
| 30% | Trung vị trượt | 0,7779 | 1,1542 | 0,9648 | 99,43% | 173 | 174 |
| 30% | Trung bình mũ | 1,0198 | 1,3726 | 0,9499 | 99,43% | 173 | 174 |
| 30% | GAN | 13,7025 | 14,4623 | -4,4013 | 100,00% | 174 | 174 |
| 30% | GAIN | 15,6751 | 16,2880 | -5,8483 | 100,00% | 174 | 174 |
| 30% | PGAIN | 17,7165 | 18,3510 | -7,7027 | 100,00% | 174 | 174 |
| 30% | KNN | 34,4979 | 39,7946 | -39,9833 | 99,43% | 173 | 174 |
| 30% | Iterative | 37,6818 | 40,7284 | -41,7106 | 99,43% | 173 | 174 |

</details>

<details>
<summary>pH · Theo đoạn · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Theo năm | 0,0000 | **0,0000** | 1,0000 | 100,00% | 30 | 30 |
| 5% | Nội suy tuyến tính | 0,0000 | **0,0000** | 1,0000 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,0000 | **0,0000** | 1,0000 | 100,00% | 30 | 30 |
| 5% | LOCF | 0,0000 | **0,0000** | 1,0000 | 100,00% | 30 | 30 |
| 5% | Trung bình mũ | 0,0024 | 0,0027 | 0,3330 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,0139 | 0,0157 | 0,3215 | 100,00% | 30 | 30 |
| 5% | PGAIN | 0,0199 | 0,0212 | 0,3228 | 100,00% | 30 | 30 |
| 5% | Iterative | 0,0238 | 0,0246 | 0,3073 | 100,00% | 30 | 30 |
| 5% | GAN | 0,0236 | 0,0257 | 0,3105 | 100,00% | 30 | 30 |
| 5% | GAIN | 0,0260 | 0,0290 | 0,2955 | 100,00% | 30 | 30 |
| 5% | KNN | 0,0636 | 0,0642 | 0,3961 | 100,00% | 30 | 30 |
| 10% | Nội suy tuyến tính | 0,0044 | **0,0071** | 0,9766 | 92,98% | 53 | 57 |
| 10% | Trung bình mũ | 0,0171 | 0,0226 | 0,1277 | 94,74% | 54 | 57 |
| 10% | Trung vị trượt | 0,0158 | 0,0229 | 0,7522 | 94,74% | 54 | 57 |
| 10% | Theo năm | 0,0105 | 0,0261 | 0,5565 | 100,00% | 57 | 57 |
| 10% | LOCF | 0,0105 | 0,0261 | 0,5565 | 100,00% | 57 | 57 |
| 10% | Kalman | 0,0217 | 0,0269 | 0,2319 | 100,00% | 57 | 57 |
| 10% | GAN | 0,0312 | 0,0349 | 0,1925 | 100,00% | 57 | 57 |
| 10% | PGAIN | 0,0318 | 0,0353 | 0,2203 | 100,00% | 57 | 57 |
| 10% | GAIN | 0,0342 | 0,0386 | 0,1689 | 100,00% | 57 | 57 |
| 10% | Iterative | 0,0318 | 0,0409 | 0,2362 | 100,00% | 57 | 57 |
| 10% | KNN | 0,0600 | 0,0655 | 0,0044 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,0098 | **0,0153** | 0,5360 | 100,00% | 114 | 114 |
| 20% | Theo năm | 0,0132 | 0,0256 | 0,3317 | 100,00% | 114 | 114 |
| 20% | LOCF | 0,0132 | 0,0256 | 0,3317 | 100,00% | 114 | 114 |
| 20% | PGAIN | 0,0193 | 0,0271 | 0,3762 | 100,00% | 114 | 114 |
| 20% | GAN | 0,0183 | 0,0284 | 0,3496 | 100,00% | 114 | 114 |
| 20% | GAIN | 0,0187 | 0,0287 | 0,3102 | 100,00% | 114 | 114 |
| 20% | Iterative | 0,0372 | 0,0400 | -1,6357 | 100,00% | 114 | 114 |
| 20% | Kalman | 0,0321 | 0,0429 | -0,3333 | 100,00% | 114 | 114 |
| 20% | KNN | 0,0353 | 0,0467 | -0,4334 | 100,00% | 114 | 114 |
| 20% | Trung vị trượt | 0,0366 | 0,0535 | -0,9324 | 50,88% | 58 | 114 |
| 20% | Trung bình mũ | 0,0473 | 0,0546 | -1,1057 | 50,88% | 58 | 114 |
| 30% | Trung vị trượt | 0,0220 | **0,0268** | 0,0048 | 56,32% | 98 | 174 |
| 30% | Trung bình mũ | 0,0257 | 0,0298 | 0,1114 | 56,32% | 98 | 174 |
| 30% | GAIN | 0,0329 | 0,0434 | 0,3401 | 100,00% | 174 | 174 |
| 30% | PGAIN | 0,0343 | 0,0444 | 0,2449 | 100,00% | 174 | 174 |
| 30% | GAN | 0,0342 | 0,0448 | 0,2200 | 100,00% | 174 | 174 |
| 30% | Iterative | 0,0398 | 0,0450 | 0,3439 | 100,00% | 174 | 174 |
| 30% | Theo năm | 0,0218 | 0,0463 | 0,3777 | 100,00% | 174 | 174 |
| 30% | LOCF | 0,0218 | 0,0463 | 0,3777 | 100,00% | 174 | 174 |
| 30% | Nội suy tuyến tính | 0,0347 | 0,0479 | -0,1819 | 100,00% | 174 | 174 |
| 30% | Kalman | 0,0393 | 0,0488 | 0,0938 | 100,00% | 174 | 174 |
| 30% | KNN | 0,0517 | 0,0646 | -0,1980 | 100,00% | 174 | 174 |

</details>

<details>
<summary>pH · Ngẫu nhiên · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Theo năm | 0,0000 | **0,0000** | 1,0000 | 100,00% | 30 | 30 |
| 5% | LOCF | 0,0000 | **0,0000** | 1,0000 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,0039 | 0,0044 | 0,9964 | 100,00% | 30 | 30 |
| 5% | Nội suy tuyến tính | 0,0019 | 0,0056 | 0,9830 | 96,67% | 29 | 30 |
| 5% | PGAIN | 0,0136 | 0,0206 | 0,9219 | 100,00% | 30 | 30 |
| 5% | GAN | 0,0169 | 0,0236 | 0,8970 | 100,00% | 30 | 30 |
| 5% | Trung bình mũ | 0,0127 | 0,0245 | 0,8775 | 100,00% | 30 | 30 |
| 5% | GAIN | 0,0193 | 0,0284 | 0,8477 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,0133 | 0,0360 | 0,7418 | 100,00% | 30 | 30 |
| 5% | Iterative | 0,0354 | 0,0382 | 0,7244 | 100,00% | 30 | 30 |
| 5% | KNN | 0,0498 | 0,0636 | 0,2465 | 100,00% | 30 | 30 |
| 10% | Nội suy tuyến tính | 0,0045 | **0,0124** | 0,9517 | 98,25% | 56 | 57 |
| 10% | Theo năm | 0,0053 | 0,0185 | 0,8914 | 100,00% | 57 | 57 |
| 10% | LOCF | 0,0053 | 0,0185 | 0,8914 | 100,00% | 57 | 57 |
| 10% | Kalman | 0,0087 | 0,0196 | 0,8941 | 100,00% | 57 | 57 |
| 10% | PGAIN | 0,0185 | 0,0269 | 0,8500 | 100,00% | 57 | 57 |
| 10% | GAN | 0,0201 | 0,0292 | 0,8275 | 100,00% | 57 | 57 |
| 10% | Trung bình mũ | 0,0157 | 0,0302 | 0,7997 | 100,00% | 57 | 57 |
| 10% | GAIN | 0,0210 | 0,0328 | 0,7849 | 100,00% | 57 | 57 |
| 10% | Trung vị trượt | 0,0167 | 0,0394 | 0,6801 | 100,00% | 57 | 57 |
| 10% | Iterative | 0,0351 | 0,0402 | 0,6958 | 100,00% | 57 | 57 |
| 10% | KNN | 0,0480 | 0,0654 | 0,1905 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,0020 | **0,0074** | 0,9840 | 100,00% | 114 | 114 |
| 20% | Theo năm | 0,0026 | 0,0131 | 0,9497 | 100,00% | 114 | 114 |
| 20% | LOCF | 0,0026 | 0,0131 | 0,9497 | 100,00% | 114 | 114 |
| 20% | Kalman | 0,0068 | 0,0148 | 0,9501 | 100,00% | 114 | 114 |
| 20% | PGAIN | 0,0172 | 0,0248 | 0,8869 | 100,00% | 114 | 114 |
| 20% | GAN | 0,0180 | 0,0260 | 0,8792 | 100,00% | 114 | 114 |
| 20% | GAIN | 0,0188 | 0,0295 | 0,8438 | 100,00% | 114 | 114 |
| 20% | Trung bình mũ | 0,0190 | 0,0329 | 0,8041 | 100,00% | 114 | 114 |
| 20% | Trung vị trượt | 0,0158 | 0,0384 | 0,7309 | 100,00% | 114 | 114 |
| 20% | Iterative | 0,0356 | 0,0430 | 0,6718 | 99,12% | 113 | 114 |
| 20% | KNN | 0,0535 | 0,0705 | 0,1145 | 99,12% | 113 | 114 |
| 30% | Theo năm | 0,0017 | **0,0106** | 0,9679 | 99,43% | 173 | 174 |
| 30% | LOCF | 0,0017 | **0,0106** | 0,9679 | 99,43% | 173 | 174 |
| 30% | Nội suy tuyến tính | 0,0026 | 0,0110 | 0,9755 | 99,43% | 173 | 174 |
| 30% | Kalman | 0,0068 | 0,0133 | 0,9631 | 99,43% | 173 | 174 |
| 30% | PGAIN | 0,0170 | 0,0251 | 0,8884 | 100,00% | 174 | 174 |
| 30% | GAN | 0,0189 | 0,0263 | 0,8766 | 100,00% | 174 | 174 |
| 30% | GAIN | 0,0188 | 0,0286 | 0,8553 | 100,00% | 174 | 174 |
| 30% | Trung bình mũ | 0,0178 | 0,0310 | 0,8199 | 99,43% | 173 | 174 |
| 30% | Trung vị trượt | 0,0124 | 0,0326 | 0,7983 | 99,43% | 173 | 174 |
| 30% | Iterative | 0,0389 | 0,0463 | 0,6180 | 99,43% | 173 | 174 |
| 30% | KNN | 0,0500 | 0,0683 | 0,1759 | 99,43% | 173 | 174 |

</details>

<details>
<summary>Độ đục (FNU) · Theo đoạn · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Trung bình mũ | 0,0642 | **0,0782** | -0,1551 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,0617 | 0,0855 | -0,1041 | 100,00% | 30 | 30 |
| 5% | Nội suy tuyến tính | 0,0716 | 0,0940 | -0,0722 | 100,00% | 30 | 30 |
| 5% | Theo năm | 0,0700 | 0,0942 | -0,6331 | 100,00% | 30 | 30 |
| 5% | LOCF | 0,0700 | 0,0942 | -0,6331 | 100,00% | 30 | 30 |
| 5% | GAIN | 0,1690 | 0,1853 | -13,1641 | 100,00% | 30 | 30 |
| 5% | GAN | 0,1721 | 0,1871 | -13,2211 | 100,00% | 30 | 30 |
| 5% | PGAIN | 0,1832 | 0,1944 | -13,1633 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,1788 | 0,2070 | -11,4470 | 100,00% | 30 | 30 |
| 5% | KNN | 0,3354 | 0,3759 | -36,3618 | 100,00% | 30 | 30 |
| 5% | Iterative | 0,3879 | 0,4110 | -47,8525 | 100,00% | 30 | 30 |
| 10% | Nội suy tuyến tính | 0,1121 | **0,1495** | -1,8493 | 100,00% | 57 | 57 |
| 10% | Trung bình mũ | 0,1642 | 0,1953 | -2,1035 | 77,19% | 44 | 57 |
| 10% | Trung vị trượt | 0,1408 | 0,2038 | -3,7649 | 77,19% | 44 | 57 |
| 10% | GAN | 0,2590 | 0,2891 | -5,3078 | 100,00% | 57 | 57 |
| 10% | PGAIN | 0,2618 | 0,2921 | -5,4004 | 100,00% | 57 | 57 |
| 10% | GAIN | 0,2613 | 0,2921 | -5,5105 | 100,00% | 57 | 57 |
| 10% | Theo năm | 0,2825 | 0,3465 | -11,7608 | 100,00% | 57 | 57 |
| 10% | LOCF | 0,2825 | 0,3465 | -11,7608 | 100,00% | 57 | 57 |
| 10% | Kalman | 0,3777 | 0,4204 | -12,9301 | 100,00% | 57 | 57 |
| 10% | KNN | 0,5450 | 0,5620 | -24,3883 | 100,00% | 57 | 57 |
| 10% | Iterative | 0,5737 | 0,5881 | -26,5183 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,1129 | **0,1520** | -0,4924 | 90,35% | 103 | 114 |
| 20% | Trung vị trượt | 0,1417 | 0,1850 | -0,4189 | 57,02% | 65 | 114 |
| 20% | Trung bình mũ | 0,1509 | 0,1966 | -0,6110 | 57,02% | 65 | 114 |
| 20% | Theo năm | 0,1833 | 0,2444 | -1,6348 | 100,00% | 114 | 114 |
| 20% | LOCF | 0,1833 | 0,2444 | -1,6348 | 100,00% | 114 | 114 |
| 20% | GAIN | 0,2225 | 0,2608 | -2,0128 | 100,00% | 114 | 114 |
| 20% | GAN | 0,2243 | 0,2626 | -2,0521 | 100,00% | 114 | 114 |
| 20% | PGAIN | 0,2339 | 0,2744 | -2,3647 | 100,00% | 114 | 114 |
| 20% | Kalman | 0,2999 | 0,3484 | -4,6400 | 100,00% | 114 | 114 |
| 20% | Iterative | 0,3647 | 0,3994 | -6,3820 | 100,00% | 114 | 114 |
| 20% | KNN | 0,3654 | 0,4007 | -6,7974 | 100,00% | 114 | 114 |
| 30% | Nội suy tuyến tính | 0,0878 | **0,1149** | 0,1580 | 78,95% | 135 | 171 |
| 30% | Trung vị trượt | 0,0960 | 0,1343 | 0,7581 | 37,43% | 64 | 171 |
| 30% | Trung bình mũ | 0,1121 | 0,1374 | 0,7427 | 37,43% | 64 | 171 |
| 30% | GAIN | 0,2349 | 0,2909 | -0,3876 | 100,00% | 171 | 171 |
| 30% | GAN | 0,2383 | 0,2929 | -0,4221 | 100,00% | 171 | 171 |
| 30% | PGAIN | 0,2435 | 0,2968 | -0,4852 | 100,00% | 171 | 171 |
| 30% | Theo năm | 0,2637 | 0,3313 | -0,8015 | 100,00% | 171 | 171 |
| 30% | LOCF | 0,2637 | 0,3313 | -0,8015 | 100,00% | 171 | 171 |
| 30% | Kalman | 0,3728 | 0,4426 | -1,4560 | 100,00% | 171 | 171 |
| 30% | Iterative | 0,4144 | 0,4746 | -2,0376 | 100,00% | 171 | 171 |
| 30% | KNN | 0,4048 | 0,4790 | -1,7169 | 100,00% | 171 | 171 |

</details>

<details>
<summary>Độ đục (FNU) · Ngẫu nhiên · Validation · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0900 | **0,1304** | 0,7167 | 100,00% | 30 | 30 |
| 5% | Trung bình mũ | 0,0909 | 0,1328 | 0,7052 | 100,00% | 30 | 30 |
| 5% | Trung vị trượt | 0,0883 | 0,1352 | 0,7068 | 100,00% | 30 | 30 |
| 5% | Theo năm | 0,1033 | 0,1603 | 0,5884 | 100,00% | 30 | 30 |
| 5% | LOCF | 0,1033 | 0,1603 | 0,5884 | 100,00% | 30 | 30 |
| 5% | Kalman | 0,1227 | 0,1726 | 0,5115 | 100,00% | 30 | 30 |
| 5% | GAIN | 0,1876 | 0,2595 | 0,1824 | 100,00% | 30 | 30 |
| 5% | GAN | 0,1884 | 0,2604 | 0,1738 | 100,00% | 30 | 30 |
| 5% | PGAIN | 0,2006 | 0,2701 | 0,0895 | 100,00% | 30 | 30 |
| 5% | KNN | 0,3765 | 0,4774 | -1,7926 | 100,00% | 30 | 30 |
| 5% | Iterative | 0,4460 | 0,5310 | -2,4692 | 100,00% | 30 | 30 |
| 10% | Trung bình mũ | 0,0786 | **0,0976** | 0,8830 | 100,00% | 57 | 57 |
| 10% | Trung vị trượt | 0,0798 | 0,1066 | 0,8624 | 100,00% | 57 | 57 |
| 10% | Nội suy tuyến tính | 0,0886 | 0,1187 | 0,8125 | 100,00% | 57 | 57 |
| 10% | Kalman | 0,1172 | 0,1432 | 0,7463 | 100,00% | 57 | 57 |
| 10% | LOCF | 0,1070 | 0,1507 | 0,7211 | 100,00% | 57 | 57 |
| 10% | Theo năm | 0,1070 | 0,1507 | 0,7211 | 100,00% | 57 | 57 |
| 10% | GAIN | 0,1710 | 0,2326 | 0,3497 | 100,00% | 57 | 57 |
| 10% | GAN | 0,1750 | 0,2348 | 0,3370 | 100,00% | 57 | 57 |
| 10% | PGAIN | 0,1826 | 0,2389 | 0,3118 | 100,00% | 57 | 57 |
| 10% | KNN | 0,3811 | 0,4587 | -1,5506 | 100,00% | 57 | 57 |
| 10% | Iterative | 0,4294 | 0,4950 | -1,9634 | 100,00% | 57 | 57 |
| 20% | Nội suy tuyến tính | 0,0863 | **0,1191** | 0,8418 | 99,12% | 113 | 114 |
| 20% | Trung bình mũ | 0,0928 | 0,1343 | 0,8020 | 100,00% | 114 | 114 |
| 20% | Trung vị trượt | 0,0925 | 0,1409 | 0,7832 | 100,00% | 114 | 114 |
| 20% | Theo năm | 0,1026 | 0,1426 | 0,7793 | 100,00% | 114 | 114 |
| 20% | LOCF | 0,1026 | 0,1426 | 0,7793 | 100,00% | 114 | 114 |
| 20% | Kalman | 0,1134 | 0,1494 | 0,7597 | 100,00% | 114 | 114 |
| 20% | GAIN | 0,1607 | 0,2247 | 0,4585 | 100,00% | 114 | 114 |
| 20% | GAN | 0,1627 | 0,2261 | 0,4515 | 100,00% | 114 | 114 |
| 20% | PGAIN | 0,1706 | 0,2290 | 0,4369 | 100,00% | 114 | 114 |
| 20% | KNN | 0,3598 | 0,4481 | -1,2070 | 99,12% | 113 | 114 |
| 20% | Iterative | 0,4007 | 0,4727 | -1,4476 | 99,12% | 113 | 114 |
| 30% | Nội suy tuyến tính | 0,0822 | **0,1223** | 0,8324 | 98,25% | 168 | 171 |
| 30% | Trung vị trượt | 0,0842 | 0,1293 | 0,8131 | 98,25% | 168 | 171 |
| 30% | LOCF | 0,0880 | 0,1333 | 0,8015 | 98,25% | 168 | 171 |
| 30% | Theo năm | 0,0880 | 0,1333 | 0,8015 | 98,25% | 168 | 171 |
| 30% | Trung bình mũ | 0,0931 | 0,1340 | 0,7993 | 98,25% | 168 | 171 |
| 30% | Kalman | 0,1302 | 0,1829 | 0,6261 | 98,25% | 168 | 171 |
| 30% | GAIN | 0,1716 | 0,2380 | 0,3838 | 100,00% | 171 | 171 |
| 30% | GAN | 0,1750 | 0,2400 | 0,3735 | 100,00% | 171 | 171 |
| 30% | PGAIN | 0,1771 | 0,2425 | 0,3602 | 100,00% | 171 | 171 |
| 30% | KNN | 0,3660 | 0,4567 | -1,2469 | 99,42% | 170 | 171 |
| 30% | Iterative | 0,4058 | 0,4825 | -1,5096 | 99,42% | 170 | 171 |

</details>

#### USGS-06893100 · Test

<details>
<summary>DO (mg/L) · Theo đoạn · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0336 | **0,0391** | 0,9280 | 100,00% | 42 | 42 |
| 5% | Theo năm | 0,2786 | 0,3387 | -1,7283 | 100,00% | 42 | 42 |
| 5% | LOCF | 0,2786 | 0,3387 | -1,7283 | 100,00% | 42 | 42 |
| 5% | Kalman | 0,3271 | 0,3944 | -3,6487 | 100,00% | 42 | 42 |
| 5% | Trung vị trượt | 0,3775 | 0,4186 | -4,2991 | 85,71% | 36 | 42 |
| 5% | Trung bình mũ | 0,4502 | 0,5082 | -6,8521 | 85,71% | 36 | 42 |
| 5% | Iterative | 0,8126 | 0,8726 | -60,4804 | 100,00% | 42 | 42 |
| 5% | GAN | 0,8833 | 0,9648 | -99,8720 | 100,00% | 42 | 42 |
| 5% | GAIN | 1,0844 | 1,1428 | -118,3021 | 100,00% | 42 | 42 |
| 5% | PGAIN | 1,1701 | 1,2686 | -171,9518 | 100,00% | 42 | 42 |
| 5% | KNN | 1,5563 | 1,5860 | -277,2792 | 100,00% | 42 | 42 |
| 10% | Nội suy tuyến tính | 0,0966 | **0,1121** | 0,9689 | 100,00% | 87 | 87 |
| 10% | Trung vị trượt | 0,3940 | 0,4574 | -0,6603 | 65,52% | 57 | 87 |
| 10% | Trung bình mũ | 0,4805 | 0,5588 | -1,0333 | 65,52% | 57 | 87 |
| 10% | GAN | 0,4762 | 0,5927 | 0,6708 | 100,00% | 87 | 87 |
| 10% | GAIN | 0,5556 | 0,6585 | 0,6041 | 100,00% | 87 | 87 |
| 10% | Theo năm | 0,5529 | 0,6796 | -0,1448 | 100,00% | 87 | 87 |
| 10% | LOCF | 0,5529 | 0,6796 | -0,1448 | 100,00% | 87 | 87 |
| 10% | PGAIN | 0,5557 | 0,6886 | 0,5799 | 100,00% | 87 | 87 |
| 10% | Kalman | 0,5634 | 0,6948 | -0,0654 | 100,00% | 87 | 87 |
| 10% | Iterative | 0,8404 | 1,0617 | 0,1748 | 100,00% | 87 | 87 |
| 10% | KNN | 1,2801 | 1,4423 | -1,2418 | 100,00% | 87 | 87 |
| 20% | Nội suy tuyến tính | 0,2812 | **0,3327** | 0,8676 | 100,00% | 174 | 174 |
| 20% | Trung vị trượt | 0,3447 | 0,4029 | -4,2286 | 45,40% | 79 | 174 |
| 20% | Trung bình mũ | 0,4586 | 0,5429 | -11,6153 | 45,40% | 79 | 174 |
| 20% | GAN | 0,6187 | 0,7284 | 0,6232 | 100,00% | 174 | 174 |
| 20% | Kalman | 0,6191 | 0,7849 | 0,2641 | 100,00% | 174 | 174 |
| 20% | GAIN | 0,7018 | 0,7885 | 0,5537 | 100,00% | 174 | 174 |
| 20% | PGAIN | 0,6963 | 0,8293 | 0,5393 | 100,00% | 174 | 174 |
| 20% | Theo năm | 0,7236 | 0,9023 | 0,1119 | 100,00% | 174 | 174 |
| 20% | LOCF | 0,7236 | 0,9023 | 0,1119 | 100,00% | 174 | 174 |
| 20% | Iterative | 1,2715 | 1,4284 | -0,3443 | 100,00% | 174 | 174 |
| 20% | KNN | 1,6548 | 1,9404 | -1,4608 | 100,00% | 174 | 174 |
| 30% | Trung vị trượt | 0,4147 | **0,4622** | 0,8836 | 34,88% | 90 | 258 |
| 30% | Trung bình mũ | 0,5238 | 0,6019 | 0,8041 | 34,88% | 90 | 258 |
| 30% | GAN | 0,5490 | 0,6753 | 0,6282 | 100,00% | 258 | 258 |
| 30% | Kalman | 0,5789 | 0,6985 | 0,5519 | 100,00% | 258 | 258 |
| 30% | PGAIN | 0,5870 | 0,7557 | 0,5310 | 100,00% | 258 | 258 |
| 30% | Nội suy tuyến tính | 0,6082 | 0,7881 | 0,3470 | 100,00% | 258 | 258 |
| 30% | GAIN | 0,6541 | 0,7898 | 0,4873 | 100,00% | 258 | 258 |
| 30% | Iterative | 1,0131 | 1,1459 | -0,1257 | 100,00% | 258 | 258 |
| 30% | KNN | 1,1364 | 1,4224 | -0,7004 | 100,00% | 258 | 258 |
| 30% | Theo năm | 1,6124 | 1,9877 | -2,3231 | 100,00% | 258 | 258 |
| 30% | LOCF | 1,6124 | 1,9877 | -2,3231 | 100,00% | 258 | 258 |

</details>

<details>
<summary>DO (mg/L) · Ngẫu nhiên · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0298 | **0,0401** | 0,9989 | 100,00% | 42 | 42 |
| 5% | Theo năm | 0,0500 | 0,0763 | 0,9955 | 100,00% | 42 | 42 |
| 5% | LOCF | 0,0500 | 0,0763 | 0,9955 | 100,00% | 42 | 42 |
| 5% | Kalman | 0,0550 | 0,0793 | 0,9952 | 100,00% | 42 | 42 |
| 5% | Trung vị trượt | 0,2738 | 0,3460 | 0,9034 | 100,00% | 42 | 42 |
| 5% | Trung bình mũ | 0,2854 | 0,3548 | 0,9015 | 100,00% | 42 | 42 |
| 5% | GAN | 0,5059 | 0,6484 | 0,7711 | 100,00% | 42 | 42 |
| 5% | GAIN | 0,7318 | 0,8355 | 0,6032 | 100,00% | 42 | 42 |
| 5% | PGAIN | 0,6512 | 0,8613 | 0,5978 | 100,00% | 42 | 42 |
| 5% | Iterative | 0,7078 | 0,8682 | 0,5341 | 100,00% | 42 | 42 |
| 5% | KNN | 1,0620 | 1,3325 | 0,0034 | 100,00% | 42 | 42 |
| 10% | Nội suy tuyến tính | 0,0297 | **0,0401** | 0,9991 | 100,00% | 87 | 87 |
| 10% | Theo năm | 0,0552 | 0,0827 | 0,9964 | 100,00% | 87 | 87 |
| 10% | LOCF | 0,0552 | 0,0827 | 0,9964 | 100,00% | 87 | 87 |
| 10% | Kalman | 0,0611 | 0,0866 | 0,9961 | 100,00% | 87 | 87 |
| 10% | Trung vị trượt | 0,2902 | 0,3621 | 0,9307 | 100,00% | 87 | 87 |
| 10% | Trung bình mũ | 0,3216 | 0,3880 | 0,9187 | 100,00% | 87 | 87 |
| 10% | GAN | 0,4894 | 0,6677 | 0,7723 | 100,00% | 87 | 87 |
| 10% | GAIN | 0,6843 | 0,8135 | 0,6595 | 100,00% | 87 | 87 |
| 10% | PGAIN | 0,6310 | 0,8790 | 0,6064 | 100,00% | 87 | 87 |
| 10% | Iterative | 0,9024 | 1,0931 | 0,3289 | 100,00% | 87 | 87 |
| 10% | KNN | 1,0125 | 1,2816 | 0,1470 | 100,00% | 87 | 87 |
| 20% | Nội suy tuyến tính | 0,0312 | **0,0406** | 0,9993 | 99,43% | 173 | 174 |
| 20% | Theo năm | 0,0595 | 0,0883 | 0,9965 | 99,43% | 173 | 174 |
| 20% | LOCF | 0,0595 | 0,0883 | 0,9965 | 99,43% | 173 | 174 |
| 20% | Kalman | 0,0645 | 0,0913 | 0,9963 | 99,43% | 173 | 174 |
| 20% | Trung vị trượt | 0,2583 | 0,3270 | 0,9521 | 99,43% | 173 | 174 |
| 20% | Trung bình mũ | 0,2908 | 0,3645 | 0,9404 | 99,43% | 173 | 174 |
| 20% | GAN | 0,5148 | 0,7348 | 0,7576 | 100,00% | 174 | 174 |
| 20% | GAIN | 0,6932 | 0,8627 | 0,6660 | 100,00% | 174 | 174 |
| 20% | PGAIN | 0,6658 | 0,9455 | 0,5998 | 100,00% | 174 | 174 |
| 20% | Iterative | 1,0510 | 1,2881 | 0,2633 | 100,00% | 174 | 174 |
| 20% | KNN | 1,2649 | 1,6093 | -0,1535 | 100,00% | 174 | 174 |
| 30% | Nội suy tuyến tính | 0,0298 | **0,0393** | 0,9993 | 99,22% | 256 | 258 |
| 30% | Theo năm | 0,0685 | 0,0985 | 0,9955 | 99,61% | 257 | 258 |
| 30% | LOCF | 0,0685 | 0,0985 | 0,9955 | 99,61% | 257 | 258 |
| 30% | Kalman | 0,0748 | 0,1031 | 0,9951 | 99,61% | 257 | 258 |
| 30% | Trung vị trượt | 0,2912 | 0,3661 | 0,9406 | 99,61% | 257 | 258 |
| 30% | Trung bình mũ | 0,3675 | 0,4499 | 0,9103 | 99,61% | 257 | 258 |
| 30% | GAN | 0,4847 | 0,7085 | 0,7786 | 100,00% | 258 | 258 |
| 30% | GAIN | 0,6195 | 0,8070 | 0,7129 | 100,00% | 258 | 258 |
| 30% | PGAIN | 0,6235 | 0,9115 | 0,6333 | 100,00% | 258 | 258 |
| 30% | Iterative | 1,1208 | 1,4085 | 0,1255 | 99,61% | 257 | 258 |
| 30% | KNN | 1,3093 | 1,6884 | -0,2511 | 99,61% | 257 | 258 |

</details>

<details>
<summary>Nhiệt độ (°C) · Theo đoạn · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0374 | **0,0451** | 0,8662 | 100,00% | 42 | 42 |
| 5% | Kalman | 0,0524 | 0,0746 | 0,6353 | 100,00% | 42 | 42 |
| 5% | Trung vị trượt | 0,0702 | 0,0907 | 0,4722 | 100,00% | 42 | 42 |
| 5% | Trung bình mũ | 0,0898 | 0,1001 | 0,3425 | 100,00% | 42 | 42 |
| 5% | LOCF | 0,0738 | 0,1221 | 0,0044 | 100,00% | 42 | 42 |
| 5% | Theo năm | 0,0738 | 0,1221 | 0,0044 | 100,00% | 42 | 42 |
| 5% | GAN | 1,2478 | 1,2519 | -111,0410 | 100,00% | 42 | 42 |
| 5% | PGAIN | 1,4219 | 1,4295 | -140,4168 | 100,00% | 42 | 42 |
| 5% | GAIN | 1,5190 | 1,5247 | -168,1669 | 100,00% | 42 | 42 |
| 5% | KNN | 4,7667 | 4,8151 | -1.675,9231 | 100,00% | 42 | 42 |
| 5% | Iterative | 5,9458 | 5,9615 | -2.626,2542 | 100,00% | 42 | 42 |
| 10% | Nội suy tuyến tính | 0,0508 | **0,0633** | 0,8798 | 100,00% | 87 | 87 |
| 10% | Kalman | 0,1251 | 0,1721 | -0,2207 | 100,00% | 87 | 87 |
| 10% | Theo năm | 0,2046 | 0,2570 | -0,5629 | 100,00% | 87 | 87 |
| 10% | LOCF | 0,2046 | 0,2570 | -0,5629 | 100,00% | 87 | 87 |
| 10% | Trung vị trượt | 0,2139 | 0,2777 | -0,5780 | 75,86% | 66 | 87 |
| 10% | Trung bình mũ | 0,2403 | 0,3047 | 0,1126 | 75,86% | 66 | 87 |
| 10% | GAN | 1,1271 | 1,1843 | -114,2369 | 100,00% | 87 | 87 |
| 10% | PGAIN | 1,3278 | 1,3622 | -123,8473 | 100,00% | 87 | 87 |
| 10% | GAIN | 1,3796 | 1,4427 | -172,4166 | 100,00% | 87 | 87 |
| 10% | KNN | 4,1671 | 4,4201 | -1.306,0758 | 100,00% | 87 | 87 |
| 10% | Iterative | 4,9412 | 5,1931 | -2.451,4280 | 100,00% | 87 | 87 |
| 20% | Nội suy tuyến tính | 0,1351 | **0,1637** | 0,8657 | 100,00% | 174 | 174 |
| 20% | Kalman | 0,2263 | 0,2928 | 0,4728 | 100,00% | 174 | 174 |
| 20% | Trung vị trượt | 0,2146 | 0,2960 | 0,5126 | 54,60% | 95 | 174 |
| 20% | Theo năm | 0,2506 | 0,3094 | 0,4777 | 100,00% | 174 | 174 |
| 20% | LOCF | 0,2506 | 0,3094 | 0,4777 | 100,00% | 174 | 174 |
| 20% | Trung bình mũ | 0,2375 | 0,3264 | 0,4500 | 54,60% | 95 | 174 |
| 20% | GAN | 0,9720 | 1,0213 | -3,7054 | 100,00% | 174 | 174 |
| 20% | GAIN | 1,1567 | 1,2160 | -5,7201 | 100,00% | 174 | 174 |
| 20% | PGAIN | 1,2234 | 1,2513 | -6,4767 | 100,00% | 174 | 174 |
| 20% | Iterative | 4,6986 | 4,9326 | -102,8185 | 100,00% | 174 | 174 |
| 20% | KNN | 5,0225 | 5,2944 | -134,9683 | 100,00% | 174 | 174 |
| 30% | Nội suy tuyến tính | 0,1615 | **0,2112** | 0,7396 | 100,00% | 258 | 258 |
| 30% | Trung vị trượt | 0,1709 | 0,2606 | 0,1274 | 45,74% | 118 | 258 |
| 30% | Kalman | 0,2002 | 0,2921 | 0,4735 | 100,00% | 258 | 258 |
| 30% | Trung bình mũ | 0,2237 | 0,3114 | 0,1090 | 45,74% | 118 | 258 |
| 30% | LOCF | 0,3074 | 0,4151 | -0,1311 | 100,00% | 258 | 258 |
| 30% | Theo năm | 0,3074 | 0,4151 | -0,1311 | 100,00% | 258 | 258 |
| 30% | GAN | 1,0368 | 1,0798 | -5,6718 | 100,00% | 258 | 258 |
| 30% | PGAIN | 1,2631 | 1,3019 | -8,5349 | 100,00% | 258 | 258 |
| 30% | GAIN | 1,2781 | 1,3183 | -8,9980 | 100,00% | 258 | 258 |
| 30% | KNN | 4,5749 | 4,8038 | -131,8581 | 100,00% | 258 | 258 |
| 30% | Iterative | 5,1730 | 5,4246 | -178,5356 | 100,00% | 258 | 258 |

</details>

<details>
<summary>Nhiệt độ (°C) · Ngẫu nhiên · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0167 | **0,0288** | 0,9992 | 100,00% | 42 | 42 |
| 5% | Theo năm | 0,0381 | 0,0615 | 0,9966 | 100,00% | 42 | 42 |
| 5% | LOCF | 0,0381 | 0,0615 | 0,9966 | 100,00% | 42 | 42 |
| 5% | Kalman | 0,0416 | 0,0639 | 0,9963 | 100,00% | 42 | 42 |
| 5% | Trung bình mũ | 0,1888 | 0,2568 | 0,9414 | 100,00% | 42 | 42 |
| 5% | Trung vị trượt | 0,1893 | 0,2582 | 0,9411 | 100,00% | 42 | 42 |
| 5% | GAN | 1,1201 | 1,1692 | -0,3843 | 100,00% | 42 | 42 |
| 5% | PGAIN | 1,3847 | 1,4158 | -1,0130 | 100,00% | 42 | 42 |
| 5% | GAIN | 1,3867 | 1,4539 | -1,1459 | 100,00% | 42 | 42 |
| 5% | KNN | 3,8696 | 4,1673 | -16,4348 | 100,00% | 42 | 42 |
| 5% | Iterative | 4,9171 | 5,1478 | -25,8711 | 100,00% | 42 | 42 |
| 10% | Nội suy tuyến tính | 0,0195 | **0,0313** | 0,9994 | 100,00% | 87 | 87 |
| 10% | Theo năm | 0,0471 | 0,0733 | 0,9967 | 100,00% | 87 | 87 |
| 10% | LOCF | 0,0471 | 0,0733 | 0,9967 | 100,00% | 87 | 87 |
| 10% | Kalman | 0,0513 | 0,0768 | 0,9964 | 100,00% | 87 | 87 |
| 10% | Trung vị trượt | 0,2241 | 0,2902 | 0,9468 | 100,00% | 87 | 87 |
| 10% | Trung bình mũ | 0,2369 | 0,3136 | 0,9391 | 100,00% | 87 | 87 |
| 10% | GAN | 1,0730 | 1,1249 | 0,1520 | 100,00% | 87 | 87 |
| 10% | GAIN | 1,2936 | 1,3713 | -0,2720 | 100,00% | 87 | 87 |
| 10% | PGAIN | 1,3652 | 1,4009 | -0,3092 | 100,00% | 87 | 87 |
| 10% | KNN | 3,6625 | 3,9714 | -9,8128 | 100,00% | 87 | 87 |
| 10% | Iterative | 4,6258 | 4,8722 | -15,0144 | 100,00% | 87 | 87 |
| 20% | Nội suy tuyến tính | 0,0239 | **0,0346** | 0,9992 | 100,00% | 174 | 174 |
| 20% | Theo năm | 0,0408 | 0,0740 | 0,9964 | 100,00% | 174 | 174 |
| 20% | LOCF | 0,0408 | 0,0740 | 0,9964 | 100,00% | 174 | 174 |
| 20% | Kalman | 0,0440 | 0,0772 | 0,9961 | 100,00% | 174 | 174 |
| 20% | Trung vị trượt | 0,1897 | 0,2607 | 0,9557 | 100,00% | 174 | 174 |
| 20% | Trung bình mũ | 0,2231 | 0,3071 | 0,9386 | 100,00% | 174 | 174 |
| 20% | GAN | 0,9850 | 1,0498 | 0,2398 | 100,00% | 174 | 174 |
| 20% | GAIN | 1,1917 | 1,2811 | -0,1315 | 100,00% | 174 | 174 |
| 20% | PGAIN | 1,2685 | 1,3322 | -0,2216 | 100,00% | 174 | 174 |
| 20% | KNN | 3,6654 | 4,0515 | -10,4861 | 100,00% | 174 | 174 |
| 20% | Iterative | 4,4162 | 4,8334 | -15,2755 | 100,00% | 174 | 174 |
| 30% | Nội suy tuyến tính | 0,0213 | **0,0321** | 0,9993 | 99,22% | 256 | 258 |
| 30% | Theo năm | 0,0479 | 0,0811 | 0,9955 | 99,61% | 257 | 258 |
| 30% | LOCF | 0,0479 | 0,0811 | 0,9955 | 99,61% | 257 | 258 |
| 30% | Kalman | 0,0512 | 0,0840 | 0,9952 | 99,61% | 257 | 258 |
| 30% | Trung vị trượt | 0,1893 | 0,2626 | 0,9531 | 99,61% | 257 | 258 |
| 30% | Trung bình mũ | 0,2293 | 0,3218 | 0,9315 | 99,61% | 257 | 258 |
| 30% | GAN | 0,9472 | 1,0106 | 0,3479 | 100,00% | 258 | 258 |
| 30% | GAIN | 1,1177 | 1,1986 | 0,0831 | 100,00% | 258 | 258 |
| 30% | PGAIN | 1,2306 | 1,2910 | -0,0624 | 100,00% | 258 | 258 |
| 30% | KNN | 3,8636 | 4,3102 | -10,7859 | 99,61% | 257 | 258 |
| 30% | Iterative | 4,2203 | 4,6384 | -12,5914 | 99,61% | 257 | 258 |

</details>

<details>
<summary>Độ dẫn điện (µS/cm ở 25 °C) · Theo đoạn · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,4482 | **0,5545** | 0,0798 | 100,00% | 42 | 42 |
| 5% | Kalman | 1,3502 | 1,5235 | -5,2362 | 100,00% | 42 | 42 |
| 5% | Trung vị trượt | 2,0108 | 2,1484 | -9,1956 | 85,71% | 36 | 42 |
| 5% | Theo năm | 1,8095 | 2,1990 | -9,3167 | 100,00% | 42 | 42 |
| 5% | LOCF | 1,8095 | 2,1990 | -9,3167 | 100,00% | 42 | 42 |
| 5% | Trung bình mũ | 2,6541 | 2,7845 | -19,3248 | 85,71% | 36 | 42 |
| 5% | GAN | 14,0670 | 14,0874 | -602,5007 | 100,00% | 42 | 42 |
| 5% | GAIN | 18,4953 | 18,5109 | -1.052,8530 | 100,00% | 42 | 42 |
| 5% | PGAIN | 22,6166 | 22,6483 | -1.209,6470 | 100,00% | 42 | 42 |
| 5% | KNN | 57,2496 | 57,2736 | -7.905,4248 | 100,00% | 42 | 42 |
| 5% | Iterative | 64,6153 | 64,6550 | -9.552,8466 | 100,00% | 42 | 42 |
| 10% | Nội suy tuyến tính | 0,5901 | **0,7074** | 0,9744 | 87,36% | 76 | 87 |
| 10% | Kalman | 1,9675 | 2,7651 | 0,6178 | 94,25% | 82 | 87 |
| 10% | Trung vị trượt | 2,2643 | 2,9264 | 0,6074 | 87,36% | 76 | 87 |
| 10% | Theo năm | 2,0134 | 3,0064 | 0,5437 | 94,25% | 82 | 87 |
| 10% | LOCF | 2,0134 | 3,0064 | 0,5437 | 94,25% | 82 | 87 |
| 10% | Trung bình mũ | 2,7606 | 3,4602 | 0,4620 | 87,36% | 76 | 87 |
| 10% | GAN | 16,8391 | 18,3711 | -17,2051 | 100,00% | 87 | 87 |
| 10% | GAIN | 21,0585 | 22,2111 | -25,4110 | 100,00% | 87 | 87 |
| 10% | PGAIN | 24,1845 | 25,3967 | -33,1960 | 100,00% | 87 | 87 |
| 10% | KNN | 55,4260 | 57,1164 | -193,7254 | 100,00% | 87 | 87 |
| 10% | Iterative | 58,7402 | 59,2210 | -193,2297 | 100,00% | 87 | 87 |
| 20% | Nội suy tuyến tính | 1,2062 | **1,4179** | 0,6822 | 100,00% | 174 | 174 |
| 20% | Trung vị trượt | 1,6350 | 1,9942 | -0,0039 | 44,25% | 77 | 174 |
| 20% | Kalman | 1,7265 | 2,2221 | -0,2076 | 100,00% | 174 | 174 |
| 20% | Trung bình mũ | 1,9970 | 2,3573 | -0,3330 | 44,25% | 77 | 174 |
| 20% | LOCF | 3,0115 | 4,0306 | -2,6021 | 100,00% | 174 | 174 |
| 20% | Theo năm | 3,0115 | 4,0306 | -2,6021 | 100,00% | 174 | 174 |
| 20% | GAN | 13,2429 | 13,8678 | -29,1267 | 100,00% | 174 | 174 |
| 20% | GAIN | 16,0501 | 16,6139 | -43,4911 | 100,00% | 174 | 174 |
| 20% | PGAIN | 20,8380 | 21,1304 | -67,2563 | 100,00% | 174 | 174 |
| 20% | KNN | 60,5188 | 61,5945 | -553,9852 | 100,00% | 174 | 174 |
| 20% | Iterative | 62,4495 | 62,9033 | -596,9959 | 100,00% | 174 | 174 |
| 30% | Trung vị trượt | 1,9632 | **2,4919** | 0,4897 | 37,21% | 96 | 258 |
| 30% | Trung bình mũ | 2,2930 | 2,8360 | 0,2814 | 37,21% | 96 | 258 |
| 30% | Nội suy tuyến tính | 2,2042 | 2,9597 | 0,1768 | 100,00% | 258 | 258 |
| 30% | Kalman | 3,8562 | 4,9323 | -1,9314 | 100,00% | 258 | 258 |
| 30% | LOCF | 4,6279 | 5,8405 | -2,0142 | 100,00% | 258 | 258 |
| 30% | Theo năm | 4,6279 | 5,8405 | -2,0142 | 100,00% | 258 | 258 |
| 30% | GAN | 14,3286 | 15,1618 | -19,7875 | 100,00% | 258 | 258 |
| 30% | GAIN | 17,9546 | 18,8682 | -31,6373 | 100,00% | 258 | 258 |
| 30% | PGAIN | 21,6034 | 22,0203 | -39,9613 | 100,00% | 258 | 258 |
| 30% | KNN | 54,4873 | 55,5296 | -244,0865 | 100,00% | 258 | 258 |
| 30% | Iterative | 62,0917 | 62,7051 | -326,4774 | 100,00% | 258 | 258 |

</details>

<details>
<summary>Độ dẫn điện (µS/cm ở 25 °C) · Ngẫu nhiên · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,2738 | **0,3856** | 0,9955 | 100,00% | 42 | 42 |
| 5% | Theo năm | 0,2381 | 0,4616 | 0,9928 | 100,00% | 42 | 42 |
| 5% | LOCF | 0,2381 | 0,4616 | 0,9928 | 100,00% | 42 | 42 |
| 5% | Kalman | 0,3937 | 0,5542 | 0,9900 | 100,00% | 42 | 42 |
| 5% | Trung bình mũ | 1,4746 | 1,7797 | 0,9042 | 100,00% | 42 | 42 |
| 5% | Trung vị trượt | 1,4167 | 1,8563 | 0,8951 | 100,00% | 42 | 42 |
| 5% | GAN | 13,8999 | 14,2840 | -5,1638 | 100,00% | 42 | 42 |
| 5% | GAIN | 18,7778 | 19,1010 | -10,0209 | 100,00% | 42 | 42 |
| 5% | PGAIN | 21,1788 | 21,3315 | -12,7170 | 100,00% | 42 | 42 |
| 5% | KNN | 51,6702 | 52,7659 | -82,9557 | 100,00% | 42 | 42 |
| 5% | Iterative | 65,9260 | 66,3858 | -131,8505 | 100,00% | 42 | 42 |
| 10% | Nội suy tuyến tính | 0,2367 | **0,3568** | 0,9953 | 98,85% | 86 | 87 |
| 10% | Theo năm | 0,3370 | 0,5996 | 0,9866 | 98,85% | 86 | 87 |
| 10% | LOCF | 0,3370 | 0,5996 | 0,9866 | 98,85% | 86 | 87 |
| 10% | Kalman | 0,4839 | 0,6785 | 0,9830 | 98,85% | 86 | 87 |
| 10% | Trung vị trượt | 1,4782 | 1,8435 | 0,8752 | 98,85% | 86 | 87 |
| 10% | Trung bình mũ | 1,5713 | 1,8769 | 0,8706 | 98,85% | 86 | 87 |
| 10% | GAN | 13,5609 | 14,4066 | -6,6583 | 100,00% | 87 | 87 |
| 10% | GAIN | 18,2583 | 18,9353 | -12,1977 | 100,00% | 87 | 87 |
| 10% | PGAIN | 21,2032 | 21,7332 | -16,4620 | 100,00% | 87 | 87 |
| 10% | KNN | 51,3786 | 52,5174 | -101,9689 | 100,00% | 87 | 87 |
| 10% | Iterative | 65,3181 | 65,9244 | -160,0627 | 100,00% | 87 | 87 |
| 20% | Nội suy tuyến tính | 0,2605 | **0,3674** | 0,9950 | 100,00% | 174 | 174 |
| 20% | Theo năm | 0,3506 | 0,6452 | 0,9842 | 100,00% | 174 | 174 |
| 20% | LOCF | 0,3506 | 0,6452 | 0,9842 | 100,00% | 174 | 174 |
| 20% | Kalman | 0,5236 | 0,7541 | 0,9783 | 100,00% | 174 | 174 |
| 20% | Trung vị trượt | 1,4626 | 1,7781 | 0,8834 | 100,00% | 174 | 174 |
| 20% | Trung bình mũ | 1,6773 | 1,9702 | 0,8571 | 100,00% | 174 | 174 |
| 20% | GAN | 13,8267 | 14,2135 | -6,4833 | 100,00% | 174 | 174 |
| 20% | GAIN | 17,7288 | 18,1702 | -11,2230 | 100,00% | 174 | 174 |
| 20% | PGAIN | 20,6934 | 20,9415 | -15,2126 | 100,00% | 174 | 174 |
| 20% | KNN | 52,2773 | 53,8720 | -106,3971 | 100,00% | 174 | 174 |
| 20% | Iterative | 62,4774 | 63,3139 | -147,5537 | 100,00% | 174 | 174 |
| 30% | Nội suy tuyến tính | 0,2720 | **0,3847** | 0,9945 | 97,29% | 251 | 258 |
| 30% | Theo năm | 0,4475 | 0,7438 | 0,9805 | 98,84% | 255 | 258 |
| 30% | LOCF | 0,4475 | 0,7438 | 0,9805 | 98,84% | 255 | 258 |
| 30% | Kalman | 0,5505 | 0,7498 | 0,9803 | 98,84% | 255 | 258 |
| 30% | Trung vị trượt | 1,5228 | 1,8555 | 0,8788 | 98,84% | 255 | 258 |
| 30% | Trung bình mũ | 1,7870 | 2,0736 | 0,8491 | 98,84% | 255 | 258 |
| 30% | GAN | 13,9617 | 15,0000 | -6,8973 | 100,00% | 258 | 258 |
| 30% | GAIN | 17,5376 | 18,5241 | -11,0233 | 100,00% | 258 | 258 |
| 30% | PGAIN | 20,6088 | 21,3168 | -14,9125 | 100,00% | 258 | 258 |
| 30% | KNN | 52,6737 | 54,4950 | -102,5408 | 99,61% | 257 | 258 |
| 30% | Iterative | 60,1051 | 61,0268 | -128,8986 | 99,61% | 257 | 258 |

</details>

<details>
<summary>pH · Theo đoạn · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0095 | **0,0110** | 0,8433 | 100,00% | 42 | 42 |
| 5% | Iterative | 0,0424 | 0,0458 | 0,0982 | 100,00% | 42 | 42 |
| 5% | Kalman | 0,0539 | 0,0647 | -0,5710 | 100,00% | 42 | 42 |
| 5% | Trung vị trượt | 0,0515 | 0,0678 | -0,0741 | 78,57% | 33 | 42 |
| 5% | Trung bình mũ | 0,0648 | 0,0696 | -0,4450 | 78,57% | 33 | 42 |
| 5% | GAIN | 0,0786 | 0,0866 | -0,1852 | 100,00% | 42 | 42 |
| 5% | GAN | 0,0796 | 0,0867 | -0,1889 | 100,00% | 42 | 42 |
| 5% | PGAIN | 0,0886 | 0,0930 | -0,5698 | 100,00% | 42 | 42 |
| 5% | LOCF | 0,0762 | 0,1289 | -2,6741 | 100,00% | 42 | 42 |
| 5% | Theo năm | 0,0762 | 0,1289 | -2,6741 | 100,00% | 42 | 42 |
| 5% | KNN | 0,1291 | 0,1325 | -1,2776 | 100,00% | 42 | 42 |
| 10% | Trung vị trượt | 0,0033 | **0,0105** | 0,6296 | 67,82% | 59 | 87 |
| 10% | Trung bình mũ | 0,0117 | 0,0194 | 0,2769 | 67,82% | 59 | 87 |
| 10% | Nội suy tuyến tính | 0,0171 | 0,0234 | -1,1355 | 100,00% | 87 | 87 |
| 10% | Theo năm | 0,0172 | 0,0329 | -0,9180 | 100,00% | 87 | 87 |
| 10% | LOCF | 0,0172 | 0,0329 | -0,9180 | 100,00% | 87 | 87 |
| 10% | Kalman | 0,0431 | 0,0506 | -3,0486 | 100,00% | 87 | 87 |
| 10% | Iterative | 0,0612 | 0,0773 | -10,3585 | 100,00% | 87 | 87 |
| 10% | GAN | 0,0758 | 0,0806 | -9,4534 | 100,00% | 87 | 87 |
| 10% | PGAIN | 0,0768 | 0,0809 | -9,4599 | 100,00% | 87 | 87 |
| 10% | GAIN | 0,0757 | 0,0810 | -9,4760 | 100,00% | 87 | 87 |
| 10% | KNN | 0,1025 | 0,1141 | -23,0607 | 100,00% | 87 | 87 |
| 20% | Nội suy tuyến tính | 0,0107 | **0,0172** | 0,7993 | 97,13% | 169 | 174 |
| 20% | Trung vị trượt | 0,0077 | 0,0204 | 0,9202 | 56,90% | 99 | 174 |
| 20% | Trung bình mũ | 0,0196 | 0,0270 | 0,8034 | 56,90% | 99 | 174 |
| 20% | Kalman | 0,0399 | 0,0502 | 0,2402 | 100,00% | 174 | 174 |
| 20% | Iterative | 0,0495 | 0,0634 | -0,2992 | 100,00% | 174 | 174 |
| 20% | GAIN | 0,0636 | 0,0695 | -0,2786 | 100,00% | 174 | 174 |
| 20% | GAN | 0,0659 | 0,0709 | -0,3992 | 100,00% | 174 | 174 |
| 20% | PGAIN | 0,0769 | 0,0804 | -1,0158 | 100,00% | 174 | 174 |
| 20% | LOCF | 0,0414 | 0,0807 | -0,3206 | 100,00% | 174 | 174 |
| 20% | Theo năm | 0,0414 | 0,0807 | -0,3206 | 100,00% | 174 | 174 |
| 20% | KNN | 0,0777 | 0,0895 | -1,0552 | 100,00% | 174 | 174 |
| 30% | Trung vị trượt | 0,0131 | **0,0288** | 0,8794 | 53,88% | 139 | 258 |
| 30% | Trung bình mũ | 0,0180 | 0,0304 | 0,8880 | 53,88% | 139 | 258 |
| 30% | Nội suy tuyến tính | 0,0225 | 0,0324 | 0,8724 | 100,00% | 258 | 258 |
| 30% | Kalman | 0,0325 | 0,0420 | 0,8053 | 100,00% | 258 | 258 |
| 30% | GAIN | 0,0587 | 0,0692 | 0,4397 | 100,00% | 258 | 258 |
| 30% | GAN | 0,0606 | 0,0708 | 0,4107 | 100,00% | 258 | 258 |
| 30% | PGAIN | 0,0673 | 0,0756 | 0,3225 | 100,00% | 258 | 258 |
| 30% | Iterative | 0,0602 | 0,0788 | 0,1108 | 100,00% | 258 | 258 |
| 30% | LOCF | 0,0465 | 0,0834 | 0,2793 | 100,00% | 258 | 258 |
| 30% | Theo năm | 0,0465 | 0,0834 | 0,2793 | 100,00% | 258 | 258 |
| 30% | KNN | 0,0746 | 0,0939 | -0,1382 | 100,00% | 258 | 258 |

</details>

<details>
<summary>pH · Ngẫu nhiên · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Theo năm | 0,0000 | **0,0000** | 1,0000 | 100,00% | 42 | 42 |
| 5% | LOCF | 0,0000 | **0,0000** | 1,0000 | 100,00% | 42 | 42 |
| 5% | Nội suy tuyến tính | 0,0012 | 0,0045 | 0,9914 | 100,00% | 42 | 42 |
| 5% | Kalman | 0,0058 | 0,0066 | 0,9954 | 100,00% | 42 | 42 |
| 5% | Trung bình mũ | 0,0116 | 0,0191 | 0,9605 | 100,00% | 42 | 42 |
| 5% | Trung vị trượt | 0,0071 | 0,0215 | 0,9360 | 100,00% | 42 | 42 |
| 5% | Iterative | 0,0360 | 0,0480 | 0,7416 | 100,00% | 42 | 42 |
| 5% | GAIN | 0,0541 | 0,0668 | 0,5264 | 100,00% | 42 | 42 |
| 5% | GAN | 0,0579 | 0,0677 | 0,5096 | 100,00% | 42 | 42 |
| 5% | PGAIN | 0,0709 | 0,0759 | 0,3787 | 100,00% | 42 | 42 |
| 5% | KNN | 0,0868 | 0,1005 | -0,0913 | 100,00% | 42 | 42 |
| 10% | Nội suy tuyến tính | 0,0018 | **0,0055** | 0,9913 | 98,85% | 86 | 87 |
| 10% | Theo năm | 0,0011 | 0,0062 | 0,9889 | 100,00% | 87 | 87 |
| 10% | LOCF | 0,0011 | 0,0062 | 0,9889 | 100,00% | 87 | 87 |
| 10% | Kalman | 0,0080 | 0,0125 | 0,9820 | 100,00% | 87 | 87 |
| 10% | Trung bình mũ | 0,0248 | 0,0377 | 0,8591 | 100,00% | 87 | 87 |
| 10% | Trung vị trượt | 0,0264 | 0,0495 | 0,7573 | 100,00% | 87 | 87 |
| 10% | GAIN | 0,0556 | 0,0688 | 0,5378 | 100,00% | 87 | 87 |
| 10% | GAN | 0,0579 | 0,0692 | 0,5297 | 100,00% | 87 | 87 |
| 10% | Iterative | 0,0547 | 0,0702 | 0,5341 | 100,00% | 87 | 87 |
| 10% | PGAIN | 0,0678 | 0,0746 | 0,4533 | 100,00% | 87 | 87 |
| 10% | KNN | 0,0931 | 0,1070 | -0,1235 | 100,00% | 87 | 87 |
| 20% | Nội suy tuyến tính | 0,0038 | **0,0135** | 0,9822 | 99,43% | 173 | 174 |
| 20% | Theo năm | 0,0034 | 0,0149 | 0,9699 | 100,00% | 174 | 174 |
| 20% | LOCF | 0,0034 | 0,0149 | 0,9699 | 100,00% | 174 | 174 |
| 20% | Kalman | 0,0097 | 0,0178 | 0,9663 | 100,00% | 174 | 174 |
| 20% | Trung bình mũ | 0,0197 | 0,0325 | 0,8997 | 100,00% | 174 | 174 |
| 20% | Trung vị trượt | 0,0141 | 0,0361 | 0,8748 | 100,00% | 174 | 174 |
| 20% | GAIN | 0,0550 | 0,0673 | 0,5763 | 100,00% | 174 | 174 |
| 20% | GAN | 0,0578 | 0,0681 | 0,5655 | 100,00% | 174 | 174 |
| 20% | PGAIN | 0,0689 | 0,0753 | 0,4693 | 100,00% | 174 | 174 |
| 20% | Iterative | 0,0608 | 0,0768 | 0,4338 | 100,00% | 174 | 174 |
| 20% | KNN | 0,0931 | 0,1073 | -0,0852 | 100,00% | 174 | 174 |
| 30% | Nội suy tuyến tính | 0,0042 | **0,0142** | 0,9792 | 99,22% | 256 | 258 |
| 30% | Theo năm | 0,0051 | 0,0216 | 0,9483 | 99,22% | 256 | 258 |
| 30% | LOCF | 0,0051 | 0,0216 | 0,9483 | 99,22% | 256 | 258 |
| 30% | Kalman | 0,0122 | 0,0226 | 0,9467 | 99,22% | 256 | 258 |
| 30% | Trung bình mũ | 0,0245 | 0,0377 | 0,8573 | 99,22% | 256 | 258 |
| 30% | Trung vị trượt | 0,0184 | 0,0423 | 0,8218 | 99,22% | 256 | 258 |
| 30% | GAIN | 0,0577 | 0,0700 | 0,5252 | 100,00% | 258 | 258 |
| 30% | GAN | 0,0602 | 0,0707 | 0,5158 | 100,00% | 258 | 258 |
| 30% | PGAIN | 0,0698 | 0,0767 | 0,4306 | 100,00% | 258 | 258 |
| 30% | Iterative | 0,0768 | 0,0943 | 0,1448 | 99,61% | 257 | 258 |
| 30% | KNN | 0,0941 | 0,1104 | -0,1845 | 99,61% | 257 | 258 |

</details>

<details>
<summary>Độ đục (FNU) · Theo đoạn · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Nội suy tuyến tính | 0,0594 | **0,0701** | 0,3395 | 100,00% | 42 | 42 |
| 5% | Trung bình mũ | 0,0623 | 0,0780 | 0,3575 | 92,86% | 39 | 42 |
| 5% | Trung vị trượt | 0,0593 | 0,0799 | 0,3546 | 92,86% | 39 | 42 |
| 5% | Theo năm | 0,0786 | 0,1267 | -2,6392 | 100,00% | 42 | 42 |
| 5% | LOCF | 0,0786 | 0,1267 | -2,6392 | 100,00% | 42 | 42 |
| 5% | GAIN | 0,1489 | 0,1700 | -5,6715 | 100,00% | 42 | 42 |
| 5% | GAN | 0,1575 | 0,1751 | -5,6935 | 100,00% | 42 | 42 |
| 5% | PGAIN | 0,1958 | 0,2066 | -6,0667 | 100,00% | 42 | 42 |
| 5% | Kalman | 0,2938 | 0,3296 | -15,3220 | 100,00% | 42 | 42 |
| 5% | KNN | 0,4963 | 0,5048 | -37,4869 | 100,00% | 42 | 42 |
| 5% | Iterative | 0,6259 | 0,6355 | -59,7307 | 100,00% | 42 | 42 |
| 10% | Trung vị trượt | 0,0746 | **0,0945** | 0,5392 | 68,97% | 60 | 87 |
| 10% | Nội suy tuyến tính | 0,0815 | 0,1006 | 0,3846 | 100,00% | 87 | 87 |
| 10% | Trung bình mũ | 0,0866 | 0,1041 | 0,4192 | 68,97% | 60 | 87 |
| 10% | Theo năm | 0,1586 | 0,2103 | -0,6395 | 100,00% | 87 | 87 |
| 10% | LOCF | 0,1586 | 0,2103 | -0,6395 | 100,00% | 87 | 87 |
| 10% | GAN | 0,1734 | 0,2183 | -1,9047 | 100,00% | 87 | 87 |
| 10% | GAIN | 0,1755 | 0,2188 | -1,9264 | 100,00% | 87 | 87 |
| 10% | PGAIN | 0,1874 | 0,2224 | -1,9906 | 100,00% | 87 | 87 |
| 10% | Kalman | 0,3564 | 0,3879 | -9,3207 | 100,00% | 87 | 87 |
| 10% | KNN | 0,5107 | 0,5326 | -16,7700 | 100,00% | 87 | 87 |
| 10% | Iterative | 0,5857 | 0,6085 | -21,4605 | 100,00% | 87 | 87 |
| 20% | Trung bình mũ | 0,0856 | **0,1075** | 0,6939 | 50,57% | 88 | 174 |
| 20% | Nội suy tuyến tính | 0,0832 | 0,1087 | 0,7418 | 100,00% | 174 | 174 |
| 20% | Trung vị trượt | 0,0816 | 0,1114 | 0,6724 | 50,57% | 88 | 174 |
| 20% | GAIN | 0,2667 | 0,3207 | -1,1459 | 100,00% | 174 | 174 |
| 20% | GAN | 0,2733 | 0,3266 | -1,2461 | 100,00% | 174 | 174 |
| 20% | Theo năm | 0,2534 | 0,3280 | -1,3361 | 100,00% | 174 | 174 |
| 20% | LOCF | 0,2534 | 0,3280 | -1,3361 | 100,00% | 174 | 174 |
| 20% | PGAIN | 0,3044 | 0,3523 | -1,6927 | 100,00% | 174 | 174 |
| 20% | Kalman | 0,5420 | 0,6014 | -6,7088 | 100,00% | 174 | 174 |
| 20% | KNN | 0,7238 | 0,7745 | -11,8490 | 100,00% | 174 | 174 |
| 20% | Iterative | 0,7671 | 0,8228 | -13,5309 | 100,00% | 174 | 174 |
| 30% | Trung vị trượt | 0,0806 | **0,0999** | -0,3465 | 29,84% | 77 | 258 |
| 30% | Trung bình mũ | 0,0894 | 0,1087 | -0,5146 | 29,84% | 77 | 258 |
| 30% | Nội suy tuyến tính | 0,1150 | 0,1439 | 0,3488 | 100,00% | 258 | 258 |
| 30% | Theo năm | 0,2217 | 0,2811 | -1,6311 | 100,00% | 258 | 258 |
| 30% | LOCF | 0,2217 | 0,2811 | -1,6311 | 100,00% | 258 | 258 |
| 30% | GAIN | 0,2771 | 0,3218 | -2,3632 | 100,00% | 258 | 258 |
| 30% | GAN | 0,2795 | 0,3251 | -2,4054 | 100,00% | 258 | 258 |
| 30% | PGAIN | 0,2875 | 0,3407 | -2,6352 | 100,00% | 258 | 258 |
| 30% | Kalman | 0,6065 | 0,6641 | -12,3349 | 100,00% | 258 | 258 |
| 30% | KNN | 0,6810 | 0,7397 | -16,4722 | 100,00% | 258 | 258 |
| 30% | Iterative | 0,7660 | 0,8154 | -19,9370 | 100,00% | 258 | 258 |

</details>

<details>
<summary>Độ đục (FNU) · Ngẫu nhiên · Test · USGS-06893100</summary>

| Tỷ lệ | Phương pháp | MAE | RMSE | R² | Độ phủ | Lượt chấm | Lượt che |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5% | Trung bình mũ | 0,0569 | **0,0759** | 0,8361 | 100,00% | 42 | 42 |
| 5% | Nội suy tuyến tính | 0,0619 | 0,0812 | 0,8316 | 100,00% | 42 | 42 |
| 5% | Trung vị trượt | 0,0595 | 0,0944 | 0,7446 | 100,00% | 42 | 42 |
| 5% | Theo năm | 0,0738 | 0,1055 | 0,7153 | 100,00% | 42 | 42 |
| 5% | LOCF | 0,0738 | 0,1055 | 0,7153 | 100,00% | 42 | 42 |
| 5% | Kalman | 0,1525 | 0,1780 | 0,1366 | 100,00% | 42 | 42 |
| 5% | GAIN | 0,2686 | 0,3075 | -1,4803 | 100,00% | 42 | 42 |
| 5% | GAN | 0,2695 | 0,3078 | -1,4847 | 100,00% | 42 | 42 |
| 5% | PGAIN | 0,2829 | 0,3199 | -1,7002 | 100,00% | 42 | 42 |
| 5% | KNN | 0,6884 | 0,7449 | -13,7271 | 100,00% | 42 | 42 |
| 5% | Iterative | 0,7819 | 0,8274 | -17,2926 | 100,00% | 42 | 42 |
| 10% | Nội suy tuyến tính | 0,0918 | **0,1143** | 0,7711 | 100,00% | 87 | 87 |
| 10% | Theo năm | 0,0931 | 0,1235 | 0,7397 | 100,00% | 87 | 87 |
| 10% | LOCF | 0,0931 | 0,1235 | 0,7397 | 100,00% | 87 | 87 |
| 10% | Trung bình mũ | 0,0980 | 0,1238 | 0,7304 | 100,00% | 87 | 87 |
| 10% | Trung vị trượt | 0,0920 | 0,1253 | 0,7267 | 100,00% | 87 | 87 |
| 10% | Kalman | 0,1553 | 0,1887 | 0,3836 | 100,00% | 87 | 87 |
| 10% | GAIN | 0,2666 | 0,3264 | -0,8256 | 100,00% | 87 | 87 |
| 10% | GAN | 0,2686 | 0,3275 | -0,8376 | 100,00% | 87 | 87 |
| 10% | PGAIN | 0,2894 | 0,3404 | -0,9790 | 100,00% | 87 | 87 |
| 10% | KNN | 0,6495 | 0,7240 | -7,9720 | 100,00% | 87 | 87 |
| 10% | Iterative | 0,7456 | 0,8089 | -10,2004 | 100,00% | 87 | 87 |
| 20% | Nội suy tuyến tính | 0,0671 | **0,0880** | 0,8497 | 97,13% | 169 | 174 |
| 20% | Trung bình mũ | 0,0814 | 0,1051 | 0,7879 | 97,70% | 170 | 174 |
| 20% | Theo năm | 0,0783 | 0,1092 | 0,7700 | 97,70% | 170 | 174 |
| 20% | LOCF | 0,0783 | 0,1092 | 0,7700 | 97,70% | 170 | 174 |
| 20% | Trung vị trượt | 0,0775 | 0,1116 | 0,7601 | 97,70% | 170 | 174 |
| 20% | Kalman | 0,1507 | 0,1837 | 0,3497 | 97,70% | 170 | 174 |
| 20% | GAIN | 0,2654 | 0,3153 | -0,9528 | 100,00% | 174 | 174 |
| 20% | GAN | 0,2686 | 0,3165 | -0,9686 | 100,00% | 174 | 174 |
| 20% | PGAIN | 0,2924 | 0,3298 | -1,1409 | 100,00% | 174 | 174 |
| 20% | KNN | 0,6631 | 0,7208 | -9,2417 | 100,00% | 174 | 174 |
| 20% | Iterative | 0,7476 | 0,7991 | -11,6235 | 100,00% | 174 | 174 |
| 30% | Nội suy tuyến tính | 0,0737 | **0,0977** | 0,8241 | 100,00% | 258 | 258 |
| 30% | Theo năm | 0,0814 | 0,1176 | 0,7427 | 100,00% | 258 | 258 |
| 30% | LOCF | 0,0814 | 0,1176 | 0,7427 | 100,00% | 258 | 258 |
| 30% | Trung bình mũ | 0,0973 | 0,1236 | 0,7120 | 100,00% | 258 | 258 |
| 30% | Trung vị trượt | 0,0917 | 0,1255 | 0,7004 | 100,00% | 258 | 258 |
| 30% | Kalman | 0,1765 | 0,2148 | 0,1414 | 100,00% | 258 | 258 |
| 30% | GAIN | 0,2706 | 0,3202 | -0,8889 | 100,00% | 258 | 258 |
| 30% | GAN | 0,2735 | 0,3218 | -0,9073 | 100,00% | 258 | 258 |
| 30% | PGAIN | 0,2934 | 0,3347 | -1,0643 | 100,00% | 258 | 258 |
| 30% | KNN | 0,6674 | 0,7197 | -8,5100 | 99,61% | 257 | 258 |
| 30% | Iterative | 0,7289 | 0,7810 | -10,1963 | 99,61% | 257 | 258 |

</details>

### 8.3. Đối chiếu với bộ 10 trạm ban đầu

Đây là các lượt đánh giá riêng của bộ 10 trạm. Cách lấy mẫu che trên cả bảng khác cách tạo seed theo từng trạm của bộ lớn. Điểm validation của ba mạng dùng một seed, còn bảng test cũ dùng ba seed. Hai bảng cùng đo RMSE của DO, đơn vị mg/L.

**Validation · Seed 42**

| Mô hình | Đoạn 5% | Đoạn 10% | Đoạn 20% | Đoạn 30% | Ngẫu nhiên 5% | Ngẫu nhiên 10% | Ngẫu nhiên 20% | Ngẫu nhiên 30% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GAIN | **0,4679** | **0,5507** | **0,5946** | 0,6543 | 0,2537 | 0,2541 | 0,2508 | 0,2607 |
| GAN | 0,4700 | 0,5610 | 0,6034 | 0,6575 | 0,2764 | 0,2785 | 0,2749 | 0,2842 |
| LOCF | 0,5349 | 0,5938 | 0,5947 | **0,6435** | **0,1034** | **0,1061** | **0,1102** | **0,1227** |
| PGAIN | 0,4796 | 0,5568 | 0,5995 | 0,6588 | 0,2468 | 0,2440 | 0,2426 | 0,2533 |

**Test · Seed 42, 43, 44**

| Mô hình | Đoạn 5% | Đoạn 10% | Đoạn 20% | Đoạn 30% | Ngẫu nhiên 5% | Ngẫu nhiên 10% | Ngẫu nhiên 20% | Ngẫu nhiên 30% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Iterative | 1,5013 | 1,6119 | 1,8027 | 1,8615 | 1,1898 | 1,3097 | 1,4960 | 1,6628 |
| Kalman | 0,8280 | 1,0251 | 0,9777 | 1,0712 | 0,2248 | 0,2367 | 0,2423 | 0,2499 |
| KNN | 1,9776 | 2,0588 | 2,1081 | 2,1527 | 1,2912 | 1,4196 | 1,6420 | 1,8496 |
| Nội suy tuyến tính | **0,6171** | **0,7997** | **0,7724** | **0,8422** | **0,1779** | **0,1861** | **0,1888** | **0,1902** |
| LOCF | 0,7907 | 0,9097 | 0,8611 | 0,9555 | 0,2284 | 0,2404 | 0,2457 | 0,2534 |

<a id="nguon"></a>

## 9. Nguồn số liệu và cách tạo lại

- [Điền khuyết trong Chương 5](ch5_dien_khuyet_tv3.md) và [báo cáo DO](validation_va_test_do.md). Nhóm cùng kỳ dùng lại điểm theo trạm của KNN, Iterative, Kalman và nội suy từ hai tệp `data/report/imputation-{valid,test}-stations.csv`. Đã chạy lại LOCF, đối chiếu số ô, tổng sai số và tổng giá trị đích theo từng trạm, seed và thông số trước khi ghép.
- [Điểm pH, WQI và COD](three_targets/scores.csv), [độ phủ](three_targets/coverage.csv), [chọn cấu hình](three_targets/validation.csv) và [QC](three_targets/qc.csv). Đã đối chiếu ba chỉ số sai số với 904.455 dòng dự báo của [bản báo cáo](ch5_du_bao_ba_chi_so.md).
- [Ridge sau điền khuyết](tables/ridge-imputation-impact-test.csv), [ba tình huống](tables/ridge-scenarios-test.csv), [độ trễ Ridge](tables/ridge-stream-latency.csv), [ETL](../../benchmarks/results/batch_large.csv) và [phát lại theo số trạm](../../benchmarks/results/stream_stations.csv).
- [Huấn luyện ba mạng](../../batch/train_network.py), [chấm điền khuyết](../../benchmarks/bench_network_report.py), [chấm dự báo cảm biến](../../benchmarks/bench_sensor_report.py) và [tạo báo cáo](../../benchmarks/model_report.py).

Chạy tại thư mục gốc với môi trường Python của dự án. Hai lệnh đầu cần kho `data/lake_235`, bảng đặc trưng năm, ba tệp mô hình đã huấn luyện của dự án, danh sách `network-coverage.csv` và các CSV benchmark gốc trong `data/report`. Lệnh cuối cũng cần các tệp imputation-adversarial-234-valid.csv, imputation-late-valid.csv, imputation-adversarial-valid.csv trong data/report và predictions.parquet trong docs/report/three_targets để đối chiếu. Bản clone có sẵn báo cáo Markdown và các bảng CSV tổng hợp để đọc ngay.

```powershell
python -m benchmarks.bench_network_report --workers 6
python -m benchmarks.bench_sensor_report --workers 4
python -m benchmarks.model_report
```

Kết quả phản ánh các giai đoạn đã quan sát. Một phương pháp điền tốt trên các ô che mô phỏng có thể cho sai số khác khi cảm biến hỏng trong một đợt biến động lớn. Chưa có nhãn sự kiện để đánh giá độ chính xác của cảnh báo thiên tai.
