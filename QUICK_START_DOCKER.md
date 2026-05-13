# 🐳 Docker 快速部署指南

## 1分钟快速启动

### 步骤 1：配置环境变量

```bash
# Linux/Mac
cp .env.example .env
nano .env  # 编辑 MOONSHOT_API_KEY

# Windows
copy .env.example .env
notepad .env  # 编辑 MOONSHOT_API_KEY
```

编辑 `.env` 文件，填入你的 Moonshot AI API Key：
```
MOONSHOT_API_KEY=sk-your-actual-api-key
SECRET_KEY=your-random-secret-key
```

### 步骤 2：一键启动

**Linux/Mac：**
```bash
chmod +x start-docker.sh
./start-docker.sh
```

**Windows：**
```cmd
start-docker.bat
```

### 步骤 3：访问应用

- **主页面**：http://localhost:8003
- **API 文档**：http://localhost:8003/docs
- **管理员账号**：admin / admin123

---

## 手动操作命令

### 构建并启动
```bash
docker-compose up -d --build
```

### 查看日志
```bash
docker-compose logs -f
```

### 停止服务
```bash
docker-compose down
```

### 重启服务
```bash
docker-compose restart
```

### 更新代码后重新部署
```bash
docker-compose down
docker-compose up -d --build
```

---

## 目录说明

```
.
├── data/               # 数据目录（持久化）
│   ├── db/            # SQLite 数据库
│   └── legal_docs/    # 上传的法律文档
├── logs/              # 日志文件
├── backend/rag_data/  # RAG 向量数据
├── docker-compose.yml # Docker 配置
├── Dockerfile         # 镜像构建文件
└── .env              # 环境变量
```

---

## 常见问题

### 端口被占用
修改 `docker-compose.yml` 中的端口映射：
```yaml
ports:
  - "8080:8003"  # 将 8080 改为你想要的端口
```

### 内存不足
修改 `docker-compose.yml` 中的资源限制：
```yaml
deploy:
  resources:
    limits:
      memory: 1G  # 降低内存限制
```

### 数据备份
数据存储在 `./data` 目录，直接备份此目录即可：
```bash
tar -czvf backup.tar.gz data/ logs/
```

### 恢复数据
```bash
tar -xzvf backup.tar.gz
```

---

## 生产环境建议

1. **修改默认密码**：首次登录后立即修改 admin 密码
2. **启用 HTTPS**：使用 Nginx 或 Traefik 反向代理
3. **定期备份**：设置定时任务备份 data 目录
4. **监控日志**：使用 `docker-compose logs -f` 监控运行状态

---

**祝使用愉快！** 🎉
