from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from .. import db
from ..models import DailyReport, Attachment, Project, User
from ..forms import DailyReportForm, SubmitDraftForm
from ..permissions import get_user_manageable_projects
from werkzeug.utils import secure_filename
from datetime import datetime
import os

bp = Blueprint('daily', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx', 'txt', 'zip'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@bp.route('/submit_daily', methods=['GET', 'POST'])
@login_required
def submit_daily():
    form = DailyReportForm()
    
    # 获取用户参与的项目列表（用于日报提交）
    from ..permissions import get_user_participating_projects
    projects = get_user_participating_projects(current_user)
    
    # 如果是实习生，优先显示自己参与的项目，如果没有则显示导师负责的项目
    if current_user.role == '实习生':
        # 获取实习生作为成员参与的项目
        intern_projects = Project.query.filter(
            Project.members.any(id=current_user.id),
            (Project.deleted == False) | (Project.deleted.is_(None))
        ).all()
        
        # 如果实习生有参与的项目，使用这些项目
        if intern_projects:
            projects = intern_projects
        # 如果实习生有导师，也添加导师负责的项目
        elif current_user.mentor:
            mentor_projects = Project.query.filter_by(project_manager_id=current_user.mentor.id).filter(
                (Project.deleted == False) | (Project.deleted.is_(None))
            ).all()
            # 也检查manager_id字段
            mentor_manager_projects = Project.query.filter_by(manager_id=current_user.mentor.id).filter(
                (Project.deleted == False) | (Project.deleted.is_(None))
            ).all()
            
            # 合并导师的项目，避免重复
            mentor_project_ids = {p.id for p in mentor_projects + mentor_manager_projects}
            projects = mentor_projects + [p for p in mentor_manager_projects if p.id not in mentor_project_ids]
    
    # 设置表单选项
    form.project_id.choices = [(p.id, p.name) for p in projects]
    
    # 获取用户管理的项目信息（用于显示项目统计）
    managed_projects = []
    project_members_count = 0
    
    if current_user.role in ['项目经理', '项目群经理']:
        managed_projects = get_user_manageable_projects(current_user)
        # 计算项目成员总数
        for project in managed_projects:
            project_members_count += len(project.members)
    
    if form.validate_on_submit():
        date = form.date.data
        action = request.form.get('action')  # 获取操作类型：submit 或 save
        
        # 如果是提交操作，检查content是否为空
        if action == 'submit':
            content = form.content.data or ''
            # 移除HTML标签检查纯文本内容
            import re
            text_content = re.sub('<[^<]+?>', '', content).strip()
            if not text_content:
                flash('提交日报时，今日工作内容不能为空')
                return render_template('submit_daily.html', 
                                     form=form, 
                                     projects=projects,
                                     managed_projects=managed_projects,
                                     project_members_count=project_members_count)
        
        # 检查是否已有日报记录（包括草稿和已提交的）
        existing = DailyReport.query.filter_by(user_id=current_user.id, date=date).first()
        
        if existing and existing.status != 'draft':
            flash('当天日报已提交，不能重复提交')
            return render_template('submit_daily.html', 
                                 form=form, 
                                 projects=projects,
                                 managed_projects=managed_projects,
                                 project_members_count=project_members_count)
        
        # 如果是草稿且已存在，更新现有记录
        if existing and existing.status == 'draft':
            report = existing
        else:
            # 创建新日报记录
            report = DailyReport(
                user_id=current_user.id,
                project_id=form.project_id.data,
                date=date,
                content=form.content.data,
                summary=form.summary.data,
                plan=form.plan.data
            )
            db.session.add(report)
            db.session.flush()
        
        # 更新日报内容
        report.project_id = form.project_id.data
        report.content = form.content.data
        report.summary = form.summary.data
        report.plan = form.plan.data
        
        # 根据操作类型设置状态
        if action == 'submit':
            report.status = 'pending'
            flash('日报提交成功')
        else:  # save
            report.status = 'draft'
            flash('日报保存成功')

        # 处理附件
        files = request.files.getlist('attachments')
        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                att = Attachment(report_id=report.id, filename=filename, path=f'/static/uploads/{filename}')
                db.session.add(att)

        db.session.commit()
        return redirect(url_for('main.daily.my_reports'))

    # 设置默认日期为今天
    if not form.date.data:
        form.date.data = datetime.today().date()
    
    return render_template('submit_daily.html', 
                         form=form, 
                         projects=projects,
                         managed_projects=managed_projects,
                         project_members_count=project_members_count,
                         today=datetime.today().strftime('%Y-%m-%d'))

@bp.route('/my_reports')
@login_required
def my_reports():
    reports = DailyReport.query.filter_by(user_id=current_user.id).order_by(DailyReport.date.desc()).all()
    submit_draft_form = SubmitDraftForm()
    return render_template('my_reports.html', reports=reports, submit_draft_form=submit_draft_form)

@bp.route('/report/<int:report_id>')
@login_required
def view_report_detail(report_id):
    from ..permissions import can_view_report
    
    if not can_view_report(current_user, report_id):
        flash('无权限查看')
        return redirect(url_for('main.common.dashboard'))
    
    report = DailyReport.query.get_or_404(report_id)
    return render_template('report_detail.html', report=report)

@bp.route('/comment/<int:report_id>', methods=['POST'])
@login_required
def add_comment(report_id):
    from ..permissions import can_view_report
    
    if not can_view_report(current_user, report_id):
        flash('无权限评论')
        return redirect(url_for('main.common.dashboard'))
    
    content = request.form['content']
    if content.strip():
        from ..models import Comment
        comment = Comment(report_id=report_id, user_id=current_user.id, content=content)
        db.session.add(comment)
        db.session.commit()
        flash('评论成功')
    return redirect(url_for('main.daily.view_report_detail', report_id=report_id))

@bp.route('/edit_report/<int:report_id>', methods=['GET', 'POST'])
@login_required
def edit_report(report_id):
    report = DailyReport.query.get_or_404(report_id)
    
    # 检查权限：只能编辑自己的日报，且必须是草稿或已驳回状态
    if report.user_id != current_user.id or report.status not in ['draft', 'rejected']:
        flash('无权限编辑此日报')
        return redirect(url_for('main.daily.my_reports'))
    
    form = DailyReportForm(obj=report)
    
    # 获取用户可管理的项目列表
    projects = get_user_manageable_projects(current_user)
    
    # 如果是实习生，只能选择导师负责的项目
    if current_user.role == '实习生' and current_user.mentor:
        mentor_projects = Project.query.filter_by(project_manager_id=current_user.mentor.id).all()
        projects = [p for p in projects if p in mentor_projects]
    
    # 设置表单选项
    form.project_id.choices = [(p.id, p.name) for p in projects]
    
    if form.validate_on_submit():
        action = request.form.get('action')  # 获取操作类型：submit 或 save
        
        # 更新日报内容
        report.project_id = form.project_id.data
        report.content = form.content.data
        report.summary = form.summary.data
        report.plan = form.plan.data
        
        # 根据操作类型设置状态
        if action == 'submit' and report.status in ['draft', 'rejected']:
            # 如果是重新提交被驳回的日报，清除所有审批和驳回记录
            if report.status == 'rejected':
                # 清除所有审批记录
                report.mentor_approved_at = None
                report.mentor_approval_notes = None
                report.mentor_rejected_at = None
                report.mentor_rejected_by = None
                
                report.pm_approved_at = None
                report.pm_approval_notes = None
                report.pm_rejected_at = None
                report.pm_rejected_by = None
                
                report.ppm_approved_at = None
                report.ppm_approval_notes = None
                report.ppm_rejected_at = None
                report.ppm_rejected_by = None
                
                report.pgm_approved_at = None
                report.pgm_approval_notes = None
                report.pgm_rejected_at = None
                report.pgm_rejected_by = None
                
                report.id_approved_at = None
                report.id_approval_notes = None
                report.id_rejected_at = None
                report.id_rejected_by = None
                
                report.final_approved_at = None
                report.final_approval_notes = None
                report.final_rejected_at = None
                report.final_rejected_by = None
                
                flash('日报已重新提交，之前的审批记录已清除')
            else:
                flash('日报提交成功')
            report.status = 'pending'
        else:  # save 或编辑已驳回的日报
            if report.status == 'draft':
                flash('日报保存成功')
            else:  # rejected
                flash('日报更新成功，请修改后重新提交')
        
        # 处理附件
        files = request.files.getlist('attachments')
        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                att = Attachment(report_id=report.id, filename=filename, path=f'/static/uploads/{filename}')
                db.session.add(att)
        
        db.session.commit()
        return redirect(url_for('main.daily.my_reports'))
    
    return render_template('edit_daily.html', form=form, report=report)

@bp.route('/submit_draft/<int:report_id>', methods=['POST'])
@login_required
def submit_draft(report_id):
    form = SubmitDraftForm()
    if not form.validate_on_submit():
        flash('表单验证失败')
        return redirect(url_for('main.daily.my_reports'))
        
    report = DailyReport.query.get_or_404(report_id)
    
    # 检查权限：只能提交自己的草稿
    if report.user_id != current_user.id or report.status != 'draft':
        flash('无权限提交此日报')
        return redirect(url_for('main.daily.my_reports'))
    
    # 将状态改为待审核
    report.status = 'pending'
    db.session.commit()
    
    flash('日报提交成功')
    return redirect(url_for('main.daily.my_reports'))

@bp.route('/delete_attachment/<int:attachment_id>', methods=['POST'])
@login_required
def delete_attachment(attachment_id):
    attachment = Attachment.query.get_or_404(attachment_id)
    report = DailyReport.query.get_or_404(attachment.report_id)
    
    # 检查权限：只能删除自己的日报附件，且必须是待审核状态
    if report.user_id != current_user.id or report.status not in ['pending']:
        flash('无权限删除此附件')
        return redirect(url_for('main.daily.my_reports'))
    
    # 删除文件
    import os
    file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], attachment.filename)
    if os.path.exists(file_path):
        os.remove(file_path)
    
    # 删除数据库记录
    db.session.delete(attachment)
    db.session.commit()
    flash('附件删除成功')
    
    return redirect(url_for('main.daily.edit_report', report_id=report.id))

@bp.route('/search_reports')
@login_required
def search_reports():
    """日报查询功能，只有部门负责人和超级管理员可以访问"""
    # 检查权限：只有部门负责人和超级管理员可以访问
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.common.dashboard'))
    
    # 获取查询参数
    department_id = request.args.get('department_id', type=int)
    project_id = request.args.get('project_id', type=int)
    user_name = request.args.get('user_name', '').strip()
    date_filter = request.args.get('date_filter', '')  # 日期筛选类型：single, range, all
    start_date = request.args.get('start_date', '')  # 开始日期
    end_date = request.args.get('end_date', '')  # 结束日期
    
    # 获取可查询的部门列表
    from ..permissions import get_user_manageable_departments
    departments = get_user_manageable_departments(current_user)
    
    # 获取可查询的项目列表
    from ..permissions import get_user_manageable_projects
    projects = get_user_manageable_projects(current_user)
    
    # 构建查询
    query = DailyReport.query
    
    # 根据用户角色过滤日报
    if current_user.role == '超级管理员':
        # 超级管理员可以查看所有日报
        pass
    elif current_user.role == '部门经理':
        # 部门经理只能查看所负责部门及下属部门的日报
        from ..permissions import get_department_and_children_ids
        department_ids = get_department_and_children_ids(current_user.department_id)
        query = query.join(DailyReport.user).filter(User.department_id.in_(department_ids))
    elif current_user.role == '行业总监':
        # 行业总监可以查看其负责部门内的所有日报
        from ..permissions import get_department_and_children_ids
        department_ids = get_department_and_children_ids(current_user.department_id)
        query = query.join(DailyReport.user).filter(User.department_id.in_(department_ids))
    
    # 应用查询条件
    if department_id:
        query = query.join(DailyReport.user).filter(User.department_id == department_id)
    
    if project_id:
        query = query.filter(DailyReport.project_id == project_id)
    
    if user_name:
        query = query.join(DailyReport.user).filter(User.real_name.contains(user_name))
    
    # 应用日期筛选
    if date_filter == 'single' and start_date:
        # 单个日期筛选
        query = query.filter(DailyReport.date == start_date)
    elif date_filter == 'range' and start_date and end_date:
        # 日期范围筛选
        query = query.filter(DailyReport.date.between(start_date, end_date))
    
    # 按日期倒序排列
    reports = query.order_by(DailyReport.date.desc()).all()
    
    return render_template('search_reports.html', 
                         reports=reports, 
                         departments=departments,
                         projects=projects,
                         department_id=department_id,
                         project_id=project_id,
                         user_name=user_name,
                         date_filter=date_filter,
                         start_date=start_date,
                         end_date=end_date)