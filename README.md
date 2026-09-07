# AgnesBox - AI创作平台

基于 Agnes AI 的图片和视频生成平台，提供 Web 界面和后端接入逻辑。

## 功能特性

- 🎨 **图片生成**: 文本到图片，支持 Agnes Image 2.0 / 2.1 Flash（2.1 支持分辨率档位与宽高比）
- 🎬 **视频生成**: 文本到视频，V2.0 支持自定义帧数/帧率/负面提示词，2.5 Flash 支持时长/画幅/随机种子，实时进度轮询
- 📚 **历史记录**: 分页浏览、按类型/状态筛选、详情查看（含参考图预览）、单个与批量删除
- 📊 **生成统计**: 总数、图片/视频分类计数、成功/失败数、平均生成耗时
- 🖥️ **桌面化部署**: 可打包为免安装的 agnesbox.exe，双击自动打开浏览器

## 技术栈

- **后端**: Python 3.8+ / FastAPI / SQLAlchemy (异步) / SQLite / httpx
- **前端**: React 18 / Ant Design 5 / Vite / Axios
- **打包**: PyInstaller (onedir)

## 项目结构

```
AgnesBox/
├── backend/                 # 后端项目
│   ├── app/
│   │   ├── api/           # API路由（image / video / history）
│   │   ├── core/          # 配置、数据库、公共工具
│   │   ├── models/        # 数据模型
│   │   └── services/      # Agnes API 客户端、生成记录服务
│   ├── main.py            # FastAPI 应用（同时托管前端静态文件）
│   ├── run.py             # 启动入口（开发 python run.py / 打包后 agnesbox.exe）
│   ├── agnesbox.spec      # PyInstaller 打包配置
│   └── requirements.txt   # Python依赖
├── frontend/               # 前端项目（React + Vite）
│   └── src/
│       ├── pages/         # 图片生成 / 视频生成 / 历史记录
│       └── services/      # API封装
├── config/                 # .env 配置（含 API 密钥，已被 gitignore）
├── build.py                # 一键构建脚本（前端构建 + PyInstaller 打包）
└── start.bat               # 开发模式一键启动后端
```

## 快速开始

### 1. 环境准备

确保已安装：
- **Python 3.8+** - [下载地址](https://www.python.org/downloads/)
- **Node.js 16+** - [下载地址](https://nodejs.org/)（仅前端开发/构建时需要）

### 2. 配置 API 密钥

复制配置文件并填入你的 Agnes API 密钥：

```bash
copy config\.env.example config\.env
# 编辑 config\.env 文件，填入你的 AGNES_API_KEY
```

### 3. 启动服务

**开发模式**

```
双击 start.bat   # 创建 venv、安装依赖并启动后端（http://127.0.0.1:9000）
```

前端开发调试（可选，修改前端代码时使用）：

```bash
cd frontend
npm install
npm run dev      # http://localhost:3000，/api 自动代理到 9000
```

不启动前端开发服务器时，先构建一次前端，由后端直接托管：

```bash
cd frontend && npm install && npm run build
# 之后访问 http://127.0.0.1:9000 即可
```

**打包为 exe**

```
python build.py  # 输出到 dist/agnesbox/agnesbox.exe，双击运行并自动打开浏览器
```

### 4. 访问应用

- 应用入口: http://127.0.0.1:9000（开发调试时前端为 http://localhost:3000）
- 后端 API 文档: http://127.0.0.1:9000/docs

### 5. 停止服务

关闭对应命令行窗口，或在窗口中按 Ctrl+C。

## API 接口

### 图片生成
- **POST** `/api/image/generate` - 同步生成图片（参数: prompt, size, model, ratio, image_urls）

### 视频生成
- **POST** `/api/video/generate` - 创建视频生成任务
- **GET** `/api/video/status/{task_id}` - 查询视频生成状态（含进度）

### 历史记录
- **GET** `/api/history/list` - 记录列表（分页，支持 type/status 筛选）
- **GET** `/api/history/detail/{task_id}` - 记录详情
- **GET** `/api/history/statistics` - 统计信息（总数、成功/失败、平均耗时）
- **DELETE** `/api/history/{task_id}` - 删除单条记录
- **POST** `/api/history/batch-delete` - 批量删除（task_ids 上限 50）

### 其他
- **GET** `/health` - 健康检查

## 配置说明

`config/.env` 支持的环境变量：

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| AGNES_API_KEY | Agnes API 密钥（必填） | - |
| AGNES_API_BASE_URL | API 基础 URL | https://apihub.agnes-ai.com |
| APP_NAME | 应用名称 | AgnesBox |
| APP_VERSION | 应用版本 | 1.0.0 |
| DEBUG | 调试模式（输出 SQL 日志） | false |

SQLite 数据库固定位于项目根目录 `agnesbox.db`（打包后为 exe 旁边），无需配置。

## 支持的模型

### 图片模型
- `agnes-image-2.0-flash` - Agnes Image 2.0 Flash（免费，固定尺寸档位）
- `agnes-image-2.1-flash` - Agnes Image 2.1 Flash（免费，1K-4K 分辨率 + 宽高比）

### 视频模型
- `agnes-video-v2.0` - Agnes Video V2.0（免费，帧数 ≤ 441 且遵循 8n+1 规则）
- `agnes-video-2.5` - Agnes Video 2.5（$0.025/秒起，界面中默认禁用）
- `agnes-video-2.5-flash` - Agnes Video 2.5 Flash（免费，4-12 秒）

## 许可证

MIT License
