from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from datetime import date, timedelta
from ..models import User, Project, DailyReport, Department
from ..permissions import get_user_viewable_reports, get_user_manageable_projects

bp = Blueprint('common', __name__)

@bp.route('/')
@login_required
def dashboard():
    # 初始化默认值
    today_reports_count = 0
    pending_reports_count = 0
    week_reports_count = 0
    
    try:
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        
        # 获取当前用户自己提交的日报
        user_reports = DailyReport.query.filter_by(user_id=current_user.id).all()
        
        # 查询统计数据 - 基于用户自己提交的日报
        today_reports_count = len([r for r in user_reports if r.date == today])
        pending_reports_count = len([r for r in user_reports if r.status == 'pending'])
        week_reports_count = len([r for r in user_reports if r.date >= week_start and r.date <= week_end])
        
        # 获取用户可管理的项目列表
        user_projects = get_user_manageable_projects(current_user)
        
        # 获取所有项目经理，用于筛选
        project_managers = User.query.filter_by(role='项目经理').all()
        
        # 获取所有项目群经理，用于筛选
        project_group_managers = User.query.filter_by(role='项目群经理').all()
        
        # 获取所有部门，用于筛选
        departments = []
        if current_user.role == '超级管理员':
            departments = Department.query.all()
        elif current_user.role == '部门经理':
            departments = Department.query.filter_by(id=current_user.department_id).all()
        
    except Exception as e:
        # 如果出现任何异常，保持默认值
        user_projects = []
        project_managers = []
        project_group_managers = []
        departments = []
        import traceback
        print(f"Dashboard data query error for user {current_user.username}: {e}")
        print(f"Full traceback: {traceback.format_exc()}")
    
    return render_template('dashboard.html', 
                          today_reports_count=today_reports_count,
                          pending_reports_count=pending_reports_count,
                          week_reports_count=week_reports_count,
                          user_projects=user_projects,
                          project_managers=project_managers,
                          project_group_managers=project_group_managers,
                          departments=departments)