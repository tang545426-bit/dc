from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from .. import db
from ..models import User, Project, DailyReport
from ..forms import ApprovalForm
from ..permissions import can_approve_report, can_view_report, get_user_viewable_reports
from datetime import datetime

bp = Blueprint('approval', __name__, url_prefix='/approval')

def get_approval_step(user, report_id):
    """确定当前用户对指定日报的审批步骤"""
    report = DailyReport.query.get(report_id)
    if not report:
        return None
    
    if user.role in ['超级管理员', '部门经理', '行业总监']:
        return 'final'
    elif user.role == '超级管理员' and report.user.id == user.id:
        # 超级管理员自审批
        return 'self'
    elif report.user.role == '实习生' and not report.mentor_approved_at:
        if user.id == report.user.mentor_id:
            return 'mentor'
    elif not report.pm_approved_at:
        # 实习生的日报需要先经过导师审批
        if report.user.role != '实习生' or report.mentor_approved_at:
            if report.project and report.project.project_manager_id == user.id:
                return 'pm'
    elif not report.ppm_approved_at and report.project and report.project.parent and report.project.parent.project_manager:
        # 父项目项目经理审批步骤
        if report.project.parent.project_manager_id == user.id:
            return 'ppm'
    elif not report.pgm_approved_at:
        if report.project and report.project.project_group_manager_id == user.id:
            return 'pgm'
    elif not report.id_approved_at:
        if user.role == '行业总监' and report.project and report.project.industry == user.industry:
            return 'id'
    
    return None

@bp.route('/')
@login_required
def approval_list():
    """待审批日报列表"""
    from datetime import date, timedelta
    
    # 获取过滤参数
    project_id = request.args.get('project_id', type=int)
    user_name = request.args.get('user_name', '').strip()
    date_filter = request.args.get('date_filter', 'all')
    single_date = request.args.get('single_date', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    # 获取当前用户需要审批的日报
    pending_reports = []
    
    # 超级管理员、部门经理和行业总监可以直接审批所有日报
    if current_user.role in ['超级管理员', '部门经理', '行业总监']:
        reports = get_user_viewable_reports(current_user)
        pending_reports = [r for r in reports if r.status == 'pending']
    else:
        # 实习生的导师需要审批实习生的日报
        if current_user.role in ['项目经理', '实施顾问']:
            mentees = current_user.mentees
            for mentee in mentees:
                # 只获取当前需要导师审批的日报（状态为pending且未经过导师审批）
                mentee_reports = DailyReport.query.filter_by(
                    user_id=mentee.id, 
                    status='pending',
                    mentor_approved_at=None
                ).all()
                pending_reports.extend(mentee_reports)
        
        # 项目经理需要审批项目成员的日报
        if current_user.role == '项目经理':
            projects = Project.query.filter_by(project_manager_id=current_user.id).all()
            for project in projects:
                # 实习生的日报需要先经过导师审批
                # 非实习生的日报可以直接由项目经理审批
                project_reports = DailyReport.query.filter(
                    DailyReport.project_id == project.id,
                    DailyReport.status.in_(['pending', 'mentor_approved'])
                ).all()
                
                # 过滤出当前需要项目经理审批的日报
                for report in project_reports:
                    # 如果是实习生且导师已审批，或者不是实习生，则项目经理可以审批
                    if (report.user.role == '实习生' and report.mentor_approved_at) or report.user.role != '实习生':
                        # 确保项目经理还未审批过
                        if not report.pm_approved_at:
                            pending_reports.append(report)
        
        # 父项目项目经理需要审批子项目的日报
        if current_user.role == '项目经理':
            # 获取当前用户作为项目经理的所有项目
            managed_projects = Project.query.filter_by(project_manager_id=current_user.id).all()
            for project in managed_projects:
                # 获取该项目的所有子项目
                child_projects = Project.query.filter_by(parent_id=project.id).all()
                for child_project in child_projects:
                    # 获取子项目中需要父项目项目经理审批的日报
                    child_reports = DailyReport.query.filter_by(
                        project_id=child_project.id, 
                        status='pm_approved',
                        ppm_approved_at=None
                    ).all()
                    pending_reports.extend(child_reports)
        
        # 项目群经理需要审批项目经理的日报
        if current_user.role == '项目群经理':
            projects = Project.query.filter_by(project_group_manager_id=current_user.id).all()
            for project in projects:
                # 只获取项目经理已审批但项目群经理还未审批的日报
                project_reports = DailyReport.query.filter_by(
                    project_id=project.id, 
                    status='pm_approved',
                    pgm_approved_at=None
                ).all()
                pending_reports.extend(project_reports)
        
        # 行业总监需要审批项目群经理的日报
        if current_user.role == '行业总监':
            projects = Project.query.filter_by(industry=current_user.industry).all()
            for project in projects:
                # 只获取项目群经理已审批但行业总监还未审批的日报
                project_reports = DailyReport.query.filter_by(
                    project_id=project.id, 
                    status='pgm_approved',
                    id_approved_at=None
                ).all()
                pending_reports.extend(project_reports)
    
    # 应用过滤条件
    if project_id:
        pending_reports = [r for r in pending_reports if r.project_id == project_id]
    
    if user_name:
        pending_reports = [r for r in pending_reports if user_name.lower() in r.user.name.lower()]
    
    # 日期过滤
    if date_filter == 'single' and single_date:
        try:
            filter_date = datetime.strptime(single_date, '%Y-%m-%d').date()
            pending_reports = [r for r in pending_reports if r.date == filter_date]
        except ValueError:
            pass  # 忽略无效日期格式
    elif date_filter == 'range' and start_date and end_date:
        try:
            filter_start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            filter_end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            pending_reports = [r for r in pending_reports if filter_start_date <= r.date <= filter_end_date]
        except ValueError:
            pass  # 忽略无效日期格式
    
    # 获取所有项目列表用于过滤
    if current_user.role in ['超级管理员', '部门经理', '行业总监']:
        projects = Project.query.all()
    elif current_user.role == '项目经理':
        # 获取当前用户管理的项目及其子项目
        managed_projects = Project.query.filter_by(project_manager_id=current_user.id).all()
        project_ids = [p.id for p in managed_projects]
        # 添加子项目
        for project in managed_projects:
            child_projects = Project.query.filter_by(parent_id=project.id).all()
            project_ids.extend([p.id for p in child_projects])
        projects = Project.query.filter(Project.id.in_(project_ids)).all()
    elif current_user.role == '项目群经理':
        projects = Project.query.filter_by(project_group_manager_id=current_user.id).all()
    else:
        projects = []
    
    # 统计数据
    today = date.today()
    today_reports = [r for r in pending_reports if r.date == today]
    
    week_start = today - timedelta(days=today.weekday())
    week_reports = [r for r in pending_reports if r.date >= week_start]
    
    overdue_date = today - timedelta(days=1)
    overdue_reports = [r for r in pending_reports if r.date < overdue_date]
    
    # 本月已审批的日报
    month_start = today.replace(day=1)
    if current_user.role in ['超级管理员', '部门经理', '行业总监']:
        month_approved = DailyReport.query.filter(
            DailyReport.final_approved_by == current_user.id,
            DailyReport.final_approved_at >= month_start
        ).all()
    elif current_user.role == '项目经理':
        month_approved = DailyReport.query.filter(
            DailyReport.pm_approved_at.isnot(None),
            DailyReport.project.has(Project.project_manager_id == current_user.id),
            DailyReport.pm_approved_at >= month_start
        ).all()
    elif current_user.role == '项目群经理':
        month_approved = DailyReport.query.filter(
            DailyReport.pgm_approved_at.isnot(None),
            DailyReport.project.has(Project.project_group_manager_id == current_user.id),
            DailyReport.pgm_approved_at >= month_start
        ).all()
    else:
        month_approved = []
    
    return render_template('approval_list.html', 
                         reports=pending_reports,
                         today=today,
                         overdue_date=overdue_date,
                         today_reports=today_reports,
                         week_reports=week_reports,
                         overdue_reports=overdue_reports,
                         month_approved=month_approved,
                         projects=projects,
                         project_id=project_id,
                         user_name=user_name,
                         date_filter=date_filter,
                         single_date=single_date,
                         start_date=start_date,
                         end_date=end_date,
                         get_approval_step=get_approval_step,
                         can_approve_report=can_approve_report)

@bp.route('/detail/<int:report_id>')
@login_required
def approval_detail(report_id):
    """审批日报详情"""
    if not can_view_report(current_user, report_id):
        flash('权限不足')
        return redirect(url_for('approval.approval_list'))
    
    report = DailyReport.query.get_or_404(report_id)
    form = ApprovalForm()
    
    # 确保加载所有相关的审批人员信息
    # 对于实习生，加载导师信息
    if report.user.role == '实习生' and report.user.mentor_id:
        pass  # mentor关系已经通过relationship自动加载
    
    # 确保项目信息及其关联的管理人员信息被加载
    if report.project:
        # 确保项目经理信息被加载
        if report.project.project_manager_id:
            pass  # project_manager关系已经通过relationship自动加载
        
        # 确保项目群经理信息被加载
        if report.project.project_group_manager_id:
            pass  # project_group_manager关系已经通过relationship自动加载
    
    # 确保最终审批人信息被加载
    if report.final_approved_by:
        pass  # final_approver关系已经通过relationship自动加载
    
    # 获取部门经理信息（用于显示可能的审批人）
    department_manager = None
    if report.user.department and report.user.department.manager:
        department_manager = report.user.department.manager
    elif report.user.department and report.user.department.parent and report.user.department.parent.manager:
        department_manager = report.user.department.parent.manager
    
    # 获取父项目项目经理信息（用于显示可能的审批人）
    parent_project_manager = None
    if report.project and report.project.parent and report.project.parent.project_manager:
        parent_project_manager = report.project.parent.project_manager
    
    # 确定当前用户可以执行的审批步骤
    approval_step = None
    if current_user.role in ['超级管理员', '部门经理', '行业总监']:
        approval_step = 'final'
    elif current_user.role == '超级管理员' and report.user.id == current_user.id:
        # 超级管理员自审批
        approval_step = 'self'
    elif report.user.role == '实习生' and not report.mentor_approved_at:
        if current_user.id == report.user.mentor_id:
            approval_step = 'mentor'
    elif not report.pm_approved_at:
        # 实习生的日报需要先经过导师审批
        if report.user.role != '实习生' or report.mentor_approved_at:
            if report.project and report.project.project_manager_id == current_user.id:
                approval_step = 'pm'
    elif not report.ppm_approved_at and report.project and report.project.parent and report.project.parent.project_manager:
        # 父项目项目经理审批步骤
        if report.project.parent.project_manager_id == current_user.id:
            approval_step = 'ppm'
    elif not report.pgm_approved_at:
        if report.project and report.project.project_group_manager_id == current_user.id:
            approval_step = 'pgm'
    elif not report.id_approved_at:
        if current_user.role == '行业总监' and report.project and report.project.industry == current_user.industry:
            approval_step = 'id'
    
    return render_template('approval_detail.html', report=report, form=form, approval_step=approval_step, 
                           department_manager=department_manager, parent_project_manager=parent_project_manager)

@bp.route('/approve/<int:report_id>/<approval_step>', methods=['POST'])
@login_required
def approve_report(report_id, approval_step):
    """审批日报"""
    if not can_approve_report(current_user, report_id, approval_step):
        flash('权限不足')
        return redirect(url_for('approval.approval_list'))
    
    report = DailyReport.query.get_or_404(report_id)
    form = ApprovalForm()
    notes = form.notes.data if form.validate_on_submit() else request.form.get('notes', '')
    
    now = datetime.utcnow()
    
    # 根据审批步骤更新相应的字段
    if approval_step == 'mentor':
        report.mentor_approved_at = now
        report.mentor_approval_notes = notes
        report.status = 'mentor_approved'
        flash('导师审批通过')
    elif approval_step == 'pm':
        report.pm_approved_at = now
        report.pm_approval_notes = notes
        # 检查是否有父项目，如果有则进入父项目项目经理审批步骤
        if report.project and report.project.parent and report.project.parent.project_manager:
            report.status = 'pm_approved'
        else:
            # 没有父项目，直接进入部门负责人审批
            report.status = 'pm_approved'
        flash('项目经理审批通过')
    elif approval_step == 'ppm':
        report.ppm_approved_at = now
        report.ppm_approval_notes = notes
        report.status = 'ppm_approved'
        flash('父项目项目经理审批通过')
    elif approval_step == 'pgm':
        report.pgm_approved_at = now
        report.pgm_approval_notes = notes
        report.status = 'pgm_approved'
        flash('项目群经理审批通过')
    elif approval_step == 'id':
        report.id_approved_at = now
        report.id_approval_notes = notes
        report.status = 'id_approved'
        flash('行业总监审批通过')
    elif approval_step == 'final':
        # 超级管理员、部门经理、行业总监的最终审批
        report.final_approved_at = now
        report.final_approved_by = current_user.id
        report.status = 'approved'
        flash('日报审批通过')
    elif approval_step == 'self':
        # 超级管理员自审批
        report.final_approved_at = now
        report.final_approved_by = current_user.id
        report.status = 'approved'
        flash('日报审批通过')
    
    db.session.commit()
    return redirect(url_for('approval.approval_list'))

@bp.route('/reject/<int:report_id>/<approval_step>', methods=['POST'])
@login_required
def reject_report(report_id, approval_step):
    """驳回日报"""
    if not can_approve_report(current_user, report_id, approval_step):
        flash('权限不足')
        return redirect(url_for('approval.approval_list'))
    
    report = DailyReport.query.get_or_404(report_id)
    form = ApprovalForm()
    notes = form.notes.data if form.validate_on_submit() else request.form.get('notes', '')
    
    # 驳回时记录驳回原因
    if approval_step == 'mentor':
        report.mentor_approval_notes = notes
        report.mentor_rejected_at = datetime.utcnow()
        report.mentor_rejected_by = current_user.id
    elif approval_step == 'pm':
        report.pm_approval_notes = notes
        report.pm_rejected_at = datetime.utcnow()
        report.pm_rejected_by = current_user.id
    elif approval_step == 'ppm':
        report.ppm_approval_notes = notes
        report.ppm_rejected_at = datetime.utcnow()
        report.ppm_rejected_by = current_user.id
    elif approval_step == 'pgm':
        report.pgm_approval_notes = notes
        report.pgm_rejected_at = datetime.utcnow()
        report.pgm_rejected_by = current_user.id
    elif approval_step == 'id':
        report.id_approval_notes = notes
        report.id_rejected_at = datetime.utcnow()
        report.id_rejected_by = current_user.id
    elif approval_step == 'final':
        # 最终审批驳回
        report.final_approval_notes = notes
        report.final_rejected_at = datetime.utcnow()
        report.final_rejected_by = current_user.id
    elif approval_step == 'self':
        # 超级管理员自审批驳回
        report.final_approval_notes = notes
        report.final_rejected_at = datetime.utcnow()
        report.final_rejected_by = current_user.id
    
    # 设置状态为已驳回，需要提交者修改
    report.status = 'rejected'
    
    db.session.commit()
    flash('日报已驳回，已退回给提交者修改')
    return redirect(url_for('approval.approval_list'))

@bp.route('/history')
@login_required
def approval_history():
    """审批历史"""
    from datetime import date, timedelta
    
    # 获取当前用户已审批的日报
    approved_reports = []
    
    # 根据用户角色获取相应的已审批日报
    if current_user.role in ['超级管理员', '部门经理', '行业总监']:
        # 获取最终审批的日报
        reports = DailyReport.query.filter(
            DailyReport.final_approved_by == current_user.id
        ).all()
        approved_reports.extend(reports)
    elif current_user.role == '项目经理':
        # 获取项目经理审批的日报
        reports = DailyReport.query.filter(
            DailyReport.pm_approved_at.isnot(None),
            DailyReport.project.has(Project.project_manager_id == current_user.id)
        ).all()
        approved_reports.extend(reports)
        
        # 获取父项目项目经理审批的日报
        managed_projects = Project.query.filter_by(project_manager_id=current_user.id).all()
        for project in managed_projects:
            child_projects = Project.query.filter_by(parent_id=project.id).all()
            for child_project in child_projects:
                child_reports = DailyReport.query.filter(
                    DailyReport.ppm_approved_at.isnot(None),
                    DailyReport.project_id == child_project.id
                ).all()
                approved_reports.extend(child_reports)
    elif current_user.role == '项目群经理':
        # 获取项目群经理审批的日报
        reports = DailyReport.query.filter(
            DailyReport.pgm_approved_at.isnot(None),
            DailyReport.project.has(Project.project_group_manager_id == current_user.id)
        ).all()
        approved_reports.extend(reports)
    elif current_user.role in ['实施顾问']:
        # 获取导师审批的日报
        mentees = current_user.mentees
        for mentee in mentees:
            reports = DailyReport.query.filter(
                DailyReport.user_id == mentee.id,
                DailyReport.mentor_approved_at.isnot(None)
            ).all()
            approved_reports.extend(reports)
    
    # 按审批时间倒序排列
    approved_reports.sort(key=lambda x: (
        x.final_approved_at or x.id_approved_at or x.pgm_approved_at or 
        x.pm_approved_at or x.mentor_approved_at or datetime.min
    ), reverse=True)
    
    # 统计数据
    today = date.today()
    today_approved = [r for r in approved_reports if (
        r.final_approved_at and r.final_approved_at.date() == today
    ) or (
        r.id_approved_at and r.id_approved_at.date() == today
    ) or (
        r.pgm_approved_at and r.pgm_approved_at.date() == today
    ) or (
        r.pm_approved_at and r.pm_approved_at.date() == today
    ) or (
        r.mentor_approved_at and r.mentor_approved_at.date() == today
    )]
    
    week_start = today - timedelta(days=today.weekday())
    week_approved = [r for r in approved_reports if (
        (r.final_approved_at and r.final_approved_at.date() >= week_start) or
        (r.id_approved_at and r.id_approved_at.date() >= week_start) or
        (r.pgm_approved_at and r.pgm_approved_at.date() >= week_start) or
        (r.pm_approved_at and r.pm_approved_at.date() >= week_start) or
        (r.mentor_approved_at and r.mentor_approved_at.date() >= week_start)
    )]
    
    # 本月已审批的日报
    month_start = today.replace(day=1)
    month_approved = [r for r in approved_reports if (
        (r.final_approved_at and r.final_approved_at.date() >= month_start) or
        (r.id_approved_at and r.id_approved_at.date() >= month_start) or
        (r.pgm_approved_at and r.pgm_approved_at.date() >= month_start) or
        (r.pm_approved_at and r.pm_approved_at.date() >= month_start) or
        (r.mentor_approved_at and r.mentor_approved_at.date() >= month_start)
    )]
    
    return render_template('approval_history.html', 
                         reports=approved_reports,
                         today=today,
                         today_approved=today_approved,
                         week_approved=week_approved,
                         month_approved=month_approved)

@bp.route('/history/<int:report_id>')
@login_required
def approval_history_detail(report_id):
    """查看审批历史"""
    if not can_view_report(current_user, report_id):
        flash('权限不足')
        return redirect(url_for('approval.approval_list'))
    
    report = DailyReport.query.get_or_404(report_id)
    return render_template('approval_history.html', report=report)

@bp.route('/batch_approve', methods=['POST'])
@login_required
def batch_approve():
    """批量审批日报"""
    report_ids = request.form.get('report_ids', '').split(',')
    approval_steps = request.form.get('approval_steps', '').split(',')
    notes = request.form.get('notes', '')
    
    # 过滤掉空字符串
    report_ids = [rid for rid in report_ids if rid.strip()]
    approval_steps = [step for step in approval_steps if step.strip()]
    
    if not report_ids or not approval_steps or len(report_ids) != len(approval_steps):
        flash('批量审批参数错误')
        return redirect(url_for('approval.approval_list'))
    
    success_count = 0
    error_count = 0
    
    for i, report_id in enumerate(report_ids):
        try:
            report_id = int(report_id)
            approval_step = approval_steps[i] if i < len(approval_steps) else 'final'
            
            # 检查权限
            if not can_approve_report(current_user, report_id, approval_step):
                error_count += 1
                continue
            
            report = DailyReport.query.get(report_id)
            if not report:
                error_count += 1
                continue
            
            now = datetime.utcnow()
            
            # 根据审批步骤更新相应的字段
            if approval_step == 'mentor':
                report.mentor_approved_at = now
                report.mentor_approval_notes = notes
                report.status = 'mentor_approved'
            elif approval_step == 'pm':
                report.pm_approved_at = now
                report.pm_approval_notes = notes
                # 检查是否有父项目，如果有则进入父项目项目经理审批步骤
                if report.project and report.project.parent and report.project.parent.project_manager:
                    report.status = 'pm_approved'
                else:
                    # 没有父项目，直接进入部门负责人审批
                    report.status = 'pm_approved'
            elif approval_step == 'ppm':
                report.ppm_approved_at = now
                report.ppm_approval_notes = notes
                report.status = 'ppm_approved'
            elif approval_step == 'pgm':
                report.pgm_approved_at = now
                report.pgm_approval_notes = notes
                report.status = 'pgm_approved'
            elif approval_step == 'id':
                report.id_approved_at = now
                report.id_approval_notes = notes
                report.status = 'id_approved'
            elif approval_step == 'final':
                # 超级管理员、部门经理、行业总监的最终审批
                report.final_approved_at = now
                report.final_approved_by = current_user.id
                report.status = 'approved'
            elif approval_step == 'self':
                # 超级管理员自审批
                report.final_approved_at = now
                report.final_approved_by = current_user.id
                report.status = 'approved'
            else:
                # 未知的审批步骤，使用默认的最终审批
                report.final_approved_at = now
                report.final_approved_by = current_user.id
                report.status = 'approved'
            
            success_count += 1
        except Exception as e:
            print(f"批量审批错误: {e}")  # 添加调试信息
            error_count += 1
            continue
    
    try:
        db.session.commit()
    except Exception as e:
        print(f"数据库提交错误: {e}")  # 添加调试信息
        db.session.rollback()
        flash('批量审批失败，请重试')
        return redirect(url_for('approval.approval_list'))
    
    if error_count == 0:
        flash(f'成功批量审批通过 {success_count} 份日报')
    else:
        flash(f'批量审批完成，成功 {success_count} 份，失败 {error_count} 份')
    
    return redirect(url_for('approval.approval_list'))

@bp.route('/batch_reject', methods=['POST'])
@login_required
def batch_reject():
    """批量驳回日报"""
    report_ids = request.form.get('report_ids', '').split(',')
    approval_steps = request.form.get('approval_steps', '').split(',')
    notes = request.form.get('notes', '')
    
    # 过滤掉空字符串
    report_ids = [rid for rid in report_ids if rid.strip()]
    approval_steps = [step for step in approval_steps if step.strip()]
    
    if not report_ids or not approval_steps or len(report_ids) != len(approval_steps):
        flash('批量驳回参数错误')
        return redirect(url_for('approval.approval_list'))
    
    if not notes.strip():
        flash('驳回原因不能为空')
        return redirect(url_for('approval.approval_list'))
    
    success_count = 0
    error_count = 0
    
    for i, report_id in enumerate(report_ids):
        try:
            report_id = int(report_id)
            approval_step = approval_steps[i] if i < len(approval_steps) else 'final'
            
            # 检查权限
            if not can_approve_report(current_user, report_id, approval_step):
                error_count += 1
                continue
            
            report = DailyReport.query.get(report_id)
            if not report:
                error_count += 1
                continue
            
            # 驳回时记录驳回原因
            if approval_step == 'mentor':
                report.mentor_approval_notes = notes
                report.mentor_rejected_at = datetime.utcnow()
                report.mentor_rejected_by = current_user.id
            elif approval_step == 'pm':
                report.pm_approval_notes = notes
                report.pm_rejected_at = datetime.utcnow()
                report.pm_rejected_by = current_user.id
            elif approval_step == 'ppm':
                report.ppm_approval_notes = notes
                report.ppm_rejected_at = datetime.utcnow()
                report.ppm_rejected_by = current_user.id
            elif approval_step == 'pgm':
                report.pgm_approval_notes = notes
                report.pgm_rejected_at = datetime.utcnow()
                report.pgm_rejected_by = current_user.id
            elif approval_step == 'id':
                report.id_approval_notes = notes
                report.id_rejected_at = datetime.utcnow()
                report.id_rejected_by = current_user.id
            elif approval_step == 'final':
                # 最终审批驳回
                report.final_approval_notes = notes
                report.final_rejected_at = datetime.utcnow()
                report.final_rejected_by = current_user.id
            elif approval_step == 'self':
                # 超级管理员自审批驳回
                report.final_approval_notes = notes
                report.final_rejected_at = datetime.utcnow()
                report.final_rejected_by = current_user.id
            else:
                # 未知的审批步骤，使用默认的最终审批
                report.final_approval_notes = notes
                report.final_rejected_at = datetime.utcnow()
                report.final_rejected_by = current_user.id
            
            # 设置状态为已驳回，需要提交者修改
            report.status = 'rejected'
            success_count += 1
        except Exception as e:
            print(f"批量驳回错误: {e}")  # 添加调试信息
            error_count += 1
            continue
    
    try:
        db.session.commit()
    except Exception as e:
        print(f"数据库提交错误: {e}")  # 添加调试信息
        db.session.rollback()
        flash('批量驳回失败，请重试')
        return redirect(url_for('approval.approval_list'))
    
    if error_count == 0:
        flash(f'成功批量驳回 {success_count} 份日报')
    else:
        flash(f'批量驳回完成，成功 {success_count} 份，失败 {error_count} 份')
    
    return redirect(url_for('approval.approval_list'))