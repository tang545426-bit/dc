from functools import wraps
from flask import flash, redirect, url_for
from flask_login import current_user
from .models import User, Project, DailyReport, Department

def role_required(*roles):
    """装饰器：检查用户是否具有指定的角色之一"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('请先登录')
                return redirect(url_for('main.auth.login'))
            
            if current_user.role not in roles:
                flash('权限不足')
                return redirect(url_for('main.common.dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def admin_required(f):
    """装饰器：检查用户是否为超级管理员"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('请先登录')
            return redirect(url_for('main.auth.login'))
        
        if current_user.role != '超级管理员':
            flash('权限不足')
            return redirect(url_for('main.common.dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function

def department_manager_required(f):
    """装饰器：检查用户是否为部门经理"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('请先登录')
            return redirect(url_for('main.auth.login'))
        
        if current_user.role not in ['超级管理员', '部门经理']:
            flash('权限不足')
            return redirect(url_for('main.common.dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function

def industry_director_required(f):
    """装饰器：检查用户是否为行业总监"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('请先登录')
            return redirect(url_for('main.auth.login'))
        
        if current_user.role not in ['超级管理员', '行业总监']:
            flash('权限不足')
            return redirect(url_for('main.common.dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function

def project_manager_required(f):
    """装饰器：检查用户是否为项目经理"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('请先登录')
            return redirect(url_for('main.auth.login'))
        
        if current_user.role not in ['超级管理员', '项目群经理', '项目经理']:
            flash('权限不足')
            return redirect(url_for('main.common.dashboard'))
        
        return f(*args, **kwargs)
    return decorated_function

def can_manage_department(user, department_id):
    """检查用户是否可以管理指定部门"""
    if user.role == '超级管理员':
        return True
    
    if user.role == '部门经理':
        # 获取当前部门及其所有下级部门
        manageable_department_ids = get_department_and_children_ids(user.department_id)
        return department_id in manageable_department_ids
    
    return False

def can_manage_industry(user, industry):
    """检查用户是否可以管理指定行业"""
    if user.role == '超级管理员':
        return True
    
    if user.role == '行业总监' and user.industry == industry:
        return True
    
    return False

def can_manage_project(user, project_id):
    """检查用户是否可以管理指定项目"""
    if user.role == '超级管理员':
        return True
    
    project = Project.query.get(project_id)
    if not project:
        return False
    
    if user.role == '部门经理':
        # 获取当前部门及其所有下级部门
        manageable_department_ids = get_department_and_children_ids(user.department_id)
        return project.department_id in manageable_department_ids
    
    if user.role == '行业总监' and user.industry == project.industry:
        return True
    
    if user.role == '项目群经理' and project.project_group_manager_id == user.id:
        return True
    
    if user.role == '项目经理' and project.project_manager_id == user.id:
        return True
    
    return False

def can_view_report(user, report_id):
    """检查用户是否可以查看指定日报"""
    report = DailyReport.query.get(report_id)
    if not report:
        return False
    
    # 用户可以查看自己的日报
    if report.user_id == user.id:
        return True
    
    # 超级管理员可以查看所有日报
    if user.role == '超级管理员':
        return True
    
    # 部门经理可以查看部门内所有人员的日报
    if user.role == '部门经理':
        report_user = User.query.get(report.user_id)
        if report_user:
            # 获取当前部门及其所有下级部门
            department_ids = get_department_and_children_ids(user.department_id)
            if report_user.department_id in department_ids:
                return True
    
    # 行业总监可以查看行业内所有人员的日报
    if user.role == '行业总监' and report.project:
        if report.project.industry == user.industry:
            return True
    
    # 项目群经理和项目经理可以查看项目内所有人员的日报
    if user.role in ['项目群经理', '项目经理'] and report.project:
        # 检查用户是否是项目经理或项目群经理
        if (report.project.project_manager_id == user.id or 
            report.project.project_group_manager_id == user.id):
            return True
        
        # 检查用户是否是项目成员
        if user in report.project.members:
            return True
    
    return False

def can_approve_report(user, report_id, approval_step):
    """检查用户是否可以在指定步骤审批日报"""
    report = DailyReport.query.get(report_id)
    if not report:
        return False
    
    # 超级管理员、部门经理和行业总监可以直接审批通过
    if user.role in ['超级管理员', '部门经理', '行业总监']:
        return can_view_report(user, report_id)
    
    # 超级管理员自审批
    if approval_step == 'self':
        if user.role == '超级管理员' and report.user_id == user.id:
            return True
    
    # 实习生提交的日报，导师先行审批
    if approval_step == 'mentor':
        if report.user.role == '实习生':
            mentor = User.query.get(report.user.mentor_id)
            return mentor and mentor.id == user.id
    
    # 项目经理审批
    if approval_step == 'pm':
        if report.project and report.project.project_manager_id == user.id:
            # 检查前置审批是否已完成
            if report.user.role == '实习生' and not report.mentor_approved_at:
                return False
            return True
    
    # 父项目项目经理审批
    if approval_step == 'ppm':
        if report.project and report.project.parent and report.project.parent.project_manager_id == user.id:
            # 检查前置审批是否已完成
            if not report.pm_approved_at:
                return False
            return True
    
    # 项目群经理审批
    if approval_step == 'pgm':
        if report.project and report.project.project_group_manager_id == user.id:
            # 检查前置审批是否已完成
            if not report.pm_approved_at:
                return False
            return True
    
    # 行业总监审批
    if approval_step == 'id':
        if user.role == '行业总监' and report.project and report.project.industry == user.industry:
            # 检查前置审批是否已完成
            if not report.pgm_approved_at:
                return False
            return True
    
    return False

def get_department_and_children_ids(department_id):
    """获取部门及其所有下级部门的ID列表"""
    department_ids = [department_id]
    
    # 递归获取所有下级部门
    def get_children_ids(parent_id):
        children = Department.query.filter_by(parent_id=parent_id).all()
        for child in children:
            department_ids.append(child.id)
            get_children_ids(child.id)
    
    get_children_ids(department_id)
    return department_ids

def get_user_manageable_users(user):
    """获取用户可管理的用户列表"""
    if user.role == '超级管理员':
        return User.query.filter_by(deleted=False).all()
    
    if user.role == '部门经理':
        # 获取当前部门及其所有下级部门
        department_ids = get_department_and_children_ids(user.department_id)
        return User.query.filter(User.department_id.in_(department_ids), User.deleted == False).all()
    
    return []

def get_user_manageable_departments(user):
    """获取用户可管理的部门列表"""
    if user.role == '超级管理员':
        return Department.query.all()
    
    if user.role == '部门经理':
        # 获取当前部门及其所有下级部门
        department_ids = get_department_and_children_ids(user.department_id)
        return Department.query.filter(Department.id.in_(department_ids)).all()
    
    return []

def get_user_manageable_projects(user):
    """获取用户可管理的项目列表"""
    if user.role == '超级管理员':
        return Project.query.filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
    
    if user.role == '部门经理':
        # 获取当前部门及其所有下级部门
        department_ids = get_department_and_children_ids(user.department_id)
        return Project.query.filter(Project.department_id.in_(department_ids)).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
    
    if user.role == '行业总监':
        return Project.query.filter_by(industry=user.industry).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
    
    if user.role == '项目群经理':
        return Project.query.filter_by(project_group_manager_id=user.id).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
    
    if user.role == '项目经理':
        # 同时检查project_manager_id和manager_id字段
        projects_pm = Project.query.filter_by(project_manager_id=user.id).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
        projects_manager = Project.query.filter_by(manager_id=user.id).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
        
        # 合并结果，避免重复
        project_ids = {p.id for p in projects_pm}
        projects = projects_pm + [p for p in projects_manager if p.id not in project_ids]
        return projects
    
    return []

def get_user_participating_projects(user):
    """获取用户参与的项目列表（用于日报提交）"""
    # 获取用户作为项目成员的所有项目
    projects = Project.query.filter(
        Project.members.any(id=user.id),
        (Project.deleted == False) | (Project.deleted.is_(None))
    ).all()
    
    # 如果用户是项目经理，添加他们管理的项目
    if user.role == '项目经理':
        # 检查project_manager_id和manager_id两个字段
        managed_projects_pm = Project.query.filter_by(
            project_manager_id=user.id
        ).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
        
        managed_projects_manager = Project.query.filter_by(
            manager_id=user.id
        ).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
        
        # 合并项目列表，避免重复
        managed_project_ids = {p.id for p in managed_projects_pm + managed_projects_manager}
        projects = [p for p in projects if p.id not in managed_project_ids] + managed_projects_pm + managed_projects_manager
    
    # 如果用户是项目群经理，添加他们管理的项目
    if user.role == '项目群经理':
        managed_projects = Project.query.filter_by(
            project_group_manager_id=user.id
        ).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
        # 合并项目列表，避免重复
        managed_project_ids = {p.id for p in managed_projects}
        projects = [p for p in projects if p.id not in managed_project_ids] + managed_projects
    
    # 对于其他角色（如实施顾问），也检查他们是否被分配为项目经理
    if user.role not in ['项目经理', '项目群经理']:
        # 检查project_manager_id和manager_id两个字段
        managed_projects_pm = Project.query.filter_by(
            project_manager_id=user.id
        ).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
        
        managed_projects_manager = Project.query.filter_by(
            manager_id=user.id
        ).filter((Project.deleted == False) | (Project.deleted.is_(None))).all()
        
        # 合并项目列表，避免重复
        managed_project_ids = {p.id for p in managed_projects_pm + managed_projects_manager}
        projects = [p for p in projects if p.id not in managed_project_ids] + managed_projects_pm + managed_projects_manager
    
    return projects

def get_user_viewable_reports(user):
    """获取用户可查看的日报列表"""
    # 超级管理员可以查看所有日报
    if user.role == '超级管理员':
        return DailyReport.query.all()
    
    # 部门经理可以查看部门内所有人员的日报
    if user.role == '部门经理':
        return DailyReport.query.join(User, DailyReport.user_id == User.id).filter(User.department_id == user.department_id).all()
    
    # 行业总监可以查看行业内所有人员的日报
    if user.role == '行业总监':
        return DailyReport.query.join(Project).filter(Project.industry == user.industry).all()
    
    # 项目群经理和项目经理可以查看项目内所有人员的日报
    if user.role in ['项目群经理', '项目经理']:
        if user.role == '项目群经理':
            projects = Project.query.filter_by(project_group_manager_id=user.id).all()
        else:
            projects = Project.query.filter_by(project_manager_id=user.id).all()
        
        project_ids = [p.id for p in projects]
        return DailyReport.query.filter(DailyReport.project_id.in_(project_ids)).all()
    
    # 其他用户只能查看自己的日报
    return DailyReport.query.filter_by(user_id=user.id).all()