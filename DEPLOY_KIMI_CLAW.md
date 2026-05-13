# 法律AI助手 - Kimi Claw 部署指南

## 📋 前置要求

- Kimi Claw 账号
- Moonshot AI API Key（用于大模型调用）
- 基础 Linux 命令知识

---

## 🚀 快速部署步骤

### 1. 创建项目

登录 Kimi Claw 控制台，创建新项目：

```bash
# 项目配置
项目名称: legal-ai-assistant
运行时: Python 3.10+
端口: 8003
```

### 2. 上传代码

**方式一：Git 克隆**

```bash
# 在 Kimi Claw 终端中执行
git clone <你的代码仓库地址>
cd legal-ai-assistant
```

**方式二：ZIP 上传**

1. 将项目打包为 ZIP
2. 通过 Kimi Claw 文件管理器上传
3. 解压：`unzip legal-ai-assistant.zip`

### 3. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 4. 配置环境变量

在 Kimi Claw 控制台设置环境变量：

```bash
MOONSHOT_API_KEY=your_moonshot_api_key_here
SECRET_KEY=your_secret_key_for_jwt
DATABASE_URL=sqlite:///app/data/db/legal_ai.db
```

或者在 backend 目录创建 `.env` 文件：

```bash
cat > .env << 'EOF'
MOONSHOT_API_KEY=sk-your-api-key
SECRET_KEY=your-random-secret-key
DATABASE_URL=sqlite+aiosqlite:///app/data/db/legal_ai.db
EOF
```

### 5. 初始化数据库

```bash
cd backend
python -c "from database import init_database; init_database()"
```

### 6. 配置启动命令

在 Kimi Claw 控制台设置启动命令：

```bash
cd backend && python -m uvicorn main:app --host 0.0.0.0 --port 8003
```

或者使用 `start.sh` 脚本：

```bash
#!/bin/bash
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8003 --workers 2
```

### 7. 前端部署（可选）

如果 Kimi Claw 支持静态文件服务：

```bash
# 安装 http-server
npm install -g http-server

# 启动前端
cd frontend
http-server -p 3000 --cors
```

或者将前端构建为静态文件，由后端提供：

```python
# 在 main.py 中添加
from fastapi.staticfiles import StaticFiles
app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")
```

---

## ⚙️ 详细配置

### Nginx 反向代理（如需要）

```nginx
server {
    listen 80;
    server_name your-domain.kimi.claw;
    
    location / {
        proxy_pass http://127.0.0.1:8003;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    location /docs {
        proxy_pass http://127.0.0.1:8003/docs;
    }
}
```

### 持久化存储配置

Kimi Claw 通常有临时文件系统，需要配置持久化存储：

```python
# backend/config.py 修改
import os

# 使用 Kimi Claw 提供的持久化目录
DATA_DIR = os.environ.get('DATA_DIR', '/app/data')
DOCUMENTS_PATH = os.path.join(DATA_DIR, 'legal_docs')
DB_PATH = os.path.join(DATA_DIR, 'db/legal_ai.db')
```

### 日志配置

```python
# backend/logger.py 修改日志路径
LOG_FILE = os.path.join(os.environ.get('LOG_DIR', '/app/logs'), 'legal_ai.log')
```

---

## 🔧 常见问题

### 1. 端口冲突

```bash
# 检查端口占用
lsof -i :8003

# 更换端口
python -m uvicorn main:app --host 0.0.0.0 --port $PORT
```

### 2. 内存不足

```bash
# 使用更少的 worker
python -m uvicorn main:app --host 0.0.0.0 --port 8003 --workers 1
```

### 3. 文件上传限制

```python
# main.py 中修改上传限制
app = FastAPI()

@app.middleware("http")
async def limit_upload_size(request, call_next):
    if request.method == "POST" and request.headers.get("content-length"):
        content_length = int(request.headers.get("content-length"))
        if content_length > 50 * 1024 * 1024:  # 50MB
            return JSONResponse(status_code=413, content={"detail": "文件过大"})
    return await call_next(request)
```

### 4. CORS 配置

```python
# main.py 中确保 CORS 配置正确
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境建议指定具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 🐳 Docker 部署（推荐）

创建 `Dockerfile`：

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制项目文件
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY frontend ./frontend
COPY data ./data

# 创建必要目录
RUN mkdir -p /app/logs /app/data/db /app/data/legal_docs

WORKDIR /app/backend

# 暴露端口
EXPOSE 8003

# 启动命令
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8003"]
```

创建 `docker-compose.yml`：

```yaml
version: '3.8'

services:
  legal-ai:
    build: .
    ports:
      - "8003:8003"
    environment:
      - MOONSHOT_API_KEY=${MOONSHOT_API_KEY}
      - SECRET_KEY=${SECRET_KEY}
      - DATABASE_URL=sqlite+aiosqlite:///app/data/db/legal_ai.db
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    restart: unless-stopped
```

在 Kimi Claw 中使用 Docker：

```bash
# 构建镜像
docker build -t legal-ai-assistant .

# 运行容器
docker run -d -p 8003:8003 \
  -e MOONSHOT_API_KEY=your_key \
  -e SECRET_KEY=your_secret \
  -v /app/data:/app/data \
  --name legal-ai \
  legal-ai-assistant
```

---

## 📊 监控和日志

### 健康检查端点

```bash
# 测试服务是否正常
curl http://localhost:8003/
```

### 查看日志

```bash
# 实时日志
tail -f /app/logs/legal_ai.log

# Kimi Claw 控制台日志
# 在"日志"标签页查看
```

### 性能监控

```bash
# 查看资源使用
top
htop

# 查看磁盘使用
df -h
du -sh /app/data
```

---

## 🔐 安全建议

1. **修改默认密码**
   ```bash
   # 修改管理员密码
   python create_admin.py --username admin --password your_new_password
   ```

2. **启用 HTTPS**
   - 在 Kimi Claw 控制台申请 SSL 证书
   - 或使用 Cloudflare 等 CDN

3. **API 密钥保护**
   - 不要将 `.env` 文件提交到 Git
   - 使用 Kimi Claw 环境变量功能

4. **访问控制**
   ```python
   # 限制特定 IP 访问
   @app.middleware("http")
   async def ip_whitelist(request, call_next):
       client_ip = request.client.host
       allowed_ips = os.getenv("ALLOWED_IPS", "").split(",")
       if allowed_ips and client_ip not in allowed_ips:
           return JSONResponse(status_code=403, content={"detail": "Access denied"})
       return await call_next(request)
   ```

---

## 📝 部署检查清单

- [ ] 代码已上传到 Kimi Claw
- [ ] Python 依赖已安装
- [ ] 环境变量已配置（MOONSHOT_API_KEY、SECRET_KEY）
- [ ] 数据库已初始化
- [ ] 数据目录已挂载（持久化）
- [ ] 服务端口已设置（8003）
- [ ] 启动命令已配置
- [ ] 健康检查通过（curl localhost:8003/）
- [ ] 前端页面可正常访问
- [ ] API 文档可访问（/docs）
- [ ] 登录功能正常
- [ ] 对话功能正常

---

## 🆘 获取帮助

遇到问题？

1. 查看 Kimi Claw 官方文档
2. 检查应用日志：`tail -f /app/logs/legal_ai.log`
3. 测试 API：`curl -X POST http://localhost:8003/chat -H "Content-Type: application/json" -d '{"question":"test"}'`

---

**祝你部署顺利！** 🎉
