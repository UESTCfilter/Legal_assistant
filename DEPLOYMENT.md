# 部署指南

本文档提供法律AI助手的完整部署说明，包括本地开发环境、生产环境和Docker部署方案。

---

## 📋 目录

- [环境要求](#-环境要求)
- [本地部署](#-本地部署)
- [生产环境部署](#-生产环境部署)
- [Docker部署](#-docker部署)
- [配置说明](#-配置说明)
- [故障排查](#-故障排查)

---

## 💻 环境要求

### 基础要求

| 项目 | 最低配置 | 推荐配置 |
|-----|---------|---------|
| Python | 3.8+ | 3.11+ |
| 内存 | 4GB | 8GB+ |
| 磁盘 | 2GB | 10GB+ |
| 网络 | 可访问外网 | 稳定外网连接 |

### 系统支持

- ✅ Windows 10/11
- ✅ macOS 10.15+
- ✅ Linux (Ubuntu 18.04+, CentOS 7+)

### 依赖服务

- **必需**：Moonshot API Key (或其他兼容OpenAI API的大模型服务)
- **可选**：PaddleOCR（用于图片OCR识别）

---

## 🚀 本地部署

### 1. 准备工作

```bash
# 克隆项目
git clone <repository-url>
cd legal-ai-assistant

# 创建数据目录
mkdir -p data/legal_docs
mkdir -p data/db
```

### 2. 环境配置

```bash
cd backend

# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件
# Windows
notepad .env

# macOS/Linux
vim .env
```

**必须配置项**：

```env
# 选择一个大模型API（推荐Moonshot）
MOONSHOT_API_KEY=sk-your-moonshot-api-key

# 安全密钥（生产环境务必修改！）
SECRET_KEY=your-unique-secret-key-here
```

### 3. 安装依赖

#### 方式一：使用venv（推荐）

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

#### 方式二：使用conda

```bash
# 创建conda环境
conda create -n legal-ai python=3.11
conda activate legal-ai

# 安装依赖
pip install -r requirements.txt
```

#### 方式三：使用poetry

```bash
# 安装poetry
pip install poetry

# 安装依赖
poetry install

# 激活环境
poetry shell
```

### 4. 初始化数据库

```bash
# 数据库会自动初始化，也可手动运行
python -c "from database import init_database; init_database()"
```

### 5. 启动服务

```bash
# 开发模式（热重载）
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# 生产模式
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4

# 或使用main.py直接启动
python main.py
```

### 6. 访问服务

- API服务：http://localhost:8000
- API文档：http://localhost:8000/docs
- 前端页面：打开 `frontend/index.html`

---

## 🏭 生产环境部署

### 服务器要求

| 配置项 | 小型部署 | 中型部署 | 大型部署 |
|-------|---------|---------|---------|
| CPU | 2核 | 4核 | 8核+ |
| 内存 | 4GB | 8GB | 16GB+ |
| 存储 | 20GB SSD | 50GB SSD | 100GB+ SSD |
| 带宽 | 5Mbps | 10Mbps | 20Mbps+ |

### 部署架构

```
                    ┌─────────────┐
                    │   Nginx     │  ← 反向代理 + SSL
                    │   (80/443)  │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
        ┌─────▼─────┐ ┌────▼────┐ ┌────▼────┐
        │ 后端服务1  │ │后端服务2 │ │后端服务3 │  ← 负载均衡
        │  :8001    │ │  :8002  │ │  :8003  │
        └───────────┘ └─────────┘ └─────────┘
              │            │            │
              └────────────┼────────────┘
                           │
                    ┌──────▼──────┐
                    │   SQLite    │  ← 数据库
                    │   (文件)    │
                    └─────────────┘
                           │
                    ┌──────▼──────┐
                    │  RAG数据    │  ← 知识库
                    └─────────────┘
```

### 生产环境配置

#### 1. 系统级配置

```bash
# 创建专用用户
sudo useradd -r -s /bin/false legalai
sudo mkdir -p /opt/legal-ai-assistant
sudo chown legalai:legalai /opt/legal-ai-assistant

# 上传项目文件
cd /opt/legal-ai-assistant
# 复制项目文件...

# 设置权限
sudo chown -R legalai:legalai /opt/legal-ai-assistant
sudo chmod 750 /opt/legal-ai-assistant
```

#### 2. Systemd服务配置

创建服务文件 `/etc/systemd/system/legal-ai.service`：

```ini
[Unit]
Description=Legal AI Assistant
After=network.target

[Service]
Type=simple
User=legalai
Group=legalai
WorkingDirectory=/opt/legal-ai-assistant/backend
Environment="PATH=/opt/legal-ai-assistant/backend/venv/bin"
Environment="MOONSHOT_API_KEY=sk-your-api-key"
Environment="SECRET_KEY=your-production-secret-key"
Environment="PORT=8000"
Environment="HOST=127.0.0.1"
ExecStart=/opt/legal-ai-assistant/backend/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable legal-ai
sudo systemctl start legal-ai
sudo systemctl status legal-ai
```

#### 3. Nginx反向代理配置

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    # 重定向到HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;

    # SSL证书配置
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # 静态文件
    location / {
        root /opt/legal-ai-assistant/frontend;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # API代理
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # 流式响应优化
    location /chat/stream {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Connection '';
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 3600s;
    }
}
```

测试并重载Nginx：

```bash
sudo nginx -t
sudo systemctl reload nginx
```

#### 4. 防火墙配置

```bash
# 开放必要端口
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

### 生产环境环境变量

```env
# 大模型API（生产环境建议配置多个备用）
MOONSHOT_API_KEY=sk-your-production-key

# 服务配置
HOST=127.0.0.1
PORT=8000

# 安全配置（必须修改！）
SECRET_KEY=your-256-bit-secret-key-change-this

# JWT配置
ACCESS_TOKEN_EXPIRE_DAYS=7

# 日志级别
LOG_LEVEL=INFO
```

---

## 🐳 Docker部署

### 使用Docker运行

```bash
# 拉取镜像
docker pull legal-ai-assistant:latest

# 运行容器
docker run -d \
  --name legal-ai \
  -p 8000:8000 \
  -e MOONSHOT_API_KEY=sk-your-key \
  -e SECRET_KEY=your-secret \
  -v $(pwd)/data:/app/data \
  --restart unless-stopped \
  legal-ai-assistant:latest
```

### 使用Docker Compose

创建 `docker-compose.yml`：

```yaml
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: legal-ai-backend
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      - MOONSHOT_API_KEY=${MOONSHOT_API_KEY}
      - SECRET_KEY=${SECRET_KEY}
      - PORT=8000
      - HOST=0.0.0.0
    volumes:
      - ./data:/app/data
      - ./backend/rag_data:/app/rag_data
    networks:
      - legal-ai-network

  nginx:
    image: nginx:alpine
    container_name: legal-ai-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./frontend:/usr/share/nginx/html:ro
      - ./nginx.conf:/etc/nginx/conf.d/default.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - backend
    networks:
      - legal-ai-network

networks:
  legal-ai-network:
    driver: bridge
```

启动服务：

```bash
# 启动
docker-compose up -d

# 查看日志
docker-compose logs -f backend

# 停止
docker-compose down
```

### Dockerfile示例

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建数据目录
RUN mkdir -p /app/data /app/rag_data

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## ⚙️ 配置说明

### 环境变量详解

| 变量名 | 必需 | 默认值 | 说明 |
|-------|-----|-------|------|
| `MOONSHOT_API_KEY` | ✅ | - | Moonshot API密钥 |
| `ZHIPU_API_KEY` | ❌ | - | 智谱AI API密钥（备用） |
| `OPENAI_API_KEY` | ❌ | - | OpenAI API密钥（备用） |
| `SECRET_KEY` | ✅ | - | JWT签名密钥，生产环境必须修改 |
| `PORT` | ❌ | 8000 | 服务端口 |
| `HOST` | ❌ | 0.0.0.0 | 监听地址 |
| `ACCESS_TOKEN_EXPIRE_DAYS` | ❌ | 7 | JWT令牌过期天数 |
| `LOG_LEVEL` | ❌ | INFO | 日志级别 |

### 数据库配置

项目使用SQLite数据库，数据存储在 `data/db/legal_ai.db`。

如需使用其他数据库（如PostgreSQL），修改 `database.py`：

```python
# PostgreSQL示例
DATABASE_URL = "postgresql+asyncpg://user:password@localhost/legal_ai"
```

### RAG知识库配置

知识库数据存储在 `backend/rag_data/` 目录：

- `chunks.pkl` - 文档向量数据

可通过以下方式初始化：

```bash
# API方式
curl -X POST "http://localhost:8000/knowledge/initialize"

# 或直接上传文档
curl -X POST "http://localhost:8000/knowledge/upload" -F "file=@doc.pdf"
```

---

## 🔧 故障排查

### 常见问题

#### 1. 启动失败 - 端口被占用

```bash
# 查找占用端口的进程
lsof -i :8000

# 或更换端口
PORT=8001 python main.py
```

#### 2. 依赖安装失败

```bash
# 更新pip
pip install --upgrade pip

# 安装编译依赖（Ubuntu/Debian）
sudo apt-get install python3-dev build-essential

# 安装编译依赖（CentOS/RHEL）
sudo yum install python3-devel gcc
```

#### 3. OCR功能不可用

```bash
# 安装PaddleOCR依赖
pip install paddlepaddle paddleocr

# 首次使用会自动下载模型
```

#### 4. 数据库权限错误

```bash
# 检查目录权限
ls -la data/db/

# 修复权限
chmod 755 data/db
chown -R $USER:$USER data/
```

#### 5. API调用失败

```bash
# 检查API密钥
curl https://api.moonshot.cn/v1/models \
  -H "Authorization: Bearer $MOONSHOT_API_KEY"

# 检查网络连接
ping api.moonshot.cn
```

### 日志查看

```bash
# 查看应用日志
tail -f data/app.log

# Docker日志
docker logs -f legal-ai

# Systemd日志
journalctl -u legal-ai -f
```

### 性能优化

1. **启用Gzip压缩**（Nginx）
2. **使用连接池**（修改database.py）
3. **开启Redis缓存**（需要额外配置）
4. **启用HTTP/2**

---

## 📞 技术支持

遇到问题？

1. 查看 [API文档](./API_DOCUMENTATION.md)
2. 提交 [GitHub Issue](../../issues)
3. 联系技术支持

---

**注意**：生产环境部署前，请务必修改默认的 `SECRET_KEY` 并配置HTTPS！
