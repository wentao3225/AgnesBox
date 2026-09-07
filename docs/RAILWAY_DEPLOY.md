# AgnesBox Railway 部署指南

## 前置准备

1. **GitHub 账号**：代码推送到 GitHub
2. **Railway 账号**：https://railway.app（用 GitHub 登录）
3. **Agnes AI API Key**：你的 API 密钥

---

## 第一步：推送代码到 GitHub

```bash
# 在项目根目录
git add -A
git commit -m "feat: 添加 Railway 部署配置"
git push origin main
```

---

## 第二步：创建 Railway 项目

1. 登录 https://railway.app
2. 点击 **"New Project"**
3. 选择 **"Deploy from GitHub repo"**
4. 选择你的 `AgnesBox` 仓库
5. Railway 会自动检测项目并开始构建

---

## 第三步：配置环境变量

在 Railway 项目页面：

1. 点击 **"Variables"** 标签
2. 添加以下环境变量：

| 变量名 | 值 | 说明 |
|--------|-----|------|
| `AGNES_API_KEY` | `sk-zmegU0rok6WkGxxf8wLJL7cjDUViZwMywrFSb9QOiS69vZLq` | Agnes API 密钥 |
| `AGNES_API_BASE_URL` | `https://apihub.agnes-ai.com` | API 地址 |
| `DEBUG` | `false` | 关闭调试模式 |

3. 点击 **"Save"**

---

## 第四步：等待部署

1. Railway 会自动构建和部署
2. 点击 **"Deployments"** 标签查看部署状态
3. 构建完成后，点击 **"View"** 打开网站

---

## 第五步：自定义域名（可选）

1. 点击 **"Settings"** 标签
2. 在 **"Networking"** 部分
3. 点击 **"Generate Domain"** 获取免费域名
4. 或者添加自己的域名

---

## 常见问题

### 构建失败？
- 检查构建日志，确保 Node.js 版本兼容
- Railway 默认使用最新 Node.js

### API 调用失败？
- 确认环境变量已正确设置
- 检查 `AGNES_API_KEY` 是否有效

### 数据库问题？
- Railway 使用 SQLite，数据存储在容器中
- 容器重启后数据会丢失
- 如需持久化，考虑使用 Railway 的 PostgreSQL 插件

---

## 费用

- Railway 免费额度：$5/月
- 个人使用足够
- 超出免费额度后按使用量计费

---

## 更新部署

每次推送到 GitHub，Railway 会自动重新部署：

```bash
git add -A
git commit -m "feat: 更新功能"
git push origin main
```
