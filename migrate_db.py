#!/usr/bin/env python
"""
数据库迁移脚本 - 添加新字段到用户表并创建新表
"""
from app import create_app, db
from app.models import User

def migrate():
    app = create_app()
    app.app_context().push()
    
    # 添加新字段到用户表
    with db.engine.connect() as conn:
        # 添加email字段
        try:
            conn.execute(db.text("ALTER TABLE user ADD COLUMN email VARCHAR(120)"))
            print("添加email字段成功")
        except Exception as e:
            print(f"添加email字段失败: {e}")
        
        # 添加mentor_id字段
        try:
            conn.execute(db.text("ALTER TABLE user ADD COLUMN mentor_id INTEGER"))
            print("添加mentor_id字段成功")
        except Exception as e:
            print(f"添加mentor_id字段失败: {e}")
        
        # 添加industry字段
        try:
            conn.execute(db.text("ALTER TABLE user ADD COLUMN industry VARCHAR(50)"))
            print("添加industry字段成功")
        except Exception as e:
            print(f"添加industry字段失败: {e}")
        
        # 添加avatar字段
        try:
            conn.execute(db.text("ALTER TABLE user ADD COLUMN avatar VARCHAR(200)"))
            print("添加avatar字段成功")
        except Exception as e:
            print(f"添加avatar字段失败: {e}")
        
        # 更新现有用户的角色
        try:
            conn.execute(db.text("UPDATE user SET role = '实施顾问' WHERE role = 'employee'"))
            print("更新用户角色成功")
        except Exception as e:
            print(f"更新用户角色失败: {e}")
        
        # 提交更改
        conn.commit()
    
    # 创建新表
    from app.models import Project, project_members
    
    # 创建项目表
    Project.__table__.create(db.engine, checkfirst=True)
    print("创建项目表成功")
    
    # 创建项目成员关联表
    project_members.create(db.engine, checkfirst=True)
    print("创建项目成员关联表成功")
    
    # 更新日报表结构
    with db.engine.connect() as conn:
        # 添加项目ID字段
        try:
            conn.execute(db.text("ALTER TABLE daily_report ADD COLUMN project_id INTEGER"))
            print("添加日报表project_id字段成功")
        except Exception as e:
            print(f"添加日报表project_id字段失败: {e}")
        
        # 添加审批相关字段
        approval_fields = [
            ("mentor_approved_at", "DATETIME"),
            ("mentor_approval_notes", "TEXT"),
            ("pm_approved_at", "DATETIME"),
            ("pm_approval_notes", "TEXT"),
            ("pgm_approved_at", "DATETIME"),
            ("pgm_approval_notes", "TEXT"),
            ("id_approved_at", "DATETIME"),
            ("id_approval_notes", "TEXT"),
            ("final_approved_at", "DATETIME"),
            ("final_approved_by", "INTEGER")
        ]
        
        for field_name, field_type in approval_fields:
            try:
                conn.execute(db.text(f"ALTER TABLE daily_report ADD COLUMN {field_name} {field_type}"))
                print(f"添加日报表{field_name}字段成功")
            except Exception as e:
                print(f"添加日报表{field_name}字段失败: {e}")
        
        # 更新状态字段
        try:
            conn.execute(db.text("ALTER TABLE daily_report MODIFY COLUMN status VARCHAR(20) DEFAULT 'pending'"))
            print("更新日报表status字段成功")
        except Exception as e:
            print(f"更新日报表status字段失败: {e}")
        
        # 提交更改
        conn.commit()
    
    print("数据库迁移完成")

if __name__ == '__main__':
    migrate()