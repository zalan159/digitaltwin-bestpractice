## IoT 平台 - Azure 版（IoT Hub + Event Hubs + InfluxDB + MongoDB）

### 架构
- Azure IoT Hub（设备接入）
- 内置终结点（Event Hubs 兼容）作为消费入口
- 本地 InfluxDB/MongoDB 落库
- `azure_ingestor`：消费 Event Hubs 事件，写入 InfluxDB/MongoDB

### 快速开始
1) 复制环境变量
```bash
cd iot-platform-azure
cp env.example .env
```

2) 填写 `.env` 中的 `EVENT_HUBS_CONN_STR` 与可选 `EVENT_HUB_NAME`
- 在 Azure Portal 打开 IoT Hub → 内置终结点 → 复制 Event Hub 兼容连接字符串

3) 启动
```bash
docker compose up -d --build
```

4) 验证
- InfluxDB: `http://localhost:8087`（初始账号由 `.env` 控制）
- MongoDB: `mongodb://localhost:27019`
- 观察 `azure_ingestor` 日志：`docker compose logs -f azure_ingestor`

### 消息格式建议
与通用版一致：
```json
{
  "measurement": "telemetry",
  "tags": {"device": "device-001"},
  "fields": {"temperature": 23.5, "humidity": 55.2}
}
```

### 目录
- `docker-compose.yml`
- `services/azure_ingestor/`
  - `azure_ingestor/__main__.py`：Event Hubs 消费入口
  - `azure_ingestor/stores.py`：落库实现
  - `requirements.txt`, `Dockerfile`
