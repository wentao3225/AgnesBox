# AgnesBox - AI创作平台

基于Agnes AI的图片和视频生成平台，提供Web界面和后端接入逻辑。

## 功能特性

- 🎨 **图片生成**: 支持文本到图片、图片到图片生成
- 🎬 **视频生成**: 支持文本到视频、图片到视频生成
- 📊 **消耗详情**: 记录每次调用的详细信息
- 📚 **历史记录**: 查看所有生成记录和统计信息
- 🎯 **多模型支持**: 支持Agnes Image 2.0/2.1 Flash、Agnes Video V2.0/2.5

## 技术栈

- **后端**: Python + FastAPI + SQLAlchemy
- **前端**: React + Ant Design
- **数据库**: SQLite
- **API**: Agnes AI API

## 项目结构

```
AgnesBox/
├── backend/                 # 后端项目
│   ├── app/                # 应用代码
│   │   ├── api/           # API路由
│   │   ├── core/          # 核心配置
│   │   ├── models/        # 数据模型
│   │   └── services/      # 服务层
│   ├── main.py            # 主应用
│   └── requirements.txt   # Python依赖
├── frontend/               # 前端项目
│   ├── public/            # 静态资源
│   ├── src/               # 源代码
│   │   ├── components/    # 组件
│   │   ├── pages/         # 页面
│   │   └── services/      # API服务
│   └── package.json       # Node.js依赖
├── config/                 # 配置文件
└── docs/                   # 文档
```

## 快速开始

### 1. 环境准备

确保已安装：
- **Python 3.8+** - [下载地址](https://www.python.org/downloads/)
  - 安装时勾选 "Add Python to PATH"
- **Node.js 16+** - [下载地址](https://nodejs.org/)
  - 安装时选择 LTS 版本

### 2. 检查环境

双击 `check_env.bat` 检查环境是否配置正确。

### 3. 配置API密钥

复制配置文件并填入你的Agnes API密钥：

```bash
copy config\.env.example config\.env
# 编辑 config\.env 文件，填入你的API密钥
```

### 4. 启动服务

**方式一：服务管理器（推荐）**
```
双击 service.bat
选择 [1] 启动服务
```

**方式二：一键启动**
```
双击 start.bat
```

### 5. 访问应用

- 前端: http://localhost:3000
- 后端API文档: http://localhost:8000/docs

### 6. 停止服务

- 服务管理器：选择 `[2] 停止服务`
- 关闭对应命令行窗口

## API接口

### 图片生成
- **POST** `/api/image/generate` - 生成图片
- 参数: prompt, size, model, image_urls

### 视频生成
- **POST** `/api/video/generate` - 创建视频生成任务
- **GET** `/api/video/status/{task_id}` - 查询视频生成状态

### 历史记录
- **GET** `/api/history/list` - 获取记录列表
- **GET** `/api/history/detail/{task_id}` - 获取记录详情
- **GET** `/api/history/statistics` - 获取统计信息
- **DELETE** `/api/history/{task_id}` - 删除记录

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| AGNES_API_KEY | Agnes API密钥 | - |
| AGNES_API_BASE_URL | API基础URL | https://apihub.agnes-ai.com |
| DATABASE_URL | 数据库连接URL | sqlite+aiosqlite:///./agnesbox.db |
| APP_NAME | 应用名称 | AgnesBox |
| DEBUG | 调试模式 | true |

## 支持的模型

### 图片模型
- `agnes-image-2.0-flash` - Agnes Image 2.0 Flash
- `agnes-image-2.1-flash` - Agnes Image 2.1 Flash

### 视频模型
- `agnes-video-v2.0` - Agnes Video V2.0
- `agnes-video-2.5` - Agnes Video 2.5
- `agnes-video-2.5-flash` - Agnes Video 2.5 Flash

## 许可证

MIT License