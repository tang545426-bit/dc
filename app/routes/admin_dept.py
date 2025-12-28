from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from .. import db
from ..models import Department, User
from sqlalchemy import null

bp = Blueprint('admin_dept', __name__)

@bp.route('/departments')
@login_required
def department_management():
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.common.dashboard'))

    # MySQL 兼容排序：NULL parent_id 放最后，然后按 id 排序
    from sqlalchemy import case
    departments = Department.query.order_by(
        case(
            (Department.parent_id.is_(None), 1),
            else_=0
        ),
        Department.id.asc()
    ).all()

    # 获取所有用户和项目经理
    users = User.query.all()
    project_managers = User.query.filter_by(role='项目经理').all()
    return render_template('admin_departments.html', departments=departments, users=users, project_managers=project_managers)

@bp.route('/department/add', methods=['POST'])
@login_required
def add_department():
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.common.dashboard'))

    name = request.form['name'].strip()
    parent_id = request.form.get('parent_id') or None
    manager_id = request.form.get('manager_id') or None

    if not name:
        flash('部门名称不能为空')
        return redirect(url_for('main.admin_dept.department_management'))

    dept = Department(name=name, parent_id=parent_id, manager_id=manager_id)
    db.session.add(dept)
    db.session.commit()
    flash('部门添加成功')
    return redirect(url_for('main.admin_dept.department_management'))

@bp.route('/department/edit/<int:dept_id>', methods=['POST'])
@login_required
def edit_department(dept_id):
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.common.dashboard'))

    dept = Department.query.get_or_404(dept_id)
    name = request.form['name'].strip()
    manager_id = request.form.get('manager_id') or None

    if not name:
        flash('部门名称不能为空')
        return redirect(url_for('main.admin_dept.department_management'))

    dept.name = name
    dept.manager_id = manager_id
    db.session.commit()
    flash('部门修改成功')
    return redirect(url_for('main.admin_dept.department_management'))

@bp.route('/department/delete/<int:dept_id>')
@login_required
def delete_department(dept_id):
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.common.dashboard'))

    dept = Department.query.get_or_404(dept_id)
    if dept.children or dept.users:
        flash('该部门下有子部门或用户，不能删除')
    else:
        db.session.delete(dept)
        db.session.commit()
        flash('部门删除成功')
    return redirect(url_for('main.admin_dept.department_management'))