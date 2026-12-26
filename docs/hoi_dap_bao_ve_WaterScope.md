# WaterScope · Hỏi đáp bảo vệ và lệnh demo

Cập nhật theo mã nguồn ngày 26/12/2026. Mỗi câu mở đầu có thể dùng để trả lời ngay. Các số đo hiệu năng gắn với từng lần chạy.

**Mở bài 30 giây**

> Dạ, nhóm em xây dựng WaterScope để giám sát chất lượng nước, xử lý dữ liệu thiếu, cảnh báo và dự báo. Nhóm đã xử lý gần 130 triệu giá trị từ 235 trạm USGS. Spark xử lý dữ liệu lịch sử trên HDFS và xử lý bản tin Kafka theo từng đợt nhỏ. Kết quả được ghi vào PostgreSQL và hiển thị qua FastAPI, Streamlit. Bản mới có thêm chế độ thu số đo USGS định kỳ và chức năng huấn luyện bằng CSV của trạm Việt Nam.

**Tra nhanh** · [Dữ liệu và kiến trúc](#du-lieu) · [Cập nhật và chịu lỗi](#live) · [Mô hình](#ml) · [Hiệu năng](#tai) · [Việt Nam](#vn) · [Mở source](#code) · [Lệnh chạy và link](#demo) · [Lỗi, LAN và Internet](#mang)

<a id="du-lieu"></a>
## Dữ liệu và kiến trúc

**1. Dữ liệu lấy từ đâu, gồm những gì?**

Dạ, nhóm gọi API công khai của USGS theo mã trạm, thông số và khoảng thời gian. Sáu thông số gồm nhiệt độ nước, độ dẫn điện riêng, pH, oxy hòa tan (DO), độ đục và lưu lượng. COD dùng bộ quan trắc biển riêng ở `monthly_ocean.csv`. [Hàm tải lịch sử](../ingestion/download_usgs.py) · [Danh mục 235 trạm](../config/stations_large.json)

**2. Dữ liệu lớn bao nhiêu? Tại sao số bản ghi thay đổi giữa các tầng?**

Dạ, bộ 2023–2025 có 4.230 tệp CSV nén, 129.664.155 giá trị đầu vào và 24.725.760 dòng Silver. Một dòng Silver chứa nhiều thông số của cùng trạm trong một ô 15 phút. Lưới có cả ô thiếu. PostgreSQL chỉ chứa phần đã nạp để phục vụ web.

- 1.096 ngày × 96 mốc/ngày × 235 trạm = **24.725.760 dòng**. Năm 2024 có ngày 29/2.
- Lần kiểm tra HDFS ngày 21/12 ghi nhận Raw khoảng 395,4 MiB và Silver 234,1 MiB theo dung lượng logic. Số giá trị lớn, dung lượng sau nén vẫn dưới mức TB. [Số liệu batch](../benchmarks/results/batch_large.csv)

**3. Vì sao gọi là Big Data?**

Dạ, em chứng minh bằng quy mô dữ liệu, tốc độ nhận bản tin và cách xử lý song song. Nhóm có dữ liệu cảm biến, CSV, JSON và Parquet, phải xử lý thiếu, trùng, sai phạm vi và đến muộn. Trong phép đo với giới hạn 12 GB RAM, pandas hết bộ nhớ khi xử lý toàn bộ đầu vào, còn Spark hoàn tất.

**4. Lambda, Kappa hay Kafka?**

Dạ, hệ thống theo hướng Lambda vì có nhánh batch và nhánh streaming. Kafka là công cụ vận chuyển bản tin. Kappa thường dùng một đường xử lý sự kiện và phát lại để tính lại lịch sử. WaterScope có ETL batch riêng và chưa có cơ chế tự động hợp nhất mọi kết quả lịch sử và Live.

**5. Nóng và lạnh đi như thế nào?**

- **Lạnh** · USGS → CSV → HDFS Raw → Spark Batch → Bronze → Silver → Gold. Silver còn cấp dữ liệu cho huấn luyện, đánh giá và phát lại.
- **Nóng, Live** · USGS → producer lấy số đo mới → Kafka `wq.sensor.live` → Spark Structured Streaming → Parquet, PostgreSQL → FastAPI → Streamlit.
- **Nóng, demo** · Silver → replay producer → Kafka `wq.sensor.raw` → Spark Streaming. Mặc định phát lại tháng 7–12/2025, tăng tốc 3.600 lần, đọc mỗi lần 7 ngày ở cấu hình 235 trạm. Hai chế độ có kho PostgreSQL và checkpoint riêng.

**6. Bronze, Silver và Gold là gì? Vì sao train trên Silver?**

Dạ, Bronze lưu từng phép đo dạng dài cùng trạng thái nguồn. Silver loại phép đo bị gắn cờ, căn thời gian, lấy trung bình trong ô, kiểm tra chất lượng và chuyển sang dạng mỗi trạm một dòng mỗi mốc. Gold của ETL chính tổng hợp tỷ lệ thiếu. Dự báo cần chuỗi chi tiết nên nhóm lấy Silver. WQI ngày được tính thêm trong quy trình thí nghiệm. [ETL](../batch/etl_usgs.py) · [Chuẩn bị chỉ số](../batch/forecast_targets.py)

**7. Xử lý song song ở đâu? Có bao nhiêu máy?**

Dạ, phần thu Live chia nhóm 20 trạm và dùng tối đa 4 luồng gọi API. Kafka có 6 partition, khóa là mã trạm. Spark có Master và 2 Worker, mặc định tổng 4 core, xử lý theo partition và theo nhóm trạm. HDFS có 1 NameNode và 2 DataNode, hệ số nhân bản 2. Tất cả chạy trong Docker trên một máy vật lý.

**8. Kiến trúc hợp lý chưa? Nếu muốn mở rộng thì làm sao?**

Dạ, kiến trúc phù hợp để trình diễn xử lý phân tán, lưu trữ và phục vụ web độc lập. Giới hạn hiện nay là một máy vật lý, một Kafka broker và một PostgreSQL. Khi tăng quy mô, nhóm cần đo tải kéo dài, phân tán dịch vụ trên nhiều máy, bổ sung dự phòng và gộp các tệp Parquet nhỏ. Nếu tăng số người xem, ưu tiên kiểm tra tải API, cơ sở dữ liệu và chi phí dựng biểu đồ.

<a id="live"></a>
## Cập nhật, độ trễ và chịu lỗi

**9. Dữ liệu có thật không? Có lấy hằng ngày được không?**

Dạ, cả hai chế độ đều dùng số đo thật. Bản demo phát lại lịch sử. Bản Live gọi USGS mỗi 15 phút khi các dịch vụ đang chạy. Lần đầu đọc một giờ, mặc định chờ nguồn 45 phút. Số trạm có số đo mới phụ thuộc từng kỳ. Nhìn nhãn ở thanh bên để biết đang trình bày chế độ nào.

**10. Vì sao có các con số 5 giây, 10 giây, 15 phút và 45 phút?**

| Thời gian | Ý nghĩa |
|---|---|
| 15 phút | Lưới số đo và nhịp kiểm tra cửa sổ USGS mới |
| 45 phút | Khoảng chờ nguồn mặc định của producer Live, chỉnh qua `WQ_DELAY_MINUTES` |
| 5 giây | Chu kỳ kích hoạt dự kiến của `serving_sink` và `hourly_agg` |
| 30 giây | Chu kỳ kích hoạt ghi Parquet của `lake_sink` |
| 10 giây | Streamlit yêu cầu làm mới khi bật tự động |
| 2 giờ | Watermark theo thời gian sự kiện để quản lý trạng thái và dữ liệu trễ |

**Câu chốt** · Hệ thống xử lý gần thời gian thực. Chu kỳ kích hoạt và thời gian xử lý thực tế có thể khác nhau. Một lần làm mới giao diện có thể dùng lại kết quả đã lưu khi dữ liệu chưa đổi.

**11. Làm sao chứng minh hệ thống đang cập nhật?**

Dạ, em kiểm tra topic và offset của Kafka, số dòng đầu vào của Spark, thời điểm ghi PostgreSQL rồi đối chiếu với mốc đo trên web. Để biết có đang tải bù hay không, em so sánh thời gian quan trắc với giờ UTC hiện tại. [Pipeline API](http://localhost:8000/pipeline/metrics?limit=5)

Lần thử Live ngày 21/12/2026 thu **772 dòng từ 199 trạm**, đợt sau thêm **178 dòng**, tổng **950 dòng**. Mốc đo mới nhất tăng từ 03:15 lên 03:30 UTC. Danh mục vẫn gồm 235 trạm. Đây là kết quả hai đợt đã kiểm tra, không bảo đảm cả 235 trạm đều truyền dữ liệu ở mọi kỳ.

**12. Tắt máy, mất mạng, trùng dữ liệu thì sao?**

Dạ, producer lưu tiến độ vào `data/live_usgs.json` sau khi Kafka xác nhận. Lúc chạy lại, producer đọc tiếp theo từng đoạn tối đa một giờ, đọc chồng thêm một giờ để thu bù các ô chưa gửi. Spark lưu checkpoint riêng cho mỗi truy vấn, khử trùng theo mã trạm và thời gian. PostgreSQL dùng khóa duy nhất và upsert. [Producer](../ingestion/live_usgs.py) · [Schema](../deploy/postgres/init.sql)

Giới hạn cần nói rõ là ô đã gửi có thể thiếu bản hiệu chỉnh về sau của USGS. Dữ liệu quá trễ có thể bị bỏ qua. Các cơ chế trên giảm trùng và hỗ trợ khôi phục, chưa chứng minh bảo đảm đúng một lần trên toàn hệ thống.

**13. Ba luồng Spark làm gì?**

Dạ, `lake_sink` ghi Parquet, `serving_sink` ghi số đo, cảnh báo, điền khuyết và dự báo vào PostgreSQL, còn `hourly_agg` tính thống kê theo cửa sổ một giờ. Ba truy vấn cùng đọc nguồn nên không cộng số dòng của chúng thành số bản ghi mới. [Mở hàm start_queries](../streaming/stream_processor.py)

<a id="ml"></a>
## Huấn luyện và dự báo

**14. Nếu thầy bảo mở code train, em chỉ ở đâu?**

Dạ, em mở `benchmarks/three_targets.py`, hàm `run`. Nhóm tạo cửa sổ lịch sử theo trạm, ghép nhãn tương lai, chia tập theo thời gian, huấn luyện, chọn tham số bằng validation rồi chấm test. Random Forest gọi `model.fit` dòng 176. GRU cập nhật trọng số trong `tune_gru` dòng 98. Ridge theo trạm gọi `model.fit` ở `wq/models/forecast_experiment.py` dòng 63. [Ba chỉ số](../benchmarks/three_targets.py) · [Ridge](../wq/models/forecast_experiment.py)

**15. Spark có trực tiếp huấn luyện hết các mô hình không?**

Dạ, Spark chuẩn bị dữ liệu quy mô lớn. Random Forest dùng scikit-learn, GRU dùng PyTorch. Với Ridge trên toàn bộ trạm, Spark chia dữ liệu theo trạm và mỗi nhóm huấn luyện bằng scikit-learn. Trên web, người dùng cũng có thể huấn luyện riêng một trạm.

**16. Chia tập có hợp lý không? Có nhìn trước tương lai không?**

| Dữ liệu | Train | Validation | Test |
|---|---|---|---|
| DO, pH, WQI | 2023–2024 | 01–06/2025 | 07–12/2025 |
| COD biển | 2017–2020 | 2021 | 2022 |

Dạ, nhóm giữ thứ tự thời gian. Train để học, validation để chọn cấu hình, test để báo cáo. Với ba chỉ số, cả thời điểm phát và nhãn phải trong kỳ đánh giá, còn lịch sử trước thời điểm phát có thể thuộc kỳ trước. Chuẩn hóa GRU và ngưỡng nền WQI được tính trên train. Phép thử này đánh giá tương lai tại các trạm có lịch sử. Muốn đánh giá trạm hoàn toàn mới cần giữ riêng một nhóm trạm hoặc lưu vực.

**17. Đầu vào và đầu ra từng mô hình là gì?**

| Bài toán | Lịch sử | Dự báo |
|---|---|---|
| DO, Ridge | Giá trị hiện tại, trễ 1/3/24 giờ và cùng giờ đích hôm trước | 1, 3, 6, 24 giờ |
| pH | 24 mốc giờ liên tiếp | 1 giờ |
| WQI | 7 ngày liên tiếp | 1 ngày |
| COD | 3 quan trắc quá khứ của trạm biển, có tính khoảng cách tháng | Đúng 3 tháng sau kỳ phát |

Với pH và WQI, mỗi bài toán dùng 20.000 cửa sổ train có đại diện các trạm đủ điều kiện. COD dùng 2.166 cửa sổ train. Random Forest có 64 cây, thử độ sâu 5 và 10. GRU có 16 đơn vị ẩn, chọn epoch theo RMSE validation. [Độ phủ](report/three_targets/coverage.csv)

**18. Điền khuyết khác dự báo ra sao?**

Dạ, điền khuyết ước tính giá trị thiếu ở mốc đã qua, dự báo ước tính mốc tương lai. Luồng online mặc định dùng LOCF, ưu tiên giá trị đã có trước đó, có phương án dựa vào cùng giờ hôm trước. Nhóm chọn Ridge để dự báo DO ở cấu hình 235 trạm. Khi mới bật Live, Ridge cần tối thiểu 97 mốc trên lưới 15 phút và đủ đặc trưng tại trạm. [Kết quả lựa chọn DO](report/validation_va_test_do.md)

**19. Mô hình nào tốt nhất?**

| Bài toán | RMSE test thấp nhất | RMSE | R² | Số mẫu test |
|---|---|---:|---:|---:|
| pH | Random Forest | 0,0561 | 0,9908 | 866.220 |
| WQI | Random Forest | 4,6842 điểm | 0,7139 | 37.553 |
| COD | GRU | 0,4996 mg/L | 0,3209 | 682 |

Dạ, em nêu rõ tiêu chí. RMSE phạt mạnh sai số lớn, còn MAE đo sai số tuyệt đối trung bình. Persistence đạt MAE thấp nhất cho pH và WQI. R² của COD còn thấp, và 682 cặp test đến từ 682 trạm biển. Không diễn giải R² là phần trăm dự báo đúng. [Bảng điểm 9 tổ hợp](report/three_targets/scores.csv)

**20. Bấm Dự báo ngay có train lại không?**

Dạ, **Dự báo ngay** dùng lịch sử và phương pháp đang chọn để suy luận. **Mô hình → Huấn luyện theo trạm** thực sự fit và đánh giá mô hình. **Kiểm chứng** đọc kết quả pH, COD, WQI lưu sẵn. Các cảm biến ngoài DO trên trang Dự báo dùng Persistence hoặc Seasonal Naive. Ba màn hình phục vụ ba mục đích khác nhau.

**21. Vì sao hiện 43.950, @25C, ngày 01/01/2026 và bốn chấm xanh?**

Đây là ví dụ trạm `USGS-01127768` trong bản lịch sử. Độ dẫn điện riêng tính bằng µS/cm quy về 25°C. Số đo cuối lúc 23:45 UTC ngày 31/12/2025 nên bốn mốc dự báo đều sang ngày 01/01/2026. Seasonal Naive lấy giá trị tại giờ đích của ngày trước. Ở mốc 00:45, ETL đã lấy trung bình 40.100 và 47.800 thành 43.950. Hai dòng nguồn có trạng thái Approved và Provisional. Cần kiểm tra định danh chuỗi cảm biến nếu muốn diễn giải sâu hơn về hai giá trị này.

<a id="tai"></a>
## Hiệu năng và người dùng

**22. Xử lý toàn bộ dữ liệu mất bao lâu? Vì sao cluster chậm hơn?**

Dạ, benchmark lịch sử 4 core cho 129,66 triệu giá trị mất 380,57 giây với Spark local và 541,74 giây với Spark cluster + HDFS. Cụm chạy cùng máy nên còn chi phí trao đổi, tuần tự hóa và ghi bản sao HDFS. Hai bài đo cũng khác hệ lưu trữ. Chưa thể suy ra tốc độ khi tăng số máy thật. [Kết quả](../benchmarks/results/batch_large.csv)

**23. Bao nhiêu người truy cập cùng lúc?**

Dạ, em đã kiểm tra 50 phiên WebSocket Streamlit độc lập, mỗi phiên nhận biểu đồ và làm mới một lần. Cả 50 thành công. Trong lần đo sau tối ưu trên Live, p95 mở trang là 10,76 giây và p95 làm mới khi dữ liệu chưa đổi là 3,59 giây. Bài thử 20 phiên trên dữ liệu lịch sử đạt 5,28 giây và 0,96 giây. Đây là kiểm thử ngắn trên máy dự án, chưa gồm trình duyệt vẽ hình và đường truyền Internet. [Mã đo](../benchmarks/bench_dashboard.py)

**24. Độ trễ Spark và độ trễ web có giống nhau không?**

Dạ, p95 nghĩa là khoảng 95% mẫu có độ trễ nhỏ hơn hoặc bằng mốc đó. Đợt Live thứ hai đo p95 khoảng 10 giây từ producer gửi đến khi ghi số đo vào PostgreSQL. Thời gian chờ USGS, xử lý ML và cập nhật trình duyệt là các phần khác. Trong benchmark có ML, 100 trạm, tải phát 1.000 bản tin/giây, hệ thống ghi đủ 45.000 bản ghi, thông lượng 898 dòng/giây và p95 khoảng 11,9 giây. [Kết quả streaming](../benchmarks/results/stream_stations.csv)

<a id="vn"></a>
## Áp dụng tại Việt Nam

**25. Có thể ước tính cho sông ở Việt Nam không?**

Dạ, nhóm đã làm tab **Mô hình → Trạm Việt Nam**. Em tải CSV của trạm, chọn thông số và hai ngày chia tập. Hệ thống so sánh Ridge, Persistence và Seasonal Naive theo RMSE validation từng kỳ, báo sai số test và dự báo 1/3/6/24 giờ. Đã kiểm thử chức năng với CSV mô phỏng 30 ngày. Độ chính xác ở sông Việt Nam cần được đo bằng số liệu địa phương, gồm cả mùa mưa và mùa khô.

**26. CSV cần gì? Có dùng COD, WQI hay dữ liệu tháng được không?**

Tab này nhận CSV tối đa 10 MB, có `station_id`, `ts` và cột được chọn trong `water_temp`, `specific_conductance`, `ph`, `dissolved_oxygen`, `turbidity`. Dùng lưới 15 phút, giờ địa phương UTC+7 nếu thiếu múi giờ. Web gợi ý gần 70/15/15 theo ngày khi đủ lịch sử, cho phép thay đổi. Cần tối thiểu 9 ngày và đủ cửa sổ hợp lệ. COD theo tháng và WQI theo ngày có quy trình riêng. WQI hiện dùng cách tính CCME của dự án. Muốn báo cáo theo tiêu chí Việt Nam phải đối chiếu phương pháp, đơn vị và ngưỡng áp dụng tại địa phương. [Định dạng CSV](../README.md#ước-tính-tại-trạm-việt-nam)

<a id="code"></a>
## Thầy bảo mở source thì mở đâu?

Trong VS Code bấm **Ctrl+P**, nhập đường dẫn kèm dòng, ví dụ `benchmarks/three_targets.py:176`.

| Cần chỉ | File và dòng |
|---|---|
| Docker, HDFS, Kafka, cấu hình Live | [docker-compose.yml](../docker-compose.yml), [.env.bigdata](../.env.bigdata), [docker-compose.live.yml](../docker-compose.live.yml) |
| Tải USGS, nạp HDFS, chạy ETL | [download_usgs.py](../ingestion/download_usgs.py) 71 · [ingest_hdfs.py](../batch/ingest_hdfs.py) 61 · [etl_usgs.py](../batch/etl_usgs.py) 41, 60, 104, 118 |
| Đọc Silver theo trạm và thời gian | [wq/io.py](../wq/io.py) 37, dùng PyArrow khi local và Spark khi đọc HDFS, sau đó trả pandas |
| Chia tập, đơn vị và ngưỡng | [contracts.py](../wq/contracts.py) 33, 62 · [wqi.py](../wq/wqi.py) 140 |
| Phát lại, lấy dữ liệu mới và gửi Kafka | [replay_producer.py](../ingestion/replay_producer.py) 120, 200 · [live_usgs.py](../ingestion/live_usgs.py) 29, 89, 96, 103, 124 |
| Spark đọc, khử trùng, ML, metrics, khởi chạy | [stream_processor.py](../streaming/stream_processor.py) 55, 78, 276, 349, 392 |
| Chuẩn bị và huấn luyện ba chỉ số | [forecast_targets.py](../batch/forecast_targets.py) 13 · [three_targets.py](../benchmarks/three_targets.py) 25, 98, 132, 176, 183 · [Notebook](../notebooks/du_bao_ba_chi_so.ipynb) |
| Ridge và nạp hệ số đã học | [forecast_experiment.py](../wq/models/forecast_experiment.py) 43, 63 · [forecasters_tv4.py](../wq/models/forecasters_tv4.py) 40, 65, 94 · [registry.py](../wq/models/registry.py) 15 |
| Train trên web, Việt Nam | [lab_view.py](../dashboard/lab_view.py) 15, 140 · [model_lab.py](../dashboard/model_lab.py) 18 · [forecast_vn.py](../batch/forecast_vn.py) 34 |
| API dự báo và thống kê | [api/main.py](../api/main.py) 183, 244 |
| Giao diện và tự cập nhật | [app.py](../dashboard/app.py) 152, 220, 313 · [target_view.py](../dashboard/target_view.py) |

<a id="demo"></a>
## Lệnh demo trên PowerShell

**27. Chạy từ đầu thế nào?** Mở Docker Desktop, chờ Engine. Chạy ở thư mục dự án. Build một lần khi máy chưa có image. Lệnh `build dashboard` tạo image dùng chung.

```powershell
Set-Location 'C:\duong-dan\BigData'
docker version
docker compose build dashboard
```

**Chọn một trong ba mục dưới đây.** Để trình bày liền mạch, ưu tiên web lịch sử khi cần 235 trạm và Live khi cần chứng minh cập nhật. Chuyển chế độ sẽ thay kho dữ liệu web đang đọc.

**A. Mở web 235 trạm đã nạp và HDFS trên máy dự án**

```powershell
docker compose --env-file .env.bigdata up -d --wait dashboard namenode datanode-1 datanode-2
Start-Process 'http://localhost:8501/'
```

Vào **Giám sát**, tắt **Chỉ trạm có dữ liệu** để xem cả danh mục. Nếu PostgreSQL mới và HDFS đã có Silver, dùng lệnh sau để nạp lịch sử. Hai khoảng ngày này từng giúp máy dự án có số đo ở đủ 235 trạm. Ngày kết thúc là cận trên mở theo UTC.

```powershell
docker compose --env-file .env.bigdata run --rm --no-deps data-init python -m batch.backfill_station_history --stations all --start 2025-07-01 --end 2025-07-04
docker compose --env-file .env.bigdata run --rm --no-deps data-init python -m batch.backfill_station_history --stations all --start 2025-12-29 --end 2026-01-01
```

**B. Chạy toàn bộ hạ tầng và phát lại lịch sử**

```powershell
docker compose --env-file .env.bigdata --profile hdfs --profile tools up -d
docker compose --env-file .env.bigdata --profile hdfs --profile tools ps -a
docker compose --env-file .env.bigdata logs -f --tail 20 producer stream-processor
```

Máy mới thiếu Raw cần đặt `$env:WQ_SKIP_DOWNLOAD = '0'` trước khi khởi tạo. Xem [hướng dẫn lần đầu](chay_va_xem_waterscope.md) để chạy ETL trước khi bật streaming. Bản nhỏ 10 trạm chạy bằng `docker compose --profile tools up -d`.

**C. Chạy USGS Live cùng Kafka UI**

```powershell
docker compose --env-file .env.bigdata -f docker-compose.yml -f docker-compose.live.yml --profile hdfs --profile tools up -d --wait
docker compose --env-file .env.bigdata -f docker-compose.yml -f docker-compose.live.yml logs -f --tail 20 producer stream-processor
```

Nhấn **Ctrl+C** để thoát xem log. Kiểm tra mốc đọc đã lưu bằng `(Get-Content -Raw data/live_usgs.json | ConvertFrom-Json).end`. Khi dịch vụ đã tắt nhiều ngày, producer cần thời gian để tải bù. Để quay lại lịch sử, chạy lệnh dừng sau rồi chạy mục A hoặc B.

```powershell
docker compose --env-file .env.bigdata -f docker-compose.yml -f docker-compose.live.yml --profile hdfs --profile tools stop
```

**28. Mở giao diện nào để chứng minh từng phần?**

| Mở | Thao tác |
|---|---|
| [Giám sát](http://localhost:8501/) | Bản đồ, số trạm có dữ liệu, biểu đồ trước/sau điền khuyết, mốc đo cuối |
| [Kiểm chứng](http://localhost:8501/?view=test) | Chọn pH, COD hoặc WQI, so sánh thực đo và dự báo |
| [Swagger](http://localhost:8000/docs) | Chọn GET → Try it out → Execute · [Danh sách trạm](http://localhost:8000/stations) |
| [Kafka UI](http://localhost:8090/) | Topics → chọn đúng topic → Messages và offsets |
| [Spark Master](http://localhost:8080/) | Xem số worker, core, bộ nhớ · [Worker 1](http://localhost:8081/) · [Worker 2](http://localhost:8082/) |
| [Spark ứng dụng](http://localhost:4040/) | Jobs, Stages, Structured Streaming khi driver chạy |
| [HDFS](http://localhost:9870/) | Datanodes → Utilities → Browse the file system · [Silver](http://localhost:9870/explorer.html#/wq/lake/silver/measurements) · [Dữ liệu Live](http://localhost:9870/explorer.html#/wq/lake/live/stream/measurements) |

**29. Xem CPU, RAM, tốc độ xử lý và độ trễ bằng lệnh nào?**

```powershell
docker stats --no-stream
docker compose --env-file .env.bigdata exec namenode hdfs dfs -count -h /wq/raw/usgs /wq/lake/silver/measurements
docker compose --env-file .env.bigdata logs data-init | Select-String 'bronze_s|silver_s|gold_s|total_s|bỏ qua ETL'
Import-Csv benchmarks/results/batch_large.csv | Where-Object { $_.stations -eq '235' } | Format-Table engine,mode,total_s,values_per_s
```

Theo dõi liên tục bằng `docker stats`. Để xem cập nhật qua API, dùng vòng lặp sau và nhấn **Ctrl+C** khi xong.

```powershell
while ($true) {
    $m = Invoke-RestMethod 'http://localhost:8000/pipeline/metrics?limit=3'
    Get-Date
    $m.totals
    $m.progress | Format-Table recorded_at,query_name,batch_id,num_input_rows,processed_rows_per_sec,trigger_ms
    $m.latency | Format-Table recorded_at,n_rows,n_stations,latency_p95_ms,db_write_ms,ml_ms,total_ms
    Start-Sleep -Seconds 10
}
```

Đo API và phiên web trong cửa sổ riêng. Lệnh Python cần Streamlit và Tornado trên máy chạy lệnh.

```powershell
$fmt = 'HTTP %{http_code} | TTFB %{time_starttransfer}s | Total %{time_total}s\n'
curl.exe -sS -o NUL -w $fmt 'http://localhost:8000/stations'
curl.exe -sS -o NUL -w $fmt 'http://localhost:8000/measurements?station_id=USGS-01400500&days=3'
curl.exe -sS -o NUL -w $fmt 'http://localhost:8000/stations/USGS-01400500/forecast?target=water_temp'
python -m benchmarks.bench_dashboard --users 20
```

Để đo cả thời gian trình duyệt vẽ biểu đồ, dùng F12 → Performance → Record → đổi trạm → Stop, đối chiếu sự kiện bấm với ảnh biểu đồ mới.

**30. Chạy huấn luyện ở đâu?** Khi trình bày, mở **Mô hình → Huấn luyện theo trạm → Dự báo theo thông số → DO → test → Huấn luyện và đánh giá**. Có thể chọn `USGS-01184000`. Dùng các lệnh sau nếu cần chạy lại thí nghiệm riêng. Lệnh đầu cần Python có PyTorch và dữ liệu đã chuẩn bị. Lệnh sau cần HDFS có Silver và cụm Spark còn tài nguyên.

```powershell
python -m benchmarks.three_targets --inputs data/forecast_inputs_235 --out data/report/demo_three_targets
docker compose --env-file .env.bigdata run --rm --no-deps data-init python -m wq.models.forecasters_tv4 --stations all --master spark://spark-master:7077 --out data/report/ridge_demo.csv
```

Hai lệnh xuất kết quả riêng. Trang Kiểm chứng đọc `docs/report/three_targets` và mô hình Ridge đang phục vụ đọc `models/forecaster_ridge_235.csv`.

<a id="mang"></a>
## Lỗi thường gặp và truy cập từ máy khác

**31. Vì sao hiện “API chưa kết nối”?**

Trang Giám sát cần lấy được cả `/meta` và `/stations`. Kiểm tra [health](http://localhost:8000/health) trước, sau đó kiểm tra danh sách trạm. Nếu API phản hồi chậm, xem PostgreSQL, log và RAM. Bản mới đợi API healthy và tự thử kết nối lại sau 10 giây. Lần kiểm tra trước từng gặp timeout tạm thời, sau đó chính container dashboard gọi cả ba API thành công.

```powershell
Invoke-RestMethod 'http://localhost:8000/health'
$tram = Invoke-RestMethod 'http://localhost:8000/stations'
$tram.Count
@($tram | Where-Object { $_.last_ts }).Count
docker compose --env-file .env.bigdata logs --tail 30 postgres api dashboard
```

**32. Máy khác cùng mạng mở được không?**

Dạ, Streamlit lắng nghe trên `0.0.0.0` và Docker công bố cổng 8501. Chạy `ipconfig`, lấy IPv4 hiện tại của Ethernet hoặc Wi-Fi rồi mở `http://<IPv4>:8501` trên máy cùng mạng. Kiểm tra tường lửa và việc mạng có cho thiết bị giao tiếp với nhau hay không.

**33. Nếu thầy dùng 4G hoặc mạng khác?**

Khi cần chia sẻ công khai để demo, mở một cửa sổ PowerShell riêng và chạy lệnh sau. Gửi URL HTTPS mới in trong terminal. Ai có URL đều truy cập được web. Giữ Docker và tiến trình chạy, nhấn **Ctrl+C** khi trình bày xong. [Hướng dẫn Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)

```powershell
docker run --rm cloudflare/cloudflared:latest tunnel --url http://host.docker.internal:8501
```

**Nếu mạng hoặc Docker có sự cố lúc trình bày** · [Video tổng quan](images/Demo_WaterScope.webm) · [Video dự báo](images/demo_du_bao_ba_chi_so.mp4) · [Ảnh giám sát](images/dashboard_monitoring.png) · [Ảnh Pipeline](images/dashboard_pipeline.png) · [Bảng điểm](report/three_targets/scores.csv).
