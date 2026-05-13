# -*- coding: utf-8 -*-
"""
法律AI助手 - 后端服务
功能：基础问答 + RAG 知识库 + 多轮对话 + 用户认证 + 数据持久化
"""

import os
os.environ['PYTHONIOENCODING'] = 'utf-8'
import sys
import uuid
import time
import asyncio
import logging
from typing import Optional, List, Dict
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from openai import OpenAI
import json


# 自定义JSON响应类，支持中文
class CustomJSONResponse(JSONResponse):
    """支持中文的JSON响应"""
    def render(self, content) -> bytes:
        return json.dumps(
            content,
            ensure_ascii=False,
            allow_nan=False,
            indent=None,
            separators=(",", ":"),
        ).encode("utf-8")

def custom_json_response(content: dict) -> CustomJSONResponse:
    """返回支持中文的JSON响应"""
    return CustomJSONResponse(content=content)

# 设置默认编码（兼容Windows）
try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    # Python 3.6及以下兼容
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 加载环境变量
load_dotenv()

# ============ 数据库和认证导入 ============
from database import (
    init_database, init_database_async, db_manager, 
    User, Conversation, GeneratedDocument
)
from auth import (
    auth_service, get_current_user, get_current_user_required,
    get_current_active_user, UserLogin, UserRegister, TokenResponse,
    create_access_token
)

# ============ 生命周期管理 ============

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化数据库
    await init_database_async()
    
    # 启动时自动加载默认法规文档到知识库（如果知识库为空）
    try:
        from logger import get_logger
        _logger = get_logger("startup")
        init_path = os.path.join(os.path.dirname(__file__), "..", "data", "legal_docs")
        if os.path.exists(init_path) and len(rag_manager.chunks) == 0:
            _logger.info("知识库为空，正在自动加载默认法规文档...")
            loop = asyncio.get_event_loop()
            for filename in sorted(os.listdir(init_path)):
                ext = os.path.splitext(filename)[1].lower()
                if ext in ['.txt', '.md', '.pdf', '.docx', '.doc']:
                    file_path = os.path.join(init_path, filename)
                    try:
                        await loop.run_in_executor(None, rag_manager.add_document, file_path)
                        _logger.info(f"已加载法规文档: {filename}")
                    except Exception as e:
                        _logger.error(f"加载法规文档失败 {filename}: {e}")
            _logger.info(f"知识库自动加载完成，当前共有 {len(rag_manager.chunks)} 个文档块")
        else:
            _logger.info(f"知识库已有 {len(rag_manager.chunks)} 个文档块，跳过自动加载")
    except Exception as e:
        logging.getLogger("startup").error(f"自动加载知识库失败: {e}")
    
    yield
    # 关闭时可执行清理

app = FastAPI(
    title="法律AI助手",
    description="提供基础法律咨询问答服务和 RAG 知识库功能，支持多轮对话、用户认证",
    version="0.5.0",
    lifespan=lifespan,
    default_response_class=JSONResponse
)

# 知识库初始化状态（后台任务）
kb_init_status = {
    "running": False,
    "total": 0,
    "current": 0,
    "current_file": "",
    "message": "",
    "done": False,
    "error": None
}

async def _do_initialize_kb():
    """后台执行知识库初始化"""
    global kb_init_status
    kb_init_status["running"] = True
    kb_init_status["done"] = False
    kb_init_status["error"] = None
    kb_init_status["message"] = "正在清空旧数据..."
    
    try:
        # 清空现有知识库
        rag_manager.clear_all()
        
        init_path = os.path.join(os.path.dirname(__file__), "..", "data", "legal_docs")
        if not os.path.exists(init_path):
            kb_init_status["error"] = f"文档目录不存在: {init_path}"
            return
        
        files = [f for f in os.listdir(init_path) 
                 if os.path.splitext(f)[1].lower() in ['.txt', '.md', '.pdf', '.docx', '.doc']]
        kb_init_status["total"] = len(files)
        kb_init_status["current"] = 0
        
        loop = asyncio.get_event_loop()
        for filename in files:
            kb_init_status["current"] += 1
            kb_init_status["current_file"] = filename
            kb_init_status["message"] = f"正在处理 ({kb_init_status['current']}/{kb_init_status['total']}): {filename}"
            file_path = os.path.join(init_path, filename)
            try:
                await loop.run_in_executor(None, rag_manager.add_document, file_path)
            except Exception as e:
                kb_init_status["message"] = f"处理 {filename} 失败: {e}"
        
        kb_init_status["message"] = f"知识库初始化完成，共处理 {len(files)} 个文件"
        kb_init_status["done"] = True
    except Exception as e:
        kb_init_status["error"] = str(e)
        kb_init_status["message"] = f"初始化失败: {e}"
    finally:
        kb_init_status["running"] = False

# 跨域配置，允许前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ 导入模块 ============

from config import get_documents_path
from rag import rag_manager, generate_rag_answer, generate_rag_answer_with_history, RetrievedChunk, RAGResponse
from document_parser import (
    document_parser, contract_analyzer, smart_recommender,
    DocumentParser, ContractAnalyzer, SmartRecommender,
    parse_document, analyze_contract, get_recommendations
)
from document_generator import (
    DocumentGenerator, DOCUMENT_TEMPLATES,
    generate_document, get_document_templates
)
from case_library import case_library, LegalCase
from web_search import WebSearchService, search_web, search_for_legal_question
from knowledge_graph import (
    graph_builder, get_knowledge_graph, get_graph_statistics, search_graph
)
from anthropic_client import get_anthropic_client, AnthropicClient

# 文档路径配置
DOCUMENTS_PATH = get_documents_path()

# ============ 对话历史管理 ============

class Conversation:
    """对话会话"""
    def __init__(self, conversation_id: str = None):
        self.id = conversation_id or str(uuid.uuid4())
        self.messages: List[Dict] = []  # {role: str, content: str, timestamp: float}
        self.created_at = time.time()
        self.updated_at = time.time()
        self.title: str = "新对话"
    
    def add_message(self, role: str, content: str):
        """添加消息到对话历史"""
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": time.time()
        })
        self.updated_at = time.time()
        # 更新标题（使用第一条用户消息）
        if role == "user" and len(self.messages) <= 2 and self.title == "新对话":
            self.title = content[:20] + "..." if len(content) > 20 else content
    
    def get_history(self, max_turns: int = 10) -> List[Dict]:
        """获取最近 N 轮对话历史（每轮包含 user + assistant）"""
        # 过滤出有效的对话消息
        valid_messages = [m for m in self.messages if m["role"] in ["user", "assistant"]]
        # 计算轮数（每轮2条消息）
        max_messages = max_turns * 2
        history = valid_messages[-max_messages:]
        return [{"role": m["role"], "content": m["content"]} for m in history]
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "message_count": len(self.messages),
            "created_at": datetime.fromtimestamp(self.created_at).isoformat(),
            "updated_at": datetime.fromtimestamp(self.updated_at).isoformat()
        }


class ConversationManager:
    """对话管理器 - 内存存储，带自动清理"""
    
    def __init__(self, max_conversations: int = 100, expire_hours: int = 24):
        self.conversations: Dict[str, Conversation] = {}
        self.max_conversations = max_conversations
        self.expire_seconds = expire_hours * 3600
    
    def create_conversation(self) -> Conversation:
        """创建新对话"""
        # 清理过期对话
        self._cleanup_expired()
        
        # 如果超过最大数量，删除最早的
        if len(self.conversations) >= self.max_conversations:
            oldest = min(self.conversations.values(), key=lambda x: x.updated_at)
            del self.conversations[oldest.id]
        
        conv = Conversation()
        self.conversations[conv.id] = conv
        return conv
    
    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """获取对话"""
        return self.conversations.get(conversation_id)
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """删除对话"""
        if conversation_id in self.conversations:
            del self.conversations[conversation_id]
            return True
        return False
    
    def list_conversations(self) -> List[Dict]:
        """列出所有对话（按更新时间倒序）"""
        sorted_convs = sorted(
            self.conversations.values(),
            key=lambda x: x.updated_at,
            reverse=True
        )
        return [conv.to_dict() for conv in sorted_convs]
    
    def _cleanup_expired(self):
        """清理过期对话"""
        now = time.time()
        expired = [
            cid for cid, conv in self.conversations.items()
            if now - conv.updated_at > self.expire_seconds
        ]
        for cid in expired:
            del self.conversations[cid]


# 全局对话管理器（保留内存版本用于匿名用户）
conversation_manager = ConversationManager()

# ============ 数据库对话管理 ============

class DatabaseConversationManager:
    """数据库持久化的对话管理器"""
    
    async def create_conversation(self, user_id: int) -> Conversation:
        """为用户创建新对话"""
        conversation_id = str(uuid.uuid4())
        return await db_manager.create_conversation(user_id, conversation_id)
    
    async def get_conversation(self, conversation_id: str, user_id: int = None) -> Optional[Conversation]:
        """获取对话"""
        return await db_manager.get_conversation(conversation_id, user_id)
    
    async def delete_conversation(self, conversation_id: str, user_id: int) -> bool:
        """删除对话"""
        return await db_manager.delete_conversation(conversation_id, user_id)
    
    async def list_conversations(self, user_id: int, limit: int = 100) -> List[Dict]:
        """列出用户的所有对话"""
        conversations = await db_manager.get_user_conversations(user_id, limit)
        return [conv.to_dict() for conv in conversations]
    
    async def add_message(self, conversation_id: str, role: str, content: str):
        """添加消息到对话"""
        await db_manager.add_message_to_conversation(conversation_id, role, content)
    
    async def get_messages(self, conversation_id: str, user_id: int = None) -> List[Dict]:
        """获取对话消息历史"""
        conv = await self.get_conversation(conversation_id, user_id)
        if conv:
            return conv.get_messages()
        return []

# 数据库对话管理器实例
db_conversation_manager = DatabaseConversationManager()

# ============ 数据模型 ============

class ChatRequest(BaseModel):
    """用户提问请求"""
    question: str = Field(..., min_length=2, description="用户的问题")
    use_rag: bool = Field(default=False, description="是否使用 RAG 知识库")
    conversation_id: Optional[str] = Field(default=None, description="用于多轮对话，不传则创建新对话")
    
class ChatResponse(BaseModel):
    """AI回答响应"""
    answer: str
    disclaimer: str = "本回答由AI生成，仅供参考，不构成正式法律意见。如有需要请咨询专业律师。"
    sources: Optional[List[dict]] = None
    rag_used: bool = False
    conversation_id: str = ""  # 返回对话ID


class ConversationCreateResponse(BaseModel):
    """创建对话响应"""
    conversation_id: str
    created_at: str


class ConversationListResponse(BaseModel):
    """对话列表响应"""
    conversations: List[Dict]


class ConversationHistoryResponse(BaseModel):
    """对话历史响应"""
    conversation_id: str
    title: str
    messages: List[Dict]


class ChatStreamRequest(BaseModel):
    """流式请求"""
    question: str = Field(..., min_length=2, description="用户的问题")
    use_rag: bool = Field(default=False, description="是否使用 RAG 知识库")
    conversation_id: Optional[str] = Field(default=None, description="用于多轮对话")

class DocumentInfo(BaseModel):
    """文档信息"""
    source: str
    chunks_in_db: int
    total_chunks: int

class KnowledgeBaseStats(BaseModel):
    """知识库统计"""
    total_chunks: int
    unique_sources: int
    documents: List[DocumentInfo]


class DocumentParseResponse(BaseModel):
    """文档解析响应"""
    success: bool
    text: str
    source: str
    page_count: int
    is_scanned: bool
    metadata: Dict
    sections: Optional[List[Dict]] = None
    tables: Optional[List[List[List[str]]]] = None
    message: str = ""


class ContractAnalysisResponse(BaseModel):
    """合同分析响应"""
    success: bool
    contract_type: str
    risk_score: int
    risk_level: str
    risks: List[Dict]
    missing_clauses: List[Dict]
    suggestions: List[str]
    summary: str
    key_info: Dict


class SmartRecommendationResponse(BaseModel):
    """智能推荐响应"""
    category: Optional[str]
    confidence: float
    related_questions: List[str]
    suggested_contracts: List[str]
    legal_resources: List[Dict]


class ContractTemplateRecommendation(BaseModel):
    """合同模板推荐"""
    checklist: List[str]
    tips: str
    risk_level: str


# ============ 文书生成数据模型 ============

class DocumentTemplateInfo(BaseModel):
    """文书模板信息"""
    name: str
    category: str
    description: str
    required_fields: List[str]


class DocumentGenerateRequest(BaseModel):
    """生成文书请求"""
    doc_type: str = Field(..., description="文书类型")
    case_description: str = Field(..., min_length=10, description="案情描述")
    additional_info: Optional[Dict] = Field(default=None, description="额外信息")


class DocumentGenerateResponse(BaseModel):
    """生成文书响应"""
    success: bool
    doc_type: str
    title: str
    content: str
    case_info: Dict
    summary: str
    generated_at: str


class DocumentPreviewRequest(BaseModel):
    """预览文书请求"""
    doc_type: str
    case_info: Dict


class UserGeneratedDocumentList(BaseModel):
    """用户生成文书列表"""
    documents: List[Dict]


# ============ 案例库数据模型 ============

class CaseSearchRequest(BaseModel):
    """案例搜索请求"""
    query: str = Field(default="", description="搜索关键词")
    category: Optional[str] = Field(default=None, description="案件类型")
    limit: int = Field(default=10, ge=1, le=50)


class CaseDetailResponse(BaseModel):
    """案例详情响应"""
    id: str
    title: str
    category: str
    case_source: str
    case_number: Optional[str]
    judgment_date: Optional[str]
    court: Optional[str]
    case_summary: str
    judgment_points: List[str]
    judgment_result: str
    relevant_laws: List[str]
    reference_value: str
    keywords: List[str]


class CaseCreateRequest(BaseModel):
    """创建案例请求"""
    title: str = Field(..., min_length=2, description="案例标题")
    category: str = Field(..., min_length=2, description="案件类型")
    case_source: str = Field(default="用户添加", description="案例来源")
    case_number: Optional[str] = Field(default=None, description="案号")
    judgment_date: Optional[str] = Field(default=None, description="判决日期")
    court: Optional[str] = Field(default=None, description="审理法院")
    case_summary: str = Field(..., min_length=10, description="案情简介")
    judgment_points: List[str] = Field(default_factory=list, description="裁判要点")
    judgment_result: str = Field(default="", description="判决结果")
    relevant_laws: List[str] = Field(default_factory=list, description="相关法条")
    reference_value: str = Field(default="", description="参考价值")
    keywords: List[str] = Field(default_factory=list, description="关键词")


# ============ 联网搜索数据模型 ============

class WebSearchRequest(BaseModel):
    """网络搜索请求"""
    query: str = Field(..., min_length=2, description="搜索关键词")
    source_type: Optional[str] = Field(default=None, description="搜索源类型")
    limit: int = Field(default=5, ge=1, le=20)


class WebSearchResult(BaseModel):
    """网络搜索结果"""
    title: str
    url: str
    snippet: str
    source: str


class LegalSearchResponse(BaseModel):
    """法律问题搜索响应"""
    question: str
    search_results: List[WebSearchResult]
    legal_sources: List[Dict]
    suggestions: List[str]


# ============ 系统提示词 ============

LEGAL_SYSTEM_PROMPT = """你是一位专业的中国法律顾问，擅长解答民法、劳动法、合同法等常见法律问题。

回答时请遵循以下原则：
1. 基于中国现行法律法规作答
2. 语言通俗易懂，避免过多法学术语
3. 结构清晰，分点说明
4. 对于复杂问题，建议用户咨询专业律师
5. 不确定的问题，诚实告知不要编造

如果用户问题涉及：
- 刑事案件
- 重大财产纠纷
- 人身伤害赔偿
请在回答末尾建议用户寻求专业律师帮助。
"""

# ============ 大模型调用 ============

def get_moonshot_client():
    """获取 Moonshot 客户端"""
    api_key = os.getenv("MOONSHOT_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="未配置 MOONSHOT_API_KEY")
    
    # 检查是否使用 Anthropic 格式 (Kimi Coding Plan)
    if os.getenv("USE_ANTHROPIC_FORMAT", "true").lower() == "true":
        return get_anthropic_client()
    
    return OpenAI(
        api_key=api_key,
        base_url="https://api.moonshot.cn/v1"
    )


def is_anthropic_client(client):
    """检查客户端是否为 Anthropic 格式"""
    return isinstance(client, AnthropicClient)

def call_moonshot(question: str, history: list = None) -> str:
    """调用 Moonshot API 进行基础问答"""
    client = get_moonshot_client()
    
    messages = [{"role": "system", "content": LEGAL_SYSTEM_PROMPT}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": question})
    
    try:
        # 检查是否为 Anthropic 格式客户端
        if is_anthropic_client(client):
            response = client.chat_completion(
                messages=messages,
                temperature=0.3,
                max_tokens=2000
            )
            # Anthropic 格式响应处理
            if 'content' in response and len(response['content']) > 0:
                return response['content'][0]['text']
            return response.get('content', '无响应')
        else:
            # OpenAI 格式
            response = client.chat.completions.create(
                model="moonshot-v1-8k",
                messages=messages,
                temperature=0.3,
                max_tokens=2000
            )
            return response.choices[0].message.content
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"API调用失败: {str(e)}")

def call_moonshot_with_history(question: str, conversation: Conversation, use_rag_context: bool = False, chunks: List[RetrievedChunk] = None) -> str:
    """调用 Moonshot API，支持对话历史和RAG上下文"""
    client = get_moonshot_client()
    
    # 构建消息
    messages = [{"role": "system", "content": LEGAL_SYSTEM_PROMPT}]
    
    # 添加历史对话（最近5轮）
    history = conversation.get_history(max_turns=5)
    messages.extend(history)
    
    # 添加当前问题
    messages.append({"role": "user", "content": question})
    
    try:
        # 检查是否为 Anthropic 格式客户端
        if is_anthropic_client(client):
            response = client.chat_completion(
                messages=messages,
                temperature=0.3,
                max_tokens=2000
            )
            if 'content' in response and len(response['content']) > 0:
                return response['content'][0]['text']
            return response.get('content', '无响应')
        
        response = client.chat.completions.create(
            model="moonshot-v1-8k",
            messages=messages,
            temperature=0.3,
            max_tokens=2000
        )
        return response.choices[0].message.content
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"API调用失败: {str(e)}")


async def stream_moonshot(question: str, conversation: Conversation, use_rag: bool = False):
    """流式调用 Moonshot API"""
    client = get_moonshot_client()
    
    # 构建消息
    messages = [{"role": "system", "content": LEGAL_SYSTEM_PROMPT}]
    history = conversation.get_history(max_turns=5)
    messages.extend(history)
    messages.append({"role": "user", "content": question})
    
    try:
        stream = client.chat.completions.create(
            model="moonshot-v1-8k",
            messages=messages,
            temperature=0.3,
            max_tokens=2000,
            stream=True
        )
        
        full_answer = ""
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                full_answer += content
                yield f"data: {json.dumps({'type': 'content', 'content': content}, ensure_ascii=False)}\n\n"
        
        # 发送完成消息
        yield f"data: {json.dumps({'type': 'done', 'conversation_id': conversation.id, 'full_content': full_answer}, ensure_ascii=False)}\n\n"
        
    except Exception as e:
        yield f"data: {json.dumps({'type': 'error', 'error': str(e)}, ensure_ascii=False)}\n\n"


async def stream_rag_moonshot(question: str, conversation: Conversation, chunks: List[RetrievedChunk]):
    """流式调用 RAG Moonshot API"""
    from rag import LEGAL_RAG_PROMPT_WITH_HISTORY
    
    client = get_moonshot_client()
    
    # 构建上下文
    context_parts = []
    sources = []
    
    for i, chunk in enumerate(chunks):
        relevance = "高" if chunk.score > 0.8 else "中" if chunk.score > 0.5 else "低"
        context_parts.append(f"[参考 {i+1}] {chunk.content}\n来源: {chunk.source} (相关度: {relevance})")
        sources.append({
            "content": chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content,
            "source": chunk.source,
            "relevance_score": chunk.score
        })
    
    context = "\n\n".join(context_parts)
    
    # 构建对话历史
    history_parts = []
    for msg in conversation.messages:
        if msg["role"] == "user":
            history_parts.append(f"用户: {msg['content']}")
        elif msg["role"] == "assistant":
            history_parts.append(f"AI助手: {msg['content'][:100]}..." if len(msg['content']) > 100 else f"AI助手: {msg['content']}")
    
    history = "\n".join(history_parts[-10:])
    
    prompt = LEGAL_RAG_PROMPT_WITH_HISTORY.format(
        context=context, 
        history=history,
        question=question
    )
    
    try:
        stream = client.chat.completions.create(
            model="moonshot-v1-8k",
            messages=[
                {"role": "system", "content": "你是一位严谨的中国法律顾问，擅长基于参考资料回答法律问题。你必须准确引用法律条文，绝不编造信息。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=2500,
            stream=True
        )
        
        full_answer = ""
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                full_answer += content
                yield f"data: {json.dumps({'type': 'content', 'content': content}, ensure_ascii=False)}\n\n"
        
        # 发送完成消息，包含来源
        yield f"data: {json.dumps({'type': 'done', 'conversation_id': conversation.id, 'full_content': full_answer, 'sources': sources, 'rag_used': True}, ensure_ascii=False)}\n\n"
        
    except Exception as e:
        yield f"data: {json.dumps({'type': 'error', 'error': str(e)}, ensure_ascii=False)}\n\n"

# ============ API 路由 ============

@app.get("/")
def root(request: Request):
    """服务状态检查或前端页面"""
    accept = request.headers.get("accept", "")
    if "application/json" in accept:
        return {
            "service": "法律AI助手",
            "version": "0.5.0",
            "status": "running",
            "features": [
                "basic_chat",
                "rag_knowledge_base",
                "conversation_history",
                "user_authentication",
                "data_persistence"
            ]
        }
    frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")
    if os.path.exists(frontend_path):
        with open(frontend_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return {
        "service": "法律AI助手",
        "version": "0.5.0",
        "status": "running",
        "features": [
            "basic_chat",
            "rag_knowledge_base",
            "conversation_history",
            "user_authentication",
            "data_persistence"
        ]
    }

@app.get("/health")
def health_check():
    """健康检查"""
    return {"status": "healthy"}

# ============ 对话管理接口 ============

@app.post("/conversations", response_model=ConversationCreateResponse)
async def create_conversation():
    """创建新的对话会话"""
    conv = conversation_manager.create_conversation()
    return {
        "conversation_id": conv.id,
        "created_at": datetime.fromtimestamp(conv.created_at).isoformat()
    }

@app.get("/conversations", response_model=ConversationListResponse)
async def list_conversations():
    """获取所有对话列表"""
    return {"conversations": conversation_manager.list_conversations()}

@app.get("/conversations/{conversation_id}", response_model=ConversationHistoryResponse)
async def get_conversation(conversation_id: str):
    """获取指定对话的详细信息"""
    conv = conversation_manager.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在或已过期")
    
    return {
        "conversation_id": conv.id,
        "title": conv.title,
        "messages": conv.messages
    }

@app.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """删除指定对话"""
    success = conversation_manager.delete_conversation(conversation_id)
    if not success:
        raise HTTPException(status_code=404, detail="对话不存在或已过期")
    return {"status": "success", "message": "对话已删除"}

@app.delete("/conversations")
async def clear_all_conversations():
    """清空所有对话"""
    count = len(conversation_manager.conversations)
    conversation_manager.conversations.clear()
    return {"status": "success", "message": f"已清空 {count} 个对话"}


# ============ 基础问答接口 ============

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    法律咨询问答接口（支持多轮对话）
    
    - use_rag=false: 使用基础大模型回答
    - use_rag=true: 使用 RAG 知识库回答，会引用相关法规
    - conversation_id: 可选，传入已有对话ID继续对话，不传则创建新对话
    """
    if not request.question or len(request.question.strip()) < 2:
        raise HTTPException(status_code=400, detail="问题不能为空")
    
    # 获取或创建对话
    if request.conversation_id:
        conversation = conversation_manager.get_conversation(request.conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="对话不存在或已过期")
    else:
        conversation = conversation_manager.create_conversation()
    
    # 添加用户消息到历史
    conversation.add_message("user", request.question)
    
    client = get_moonshot_client()
    
    if request.use_rag:
        # 使用 RAG
        try:
            # 1. 检索相关文档
            chunks = rag_manager.search(request.question, top_k=3)
            
            if not chunks or chunks[0].score < 0.5:
                # 检索结果相关性太低，退回到基础模式（但保留历史）
                answer = call_moonshot_with_history(request.question, conversation)
                conversation.add_message("assistant", answer)
                return ChatResponse(
                    answer=answer,
                    sources=None,
                    rag_used=False,
                    conversation_id=conversation.id
                )
            
            # 2. 生成带引用的回答（支持历史）
            rag_result = generate_rag_answer_with_history(
                request.question, chunks, client, conversation
            )
            
            # 添加AI回复到历史
            conversation.add_message("assistant", rag_result.answer)
            
            return ChatResponse(
                answer=rag_result.answer,
                sources=rag_result.sources,
                rag_used=True,
                conversation_id=conversation.id
            )
        except Exception as e:
            # RAG 失败时回退到基础模式
            answer = call_moonshot_with_history(request.question, conversation)
            conversation.add_message("assistant", answer)
            return ChatResponse(
                answer=answer + f"\n\n[注：知识库检索失败({str(e)})，此为通用回答]",
                sources=None,
                rag_used=False,
                conversation_id=conversation.id
            )
    else:
        # 基础模式 - 带历史
        answer = call_moonshot_with_history(request.question, conversation)
        conversation.add_message("assistant", answer)
        return ChatResponse(
            answer=answer,
            sources=None,
            rag_used=False,
            conversation_id=conversation.id
        )


# ============ 流式问答接口 ============

@app.post("/chat/stream")
async def chat_stream(request: ChatStreamRequest):
    """
    流式法律咨询问答接口（SSE）
    
    返回 Server-Sent Events 格式数据：
    - type: content - 内容片段
    - type: done - 完成，包含完整内容和元数据
    - type: error - 错误信息
    """
    if not request.question or len(request.question.strip()) < 2:
        raise HTTPException(status_code=400, detail="问题不能为空")
    
    # 获取或创建对话
    if request.conversation_id:
        conversation = conversation_manager.get_conversation(request.conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="对话不存在或已过期")
    else:
        conversation = conversation_manager.create_conversation()
    
    # 添加用户消息到历史
    conversation.add_message("user", request.question)
    
    async def generate():
        if request.use_rag:
            try:
                # 1. 检索相关文档
                chunks = rag_manager.search(request.question, top_k=3)
                
                if not chunks or chunks[0].score < 0.5:
                    # 检索结果相关性太低，退回到基础模式
                    async for item in stream_moonshot(request.question, conversation, use_rag=False):
                        yield item
                else:
                    # 2. 流式生成带引用的回答
                    full_answer = ""
                    sources = []
                    async for item in stream_rag_moonshot(request.question, conversation, chunks):
                        data = json.loads(item.replace('data: ', '').strip())
                        if data['type'] == 'done':
                            full_answer = data.get('full_content', '')
                            sources = data.get('sources', [])
                        yield item
                    
                    # 添加AI回复到历史
                    conversation.add_message("assistant", full_answer)
                    
            except Exception as e:
                # RAG 失败时回退到基础模式
                async for item in stream_moonshot(request.question, conversation, use_rag=False):
                    yield item
        else:
            # 基础模式
            full_answer = ""
            async for item in stream_moonshot(request.question, conversation, use_rag=False):
                data = json.loads(item.replace('data: ', '').strip())
                if data['type'] == 'done':
                    full_answer = data.get('full_content', '')
                yield item
            
            # 添加AI回复到历史
            conversation.add_message("assistant", full_answer)
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

# ============ RAG 知识库管理接口 ============

@app.post("/knowledge/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    上传文档到知识库
    
    支持格式：.txt, .md, .pdf, .docx, .doc
    """
    # 检查文件扩展名
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ['.txt', '.md', '.pdf', '.docx', '.doc']:
        raise HTTPException(
            status_code=400, 
            detail=f"不支持的文件格式: {ext}。支持的格式: .txt, .md, .pdf, .docx, .doc"
        )
    
    # 保存上传的文件
    os.makedirs(DOCUMENTS_PATH, exist_ok=True)
    file_path = os.path.join(DOCUMENTS_PATH, file.filename)
    
    try:
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
        
        # 添加到知识库
        result = rag_manager.add_document(file_path)
        return {
            "status": "success",
            "message": f"文档 '{file.filename}' 已成功添加到知识库",
            "details": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理文档失败: {str(e)}")

@app.post("/knowledge/add-text")
async def add_text(text: str = Form(...), source: str = Form(...)):
    """
    直接添加文本到知识库
    
    - text: 要添加的文本内容
    - source: 来源标识（如：民法典-合同编）
    """
    try:
        result = rag_manager.add_text(text, source)
        return {
            "status": "success",
            "message": f"文本已成功添加到知识库 (来源: {source})",
            "details": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加文本失败: {str(e)}")

@app.get("/knowledge/documents")
async def list_documents():
    """列出知识库中的所有文档"""
    try:
        documents = rag_manager.list_documents()
        return {
            "status": "success",
            "documents": documents
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文档列表失败: {str(e)}")

@app.get("/knowledge/stats", response_model=KnowledgeBaseStats)
async def get_knowledge_base_stats():
    """获取知识库统计信息"""
    try:
        stats = rag_manager.get_stats()
        return {
            "status": "success",
            **stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")

@app.delete("/knowledge/document/{source_name}")
async def delete_document(source_name: str):
    """删除知识库中的指定文档"""
    try:
        result = rag_manager.delete_document(source_name)
        return {
            "status": "success",
            "message": f"文档 '{source_name}' 已删除",
            "deleted_chunks": result["deleted"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除文档失败: {str(e)}")

@app.post("/knowledge/search")
async def search_knowledge_base(query: str = Form(...), top_k: int = Form(default=3)):
    """
    在知识库中搜索相关内容（调试用）
    
    - query: 搜索查询
    - top_k: 返回结果数量（默认3）
    """
    try:
        chunks = rag_manager.search(query, top_k=top_k)
        return {
            "status": "success",
            "query": query,
            "results": [
                {
                    "content": chunk.content,
                    "source": chunk.source,
                    "score": chunk.score
                }
                for chunk in chunks
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")

@app.post("/knowledge/initialize")
async def initialize_knowledge_base():
    """
    初始化知识库，加载默认法规文档（后台异步执行）
    """
    global kb_init_status
    
    if kb_init_status["running"]:
        return {
            "status": "processing",
            "message": "知识库正在初始化中，请稍候...",
            "progress": {
                "total": kb_init_status["total"],
                "current": kb_init_status["current"],
                "current_file": kb_init_status["current_file"]
            }
        }
    
    # 重置状态并启动后台任务
    kb_init_status = {
        "running": True,
        "total": 0,
        "current": 0,
        "current_file": "",
        "message": "准备开始...",
        "done": False,
        "error": None
    }
    asyncio.create_task(_do_initialize_kb())
    
    return {
        "status": "processing",
        "message": "知识库初始化任务已启动，请在后台等待完成..."
    }


@app.get("/knowledge/init-status")
async def get_init_status():
    """获取知识库初始化进度"""
    return {
        "status": "done" if kb_init_status["done"] else ("error" if kb_init_status["error"] else "processing"),
        "running": kb_init_status["running"],
        "message": kb_init_status["message"],
        "progress": {
            "total": kb_init_status["total"],
            "current": kb_init_status["current"],
            "current_file": kb_init_status["current_file"]
        },
        "error": kb_init_status["error"]
    }


# ============ 文档解析接口 ============

@app.post("/document/parse", response_model=DocumentParseResponse)
async def parse_document_endpoint(file: UploadFile = File(...), extract_structure: bool = True):
    """
    解析上传的文档
    
    支持格式：.txt, .md, .pdf, .docx, .doc, .png, .jpg, .jpeg, .xlsx, .xls, .csv, .html, .json, .xml
    """
    # 保存上传的文件
    os.makedirs(DOCUMENTS_PATH, exist_ok=True)
    file_path = os.path.join(DOCUMENTS_PATH, f"temp_{file.filename}")
    
    try:
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
        
        # 解析文档
        doc = document_parser.parse(file_path, extract_structure=extract_structure)
        
        return DocumentParseResponse(
            success=True,
            text=doc.text,
            source=doc.source,
            page_count=doc.page_count,
            is_scanned=doc.is_scanned,
            metadata=doc.metadata,
            sections=doc.sections if doc.sections else None,
            tables=doc.tables if doc.tables else None,
            message="文档解析成功"
        )
        
    except Exception as e:
        return DocumentParseResponse(
            success=False,
            text="",
            source=file.filename,
            page_count=0,
            is_scanned=False,
            metadata={},
            message=f"解析失败: {str(e)}"
        )
    finally:
        # 清理临时文件
        if os.path.exists(file_path):
            os.remove(file_path)


@app.get("/document/supported-formats")
async def get_supported_formats():
    """获取支持的文档格式列表"""
    return {
        "formats": document_parser.SUPPORTED_EXTS,
        "categories": {
            "文档": [".txt", ".md", ".pdf", ".docx", ".doc"],
            "表格": [".xlsx", ".xls", ".csv"],
            "图片": [".png", ".jpg", ".jpeg", ".bmp", ".tiff"],
            "网页": [".html", ".htm"],
            "数据": [".json", ".xml"]
        }
    }


# ============ 合同审查接口 ============

@app.post("/contract/analyze", response_model=ContractAnalysisResponse)
async def analyze_contract_endpoint(file: UploadFile = File(...)):
    """
    上传合同文件进行风险分析
    
    支持格式：.txt, .md, .pdf, .docx, .doc
    """
    # 检查文件扩展名
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ['.txt', '.md', '.pdf', '.docx', '.doc']:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {ext}。支持的格式: .txt, .md, .pdf, .docx, .doc"
        )
    
    # 保存上传的文件
    os.makedirs(DOCUMENTS_PATH, exist_ok=True)
    file_path = os.path.join(DOCUMENTS_PATH, f"contract_{file.filename}")
    
    try:
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
        
        # 解析文档
        doc = document_parser.parse(file_path, extract_structure=False)
        
        # 分析合同
        analysis = contract_analyzer.analyze(doc.text)
        
        return ContractAnalysisResponse(
            success=True,
            contract_type=analysis['contract_type'],
            risk_score=analysis['risk_score'],
            risk_level=analysis['risk_level'],
            risks=analysis['risks'],
            missing_clauses=analysis['missing_clauses'],
            suggestions=analysis['suggestions'],
            summary=analysis['summary'],
            key_info=analysis['key_info']
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"合同分析失败: {str(e)}")
    finally:
        # 清理临时文件
        if os.path.exists(file_path):
            os.remove(file_path)


@app.post("/contract/analyze-text", response_model=ContractAnalysisResponse)
async def analyze_contract_text(text: str = Form(...), contract_type: str = Form(default=None)):
    """
    直接提交合同文本进行风险分析
    
    - text: 合同文本内容
    - contract_type: 合同类型（可选，系统会自动识别）
    """
    try:
        if not text or len(text.strip()) < 50:
            raise HTTPException(status_code=400, detail="合同文本太短，请提供完整内容")
        
        # 分析合同
        analysis = contract_analyzer.analyze(text, contract_type)
        
        return ContractAnalysisResponse(
            success=True,
            contract_type=analysis['contract_type'],
            risk_score=analysis['risk_score'],
            risk_level=analysis['risk_level'],
            risks=analysis['risks'],
            missing_clauses=analysis['missing_clauses'],
            suggestions=analysis['suggestions'],
            summary=analysis['summary'],
            key_info=analysis['key_info']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"合同分析失败: {str(e)}")


@app.get("/contract/risk-levels")
async def get_risk_level_info():
    """获取风险等级说明"""
    return {
        "risk_levels": {
            "low": {"name": "低风险", "description": "合同较为规范，风险可控", "color": "#38a169", "score_range": "0-24"},
            "medium": {"name": "中风险", "description": "存在一定风险，建议完善", "color": "#d69e2e", "score_range": "25-49"},
            "high": {"name": "高风险", "description": "风险较高，需要修改", "color": "#dd6b20", "score_range": "50-69"},
            "critical": {"name": "严重风险", "description": "存在严重风险，强烈建议重新审查", "color": "#e53e3e", "score_range": "70-100"}
        },
        "clause_importance": {
            "critical": "关键条款，缺失可能导致合同无效或严重不利",
            "high": "重要条款，缺失可能产生较大风险",
            "medium": "建议条款，缺失可能影响合同完整性"
        }
    }


@app.post("/contract/template-recommendation")
async def get_contract_template_recommendation(contract_type: str = Form(...)):
    """
    获取合同模板推荐
    
    - contract_type: 合同类型（如：劳动合同、买卖合同、租赁合同等）
    """
    try:
        recommendation = smart_recommender.get_contract_template_recommendation(contract_type)
        return {
            "contract_type": contract_type,
            **recommendation
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取推荐失败: {str(e)}")


# ============ 智能推荐接口 ============

@app.post("/recommendations/analyze", response_model=SmartRecommendationResponse)
async def analyze_for_recommendations(question: str = Form(...)):
    """
    分析问题并生成智能推荐
    
    - question: 用户问题
    
    返回相关问题推荐、合同类型推荐、法律资源推荐
    """
    try:
        if not question or len(question.strip()) < 2:
            raise HTTPException(status_code=400, detail="问题不能为空")
        
        result = smart_recommender.analyze_question(question)
        
        return SmartRecommendationResponse(
            category=result['category'],
            confidence=result['confidence'],
            related_questions=result['related_questions'],
            suggested_contracts=result['suggested_contracts'],
            legal_resources=result['legal_resources']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成推荐失败: {str(e)}")


@app.get("/recommendations/categories")
async def get_question_categories():
    """获取支持的问题分类"""
    categories = {}
    for cat_name, cat_info in smart_recommender.QUESTION_CATEGORIES.items():
        categories[cat_name] = {
            "keywords": cat_info['keywords'][:5],  # 只返回前5个关键词
            "related_questions_count": len(cat_info['related_questions']),
            "contract_types": cat_info['contract_types']
        }
    
    return {
        "categories": categories,
        "general_questions": smart_recommender.GENERAL_QUESTIONS
    }


@app.post("/chat/with-recommendations")
async def chat_with_recommendations(request: ChatRequest):
    """
    问答接口（带推荐信息）
    
    与普通 /chat 接口相同，但会在返回中附加推荐信息
    """
    # 先调用普通问答
    # 注意：这里简化处理，实际应该调用 chat 函数的逻辑
    # 由于 chat 函数内部已经处理了，这里直接返回推荐
    
    try:
        recommendations = smart_recommender.analyze_question(request.question)
        
        return {
            "recommendations": {
                "category": recommendations['category'],
                "confidence": recommendations['confidence'],
                "related_questions": recommendations['related_questions'],
                "suggested_contracts": recommendations['suggested_contracts'],
                "legal_resources": recommendations['legal_resources']
            },
            "note": "请使用 /chat 接口获取完整回答"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成推荐失败: {str(e)}")

# ============ 认证接口 ============

@app.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserRegister):
    """用户注册"""
    return await auth_service.register(
        username=user_data.username,
        email=user_data.email,
        password=user_data.password
    )


@app.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    """用户登录"""
    return await auth_service.login(
        username=user_data.username,
        password=user_data.password
    )


@app.get("/auth/me")
async def get_me(current_user: User = Depends(get_current_user_required)):
    """获取当前登录用户信息"""
    return await auth_service.get_user_info(current_user)


@app.post("/auth/logout")
async def logout():
    """用户登出（前端清除token即可）"""
    return {"message": "登出成功"}


# ============ 用户对话接口（需登录，持久化存储） ============

@app.post("/user/conversations", response_model=ConversationCreateResponse)
async def create_user_conversation(current_user: User = Depends(get_current_user_required)):
    """为登录用户创建新的对话会话"""
    conv = await db_conversation_manager.create_conversation(current_user.id)
    return {
        "conversation_id": conv.id,
        "created_at": conv.created_at.isoformat()
    }


@app.get("/user/conversations", response_model=ConversationListResponse)
async def list_user_conversations(
    current_user: User = Depends(get_current_user_required),
    limit: int = 100
):
    """获取当前用户的所有对话列表"""
    conversations = await db_conversation_manager.list_conversations(current_user.id, limit)
    return {"conversations": conversations}


@app.get("/user/conversations/{conversation_id}", response_model=ConversationHistoryResponse)
async def get_user_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user_required)
):
    """获取当前用户的指定对话详情"""
    conv = await db_conversation_manager.get_conversation(conversation_id, current_user.id)
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    
    return {
        "conversation_id": conv.id,
        "title": conv.title,
        "messages": conv.get_messages()
    }


@app.delete("/user/conversations/{conversation_id}")
async def delete_user_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user_required)
):
    """删除当前用户的指定对话"""
    success = await db_conversation_manager.delete_conversation(conversation_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="对话不存在")
    return {"status": "success", "message": "对话已删除"}


@app.post("/user/chat", response_model=ChatResponse)
async def user_chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user_required)
):
    """
    登录用户的法律咨询问答接口（支持持久化对话历史）
    
    - use_rag=false: 使用基础大模型回答
    - use_rag=true: 使用 RAG 知识库回答
    - conversation_id: 可选，传入已有对话ID继续对话
    """
    if not request.question or len(request.question.strip()) < 2:
        raise HTTPException(status_code=400, detail="问题不能为空")
    
    # 获取或创建对话
    if request.conversation_id:
        conv = await db_conversation_manager.get_conversation(request.conversation_id, current_user.id)
        if not conv:
            raise HTTPException(status_code=404, detail="对话不存在")
        conversation_id = request.conversation_id
    else:
        conv = await db_conversation_manager.create_conversation(current_user.id)
        conversation_id = conv.id
    
    # 添加用户消息
    await db_conversation_manager.add_message(conversation_id, "user", request.question)
    
    client = get_moonshot_client()
    
    # 获取对话历史
    messages = await db_conversation_manager.get_messages(conversation_id, current_user.id)
    history = [{"role": m["role"], "content": m["content"]} for m in messages[-10:] if m["role"] in ["user", "assistant"]]
    
    if request.use_rag:
        # 使用 RAG
        try:
            chunks = rag_manager.search(request.question, top_k=3)
            
            if not chunks or chunks[0].score < 0.5:
                # 检索结果相关性太低，退回到基础模式
                answer = call_moonshot(request.question, history[:-1] if len(history) > 1 else None)
                await db_conversation_manager.add_message(conversation_id, "assistant", answer)
                return ChatResponse(
                    answer=answer,
                    sources=None,
                    rag_used=False,
                    conversation_id=conversation_id
                )
            
            # 生成带引用的回答
            from rag import generate_rag_answer
            rag_result = generate_rag_answer(request.question, chunks, client)
            
            await db_conversation_manager.add_message(conversation_id, "assistant", rag_result.answer)
            
            return ChatResponse(
                answer=rag_result.answer,
                sources=rag_result.sources,
                rag_used=True,
                conversation_id=conversation_id
            )
        except Exception as e:
            # RAG 失败时回退到基础模式
            answer = call_moonshot(request.question, history[:-1] if len(history) > 1 else None)
            await db_conversation_manager.add_message(conversation_id, "assistant", answer)
            return ChatResponse(
                answer=answer + f"\n\n[注：知识库检索失败({str(e)})，此为通用回答]",
                sources=None,
                rag_used=False,
                conversation_id=conversation_id
            )
    else:
        # 基础模式
        answer = call_moonshot(request.question, history[:-1] if len(history) > 1 else None)
        await db_conversation_manager.add_message(conversation_id, "assistant", answer)
        return ChatResponse(
            answer=answer,
            sources=None,
            rag_used=False,
            conversation_id=conversation_id
        )


# ============ 文书生成接口 ============

@app.get("/document/templates")
async def get_templates():
    """获取支持的文书模板列表"""
    try:
        templates = get_document_templates()
        return custom_json_response({
            "status": "success",
            "templates": templates
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模板列表失败: {str(e)}")


@app.post("/document/generate")
async def generate_legal_document(
    request: DocumentGenerateRequest,
    current_user: User = Depends(get_current_user_required)
):
    """
    生成法律文书
    
    - doc_type: 文书类型（如"民事起诉状"、"劳动仲裁申请书"等）
    - case_description: 案情描述
    - additional_info: 可选的额外信息
    """
    try:
        generator = DocumentGenerator()
        result = generator.generate(
            doc_type=request.doc_type,
            case_description=request.case_description,
            additional_info=request.additional_info
        )
        
        # 保存到数据库
        await db_manager.save_generated_document(
            user_id=current_user.id,
            doc_type=result["doc_type"],
            title=result["title"],
            content=result["content"],
            case_info=result["case_info"]
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成文书失败: {str(e)}")


@app.post("/document/preview")
async def preview_document(request: DocumentPreviewRequest):
    """
    预览文书（使用已有的案情信息）
    
    - doc_type: 文书类型
    - case_info: 案情信息（结构化数据）
    """
    try:
        generator = DocumentGenerator()
        content = generator.preview(request.doc_type, request.case_info)
        return {
            "status": "success",
            "doc_type": request.doc_type,
            "content": content
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"预览文书失败: {str(e)}")


@app.get("/user/documents/generated")
async def get_user_generated_documents(
    current_user: User = Depends(get_current_user_required)
):
    """获取当前用户生成的文书列表"""
    try:
        documents = await db_manager.get_user_generated_documents(current_user.id)
        return {
            "status": "success",
            "documents": [doc.to_dict() for doc in documents]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文书列表失败: {str(e)}")


@app.get("/user/documents/generated/{doc_id}")
async def get_generated_document_detail(
    doc_id: int,
    current_user: User = Depends(get_current_user_required)
):
    """获取生成文书的详细内容"""
    try:
        doc = await db_manager.get_generated_document(doc_id, current_user.id)
        if not doc:
            raise HTTPException(status_code=404, detail="文书不存在")
        
        return {
            "status": "success",
            "document": doc.to_detail_dict()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文书详情失败: {str(e)}")


# ============ 案例库接口 ============

@app.get("/cases/categories")
async def get_case_categories():
    """获取案例分类列表"""
    try:
        categories = case_library.get_categories()
        return custom_json_response({
            "status": "success",
            "categories": categories
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取分类失败: {str(e)}")


@app.get("/cases")
async def list_cases(
    category: Optional[str] = None,
    limit: int = 20,
    offset: int = 0
):
    """
    获取案例列表
    
    - category: 案件类型筛选
    - limit: 返回数量
    - offset: 分页偏移
    """
    try:
        cases = case_library.get_all_cases(category=category, limit=limit + offset)
        cases = cases[offset:offset + limit]
        
        return custom_json_response({
            "status": "success",
            "total": len(case_library.get_all_cases(category=category)),
            "cases": [case.to_dict() for case in cases]
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取案例列表失败: {str(e)}")


@app.get("/cases/{case_id}")
async def get_case_detail(case_id: str):
    """获取案例详情"""
    try:
        case = case_library.get_case_by_id(case_id)
        if not case:
            raise HTTPException(status_code=404, detail="案例不存在")
        
        # 获取相关案例
        related_cases = case_library.get_related_cases(
            keywords=case.keywords,
            exclude_id=case_id,
            limit=5
        )
        
        return {
            "status": "success",
            "case": case.to_dict(),
            "related_cases": related_cases
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取案例详情失败: {str(e)}")


@app.post("/cases/search")
async def search_cases(request: CaseSearchRequest):
    """搜索案例"""
    try:
        results = case_library.search_cases(
            query=request.query,
            category=request.category,
            limit=request.limit
        )
        
        return custom_json_response({
            "status": "success",
            "query": request.query,
            "category": request.category,
            "count": len(results),
            "cases": results
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@app.post("/cases/recommend")
async def recommend_cases(question: str = Form(...), limit: int = Form(default=5)):
    """
    根据用户问题推荐相关案例
    
    - question: 用户问题
    - limit: 推荐数量
    """
    try:
        # 使用智能推荐系统分析问题，提取关键词
        analysis = smart_recommender.analyze_question(question)
        
        # 根据分类和关键词推荐案例
        keywords = []
        if analysis['category']:
            keywords.append(analysis['category'])
        
        # 从问题中提取关键词
        words = question.lower().split()
        keywords.extend([w for w in words if len(w) >= 2])
        
        results = case_library.get_related_cases(
            keywords=keywords,
            limit=limit
        )
        
        return {
            "status": "success",
            "question": question,
            "category": analysis['category'],
            "cases": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"推荐失败: {str(e)}")


@app.post("/cases")
async def create_case(request: CaseCreateRequest):
    """创建新案例"""
    try:
        # 生成唯一ID
        case_id = f"{request.category[:2]}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        new_case = LegalCase(
            id=case_id,
            title=request.title,
            category=request.category,
            case_source=request.case_source,
            case_number=request.case_number,
            judgment_date=request.judgment_date,
            court=request.court,
            case_summary=request.case_summary,
            judgment_points=request.judgment_points,
            judgment_result=request.judgment_result,
            relevant_laws=request.relevant_laws,
            reference_value=request.reference_value,
            keywords=request.keywords
        )
        
        case_library.add_case(new_case)
        
        return custom_json_response({
            "status": "success",
            "message": "案例创建成功",
            "case_id": case_id,
            "case": new_case.to_dict()
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建案例失败: {str(e)}")


@app.delete("/cases/{case_id}")
async def delete_case(case_id: str):
    """删除案例"""
    try:
        success = case_library.remove_case(case_id)
        if not success:
            raise HTTPException(status_code=404, detail="案例不存在")
        
        return custom_json_response({
            "status": "success",
            "message": "案例删除成功",
            "case_id": case_id
        })
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除案例失败: {str(e)}")


# ============ 联网搜索接口 ============

@app.get("/search/sources")
async def get_search_sources():
    """获取搜索源信息"""
    try:
        service = WebSearchService()
        return service.get_sources_info()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取搜索源失败: {str(e)}")


@app.post("/search/web")
async def web_search(request: WebSearchRequest):
    """
    执行网络搜索
    
    - query: 搜索关键词
    - source_type: 搜索源类型（可选：法律法规、法律新闻、典型案例、普法知识）
    - limit: 返回结果数量（默认5，最大20）
    """
    try:
        service = WebSearchService()
        results = service.search(
            query=request.query,
            source_type=request.source_type,
            limit=request.limit
        )
        
        return {
            "status": "success",
            "query": request.query,
            "count": len(results),
            "results": [
                {
                    "title": r.title,
                    "url": r.url,
                    "snippet": r.snippet,
                    "source": r.source
                }
                for r in results
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@app.post("/search/legal")
async def legal_search(question: str = Form(...)):
    """
    针对法律问题进行搜索
    
    返回相关的法律法规、司法解释等资源
    """
    try:
        service = WebSearchService()
        results = service.search_for_legal_question(question)
        
        return {
            "status": "success",
            "question": question,
            **results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@app.post("/chat/with-search")
async def chat_with_web_search(
    request: ChatRequest,
    current_user: User = Depends(get_current_user)
):
    """
    带联网搜索的问答接口
    
    会先搜索相关法律信息，再结合搜索结果生成回答
    """
    try:
        # 1. 执行网络搜索
        search_service = WebSearchService()
        search_results = search_service.search_for_legal_question(request.question)
        
        # 2. 构建增强的提示词
        search_context = "\n\n".join([
            f"【搜索结果 {i+1}】\n标题：{r['title']}\n来源：{r['source']}\n摘要：{r['snippet']}"
            for i, r in enumerate(search_results["search_results"][:3])
        ])
        
        legal_sources = "\n".join([
            f"- {s['name']} ({s['type']})"
            for s in search_results["legal_sources"]
        ])
        
        # 3. 调用大模型生成回答
        client = get_moonshot_client()
        
        enhanced_prompt = f"""请基于以下搜索结果回答用户的法律问题。

【用户问题】
{request.question}

【搜索结果】
{search_context}

【相关法律】
{legal_sources}

请根据以上信息，为用户提供准确、专业的法律解答。回答时请注意：
1. 基于搜索结果中的权威信息作答
2. 明确标注信息来源
3. 如搜索结果不足以回答问题，请诚实告知
4. 建议用户查阅具体法律条文或咨询专业律师
"""

        messages = [
            {"role": "system", "content": LEGAL_SYSTEM_PROMPT},
            {"role": "user", "content": enhanced_prompt}
        ]
        
        response = client.chat.completions.create(
            model="moonshot-v1-8k",
            messages=messages,
            temperature=0.3,
            max_tokens=2000
        )
        
        answer = response.choices[0].message.content
        
        # 4. 如果有登录用户，保存对话
        conversation_id = None
        if current_user:
            conv = await db_conversation_manager.create_conversation(current_user.id)
            conversation_id = conv.id
            await db_conversation_manager.add_message(conversation_id, "user", request.question)
            await db_conversation_manager.add_message(conversation_id, "assistant", answer)
        
        return {
            "answer": answer,
            "search_results": search_results["search_results"],
            "legal_sources": search_results["legal_sources"],
            "conversation_id": conversation_id,
            "disclaimer": "本回答基于网络搜索信息生成，仅供参考，不构成正式法律意见。如有需要请咨询专业律师。"
        }
        
    except Exception as e:
        # 搜索失败时回退到普通问答
        raise HTTPException(status_code=500, detail=f"带搜索的问答失败: {str(e)}")


# ============ 知识图谱数据模型 ============

class KnowledgeGraphRequest(BaseModel):
    """知识图谱请求"""
    max_nodes: int = Field(default=50, ge=10, le=100, description="最大节点数")


class KnowledgeGraphResponse(BaseModel):
    """知识图谱响应"""
    nodes: List[Dict]
    edges: List[Dict]
    total_nodes: int
    total_edges: int


class GraphSearchRequest(BaseModel):
    """图谱搜索请求"""
    query: str = Field(..., min_length=1, description="搜索关键词")
    depth: int = Field(default=2, ge=1, le=3, description="搜索深度")


class GraphStatisticsResponse(BaseModel):
    """图谱统计响应"""
    total_keywords: int
    top_keywords: List[Dict]
    keyword_by_category: Dict[str, List[Dict]]


# ============ 用户反馈数据模型 ============

class FeedbackSubmitRequest(BaseModel):
    """提交反馈请求"""
    conversation_id: str = Field(..., description="对话ID")
    message_index: int = Field(..., ge=0, description="消息索引")
    feedback_type: str = Field(..., pattern="^(like|dislike)$", description="反馈类型: like或dislike")
    comment: Optional[str] = Field(default=None, description="可选的文字反馈")


class FeedbackResponse(BaseModel):
    """反馈响应"""
    success: bool
    message: str
    feedback_id: Optional[int] = None


class FeedbackStatsResponse(BaseModel):
    """反馈统计响应"""
    like: int
    dislike: int
    total: int
    satisfaction_rate: float


# ============ 知识图谱接口 ============

@app.get("/knowledge/graph", response_model=KnowledgeGraphResponse)
async def get_knowledge_graph_endpoint(
    max_nodes: int = 50,
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    获取知识图谱数据
    
    返回知识库的可视化图谱数据，包含关键词节点和关联关系
    """
    try:
        graph_data = get_knowledge_graph(max_nodes=max_nodes)
        return {
            "nodes": graph_data["nodes"],
            "edges": graph_data["edges"],
            "total_nodes": len(graph_data["nodes"]),
            "total_edges": len(graph_data["edges"])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取知识图谱失败: {str(e)}")


@app.post("/knowledge/graph/search")
async def search_knowledge_graph(request: GraphSearchRequest):
    """
    搜索知识图谱
    
    根据关键词搜索相关的子图谱
    """
    try:
        result = search_graph(request.query, request.depth)
        return {
            "status": "success",
            "query": request.query,
            "nodes": result["nodes"],
            "edges": result["edges"],
            "total_nodes": len(result["nodes"]),
            "total_edges": len(result["edges"])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索知识图谱失败: {str(e)}")


@app.get("/knowledge/graph/statistics")
async def get_knowledge_graph_statistics():
    """
    获取知识图谱统计信息
    
    返回关键词频率统计和分类信息
    """
    try:
        stats = get_graph_statistics()
        return {
            "status": "success",
            **stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取图谱统计失败: {str(e)}")


@app.get("/knowledge/graph/categories")
async def get_graph_categories():
    """
    获取图谱分类列表
    
    返回知识图谱中所有节点类别
    """
    categories = {
        "concept": {"name": "法律概念", "color": "#3498db"},
        "law": {"name": "法律法规", "color": "#c0392b"},
        "document": {"name": "知识文档", "color": "#2ecc71"},
        "keyword": {"name": "关键词", "color": "#1e3a5f"}
    }
    return {
        "status": "success",
        "categories": categories
    }


# ============ 用户反馈接口 ============

@app.post("/feedback/submit", response_model=FeedbackResponse)
async def submit_feedback(
    request: FeedbackSubmitRequest,
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    提交消息反馈（点赞/点踩）
    
    对AI回答进行反馈，帮助改进回答质量
    """
    try:
        # 验证对话存在
        from database import Conversation as DBConversation
        async with db_manager.get_session() as session:
            conv = await session.get(DBConversation, request.conversation_id)
            if not conv:
                raise HTTPException(status_code=404, detail="对话不存在")
            
            # 验证消息索引有效
            messages = conv.get_messages()
            if request.message_index >= len(messages):
                raise HTTPException(status_code=400, detail="消息索引无效")
            
            # 保存反馈
            feedback = await db_manager.add_feedback(
                conversation_id=request.conversation_id,
                message_index=request.message_index,
                feedback_type=request.feedback_type,
                comment=request.comment,
                user_id=current_user.id if current_user else None
            )
            
            return {
                "success": True,
                "message": "反馈提交成功",
                "feedback_id": feedback.id
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提交反馈失败: {str(e)}")


@app.get("/feedback/{conversation_id}/{message_index}")
async def get_message_feedback(
    conversation_id: str,
    message_index: int,
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    获取指定消息的反馈
    
    查看某条消息的当前反馈状态
    """
    try:
        feedback = await db_manager.get_feedback(conversation_id, message_index)
        if feedback:
            return {
                "status": "success",
                "has_feedback": True,
                "feedback": feedback.to_dict()
            }
        else:
            return {
                "status": "success",
                "has_feedback": False,
                "feedback": None
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取反馈失败: {str(e)}")


@app.get("/feedback/stats/conversation/{conversation_id}")
async def get_conversation_feedback_stats(conversation_id: str):
    """
    获取对话的反馈统计
    
    统计某对话中所有消息的点赞/点踩数量
    """
    try:
        stats = await db_manager.get_conversation_feedback_stats(conversation_id)
        return {
            "status": "success",
            "conversation_id": conversation_id,
            "stats": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取反馈统计失败: {str(e)}")


@app.get("/feedback/stats/overall", response_model=FeedbackStatsResponse)
async def get_overall_feedback_stats():
    """
    获取整体反馈统计
    
    统计系统中所有反馈的总体情况
    """
    try:
        stats = await db_manager.get_all_feedback_stats()
        return {
            "like": stats["like"],
            "dislike": stats["dislike"],
            "total": stats["total"],
            "satisfaction_rate": stats["satisfaction_rate"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取整体统计失败: {str(e)}")


@app.get("/feedback/recent")
async def get_recent_feedback(limit: int = 20):
    """
    获取最近的反馈
    
    返回最近的用户反馈列表（管理员功能）
    """
    try:
        feedback_list = await db_manager.get_recent_feedback(limit)
        return {
            "status": "success",
            "count": len(feedback_list),
            "feedback": [f.to_dict() for f in feedback_list]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取反馈列表失败: {str(e)}")


# ============ 启动 ============

# 挂载前端静态文件（js/css）
app.mount("/js", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "..", "frontend", "js")), name="js")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8001))
    uvicorn.run(app, host="0.0.0.0", port=port)
