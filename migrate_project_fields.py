#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库迁移脚本 - 添加项目新字段
"""

from app import create_app, db
from sqlalchemy import text

def migrate_project_fields():
    """迁移项目表，添加新字段"""
    app = create_app()
    
    with app.app_context():
        # 检查并添加新字段
        try:
            # 检查字段是否已存在
            result = db.session.execute(text("DESCRIBE project")).fetchall()
            columns = [row[0] for row in result]
            
            # 添加新字段（如果不存在）
            if 'code' not in columns:
                db.session.execute(text("ALTER TABLE project ADD COLUMN code VARCHAR(50)"))
                print("已添加 code 字段")
            
            if 'manager_id' not in columns:
                db.session.execute(text("ALTER TABLE project ADD COLUMN manager_id INTEGER"))
                print("已添加 manager_id 字段")
            
            if 'status' not in columns:
                db.session.execute(text("ALTER TABLE project ADD COLUMN status VARCHAR(20) DEFAULT '规划中'"))
                print("已添加 status 字段")
            
            if 'priority' not in columns:
                db.session.execute(text("ALTER TABLE project ADD COLUMN priority VARCHAR(10) DEFAULT '中'"))
                print("已添加 priority 字段")
            
            if 'start_date' not in columns:
                db.session.execute(text("ALTER TABLE project ADD COLUMN start_date DATE"))
                print("已添加 start_date 字段")
            
            if 'end_date' not in columns:
                db.session.execute(text("ALTER TABLE project ADD COLUMN end_date DATE"))
                print("已添加 end_date 字段")
            
            # 更新现有项目的manager_id为project_manager_id
            db.session.execute(text("""
                UPDATE project 
                SET manager_id = project_manager_id 
                WHERE manager_id IS NULL AND project_manager_id IS NOT NULL
            """))
            print("已更新项目经理ID")
            
            db.session.commit()
            print("项目表迁移完成！")
            
        except Exception as e:
            print(f"迁移失败: {e}")
            db.session.rollback()

if __name__ == '__main__':
    migrate_project_fields()