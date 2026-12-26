# WaterScope trên hai máy vật lý và thí nghiệm điền khuyết

## Dùng ngay trên máy hiện tại

Mở [Điền khuyết](http://localhost:8501/?view=imputation&station=USGS-01400500). Chọn trạm, tập validation hoặc test, khoảng ngày UTC và loại thông số. Chọn các mô hình cần so sánh, tỷ lệ che, mất theo đoạn hoặc ngẫu nhiên và seed. Bấm **Huấn luyện và so sánh**. Biểu đồ cho phép đổi tiêu chí, chọn ngày mất dữ liệu, bật từng đường, xem giá trị đo gốc và tải CSV. Tệp joblib tải từ đây chỉ dành cho trạm đã chọn.

[Giám sát](http://localhost:8501/) cho phép so sánh thêm ba trạm trong cùng khoảng thời gian và tải số đo CSV. [Pipeline](http://localhost:8501/?view=pipeline) lấy trạng thái thực từ Spark Master và số task từ các executor của ứng dụng streaming. [Quản trị](http://localhost:8501/?view=admin) cho phép thay đổi số bước, learning rate và số thông số dùng ở PGAIN. Không chia sẻ tài khoản quản trị hoặc mật khẩu trong lúc trình chiếu.

### Mô hình và kiểm chứng

- GAN có điều kiện dùng bộ phân biệt cho toàn bộ hàng dữ liệu. Mẫu thật và mẫu sinh có cùng vị trí thiếu tự nhiên. Bộ phân biệt học nhận ra hàng được thay một số giá trị đã biết bằng giá trị sinh.
- GAIN dùng bộ phân biệt từng ô và hé lộ một phần mặt nạ quan trắc theo [Yoon và cộng sự, 2018](https://proceedings.mlr.press/v80/yoon18a.html).
- PGAIN ở đây là biến thể dựa trên [PGAIN-VS cho cảm biến](https://std.vnuhcmjournal.com.vn/index.php/std/article/view/4080). Mỗi đầu ra chọn tối đa k thông số khác có tương quan Pearson tuyệt đối cao nhất trên tập train của chính trạm, k mặc định 2. Phạm vi là các thông số trong một trạm. Cách chọn và kiến trúc được điều chỉnh cho WaterScope.

Cả ba dùng hai mạng học đối kháng bằng NumPy, Adam, hàm mất mát tái tạo và tín hiệu từ bộ phân biệt. Generator dùng các kênh còn quan sát tại mốc đó, giá trị gần nhất trước mốc cần điền hoặc trung vị train và chu kỳ giờ, năm. Đây là điền khuyết đa biến. Dự báo các giờ tiếp theo vẫn dùng mô hình dự báo riêng. Năm thông số chất lượng nước được huấn luyện độc lập theo trạm, lưu lượng không được học bù. Các kênh có dưới 32 số đo train hoặc trạm chưa có mô hình giữ nguyên khoảng trống. Giá trị sinh bị giới hạn trong khoảng train nên cần thận trọng khi có cực trị mới. Luật cảnh báo lưu lượng tiếp tục dùng số đo thật.

Fit trên 2023–2024, validation từ tháng 1 đến hết tháng 6/2025, test sáu tháng cuối năm 2025. Trong một lượt, mọi mô hình nhận cùng mặt nạ. Chỉ tính sai số trên ô đã biết rồi bị che. Không chỉnh tham số theo kết quả test. Dữ liệu Silver có QC hồi cứu, nên điểm ngoại tuyến cần được đối chiếu với vận hành thực.

Đo trên 10 trạm ở validation, DO, tỷ lệ che 10%, seed 42. Mỗi kịch bản có 16.988 ô được che. Các số là RMSE, đơn vị mg/L.

| Loại mất | LOCF | GAN | GAIN | PGAIN |
|---|---:|---:|---:|---:|
| Theo đoạn, 4–96 mốc | 0,594 | 0,561 | 0,551 | 0,557 |
| Ngẫu nhiên | 0,106 | 0,279 | 0,254 | 0,244 |

LOCF chấm 16.987 ô cho mỗi kiểu, ba mạng chấm đủ 16.988. Một seed chưa đủ kết luận mô hình tốt nhất. Màn hình theo trạm cho phép chọn độ dài đoạn cố định nên có thể cho số khác bảng này.

Chạy lại trong container dashboard của bản một máy từ thư mục gốc. Đổi `docker compose exec -T dashboard` thành `docker compose -p waterscope-lan --profile hdfs -f docker-compose.yml -f docker-compose.cluster.yml exec -T dashboard` nếu đang dùng cụm hai máy.

```bash
docker compose exec -T dashboard python -m benchmarks.bench_imputation_tv3 --methods locf gan gain pgain --split valid --seeds 42 --out data/report/imputation-adversarial-valid.csv
docker compose exec -T dashboard python -m wq.models.imputers_tv3 --method pgain --stations core --out models/imputer_pgain.joblib
docker compose exec -T dashboard python -m wq.models.validate models/imputer_pgain.joblib
```

Có thể thay pgain bằng gan hoặc gain ở cả tên mô hình và tên tệp. Huấn luyện dùng thông số đã lưu của quản trị. Benchmark ở lệnh đầu dùng tham số chuẩn. Chỉ dùng joblib do bạn huấn luyện hoặc đã kiểm tra nguồn. Khi có đủ mô hình cho danh mục, admin có thể chọn phương pháp và lưu. Driver phát mô hình đến các executor qua Spark broadcast. API dùng cùng tệp trên máy A. Chọn lại **Theo Docker** để quay về phương pháp mặc định. Với 235 trạm, chuẩn bị Silver đầy đủ rồi dùng --stations all và --lake trỏ tới kho tương ứng. Khi huấn luyện phân tán, chỉ định --master spark://spark-master:7077, dùng Silver chung trên HDFS và bảo đảm còn core trống.

## Chạy hai máy vật lý

Đây là cấu hình mẫu cho hai Docker Engine Linux với Docker Compose v2.24.4 trở lên. Mỗi máy vật lý chạy một Docker Engine. Với laptop Windows, có thể dùng một máy ảo Ubuntu trên **mỗi laptop** và card mạng bridge, dùng IP LAN của Ubuntu trong các lệnh dưới. Hai VM trên cùng laptop chưa chứng minh được hai máy vật lý.

- **A** ví dụ 192.168.1.10 chạy Spark Master, hai worker nội bộ, driver, HDFS, Kafka, PostgreSQL và giao diện.
- **B** ví dụ 192.168.1.11 chạy thêm một worker tên wq-worker-02, 2 core và 2 GiB bộ nhớ Spark mặc định. Có thể thêm C với tên wq-worker-03 và tăng WQ_STREAM_CORES trên A.
- Kịch bản dùng lại Silver 10 trạm trên A. Producer đọc tại A. Spark ghi dữ liệu streaming và checkpoint lên HDFS dùng chung. Chỉ phần xử lý Spark được mở rộng qua máy khác. Các dịch vụ lưu trữ và điều phối vẫn phụ thuộc A.

Thay IP ví dụ bằng IP LAN thật. Dùng LAN riêng tin cậy hoặc VPN có định tuyến hai chiều. Theo [Docker overlay](https://docs.docker.com/engine/network/drivers/overlay/) và [yêu cầu Swarm](https://docs.docker.com/engine/swarm/swarm-tutorial/), cho phép TCP 2377 từ worker đến manager, TCP/UDP 7946 và UDP 4789 giữa các node. Mạng mã hóa bên dưới cần thêm IP protocol 50 (ESP). Không công khai các cổng này ra Internet. Link Cloudflare của dashboard chỉ phục vụ người xem.

### 1. Trên cả A và B

```bash
docker version
docker compose version
docker info --format '{{.Swarm.LocalNodeState}}'
hostname
hostname -I
git clone --branch feature/waterscope-operations --single-branch https://github.com/huynhquocthang1805/BigData.git WaterScope
cd WaterScope
git rev-parse HEAD
```

Hai máy cần cùng mã commit. Nếu đã có bản đang làm dở, dùng thư mục clone mới. Kiểm tra các cổng 8501, 8000, 8080–8082, 4040 và 9870 trên A. Dừng bản cũ khi cần giải phóng cổng. Nếu hai máy đã ở trong cùng Swarm, bỏ bước init và join. Không thay đổi Swarm đang dùng cho hệ thống khác.

### 2. Trên A, tạo Swarm nếu trạng thái là inactive

```bash
docker swarm init --advertise-addr 192.168.1.10
docker swarm join-token worker
```

Chép lệnh join từ terminal riêng của A sang B. Giữ kín token và không lưu trong Git.

### 3. Trên B, tham gia Swarm

Dùng lệnh join vừa nhận. Có thể nhập token kín như sau nếu B có nhiều card mạng.

```bash
read -rsp 'Worker token: ' TOKEN
docker swarm join --advertise-addr 192.168.1.11 --token "$TOKEN" 192.168.1.10:2377
unset TOKEN
```

### 4. Trên A, chuẩn bị mạng và Spark Master

```bash
docker node ls
docker network create --driver overlay --attachable --opt encrypted waterscope-private
bash scripts/cluster.sh controller
```

Chỉ tạo mạng một lần. Kết quả docker node ls cần có hai tên máy khác nhau ở trạng thái Ready. Lần đầu build cần Internet. Không gửi thư mục data/private sang máy B.

### 5. Trên B, chạy worker

```bash
bash scripts/cluster.sh worker wq-worker-02
docker compose -p waterscope-executor -f docker-compose.worker.yml ps
```

Nếu dùng imputer theo năm hoặc hồ sơ Silver cho Live, đồng bộ riêng hai tệp annual_features.parquet và live_profile_2023_2025.parquet từ data trên A vào data/worker-profiles trên B trước khi chạy. Thư mục này được gắn chỉ đọc. GAN, GAIN và PGAIN do admin chọn được phát từ A, không cần chuyển joblib thủ công.

### 6. Trên A, xác nhận B có làm việc rồi khởi động pipeline

```bash
bash scripts/cluster.sh verify wq-worker-02
bash scripts/cluster.sh run wq-worker-02
bash scripts/cluster.sh status
```

Lệnh verify gửi tác vụ PGAIN nhỏ đến các executor. Cần thấy wq-worker-02 trong completed tasks với số dương. Lệnh trả lỗi nếu B chỉ đăng ký nhưng chưa hoàn thành tác vụ. Nên chạy trước run khi các core còn trống. Sau run, mở [Spark Master trên A](http://localhost:8080/), [Executors](http://localhost:4040/executors/) và [Pipeline](http://localhost:8501/?view=pipeline). Với hai worker mặc định trên A và một trên B, dự kiến 3 worker và 6 core. Để chứng minh khi trình bày, đối chiếu docker node ls trên A, hostname và container trên B, sau đó số tác vụ trên B. Một ảnh Workers (3) không đủ xác định số máy vật lý.

Từ B mở http://192.168.1.10:8501 qua LAN tin cậy nếu máy A cho phép cổng này. Các trang quản lý bị giới hạn ở loopback trên A. Khi cần mở từ laptop khác, có thể chuyển tiếp qua SSH.

```bash
ssh -L 8080:127.0.0.1:8080 -L 4040:127.0.0.1:4040 -L 8501:127.0.0.1:8501 user@192.168.1.10
```

### Dừng, chạy lại và xử lý lỗi

- Trên B chạy `bash scripts/cluster.sh stop-worker wq-worker-02`. Trên A chạy `bash scripts/cluster.sh stop`. Giữ nguyên Swarm, mạng và volume. Lần sau bắt đầu từ controller, worker, verify, run.
- Nếu B không thấy spark-master, kiểm tra cả hai node đã Ready, mạng attachable, tên WQ_CLUSTER_NETWORK, đường truyền giữa hai máy và log `docker logs waterscope-executor-worker-1 --tail 60`.
- Nếu không còn core trống để verify, trên A dùng `docker compose -p waterscope-lan --profile hdfs -f docker-compose.yml -f docker-compose.cluster.yml stop stream-processor`. Sau khi kiểm tra, chạy lại lệnh run.
- Nếu driver không đọc được checkpoint, kiểm tra hai DataNode trên A, dung lượng RAM và kết nối HDFS từ executor. Lần khởi động đầu có thể lâu vì build ảnh và khởi tạo HDFS.
- Trên bản cài mới, tạo quản trị bằng `docker compose -p waterscope-lan --profile hdfs -f docker-compose.yml -f docker-compose.cluster.yml exec dashboard python -m dashboard.admin_auth`. Chỉ đăng nhập qua kết nối được bảo vệ.

Đã chạy thử một worker Docker bổ sung trên cùng máy và kiểm tra tác vụ PGAIN chạy qua Spark. Chưa kiểm chứng kết nối LAN giữa hai máy vật lý trong phiên này.
