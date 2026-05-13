#!/usr/bin/env python3
"""
创建超级管理员账号
"""
import asyncio
import os
import sys

# 设置环境变量
os.environ['MOONSHOT_API_KEY'] = 'test-key'
os.environ['SECRET_KEY'] = 'admin-secret-key'

# 导入认证模块
from auth import get_password_hash
from database import init_database, db_manager, User

async def create_super_admin():
    """创建超级管理员账号"""
    
    # 初始化数据库
    init_database()
    
    # 管理员信息
    admin_data = {
        "username": "admin",
        "email": "admin@legalai.com",
        "hashed_password": get_password_hash("admin123"),
        "is_active": True
    }
    
    async with db_manager.get_session() as session:
        # 检查是否已存在
        from sqlalchemy import select
        result = await session.execute(
            select(User).where(User.username == "admin")
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            print("管理员账号已存在!")
            print(f"用户名: {existing.username}")
            print(f"邮箱: {existing.email}")
            return
        
        # 创建新管理员
        admin = User(**admin_data)
        session.add(admin)
        await session.commit()
        
        print("=" * 50)
        print("超级管理员账号创建成功!")
        print("=" * 50)
        print(f"用户名: admin")
        print(f"密码: admin123")
        print(f"邮箱: admin@legalai.com")
        print("=" * 50)
        print("请立即登录并修改密码!")
        print("=" * 50)

if __name__ == "__main__":
    try:
        asyncio.run(create_super_admin())
    except Exception as e:
        print(f"创建失败: {e}")
        import traceback
        traceback.print_exc()
