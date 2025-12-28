#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生产环境数据库初始化脚本
用于初始化日报系统的基础数据，仅包含必要的生产环境数据
"""

from app import create_app, db
from app.models import User, Department, Project
from datetime import date
from werkzeug.security import generate_password_hash
import sys

def init_production_database():
    """初始化生产环境数据库"""
    app = create_app()
    with app.app_context():
        print("=== 开始初始化生产环境数据库 ===\n")
        
        try:
            # 1. 创建基础部门结构
            print("1. 创建基础部门结构...")
            departments = create_departments()
            
            # 2. 创建管理员账户
            print("\n2. 创建管理员账户...")
            admin_user = create_admin_user(departments['head_office'])
            
            # 3. 提交所有更改
            db.session.commit()
            print("\n✅ 生产环境数据库初始化完成！")
            
            # 4. 显示初始化结果
            print("\n=== 初始化结果 ===")
            show_init_results()
            
        except Exception as e:
            print(f"\n❌ 初始化失败: {str(e)}")
            db.session.rollback()
            sys.exit(1)

def create_departments():
    """创建基础部门结构"""
    # 创建总公司
    head_office = Department(name="总公司")
    db.session.add(head_office)
    db.session.flush()  # 获取ID
    
    # 创建子部门
    tech_dept = Department(name="技术部", parent_id=head_office.id)
    product_dept = Department(name="产品部", parent_id=head_office.id)
    operation_dept = Department(name="运营部", parent_id=head_office.id)
    
    db.session.add_all([tech_dept, product_dept, operation_dept])
    db.session.flush()
    
    print(f"   创建了4个部门：总公司、技术部、产品部、运营部")
    
    return {
        'head_office': head_office,
        'tech_dept': tech_dept,
        'product_dept': product_dept,
        'operation_dept': operation_dept
    }

def create_admin_user(head_office):
    """创建管理员账户"""
    # 检查是否已有admin用户
    admin_user = User.query.filter_by(username='admin').first()
    if admin_user:
        print("   Admin用户已存在，更新密码和部门")
        admin_user.password_hash = generate_password_hash('admin123')
        admin_user.department_id = head_office.id
        admin_user.real_name = '系统管理员'
        admin_user.email = 'admin@example.com'
        admin_user.is_active = True
        admin_user.deleted = False
    else:
        # 创建admin用户
        admin_user = User(
            username='admin',
            real_name='系统管理员',
            email='admin@example.com',
            password_hash=generate_password_hash('admin123'),
            role='超级管理员',
            department_id=head_office.id,
            is_active=True,
            deleted=False
        )
        db.session.add(admin_user)
        print("   创建Admin用户，用户名: admin, 密码: admin123")
    
    # 设置admin为各部门的负责人
    departments = Department.query.all()
    for dept in departments:
        dept.manager_id = admin_user.id
    
    return admin_user

def show_init_results():
    """显示初始化结果"""
    # 显示用户统计
    users = User.query.all()
    print(f"\n用户总数: {len(users)}")
    for user in users:
        dept_name = user.department.name if user.department else "未分配"
        print(f"  - {user.username} ({user.real_name}) - {user.role} - {dept_name}")
    
    # 显示部门统计
    departments = Department.query.all()
    print(f"\n部门总数: {len(departments)}")
    for dept in departments:
        manager_name = dept.manager.real_name if dept.manager else "未指定"
        parent_name = dept.parent.name if dept.parent else "顶级部门"
        print(f"  - {dept.name} (负责人: {manager_name}, 上级: {parent_name})")
    
    # 显示登录信息
    print("\n=== 登录信息 ===")
    print("管理员账户:")
    print("  用户名: admin")
    print("  密码: admin123")
    print("\n⚠️  请在生产环境中修改默认密码！")

if __name__ == '__main__':
    init_production_database()