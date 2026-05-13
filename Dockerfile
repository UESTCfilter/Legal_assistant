# 法律AI助手 - Docker 镜像
FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    libffi-dev \
    libsqlite3-dev \
    && rm -rf /var/lib/apt/lists/*

# 先复制依赖文件并安装
COPY backend/requirements.txt ./backend/
RUN pip install --no-cache-dir -r backend/requirements.txt

# 复制后端代码
COPY backend ./backend

# 复制前端代码
COPY frontend ./frontend

# 复制数据目录结构
COPY data ./data

# 创建必要的目录（确保挂载卷时有正确权限）
RUN mkdir -p /app/logs /app/data/db /app/data/legal_docs /app/backend/rag_data

# 设置环境变量
ENV PYTHONPATH=/app/backend
ENV DATABASE_URL=sqlite+aiosqlite:///app/data/db/legal_ai.db

# 工作目录设为 backend
WORKDIR /app/backend

# 暴露端口
EXPOSE 8003

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8003/')" || exit 1

# 启动命令
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003", "--workers", "1"]
