"""
用户认证模块
提供注册、登录、JWT token验证等功能
"""

import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from jose import JWTError, jwt
from pydantic import BaseModel, EmailStr

from database import db_manager, User
from config import settings
from logger import get_logger

logger = get_logger("auth")

# 安全配置
SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE_DAYS = settings.ACCESS_TOKEN_EXPIRE_DAYS

# 密码哈希上下文 - 使用pbkdf2作为回退，避免bcrypt兼容性问题
try:
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    # 测试bcrypt是否可用
    pwd_context.hash("test")
    USE_BCRYPT = True
except Exception as e:
    logger.warning(f"bcrypt不可用，使用pbkdf2替代: {e}")
    pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
    USE_BCRYPT = False

# HTTP Bearer 认证
security = HTTPBearer(auto_error=False)


# ============ 数据模型 ============

class UserRegister(BaseModel):
    """用户注册请求"""
    username: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    """用户登录请求"""
    username: str
    password: str


class UserResponse(BaseModel):
    """用户信息响应"""
    id: int
    username: str
    email: str
    created_at: str
    
    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """Token响应"""
    access_token: str
    token_type: str
    expires_in: int
    user: UserResponse


class TokenData(BaseModel):
    """Token数据"""
    user_id: Optional[int] = None
    username: Optional[str] = None


# ============ 密码工具函数 ============

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """获取密码哈希"""
    return pwd_context.hash(password)


# ============ JWT Token 工具函数 ============

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """创建JWT访问令牌"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[TokenData]:
    """解码JWT令牌"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("user_id")
        username: str = payload.get("username")
        if user_id is None:
            return None
        return TokenData(user_id=user_id, username=username)
    except JWTError as e:
        logger.debug(f"Token解码失败: {e}")
        return None


# ============ 依赖函数 ============

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[User]:
    """获取当前登录用户（用于保护路由）"""
    if not credentials:
        return None
    
    token_data = decode_token(credentials.credentials)
    if token_data is None or token_data.user_id is None:
        return None
    
    user = await db_manager.get_user_by_id(token_data.user_id)
    if user is None or not user.is_active:
        return None
    
    return user


async def get_current_user_required(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """获取当前登录用户（必需，未登录则报错）"""
    user = await get_current_user(credentials)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未登录或登录已过期",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_current_active_user(current_user: User = Depends(get_current_user_required)) -> User:
    """获取当前活跃用户"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用"
        )
    return current_user


# ============ 认证服务类 ============

class AuthService:
    """认证服务"""
    
    @staticmethod
    async def register(username: str, email: str, password: str) -> Dict[str, Any]:
        """用户注册"""
        # 检查用户名是否已存在
        existing_user = await db_manager.get_user_by_username(username)
        if existing_user:
            logger.warning(f"注册失败: 用户名 '{username}' 已存在")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已存在"
            )
        
        # 检查邮箱是否已存在
        existing_email = await db_manager.get_user_by_email(email)
        if existing_email:
            logger.warning(f"注册失败: 邮箱 '{email}' 已被注册")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被注册"
            )
        
        # 验证密码强度
        if len(password) < 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="密码长度至少为6位"
            )
        
        # 创建用户
        hashed_password = get_password_hash(password)
        user = await db_manager.create_user(username, email, hashed_password)
        
        # 生成token
        access_token = create_access_token(
            data={"user_id": user.id, "username": user.username}
        )
        
        logger.info(f"用户注册成功: {username}")
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_DAYS * 24 * 3600,
            "user": user.to_dict()
        }
    
    @staticmethod
    async def login(username: str, password: str) -> Dict[str, Any]:
        """用户登录"""
        # 查找用户
        user = await db_manager.get_user_by_username(username)
        if not user:
            logger.warning(f"登录失败: 用户名 '{username}' 不存在")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误"
            )
        
        # 验证密码
        if not verify_password(password, user.hashed_password):
            logger.warning(f"登录失败: 用户 '{username}' 密码错误")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误"
            )
        
        # 检查用户状态
        if not user.is_active:
            logger.warning(f"登录失败: 用户 '{username}' 已被禁用")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="用户已被禁用"
            )
        
        # 生成token
        access_token = create_access_token(
            data={"user_id": user.id, "username": user.username}
        )
        
        logger.info(f"用户登录成功: {username}")
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_DAYS * 24 * 3600,
            "user": user.to_dict()
        }
    
    @staticmethod
    async def get_user_info(user: User) -> Dict[str, Any]:
        """获取用户信息"""
        # 使用数据库查询获取统计信息，避免会话分离问题
        from database import db_manager
        from sqlalchemy import func, select
        from database import Conversation, UserDocument, GeneratedDocument
        
        async with db_manager.get_session() as session:
            # 直接查询统计数量
            conv_result = await session.execute(
                select(func.count()).select_from(Conversation).where(Conversation.user_id == user.id)
            )
            conv_count = conv_result.scalar() or 0
            
            doc_result = await session.execute(
                select(func.count()).select_from(UserDocument).where(UserDocument.user_id == user.id)
            )
            doc_count = doc_result.scalar() or 0
            
            gen_doc_result = await session.execute(
                select(func.count()).select_from(GeneratedDocument).where(GeneratedDocument.user_id == user.id)
            )
            gen_doc_count = gen_doc_result.scalar() or 0
            
            return {
                "user": user.to_dict(),
                "stats": {
                    "conversations": conv_count,
                    "documents": doc_count,
                    "generated_docs": gen_doc_count
                }
            }
    
    @staticmethod
    async def change_password(user: User, old_password: str, new_password: str):
        """修改密码"""
        # 验证旧密码
        if not verify_password(old_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="旧密码错误"
            )
        
        # 验证新密码强度
        if len(new_password) < 6:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="新密码长度至少为6位"
            )
        
        # 更新密码
        from database import AsyncSessionLocal
        from sqlalchemy import update
        
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(User)
                .where(User.id == user.id)
                .values(hashed_password=get_password_hash(new_password))
            )
            await session.commit()
        
        logger.info(f"用户修改密码成功: {user.username}")
        return {"message": "密码修改成功"}


# 全局认证服务实例
auth_service = AuthService()
