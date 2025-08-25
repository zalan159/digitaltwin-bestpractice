## IoT 平台 Best Practice（EMQX + InfluxDB + MongoDB）

### 组件
- **EMQX**: MQTT Broker（`1883`、WebSocket `8083`、Dashboard `18083`）
- **InfluxDB 2.x**: 时序库（`8086`）
- **MongoDB**: 文档库（`27018`）
- **TimescaleDB (PostgreSQL)**: 可选时序扩展（`5433` -> `5432`）
- **Ingestor**: Python 采集服务，订阅 MQTT 并写入 InfluxDB 与 MongoDB

### 快速开始
1) 复制环境变量示例
```bash
cd iot-platform
cp env.example .env
```
Windows PowerShell:
```powershell
cd iot-platform
Copy-Item env.example .env
```

2) 启动
```bash
docker compose up -d --build
```

3) 验证
- 打开 EMQX Dashboard: `http://localhost:18083`（默认账号 `admin`/`public`，可在 `.env` 覆盖）
- InfluxDB: `http://localhost:8086`（初始化由 `.env` 驱动）
- MongoDB: `mongodb://localhost:27018`
- TimescaleDB: `postgres://postgres:postgres@localhost:5433/iot`

### 主题与消息格式
- 订阅主题：`.env` 中 `MQTT_TOPIC`，默认 `sensors/+/telemetry`
- 推荐消息格式（与采集写入逻辑匹配）：
```json
{
  "measurement": "telemetry",
  "tags": {"device": "device-001", "site": "plant-a"},
  "fields": {"temperature": 23.5, "pressure": 101.3}
}
```

### 使用 MQTTX 发送随机数据
- 连接: Host `localhost`, Port `1883`
- 主题示例: `sensors/device-001/telemetry`
- 随机消息模板（MQTTX 支持占位符，可手动或脚本发送）：
```json
{
  "measurement": "telemetry",
  "tags": {"device": "device-{{random.int(1,5)}}"},
  "fields": {
    "temperature": {{random.float(18,30)}},
    "humidity": {{random.float(30,70)}}
  }
}
```

### 数据写入说明
- InfluxDB：`measurement/tags/fields` 映射到 Point；时间戳为服务器当前时间（ns）
- MongoDB：完整消息原文 + `topic` + `ts`（ns）

### 常见操作
- 查看容器状态：`docker compose ps`
- 查看日志：`docker compose logs -f ingestor`
- 停止：`docker compose down`

### 目录结构
- `docker-compose.yml`: 核心编排
- `services/ingestor/`: Python 采集服务
  - `ingestor/__main__.py`: 程序入口
  - `ingestor/mqtt_client.py`: MQTT 订阅与处理
  - `ingestor/stores.py`: InfluxDB/MongoDB 写入
  - `requirements.txt`, `Dockerfile`
 - `db/timescale/001_init.sql`: TimescaleDB 初始化脚本

### 后续
- 提供 PostgreSQL/TimescaleDB 变体编排与写入实现
