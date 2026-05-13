# API 文档

法律AI助手REST API完整文档。所有API均基于HTTP协议，使用JSON格式进行数据交换。

**基础URL**: `http://localhost:8000`

---

## 📋 目录

- [认证说明](#-认证说明)
- [错误码说明](#-错误码说明)
- [API端点列表](#-api端点列表)
  - [系统接口](#系统接口)
  - [对话接口](#对话接口)
  - [用户认证接口](#用户认证接口)
  - [知识库接口](#知识库接口)
  - [文档生成接口](#文档生成接口)
  - [合同审查接口](#合同审查接口)
  - [案例库接口](#案例库接口)
  - [搜索接口](#搜索接口)

---

## 🔐 认证说明

### JWT Token认证

需要认证的接口需在请求头中添加：

```
Authorization: Bearer {access_token}
```

### 获取Token

```bash
POST /auth/login
```

**请求体**：
```json
{
  "username": "user123",
  "password": "password123"
}
```

**响应**：
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 604800,
  "user": {
    "id": 1,
    "username": "user123",
    "email": "user@example.com",
    "is_active": true,
    "created_at": "2024-01-15T08:30:00"
  }
}
```

### Token使用示例

```bash
curl -X GET "http://localhost:8000/auth/me" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

---

## ⚠️ 错误码说明

| HTTP状态码 | 错误码 | 描述 | 解决方案 |
|-----------|-------|------|---------|
| 200 | - | 请求成功 | - |
| 400 | BAD_REQUEST | 请求参数错误 | 检查请求参数格式 |
| 401 | UNAUTHORIZED | 未认证 | 检查Token是否有效 |
| 403 | FORBIDDEN | 权限不足 | 检查用户权限 |
| 404 | NOT_FOUND | 资源不存在 | 检查资源ID是否正确 |
| 422 | VALIDATION_ERROR | 数据验证失败 | 检查字段格式要求 |
| 500 | INTERNAL_ERROR | 服务器内部错误 | 查看服务器日志 |

### 错误响应格式

```json
{
  "detail": "错误描述信息"
}
```

---

## 📡 API端点列表

### 系统接口

#### 服务状态检查

```http
GET /
```

**响应**：
```json
{
  "service": "法律AI助手",
  "version": "0.4.0",
  "status": "running",
  "features": [
    "basic_chat",
    "rag_knowledge_base",
    "conversation_history",
    "user_authentication",
    "data_persistence"
  ]
}
```

#### 健康检查

```http
GET /health
```

**响应**：
```json
{
  "status": "healthy"
}
```

---

### 对话接口

#### 创建对话

```http
POST /conversations
```

**响应**：
```json
{
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "created_at": "2024-01-15T10:30:00"
}
```

#### 获取对话列表

```http
GET /conversations
```

**响应**：
```json
{
  "conversations": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "试用期被辞退",
      "message_count": 4,
      "created_at": "2024-01-15T10:30:00",
      "updated_at": "2024-01-15T10:35:00"
    }
  ]
}
```

#### 获取对话详情

```http
GET /conversations/{conversation_id}
```

**响应**：
```json
{
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "试用期被辞退",
  "messages": [
    {
      "role": "user",
      "content": "试用期内被辞退有补偿吗？",
      "timestamp": 1705312200
    },
    {
      "role": "assistant",
      "content": "根据《劳动合同法》规定...",
      "timestamp": 1705312210
    }
  ]
}
```

#### 删除对话

```http
DELETE /conversations/{conversation_id}
```

**响应**：
```json
{
  "status": "success",
  "message": "对话已删除"
}
```

#### 法律咨询问答

```http
POST /chat
```

**请求体**：
```json
{
  "question": "试用期被辞退有补偿吗？",
  "use_rag": true,
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**参数说明**：

| 参数 | 类型 | 必需 | 说明 |
|-----|------|-----|------|
| question | string | ✅ | 用户问题，最少2个字符 |
| use_rag | boolean | ❌ | 是否使用RAG知识库，默认false |
| conversation_id | string | ❌ | 对话ID，不传则创建新对话 |

**响应**：
```json
{
  "answer": "根据《劳动合同法》第二十一条规定...",
  "disclaimer": "本回答由AI生成，仅供参考，不构成正式法律意见。如有需要请咨询专业律师。",
  "sources": [
    {
      "content": "第二十一条 在试用期中...",
      "source": "劳动合同法.pdf",
      "relevance_score": 0.92
    }
  ],
  "rag_used": true,
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

#### 流式问答（SSE）

```http
POST /chat/stream
```

**请求体**：
```json
{
  "question": "试用期被辞退有补偿吗？",
  "use_rag": true,
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**响应格式**（Server-Sent Events）：

```
data: {"type": "content", "content": "根据"}
data: {"type": "content", "content": "《劳动合同法》"}
data: {"type": "content", "content": "规定..."}
data: {"type": "done", "conversation_id": "550e8400...", "full_content": "完整回答内容", "rag_used": true}
```

**事件类型**：

| 类型 | 说明 |
|-----|------|
| content | 内容片段 |
| done | 完成，包含完整内容 |
| error | 错误信息 |

---

### 用户认证接口

#### 用户注册

```http
POST /auth/register
```

**请求体**：
```json
{
  "username": "user123",
  "email": "user@example.com",
  "password": "password123"
}
```

**约束条件**：
- username: 3-50字符，仅允许字母数字下划线
- email: 有效邮箱格式
- password: 最少6位字符

**响应**：
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 604800,
  "user": {
    "id": 1,
    "username": "user123",
    "email": "user@example.com",
    "is_active": true,
    "created_at": "2024-01-15T08:30:00"
  }
}
```

#### 用户登录

```http
POST /auth/login
```

**请求体**：
```json
{
  "username": "user123",
  "password": "password123"
}
```

**响应**：同上（注册响应）

#### 获取当前用户信息

```http
GET /auth/me
```

**认证**：需要

**响应**：
```json
{
  "user": {
    "id": 1,
    "username": "user123",
    "email": "user@example.com",
    "is_active": true,
    "created_at": "2024-01-15T08:30:00"
  },
  "stats": {
    "conversations": 5,
    "documents": 3,
    "generated_docs": 2
  }
}
```

#### 用户登出

```http
POST /auth/logout
```

**响应**：
```json
{
  "message": "登出成功"
}
```

---

### 用户专属对话接口

> 以下接口需要认证，对话数据会持久化存储

#### 创建用户对话

```http
POST /user/conversations
```

**认证**：需要

**响应**：
```json
{
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "created_at": "2024-01-15T10:30:00"
}
```

#### 获取用户对话列表

```http
GET /user/conversations?limit=100
```

**认证**：需要

**查询参数**：
- `limit`: 返回数量限制（默认100，最大500）

**响应**：
```json
{
  "conversations": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "试用期被辞退",
      "message_count": 4,
      "created_at": "2024-01-15T10:30:00",
      "updated_at": "2024-01-15T10:35:00"
    }
  ]
}
```

#### 用户问答

```http
POST /user/chat
```

**认证**：需要

**请求体**：
```json
{
  "question": "试用期被辞退有补偿吗？",
  "use_rag": true,
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**响应**：同 `/chat` 接口

---

### 知识库接口

#### 上传文档到知识库

```http
POST /knowledge/upload
```

**Content-Type**: `multipart/form-data`

**参数**：
- `file`: 文件（支持 .txt, .md, .pdf, .docx, .doc）

**响应**：
```json
{
  "status": "success",
  "message": "文档 '劳动法.pdf' 已成功添加到知识库",
  "details": {
    "source": "劳动法.pdf",
    "chunks_added": 15,
    "status": "success"
  }
}
```

#### 添加文本到知识库

```http
POST /knowledge/add-text
```

**Content-Type**: `application/x-www-form-urlencoded`

**参数**：
- `text`: 文本内容
- `source`: 来源标识

**响应**：
```json
{
  "status": "success",
  "message": "文本已成功添加到知识库 (来源: 民法典)",
  "details": {
    "source": "民法典",
    "chunks_added": 5,
    "status": "success"
  }
}
```

#### 获取知识库统计

```http
GET /knowledge/stats
```

**响应**：
```json
{
  "status": "success",
  "total_chunks": 45,
  "unique_sources": 3,
  "documents": [
    {
      "source": "劳动法.pdf",
      "chunks_in_db": 15,
      "total_chunks": 15
    },
    {
      "source": "劳动合同法.pdf",
      "chunks_in_db": 20,
      "total_chunks": 20
    }
  ]
}
```

#### 列出知识库文档

```http
GET /knowledge/documents
```

**响应**：
```json
{
  "status": "success",
  "documents": [
    {
      "source": "劳动法.pdf",
      "chunks_in_db": 15,
      "total_chunks": 15
    }
  ]
}
```

#### 删除知识库文档

```http
DELETE /knowledge/document/{source_name}
```

**响应**：
```json
{
  "status": "success",
  "message": "文档 '劳动法.pdf' 已删除",
  "deleted_chunks": 15
}
```

#### 知识库搜索（调试）

```http
POST /knowledge/search
```

**Content-Type**: `application/x-www-form-urlencoded`

**参数**：
- `query`: 搜索查询
- `top_k`: 返回结果数量（默认3）

**响应**：
```json
{
  "status": "success",
  "query": "经济补偿计算",
  "results": [
    {
      "content": "第四十七条 经济补偿按劳动者在本单位工作的年限...",
      "source": "劳动合同法.pdf",
      "score": 0.92
    }
  ]
}
```

#### 初始化知识库

```http
POST /knowledge/initialize
```

**说明**：加载 `data/legal_docs/` 目录下的所有文档

**响应**：
```json
{
  "status": "success",
  "message": "知识库初始化完成，处理了 5 个文件",
  "results": [
    {
      "file": "劳动法.pdf",
      "status": "success",
      "chunks": 15
    }
  ]
}
```

---

### 文档生成接口

#### 获取文书模板列表

```http
GET /document/templates
```

**响应**：
```json
{
  "status": "success",
  "templates": [
    {
      "name": "民事起诉状",
      "category": "民事诉讼",
      "description": "用于民事纠纷向法院提起诉讼",
      "required_fields": ["原告信息", "被告信息", "诉讼请求", "事实与理由", "证据清单"]
    },
    {
      "name": "劳动仲裁申请书",
      "category": "劳动争议",
      "description": "用于劳动争议向劳动仲裁委员会申请仲裁",
      "required_fields": ["申请人信息", "被申请人信息", "仲裁请求", "事实与理由"]
    }
  ]
}
```

#### 生成法律文书

```http
POST /document/generate
```

**认证**：需要

**请求体**：
```json
{
  "doc_type": "劳动仲裁申请书",
  "case_description": "本人于2023年1月入职某公司，公司未签订劳动合同，也未缴纳社保。现申请劳动仲裁...",
  "additional_info": {
    "company_name": "某某科技有限公司"
  }
}
```

**响应**：
```json
{
  "success": true,
  "doc_type": "劳动仲裁申请书",
  "title": "张三诉某某科技有限公司劳动仲裁申请书",
  "content": "劳动仲裁申请书\n\n申请人：张三...",
  "case_info": {
    "applicant_name": "张三",
    "respondent_name": "某某科技有限公司",
    "claims": ["支付未签劳动合同双倍工资差额", "补缴社会保险"]
  },
  "summary": "本案系劳动争议，申请人主张未签劳动合同双倍工资差额...",
  "generated_at": "2024-01-15T10:30:00"
}
```

#### 预览文书

```http
POST /document/preview
```

**请求体**：
```json
{
  "doc_type": "劳动仲裁申请书",
  "case_info": {
    "applicant_name": "张三",
    "respondent_name": "某某科技有限公司"
  }
}
```

**响应**：
```json
{
  "status": "success",
  "doc_type": "劳动仲裁申请书",
  "content": "劳动仲裁申请书\n\n申请人：张三..."
}
```

#### 获取用户生成的文书列表

```http
GET /user/documents/generated
```

**认证**：需要

**响应**：
```json
{
  "status": "success",
  "documents": [
    {
      "id": 1,
      "doc_type": "劳动仲裁申请书",
      "title": "张三诉某某公司劳动仲裁申请书",
      "created_at": "2024-01-15T10:30:00"
    }
  ]
}
```

#### 获取文书详情

```http
GET /user/documents/generated/{doc_id}
```

**认证**：需要

**响应**：
```json
{
  "status": "success",
  "document": {
    "id": 1,
    "doc_type": "劳动仲裁申请书",
    "title": "张三诉某某公司劳动仲裁申请书",
    "content": "完整文书内容...",
    "case_info": {...},
    "created_at": "2024-01-15T10:30:00"
  }
}
```

---

### 合同审查接口

#### 解析文档

```http
POST /document/parse
```

**Content-Type**: `multipart/form-data`

**参数**：
- `file`: 文件
- `extract_structure`: 是否提取结构（默认true）

**响应**：
```json
{
  "success": true,
  "text": "合同完整文本内容...",
  "source": "contract.pdf",
  "page_count": 5,
  "is_scanned": false,
  "metadata": {
    "format": "pdf",
    "title": "劳动合同"
  },
  "sections": [...],
  "tables": [...],
  "message": "文档解析成功"
}
```

#### 分析合同

```http
POST /contract/analyze
```

**Content-Type**: `multipart/form-data`

**参数**：
- `file`: 合同文件（支持 .txt, .md, .pdf, .docx, .doc）

**响应**：
```json
{
  "success": true,
  "contract_type": "劳动合同",
  "risk_score": 65,
  "risk_level": "高风险",
  "risks": [
    {
      "level": "高",
      "type": "违法条款",
      "description": "试用期约定超过法定上限",
      "clause": "试用期为6个月",
      "suggestion": "建议修改为3个月以内",
      "legal_basis": "《劳动合同法》第19条"
    }
  ],
  "missing_clauses": [
    {
      "importance": "关键",
      "name": "社会保险条款",
      "description": "未明确约定社保缴纳",
      "suggestion": "应明确约定缴纳社保的种类和基数"
    }
  ],
  "suggestions": [
    "建议增加社保缴纳条款",
    "试用期约定需符合法律规定"
  ],
  "summary": "该合同存在较多风险点，需要修改...",
  "key_info": {
    "contract_type": "劳动合同",
    "party_a": "某某公司",
    "party_b": "张三",
    "amount": "10000元/月"
  }
}
```

#### 分析合同文本

```http
POST /contract/analyze-text
```

**Content-Type**: `application/x-www-form-urlencoded`

**参数**：
- `text`: 合同文本内容
- `contract_type`: 合同类型（可选）

**响应**：同上

#### 获取风险等级说明

```http
GET /contract/risk-levels
```

**响应**：
```json
{
  "risk_levels": {
    "low": {
      "name": "低风险",
      "description": "合同较为规范，风险可控",
      "color": "#38a169",
      "score_range": "0-24"
    },
    "medium": {...},
    "high": {...},
    "critical": {...}
  },
  "clause_importance": {
    "critical": "关键条款，缺失可能导致合同无效或严重不利",
    "high": "重要条款，缺失可能产生较大风险",
    "medium": "建议条款，缺失可能影响合同完整性"
  }
}
```

#### 获取合同模板推荐

```http
POST /contract/template-recommendation
```

**Content-Type**: `application/x-www-form-urlencoded`

**参数**：
- `contract_type`: 合同类型（如：劳动合同、买卖合同）

**响应**：
```json
{
  "contract_type": "劳动合同",
  "checklist": [
    "确认用人单位信息准确",
    "核实工作内容和工作地点",
    "确认劳动报酬和支付方式"
  ],
  "tips": "签订劳动合同时，应特别注意试用期、社保缴纳等条款...",
  "risk_level": "中"
}
```

---

### 案例库接口

#### 获取案例分类

```http
GET /cases/categories
```

**响应**：
```json
{
  "status": "success",
  "categories": [
    "劳动纠纷",
    "婚姻家庭",
    "合同纠纷",
    "交通事故",
    "房产纠纷",
    "知识产权",
    "刑事辩护"
  ]
}
```

#### 获取案例列表

```http
GET /cases?category=劳动纠纷&limit=20&offset=0
```

**查询参数**：
- `category`: 案件类型筛选
- `limit`: 返回数量（默认20）
- `offset`: 分页偏移（默认0）

**响应**：
```json
{
  "status": "success",
  "total": 100,
  "cases": [
    {
      "id": "labor-001",
      "title": "未签劳动合同双倍工资案",
      "category": "劳动纠纷",
      "case_source": "最高人民法院公报",
      "case_number": "(2023)京01民终1234号",
      "judgment_date": "2023-06-15",
      "court": "北京市第一中级人民法院",
      "case_summary": "案例简介...",
      "judgment_points": [...],
      "judgment_result": "判决公司支付...",
      "relevant_laws": [...],
      "reference_value": "参考价值说明...",
      "keywords": [...]
    }
  ]
}
```

#### 获取案例详情

```http
GET /cases/{case_id}
```

**响应**：
```json
{
  "status": "success",
  "case": {...},
  "related_cases": [
    {
      "id": "labor-002",
      "title": "相关案例标题",
      "category": "劳动纠纷"
    }
  ]
}
```

#### 搜索案例

```http
POST /cases/search
```

**请求体**：
```json
{
  "query": "经济补偿金计算",
  "category": "劳动纠纷",
  "limit": 10
}
```

**响应**：
```json
{
  "status": "success",
  "query": "经济补偿金计算",
  "category": "劳动纠纷",
  "count": 5,
  "cases": [...]
}
```

#### 推荐相关案例

```http
POST /cases/recommend
```

**Content-Type**: `application/x-www-form-urlencoded`

**参数**：
- `question`: 用户问题
- `limit`: 推荐数量（默认5）

**响应**：
```json
{
  "status": "success",
  "question": "试用期被辞退有补偿吗？",
  "category": "劳动纠纷",
  "cases": [...]
}
```

---

### 搜索接口

#### 获取搜索源信息

```http
GET /search/sources
```

**响应**：
```json
{
  "sources": [
    {
      "name": "法律法规",
      "description": "国家法律法规数据库",
      "priority": 1
    }
  ]
}
```

#### 网络搜索

```http
POST /search/web
```

**请求体**：
```json
{
  "query": "劳动合同法",
  "source_type": "法律法规",
  "limit": 5
}
```

**响应**：
```json
{
  "status": "success",
  "query": "劳动合同法",
  "count": 5,
  "results": [
    {
      "title": "中华人民共和国劳动合同法",
      "url": "http://www.npc.gov.cn/...",
      "snippet": "为了完善劳动合同制度...",
      "source": "国家法律法规数据库"
    }
  ]
}
```

#### 法律问题搜索

```http
POST /search/legal
```

**Content-Type**: `application/x-www-form-urlencoded`

**参数**：
- `question`: 法律问题

**响应**：
```json
{
  "status": "success",
  "question": "试用期被辞退有补偿吗？",
  "search_results": [...],
  "legal_sources": [
    {
      "name": "劳动合同法",
      "type": "法律",
      "relevance": "高"
    }
  ],
  "suggestions": ["查看劳动合同法第21条", "咨询当地劳动仲裁部门"]
}
```

#### 带搜索的问答

```http
POST /chat/with-search
```

**认证**：可选

**请求体**：
```json
{
  "question": "试用期被辞退有补偿吗？",
  "use_rag": false,
  "conversation_id": null
}
```

**响应**：
```json
{
  "answer": "根据搜索结果...",
  "search_results": [...],
  "legal_sources": [...],
  "conversation_id": "550e8400...",
  "disclaimer": "本回答基于网络搜索信息生成..."
}
```

---

### 智能推荐接口

#### 分析问题生成推荐

```http
POST /recommendations/analyze
```

**Content-Type**: `application/x-www-form-urlencoded`

**参数**：
- `question`: 用户问题

**响应**：
```json
{
  "category": "劳动纠纷",
  "confidence": 0.85,
  "related_questions": [
    "试用期最长可以约定多久？",
    "试用期工资标准是多少？"
  ],
  "suggested_contracts": ["劳动合同"],
  "legal_resources": [
    {
      "name": "劳动合同法",
      "type": "法律",
      "url": "..."
    }
  ]
}
```

#### 获取问题分类

```http
GET /recommendations/categories
```

**响应**：
```json
{
  "categories": {
    "劳动纠纷": {
      "keywords": ["劳动合同", "工资", "加班"],
      "related_questions_count": 10,
      "contract_types": ["劳动合同"]
    }
  },
  "general_questions": ["如何起诉？", "请律师需要多少钱？"]
}
```

---

## 📊 速率限制

| 接口类型 | 限制 |
|---------|-----|
| 普通接口 | 100次/分钟 |
| 流式接口 | 20次/分钟 |
| 搜索接口 | 30次/分钟 |

超出限制将返回 `429 Too Many Requests`。

---

## 🔄 版本兼容性

当前API版本：**v0.4.0**

API遵循语义化版本控制：
- 主版本号：不兼容的API更改
- 次版本号：向下兼容的功能添加
- 修订号：向下兼容的问题修复

---

如有API相关问题，请提交 [GitHub Issue](../../issues)。
