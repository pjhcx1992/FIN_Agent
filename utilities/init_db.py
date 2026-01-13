"""
数据库初始化脚本
用于创建数据库表和初始数据
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from fin_agent.database import init_db, engine, SessionLocal
from fin_agent.db_operations import create_user, get_user_by_username
import os


def initialize_database():
    """初始化数据库"""
    print("开始初始化数据库...")
    
    # 创建数据库表
    init_db()
    print("数据库表创建完成！")
    
    # 创建默认用户（如果不存在）
    db = SessionLocal()
    try:
        default_user = get_user_by_username(db, "default_user")
        if not default_user:
            default_user = create_user(db, "default_user", "default@example.com")
            print(f"创建默认用户: {default_user.username}")
        else:
            print(f"默认用户已存在: {default_user.username}")
    finally:
        db.close()
    
    print("数据库初始化完成！")
    print(f"数据库文件位置: {os.path.abspath('fin_agent.db')}")


if __name__ == "__main__":
    initialize_database()