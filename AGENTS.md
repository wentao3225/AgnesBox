# AgnesBox

AI 图片生成平台（FastAPI + React）。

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

- **配置**: `config/.env`（AGNES_API_KEY 必填）。加载顺序：`项目根/config/.env` → `backend/config/.env`，第一个命中即停；`.env` 缺失不报错（`Settings` 全用默认值），只有 `run.py` 启动时会生成模板并拦截。**`load_dotenv(..., override=True)`：.env 始终压过系统环境变量**（曾因系统残留过期 AGNES_API_KEY 导致 401，勿改回不带 override）。默认端点为中国站 `https://api.agnes-ai.cn`（apihub.agnes-ai.com 国际站与现有 Key 不匹配）。
- **模型（中国站，2026-10 实测）**: 图片仅 `agnes-image-2.1-flash` / `agnes-image-2.5-flash`（2.0 已无渠道会 503，别加回）。前端图片页 `ImageGenerator.jsx` 用 `TIERED_MODELS`/`isTieredModel()` 共享档位 size + ratio 表单，新增档位式图片模型要加进该数组。
- **视频功能已移除（2026-10）**: 路由/页面/API 封装已删，数据库 `generation_records` 的 video_* 字段与历史 video 记录（3 条）也已删除，别把视频生成加回来。
- **帖子卡片功能（`/poster`）**: 三步流程 styles→选风格→generate；文本模型按 provider 分发（`llm_client.py` 小米/Agnes，均为 OpenAI 兼容 chat），生图按 provider 分发（`poster_image.py`：**百炼用 DashScope 同步多模态端点** `/api/v1/services/aigc/multimodal-generation/generation`——千问图像系列在老域名不支持 OpenAI images 协议，会 404；Agnes 用 images/generations）。key 在 `.env` 的 XIAOMI_API_KEY/BAILIAN_API_KEY，小米 base 含 /v1、百炼 base 不含。生图竖版 9:16（百炼 `720*1280` 星号格式）、并发 3、每卡落一条 image 历史记录；LLM 输出 JSON 用 `extract_json`（raw_decode）容错。**百炼返回的图 URL 仅 24 小时有效**，本地备份（`local_store`）对此功能尤其重要。
- **数据库**: SQLite，固定在项目根目录 `agnesbox.db`，不在 .env 配置。`init_db()` 用 `create_all` 建表，**无 migration 工具**，改表结构需手动处理（删库重建或手写 SQL）。
- **生成图片本地备份**: 生成成功后自动下载到项目根 `images/{task_id}.{ext}`（gitignore，`local_store.py`，失败仅 warning 不阻断）；`result_url` 存云端原 URL，历史接口展示时 `local_store.resolve()` 优先回退 `/images/...` 本地路径。`main.py` 挂载 `/images` 静态目录（在 SPA catch-all 之前）。
- **时间统一 naive UTC**: `utils.utcnow()` 显式 `replace(tzinfo=None)`，序列化时 `iso_utc()` 补 `Z` 后缀。不要混用 aware datetime。
- **后端同时托管前端**: `main.py::_get_frontend_dir()`：优先 `frontend/dist`（需 `npm run build`），否则 `backend/frontend`。
- **批量删除上限**: `/api/history/batch-delete` 最多 50 条（`MAX_BATCH_DELETE`，Pydantic `max_length=50` 校验）。
- **task_id 前缀**: `img_` + `uuid4().hex[:16]`。
- **状态机**: 图片同步生成，`pending → completed/failed`（先落库 pending，外部调用成功/失败后更新）。

## 架构要点

```
backend/
  run.py          ← 启动入口（python run.py，不带 --reload）
  main.py         ← FastAPI app + 静态文件托管（catch-all SPA 路由对 api/、health 前缀回 404）
  app/api/        ← image.py, history.py 路由（挂 /api 前缀）
  app/services/   ← agnes_api.py（纯外部 HTTP 客户端，httpx 单例连接池，不碰 DB）
                     generation.py（纯 DB CRUD + 统计，不发 HTTP）
  app/core/       ← config.py / database.py（async session）/ paths.py / utils.py
frontend/
  src/pages/      ← ImageGenerator, History（各自为单文件大组件）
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

