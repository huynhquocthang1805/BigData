# Water Quality Monitoring, Imputation & Prediction — Big Data Pipeline

## Lấy bản WaterScope trên nhánh main

```bash
git clone --branch main --single-branch https://github.com/huynhquocthang1805/BigData.git WaterScope
cd WaterScope
docker compose up -d --build
```

Mở [WaterScope](http://localhost:8501/) khi API đã sẵn sàng. Bản demo dùng Silver 10 trạm có sẵn trong Git. Để triển khai nhiều máy, dùng [hướng dẫn cho 3 laptop qua Tailscale](docs/huong_dan_3_laptop_tailscale.md) từ bước 1, tránh chạy đồng thời hai bản trên cùng cổng.

[Báo cáo 16 phương pháp và mô hình](docs/report/bao_cao_tat_ca_mo_hinh.md) · [Điền khuyết theo từng seed](docs/report/tables/waterscope_dien_khuyet_theo_seed.csv) · [Dự báo 6 thông số](docs/report/tables/waterscope_du_bao_cam_bien.csv)

[Chạy trên hai máy vật lý và huấn luyện GAN, GAIN, PGAIN](docs/gan_va_cum_spark.md) · [So sánh điền khuyết](http://localhost:8501/?view=imputation) · [Theo dõi worker](http://localhost:8501/?view=pipeline)

[Hướng dẫn vận hành WaterScope](docs/van_hanh_waterscope.md) · [Chọn khoảng thời gian](http://localhost:8501/) · [Cảnh báo](http://localhost:8501/?view=alerts) · [Quản trị](http://localhost:8501/?view=admin)

Hệ thống Big Data giám sát chất lượng nước từ **dữ liệu cảm biến liên tục (15 phút) của USGS**:
thu thập → xử lý batch & streaming bằng **Apache Spark** → truyền dữ liệu thời gian thực qua **Apache Kafka**
→ **điền khuyết** (imputation) và **dự báo** (prediction) online → phục vụ qua **FastAPI** + **Streamlit dashboard**,
triển khai bằng **Docker Compose**.

> Bài tập lớn môn Big Data — nhóm 4 thành viên. Tài liệu chi tiết nằm trong [`docs/`](docs/).

## Bài nộp dự báo pH, COD và WQI

[Báo cáo thực nghiệm](output/pdf/du_bao_chat_luong_nuoc.pdf) · [Dashboard kiểm chứng trên máy chạy Docker](http://localhost:8501/?view=test)

| Chỉ số | Kỳ dự báo | Mô hình có RMSE test thấp nhất | MAE | RMSE | R² | Mẫu test |
|---|---|---|---:|---:|---:|---:|
| pH | 1 giờ | Random Forest | 0,0325 | 0,0561 | 0,9908 | 866.220 |
| COD | 3 tháng | GRU | 0,3389 mg/L | 0,4996 mg/L | 0,3209 | 682 |
| WQI | 1 ngày | Random Forest | 2,6102 điểm | 4,6842 điểm | 0,7139 | 37.553 |

pH và WQI dùng Silver của 235 trạm USGS, gồm 24.725.760 dòng. Trong kỳ test tháng 7–12/2025, có 226 trạm đủ lịch sử để chấm pH và 229 trạm đủ lịch sử để chấm WQI. Persistence đạt MAE thấp nhất cho pH (0,0310) và WQI (2,0158 điểm). COD lấy từ `monthly_ocean.csv`. Kỳ dự báo ba tháng có 682 cặp đủ lịch sử để chấm năm 2022, mỗi trạm biển đóng góp một cặp. [Phân tích các chỉ số](docs/report/ch5_du_bao_ba_chi_so.md) · [Bảng điểm đủ 9 tổ hợp](docs/report/three_targets/scores.csv)

Mã chuẩn bị dữ liệu nằm ở `batch/forecast_targets.py` và thí nghiệm nằm ở `benchmarks/three_targets.py`. Bản cập nhật này không kèm notebook, video và tệp kết quả chi tiết. Trang Kiểm chứng cần hai tệp predictions.parquet và wqi_daily.csv.gz trong docs/report/three_targets.

Để xem kết quả đã lưu, chạy `docker compose up -d dashboard` và mở mục **Kiểm chứng**. Chọn chỉ số, trạm và mô hình để xem sai số tại trạm. Thẻ **WQI giữa các trạm** có bản đồ theo ngày và biểu đồ so sánh trong khoảng ngày đã chọn. Thí nghiệm DO trên 235 trạm được trình bày riêng ở phần dưới.

## Kiến trúc

```mermaid
flowchart LR
    USGS[(USGS Water Data API<br/>235 trạm, 6 thông số, 15 phút)] -->|download_usgs.py| RAW[/data/raw: CSV/]
    RAW -->|Spark batch ETL| BRONZE[/bronze: Parquet long/] --> SILVER[/silver: Parquet wide, lưới 15'/]
    SILVER -->|train/valid| ML[Imputer TV3<br/>Forecaster TV4]
    SILVER -->|replay_producer.py| KAFKA{{Kafka topic<br/>wq.sensor.raw, 6 partitions}}
    KAFKA --> SS[Spark Structured Streaming<br/>QC + watermark + dedup]
    SS -->|lake_sink| LAKE[/lake/stream: Parquet/]
    SS -->|serving_sink foreachBatch| PG[(PostgreSQL)]
    SS -->|hourly_agg window 1h| PG
    ML -.->|nạp model .joblib| SS
    PG --> API[FastAPI :8000] --> DASH[Streamlit :8501]
    SILVER -->|pH giờ và WQI ngày| OFF[Benchmark ba mô hình]
    OCEAN[CSV quan trắc COD biển] -->|COD theo tháng| OFF
    OFF --> ART[Kết quả từng mẫu và từng trạm]
    ART --> DASH
    ART --> PDF[Báo cáo chỉ số]
```

Chi tiết thiết kế, lý do chọn công nghệ, sơ đồ triển khai: [`docs/architecture.md`](docs/architecture.md).

## Chạy nhanh (Docker)

Yêu cầu: Docker Desktop (Windows dùng WSL2), cấp cho Docker ≥ 4 CPU, ≥ 8 GB RAM.

```bash
docker compose build          # build image dự án (Python 3.12 + Spark 4.2.1 + connector Kafka/JDBC)
docker compose up -d          # tải dữ liệu USGS -> ETL -> Kafka -> Spark Streaming -> API -> Dashboard
docker compose ps
```

| Địa chỉ | Nội dung |
|---|---|
| http://localhost:8501 | WaterScope · Giám sát, Dự báo, Cảnh báo, Pipeline và Mô hình |
| http://localhost:8000/docs | REST API (Swagger) |
| http://localhost:8080 | Spark Master UI (2 worker) |
| http://localhost:4040 | Spark UI của ứng dụng streaming (tab Structured Streaming) |
| `docker compose --profile tools up -d kafka-ui` → http://localhost:8090 | Kafka UI |

Lệnh hay dùng: `make help` (hoặc xem [`Makefile`](Makefile)). Chạy lại demo từ đầu: `./scripts/reset_stream.sh`.

### Chế độ Big Data đầy đủ: 235 trạm + HDFS + Spark cluster

```bash
docker compose --env-file .env.bigdata up -d
```

Bật thêm HDFS (1 NameNode + 2 DataNode, http://localhost:9870), tải 235 trạm USGS về landing zone, nạp lên HDFS,
chạy ETL trên cụm Spark, streaming đặt checkpoint trên HDFS. Cần Docker ≥ 6 CPU / 12 GB RAM; lần tải đầu mất lâu
do giới hạn tốc độ của API USGS (script tự tiếp tục từ chỗ dừng). Chi tiết: [`docs/architecture.md`](docs/architecture.md).

### Mở giám sát và dự báo cho danh mục 235 trạm

WaterScope liệt kê toàn bộ danh mục PostgreSQL. Bộ lọc **Chỉ trạm có dữ liệu** thu hẹp danh sách xuống các trạm đã có quan trắc phục vụ. Khi HDFS đã có Silver của 235 trạm, chạy lệnh sau để nạp quan trắc của ba ngày đầu tháng 7 vào dashboard. Ngày kết thúc là cận trên mở, theo UTC.

```powershell
docker compose --env-file .env.bigdata run --rm --no-deps data-init python -m batch.backfill_station_history --stations all --start 2025-07-01 --end 2025-07-04
```

Lệnh ghi từng ngày, bổ sung mốc đo và ô cảm biến còn trống vào PostgreSQL, giữ giá trị đã có và các ô đã bị QC loại. Dòng cuối `stations_with_observations` cho biết bao nhiêu trạm trong danh mục có quan trắc trong khoảng đã chọn. Có thể nạp lại cùng kỳ hoặc đổi khoảng ngày. Checkpoint và watermark thuộc luồng Kafka–Spark riêng.

Ở **Dự báo**, chọn trạm, thông số, phương pháp rồi bấm **Dự báo ngay**. Danh sách thông số dựa trên quan trắc trong 48 giờ tính ngược từ mốc mới nhất của trạm. API tiếp tục dùng mô hình phục vụ đã cấu hình cho DO. Nhiệt độ nước, pH, độ dẫn điện riêng, độ đục và lưu lượng dùng giá trị cùng giờ ngày trước hoặc giá trị gần nhất theo lựa chọn. Màn hình ghi đơn vị và thời điểm đích ở 1, 3, 6 và 24 giờ. Ví dụ API cho nhiệt độ nước là `/stations/USGS-01400500/forecast?target=water_temp`. Dự báo lịch sử do streaming ghi hiện áp dụng cho DO.

Trong **Mô hình → Huấn luyện theo trạm**, chọn **Dự báo theo thông số** để so Ridge, Persistence và Seasonal Naive trên cùng tập đánh giá của trạm. Để chấm một thông số trên toàn bộ Silver bằng Spark và hiển thị bảng trong **Benchmark dự báo**, dùng ví dụ sau. Thay `water_temp` ở cả tên thông số và tên tệp khi đổi biến. Các mức MAE/RMSE dùng đơn vị riêng của từng cảm biến.

```powershell
docker compose --env-file .env.bigdata run --rm --no-deps data-init python -m benchmarks.bench_forecast --master spark://spark-master:7077 --split test --target water_temp --out data/report/forecast-water_temp-test.csv --per-station-out data/report/forecast-water_temp-test-stations.csv
```

![WaterScope giám sát trạm Connecticut River tại Thompsonville](docs/images/dashboard_monitoring.png)

## Nhận dữ liệu mới của 235 trạm và đo tải web

Bản mặc định phát lại Silver trong giai đoạn test. Với 235 trạm, `WQ_REPLAY_CHUNK_DAYS=7` giới hạn mỗi lượt đọc Silver vào RAM ở 7 ngày. Muốn chuyển sang quan trắc mới của USGS, chạy từ thư mục dự án sau khi đã build image. Hai chế độ dùng chung cổng web. Tệp bổ sung dùng cú pháp `!override` của Docker Compose, đã kiểm tra trên Compose 5.2.0. Sau khi sửa giao diện, chạy `docker compose restart dashboard` vì chế độ Docker đã tắt quét thay đổi file để giảm thời gian mở phiên.

```powershell
docker compose --env-file .env.bigdata -f docker-compose.yml -f docker-compose.live.yml up -d --wait
docker compose --env-file .env.bigdata -f docker-compose.yml -f docker-compose.live.yml logs -f --tail 20 producer stream-processor
```

Mở [Giám sát](http://localhost:8501/) để xem thời điểm đo của từng trạm. Trong **Pipeline**, đối chiếu thời điểm quan trắc với thời điểm Spark ghi số đo và độ trễ xử lý. API [metrics](http://localhost:8000/pipeline/metrics?limit=5) trả về số dòng và thời điểm từng đợt. Độ trễ p95 tính từ khi producer gửi đến lúc ghi PostgreSQL, chưa tính thời gian chuyển từ cảm biến đến USGS hoặc thời gian dựng biểu đồ. Khi mới bật, cần chờ danh mục trạm và đợt ghi đầu tiên. Ridge cần tối thiểu 97 mốc 15 phút và đủ đặc trưng đầu vào.

* [Producer](ingestion/live_usgs.py) đọc [USGS Continuous](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous) theo nhóm 20 trạm với tối đa 4 yêu cầu song song. Lần đầu lấy một giờ. Mỗi 15 phút lấy thêm các khoảng đã khép lại, mặc định chờ 45 phút để trạm gửi số liệu. Có thể đặt `WQ_DELAY_MINUTES` và `USGS_API_KEY` trong môi trường trước khi chạy.
* Sau khi Kafka xác nhận, producer lưu mốc đọc tại `data/live_usgs.json`. Khi chạy lại, nó tiếp tục theo từng đoạn tối đa một giờ. Mỗi lần đọc lại một giờ trước mốc để thu bù trạm chưa gửi. Một ô đã gửi giữ nguyên khi USGS sửa số liệu hoặc bổ sung cảm biến sau đó. Số trạm có quan trắc phụ thuộc từng kỳ. Đơn vị và lưới thời gian theo [hợp đồng dữ liệu](docs/data_contract.md).
* Chế độ mới dùng topic `wq.sensor.live`, volume `pgdata-live`, checkpoint `/wq/checkpoints/live` và Parquet `/wq/lake/live/stream/measurements`. Các tab thí nghiệm tiếp tục đọc Silver lịch sử và kết quả đã lưu. Nếu đặt lại kho dữ liệu cần quản lý cả mốc đọc, topic và checkpoint tương ứng.

Để trở lại web với dữ liệu lịch sử đã lưu, dừng chế độ thu mới rồi khởi động dịch vụ web của bản demo. Giữ nguyên các volume.

```powershell
docker compose --env-file .env.bigdata -f docker-compose.yml -f docker-compose.live.yml stop
docker compose --env-file .env.bigdata up -d --wait dashboard namenode datanode-1 datanode-2
```

Đo đồng thời 20 phiên Streamlit bằng Python trên máy có Streamlit và Tornado. Lệnh mở các WebSocket riêng, yêu cầu biểu đồ, đợi một chu kỳ tự làm mới và báo p50/p95, lỗi cho từng lượt. Thời gian tính đến khi nhận xong kết quả từ máy chủ, chưa gồm trình duyệt vẽ hình hay đường truyền Internet.

```powershell
python -m benchmarks.bench_dashboard --users 20
```

## Ước tính tại trạm Việt Nam

Vào **Mô hình → Trạm Việt Nam**, tải CSV tối đa 10 MB, chọn trạm và hai ngày chia tập. File cần `station_id`, `ts` và một cột số liệu theo đúng đơn vị. Ví dụ minh họa định dạng cho DO (mg/L) và pH:

```csv
station_id,ts,dissolved_oxygen,ph
VN01,2025-01-01 07:00,6.2,7.1
VN01,2025-01-01 07:15,6.3,7.2
```

Thời gian không có múi giờ được hiểu theo giờ Việt Nam. Mỗi trạm chỉ có một dòng cho mỗi mốc 15 phút. Các cột khác được hỗ trợ gồm `water_temp` (°C), `specific_conductance` (µS/cm ở 25°C) và `turbidity` (FNU). Cần đủ lịch sử cho cả ba tập, nên bao phủ các mùa mưa và khô. Dữ liệu lấy mẫu theo tháng cần bài toán riêng.

```powershell
python -m batch.forecast_vn --input data/vn.csv --target dissolved_oxygen --valid-from 2025-01-01 --test-from 2025-07-01
```

Điều chỉnh mốc theo dữ liệu thực. Trước ngày validation là train, từ validation đến trước test là validation, phần còn lại là test. Mỗi trạm và mỗi kỳ 1, 3, 6 và 24 giờ chọn mô hình có RMSE validation thấp nhất trong Ridge, Persistence và Seasonal Naive. File `data/report/vn_forecast.csv` ghi sai số test, số mẫu, thời điểm và giá trị dự báo từ quan trắc cuối. Ô dự báo trống khi thiếu đặc trưng. Kết quả chỉ đánh giá từng cảm biến tại trạm đã huấn luyện. Cần dữ liệu đối chứng của địa phương để kết luận về độ chính xác, đặc biệt khi chuyển sang lưu vực khác.

## Kết quả nổi bật (máy thử 4 vCPU — xem [`benchmarks/README.md`](benchmarks/README.md))

| Hạng mục | Kết quả |
|---|---|
| Batch ETL 23,8 triệu giá trị | 139 s (1 core) → 49 s (4 core), tăng tốc 2,84×; 47,7 triệu giá trị trong 112 s |
| Dữ liệu thật 235 trạm USGS, 130 triệu giá trị trên HDFS | pandas hết bộ nhớ; Spark local 381 s, cụm Spark + HDFS 542 s |
| Streaming Kafka → Spark → PostgreSQL | bền vững tới 8.000 msg/s, độ trễ p50 3,3 s / p95 4,0 s; trần ≈ 18.000 bản ghi/s |
| Chịu lỗi | kill Spark giữa chừng + 1% dữ liệu trễ + 0,5% trùng ⇒ 0 mất, 0 trùng (2.866/2.866 bản ghi) |

## Cấu trúc thư mục & người phụ trách

| Thư mục | Nội dung | Phụ trách |
|---|---|---|
| `wq/contracts.py`, `docs/data_contract.md` | Data contract dùng chung (tên cột, đơn vị, ngưỡng, split, Kafka schema) | TV1 |
| `ingestion/download_usgs.py` | Tải dữ liệu USGS (OGC API) | TV2 (TV1 dựng khung) |
| `batch/etl_usgs.py` | Spark batch ETL raw → bronze → silver → gold | TV2 (TV1 dựng khung) |
| `ingestion/replay_producer.py` | Kafka producer phát lại dữ liệu như cảm biến thật | TV1 |
| `streaming/stream_processor.py` | Spark Structured Streaming (QC, watermark, dedup, sink, ML online, metrics) | TV1 |
| `wq/models/base.py`, `registry.py` | Interface mô hình + nạp model theo cấu hình | TV1 |
| `wq/models/baselines.py` | Baseline LOCF / nội suy / persistence / seasonal-naive | TV1 → TV3, TV4 so sánh |
| `wq/models/imputers_*.py`, `notebooks/` | Mô hình điền khuyết + thí nghiệm che dữ liệu | TV3 |
| `wq/models/forecasters_*.py`, `notebooks/` | Mô hình dự báo (XGBoost/LSTM) + đánh giá | TV4 |
| `api/`, `dashboard/` | FastAPI + Streamlit | TV1 (khung) + TV2 (trang giám sát) |
| `docker-compose.yml`, `docker/`, `deploy/` | Triển khai | TV1 |
| `benchmarks/` | Đo hiệu năng batch/streaming | TV1 |
| `wq/models/validate.py` | Kiểm tra mô hình TV3/TV4 bàn giao trước khi tích hợp | TV1 |
| `batch/ingest_hdfs.py`, `wq/io.py` | Nạp dữ liệu lên HDFS; đọc data lake (local hoặc HDFS) thành pandas | TV1 |
| `tests/` | Unit test (pytest) | cả nhóm |

## Tài liệu

- [`docs/TEAM_TASKS.md`](docs/TEAM_TASKS.md) — **việc, tiêu chí đạt và trạng thái của TV2, TV3, TV4**; quy trình PR và review tự động
- [`docs/TV1_GUIDE.md`](docs/TV1_GUIDE.md) — **hướng dẫn từng bước cho TV1** (chạy, hiểu, làm tiếp, demo, Q&A bảo vệ)
- [`docs/team_plan.md`](docs/team_plan.md) — phân công chi tiết, sản phẩm bàn giao, lịch 4 tuần
- [`docs/01_danh_gia_tai_lieu.md`](docs/01_danh_gia_tai_lieu.md) — đánh giá 2 bài báo tham khảo + bài mẫu BKByte
- [`docs/architecture.md`](docs/architecture.md) — kiến trúc & quyết định thiết kế
- [`docs/data_contract.md`](docs/data_contract.md) — hợp đồng dữ liệu giữa các module
- [`docs/kickoff_tv1.md`](docs/kickoff_tv1.md) — chương trình họp khởi động, các quyết định cần chốt
- [`docs/report/`](docs/report/) — bản nháp các chương báo cáo TV1 phụ trách
- [`benchmarks/README.md`](benchmarks/README.md) — phương pháp & kết quả đo hiệu năng

## Dữ liệu

Thực nghiệm chính xét 235 trạm USGS giai đoạn 01/2023–12/2025, với khoảng 130 triệu giá trị đo thô và 24.725.760 dòng Silver trên lưới 15 phút. Dữ liệu gồm nhiệt độ nước (00010), độ dẫn điện riêng (00095), pH (00400), oxy hòa tan (00300), độ đục (63680) và lưu lượng (00060). [Danh mục 235 trạm](config/stations_large.json)

Cấu hình Big Data dùng `.env.bigdata`, Spark và HDFS. Chia tập theo thời gian với train 2023–2024, validation nửa đầu 2025 và test nửa cuối 2025. Báo cáo ghi số trạm và số quan trắc chấm được cho từng thí nghiệm. Cấu hình demo mặc định dùng bộ 10 trạm. [Kết quả DO và lệnh chạy ba kịch bản](docs/report/validation_va_test_do.md)
