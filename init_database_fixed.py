#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库完整初始化脚本 (修复版)
用于初始化日报系统的基础数据
包括：基础部门结构、管理员账户、示例用户和项目等
"""

from app import create_app, db
from app.models import User, Department, Project, DailyReport, Comment, Attachment
from datetime import datetime, date
from werkzeug.security import generate_password_hash
import sys

def reset_and_init_database():
    """重置并初始化数据库基础数据"""
    app = create_app()
    with app.app_context():
        print("=== 开始重置并初始化数据库 ===\n")
        
        try:
            # 1. 清理现有数据（保留admin用户）
            print("1. 清理现有数据...")
            clean_existing_data()
            
            # 2. 创建基础部门结构
            print("\n2. 创建基础部门结构...")
            create_departments()
            
            # 3. 创建管理员账户
            print("\n3. 创建管理员账户...")
            create_admin_user()
            
            # 4. 创建示例用户
            print("\n4. 创建示例用户...")
            create_sample_users()
            
            # 5. 创建示例项目
            print("\n5. 创建示例项目...")
            create_sample_projects()
            
            # 6. 提交所有更改
            db.session.commit()
            print("\n✅ 数据库初始化完成！")
            
            # 7. 显示初始化结果
            print("\n=== 初始化结果 ===")
            show_init_results()
            
        except Exception as e:
            print(f"\n❌ 初始化失败: {str(e)}")
            db.session.rollback()
            sys.exit(1)

def clean_existing_data():
    """清理现有数据，保留admin用户"""
    # 按照外键依赖顺序删除数据
    
    # 1. 删除所有日报、评论、附件
    DailyReport.query.delete()
    Comment.query.delete()
    Attachment.query.delete()
    print("   已删除所有日报、评论和附件")
    
    # 2. 删除所有项目
    Project.query.delete()
    print("   已删除所有项目")
    
    # 3. 解除用户与部门的关系
    users = User.query.all()
    for user in users:
        user.department_id = None
        user.mentor_id = None
    db.session.commit()
    print("   已解除所有用户与部门的关系")
    
    # 4. 删除所有非admin用户
    User.query.filter(User.username != 'admin').delete()
    print("   已删除所有非admin用户")
    
    # 5. 解除部门之间的关系
    departments = Department.query.all()
    for dept in departments:
        dept.parent_id = None
        dept.manager_id = None
    db.session.commit()
    print("   已解除所有部门之间的关系")
    
    # 6. 删除所有部门
    Department.query.delete()
    print("   已删除所有部门")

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
    
    print(f"   创建了4个部门：总公司(ID:{head_office.id})、技术部(ID:{tech_dept.id})、产品部(ID:{product_dept.id})、运营部(ID:{operation_dept.id})")
    
    return {
        'head_office': head_office,
        'tech_dept': tech_dept,
        'product_dept': product_dept,
        'operation_dept': operation_dept
    }

def create_admin_user():
    """创建管理员账户"""
    # 获取总公司部门
    head_office = Department.query.filter_by(name="总公司").first()
    if not head_office:
        raise Exception("总公司部门不存在，请先创建部门")
    
    # 检查是否已有admin用户
    admin_user = User.query.filter_by(username='admin').first()
    if admin_user:
        print("   更新Admin用户密码和部门")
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

def create_sample_users():
    """创建示例用户"""
    # 获取部门
    tech_dept = Department.query.filter_by(name="技术部").first()
    product_dept = Department.query.filter_by(name="产品部").first()
    operation_dept = Department.query.filter_by(name="运营部").first()
    
    # 创建部门经理
    tech_manager = User(
        username='tech_manager',
        real_name='技术部经理',
        email='tech_manager@example.com',
        password_hash=generate_password_hash('password123'),
        role='部门经理',
        department_id=tech_dept.id if tech_dept else None,
        is_active=True,
        deleted=False
    )
    
    # 创建产品经理
    product_manager = User(
        username='product_manager',
        real_name='产品部经理',
        email='product_manager@example.com',
        password_hash=generate_password_hash('password123'),
        role='部门经理',
        department_id=product_dept.id if product_dept else None,
        is_active=True,
        deleted=False
    )
    
    # 创建项目经理
    project_manager = User(
        username='pm_zhang',
        real_name='张经理',
        email='pm_zhang@example.com',
        password_hash=generate_password_hash('password123'),
        role='项目经理',
        department_id=tech_dept.id if tech_dept else None,
        is_active=True,
        deleted=False
    )
    
    # 创建实施顾问
    consultant = User(
        username='consultant_li',
        real_name='李顾问',
        email='consultant_li@example.com',
        password_hash=generate_password_hash('password123'),
        role='实施顾问',
        department_id=tech_dept.id if tech_dept else None,
        is_active=True,
        deleted=False
    )
    
    # 创建实习生
    intern = User(
        username='intern_wang',
        real_name='王实习生',
        email='intern_wang@example.com',
        password_hash=generate_password_hash('password123'),
        role='实习生',
        department_id=tech_dept.id if tech_dept else None,
        is_active=True,
        deleted=False,
        hire_date=date.today(),
        employment_status='未转正'
    )
    
    db.session.add_all([tech_manager, product_manager, project_manager, consultant, intern])
    db.session.flush()  # 获取ID，用于设置导师关系
    
    # 设置导师关系
    intern.mentor_id = project_manager.id
    project_manager.is_mentor = True
    
    print("   创建了5个示例用户：技术部经理、产品部经理、张经理(项目经理)、李顾问(实施顾问)、王实习生")
    
    return {
        'tech_manager': tech_manager,
        'product_manager': product_manager,
        'project_manager': project_manager,
        'consultant': consultant,
        'intern': intern
    }

def create_sample_projects():
    """创建示例项目"""
    # 获取用户和部门
    tech_dept = Department.query.filter_by(name="技术部").first()
    product_dept = Department.query.filter_by(name="产品部").first()
    pm = User.query.filter_by(username='pm_zhang').first()
    tech_manager = User.query.filter_by(username='tech_manager').first()
    
    if not all([tech_dept, pm]):
        print("   缺少必要的用户或部门，跳过创建示例项目")
        return
    
    # 创建示例项目
    project1 = Project(
        name="企业管理系统开发",
        code="EMS-2023-001",
        description="为大型企业开发综合管理系统，包括人事、财务、库存等模块",
        industry="制造",
        department_id=tech_dept.id,
        project_manager_id=pm.id,
        project_group_manager_id=tech_manager.id if tech_manager else None,
        status="进行中",
        priority="高",
        start_date=date(2023, 1, 15),
        end_date=date(2023, 12, 31),
        is_active=True,
        deleted=False
    )
    
    project2 = Project(
        name="电商平台升级",
        code="ECOM-2023-002",
        description="现有电商平台的技术升级和功能扩展",
        industry="零售",
        department_id=tech_dept.id,
        project_manager_id=pm.id,
        status="规划中",
        priority="中",
        start_date=date(2023, 3, 1),
        end_date=date(2023, 8, 31),
        is_active=True,
        deleted=False
    )
    
    if product_dept:
        project3 = Project(
            name="移动应用开发",
            code="APP-2023-003",
            description="开发企业移动应用，支持iOS和Android平台",
            industry="教育",
            department_id=product_dept.id,
            project_manager_id=pm.id,
            status="规划中",
            priority="低",
            start_date=date(2023, 4, 1),
            end_date=date(2023, 9, 30),
            is_active=True,
            deleted=False
        )
        db.session.add_all([project1, project2, project3])
        print("   创建了3个示例项目：企业管理系统开发、电商平台升级、移动应用开发")
    else:
        db.session.add_all([project1, project2])
        print("   创建了2个示例项目：企业管理系统开发、电商平台升级")

def show_init_results():
    """显示初始化结果"""
    # 显示用户统计
    users = User.query.all()
    print(f"\n用户总数: {len(users)}")
    for user in users:
        dept_name = user.department.name if user.department else "未分配"
        mentor_name = user.mentor.real_name if user.mentor else ""
        mentor_info = f" (导师: {mentor_name})" if mentor_name else ""
        print(f"  - {user.username} ({user.real_name}) - {user.role} - {dept_name}{mentor_info}")
    
    # 显示部门统计
    departments = Department.query.all()
    print(f"\n部门总数: {len(departments)}")
    for dept in departments:
        manager_name = dept.manager.real_name if dept.manager else "未指定"
        parent_name = dept.parent.name if dept.parent else "顶级部门"
        print(f"  - {dept.name} (负责人: {manager_name}, 上级: {parent_name})")
    
    # 显示项目统计
    projects = Project.query.all()
    print(f"\n项目总数: {len(projects)}")
    for project in projects:
        dept_name = project.department.name if project.department else "未分配"
        pm_name = project.project_manager.real_name if project.project_manager else "未分配"
        print(f"  - {project.name} ({project.code}) - {dept_name} - 项目经理: {pm_name}")
    
    # 显示登录信息
    print("\n=== 登录信息 ===")
    print("管理员账户:")
    print("  用户名: admin")
    print("  密码: admin123")
    print("\n示例账户:")
    print("  用户名: tech_manager")
    print("  密码: password123")
    print("\n  用户名: pm_zhang")
    print("  密码: password123")

if __name__ == '__main__':
    reset_and_init_database()