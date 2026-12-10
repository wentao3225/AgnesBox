# ---------- 前端构建 ----------
FROM node:20-alpine AS frontend-builder
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---------- 后端运行时 ----------
FROM python:3.14-slim
ENV PYTHONUNBUFFERED=1 \
    AGNESBOX_DATA_DIR=/app/data
WORKDIR /app/backend

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./

# 前端产物放到 project_root/frontend/dist，main.py 的 _get_frontend_dir() 优先取这里
COPY --from=frontend-builder /build/dist /app/frontend/dist

# SQLite 数据库与图片备份的持久化目录（挂载卷）
RUN mkdir -p /app/data/images

EXPOSE 9000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9000"]
