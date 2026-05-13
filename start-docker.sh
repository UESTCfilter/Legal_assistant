#!/bin/bash

# 法律AI助手 - Docker 启动脚本

set -e

echo "🚀 法律AI助手 Docker 启动脚本"
echo "================================"

# 检查 Docker 是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ 错误：Docker 未安装"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ 错误：Docker Compose 未安装"
    exit 1
fi

# 检查 .env 文件
if [ ! -f ".env" ]; then
    echo "⚠️ 警告：.env 文件不存在"
    echo "正在从 .env.example 创建..."
    cp .env.example .env
    echo "⚠️ 请编辑 .env 文件，填写 MOONSHOT_API_KEY 后再运行"
    exit 1
fi

# 检查 MOONSHOT_API_KEY 是否已设置
if grep -q "MOONSHOT_API_KEY=sk-your-moonshot-api-key" .env; then
    echo "❌ 错误：请在 .env 文件中设置有效的 MOONSHOT_API_KEY"
    exit 1
fi

# 创建必要目录
echo "📁 创建数据目录..."
mkdir -p data/db data/legal_docs logs backend/rag_data

# 构建镜像
echo "🔨 构建 Docker 镜像..."
docker-compose build

# 启动服务
echo "🚀 启动服务..."
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 5

# 检查健康状态
echo "🏥 检查服务健康状态..."
if docker-compose ps | grep -q "healthy"; then
    echo "✅ 服务已正常启动！"
    echo ""
    echo "📍 访问地址："
    echo "   - 主页面：http://localhost:8003"
    echo "   - API 文档：http://localhost:8003/docs"
    echo ""
    echo "📋 常用命令："
    echo "   - 查看日志：docker-compose logs -f"
    echo "   - 停止服务：docker-compose down"
    echo "   - 重启服务：docker-compose restart"
    echo ""
    echo "🔑 默认管理员账号：admin / admin123"
else
    echo "⚠️ 服务可能尚未完全启动，请稍后检查："
    echo "   docker-compose logs -f"
fi
