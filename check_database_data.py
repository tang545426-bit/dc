#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库初始化数据检查脚本
用于生成数据库初始化脚本前的数据检查
"""

from app import create_app, db
from app.models import User, Department, Project, DailyReport, Comment, Attachment
from datetime import datetime, date

def check_database_data():
    """检查当前数据库中的数据"""
    app = create_app()
    with app.app_context():
        print("=== 数据库当前数据检查 ===\n")
        
        # 1. 检查用户数据
        print("1. 用户数据:")
        users = User.query.all()
        print(f"   用户总数: {len(users)}")
        for user in users:
            print(f"   - ID: {user.id}, 用户名: {user.username}, 真实姓名: {user.real_name}, 角色: {user.role}, 部门ID: {user.department_id}")
        print()
        
        # 2. 检查部门数据
        print("2. 部门数据:")
        departments = Department.query.all()
        print(f"   部门总数: {len(departments)}")
        for dept in departments:
            print(f"   - ID: {dept.id}, 名称: {dept.name}, 父部门ID: {dept.parent_id}, 负责人ID: {dept.manager_id}")
        print()
        
        # 3. 检查项目数据
        print("3. 项目数据:")
        projects = Project.query.all()
        print(f"   项目总数: {len(projects)}")
        for project in projects:
            print(f"   - ID: {project.id}, 名称: {project.name}, 部门ID: {project.department_id}")
        print()
        
        # 4. 检查日报数据
        print("4. 日报数据:")
        reports = DailyReport.query.all()
        print(f"   日报总数: {len(reports)}")
        print()
        
        # 5. 检查评论数据
        print("5. 评论数据:")
        comments = Comment.query.all()
        print(f"   评论总数: {len(comments)}")
        print()
        
        # 6. 检查附件数据
        print("6. 附件数据:")
        attachments = Attachment.query.all()
        print(f"   附件总数: {len(attachments)}")
        print()

if __name__ == '__main__':
    check_database_data()