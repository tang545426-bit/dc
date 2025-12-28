#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复用户部门分配
"""

from app import create_app, db
from app.models import User, Department, Project

def fix_user_assignments():
    """修复用户部门分配"""
    app = create_app()
    
    with app.app_context():
        # 获取部门
        tech_dept = Department.query.filter_by(name='技术部').first()
        impl_dept = Department.query.filter_by(name='实施部').first()
        finance_dept = Department.query.filter_by(name='金融部').first()
        manage_dept = Department.query.filter_by(name='管理部').first()
        
        # 获取用户
        dept_manager = User.query.filter_by(username='dept_manager').first()
        industry_director = User.query.filter_by(username='industry_director').first()
        pgm_manager = User.query.filter_by(username='pgm_manager').first()
        project_manager = User.query.filter_by(username='project_manager').first()
        consultant = User.query.filter_by(username='consultant').first()
        intern = User.query.filter_by(username='intern').first()
        
        # 分配部门
        if dept_manager and manage_dept:
            dept_manager.department_id = manage_dept.id
            print(f"已将 {dept_manager.username} 分配到 {manage_dept.name}")
        
        if industry_director and finance_dept:
            industry_director.department_id = finance_dept.id
            print(f"已将 {industry_director.username} 分配到 {finance_dept.name}")
        
        if pgm_manager and tech_dept:
            pgm_manager.department_id = tech_dept.id
            print(f"已将 {pgm_manager.username} 分配到 {tech_dept.name}")
        
        if project_manager and tech_dept:
            project_manager.department_id = tech_dept.id
            print(f"已将 {project_manager.username} 分配到 {tech_dept.name}")
        
        if consultant and impl_dept:
            consultant.department_id = impl_dept.id
            print(f"已将 {consultant.username} 分配到 {impl_dept.name}")
        
        if intern and impl_dept:
            intern.department_id = impl_dept.id
            print(f"已将 {intern.username} 分配到 {impl_dept.name}")
        
        # 设置导师关系
        if consultant and intern:
            intern.mentor_id = consultant.id
            print(f"已设置 {consultant.username} 为 {intern.username} 的导师")
        
        # 获取项目并分配项目经理
        bank_project = Project.query.filter_by(name='银行核心系统升级').first()
        insurance_project = Project.query.filter_by(name='保险业务平台开发').first()
        erp_project = Project.query.filter_by(name='企业ERP实施').first()
        
        if bank_project and project_manager:
            bank_project.project_manager_id = project_manager.id
            bank_project.department_id = tech_dept.id if tech_dept else None
            print(f"已设置 {project_manager.username} 为 {bank_project.name} 的项目经理")
        
        if insurance_project and project_manager:
            insurance_project.project_manager_id = project_manager.id
            insurance_project.department_id = tech_dept.id if tech_dept else None
            print(f"已设置 {project_manager.username} 为 {insurance_project.name} 的项目经理")
        
        if erp_project and project_manager:
            erp_project.project_manager_id = project_manager.id
            erp_project.department_id = tech_dept.id if tech_dept else None
            print(f"已设置 {project_manager.username} 为 {erp_project.name} 的项目经理")
        
        # 提交更改
        db.session.commit()
        print("用户分配修复完成！")

if __name__ == '__main__':
    fix_user_assignments()