# WaterScope trên một máy và cụm mở rộng

## Chạy trên một máy

Mở PowerShell ở thư mục dự án. Chỉ chọn một cấu hình trên cùng bộ cổng. Nếu máy đang chạy bản hai worker và muốn giữ giao diện Spark Master, tiếp tục dùng bản đó. Không đổi project khi đang đọc dữ liệu cũ.

| Chế độ | Lệnh khởi động sau khi build | Giao diện |
|---|---|---|
| Một máy, Spark local hai luồng | `docker compose -p waterscope-single -f docker-compose.yml -f docker-compose.single.yml up -d` | 8501, 8000, 4040 |
| Một máy, Spark Master và hai Worker trong Docker | `docker compose up -d` | Thêm 8080, 8081, 8082 |
| 235 trạm, HDFS và dữ liệu phát lại | `docker compose --env-file .env.bigdata up -d` | Thêm 9870 |
| USGS Live và HDFS | `docker compose --env-file .env.bigdata -f docker-compose.yml -f docker-compose.live.yml up -d` | Topic, volume PostgreSQL và checkpoint Live riêng |

```powershell
docker compose build dashboard
docker compose -p waterscope-single -f docker-compose.yml -f docker-compose.single.yml up -d
docker compose -p waterscope-single -f docker-compose.yml -f docker-compose.single.yml ps -a
Invoke-RestMethod http://localhost:8000/health
(Invoke-RestMethod 'http://localhost:8000/pipeline/metrics?limit=1').totals
```

Để dừng bản một máy gọn nhẹ, dùng `docker compose -p waterscope-single -f docker-compose.yml -f docker-compose.single.yml down`. Giữ volume để tiếp tục dùng dữ liệu. Bản này có state và checkpoint riêng ở /state. Dữ liệu đọc từ Silver local. Cấu hình gốc vẫn mở được hai Worker. Các container trên một máy chia sẻ phần cứng, mất máy sẽ dừng cả cụm.

Để chạy 235 trạm, chuẩn bị Raw/Silver theo [hướng dẫn dữ liệu](chay_va_xem_waterscope.md). Tệp .env.bigdata mặc định bỏ qua tải bổ sung. Đặt `$env:WQ_REPLAY_CHUNK_DAYS = '7'` trước khi phát lại 235 trạm để giới hạn lượng dữ liệu đọc mỗi lần. Chỉ chia sẻ cổng giao diện với người được phép. Giữ PostgreSQL, Kafka, Spark, HDFS và API trong mạng tin cậy.

## Chọn ngày giờ và kiểm tra lại một dự báo

Trên [Giám sát](http://localhost:8501/), [Dự báo](http://localhost:8501/?view=forecast) hoặc [Cảnh báo](http://localhost:8501/?view=alerts), chọn **Gần nhất** hoặc **Tùy chọn**. Có thể chọn khoảng đến 180 ngày, từ giờ và đến giờ theo UTC, bước 15 phút. Giờ Việt Nam bằng UTC cộng 7 giờ. Dự báo theo yêu cầu lấy tối đa 48 giờ dữ liệu đến mốc kết thúc. Các nhãn dự báo sau mốc này là đầu ra. Bảng sai số chỉ chấm các dự báo lưu sẵn có số đo tương ứng trong khoảng chọn. Dự báo hồi cứu không thay thế đánh giá độc lập. Silver đã qua QC theo lô và một số quy tắc có thể tham chiếu mốc sau.

## Tài khoản quản trị

Người xem dùng dashboard mà không cần đăng nhập. Quản trị có một tài khoản cục bộ tên `admin`. Mỗi máy mới cần khởi tạo một lần. Trên Windows có Python và thư viện của dự án, chạy lệnh đầu nếu chưa có tài khoản. Lệnh thứ hai hiện mật khẩu ban đầu trong terminal riêng của người khởi tạo trên cùng máy. Không mở lệnh này khi đang chia sẻ màn hình.

```powershell
.\scripts\admin.ps1
.\scripts\admin.ps1 -Show
```

Có thể đặt hoặc đổi mật khẩu trực tiếp bằng `docker compose exec dashboard python -m dashboard.admin_auth` với đúng project đang dùng. Lệnh này yêu cầu nhập hai lần, vô hiệu hóa phiên cũ và xóa bản mật khẩu khởi tạo. Mật khẩu lưu dạng băm scrypt, riêng bản khởi tạo trên Windows được bảo vệ bằng DPAPI. Không đưa thư mục data/private hoặc data/tuning.json lên Git. Không chuyển các tệp này sang worker. Một phiên kéo dài 15 phút, tối đa 8 lần thử mỗi phút cho một tiến trình dashboard.

Vào [Quản trị](http://localhost:8501/?view=admin). Lưu cấu hình để API đọc ở yêu cầu mới và Spark đọc ở lô tiếp theo. Dashboard có bộ nhớ đệm ngắn. Dự báo lưu trước đó và cảnh báo cũ được giữ nguyên.

| Tham số | Tác dụng |
|---|---|
| Phương pháp | Mặc định theo Docker, LOCF, EWM, trung vị trượt hoặc trung vị tháng theo năm |
| Cửa sổ 2–96 mốc | Số mốc của trung vị trượt hoặc span EWM. Cả hai dừng điền khi cửa sổ hết quan trắc |
| Hệ số năm 0,1–1 | Trọng số giảm dần cho các năm trước. Ví dụ 1, 0,8 và 0,64 |
| Hệ số tăng lưu lượng 0,5–5 | Nhân với P99 độ tăng trong 1 giờ. Tăng hệ số sẽ yêu cầu mức tăng cao hơn |
| Ridge alpha 0,001–1.000 | Áp dụng khi huấn luyện lại ở Mô hình → Huấn luyện theo trạm. Không thay hệ số phục vụ có sẵn |

Nếu chạy nhiều máy, cấu hình đọc trên driver và truyền theo từng lô. Phải đồng bộ các bảng Parquet trước khi bật phương pháp theo năm.

## Đặc trưng và tín hiệu thủy văn

Bản mã trên Git không bao gồm hai tệp tổng hợp. Máy đang chạy đã có cả hai. Trên máy mới, tạo đặc trưng trước khi dùng cảnh báo lưu lượng và phương pháp theo năm. Với Silver 10 trạm, dùng `python -m batch.annual_features --root data/lake/silver/measurements`. Với Silver 235 trạm ở data/lake_235, chạy hai lệnh sau ở thư mục gốc. Khi thiếu bảng năm, các cảnh báo ngưỡng chất lượng nước vẫn hoạt động. Khi thiếu hồ sơ trung vị Live, Ridge phải đợi đủ dữ liệu hoặc dùng Persistence ở chế độ tự động.

```powershell
python -m batch.annual_features
python -m wq.live_history
```

Mục **Mô hình → Theo năm** so sánh từng tháng theo trạm, chỉ số và năm. Mô hình annual dùng trung vị tháng các năm trước, tối thiểu 672 số đo mỗi tháng, sau đó dùng LOCF nếu cần. EWM và trung vị trượt dùng số đo đã có của riêng trạm. Mục Huấn luyện theo trạm so sánh các phương pháp trên cùng mẫu che. Live có thêm hồ sơ trung vị theo khung 15 phút để khởi động Ridge khi thiếu lịch sử sau 2025. Các kết quả dùng hồ sơ này có hậu tố _silver trong bảng dự báo.

Chỉ số lưu lượng từ quan trắc đã QC, đơn vị ft³/s. Mốc tham chiếu là trung bình có trọng số của các phân vị cùng tháng ở các năm trước, yêu cầu tối thiểu 672 số đo lưu lượng và 672 độ chênh một giờ cho từng tháng tham chiếu. Bỏ qua tham chiếu âm, không đủ dữ liệu hoặc không có độ phân tán.

- FLOW_SURGE yêu cầu lưu lượng vượt P99 và mức tăng so với đúng một giờ trước vượt ngưỡng tăng đã điều chỉnh.
- FLOW_LOW_6H yêu cầu 25 mốc liên tiếp trong sáu giờ đều dưới P01.
- Nhật ký gộp các mốc liền kề theo trạm và quy tắc trong khoảng chọn. API /alerts giữ dữ liệu chi tiết mặc định. Thêm grouped=true và flow_only=true để xem từng đợt.

Đây là tín hiệu sàng lọc thực nghiệm. Chưa đối chiếu với nhãn lũ, hạn hay sự cố cảm biến. Phải kiểm tra bản tin chính thức trước khi kết luận. Dữ liệu phát lại chỉ mô tả quá khứ. Có thể rà soát lại bảng quan trắc bằng `docker compose exec -T api python -m batch.review_flow`. Lệnh chỉ thêm cảnh báo còn thiếu theo khóa trạm, thời gian, chỉ số và quy tắc.

## Đo khởi động

```powershell
python -m benchmarks.bench_startup
```

Mỗi lần tạo project độc lập, dùng cổng loopback 18000 và 18501, Kafka và PostgreSQL mới, Spark local hai luồng, 10 trạm, 1.200 bản ghi, cùng ảnh đã build và Silver local có sẵn. Lệnh đo từ trước Compose up, thăm dò khoảng 0,5 giây, kết thúc sau khi có batch_latency, rồi gỡ container thử và giữ volume. Không tính tải dữ liệu, build ảnh, thời gian mở trình duyệt hoặc cấp phát HDFS. Cần đủ RAM trống cho cụm thử.

| Mốc tính từ lệnh khởi động | Trước | Sau |
|---|---:|---:|
| API /health | 11,12 s | 6,81 s |
| Streamlit /_stcore/health | 14,92 s | 6,30 s |
| Danh mục có trạm | 20,86 s | 8,41 s |
| Thấy số đo qua pipeline/metrics | 48,58 s | 32,62 s |
| Lô đầu hoàn tất cả bước ML | 57,78 s | 49,36 s |

Đo một lần mỗi cấu hình ngày 26/12/2026. Số đếm có cache tối đa 5 giây. Mức 300 giây chưa tái hiện trong kịch bản này. Sau tối ưu, khởi tạo topic bằng Kafka AdminClient, rút ngắn chu kỳ kiểm tra khi khởi động, cho giao diện khởi động song song với API và bỏ qua tải lại khi Silver local có _SUCCESS cùng phân vùng Parquet. Đặt WQ_REUSE_SILVER=0 để trở lại quy trình kiểm tra tải và ETL ban đầu.

## Mở rộng sang máy vật lý khác

Xem [Hướng dẫn chạy từng bước trên máy A và B](gan_va_cum_spark.md) cho kịch bản 10 trạm và cách kiểm tra số tác vụ hoàn tất tại worker từ xa. Phần dưới là cách gọi Compose thủ công cho 235 trạm. Trước khi chạy, tạo data/worker-profiles trên máy worker, rồi sao chép hai bảng thống kê Parquet cần dùng vào đó.

Cấu hình mẫu dành cho các Docker Engine Linux trên mạng riêng có sẵn Docker Swarm và mạng overlay attachable tên waterscope-private. Các máy phải có cùng phiên bản mã, địa chỉ phân giải được giữa các container, kết nối driver hai chiều và HDFS dùng chung. Tạo mạng trên manager nếu chưa có bằng `docker network create --driver overlay --attachable waterscope-private`. Chỉ gắn các máy thuộc cùng cụm được tin cậy.

Trên máy điều phối, chạy từ thư mục dự án.

```powershell
docker compose --env-file .env.bigdata -f docker-compose.yml -f docker-compose.cluster.yml up -d
```

Trên mỗi máy bổ sung, đặt tên riêng và chạy worker.

```bash
WQ_NODE_NAME=worker-03 docker compose -f docker-compose.worker.yml up -d --build
```

Mở Spark Master trên cổng 8080 của máy điều phối và kiểm tra Worker mới ở trạng thái ALIVE, sau đó xem phân bố tác vụ ở 4040/executors/. Tăng WQ_STREAM_CORES nếu cần. Cấu hình mẫu chỉ mở rộng Spark, PostgreSQL, Kafka và NameNode vẫn phụ thuộc máy điều phối. Chưa đo trên nhiều máy vật lý.
