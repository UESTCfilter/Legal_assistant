# 法律AI助手

<p align="center">
  <img src="https://img.shields.io/badge/version-0.4.0-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/python-3.8+-brightgreen.svg" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License">
</p>

<p align="center">
  <b>基于大模型的智能法律咨询平台，提供专业的法律问答、知识库检索、文书生成和案例分析服务</b>
</p>

---

## 📋 目录

- [项目简介](#-项目简介)
- [功能特性](#-功能特性)
- [技术架构](#-技术架构)
- [快速开始](#-快速开始)
- [安装部署](#-安装部署)
- [使用说明](#-使用说明)
- [API文档](#-api文档)
- [项目结构](#-项目结构)
- [贡献指南](#-贡献指南)
- [许可证](#-许可证)

---

## 🎯 项目简介

法律AI助手是一款面向普通用户和法律工作者的智能法律咨询平台。系统基于 Moonshot AI 大模型，结合 RAG（检索增强生成）技术，能够：

- **智能问答**：回答民法、劳动法、合同法等常见法律问题
- **知识库检索**：基于上传的法律文档提供精准引用回答
- **文书生成**：自动生成起诉状、仲裁申请书等法律文书
- **合同审查**：智能分析合同风险，提供修改建议
- **案例检索**：提供典型案例和法律资源推荐

> ⚠️ **免责声明**：本系统提供的回答仅供参考，不构成正式法律意见。涉及重大法律问题，请咨询专业律师。

---

## ✨ 功能特性

### 核心功能

| 功能模块 | 描述 | 状态 |
|---------|------|------|
| 💬 智能问答 | 基于大模型的法律咨询对话，支持多轮对话 | ✅ |
| 📚 RAG知识库 | 混合检索（语义+关键词），支持文档上传 | ✅ |
| 📝 文书生成 | 支持起诉状、仲裁申请书等10+种文书 | ✅ |
| 🔍 合同审查 | 自动识别风险条款，评估风险等级 | ✅ |
| 📖 案例库 | 典型案例管理和检索 | ✅ |
| 🔎 联网搜索 | 搜索相关法律法规和资讯 | ✅ |
| 👤 用户系统 | 注册登录、对话历史持久化 | ✅ |
| 🌊 流式输出 | 打字机效果，实时响应 | ✅ |

### 支持的文档格式

- **文本**：.txt, .md
- **Office**：.pdf, .docx, .doc, .xlsx, .xls
- **图片**：.png, .jpg, .jpeg, .bmp
- **数据**：.csv, .json, .xml, .html

---

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         前端层 (Frontend)                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │  HTML/CSS   │  │ JavaScript  │  │    响应式UI设计          │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼ HTTP/REST API
┌─────────────────────────────────────────────────────────────────┐
│                         服务层 (Backend)                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                    FastAPI Web服务                      │   │
│  └─────────────────────────────────────────────────────────┘   │
│                              │                                  │
│  ┌─────────────┬─────────────┼─────────────┬─────────────────┐ │
│  │   对话管理   │   RAG检索   │   文档生成   │    合同审查     │ │
│  │  用户认证   │   混合检索   │   模板渲染   │    风险分析     │ │
│  └─────────────┴─────────────┴─────────────┴─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                         数据层 (Data)                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │   SQLite    │  │  文件存储   │  │    向量知识库            │  │
│  │  (SQLAlchemy)│  │  (文档/PDF) │  │   (Hybrid Embedding)    │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      AI/LLM服务层                                │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                   Moonshot AI API                        │   │
│  │              (moonshot-v1-8k 模型)                       │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### 技术栈

| 层级 | 技术 |
|-----|------|
| 后端框架 | FastAPI, Uvicorn |
| 数据库 | SQLite + SQLAlchemy (异步) |
| AI模型 | Moonshot AI (OpenAI兼容API) |
| RAG技术 | Hybrid Embedding + BM25 |
| 文档解析 | PyMuPDF, python-docx, PaddleOCR |
| 认证安全 | JWT, bcrypt |
| 前端 | 原生 HTML/CSS/JS |

---

## 🚀 快速开始

### 环境要求

- Python 3.8+
- 4GB+ RAM
- 磁盘空间 2GB+

### 一键启动

```bash
# 1. 克隆项目
git clone <repository-url>
cd legal-ai-assistant

# 2. 配置环境变量
cd backend
cp .env.example .env
# 编辑 .env 文件，设置 MOONSHOT_API_KEY

# 3. 创建虚拟环境
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 启动服务
python main.py
```

服务启动后，访问 http://localhost:8000 查看API状态，前端页面位于 `frontend/index.html`。

---

## 📦 安装部署

详细部署指南请参考 [DEPLOYMENT.md](./DEPLOYMENT.md)

### 本地部署

```bash
# 安装基础依赖
pip install -r requirements.txt

# 启动服务（默认端口8000）
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Docker 部署（可选）

```bash
# 构建镜像
docker build -t legal-ai-assistant .

# 运行容器
docker run -d \
  -p 8000:8000 \
  -e MOONSHOT_API_KEY=your_key \
  -v $(pwd)/data:/app/data \
  legal-ai-assistant
```

---

## 📖 使用说明

### 1. 基础问答

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "试用期内被辞退有补偿吗？",
    "use_rag": false
  }'
```

### 2. 知识库问答（RAG）

```bash
# 上传文档
curl -X POST "http://localhost:8000/knowledge/upload" \
  -F "file=@/path/to/legal_doc.pdf"

# 使用RAG问答
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "根据劳动合同法，经济补偿如何计算？",
    "use_rag": true
  }'
```

### 3. 生成法律文书

```bash
curl -X POST "http://localhost:8000/document/generate" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "doc_type": "劳动仲裁申请书",
    "case_description": "本人在某公司工作3年，公司未缴纳社保..."
  }'
```

### 4. 合同审查

```bash
curl -X POST "http://localhost:8000/contract/analyze" \
  -F "file=@/path/to/contract.pdf"
```

---

## 📚 API文档

完整API文档请参考 [API_DOCUMENTATION.md](./API_DOCUMENTATION.md)

### 主要API端点

| 端点 | 方法 | 描述 |
|-----|------|------|
| `/` | GET | 服务状态检查 |
| `/chat` | POST | 法律咨询问答 |
| `/chat/stream` | POST | 流式问答（SSE） |
| `/knowledge/upload` | POST | 上传知识库文档 |
| `/document/generate` | POST | 生成法律文书 |
| `/contract/analyze` | POST | 合同风险分析 |
| `/cases/search` | POST | 案例搜索 |
| `/auth/login` | POST | 用户登录 |
| `/auth/register` | POST | 用户注册 |

### API交互式文档

启动服务后，可访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## 📂 项目结构

```
legal-ai-assistant/
├── backend/                    # 后端服务
│   ├── main.py                 # FastAPI主应用
│   ├── auth.py                 # 用户认证模块
│   ├── database.py             # 数据库模型和操作
│   ├── rag.py                  # RAG检索模块
│   ├── document_generator.py   # 文书生成模块
│   ├── document_parser.py      # 文档解析模块
│   ├── case_library.py         # 案例库模块
│   ├── web_search.py           # 联网搜索模块
│   ├── requirements.txt        # Python依赖
│   ├── .env.example            # 环境变量示例
│   └── rag_data/               # 知识库数据存储
│
├── frontend/                   # 前端页面
│   ├── index.html              # 主页面
│   ├── css/                    # 样式文件
│   └── js/                     # JavaScript脚本
│       ├── auth.js             # 认证相关
│       ├── case-library.js     # 案例库功能
│       └── document-generator.js # 文书生成
│
├── data/                       # 数据存储
│   ├── db/                     # SQLite数据库
│   └── legal_docs/             # 法律文档目录
│
├── README.md                   # 项目说明
├── DEPLOYMENT.md               # 部署指南
├── API_DOCUMENTATION.md        # API文档
└── CHANGELOG.md                # 版本日志
```

---

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

### 开发流程

1. Fork 本仓库
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

### 代码规范

- 遵循 PEP 8 Python代码规范
- 使用类型注解
- 编写清晰的文档字符串
- 保持测试覆盖率

### 待办事项

- [ ] 支持更多大模型（GPT-4、Claude等）
- [ ] 语音输入/输出功能
- [ ] 多语言支持
- [ ] 移动端APP
- [ ] 知识库权限管理

---

## 📄 许可证

本项目基于 [MIT License](LICENSE) 开源。

---

## 🙏 致谢

- [Moonshot AI](https://www.moonshot.cn/) - 大模型API支持
- [FastAPI](https://fastapi.tiangolo.com/) - Web框架
- [ChromaDB](https://www.trychroma.com/) - 向量数据库参考

---

## 📞 联系我们

如有问题或建议，欢迎通过以下方式联系：

- 提交 [GitHub Issue](../../issues)
- 发送邮件至: support@legal-ai-assistant.com

---

<p align="center">
  Made with ❤️ for Legal Tech
</p>
