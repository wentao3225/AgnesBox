# AgnesBox

AI 图片和视频生成平台（FastAPI + React）。

用户向文档见 [README.md](README.md)（快速上手、API 列表、模型说明），待办见 [TODO.md](TODO.md)——细节别在本文件重复。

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

改完前端后若要在 9000 端口验证，需先 `cd frontend && npm run build`（产物在 `frontend/dist/`，后端 `_get_frontend_dir()` 优先取它）。

## 测试与验证

- **项目无任何测试和 lint 配置**（无 pytest / eslint / prettier）。改动后手动验证：后端起服务后访问 `/docs`，前端用 `npm run dev` 走 3000 端口。
- `python run.py` **不带 `--reload`**，改完代码需重启进程才生效；开发时用 `uvicorn main:app --reload`。

## 关键约定

- **配置**: `config/.env`（AGNES_API_KEY 必填）。加载顺序：`项目根/config/.env` → `backend/config/.env`，第一个命中即停；`.env` 缺失不报错（`Settings` 全用默认值），只有 `run.py` 启动时会生成模板并拦截。**`load_dotenv(..., override=True)`：.env 始终压过系统环境变量**（曾因系统残留过期 AGNES_API_KEY 导致 401，勿改回不带 override）。默认端点为中国站 `https://api.agnes-ai.cn`（apihub.agnes-ai.com 国际站与现有 Key 不匹配）。星辰 TeleAI 用 `TELEAI_API_KEY` / `TELEAI_APP_ID`（公网调用带 `X-APP-ID` 头），默认 `https://api-maas.teleai.com.cn`。
- **双引擎模型（2026-12 核对官方文档）**: **Agnes** 图片 `agnes-image-2.1-flash` / `agnes-image-2.5-flash`（均免费；2.0 已无渠道会 503，别加回）；视频 `agnes-video-2.5-flash`（限时免费，720P，4-12 秒）。**星辰 TeleAI** 图片 `xing-image-2.0`、视频 `xing-video-2.0`（均为免费额度，接口 model 视频需传版本号 `Xing-Video2.1`）。路由层用 `is_teleai_model()` 分发到 `teleai_api` / `agnes_api`；前端模型下拉用 `OptGroup` 分组，按所选模型动态切换参数表单（不要沿用另一引擎的字段）。
- **视频生成（2026-12 重新接入，仅免费模型）**: `POST /api/video/generate` 返回 task_id/video_id（`type="video"`，先落库 pending，创建成功回填 video_id 并转 queued）；前端轮询 `GET /api/video/status/{task_id}`，后端透传查询 `GET {base}/agnesapi?video_id=&model_name=`。三种模式：`text` / `keyframe`（first_frame、last_frame）/ `reference`（images≤5、audios≤3），前端按 mode 展示对应字段，媒体参数写入 `input_images`（JSON，仅追溯用）。**付费模型必须在路由层拦截**（`agnes_api.FREE_VIDEO_MODELS` 白名单，落库前抛 400），前端 disabled 挡不住直调 API。视频结果 URL 原样存 `result_url`，**未做本地备份**（`local_store` 的 `_SAFE_EXTS` 只含图片扩展名，要备份视频需先扩展该集合）。
- **图片参考图（图生图/多图合成）**: 官方参数是 `extra_body.image`（URL 或 `data:image/...;base64` 数组）。前端 `ImageGenerator.jsx` 支持本地上传（FileReader 转 data URI）+ 粘贴 URL（每行一个），合并后作为 `image_urls` 传给 `/api/image/generate`；`return_base64`/`response_format` 不开放（固定返回 URL，展示与本地备份依赖它）。
- **数据库**: SQLite，默认在项目根目录 `agnesbox.db`，可用环境变量 `AGNESBOX_DATA_DIR` 覆盖整个数据目录（`config.py::data_dir`，Docker 部署挂载卷用）。`init_db()` 用 `create_all` 建表，**无 migration 工具**，改表结构需手动处理（删库重建或手写 SQL）。
- **图片本地备份已停用（2026-12）**: 为避免长期占用服务器磁盘，生成图片**不再**下载到 `images/`，只保留云端 URL（`result_url`）。**云端链接可能过期**，页面在完成时提示用户及时「下载」保存。`local_store.py` 保留但仅用于兼容历史遗留的本地备份（`resolve()` 命中才回退 `/images/...`）；`main.py` 仍挂载 `/images`（SPA catch-all 之前）。
- **界面设计规范（DESIGN.md）**: 视觉参考项目根 `DESIGN.md`（Docker 设计语言）：暖白 `#fffdfa` 画布、oat `#f5f2ee` 次表面、单一品牌蓝 `#475bff`、近黑 `#101010` 墨色、hairline `#d4d3d0`；按钮 3px 圆角 36px 高、卡片 flat 细边无阴影、输入直角；标题 Inter Tight / 正文 Inter / 标签等宽 JetBrains Mono，均通过 `@fontsource/*` 自托管（**勿改回 Google Fonts CDN**，大陆服务器拉不到）。顶部横向导航在 `App.jsx`（`NavLink` + `.top-nav`），不要改回 Sider。
- **灵感建议**: `GET /api/suggestions/{image|video}` 从 `backend/data/suggestions.json` 随机抽 5 条；前端 `components/SuggestionPanel.jsx` 在图片/视频描述框下方展示，点击填入、可「换一批」。增删建议只改 JSON 文件，不要写死在组件里。
- **时间统一 naive UTC**: `utils.utcnow()` 显式 `replace(tzinfo=None)`，序列化时 `iso_utc()` 补 `Z` 后缀。不要混用 aware datetime。
- **后端同时托管前端**: `main.py::_get_frontend_dir()`：优先 `frontend/dist`（需 `npm run build`），否则 `backend/frontend`。
- **批量删除上限**: `/api/history/batch-delete` 最多 50 条（`MAX_BATCH_DELETE`，Pydantic `max_length=50` 校验）。
- **一键清除失败记录**: `/api/history/clear-failed` 删除所有 `status='failed'` 的记录（视频队列满等失败重试会产生大量噪音记录，历史页提供对应按钮）。
- **历史记录保留期**: 仅保留最近 30 天（`generation.HISTORY_RETENTION_DAYS`，naive UTC 对比 `created_at`）；`purge_old_records()` 在进入历史页（`/history/list`）时顺带执行，不依赖重启；前端历史页有对应提示。
- **task_id 前缀**: 图片 `img_` + `uuid4().hex[:16]`，视频 `vid_` + 同法。
- **状态机**: 图片同步生成，`pending → completed/failed`。视频异步：`pending → queued → in_progress → completed/failed`（先落库 pending，创建成功转 queued，轮询上游更新）。

## 架构要点

```
backend/
  run.py          ← 启动入口（python run.py，不带 --reload）
  main.py         ← FastAPI app + 静态文件托管（catch-all SPA 路由对 api/、health 前缀回 404）
  app/api/        ← image.py, video.py, history.py, suggestions.py 路由（挂 /api 前缀）
  app/services/   ← agnes_api.py / teleai_api.py（纯外部 HTTP 客户端，httpx 单例连接池，不碰 DB）
                     generation.py（纯 DB CRUD + 统计，不发 HTTP）
  data/           ← suggestions.json（灵感建议词库，改词不改代码）
  app/core/       ← config.py / database.py（async session）/ paths.py / utils.py
frontend/
  src/pages/      ← ImageGenerator, VideoGenerator, History（各自为单文件大组件）
  src/App.jsx     ← 路由 + 布局骨架（Layout/Menu + ConfigProvider zhCN 语言包）
  src/services/   ← api.js（axios 单例，baseURL: '/api' 相对路径，timeout 300s）
```

- 路由层 `Depends(get_db)` 拿 session，每个路由自己 `new GenerationService(db)`，无 DI 容器。
- **先落库再调外部 API**：先 `create_record(status=pending)`，外部调用失败时更新为 `failed` 留痕。
- API 响应格式三种并存：Pydantic `response_model`、手写 dict、`record.to_dict()`。错误用 `HTTPException(detail=...)`（SPA 兜底 404 例外，key 是 `error`）。
- 前端无状态管理库，全用组件内 `useState/useEffect`；样式为 `index.css`/`App.css` 两份普通 CSS + antd inline style，无 CSS Modules/Tailwind。

## 注意事项

- Python 3.14 与部分旧版包不兼容，本项目已适配（requirements.txt 版本较新，**别降级或随意新增旧包**）
- `config.py` 使用 `pydantic-settings` v2 写法（`model_config = SettingsConfigDict(...)`）
- `main.py` CORS 仅允许 `localhost:3000`/`9000`（Vite 开发服务器与后端自身）
- 前端 JSX 文件扩展名为 `.jsx`（Vite 要求），组件文件不用 `.js`

