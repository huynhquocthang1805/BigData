# Chạy WaterScope và xem dữ liệu trên Windows

WaterScope là web giám sát chất lượng nước của dự án BigData. Dữ liệu cảm biến USGS theo chu kỳ 15 phút đi qua Spark để làm sạch. Producer phát lại dữ liệu lịch sử qua Kafka, Spark Streaming xử lý rồi ghi vào PostgreSQL. FastAPI đọc PostgreSQL để cấp dữ liệu cho giao diện Streamlit.

## 1. Chuẩn bị

Mở Docker Desktop, dùng Linux containers với WSL 2 và chờ Docker Engine chạy. Dự án khuyến nghị cấp cho Docker ít nhất 4 CPU và 8 GB RAM khi chạy 10 trạm, hoặc 6 CPU và 12 GB RAM khi chạy 235 trạm. Lần build đầu cần Internet để tải image và thư viện. Python, Spark, Kafka và PostgreSQL chạy trong container.

Mở PowerShell tại thư mục chứa `docker-compose.yml`. Trên máy hiện tại, chạy các lệnh sau.

```powershell
Set-Location 'C:\duong-dan\BigData'
docker version
docker compose version
```

Khi `docker version` hiện cả **Client** và **Server**, chọn một trong các cách chạy bên dưới. Các link `localhost` mở bằng trình duyệt trên chính máy chạy Docker.

## 2. Chạy demo 10 trạm từ đầu đến cuối

```powershell
docker compose build dashboard
docker compose --profile tools up -d
docker compose ps -a
```

Lệnh build tạo image dùng chung cho các dịch vụ của dự án. Compose khởi động Spark, Kafka, PostgreSQL, API, dashboard và Kafka UI. Tác vụ `data-init` tải những tệp USGS còn thiếu và chạy ETL nếu chưa có Silver. Producer chờ ETL thành công rồi phát lại tập test từ tháng 7 đến tháng 12/2025.

Nếu lệnh `up` còn đang chờ, mở PowerShell thứ hai trong cùng thư mục để xem tiến độ.

```powershell
docker compose logs -f --tail 30 data-init producer stream-processor
```

Nhấn **Ctrl+C** để thoát phần xem log. Trong kết quả `ps -a`, `data-init` và `kafka-init` hiện **Exited (0)** khi đã hoàn thành. Sau đó mở [trạng thái API](http://localhost:8000/health) và [số liệu pipeline](http://localhost:8000/pipeline/metrics?limit=1). `"status":"ok"` xác nhận API kết nối được PostgreSQL. `totals.measurements` lớn hơn 0 xác nhận đã có số đo để xem. Log `[serving] ... rows=...` cho biết streaming đang ghi dữ liệu.

**Nếu chỉ cần trình chiếu kết quả pH, COD và WQI**, từ bước chuẩn bị chạy `docker compose up -d --build dashboard` rồi mở [Kiểm chứng](http://localhost:8501/?view=test). Trang này đọc kết quả có sẵn trong [thư mục thí nghiệm](report/three_targets/) nên có thể xem trước khi chạy Kafka và Spark.

## 3. Chạy cấu hình 235 trạm với HDFS

Đây là lựa chọn thay cho bước 2 khi cần trình diễn lưu trữ phân tán. Nếu đang chạy demo 10 trạm, dừng demo bằng `docker compose --profile tools down` để giải phóng các cổng. Hai cấu hình dùng chung cổng và mặc định dùng chung volume PostgreSQL và Kafka của dự án.

Trong bản hiện tại, `.env.bigdata` đặt `WQ_SKIP_DOWNLOAD=1` để dùng dữ liệu đã tải ở `data/raw/usgs_large`. **Trên một máy mới chưa có bộ raw này hoặc mới tải một phần**, chạy lệnh sau trong cùng phiên PowerShell trước các lệnh khởi động. Downloader sẽ kiểm tra và tải các tệp còn thiếu.

```powershell
$env:WQ_SKIP_DOWNLOAD = '0'
```

Khởi động HDFS và hai Spark worker trước. Chạy `data-init` ở chế độ hiện log để dành tài nguyên của cụm cho lần ETL đầu.

```powershell
docker compose build dashboard
docker compose --env-file .env.bigdata up -d --wait namenode datanode-1 datanode-2 spark-master spark-worker-1 spark-worker-2
docker compose --env-file .env.bigdata up --no-deps data-init
```

Khi thấy **data-init exited with code 0**, chạy tiếp. Chỉ định cả hai profile để bật HDFS và Kafka UI cùng lúc.

```powershell
docker compose --env-file .env.bigdata --profile hdfs --profile tools up -d
docker compose --env-file .env.bigdata --profile hdfs --profile tools ps -a
```

Mở [HDFS NameNode](http://localhost:9870/) để xem hai DataNode. Trong **Utilities → Browse the file system**, vào `/wq/raw/usgs` để xem dữ liệu đầu vào và `/wq/lake/silver/measurements` để xem dữ liệu đã chuẩn hóa theo trạm.

Nếu muốn màn hình Giám sát có sẵn ba ngày lịch sử cho các trạm có quan trắc trong Silver, chạy thêm lệnh sau. Lệnh ghi vào PostgreSQL từ ngày 1 đến hết ngày 3 tháng 7 năm 2025, theo UTC. Dòng `stations_with_observations` báo số trạm thực sự có số đo trong khoảng này.

```powershell
docker compose --env-file .env.bigdata run --rm --no-deps data-init python -m batch.backfill_station_history --stations all --start 2025-07-01 --end 2025-07-04
```

## 4. Mở từng giao diện

| Mở trong trình duyệt | Xem gì và thao tác ở đâu |
|---|---|
| [WaterScope · localhost:8501](http://localhost:8501/) | Web chính. Chọn **Giám sát**, bật **Chỉ trạm có dữ liệu**, chọn trạm và thông số để xem bản đồ, đường quan trắc 15 phút, các điểm điền khuyết và số đo gần nhất. |
| [Ví dụ giám sát một trạm](http://localhost:8501/?station=USGS-01400500&param=water_temp&days=3) | Mở phiên mới với trạm USGS-01400500, nhiệt độ nước và cửa sổ 3 ngày. |
| [Kiểm chứng pH, COD, WQI](http://localhost:8501/?view=test) | Trong **Dự báo và thực đo**, chọn chỉ số, trạm và mô hình để xem biểu đồ và sai số. Tab **WQI giữa các trạm** có bản đồ theo ngày. |
| [FastAPI Swagger · localhost:8000/docs](http://localhost:8000/docs) | Thử API ngay trên web. Mở một phương thức GET, bấm **Try it out → Execute** để xem JSON. |
| [Spark Master · localhost:8080](http://localhost:8080/) | Xem số worker hoạt động, CPU, bộ nhớ và ứng dụng Spark. |
| [Spark Worker 1 · localhost:8081](http://localhost:8081/) và [Worker 2 · localhost:8082](http://localhost:8082/) | Xem executor và tài nguyên của từng worker. |
| [Spark Streaming · localhost:4040](http://localhost:4040/) | Khi ứng dụng streaming đang chạy, mở **Structured Streaming** để xem truy vấn, micro-batch và tốc độ xử lý. |
| [Kafka UI · localhost:8090](http://localhost:8090/) | Cần profile `tools`. Vào **Topics → wq.sensor.raw → Messages** để xem bản tin cảm biến. Topic có 6 partition. |
| [HDFS NameNode · localhost:9870](http://localhost:9870/) | Cần profile `hdfs` ở bước 3. Xem DataNode, dung lượng và duyệt thư mục dữ liệu. |

Các mục sau cũng nằm trong thanh bên của [WaterScope](http://localhost:8501/).

| Mục | Thao tác và kết quả |
|---|---|
| **Dự báo** | Chọn trạm có dữ liệu, cảm biến và phương pháp, bấm **Dự báo ngay**. Kết quả có các mốc 1, 3, 6 và 24 giờ tính từ lịch sử của trạm. |
| **Cảnh báo** | Xem các lần vượt ngưỡng cùng trạm, thời điểm, giá trị và mức độ. Bảng có thể trống khi chưa phát sinh cảnh báo. |
| **Pipeline** | Xem số bản ghi, số dự báo, độ trễ p50/p95 từ producer tới PostgreSQL và thông lượng Spark theo thời gian. |
| **Mô hình** | Xem kết quả điền khuyết, benchmark dự báo và phần huấn luyện theo trạm. |

Để xem dữ liệu mà web sử dụng, mở [danh mục trạm và số đo mới nhất](http://localhost:8000/stations), [chuỗi đo 3 ngày của trạm USGS-01400500](http://localhost:8000/measurements?station_id=USGS-01400500&days=3), [nhật ký cảnh báo](http://localhost:8000/alerts) hoặc [chỉ số vận hành](http://localhost:8000/pipeline/metrics?limit=5). Kafka `localhost:9094` dùng cho Kafka client, còn PostgreSQL `localhost:5432` dùng cho SQL client.

## 5. Dừng sau khi xem

Dùng lệnh tương ứng với cấu hình đã chạy. Các lệnh này giữ lại volume dữ liệu.

```powershell
# Demo 10 trạm
docker compose --profile tools down

# Hoặc cấu hình 235 trạm
docker compose --env-file .env.bigdata --profile hdfs --profile tools down
```

## Tư liệu xem trực tiếp khi chưa mở Docker

[Video demo WaterScope](images/Demo_WaterScope.webm) · [Video kiểm chứng ba chỉ số](images/demo_du_bao_ba_chi_so.mp4) · [Ảnh Giám sát](images/dashboard_monitoring.png) · [Ảnh Dự báo](images/dashboard_forecast.png) · [Ảnh Pipeline](images/dashboard_pipeline.png) · [Ảnh Spark Master](images/spark_master_ui.png) · [Ảnh HDFS](images/hdfs_namenode_overview.png).
