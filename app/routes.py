from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory, current_app
from flask_login import login_required, current_user, login_user, logout_user
from . import db
from .models import User, DailyReport, Comment, Attachment, Department
from .forms import LoginForm, RegisterForm
from .utils import generate_weekly_report
from werkzeug.utils import secure_filename
from datetime import datetime
import os

bp = Blueprint('routes', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx', 'txt', 'zip'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.is_active and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for('routes.dashboard'))
        flash('用户名、密码错误或账号已停用')
    return render_template('login.html', form=form)

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated and current_user.role != 'admin':
        return redirect(url_for('routes.dashboard'))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('用户名已存在')
        else:
            user = User(username=form.username.data, role=form.role.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash('注册成功')
            return redirect(url_for('routes.login'))
    return render_template('register.html', form=form)

@bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('routes.login'))

@bp.route('/')
@login_required
def dashboard():
    from datetime import date, timedelta
    from .permissions import get_user_viewable_reports, get_user_manageable_projects
    
    # 初始化默认值
    today_reports_count = 0
    pending_reports_count = 0
    week_reports_count = 0
    projects_count = 0
    
    try:
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        
        # 根据用户角色获取可查看的日报
        viewable_reports = get_user_viewable_reports(current_user)
        
        # 查询统计数据
        today_reports_count = len([r for r in viewable_reports if r.date == today])
        pending_reports_count = len([r for r in viewable_reports if r.status == 'pending'])
        week_reports_count = len([r for r in viewable_reports if r.date >= week_start and r.date <= week_end])
        
        # 查询项目数量
        projects = get_user_manageable_projects(current_user)
        projects_count = len(projects)
    except Exception as e:
        # 如果出现任何异常，保持默认值0
        print(f"Dashboard data query error: {e}")
    
    return render_template('dashboard.html', 
                          today_reports_count=today_reports_count,
                          pending_reports_count=pending_reports_count,
                          week_reports_count=week_reports_count,
                          projects_count=projects_count)

@bp.route('/submit_daily', methods=['GET', 'POST'])
@login_required
def submit_daily():
    if request.method == 'POST':
        content = request.form['content']
        summary = request.form['summary']
        plan = request.form['plan']
        date_str = request.form['date']
        date = datetime.strptime(date_str, '%Y-%m-%d').date()

        existing = DailyReport.query.filter_by(user_id=current_user.id, date=date).first()
        if existing:
            flash('当天日报已提交，不能重复提交')
            return redirect(url_for('routes.submit_daily'))

        report = DailyReport(user_id=current_user.id, date=date, content=content, summary=summary, plan=plan)
        db.session.add(report)
        db.session.flush()

        files = request.files.getlist('files')
        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                att = Attachment(report_id=report.id, filename=filename, path=f'/static/uploads/{filename}')
                db.session.add(att)

        db.session.commit()
        flash('日报提交成功')
        return redirect(url_for('routes.dashboard'))

    today = datetime.today().strftime('%Y-%m-%d')
    return render_template('submit_daily.html', today=today)

@bp.route('/my_reports')
@login_required
def my_reports():
    reports = DailyReport.query.filter_by(user_id=current_user.id).order_by(DailyReport.date.desc()).all()
    return render_template('my_reports.html', reports=reports)

@bp.route('/view_reports')
@login_required
def view_reports():
    if current_user.role not in ['leader', 'admin']:
        flash('权限不足')
        return redirect(url_for('routes.dashboard'))

    query = DailyReport.query.join(User)
    username = request.args.get('username')
    department_id = request.args.get('department_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    if username:
        query = query.filter(User.username.ilike(f'%{username}%'))
    if department_id:
        query = query.filter(User.department_id == department_id)
    if start_date:
        query = query.filter(DailyReport.date >= start_date)
    if end_date:
        query = query.filter(DailyReport.date <= end_date)

    reports = query.order_by(DailyReport.date.desc()).all()
    users = User.query.all()
    departments = Department.query.all()
    return render_template('view_reports.html', reports=reports, users=users, departments=departments)

@bp.route('/report/<int:report_id>')
@login_required
def view_report_detail(report_id):
    report = DailyReport.query.get_or_404(report_id)
    if current_user.role == 'employee' and report.user_id != current_user.id:
        if current_user.role not in ['leader', 'admin']:
            flash('无权限查看')
            return redirect(url_for('routes.dashboard'))
    return render_template('report_detail.html', report=report)

@bp.route('/comment/<int:report_id>', methods=['POST'])
@login_required
def add_comment(report_id):
    content = request.form['content']
    if content.strip():
        comment = Comment(report_id=report_id, user_id=current_user.id, content=content)
        db.session.add(comment)
        db.session.commit()
        flash('评论成功')
    return redirect(url_for('routes.view_report_detail', report_id=report_id))

@bp.route('/approve/<int:report_id>')
@login_required
def approve_report(report_id):
    if current_user.role not in ['leader', 'admin']:
        flash('无权限')
        return redirect(url_for('routes.dashboard'))
    report = DailyReport.query.get_or_404(report_id)
    report.status = 'approved'
    db.session.commit()
    flash('已审批通过')
    return redirect(url_for('routes.view_report_detail', report_id=report_id))

@bp.route('/reject/<int:report_id>')
@login_required
def reject_report(report_id):
    if current_user.role not in ['leader', 'admin']:
        flash('无权限')
        return redirect(url_for('routes.dashboard'))
    report = DailyReport.query.get_or_404(report_id)
    report.status = 'rejected'
    db.session.commit()
    flash('已驳回')
    return redirect(url_for('routes.view_report_detail', report_id=report_id))

@bp.route('/weekly/<int:user_id>/<int:year>/<int:week>')
@login_required
def weekly_report(user_id, year, week):
    content = generate_weekly_report(user_id, year, week)
    user = User.query.get_or_404(user_id)
    return render_template('weekly_report.html', content=content, user=user, year=year, week=week)

@bp.route('/stats')
@login_required
def stats():
    if current_user.role not in ['leader', 'admin']:
        return redirect(url_for('routes.dashboard'))
    from datetime import date, timedelta
    today = date.today()
    dates = [(today - timedelta(days=i)) for i in range(7)]
    stats_list = []
    total_users = User.query.filter(User.is_active == True).count()
    for d in dates:
        count = DailyReport.query.filter_by(date=d).count()
        stats_list.append({'date': d, 'submitted': count, 'total': total_users})
    return render_template('stats.html', stats=stats_list)

# ==================== 用户管理模块 ====================

@bp.route('/admin/users')
@login_required
def user_management():
    if current_user.role != 'admin':
        flash('权限不足')
        return redirect(url_for('routes.dashboard'))

    query = User.query
    username = request.args.get('username')
    department_id = request.args.get('department_id')
    role = request.args.get('role')
    status = request.args.get('status')

    if username:
        query = query.filter(User.username.ilike(f'%{username}%'))
    if department_id:
        query = query.filter(User.department_id == department_id)
    if role:
        query = query.filter(User.role == role)
    if status is not None:
        query = query.filter(User.is_active == (status == 'active'))

    users = query.all()
    departments = Department.query.all()
    roles = ['employee', 'leader', 'admin', '部门经理', '行业总监', '项目经理', '实施顾问']
    return render_template('admin_users.html', users=users, departments=departments, roles=roles,
                           search_params=request.args)

@bp.route('/admin/user/add', methods=['POST'])
@login_required
def add_user():
    if current_user.role != 'admin':
        flash('权限不足')
        return redirect(url_for('routes.dashboard'))

    username = request.form['username'].strip()
    password = request.form['password']
    role = request.form['role']
    department_id = request.form.get('department_id') or None

    if User.query.filter_by(username=username).first():
        flash('用户名已存在')
    else:
        user = User(username=username, role=role, department_id=department_id, is_active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('用户添加成功')
    return redirect(url_for('routes.user_management'))

@bp.route('/admin/user/toggle/<int:user_id>')
@login_required
def toggle_user(user_id):
    if current_user.role != 'admin':
        flash('权限不足')
        return redirect(url_for('routes.dashboard'))
    
    user = User.query.get_or_404(user_id)
    if user.role == 'admin':
        flash('不能停用超级管理员账号')
    else:
        user.is_active = not user.is_active
        db.session.commit()
        flash(f'用户已{"启用" if user.is_active else "停用"}')
    return redirect(url_for('routes.user_management'))

# ==================== 部门管理模块 ====================

@bp.route('/admin/departments')
@login_required
def department_management():
    if current_user.role != 'admin':
        flash('权限不足')
        return redirect(url_for('routes.dashboard'))

    departments = Department.query.order_by(Department.parent_id.nulls_first(), Department.id).all()
    users = User.query.all()
    return render_template('admin_departments.html', departments=departments, users=users)

@bp.route('/admin/department/add', methods=['POST'])
@login_required
def add_department():
    if current_user.role != 'admin':
        flash('权限不足')
        return redirect(url_for('routes.dashboard'))

    name = request.form['name'].strip()
    parent_id = request.form.get('parent_id') or None
    manager_id = request.form.get('manager_id') or None

    if not name:
        flash('部门名称不能为空')
    else:
        dept = Department(name=name, parent_id=parent_id, manager_id=manager_id)
        db.session.add(dept)
        db.session.commit()
        flash('部门添加成功')
    return redirect(url_for('routes.department_management'))

@bp.route('/admin/department/edit/<int:dept_id>', methods=['POST'])
@login_required
def edit_department(dept_id):
    if current_user.role != 'admin':
        flash('权限不足')
        return redirect(url_for('routes.dashboard'))

    dept = Department.query.get_or_404(dept_id)
    name = request.form['name'].strip()
    manager_id = request.form.get('manager_id') or None

    if not name:
        flash('部门名称不能为空')
    else:
        dept.name = name
        dept.manager_id = manager_id
        db.session.commit()
        flash('部门修改成功')
    return redirect(url_for('routes.department_management'))

@bp.route('/admin/department/delete/<int:dept_id>')
@login_required
def delete_department(dept_id):
    if current_user.role != 'admin':
        flash('权限不足')
        return redirect(url_for('routes.dashboard'))

    dept = Department.query.get_or_404(dept_id)
    if dept.children or dept.users:
        flash('该部门下有子部门或用户，不能删除')
    else:
        db.session.delete(dept)
        db.session.commit()
        flash('部门删除成功')
    return redirect(url_for('routes.department_management'))