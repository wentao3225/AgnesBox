# AgnesBox

AI 图片/视频生成平台（FastAPI + React），可打包为单文件 exe。

## 快速启动

```bash
# 后端（端口 9000）
cd backend
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 9000

# 前端开发（端口 3000，代理 /api → 9000）
cd frontend
npm install && npm run dev
```

## 打包为 exe

```bash
cd backend && venv\Scripts\pip install pyinstaller Pillow -q
cd .. && python build.py
# 输出: dist/agnesbox/agnesbox.exe（~40MB 文件夹形式）
```

## 关键约定

- **配置**: `config/.env`（AGNES_API_KEY 必填），打包后为 exe 同级 `config/.env`
- **数据库**: SQLite，固定在项目根目录 `agnesbox.db`（打包后在 exe 旁边），不在 .env 配置
- **后端同时托管前端**: `main.py` 在 `frontend/dist` 存在时挂载静态文件，生产模式无需单独部署前端
- **视频状态轮询**: 前端每 3 秒调用 `/api/video/status/{task_id}`，后端同步查询 Agnes API
- **批量删除上限**: `/api/history/batch-delete` 最多 50 条

## 架构要点

```
backend/
  run.py          ← 启动入口（开发/打包都用它）
  main.py         ← FastAPI app + 静态文件托管
  app/api/        ← image.py, video.py, history.py 路由
  app/services/   ← agnes_api.py（Agnes API 客户端，连接池复用）
frontend/
  src/pages/      ← ImageGenerator, VideoGenerator, History
  src/services/   ← api.js（axios 封装，baseURL: localhost:9000）
```

## 注意事项

- Python 3.14 与部分旧版包不兼容，本项目已适配（requirements.txt 版本较新）
- `config.py` 使用 `pydantic-settings` v2 写法（`model_config = SettingsConfigDict(...)`）
- `main.py` CORS 仅允许 `localhost:3000`（Vite 开发服务器）
- 视频生成是异步的：创建任务返回 task_id → 轮询 status 获取进度和 result_url
- 前端 JSX 文件扩展名为 `.jsx`（Vite 要求）
