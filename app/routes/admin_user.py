from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, jsonify
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from .. import db
from ..models import User, Department
from ..forms import UserForm, SimpleUserForm
from ..permissions import can_manage_department, can_manage_industry
import csv
import os
import secrets
import string
from datetime import datetime

bp = Blueprint('admin_user', __name__)

@bp.route('/users')
@login_required
def user_management():
    # 只有超级管理员、部门经理、行业总监可以管理用户
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.common.dashboard'))

    # 根据用户角色获取可管理的用户
    from app.permissions import get_user_manageable_users
    manageable_users = get_user_manageable_users(current_user)
    manageable_user_ids = [user.id for user in manageable_users]
    
    # 显示所有未删除的用户，可以通过状态筛选
    query = User.query.filter(User.deleted == False, User.id.in_(manageable_user_ids))
    username = request.args.get('username')
    department_id = request.args.get('department_id')
    role = request.args.get('role')
    industry = request.args.get('industry')
    status = request.args.get('status')

    if username:
        query = query.filter(User.username.ilike(f'%{username}%'))
    if department_id:
        query = query.filter(User.department_id == department_id)
    if role:
        query = query.filter(User.role == role)
    if industry:
        query = query.filter(User.industry.ilike(f'%{industry}%'))
    if status is not None:
        query = query.filter(User.is_active == (status == 'active'))

    # 根据当前用户角色过滤可见用户
    if current_user.role == '部门经理':
        query = query.filter(User.department_id == current_user.department_id)
    elif current_user.role == '行业总监':
        query = query.filter(User.industry == current_user.industry)

    users = query.all()
    departments = []
    if current_user.role == '超级管理员':
        departments = Department.query.all()
    elif current_user.role == '部门经理':
        departments = Department.query.filter_by(id=current_user.department_id).all()
    
    roles = ['超级管理员', '部门经理', '行业总监', '项目群经理', '项目经理', '实施顾问', '实习生']
    
    # 获取所有可能的导师（已标记为导师的用户）
    mentors = User.query.filter(User.is_mentor == True).all()
    
    return render_template('admin_users.html', users=users, departments=departments, roles=roles,
                          mentors=mentors, search_params=request.args)

@bp.route('/users/inactive')
@login_required
def inactive_users():
    # 只有超级管理员可以查看已删除用户
    if current_user.role != '超级管理员':
        flash('权限不足')
        return redirect(url_for('main.admin_user.user_management'))
    
    # 显示所有已删除的用户
    query = User.query.filter(User.deleted == True)
    username = request.args.get('username')
    department_id = request.args.get('department_id')
    role = request.args.get('role')
    industry = request.args.get('industry')
    
    if username:
        query = query.filter(User.username.ilike(f'%{username}%'))
    if department_id:
        query = query.filter(User.department_id == department_id)
    if role:
        query = query.filter(User.role == role)
    if industry:
        query = query.filter(User.industry.ilike(f'%{industry}%'))
    
    users = query.all()
    departments = Department.query.all()
    roles = ['超级管理员', '部门经理', '行业总监', '项目群经理', '项目经理', '实施顾问', '实习生']
    
    return render_template('admin_inactive_users.html', users=users, departments=departments, roles=roles,
                          search_params=request.args)

@bp.route('/mentors')
@login_required
def mentor_management():
    # 只有超级管理员、部门经理、行业总监可以管理导师
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.common.dashboard'))

    # 显示所有标记为导师的用户
    query = User.query.filter(
        User.is_active == True,
        User.is_mentor == True
    )
    username = request.args.get('username')
    department_id = request.args.get('department_id')
    industry = request.args.get('industry')
    role = request.args.get('role')
    employment_status = request.args.get('employment_status')

    if username:
        query = query.filter(User.username.ilike(f'%{username}%'))
    if department_id:
        query = query.filter(User.department_id == department_id)
    if industry:
        query = query.filter(User.industry.ilike(f'%{industry}%'))
    if role:
        query = query.filter(User.role == role)
    if employment_status:
        query = query.filter(User.employment_status == employment_status)

    # 根据当前用户角色过滤可见导师
    if current_user.role == '部门经理':
        query = query.filter(User.department_id == current_user.department_id)
    elif current_user.role == '行业总监':
        query = query.filter(User.industry == current_user.industry)

    mentors = query.all()
    
    # 获取部门列表用于筛选
    departments = []
    if current_user.role == '超级管理员':
        departments = Department.query.all()
    elif current_user.role == '部门经理':
        departments = Department.query.filter_by(id=current_user.department_id).all()
    
    roles = ['超级管理员', '部门经理', '行业总监', '项目群经理', '项目经理', '实施顾问', '实习生']
    employment_statuses = ['已转正', '未转正']
    
    return render_template(
        'admin_mentors.html',
        mentors=mentors,
        departments=departments,
        roles=roles,
        employment_statuses=employment_statuses,
        current_filter={
            'username': username,
            'department_id': department_id,
            'industry': industry,
            'role': role,
            'employment_status': employment_status
        }
    )

@bp.route('/mentors/add', methods=['POST'])
@login_required
def add_mentor():
    # 只有超级管理员、部门经理、行业总监可以添加导师
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        else:
            flash('权限不足')
            return redirect(url_for('main.admin_user.mentor_management'))
    
    # 检查是否是AJAX请求
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    if is_ajax:
        # AJAX请求处理用户（单个或多个）
        user_ids_str = request.form.get('user_ids')
        if not user_ids_str:
            return jsonify({'success': False, 'message': '未选择用户'}), 400
        
        # 分割用户ID字符串
        user_ids = user_ids_str.split(',')
        if not user_ids or user_ids == ['']:
            return jsonify({'success': False, 'message': '未选择用户'}), 400
        
        added_count = 0
        error_count = 0
        error_messages = []
        
        for user_id in user_ids:
            if not user_id.strip():  # 跳过空字符串
                continue
                
            user = User.query.get(int(user_id.strip()))
            if not user:
                error_count += 1
                error_messages.append(f'用户ID {user_id.strip()} 不存在')
                continue
            
            if user.is_mentor:
                error_count += 1
                error_messages.append(f'用户 {user.username} 已经是导师')
                continue
            
            if user.employment_status != '已转正':
                error_count += 1
                error_messages.append(f'用户 {user.username} 不是已转正状态')
                continue
            
            # 权限检查
            if current_user.role == '部门经理' and user.department_id != current_user.department_id:
                error_count += 1
                error_messages.append(f'无权将用户 {user.username} 设为导师')
                continue
            elif current_user.role == '行业总监' and user.industry != current_user.industry:
                error_count += 1
                error_messages.append(f'无权将用户 {user.username} 设为导师')
                continue
            
            try:
                user.is_mentor = True
                added_count += 1
            except Exception as e:
                error_count += 1
                error_messages.append(f'添加用户 {user.username} 失败')
        
        if added_count > 0:
            try:
                db.session.commit()
                if error_count == 0:
                    return jsonify({'success': True, 'message': f'成功添加 {added_count} 名导师'})
                else:
                    return jsonify({'success': True, 'message': f'成功添加 {added_count} 名导师，但 {error_count} 项失败'})
            except Exception as e:
                db.session.rollback()
                return jsonify({'success': False, 'message': '添加失败，请重试'}), 500
        else:
            return jsonify({'success': False, 'message': '没有成功添加任何导师', 'errors': error_messages}), 400
    else:
        # 非AJAX请求处理批量用户
        user_ids = request.form.getlist('user_ids')
        if not user_ids:
            flash('请选择用户')
            return redirect(url_for('main.admin_user.mentor_management'))
        
        added_count = 0
        error_count = 0
        
        for user_id in user_ids:
            user = User.query.get(int(user_id))
            if not user:
                error_count += 1
                continue
            
            if user.employment_status != '已转正':
                flash(f'用户 {user.username} 不是已转正状态')
                error_count += 1
                continue
            
            if user.is_mentor:
                flash(f'用户 {user.username} 已经是导师')
                error_count += 1
                continue
            
            # 检查权限
            if current_user.role == '部门经理' and user.department_id != current_user.department_id:
                flash(f'无权将用户 {user.username} 设为导师')
                error_count += 1
                continue
            
            if current_user.role == '行业总监' and user.industry != current_user.industry:
                flash(f'无权将用户 {user.username} 设为导师')
                error_count += 1
                continue
            
            user.is_mentor = True
            added_count += 1
        
        if added_count > 0:
            db.session.commit()
            flash(f'成功添加 {added_count} 名导师')
        
        if error_count > 0:
            flash(f'操作失败 {error_count} 项')
        
        return redirect(url_for('main.admin_user.mentor_management'))

@bp.route('/potential-mentors')
@login_required
def potential_mentors():
    # 只有超级管理员、部门经理、行业总监可以查看潜在导师
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        return {'error': '权限不足'}, 403
    
    # 获取所有已转正但还不是导师的用户
    query = User.query.filter(
        User.is_active == True,
        User.employment_status == '已转正',
        User.is_mentor == False
    ).order_by(User.hire_date.asc())
    
    # 根据当前用户角色过滤可见用户
    if current_user.role == '部门经理':
        query = query.filter(User.department_id == current_user.department_id)
    elif current_user.role == '行业总监':
        query = query.filter(User.industry == current_user.industry)
    
    users = query.all()
    
    # 转换为JSON格式
    result = []
    for user in users:
        result.append({
            'id': user.id,
            'username': user.username,
            'real_name': user.real_name,
            'role': user.role,
            'department': {
                'id': user.department.id,
                'name': user.department.name
            } if user.department else None,
            'industry': user.industry,
            'employment_status': user.employment_status,
            'hire_date': user.hire_date.strftime('%Y-%m-%d') if user.hire_date else None,
            'confirmation_date': user.confirmation_date.strftime('%Y-%m-%d') if user.confirmation_date else None
        })
    
    return {'users': result}
    
    user_id = request.form.get('user_id')
    if not user_id:
        flash('请选择用户')
        return redirect(url_for('main.admin_user.mentor_management'))
    
    user = User.query.get(int(user_id))
    if not user:
        flash('用户不存在')
        return redirect(url_for('main.admin_user.mentor_management'))
    
    if user.employment_status != '已转正':
        flash('只有已转正的用户才能成为导师')
        return redirect(url_for('main.admin_user.mentor_management'))
    
    if user.is_mentor:
        flash('该用户已经是导师')
        return redirect(url_for('main.admin_user.mentor_management'))
    
    # 检查权限
    if current_user.role == '部门经理' and user.department_id != current_user.department_id:
        flash('只能管理本部门的导师')
        return redirect(url_for('main.admin_user.mentor_management'))
    
    if current_user.role == '行业总监' and user.industry != current_user.industry:
        flash('只能管理本行业的导师')
        return redirect(url_for('main.admin_user.mentor_management'))
    
    user.is_mentor = True
    db.session.commit()
    flash(f'用户 {user.username} 已添加为导师')
    return redirect(url_for('main.admin_user.mentor_management'))

@bp.route('/mentors/remove/<int:user_id>', methods=['POST'])
@login_required
def remove_mentor(user_id):
    # 检查是否是AJAX请求
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    # 只有超级管理员、部门经理、行业总监可以移除导师
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        if is_ajax:
            return jsonify({'success': False, 'message': '权限不足'}), 403
        else:
            flash('权限不足')
            return redirect(url_for('main.admin_user.mentor_management'))
    
    user = User.query.get(user_id)
    if not user:
        if is_ajax:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        else:
            flash('用户不存在')
            return redirect(url_for('main.admin_user.mentor_management'))
    
    if not user.is_mentor:
        if is_ajax:
            return jsonify({'success': False, 'message': '该用户不是导师'}), 400
        else:
            flash('该用户不是导师')
            return redirect(url_for('main.admin_user.mentor_management'))
    
    # 检查权限
    if current_user.role == '部门经理' and user.department_id != current_user.department_id:
        if is_ajax:
            return jsonify({'success': False, 'message': '只能管理本部门的导师'}), 403
        else:
            flash('只能管理本部门的导师')
            return redirect(url_for('main.admin_user.mentor_management'))
    
    if current_user.role == '行业总监' and user.industry != current_user.industry:
        if is_ajax:
            return jsonify({'success': False, 'message': '只能管理本行业的导师'}), 403
        else:
            flash('只能管理本行业的导师')
            return redirect(url_for('main.admin_user.mentor_management'))
    
    # 检查是否有实习生绑定到该导师
    interns = User.query.filter_by(mentor_id=user_id).all()
    if interns:
        if is_ajax:
            return jsonify({'success': False, 'message': f'该导师还有 {len(interns)} 名实习生，请先为这些实习生分配新导师'}), 400
        else:
            flash(f'该导师还有 {len(interns)} 名实习生，请先为这些实习生分配新导师')
            return redirect(url_for('main.admin_user.mentor_management'))
    
    try:
        user.is_mentor = False
        db.session.commit()
        if is_ajax:
            return jsonify({'success': True, 'message': f'用户 {user.username} 已移除导师身份'})
        else:
            flash(f'用户 {user.username} 已移除导师身份')
            return redirect(url_for('main.admin_user.mentor_management'))
    except Exception as e:
        db.session.rollback()
        if is_ajax:
            return jsonify({'success': False, 'message': '移除失败，请重试'}), 500
        else:
            flash('移除失败，请重试')
            return redirect(url_for('main.admin_user.mentor_management'))

@bp.route('/newcomer/assign/<int:newcomer_id>', methods=['POST'])
@login_required
def assign_newcomer(newcomer_id):
    newcomer = User.query.get_or_404(newcomer_id)
    
    # 确保是新人（实习生、实施顾问或项目经理）
    if newcomer.role not in ['实习生', '实施顾问', '项目经理']:
        flash('只能为新人分配资源')
        return redirect(url_for('main.admin_user.newcomer_management'))
    
    # 权限检查
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.admin_user.newcomer_management'))
    
    # 检查用户是否有权限管理该新人
    from app.permissions import get_user_manageable_users
    manageable_users = get_user_manageable_users(current_user)
    manageable_user_ids = [user.id for user in manageable_users]
    
    if newcomer_id not in manageable_user_ids:
        flash('无权操作该新人')
        return redirect(url_for('main.admin_user.newcomer_management'))
    
    try:
        # 更新部门
        department_id = request.form.get('department_id')
        if department_id:
            newcomer.department_id = int(department_id)
        else:
            newcomer.department_id = None
        
        # 更新导师
        mentor_id = request.form.get('mentor_id')
        if mentor_id:
            newcomer.mentor_id = int(mentor_id)
        else:
            newcomer.mentor_id = None
        
        db.session.commit()
        flash(f'新人 {newcomer.username} 的分配已更新')
    except Exception as e:
        db.session.rollback()
        flash(f'更新分配时出错: {str(e)}')
    
    return redirect(url_for('main.admin_user.newcomer_management'))

    # 只显示已删除用户（is_active=False）
    query = User.query.filter(User.is_active == False)
    username = request.args.get('username')
    department_id = request.args.get('department_id')
    role = request.args.get('role')
    industry = request.args.get('industry')

    if username:
        query = query.filter(User.username.ilike(f'%{username}%'))
    if department_id:
        query = query.filter(User.department_id == department_id)
    if role:
        query = query.filter(User.role == role)
    if industry:
        query = query.filter(User.industry.ilike(f'%{industry}%'))

    users = query.all()
    departments = Department.query.all()
    roles = ['超级管理员', '部门经理', '行业总监', '项目群经理', '项目经理', '实施顾问', '实习生']
    
    return render_template('admin_inactive_users.html', users=users, departments=departments, roles=roles,
                          search_params=request.args)

@bp.route('/user/restore/<int:user_id>')
@login_required
def restore_user(user_id):
    # 只有超级管理员可以恢复用户
    if current_user.role != '超级管理员':
        flash('权限不足，只有超级管理员可以恢复用户')
        return redirect(url_for('main.admin_user.user_management'))
    
    user = User.query.get_or_404(user_id)
    
    # 检查用户是否已经是正常状态
    if not user.deleted:
        flash(f'用户 {user.username} 已经是正常状态')
        return redirect(url_for('main.admin_user.inactive_users'))
    
    # 将用户标记为正常（取消删除）
    user.deleted = False
    db.session.commit()
    flash(f'用户 {user.username} 已恢复')
    return redirect(url_for('main.admin_user.inactive_users'))

@bp.route('/newcomers')
@login_required
def newcomer_management():
    # 只有超级管理员、部门经理、行业总监可以管理新人
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.common.dashboard'))

    # 根据用户角色获取可管理的用户
    from app.permissions import get_user_manageable_users
    manageable_users = get_user_manageable_users(current_user)
    manageable_user_ids = [user.id for user in manageable_users]
    
    # 显示所有未转正的用户，且在管理范围内
    query = User.query.filter(
        User.deleted == False,
        User.employment_status == '未转正',
        User.id.in_(manageable_user_ids)
    )
    
    # 获取筛选参数
    username = request.args.get('username')
    real_name = request.args.get('real_name')
    department_id = request.args.get('department_id')
    role = request.args.get('role')
    mentor_id = request.args.get('mentor_id')
    
    # 应用筛选条件
    if username:
        query = query.filter(User.username.contains(username))
    if real_name:
        query = query.filter(User.real_name.ilike(f'%{real_name}%'))
    if department_id:
        query = query.filter(User.department_id == department_id)
    if role:
        query = query.filter(User.role == role)
    if mentor_id:
        query = query.filter(User.mentor_id == mentor_id)
    
    # 按部门排序，然后按用户名排序
    newcomers = query.order_by(User.department_id, User.username).all()
    
    # 获取所有部门，用于筛选下拉框
    departments = Department.query.order_by(Department.name).all()
    
    # 获取所有可能的导师（已转正且标记为导师的用户）
    mentors = User.query.filter(
        User.deleted == False, 
        User.employment_status == '已转正',
        User.is_mentor == True
    ).order_by(User.username).all()
    
    # 获取所有可能的角色
    roles = ['实习生', '实施顾问', '项目经理']
    
    # 构建搜索参数字典，用于在模板中保持筛选状态
    search_params = {
        'username': username,
        'real_name': real_name,
        'department_id': department_id,
        'role': role,
        'mentor_id': mentor_id
    }
    
    return render_template('admin_newcomers.html', 
                          newcomers=newcomers, 
                          departments=departments,
                          mentors=mentors,
                          roles=roles,
                          search_params=search_params)

@bp.route('/user/add', methods=['GET', 'POST'])
@login_required
def add_user():
    # 只有超级管理员、部门经理、行业总监可以添加用户
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.admin_user.user_management'))

    form = SimpleUserForm()
    
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('用户名已存在')
        elif User.query.filter_by(email=form.email.data).first():
            flash('邮箱已存在')
        else:
            # 创建用户，只设置基本字段，其他字段使用默认值
            user = User(
                username=form.username.data,
                real_name=form.real_name.data,
                email=form.email.data,
                role='',  # 默认角色为空
                is_active=True,  # 默认启用
                employment_status='未转正'  # 默认状态为未转正
            )
            user.set_password(form.username.data)  # 默认密码使用用户名
            db.session.add(user)
            db.session.commit()
            flash(f'用户添加成功，默认密码为用户名：{form.username.data}')
            return redirect(url_for('main.admin_user.user_management'))
    else:
        # 添加表单验证错误日志
        app = current_app._get_current_object()
        if form.errors:
            app.logger.error(f"用户添加表单验证失败: {form.errors}")
            for field, errors in form.errors.items():
                for error in errors:
                    flash(f"{field}: {error}")
    
    return render_template('admin_user_add.html', form=form)

@bp.route('/user/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    user = User.query.get_or_404(user_id)
    
    # 只有超级管理员、部门经理、行业总监可以编辑用户
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.admin_user.user_management'))
    
    # 验证编辑权限
    if current_user.role == '部门经理' and user.department_id != current_user.department_id:
        flash('无权编辑该用户')
        return redirect(url_for('main.admin_user.user_management'))
    
    if current_user.role == '行业总监' and user.industry != current_user.industry:
        flash('无权编辑该用户')
        return redirect(url_for('main.admin_user.user_management'))
    
    form = UserForm(obj=user)
    
    # 根据当前用户角色设置可选项
    departments = []
    if current_user.role == '超级管理员':
        departments = Department.query.all()
    elif current_user.role == '部门经理':
        departments = Department.query.filter_by(id=current_user.department_id).all()
        form.department_id.data = current_user.department_id
    
    # 设置部门选项
    form.department_id.choices = [(0, '请选择部门')] + [(d.id, d.name) for d in departments]
    
    # 获取所有可能的导师
    mentors = User.query.filter(User.role.in_(['项目经理', '实施顾问'])).all()
    form.mentor_id.choices = [(0, '无导师')] + [(m.id, f"{m.username} ({m.role})") for m in mentors]
    
    if form.validate_on_submit():
        # 验证部门权限
        if form.department_id.data and form.department_id.data != 0 and not can_manage_department(current_user, form.department_id.data):
            flash('无权管理该部门')
            return render_template('admin_user_edit.html', form=form, user=user, departments=departments, mentors=mentors)
        
        # 验证行业权限
        if form.industry.data and not can_manage_industry(current_user, form.industry.data):
            flash('无权管理该行业')
            return render_template('admin_user_edit.html', form=form, user=user, departments=departments, mentors=mentors)
        
        # 检查用户名和邮箱是否重复
        existing_user = User.query.filter_by(username=form.username.data).first()
        if existing_user and existing_user.id != user.id:
            flash('用户名已存在')
            return render_template('admin_user_edit.html', form=form, user=user, departments=departments, mentors=mentors)
        
        existing_email = User.query.filter_by(email=form.email.data).first()
        if existing_email and existing_email.id != user.id:
            flash('邮箱已存在')
            return render_template('admin_user_edit.html', form=form, user=user, departments=departments, mentors=mentors)
        
        # 更新用户信息
        user.username = form.username.data
        user.email = form.email.data
        user.role = form.role.data
        user.department_id = form.department_id.data if form.department_id.data != 0 else None
        user.mentor_id = form.mentor_id.data if form.mentor_id.data != 0 else None
        user.industry = form.industry.data
        user.hire_date = form.hire_date.data
        user.employment_status = form.employment_status.data
        user.confirmation_date = form.confirmation_date.data
        user.is_mentor = form.is_mentor.data == 1
        user.is_active = form.is_active.data
        
        db.session.commit()
        flash('用户更新成功')
        return redirect(url_for('main.admin_user.user_management'))
    
    return render_template('admin_user_edit.html', form=form, user=user, departments=departments, mentors=mentors)

@bp.route('/user/toggle/<int:user_id>')
@login_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    
    # 只有超级管理员、部门经理、行业总监可以停用用户
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        flash('权限不足')
        return redirect(url_for('main.admin_user.user_management'))
    
    # 验证编辑权限
    if current_user.role == '部门经理' and user.department_id != current_user.department_id:
        flash('无权操作该用户')
        return redirect(url_for('main.admin_user.user_management'))
    
    if current_user.role == '行业总监' and user.industry != current_user.industry:
        flash('无权操作该用户')
        return redirect(url_for('main.admin_user.user_management'))
    
    if user.role == '超级管理员':
        flash('不能停用超级管理员账号')
    else:
        user.is_active = not user.is_active
        db.session.commit()
        flash(f'用户已{"启用" if user.is_active else "停用"}')
    return redirect(url_for('main.admin_user.user_management'))

@bp.route('/user/delete/<int:user_id>')
@login_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    
    # 只有超级管理员可以删除用户
    if current_user.role != '超级管理员':
        flash('权限不足，只有超级管理员可以删除用户')
        return redirect(url_for('main.admin_user.user_management'))
    
    # 不能删除自己
    if user.id == current_user.id:
        flash('不能删除自己的账号')
        return redirect(url_for('main.admin_user.user_management'))
    
    # 不能删除超级管理员账号
    if user.role == '超级管理员':
        flash('不能删除超级管理员账号')
        return redirect(url_for('main.admin_user.user_management'))
    
    # 检查用户是否已经是删除状态
    if user.deleted:
        flash(f'用户 {user.username} 已经是删除状态')
        return redirect(url_for('main.admin_user.user_management'))
    
    # 将用户标记为删除
    user.deleted = True
    db.session.commit()
    flash(f'用户 {user.username} 已删除')
    return redirect(url_for('main.admin_user.user_management'))

@bp.route('/users/delete', methods=['POST'])
@login_required
def delete_users():
    # 只有超级管理员可以批量删除用户
    if current_user.role != '超级管理员':
        flash('权限不足，只有超级管理员可以删除用户')
        return redirect(url_for('main.admin_user.user_management'))
    
    user_ids = request.form.getlist('user_ids')
    if not user_ids:
        flash('请选择要删除的用户')
        return redirect(url_for('main.admin_user.user_management'))
    
    marked_count = 0
    error_count = 0
    
    for user_id in user_ids:
        try:
            user = User.query.get(int(user_id))
            if not user:
                error_count += 1
                continue
                
            # 不能删除自己
            if user.id == current_user.id:
                flash(f'不能删除自己的账号')
                error_count += 1
                continue
                
            # 不能删除超级管理员账号
            if user.role == '超级管理员':
                flash(f'不能删除超级管理员账号: {user.username}')
                error_count += 1
                continue
                
            # 检查用户是否已经是删除状态
            if user.deleted:
                flash(f'用户 {user.username} 已经是删除状态')
                error_count += 1
                continue
                
            # 将用户标记为删除
            user.deleted = True
            marked_count += 1
        except Exception as e:
            flash(f'删除用户 {user_id} 时出错: {str(e)}')
            error_count += 1
            continue
    
    if marked_count > 0:
        try:
            db.session.commit()
            flash(f'成功删除 {marked_count} 个用户')
        except Exception as e:
            db.session.rollback()
            flash(f'提交操作时出错: {str(e)}')
            marked_count = 0
            error_count += len(user_ids)
            
    if error_count > 0:
        flash(f'操作失败 {error_count} 个用户')
    
    return redirect(url_for('main.admin_user.user_management'))

# 生成随机密码
def generate_random_password(length=8):
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for i in range(length))

# 批量添加用户 - 表单方式
@bp.route('/users/batch-add', methods=['POST'])
@login_required
def batch_add_users():
    # 只有超级管理员可以批量添加用户
    if current_user.role != '超级管理员':
        flash('权限不足，只有超级管理员可以批量添加用户')
        return redirect(url_for('main.admin_user.user_management'))
    
    batch_user_data = request.form.get('batch_user_data', '').strip()
    
    if not batch_user_data:
        flash('请提供用户数据')
        return redirect(url_for('main.admin_user.user_management'))
    
    # 解析用户数据
    lines = batch_user_data.split('\n')
    success_count = 0
    error_count = 0
    errors = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        try:
            # 解析用户信息 - 只需要用户名、真实姓名和邮箱
            parts = [part.strip() for part in line.split(',')]
            if len(parts) < 3:
                errors.append(f"行 '{line}'：格式不正确，需要用户名、真实姓名和邮箱")
                error_count += 1
                continue
                
            username, real_name, email = parts[:3]
            
            # 检查用户名是否已存在
            if User.query.filter_by(username=username).first():
                errors.append(f"用户名 '{username}' 已存在")
                error_count += 1
                continue
                
            # 检查邮箱是否已存在
            if User.query.filter_by(email=email).first():
                errors.append(f"邮箱 '{email}' 已存在")
                error_count += 1
                continue
            
            # 密码默认为用户名
            password = username
                
            # 创建用户 - 角色和部门默认为空
            user = User(
                username=username,
                real_name=real_name,
                email=email,
                role='',  # 角色默认为空
                department_id=None,  # 部门默认为空
                is_active=True,
                deleted=False
            )
            user.set_password(password)
            
            db.session.add(user)
            success_count += 1
            
        except Exception as e:
            errors.append(f"处理行 '{line}' 时出错: {str(e)}")
            error_count += 1
            continue
    
    # 提交所有更改
    if success_count > 0:
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            errors.append(f'提交时出错: {str(e)}')
            success_count = 0
            error_count += len(lines)
    
    # 返回JSON格式的结果
    return jsonify({
        'success_count': success_count,
        'error_count': error_count,
        'errors': errors
    })

# 更新新人分配信息
@bp.route('/newcomer/assignment/<int:user_id>', methods=['POST'])
@login_required
def update_newcomer_assignment(user_id):
    # 只有超级管理员、部门经理、行业总监可以管理新人
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        return jsonify({
            'success': False,
            'message': '权限不足'
        })
    
    user = User.query.get_or_404(user_id)
    
    # 确保是新人（未转正）
    if user.employment_status != '未转正':
        return jsonify({
            'success': False,
            'message': '只能修改未转正新人的信息'
        })
    
    # 验证编辑权限
    if current_user.role == '部门经理' and user.department_id != current_user.department_id:
        return jsonify({
            'success': False,
            'message': '无权操作该新人'
        })
    
    if current_user.role == '行业总监' and user.industry != current_user.industry:
        return jsonify({
            'success': False,
            'message': '无权操作该新人'
        })
    
    try:
        # 更新部门
        department_id = request.form.get('department_id')
        if department_id:
            user.department_id = int(department_id)
        else:
            user.department_id = None
        
        # 更新导师
        mentor_id = request.form.get('mentor_id')
        if mentor_id:
            user.mentor_id = int(mentor_id)
        else:
            user.mentor_id = None
        
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'新人 {user.username} 的分配已更新'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新分配时出错: {str(e)}'
        })

# 批量更新新人状态
@bp.route('/batch-update-newcomer-status', methods=['POST'])
@login_required
def batch_update_newcomer_status():
    # 只有超级管理员、部门经理、行业总监可以管理新人
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        return jsonify({
            'success': False,
            'message': '权限不足'
        })
    
    user_ids = request.form.getlist('user_ids[]')
    employment_status = request.form.get('employment_status')
    
    if not user_ids or not employment_status:
        return jsonify({
            'success': False,
            'message': '参数不完整'
        })
    
    # 检查用户是否有权限管理这些用户
    from app.permissions import get_user_manageable_users
    manageable_users = get_user_manageable_users(current_user)
    manageable_user_ids = [user.id for user in manageable_users]
    
    # 过滤出有权限管理的用户ID
    valid_user_ids = []
    for uid in user_ids:
        try:
            uid_int = int(uid)
            if uid_int in manageable_user_ids:
                valid_user_ids.append(uid_int)
        except ValueError:
            continue
    
    if not valid_user_ids:
        return jsonify({
            'success': False,
            'message': '没有权限管理所选用户'
        })
    
    try:
        users_updated = 0
        for user_id in valid_user_ids:
            user = User.query.get(user_id)
            if user and user.employment_status == '未转正':
                user.employment_status = employment_status
                # 如果是转正，设置转正日期
                if employment_status == '已转正' and not user.confirmation_date:
                    user.confirmation_date = datetime.now().date()
                
                # 如果是实习生转正，将角色修改为实施顾问
                if employment_status == '已转正' and user.role == '实习生':
                    user.role = '实施顾问'
                
                users_updated += 1
        
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'成功更新 {users_updated} 个新人的状态'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        })

# 批量分配导师
@bp.route('/batch-assign-mentor', methods=['POST'])
@login_required
def batch_assign_mentor():
    # 只有超级管理员、部门经理、行业总监可以管理新人
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        return jsonify({
            'success': False,
            'message': '权限不足'
        })
    
    user_ids = request.form.getlist('user_ids[]')
    mentor_id = request.form.get('mentor_id')
    
    if not user_ids or not mentor_id:
        return jsonify({
            'success': False,
            'message': '参数不完整'
        })
    
    # 验证导师是否存在
    mentor = User.query.get(int(mentor_id))
    if not mentor:
        return jsonify({
            'success': False,
            'message': '导师不存在'
        })
    
    # 检查用户是否有权限管理这些用户
    from app.permissions import get_user_manageable_users
    manageable_users = get_user_manageable_users(current_user)
    manageable_user_ids = [user.id for user in manageable_users]
    
    # 过滤出有权限管理的用户ID
    valid_user_ids = []
    for uid in user_ids:
        try:
            uid_int = int(uid)
            if uid_int in manageable_user_ids:
                valid_user_ids.append(uid_int)
        except ValueError:
            continue
    
    if not valid_user_ids:
        return jsonify({
            'success': False,
            'message': '没有权限管理所选用户'
        })
    
    try:
        users_updated = 0
        for user_id in valid_user_ids:
            user = User.query.get(user_id)
            if user and user.employment_status == '未转正':
                user.mentor_id = int(mentor_id)
                users_updated += 1
        
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'成功为 {users_updated} 个新人分配导师'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'分配失败: {str(e)}'
        })

# 更新单个新人状态
@bp.route('/update-newcomer-status', methods=['POST'])
@login_required
def update_newcomer_status():
    # 只有超级管理员、部门经理、行业总监可以管理新人
    if current_user.role not in ['超级管理员', '部门经理', '行业总监']:
        return jsonify({
            'success': False,
            'message': '权限不足'
        })
    
    user_id = request.form.get('user_id')
    employment_status = request.form.get('employment_status')
    
    if not user_id or not employment_status:
        return jsonify({
            'success': False,
            'message': '参数不完整'
        })
    
    user = User.query.get(int(user_id))
    if not user:
        return jsonify({
            'success': False,
            'message': '用户不存在'
        })
    
    # 确保是新人（未转正）
    if user.employment_status != '未转正':
        return jsonify({
            'success': False,
            'message': '只能修改未转正新人的状态'
        })
    
    # 验证编辑权限
    if current_user.role == '部门经理' and user.department_id != current_user.department_id:
        return jsonify({
            'success': False,
            'message': '无权操作该新人'
        })
    
    if current_user.role == '行业总监' and user.industry != current_user.industry:
        return jsonify({
            'success': False,
            'message': '无权操作该新人'
        })
    
    try:
        user.employment_status = employment_status
        # 如果是转正，设置转正日期
        if employment_status == '已转正' and not user.confirmation_date:
            user.confirmation_date = datetime.now().date()
        
        # 如果是实习生转正，将角色修改为实施顾问
        if employment_status == '已转正' and user.role == '实习生':
            user.role = '实施顾问'
        
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'新人 {user.username} 的状态已更新'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        })

# 批量更新用户角色
@bp.route('/batch-update-roles', methods=['POST'])
@login_required
def batch_update_roles():
    # 只有超级管理员和部门经理可以管理用户权限
    if current_user.role not in ['超级管理员', '部门经理']:
        return jsonify({
            'success': False,
            'message': '权限不足，只有超级管理员和部门经理可以管理用户权限'
        })
    
    user_ids = request.form.getlist('user_ids[]')
    new_role = request.form.get('role')
    
    if not user_ids or not new_role:
        return jsonify({
            'success': False,
            'message': '用户ID和角色不能为空'
        })
    
    # 检查用户是否有权限管理这些用户
    from app.permissions import get_user_manageable_users
    manageable_users = get_user_manageable_users(current_user)
    manageable_user_ids = [user.id for user in manageable_users]
    
    # 过滤出有权限管理的用户ID
    valid_user_ids = []
    for uid in user_ids:
        try:
            uid_int = int(uid)
            if uid_int in manageable_user_ids:
                valid_user_ids.append(uid_int)
        except ValueError:
            continue
    
    if not valid_user_ids:
        return jsonify({
            'success': False,
            'message': '没有权限管理所选用户'
        })
    
    try:
        users_updated = 0
        for user_id in valid_user_ids:
            user = User.query.get(user_id)
            if user:
                user.role = new_role
                users_updated += 1
        
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'成功更新 {users_updated} 个用户的角色'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        })

# 批量更新用户部门
@bp.route('/batch-update-departments', methods=['POST'])
@login_required
def batch_update_departments():
    # 只有超级管理员和部门经理可以管理用户权限
    if current_user.role not in ['超级管理员', '部门经理']:
        return jsonify({
            'success': False,
            'message': '权限不足，只有超级管理员和部门经理可以管理用户权限'
        })
    
    user_ids = request.form.getlist('user_ids[]')
    new_department_id = request.form.get('department_id')
    
    if not user_ids:
        return jsonify({
            'success': False,
            'message': '用户ID不能为空'
        })
    
    # 检查用户是否有权限管理这些用户
    from app.permissions import get_user_manageable_users
    manageable_users = get_user_manageable_users(current_user)
    manageable_user_ids = [user.id for user in manageable_users]
    
    # 过滤出有权限管理的用户ID
    valid_user_ids = []
    for uid in user_ids:
        try:
            uid_int = int(uid)
            if uid_int in manageable_user_ids:
                valid_user_ids.append(uid_int)
        except ValueError:
            continue
    
    if not valid_user_ids:
        return jsonify({
            'success': False,
            'message': '没有权限管理所选用户'
        })
    
    # 如果是部门经理，检查目标部门是否在其管理范围内
    if current_user.role == '部门经理' and new_department_id:
        from app.permissions import get_user_manageable_departments
        manageable_departments = get_user_manageable_departments(current_user)
        manageable_department_ids = [dept.id for dept in manageable_departments]
        
        try:
            target_dept_id = int(new_department_id)
            if target_dept_id not in manageable_department_ids:
                return jsonify({
                    'success': False,
                    'message': '权限不足，无法将用户分配到该部门'
                })
        except ValueError:
            pass
    
    try:
        users_updated = 0
        for user_id in valid_user_ids:
            user = User.query.get(user_id)
            if user:
                if new_department_id == '':
                    user.department_id = None
                elif new_department_id is not None:
                    user.department_id = int(new_department_id)
                users_updated += 1
        
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'成功更新 {users_updated} 个用户的部门'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        })

# 用户权限管理
@bp.route('/user-permissions')
@login_required
def user_permissions():
    # 只有超级管理员和部门经理可以管理用户权限
    if current_user.role not in ['超级管理员', '部门经理']:
        flash('权限不足，只有超级管理员和部门经理可以管理用户权限')
        return redirect(url_for('main.common.dashboard'))
    
    # 根据用户角色获取可管理的用户和部门
    from app.permissions import get_user_manageable_users, get_user_manageable_departments
    manageable_users = get_user_manageable_users(current_user)
    manageable_departments = get_user_manageable_departments(current_user)
    
    return render_template('admin_user_permissions.html', 
                                  users=manageable_users, 
                                  departments=manageable_departments)

# 更新用户权限
@bp.route('/update-user-permissions/<int:user_id>', methods=['POST'])
@login_required
def update_user_permissions(user_id):
    # 只有超级管理员和部门经理可以管理用户权限
    if current_user.role not in ['超级管理员', '部门经理']:
        return jsonify({
            'success': False,
            'message': '权限不足，只有超级管理员和部门经理可以管理用户权限'
        })
    
    # 检查用户是否有权限管理该用户
    from app.permissions import get_user_manageable_users
    manageable_users = get_user_manageable_users(current_user)
    manageable_user_ids = [user.id for user in manageable_users]
    
    if user_id not in manageable_user_ids:
        return jsonify({
            'success': False,
            'message': '权限不足，您无法管理该用户'
        })
    
    user = User.query.get_or_404(user_id)
    
    # 获取表单数据
    new_role = request.form.get('role')
    new_department_id = request.form.get('department_id')
    
    # 更新用户信息（只更新角色和部门，不更新状态）
    if new_role is not None:
        user.role = new_role
    
    if new_department_id == '':
        user.department_id = None
    elif new_department_id is not None:
        user.department_id = int(new_department_id)
    
    # 注意：不再更新 is_active 和 deleted 字段，保持用户当前状态不变
    
    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'用户 {user.username} 的权限已更新'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'更新失败: {str(e)}'
        })

# 获取导师所指导的实习生列表
@bp.route('/get-mentor-mentees/<int:mentor_id>', methods=['GET'])
@login_required
def get_mentor_mentees(mentor_id):
    # 只有超级管理员和部门经理可以查看导师的实习生列表
    if current_user.role not in ['超级管理员', '部门经理']:
        return jsonify({
            'success': False,
            'message': '权限不足，只有超级管理员和部门经理可以查看导师的实习生列表'
        })
    
    # 检查用户是否有权限管理该导师
    from app.permissions import get_user_manageable_users
    manageable_users = get_user_manageable_users(current_user)
    manageable_user_ids = [user.id for user in manageable_users]
    
    if mentor_id not in manageable_user_ids:
        return jsonify({
            'success': False,
            'message': '权限不足，您无法查看该导师的实习生列表'
        })
    
    mentor = User.query.get_or_404(mentor_id)
    
    # 获取该导师指导的所有实习生
    mentees = User.query.filter_by(mentor_id=mentor_id, deleted=False).all()
    
    # 构建返回数据
    mentees_data = []
    for mentee in mentees:
        mentees_data.append({
            'id': mentee.id,
            'username': mentee.username,
            'real_name': mentee.real_name,
            'department': {
                'id': mentee.department.id,
                'name': mentee.department.name
            } if mentee.department else None,
            'hire_date': mentee.hire_date.strftime('%Y-%m-%d') if mentee.hire_date else None,
            'employment_status': mentee.employment_status
        })
    
    return jsonify({
        'success': True,
        'mentees': mentees_data
    })

# 批量添加用户 - 文件上传方式
@bp.route('/users/upload', methods=['POST'])
@login_required
def upload_users_file():
    # 只有超级管理员可以批量添加用户
    if current_user.role != '超级管理员':
        return jsonify({
            'success_count': 0,
            'error_count': 1,
            'errors': ['权限不足，只有超级管理员可以批量添加用户']
        })
    
    if 'user_file' not in request.files:
        return jsonify({
            'success_count': 0,
            'error_count': 1,
            'errors': ['没有选择文件']
        })
    
    file = request.files['user_file']
    
    if file.filename == '':
        return jsonify({
            'success_count': 0,
            'error_count': 1,
            'errors': ['没有选择文件']
        })
    
    # 检查文件类型
    if not file.filename.lower().endswith(('.csv', '.xlsx', '.xls')):
        return jsonify({
            'success_count': 0,
            'error_count': 1,
            'errors': ['不支持的文件类型，请上传CSV或Excel文件']
        })
    
    # 保存文件
    filename = secure_filename(file.filename)
    upload_folder = os.path.join(current_app.instance_path, 'uploads')
    os.makedirs(upload_folder, exist_ok=True)
    file_path = os.path.join(upload_folder, filename)
    file.save(file_path)
    
    # 处理文件
    success_count = 0
    error_count = 0
    errors = []
    
    try:
        if filename.lower().endswith('.csv'):
            # 处理CSV文件
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.reader(f)
                headers = next(reader)  # 跳过标题行
                
                for row in reader:
                    if not row or all(not cell.strip() for cell in row):
                        continue
                        
                    try:
                        # 解析用户信息 - 只需要用户名、真实姓名和邮箱
                        username = row[0].strip() if len(row) > 0 else ''
                        real_name = row[1].strip() if len(row) > 1 else ''
                        email = row[2].strip() if len(row) > 2 else ''
                        
                        # 验证必填字段
                        if not username or not real_name or not email:
                            errors.append(f"行数据 '{','.join(row)}'：缺少必填字段")
                            error_count += 1
                            continue
                            
                        # 检查用户名是否已存在
                        if User.query.filter_by(username=username).first():
                            errors.append(f"用户名 '{username}' 已存在")
                            error_count += 1
                            continue
                            
                        # 检查邮箱是否已存在
                        if User.query.filter_by(email=email).first():
                            errors.append(f"邮箱 '{email}' 已存在")
                            error_count += 1
                            continue
                        
                        # 密码默认为用户名
                        password = username
                            
                        # 创建用户 - 角色和部门默认为空
                        user = User(
                            username=username,
                            real_name=real_name,
                            email=email,
                            role='',  # 角色默认为空
                            department_id=None,  # 部门默认为空
                            is_active=True,
                            deleted=False
                        )
                        user.set_password(password)
                        
                        db.session.add(user)
                        success_count += 1
                        
                    except Exception as e:
                        errors.append(f"处理行数据 '{','.join(row)}' 时出错: {str(e)}")
                        error_count += 1
                        continue
        else:
            # 处理Excel文件 - 这里简化处理，实际项目中可能需要安装openpyxl或xlrd
            return jsonify({
                'success_count': 0,
                'error_count': 1,
                'errors': ['Excel文件处理功能正在开发中，请使用CSV文件']
            })
            
        # 提交所有更改
        if success_count > 0:
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                errors.append(f'提交时出错: {str(e)}')
                success_count = 0
                error_count += 1
                
    finally:
        # 删除临时文件
        if os.path.exists(file_path):
            os.remove(file_path)
    
    # 返回JSON格式的结果
    return jsonify({
        'success_count': success_count,
        'error_count': error_count,
        'errors': errors
    })