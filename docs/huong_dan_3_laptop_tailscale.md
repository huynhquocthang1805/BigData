# WaterScope trên 3 laptop qua Tailscale

Mục tiêu demo là 3 Docker Engine trên 3 laptop, 4 Spark Worker và tối đa 8 core cho Spark Streaming. Máy A giữ dữ liệu và chạy các dịch vụ chính. B và C thực thi tác vụ Spark. Có thể đặt ba máy ở ba mạng Internet khác nhau nếu cả ba liên lạc hai chiều qua Tailscale và kiểm tra overlay thành công.

| Máy | Dịch vụ | Worker Spark | Core Spark | RAM khai báo cho worker |
| --- | --- | ---: | ---: | ---: |
| A | Swarm manager, Spark Master, driver, Kafka, HDFS, PostgreSQL, API, dashboard | 2 | 4 | 4 GiB |
| B | Swarm worker và Spark Worker `wq-worker-02` | 1 | 2 | 2 GiB |
| C | Swarm worker và Spark Worker `wq-worker-03` | 1 | 2 | 2 GiB |
| Tổng | 3 máy vật lý | 4 | 8 | 8 GiB |

Bản này phát lại Silver 10 trạm có sẵn trong Git. Hai DataNode HDFS cùng nằm trên A. Nếu A tắt, cụm mất các dịch vụ trung tâm. Lệnh `python -m batch.train_network --workers 6` tạo 6 tiến trình trên một máy. Để chứng minh xử lý phân tán, dùng kiểm tra tác vụ Spark ở bước 7 và 8. Thêm worker không tự chuyển huấn luyện GAN sang nhiều máy.

**Chia việc cho ba người**

| Người thao tác | Thứ tự các mục |
| --- | --- |
| A | 1 → 2 → 3 → 4 → chờ B, C vào Swarm → cuối mục 5 → 6.1 → chờ B, C bật worker → 7 → 8 |
| B | 1 → 2 → 3 → nhận token từ A → 5 → chờ A xong 6.1 → 6.2 → 6.4 → 8 |
| C | 1 → 2 → 3 → nhận token từ A → 5 → chờ A xong 6.1 → 6.3 → 6.4 → 8 |

Đã kiểm tra [commit c737b215](https://github.com/huynhquocthang1805/BigData/tree/c737b2157ac1b65322cd4958113c451a4bab86ed), cấu hình Compose và dữ liệu có trong Git. Chưa kiểm tra đường truyền thực giữa ba laptop. Thực hiện đúng thứ tự 1–8. Dừng ở bước bị lỗi và xem phần xử lý bên dưới.

## 1. Cả ba máy · Chọn đúng Docker Engine

Các bước dưới đây tạo bản riêng tại `~/WaterScope3` trong Ubuntu 24.04. Trên mỗi máy, kiểm tra Docker Engine, systemd, RAM và kết nối Tailscale trước khi khởi động cụm.

**PowerShell**, kiểm tra từng laptop.

```powershell
wsl.exe --list --verbose
```

Nếu chưa có Ubuntu, mở PowerShell quản trị và chạy `wsl.exe --install -d Ubuntu-24.04`. Khởi động lại nếu Windows yêu cầu, tạo tài khoản Ubuntu rồi kiểm tra cột VERSION bằng 2. [Hướng dẫn WSL](https://learn.microsoft.com/windows/wsl/install).

Trên A, nếu Docker Desktop đang chạy bản một máy, lưu công việc và dừng bản đó trước khi demo. Chạy lệnh sau tại đúng thư mục dự án cũ trong PowerShell. Bước này làm gián đoạn giao diện cũ và giữ lại volume.

```powershell
docker context show
docker compose ps
docker compose stop
```

Thoát Docker Desktop trong thời gian chạy cụm. Tắt WSL Integration cho distro sẽ dùng. [Docker lưu ý khả năng xung đột giữa hai daemon](https://docs.docker.com/desktop/features/wsl/). Mỗi laptop chỉ dùng một Docker Engine Linux trong môi trường cài Tailscale. Nếu có Ubuntu cài trực tiếp hoặc máy ảo Ubuntu riêng trên mỗi laptop thì có thể dùng luôn, bỏ qua WSL.

**Từ đây đến cuối, các khối bash chạy trong Ubuntu.** Vào Ubuntu bằng `wsl.exe -d Ubuntu` hoặc dùng đúng tên distro từ danh sách. Giữ cửa sổ Ubuntu mở, cắm nguồn và tắt chế độ ngủ trong lúc demo.

```bash
hostname
head -3 /etc/os-release
ps -p 1 -o comm=
free -h
nproc
df -h ~
```

Cần thấy `systemd` để dùng các lệnh dịch vụ bên dưới. Nếu thiếu, làm theo [hướng dẫn systemd của Microsoft](https://learn.microsoft.com/windows/wsl/systemd). A nên có 16–32 GB RAM vật lý, B và C từ 8 GB mỗi máy. Còn cần RAM cho JVM, Python, HDFS, Kafka và hệ điều hành. Nếu máy có đủ RAM, có thể cấp WSL khoảng 10–12 GiB trên A bằng [cấu hình WSL](https://learn.microsoft.com/windows/wsl/wsl-config). Giữ đủ RAM cho Windows. Áp dụng thay đổi trước khi dựng cụm vì `wsl.exe --shutdown` dừng mọi distro.

### Cài Docker trong Ubuntu 24.04 sạch

Bỏ qua cài đặt nếu đã có Docker Engine Linux phù hợp. Dùng một bộ gói nhất quán. Các gói Ubuntu sau có trong danh mục A đã kiểm tra. Nếu máy đã cài Docker CE, dùng [bộ plugin đi kèm Docker CE](https://docs.docker.com/engine/install/ubuntu/).

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2 docker-buildx git curl ca-certificates openssl
sudo systemctl enable --now docker
hash -r
command -v docker
sudo docker version
sudo docker compose version
sudo docker buildx version
sudo docker info --format 'Engine={{.Name}} OS={{.OperatingSystem}} Swarm={{.Swarm.LocalNodeState}}'
```

Kỳ vọng `/usr/bin/docker`, OS Ubuntu và Compose hỗ trợ [!override](https://docs.docker.com/reference/compose-file/merge/) (dùng bản 2.24.4 trở lên). Nếu hiện `docker-desktop` hoặc đường dẫn Docker ở `/mnt/c/`, kiểm tra lại daemon. Tất cả lệnh Docker bên dưới dùng `sudo`, không cần thêm người dùng vào nhóm docker.

## 2. Cả ba máy · Tailscale trong cùng Ubuntu với Docker

Máy A mời hai thành viên tin cậy vào cùng tailnet tại [Users](https://login.tailscale.com/admin/users). Mỗi người đăng nhập tài khoản riêng. Với phương án này, ngắt Tailscale trên Windows trước khi kết nối từ WSL, tránh định tuyến qua hai VPN lồng nhau. Nếu đang phụ thuộc kết nối đó để điều khiển máy từ xa, hãy chuẩn bị truy cập tại chỗ trước. [Ghi chú Tailscale về WSL 2](https://tailscale.com/docs/install/windows/wsl2).

Nếu Ubuntu chưa cài Tailscale, dùng [bộ cài Linux chính thức](https://tailscale.com/docs/install/linux). Đọc tệp trước khi chạy.

```bash
curl -fsSL https://tailscale.com/install.sh -o /tmp/waterscope-tailscale-install.sh
less /tmp/waterscope-tailscale-install.sh
sudo sh /tmp/waterscope-tailscale-install.sh
```

Nhấn `q` để thoát less. Trên từng máy, chạy và mở đường dẫn đăng nhập nếu được yêu cầu.

```bash
sudo systemctl enable --now tailscaled
sudo tailscale up
tailscale status
tailscale ip -4
ip -br -4 address show tailscale0
```

Ghi lại **IP của chính Ubuntu** từng máy. Trên mỗi máy, nhập lần lượt IP hai máy còn lại khi được hỏi.

```bash
for i in 1 2; do
  read -rp "IP Tailscale cua may khac $i: " PEER
  tailscale ping --c 3 "$PEER"
done
```

Kiểm tra cả B ↔ C. Kết nối direct thường cho độ trễ thấp hơn relay. [Các kiểu kết nối Tailscale](https://tailscale.com/docs/reference/connection-types). Ping thành công vẫn cần kiểm tra TCP và overlay.

**Giới hạn truy cập**. Chỉ cho ba node tin cậy sử dụng các cổng sau qua `tailscale0`, kiểm tra cả [chính sách tailnet](https://tailscale.com/docs/features/access-control/grants) và tường lửa máy. Không mở trên router, không chuyển tiếp ra Internet. Cờ `--data-path-addr` không thay cho tường lửa. [Cổng Swarm theo Docker](https://docs.docker.com/engine/swarm/swarm-tutorial/).

| Luồng | Mục đích |
| --- | --- |
| B, C → A TCP 2377 | Tham gia và điều khiển Swarm |
| A ↔ B ↔ C, đủ từng cặp, TCP và UDP 7946 | Phát hiện node |
| A ↔ B ↔ C, đủ từng cặp, UDP 4789 | VXLAN của mạng overlay |
| B, C → A TCP 8501 | Chỉ khi cần xem dashboard trên mạng riêng |

## 3. Cả ba máy · Lấy cùng phiên bản

Chạy một lần trong thư mục home của mỗi Ubuntu. Nếu đã có thư mục cùng tên, kiểm tra bản có sẵn hoặc dùng tên mới và điều chỉnh đường dẫn ở các bước tiếp theo. Không reset thư mục Windows đang làm việc.

```bash
cd ~
git clone --filter=blob:none --sparse --single-branch --branch main \
  https://github.com/huynhquocthang1805/BigData.git WaterScope3
cd ~/WaterScope3
git rev-parse HEAD
```

So sánh kết quả `git rev-parse HEAD` giữa ba máy. Nếu main vừa thay đổi trong lúc clone, dùng `git pull --ff-only origin main` tại các bản clone mới rồi kiểm tra lại để cả ba dùng cùng commit.

**Chỉ máy A** lấy thêm dữ liệu và mã dịch vụ.

```bash
cd ~/WaterScope3
git sparse-checkout set .streamlit api batch benchmarks config dashboard deploy docker docs/report/three_targets ingestion models scripts streaming wq data/lake/silver/measurements data/report
test -f data/lake/silver/measurements/_SUCCESS && echo "Silver ready"
find data/lake/silver/measurements -type f -name '*.parquet' | wc -l
sudo ss -lntp | grep -E ':(8000|8080|8081|8082|8501|4040|9870)\b' || true
```

Cần hiện `Silver ready`, 10 tệp Parquet và các cổng trên A còn trống. Kho mới không tự chứa mô hình joblib đã huấn luyện cho 235 trạm ở máy Windows.

**Chỉ B và C** lấy mã cần cho executor. Không phải tải Silver, không sao chép tài khoản quản trị hay tệp riêng tư của A.

```bash
cd ~/WaterScope3
git sparse-checkout set batch config docker models scripts streaming wq
mkdir -p data/worker-profiles
```

## 4. Chỉ A · Khởi tạo Swarm

```bash
IP_A=$(tailscale ip -4)
echo "$IP_A"
sudo docker info --format 'Swarm={{.Swarm.LocalNodeState}} Manager={{.Swarm.ControlAvailable}} Addr={{.Swarm.NodeAddr}}'
```

Chỉ khởi tạo khi trạng thái là `inactive`, IP hợp lệ và thuộc `tailscale0`. Nếu A là manager của đúng cụm, bỏ qua init. Nếu đã thuộc Swarm khác, không tự ý rời hoặc khởi tạo lại.

```bash
sudo docker swarm init --advertise-addr "$IP_A" --data-path-addr "$IP_A" --listen-addr "$IP_A:2377" >/dev/null
sudo docker node ls
sudo docker swarm join-token -q worker
```

Lệnh cuối in token bí mật. Gửi riêng cho B và C, không chụp màn hình hoặc ghi vào Git. Cả hai dùng chung worker token. Giữ riêng token manager. [Khởi tạo Swarm](https://docs.docker.com/reference/cli/docker/swarm/init/).

## 5. Chỉ B và C · Mỗi người tham gia một lần

```bash
IP_SELF=$(tailscale ip -4)
read -rp 'IP Tailscale Ubuntu A: ' IP_A
```

```bash
echo "$IP_SELF -> $IP_A"
sudo docker info --format 'Swarm={{.Swarm.LocalNodeState}} Addr={{.Swarm.NodeAddr}}'
timeout 5 bash -c "true > /dev/tcp/$IP_A/2377" && echo "TCP 2377 OK"
```

Chỉ tiếp tục khi thấy `TCP 2377 OK` và Swarm còn `inactive`. Nếu đã tham gia đúng cụm, bỏ qua bước join. Dán cả khối rồi nhập riêng token khi được hỏi.

```bash
join_waterscope() {
  local token
  sudo -v || return
  read -rsp 'Worker token: ' token
  printf '\n'
  sudo docker swarm join --advertise-addr "$IP_SELF" --data-path-addr "$IP_SELF" \
    --token "$token" "$IP_A:2377"
}
join_waterscope
```

**Quay lại A** để kiểm tra.

```bash
sudo docker node ls
sudo docker node inspect $(sudo docker node ls -q) --format '{{.Description.Hostname}} {{.Status.Addr}} {{.Status.State}} {{.Spec.Role}}'
```

Cần 3 node Ready, 3 IP Tailscale khác nhau, một manager và hai worker. Các tên có thể khác ví dụ quangga, laptop-b, laptop-c. Khi cả hai đã vào, có thể [đổi worker token](https://docs.docker.com/reference/cli/docker/swarm/join-token/) trên cụm mới bằng `sudo docker swarm join-token --rotate -q worker >/dev/null`. Node đã tham gia vẫn giữ tư cách thành viên.

## 6. A tạo mạng và chạy Spark, sau đó B và C khởi động worker

### 6.1. Chỉ máy A

Kiểm tra mạng hiện có. Với cụm mới chưa có `waterscope-private`, chạy khối tạo mạng đúng một lần.

```bash
sudo docker network ls
ip link show tailscale0
```

```bash
sudo docker network create --driver overlay --attachable \
  --opt com.docker.network.driver.mtu=1200 waterscope-private
sudo docker network inspect waterscope-private --format '{{.Driver}} {{.Scope}} attachable={{.Attachable}} {{json .Options}}'
```

Kỳ vọng `overlay swarm attachable=true`. Nếu gặp mạng trùng tên, chỉ dùng lại khi xác nhận đúng mạng của dự án. Không xóa mạng đang có container khác.

Dùng [overlay attachable](https://docs.docker.com/engine/network/drivers/overlay/) vì dự án chạy Docker Compose riêng trên từng máy. Tailscale mã hóa lưu lượng giữa các node. Hướng dẫn này chọn [MTU](https://docs.docker.com/reference/cli/docker/network/create/) 1200 làm điểm khởi đầu cho IPv4, chừa chỗ cho VXLAN trên [Tailscale có MTU 1280](https://tailscale.com/docs/reference/troubleshooting/network-configuration/tcp-connection-two-devices). Đây là giá trị thử nghiệm, cần kiểm tra trực tiếp. Không thêm lớp `--opt encrypted` trong cấu hình VPN này. Nếu dùng lớp mã hóa Docker như hướng dẫn LAN trước, cần cho phép thêm IP protocol 50 (ESP) và kiểm tra lại MTU. Chỉ áp dụng phương án trên khi các node dùng đúng IP Tailscale và cổng Swarm đã giới hạn cho các máy tin cậy.

**Tạo cấu hình riêng trên A**. Khối này dùng cho cụm mới. Mật khẩu PostgreSQL được tạo một lần bên ngoài Git. Nếu dùng lại volume PostgreSQL cũ phải dùng đúng mật khẩu của volume đó. Không chia sẻ thư mục cấu hình của A.

```bash
cd ~/WaterScope3
IP_A=$(tailscale ip -4)
mkdir -p ~/.config/waterscope3
chmod 700 ~/.config/waterscope3
if [ ! -e ~/.config/waterscope3/a.env ]; then
  (umask 077
   printf 'WQ_PG_PASSWORD=%s\n' "$(openssl rand -hex 24)" > ~/.config/waterscope3/a.env
   cat >> ~/.config/waterscope3/a.env <<'ENV'
WQ_CLUSTER_NETWORK=waterscope-private
SPARK_WORKER_CORES=2
SPARK_WORKER_MEMORY=2g
WQ_STREAM_CORES=8
WQ_CLUSTER_PARTITIONS=16
WQ_REUSE_SILVER=1
WQ_IMPUTER=locf
WQ_FORECASTER=seasonal_naive
ENV
  )
fi
if [ -n "$IP_A" ] && ip -4 -o addr show tailscale0 | grep -Fq " $IP_A/"; then
cat > ~/.config/waterscope3/ui.yml <<YAML
services:
  dashboard:
    ports: !override
      - "127.0.0.1:8501:8501"
      - "$IP_A:8501:8501"
YAML
else
  echo "Chua co IP tren tailscale0. Dung va kiem tra buoc 2."
fi
cat > ~/.config/waterscope3/a.sh <<'BASH'
wqa() (
  cd "$HOME/WaterScope3" || exit 1
  sudo docker compose --env-file "$HOME/.config/waterscope3/a.env" \
    -p waterscope-lan --profile hdfs -f docker-compose.yml \
    -f docker-compose.cluster.yml -f "$HOME/.config/waterscope3/ui.yml" "$@"
)
BASH
source ~/.config/waterscope3/a.sh
wqa config --quiet
```

Nếu thấy cảnh báo thiếu IP hoặc `wqa config --quiet` báo lỗi, dừng tại đây. Nếu IP Tailscale của A bị thay đổi, kiểm tra lại địa chỉ Swarm và cập nhật `ui.yml` trước khi chạy. Các bước từ đây gọi Compose trực tiếp để dùng đúng file bảo mật và kiểm tra cả hai worker. Không trộn với `bash scripts/cluster.sh run` hoặc `docker compose up -d` mặc định. Khi mở terminal mới trên A, chạy lại `source ~/.config/waterscope3/a.sh`.

```bash
wqa build dashboard
wqa up -d spark-master spark-worker-1 spark-worker-2
wqa ps
curl -fsS http://127.0.0.1:8080/json/ | python3 -c 'import sys,json; d=json.load(sys.stdin); print([(w["host"],w["state"]) for w in d["workers"]])'
```

Lần đầu build cần Internet và có thể mất vài phút. Chờ Spark Master sẵn sàng rồi xác nhận có hai worker ở A. Nếu vừa khởi động xong mà curl lỗi, chờ và chạy lại dòng curl.

### 6.2. Chỉ máy B

```bash
cd ~/WaterScope3
mkdir -p ~/.config/waterscope3
echo 'WQ_NODE_NAME=wq-worker-02' > ~/.config/waterscope3/worker.env
```

### 6.3. Chỉ máy C

```bash
cd ~/WaterScope3
mkdir -p ~/.config/waterscope3
echo 'WQ_NODE_NAME=wq-worker-03' > ~/.config/waterscope3/worker.env
```

### 6.4. Cả B và C chạy cùng khối dưới

```bash
cat > ~/.config/waterscope3/worker.sh <<'BASH'
wqw() (
  cd "$HOME/WaterScope3" || exit 1
  source "$HOME/.config/waterscope3/worker.env"
  sudo env WQ_NODE_NAME="$WQ_NODE_NAME" WQ_CLUSTER_NETWORK=waterscope-private \
    SPARK_WORKER_CORES=2 SPARK_WORKER_MEMORY=2g \
    docker compose -p "waterscope-$WQ_NODE_NAME" -f docker-compose.worker.yml "$@"
)
BASH
source ~/.config/waterscope3/worker.sh
wqw config --quiet
wqw up -d --build
wqw ps
wqw exec -T worker hostname
wqw exec -T worker getent hosts spark-master
wqw exec -T worker curl -fsS --max-time 10 -o /dev/null -w '%{http_code}\n' http://spark-master:8080/json/
wqw logs --tail 35 worker
```

Kỳ vọng B trả `wq-worker-02`, C trả `wq-worker-03`, cả hai nhận HTTP 200 và log đăng ký Spark thành công. Trong terminal mới trên B hoặc C, chạy `source ~/.config/waterscope3/worker.sh`.

## 7. Chỉ A · Kiểm tra tác vụ trước khi chạy luồng

Trước khi streaming giữ các core, kiểm tra tên, số worker và tổng tài nguyên.

```bash
wqa run --rm --no-deps -T dashboard python -m scripts.check_cluster
curl -fsS http://127.0.0.1:8080/json/ | python3 -c '
import json,sys
alive = [w for w in json.load(sys.stdin)["workers"] if w["state"]=="ALIVE"]
print([(w["host"],w["cores"],w["memory"]) for w in alive])
assert len(alive)==4 and all(w["cores"]==2 and w["memory"]==2048 for w in alive)
assert {"wq-worker-02","wq-worker-03"} <= {w["host"] for w in alive}
print("4 workers, 8 cores, 8192 MiB")
'
```

Hai worker A có thể hiển thị IP nội bộ. Lệnh kiểm tra trong [scripts/check_cluster.py](../scripts/check_cluster.py) nhận một tên mỗi lần. Chạy hai lượt liên tiếp, kiểm tra cả hai trả mã thành công.

```bash
wqa run --rm --no-deps -T dashboard timeout 240 python -m scripts.check_cluster --probe --expect wq-worker-02 &&
wqa run --rm --no-deps -T dashboard timeout 240 python -m scripts.check_cluster --probe --expect wq-worker-03
```

Mỗi lượt gửi tác vụ PGAIN nhỏ đến Spark. Cần thấy số dương cho tên được kiểm tra trong dòng `completed tasks`. Nếu một lượt lỗi, xử lý trước khi chạy bước 8. Đây là phép thử phân phối tác vụ, không đo hiệu năng huấn luyện 235 trạm.

## 8. Chỉ A · Chạy WaterScope và chứng minh B, C làm việc

```bash
wqa up -d
wqa ps -a
wqa logs --tail 40 data-init kafka-init producer stream-processor
```

Chờ HDFS, Kafka và PostgreSQL sẵn sàng. `data-init` và `kafka-init` là tác vụ một lần, trạng thái `Exited (0)` là bình thường. Producer phát lại dữ liệu từ tháng 7 đến tháng 12/2025 rồi kết thúc. Dữ liệu hiển thị là phát lại lịch sử. Nếu mở terminal mới hãy nạp hàm wqa trước.

```bash
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8501/_stcore/health
curl -fsS http://127.0.0.1:8000/stations | python3 -c 'import json,sys; s=json.load(sys.stdin); print("Tram:",len(s),"Co du lieu:",sum(bool(x.get("last_ts")) for x in s))'
wqa exec -T namenode hdfs dfsadmin -report -live
wqa exec -T namenode hdfs dfs -ls /wq/distributed
wqa exec -T dashboard python -m scripts.check_cluster
```

Mục tiêu là 10 trạm trong API, 2 DataNode sống và có dữ liệu sau các micro-batch đầu tiên. Để đối chiếu worker với số task của **ứng dụng streaming**, chạy khối sau hai lần cách nhau 30–60 giây lúc producer đang phát.

```bash
wqa exec -T dashboard python - <<'PY'
from collections import Counter
import requests, socket
base = "http://stream-processor:4040/api/v1/applications"
apps = requests.get(base, timeout=10).json()
if not apps:
    raise SystemExit("Spark driver is not ready")
url = base + "/" + apps[0]["id"] + "/executors"
stats = Counter()
for e in requests.get(url, timeout=10).json():
    if e["id"] == "driver" or not e.get("isActive", True):
        continue
    host = e["hostPort"].rsplit(":", 1)[0]
    stats[socket.gethostbyname(host)] += e["completedTasks"]
    print(host, "completed", e["completedTasks"], "failed", e["failedTasks"])
for name in ("wq-worker-02", "wq-worker-03"):
    ip = socket.gethostbyname(name)
    print(name, ip, "completed", stats[ip])
PY
```

**Bằng chứng thuyết trình**. Ghép ảnh `sudo docker node ls` trên A với hostname của mỗi laptop, kết quả `wqw exec -T worker hostname` trên B và C, rồi cho thấy tác vụ hoàn thành tăng ở cả hai máy từ ứng dụng đang chạy. Worker ALIVE chỉ xác nhận đăng ký. Có thể có lúc 8 core được cấp nhưng ít hơn 8 task đang chạy. Topic Kafka hiện có 6 partition, còn 16 là số partition cho bước shuffle của Spark.

| Mở trên A | Nội dung |
| --- | --- |
| [Dashboard](http://localhost:8501/) | Quan trắc và dự báo |
| [Pipeline](http://localhost:8501/?view=pipeline) | Worker và số tác vụ |
| [Spark Master](http://localhost:8080/) | 4 worker, 8 core |
| [Spark Executors](http://localhost:4040/executors/) | Task của ứng dụng streaming |
| [HDFS](http://localhost:9870/) | NameNode và DataNode |
| [API](http://localhost:8000/docs) | Thử API trên A |

**Trên B và C**, lấy IP của A ở bước 2 rồi chạy trong Ubuntu.

```bash
read -rp 'IP Tailscale Ubuntu A: ' IP_A
curl -fsS "http://$IP_A:8501/_stcore/health"
echo "http://$IP_A:8501/?view=pipeline"
```

Nếu Tailscale chỉ nằm trong Ubuntu WSL của B/C, trình duyệt Windows có thể không có tuyến đến IP của A. Có thể chạy khối sau trên B/C để xem giao diện qua localhost. Giữ terminal chạy và mở [Pipeline trên máy B hoặc C](http://localhost:18501/?view=pipeline) trong trình duyệt Windows. Dùng Ctrl+C để dừng chuyển tiếp.

```bash
sudo apt install -y socat
socat TCP-LISTEN:18501,bind=127.0.0.1,reuseaddr,fork TCP:"$IP_A":8501
```

Chỉ cho người tin cậy dùng dashboard trong tailnet. Các UI quản trị, HDFS và API vẫn giới hạn ở localhost của A.

## 9. Tạm dừng và chạy lại

**Dừng theo thứ tự**. Trên A dừng luồng trước.

```bash
source ~/.config/waterscope3/a.sh
wqa stop producer stream-processor
```

Trên mỗi máy B và C.

```bash
source ~/.config/waterscope3/worker.sh
wqw down
```

Cuối cùng trên A.

```bash
wqa down
```

Giữ nguyên volume, mạng ngoài và Swarm. Không dùng `down -v`. Lần sau kiểm tra lại Tailscale và 3 node Ready. Trên A nạp hàm rồi chạy `wqa up -d spark-master spark-worker-1 spark-worker-2`. B, C nạp hàm và chạy `wqw up -d`. Quay lại bước 7 rồi 8. Khi tạo lại container producer, dữ liệu có thể được phát lại từ đầu, checkpoint và PostgreSQL vẫn còn. Muốn trở về bản Windows, dừng cụm trước, mở lại Docker Desktop rồi dùng `docker compose start` tại thư mục Windows ban đầu.

## 10. Xử lý lỗi thường gặp

| Triệu chứng | Kiểm tra |
| --- | --- |
| `cannot assign requested address` | IP phải hiện trên `ip -4 addr show tailscale0` của cùng môi trường với Docker Engine. Kiểm tra `sudo docker info`. |
| Ping được, join timeout | Kiểm tra TCP 2377 đến A, IP lắng nghe và chính sách tailnet. Đảm bảo A là manager đúng cụm. |
| Node Ready nhưng B/C không thấy spark-master | Kiểm tra overlay attachable đúng tên trên A, TCP/UDP 7946, UDP 4789, IP data path và liên lạc B ↔ C. Kiểm tra log worker. |
| Báo mạng ngoài chưa tồn tại trên worker | Xác nhận cùng Swarm. Sau khi build trên B/C, chạy `sudo docker run --rm --network waterscope-private wq-bigdata:latest getent hosts spark-master` rồi thử lại `wqw up -d`. |
| Chỉ thấy 2 worker hoặc 1 worker ở xa | Kiểm tra A có chạy đúng project waterscope-lan, hai node khác tên, cùng commit và `wqw logs --tail 80 worker`. |
| Lệnh verify hết thời gian, chưa có task | Xem core trống. Dừng luồng bằng `wqa stop producer stream-processor` nếu đang chạy. Kiểm tra mạng hai chiều, MTU, relay và bộ nhớ. Chạy lại từng probe. |
| Đã có 4 worker nhưng chỉ cấp tối đa 6 core | Kiểm tra `wqa exec -T stream-processor printenv WQ_CORES_MAX WQ_SHUFFLE_PARTITIONS`. Kỳ vọng 8 và 16. Sau khi sửa cấu hình, chạy `wqa up -d stream-processor`. Không đổi số shuffle trên checkpoint cũ chưa tương thích. |
| WSL hết RAM, container bị kill hoặc 4040 biến mất | Xem `sudo docker stats --no-stream`, `free -h` và `wqa logs --tail 100 stream-processor`. Giảm tải hoặc chuyển A sang máy nhiều RAM hơn. |
| API có trạm nhưng chưa có số đo | Xem `wqa ps -a`, log producer, Kafka, HDFS, streaming và `/pipeline/metrics`. Trạm được ghi vào DB trước đợt đo đầu tiên. |
| Worker ALIVE nhưng task vẫn bằng 0 | Nếu driver vừa khởi động và producer đã dừng thì có thể chưa có dữ liệu mới. Xem `wqa ps -a` và log trước. Muốn thử lại mà không phát trùng dữ liệu vào Kafka, tạm dừng luồng theo mục 9 rồi chạy hai probe ở mục 7. |

Mã tham chiếu gồm [Compose cơ sở](../docker-compose.yml), [Compose cho A](../docker-compose.cluster.yml), [Compose cho B và C](../docker-compose.worker.yml), [script hai máy](../scripts/cluster.sh) và [giao diện theo dõi](../dashboard/cluster_view.py).
