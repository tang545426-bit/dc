from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from .. import db
from ..models import DailyReport, User, Department
from ..utils import generate_weekly_report
from datetime import date, timedelta

bp = Blueprint('report', __name__)

@bp.route('/view_reports')
@login_required
def view_reports():
    if current_user.role not in ['leader', 'admin']:
        flash('权限不足')
        return redirect(url_for('common.dashboard'))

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
        return redirect(url_for('common.dashboard'))
    today = date.today()
    dates = [(today - timedelta(days=i)) for i in range(7)]
    stats_list = []
    total_users = User.query.filter(User.is_active == True).count()
    for d in dates:
        count = DailyReport.query.filter_by(date=d).count()
        stats_list.append({'date': d, 'submitted': count, 'total': total_users})
    return render_template('stats.html', stats=stats_list)