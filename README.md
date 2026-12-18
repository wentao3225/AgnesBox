# AgnesBox - AI创作平台

聚合 Agnes AI 与星辰 TeleAI 双引擎的图片/视频生成平台，提供 Web 界面和后端接入逻辑。

## 功能特性

- 🎨 **图片生成**: 支持 Agnes Image 2.1 / 2.5 Flash（档位 + 宽高比 + 参考图）与星辰 Xing-Image2.0（7 种比例 + 质量档 + AI 标识，免费额度）
- 🎬 **视频生成**: 支持 Agnes Video 2.5 Flash（免费，720P，4-12 秒，文生/首尾帧/参考素材）与星辰 Xing-Video2.0（免费额度，720P/480P，5-15 秒，文生/首尾帧），异步轮询
- 💡 **灵感建议**: 生成页随机展示 5 条描述建议，点击填入、可换一批；内容来自 `backend/data/suggestions.json`，可自由增删
- 📚 **历史记录**: 分页浏览、按类型/状态筛选、详情查看（含参考图预览、视频播放）、单个/批量删除、一键清除失败记录；仅保留最近 30 天（自动清理）
- 📊 **生成统计**: 总数、图片/视频数、成功/失败数、平均生成耗时
- 🎨 **界面**: 顶部横向导航 + Docker 设计规范视觉（暖白画布、单一品牌蓝、小圆角，见 [DESIGN.md](DESIGN.md)）

## 技术栈

- **后端**: Python 3.14 / FastAPI / SQLAlchemy (异步) / SQLite / httpx
- **前端**: React 18 / Ant Design 5 / Vite / Axios

## 项目结构

```
AgnesBox/
├── backend/                 # 后端项目
│   ├── app/
│   │   ├── api/           # API路由（image / video / history）
│   │   ├── core/          # 配置、数据库、公共工具
│   │   ├── models/        # 数据模型
│   │   └── services/      # Agnes / 星辰 API 客户端、生成记录服务
│   ├── main.py            # FastAPI 应用（同时托管前端静态文件）
│   ├── run.py             # 启动入口（python run.py）
│   ├── requirements.txt   # Python依赖
│   └── data/              # suggestions.json（灵感建议词库）
├── frontend/               # 前端项目（React + Vite）
│   └── src/
│       ├── components/    # 通用组件（灵感建议面板）
│       ├── pages/         # 图片生成 / 视频生成 / 历史记录
│       └── services/      # API封装
├── Dockerfile             # 多阶段构建：前端 build → 后端镜像
├── docker-compose.yml     # 一键部署（数据卷持久化）
└── config/                 # .env 配置（含 API 密钥，已被 gitignore）
```

## API 接入参考

四款模型（Agnes Image 2.5 Flash / Xing-Image2.0 / Agnes Video 2.5 Flash / Xing-Video2.0）的完整接入方式、参数明细、轮询与错误处理，以及 45s/1min 短视频拼接专题，见 [docs/generation-api-reference.md](docs/generation-api-reference.md)。

## API 接口

### 图片生成
- **POST** `/api/image/generate` - 生成图片。Agnes 模型同步返回；星兴模型由后端内部轮询后返回。
  - Agnes：`prompt`、`size`(1K/2K/3K/4K)、`model`、`ratio`、`image_urls`（参考图数组，URL 或 `data:image/...;base64,xxx`）
  - 星辰：`prompt`、`model=xing-image-2.0`、`resolution_ratio`(`[宽,高]`，7 种)、`quality`(highres/midres/normal/lowres)、`add_logo`

### 视频生成
- **POST** `/api/video/generate` - 创建视频任务，返回 task_id 与 video_id。参数：
  - 通用：`prompt`、`model`、`seconds`、`aspect_ratio`、`seed`
  - `mode`：`text`（纯文本）/ `keyframe`（首尾帧）/ `reference`（参考素材，仅 Agnes）
  - keyframe：`first_frame`、`last_frame`（图片 URL，至少一个）
  - reference：`images`(≤5)、`audios`(≤3)（URL 数组，仅 Agnes）
  - 星辰专用：`seconds` 取值 5-15、`resolution`(720P/480P)、`audio`(默认 true)、`watermark`(默认 false)
- **GET** `/api/video/status/{task_id}` - 查询任务状态（前端轮询直到 completed/failed）

### 历史记录
- **GET** `/api/history/list` - 记录列表（分页，支持 type / status 筛选）
- **GET** `/api/history/detail/{task_id}` - 记录详情
- **GET** `/api/history/statistics` - 统计信息（总数、图片/视频数、成功/失败、平均耗时）
- **DELETE** `/api/history/{task_id}` - 删除单条记录
- **POST** `/api/history/batch-delete` - 批量删除（task_ids 上限 50）
- **POST** `/api/history/clear-failed` - 一键清除全部失败记录

### 灵感建议
- **GET** `/api/suggestions/{type}` - 随机返回 5 条建议（`type`: `image` / `video`）

### 其他
- **GET** `/health` - 健康检查

## 配置说明

`config/.env` 支持的环境变量：

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| AGNES_API_KEY | Agnes API 密钥（必填） | - |
| AGNES_API_BASE_URL | Agnes API 基础 URL | https://api.agnes-ai.cn |
| TELEAI_API_KEY | 星辰 TeleAI API 密钥 | - |
| TELEAI_APP_ID | 星辰 AppID（公网调用需 X-APP-ID 头） | - |
| TELEAI_API_BASE_URL | 星辰 API 基础 URL | https://api-maas.teleai.com.cn |
| APP_NAME | 应用名称 | AgnesBox |
| APP_VERSION | 应用版本 | 1.0.0 |
| DEBUG | 调试模式（输出 SQL 日志） | false |
| AGNESBOX_DATA_DIR | 数据目录（SQLite + images 备份），留空则用项目根目录 | 项目根目录 |

SQLite 数据库默认位于项目根目录 `agnesbox.db`；设置 `AGNESBOX_DATA_DIR` 可把数据库与 `images/` 备份整体迁移到指定目录（Docker 部署用）。

> 图片/视频结果只保存云端链接，**服务器不再本地备份**（避免长期占用磁盘）。云端链接可能过期，生成完成后请点「下载」及时保存。

## 部署（Docker）

```bash
# 1. 确保 config/.env 已填 AGNES_API_KEY（.env 不会打进镜像）
# 2. 构建并启动
docker compose up -d --build
# 3. 访问 http://<服务器IP>:9000
```

- 多阶段构建：node 构建前端 → 复制进后端镜像，单容器即完整应用
- `agnesbox-data` 命名卷持久化 SQLite 与 images/ 备份
- 改端口：编辑 `docker-compose.yml` 的 `ports`

## 支持的模型

### 图片模型
- `agnes-image-2.1-flash` - Agnes Image 2.1 Flash（免费，1K-4K 分辨率 + 宽高比）
- `agnes-image-2.5-flash` - Agnes Image 2.5 Flash（免费，最新一代，能力全面超过 2.1，接口与 2.1 一致）

### 视频模型
- `agnes-video-2.5-flash` - Agnes Video 2.5 Flash（**限时免费 ¥0/秒**，720P，4-12 秒，文生视频）
- `agnes-video-2.5`、Agnes Video 3.0 Preview 为付费模型，后端 `FREE_VIDEO_MODELS` 白名单不放行

## 许可证

MIT License
