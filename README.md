# safe-insurance

保险商城 + 智能客服项目，由三个目录组成：

- `deploy/`：PostgreSQL、Milvus、MinIO 等基础服务，在 **Linux 的 Docker** 中运行
- `agent-service/`：后端服务，在终端运行其中的 `app/main.py`
- `frontend/`：前端页面，在终端用 `npm run dev` 启动

## 环境要求

- Docker（需要 Linux 环境，Windows 建议使用 WSL2）
- Python 3.14+ 和 uv
- Node.js 18+ 和 npm

## 首次运行准备

1. **准备 Milvus 配置**（`deploy/milvus/user.yaml` 不入库）：

   ```bash
   cd deploy
   cp milvus/user.yaml.example milvus/user.yaml
   ```

   打开 `milvus/user.yaml`，把 `apikey` 换成自己的 DashScope API Key。

2. **准备后端配置**：在 `agent-service/.env` 中填写数据库、DeepSeek、MinerU、DashScope 和 Milvus 的地址及密钥，字段可参考 `agent-service/app/core/config.py`。

> `.env` 和 `user.yaml` 含有密钥，属于本地配置文件，不要提交到 Git。

## 启动项目

需要开 3 个终端，按下面的顺序启动。

### 1. 启动基础服务（Linux 终端）

```bash
cd deploy
docker compose up -d
```

查看容器状态：

```bash
docker compose ps
```

等容器都变成 `healthy` 后再启动后端。

### 2. 启动后端（终端）

```bash
cd agent-service
uv sync
uv run python app/main.py
```

也可以直接运行 `agent-service/app/main.py`（Windows 下用 `.venv\Scripts\python.exe app\main.py`）。

后端启动地址为 `http://127.0.0.1:8070`，端口由 `.env` 中的 `APP_PORT` 决定。

### 3. 启动前端（终端）

```bash
cd frontend
npm install
npm run dev
```

启动后访问：<http://localhost:5173>

前端 `/api` 请求默认代理到 `127.0.0.1:8070`。如果后端地址不同，把 `frontend/.env.example` 复制为 `.env.local`，修改其中的 `VITE_BACKEND_HOST` 和 `VITE_BACKEND_PORT`。

## 访问地址

| 服务 | 地址 |
| --- | --- |
| 前端页面 | <http://localhost:5173> |
| 后端接口文档 | <http://127.0.0.1:8070/docs> |
| Attu（Milvus 管理界面） | <http://localhost:3000> |
| MinIO 控制台 | <http://localhost:9001> |

## 常见问题

- **Milvus 启动失败或提示缺少 `user.yaml`**：确认已经执行 `cp milvus/user.yaml.example milvus/user.yaml`，并填写了正确的 API Key。
- **后端连不上数据库或 Milvus**：确认 `docker compose ps` 中容器均为 `healthy`，并检查 `.env` 里的 `DB_HOST`、`DB_PORT`、`MILVUS_HOST`、`MILVUS_PORT`。
- **前端接口报错**：确认后端已启动，并检查 `.env.local` 中的后端地址是否与后端实际端口一致。
