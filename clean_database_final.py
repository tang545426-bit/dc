#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库清理脚本
保留admin用户，删除所有测试数据和测试用户
"""

from app import create_app, db
from app.models import User, Department, Project, DailyReport, Comment, Attachment, project_members

def clean_database():
    """清理数据库，只保留admin用户和必要的部门结构"""
    app = create_app()
    
    with app.app_context():
        print("开始清理数据库...")
        
        try:
            # 1. 删除所有日报相关数据
            print("1. 删除所有日报数据...")
            Comment.query.delete()
            Attachment.query.delete()
            DailyReport.query.delete()
            
            # 2. 删除项目成员关联
            print("2. 删除项目成员关联...")
            db.session.execute(project_members.delete())
            
            # 3. 删除所有项目
            print("3. 删除所有项目...")
            Project.query.delete()
            
            # 4. 解除所有外键约束
            print("4. 解除外键约束...")
            
            # 4.1 解除部门之间的父子关系
            departments = Department.query.all()
            for dept in departments:
                dept.parent_id = None
                dept.manager_id = None
            
            # 4.2 解除用户之间的关系
            users = User.query.all()
            for user in users:
                user.mentor_id = None
                user.department_id = None
            
            # 提交这些更改
            db.session.commit()
            
            # 5. 删除所有用户，除了admin
            print("5. 删除所有测试用户，保留admin...")
            admin_users = User.query.filter_by(username='admin').all()
            
            # 删除非admin用户
            User.query.filter(User.username != 'admin').delete()
            
            # 6. 删除所有部门
            print("6. 删除所有部门...")
            Department.query.delete()
            
            # 7. 确保admin用户存在且配置正确
            print("7. 确保admin用户存在...")
            if not admin_users:
                print("创建admin用户...")
                admin = User(
                    username='admin',
                    email='admin@example.com',
                    role='超级管理员',
                    is_active=True,
                    is_mentor=True
                )
                admin.set_password('admin123')
                db.session.add(admin)
                db.session.flush()
                admin_id = admin.id
            else:
                admin_id = admin_users[0].id
                # 确保admin用户配置正确
                admin = User.query.get(admin_id)
                admin.role = '超级管理员'
                admin.is_active = True
                admin.is_mentor = True
            
            # 8. 创建基本部门结构
            print("8. 创建基本部门结构...")
            
            # 创建根部门
            root_dept = Department(name='总公司')
            db.session.add(root_dept)
            db.session.flush()
            
            # 创建几个基本部门
            departments = [
                Department(name='技术部', parent_id=root_dept.id, manager_id=admin_id),
                Department(name='产品部', parent_id=root_dept.id, manager_id=admin_id),
                Department(name='运营部', parent_id=root_dept.id, manager_id=admin_id)
            ]
            
            for dept in departments:
                db.session.add(dept)
            
            # 9. 更新admin用户的部门
            admin.department_id = root_dept.id
            
            # 提交所有更改
            db.session.commit()
            
            print("\n数据库清理完成！")
            print(f"保留的用户: admin (密码: admin123)")
            print("保留的部门: 总公司及其下属部门")
            print("所有测试数据已删除")
            
        except Exception as e:
            print(f"清理过程中出现错误: {e}")
            db.session.rollback()
            raise

if __name__ == '__main__':
    clean_database()