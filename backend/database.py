"""
数据库模块 - SQLAlchemy + SQLite
提供用户、对话、文档等数据的持久化存储
"""

import os
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean, 
    DateTime, Text, ForeignKey, select, delete, update
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import relationship, sessionmaker

from config import get_database_url, get_sync_database_url, settings
from logger import get_logger

logger = get_logger("database")

# 数据库URL
DATABASE_URL = get_database_url()
SYNC_DATABASE_URL = get_sync_database_url()

logger.info(f"数据库路径: {DATABASE_URL}")

# 同步引擎（用于初始化）
sync_engine = create_engine(SYNC_DATABASE_URL, echo=settings.DEBUG)

# 异步引擎
async_engine = create_async_engine(DATABASE_URL, echo=settings.DEBUG)

# 异步会话
AsyncSessionLocal = async_sessionmaker(
    async_engine, 
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()


# ============ 数据模型 ============

class User(Base):
    """用户表"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    documents = relationship("UserDocument", back_populates="user", cascade="all, delete-orphan")
    generated_docs = relationship("GeneratedDocument", back_populates="user", cascade="all, delete-orphan")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class Conversation(Base):
    """对话表 - 持久化存储"""
    __tablename__ = "conversations"
    
    id = Column(String(36), primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(200), default="新对话")
    messages = Column(Text, default="[]")  # JSON格式存储
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="conversations")
    
    def get_messages(self) -> List[Dict]:
        """解析messages JSON"""
        try:
            return json.loads(self.messages) if self.messages else []
        except:
            return []
    
    def set_messages(self, messages: List[Dict]):
        """设置messages JSON"""
        self.messages = json.dumps(messages, ensure_ascii=False)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "message_count": len(self.get_messages()),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
    
    def to_detail_dict(self) -> Dict[str, Any]:
        """包含完整消息的详情"""
        return {
            "id": self.id,
            "title": self.title,
            "messages": self.get_messages(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class UserDocument(Base):
    """用户上传的文档"""
    __tablename__ = "user_documents"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500))
    doc_type = Column(String(50))  # contract, evidence, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="documents")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "filename": self.filename,
            "doc_type": self.doc_type,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class GeneratedDocument(Base):
    """用户生成的法律文书"""
    __tablename__ = "generated_documents"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doc_type = Column(String(50), nullable=False)  # 起诉状、答辩状等
    title = Column(String(200))
    content = Column(Text)
    case_info = Column(Text)  # JSON格式存储案情信息
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="generated_docs")
    
    def get_case_info(self) -> Dict:
        try:
            return json.loads(self.case_info) if self.case_info else {}
        except:
            return {}
    
    def set_case_info(self, info: Dict):
        self.case_info = json.dumps(info, ensure_ascii=False)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "doc_type": self.doc_type,
            "title": self.title,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
    
    def to_detail_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "doc_type": self.doc_type,
            "title": self.title,
            "content": self.content,
            "case_info": self.get_case_info(),
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class MessageFeedback(Base):
    """用户消息反馈表（点赞/点踩）"""
    __tablename__ = "message_feedback"
    
    id = Column(Integer, primary_key=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id"), nullable=False, index=True)
    message_index = Column(Integer, nullable=False)  # 消息在对话中的索引
    feedback_type = Column(String(10), nullable=False)  # 'like' 或 'dislike'
    comment = Column(Text)  # 可选的文字反馈
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # 可选，未登录用户也可以反馈
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    conversation = relationship("Conversation")
    user = relationship("User")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "message_index": self.message_index,
            "feedback_type": self.feedback_type,
            "comment": self.comment,
            "user_id": self.user_id,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


# ============ 数据库操作类 ============

class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self):
        self.async_session = AsyncSessionLocal
    
    @asynccontextmanager
    async def get_session(self):
        """获取数据库会话的上下文管理器"""
        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception as e:
                await session.rollback()
                logger.error(f"数据库操作失败: {e}")
                raise
            finally:
                await session.close()
    
    # ========== 用户相关操作 ==========
    
    async def create_user(self, username: str, email: str, hashed_password: str) -> User:
        """创建新用户"""
        async with self.get_session() as session:
            user = User(
                username=username,
                email=email,
                hashed_password=hashed_password
            )
            session.add(user)
            await session.flush()
            await session.refresh(user)
            logger.info(f"创建用户: {username}")
            return user
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """根据用户名获取用户"""
        async with self.get_session() as session:
            result = await session.execute(
                select(User).where(User.username == username)
            )
            return result.scalar_one_or_none()
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """根据邮箱获取用户"""
        async with self.get_session() as session:
            result = await session.execute(
                select(User).where(User.email == email)
            )
            return result.scalar_one_or_none()
    
    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        async with self.get_session() as session:
            result = await session.execute(
                select(User).where(User.id == user_id)
            )
            return result.scalar_one_or_none()
    
    async def get_user_count(self) -> int:
        """获取用户总数"""
        async with self.get_session() as session:
            from sqlalchemy import func
            result = await session.execute(select(func.count(User.id)))
            return result.scalar()
    
    async def get_active_user_count(self) -> int:
        """获取活跃用户总数"""
        async with self.get_session() as session:
            from sqlalchemy import func
            result = await session.execute(
                select(func.count(User.id)).where(User.is_active == True)
            )
            return result.scalar()
    
    # ========== 对话相关操作 ==========
    
    async def create_conversation(self, user_id: int, conversation_id: str, title: str = "新对话") -> Conversation:
        """创建新对话"""
        async with self.get_session() as session:
            conv = Conversation(
                id=conversation_id,
                user_id=user_id,
                title=title,
                messages="[]"
            )
            session.add(conv)
            await session.flush()
            await session.refresh(conv)
            return conv
    
    async def get_conversation(self, conversation_id: str, user_id: int = None) -> Optional[Conversation]:
        """获取对话详情"""
        async with self.get_session() as session:
            query = select(Conversation).where(Conversation.id == conversation_id)
            if user_id:
                query = query.where(Conversation.user_id == user_id)
            result = await session.execute(query)
            return result.scalar_one_or_none()
    
    async def get_user_conversations(self, user_id: int, limit: int = 100) -> List[Conversation]:
        """获取用户的所有对话"""
        async with self.get_session() as session:
            result = await session.execute(
                select(Conversation)
                .where(Conversation.user_id == user_id)
                .order_by(Conversation.updated_at.desc())
                .limit(limit)
            )
            return result.scalars().all()
    
    async def get_conversation_count(self) -> int:
        """获取对话总数"""
        async with self.get_session() as session:
            from sqlalchemy import func
            result = await session.execute(select(func.count(Conversation.id)))
            return result.scalar()
    
    async def update_conversation(self, conversation_id: str, messages: List[Dict], title: str = None):
        """更新对话"""
        async with self.get_session() as session:
            conv = await session.get(Conversation, conversation_id)
            if conv:
                conv.set_messages(messages)
                if title:
                    conv.title = title
                conv.updated_at = datetime.utcnow()
                await session.commit()
    
    async def delete_conversation(self, conversation_id: str, user_id: int = None) -> bool:
        """删除对话"""
        async with self.get_session() as session:
            query = delete(Conversation).where(Conversation.id == conversation_id)
            if user_id:
                query = query.where(Conversation.user_id == user_id)
            result = await session.execute(query)
            await session.commit()
            return result.rowcount > 0
    
    async def add_message_to_conversation(self, conversation_id: str, role: str, content: str):
        """添加消息到对话"""
        async with self.get_session() as session:
            conv = await session.get(Conversation, conversation_id)
            if conv:
                messages = conv.get_messages()
                messages.append({
                    "role": role,
                    "content": content,
                    "timestamp": datetime.utcnow().isoformat()
                })
                conv.set_messages(messages)
                # 更新标题（第一条用户消息）
                if role == "user" and len(messages) <= 2 and conv.title == "新对话":
                    conv.title = content[:20] + "..." if len(content) > 20 else content
                conv.updated_at = datetime.utcnow()
                await session.commit()
    
    # ========== 生成文档相关操作 ==========
    
    async def save_generated_document(self, user_id: int, doc_type: str, title: str, 
                                       content: str, case_info: Dict = None) -> GeneratedDocument:
        """保存生成的文书"""
        async with self.get_session() as session:
            doc = GeneratedDocument(
                user_id=user_id,
                doc_type=doc_type,
                title=title,
                content=content
            )
            if case_info:
                doc.set_case_info(case_info)
            session.add(doc)
            await session.flush()
            await session.refresh(doc)
            logger.info(f"保存文书: {title}")
            return doc
    
    async def get_user_generated_documents(self, user_id: int) -> List[GeneratedDocument]:
        """获取用户的生成文书列表"""
        async with self.get_session() as session:
            result = await session.execute(
                select(GeneratedDocument)
                .where(GeneratedDocument.user_id == user_id)
                .order_by(GeneratedDocument.created_at.desc())
            )
            return result.scalars().all()
    
    async def get_generated_document(self, doc_id: int, user_id: int = None) -> Optional[GeneratedDocument]:
        """获取生成文书详情"""
        async with self.get_session() as session:
            query = select(GeneratedDocument).where(GeneratedDocument.id == doc_id)
            if user_id:
                query = query.where(GeneratedDocument.user_id == user_id)
            result = await session.execute(query)
            return result.scalar_one_or_none()
    
    async def get_document_count(self) -> int:
        """获取生成文书总数"""
        async with self.get_session() as session:
            from sqlalchemy import func
            result = await session.execute(select(func.count(GeneratedDocument.id)))
            return result.scalar()
    
    # ========== 反馈相关操作 ==========
    
    async def add_feedback(self, conversation_id: str, message_index: int, 
                          feedback_type: str, comment: str = None, 
                          user_id: int = None) -> MessageFeedback:
        """添加消息反馈"""
        async with self.get_session() as session:
            # 检查是否已有反馈，有则更新
            result = await session.execute(
                select(MessageFeedback).where(
                    MessageFeedback.conversation_id == conversation_id,
                    MessageFeedback.message_index == message_index
                )
            )
            existing = result.scalar_one_or_none()
            
            if existing:
                existing.feedback_type = feedback_type
                existing.comment = comment
                existing.created_at = datetime.utcnow()
                await session.commit()
                logger.info(f"更新反馈: {conversation_id}/{message_index} -> {feedback_type}")
                return existing
            else:
                feedback = MessageFeedback(
                    conversation_id=conversation_id,
                    message_index=message_index,
                    feedback_type=feedback_type,
                    comment=comment,
                    user_id=user_id
                )
                session.add(feedback)
                await session.flush()
                await session.refresh(feedback)
                logger.info(f"创建反馈: {conversation_id}/{message_index} -> {feedback_type}")
                return feedback
    
    async def get_feedback(self, conversation_id: str, message_index: int) -> Optional[MessageFeedback]:
        """获取指定消息的反馈"""
        async with self.get_session() as session:
            result = await session.execute(
                select(MessageFeedback).where(
                    MessageFeedback.conversation_id == conversation_id,
                    MessageFeedback.message_index == message_index
                )
            )
            return result.scalar_one_or_none()
    
    async def get_conversation_feedback_stats(self, conversation_id: str) -> Dict[str, Any]:
        """获取对话的反馈统计"""
        async with self.get_session() as session:
            from sqlalchemy import func
            
            result = await session.execute(
                select(
                    MessageFeedback.feedback_type,
                    func.count(MessageFeedback.id).label('count')
                ).where(
                    MessageFeedback.conversation_id == conversation_id
                ).group_by(MessageFeedback.feedback_type)
            )
            
            stats = {"like": 0, "dislike": 0}
            for row in result.all():
                stats[row.feedback_type] = row.count
            return stats
    
    async def get_all_feedback_stats(self) -> Dict[str, Any]:
        """获取所有反馈统计"""
        async with self.get_session() as session:
            from sqlalchemy import func
            
            result = await session.execute(
                select(
                    MessageFeedback.feedback_type,
                    func.count(MessageFeedback.id).label('count')
                ).group_by(MessageFeedback.feedback_type)
            )
            
            stats = {"like": 0, "dislike": 0, "total": 0}
            for row in result.all():
                stats[row.feedback_type] = row.count
                stats["total"] += row.count
            
            # 计算满意度
            if stats["total"] > 0:
                stats["satisfaction_rate"] = round(stats["like"] / stats["total"] * 100, 2)
            else:
                stats["satisfaction_rate"] = 0
            
            return stats
    
    async def get_recent_feedback(self, limit: int = 20) -> List[MessageFeedback]:
        """获取最近的反馈"""
        async with self.get_session() as session:
            result = await session.execute(
                select(MessageFeedback)
                .order_by(MessageFeedback.created_at.desc())
                .limit(limit)
            )
            return result.scalars().all()


# 全局数据库管理器实例
db_manager = DatabaseManager()


# ============ 初始化函数 ============

def init_database():
    """初始化数据库（同步，用于启动时）"""
    try:
        Base.metadata.create_all(bind=sync_engine)
        logger.info("数据库初始化完成")
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        raise


async def init_database_async():
    """异步初始化数据库"""
    try:
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("数据库异步初始化完成")
    except Exception as e:
        logger.error(f"数据库异步初始化失败: {e}")
        raise


async def check_database_health() -> Dict[str, Any]:
    """检查数据库健康状态"""
    try:
        # 尝试执行简单查询
        async with db_manager.get_session() as session:
            from sqlalchemy import text
            result = await session.execute(text("SELECT 1"))
            result.scalar()
        
        # 获取统计信息
        user_count = await db_manager.get_user_count()
        active_users = await db_manager.get_active_user_count()
        conversation_count = await db_manager.get_conversation_count()
        document_count = await db_manager.get_document_count()
        
        return {
            "status": "healthy",
            "connection": "ok",
            "stats": {
                "total_users": user_count,
                "active_users": active_users,
                "total_conversations": conversation_count,
                "total_documents": document_count
            }
        }
    except Exception as e:
        logger.error(f"数据库健康检查失败: {e}")
        return {
            "status": "unhealthy",
            "connection": "failed",
            "error": str(e)
        }
