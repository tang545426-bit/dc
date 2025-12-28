from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from .. import db
from ..models import User, Project, Department, project_members
from ..forms import ProjectForm, ProjectMemberForm
from ..permissions import can_manage_project, get_user_manageable_projects

bp = Blueprint('project', __name__, url_prefix='/project')

@bp.route('/')
@login_required
def project_list():
    """项目列表"""
    # 获取筛选参数
    name_filter = request.args.get('name', '').strip()
    department_id_filter = request.args.get('department_id', type=int)
    industry_filter = request.args.get('industry', '').strip()
    status_filter = request.args.get('status', '').strip()
    manager_id_filter = request.args.get('manager_id', type=int)
    group_manager_id_filter = request.args.get('group_manager_id', type=int)
    
    # 获取用户可管理的项目
    projects = get_user_manageable_projects(current_user)
    
    # 应用筛选条件
    if name_filter:
        projects = [p for p in projects if name_filter.lower() in p.name.lower()]
    
    if department_id_filter:
        projects = [p for p in projects if p.department_id == department_id_filter]
    
    if industry_filter:
        projects = [p for p in projects if p.industry == industry_filter]
    
    if status_filter:
        if status_filter == 'active':
            projects = [p for p in projects if p.is_active]
        elif status_filter == 'inactive':
            projects = [p for p in projects if not p.is_active]
    
    if manager_id_filter:
        projects = [p for p in projects if p.project_manager_id == manager_id_filter]
    
    if group_manager_id_filter:
        projects = [p for p in projects if p.project_group_manager_id == group_manager_id_filter]
    
    # 获取所有项目经理，用于变更项目经理功能和筛选
    project_managers = User.query.filter_by(role='项目经理').all()
    
    # 获取所有项目群经理，用于筛选
    project_group_managers = User.query.filter_by(role='项目群经理').all()
    
    # 获取所有部门，用于筛选
    departments = []
    if current_user.role == '超级管理员':
        departments = Department.query.all()
    elif current_user.role == '部门经理':
        departments = Department.query.filter_by(id=current_user.department_id).all()
    
    return render_template('project_list.html', 
                          projects=projects, 
                          project_managers=project_managers,
                          project_group_managers=project_group_managers,
                          departments=departments)

@bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_project():
    """添加项目"""
    # 只有超级管理员、部门经理、行业总监、项目群经理可以创建项目
    if current_user.role not in ['超级管理员', '部门经理', '行业总监', '项目群经理']:
        flash('权限不足')
        return redirect(url_for('project.project_list'))
    
    form = ProjectForm()
    
    # 设置表单选项
    # 部门选项
    departments = []
    if current_user.role == '超级管理员':
        departments = Department.query.all()
    elif current_user.role == '部门经理':
        departments = Department.query.filter_by(id=current_user.department_id).all()
    
    form.department_id.choices = [(0, '请选择部门')]
    for dept in departments:
        form.department_id.choices.append((dept.id, dept.name))
    
    # 项目经理选项
    project_managers = User.query.filter_by(role='项目经理').all()
    form.project_manager_id.choices = [(0, '请选择项目经理')]
    for manager in project_managers:
        form.project_manager_id.choices.append((manager.id, manager.username))
    
    # 项目群经理选项
    project_group_managers = User.query.filter_by(role='项目群经理').all()
    form.project_group_manager_id.choices = [(0, '请选择项目群经理')]
    for manager in project_group_managers:
        form.project_group_manager_id.choices.append((manager.id, manager.username))
    
    # 父项目选项（项目群经理只能在自己负责的项目下创建子项目）
    parent_projects = []
    if current_user.role == '项目群经理':
        parent_projects = Project.query.filter_by(project_group_manager_id=current_user.id).all()
    
    form.parent_id.choices = [(0, '请选择父项目')]
    for project in parent_projects:
        form.parent_id.choices.append((project.id, project.name))
    
    if form.validate_on_submit():
        project = Project(
            name=form.name.data,
            description=form.description.data,
            industry=form.industry.data,
            department_id=form.department_id.data if form.department_id.data != 0 else None,
            parent_id=form.parent_id.data if form.parent_id.data != 0 else None,
            project_manager_id=form.project_manager_id.data if form.project_manager_id.data != 0 else None,
            project_group_manager_id=form.project_group_manager_id.data if form.project_group_manager_id.data != 0 else None,
            is_active=True
        )
        db.session.add(project)
        db.session.commit()
        flash('项目创建成功')
        return redirect(url_for('project.project_list'))
    
    return render_template('project_add.html', form=form, 
                          departments=departments, 
                          project_managers=project_managers,
                          project_group_managers=project_group_managers,
                          parent_projects=parent_projects)

@bp.route('/edit/<int:project_id>', methods=['GET', 'POST'])
@login_required
def edit_project(project_id):
    """编辑项目"""
    if not can_manage_project(current_user, project_id):
        flash('权限不足')
        return redirect(url_for('project.project_list'))
    
    project = Project.query.get_or_404(project_id)
    form = ProjectForm(obj=project)
    
    # 设置表单选项
    # 部门选项
    departments = []
    if current_user.role == '超级管理员':
        departments = Department.query.all()
    elif current_user.role == '部门经理':
        departments = Department.query.filter_by(id=current_user.department_id).all()
    
    form.department_id.choices = [(0, '请选择部门')]
    for dept in departments:
        form.department_id.choices.append((dept.id, dept.name))
    
    # 项目经理选项
    project_managers = User.query.filter_by(role='项目经理').all()
    form.project_manager_id.choices = [(0, '请选择项目经理')]
    for manager in project_managers:
        form.project_manager_id.choices.append((manager.id, manager.username))
    
    # 项目群经理选项
    project_group_managers = User.query.filter_by(role='项目群经理').all()
    form.project_group_manager_id.choices = [(0, '请选择项目群经理')]
    for manager in project_group_managers:
        form.project_group_manager_id.choices.append((manager.id, manager.username))
    
    # 父项目选项（项目群经理只能在自己负责的项目下创建子项目）
    parent_projects = []
    if current_user.role == '项目群经理':
        parent_projects = Project.query.filter_by(project_group_manager_id=current_user.id).all()
    
    form.parent_id.choices = [(0, '请选择父项目')]
    for p in parent_projects:
        form.parent_id.choices.append((p.id, p.name))
    
    if form.validate_on_submit():
        project.name = form.name.data
        project.code = form.code.data
        project.description = form.description.data
        project.industry = form.industry.data
        project.department_id = form.department_id.data if form.department_id.data != 0 else None
        project.parent_id = form.parent_id.data if form.parent_id.data != 0 else None
        project.project_manager_id = form.project_manager_id.data if form.project_manager_id.data != 0 else None
        project.project_group_manager_id = form.project_group_manager_id.data if form.project_group_manager_id.data != 0 else None
        project.status = form.status.data
        project.priority = form.priority.data
        project.start_date = form.start_date.data
        project.end_date = form.end_date.data
        project.is_active = form.is_active.data
        
        db.session.commit()
        flash('项目更新成功')
        return redirect(url_for('project.project_list'))
    
    # 设置当前值
    if project.department_id:
        form.department_id.data = project.department_id
    if project.project_manager_id:
        form.project_manager_id.data = project.project_manager_id
    if project.project_group_manager_id:
        form.project_group_manager_id.data = project.project_group_manager_id
    if project.parent_id:
        form.parent_id.data = project.parent_id
    
    return render_template('project_edit.html', form=form, project=project,
                          departments=departments, 
                          project_managers=project_managers,
                          project_group_managers=project_group_managers,
                          parent_projects=parent_projects)
    
    # 获取可添加的用户列表（排除已添加的成员）
    existing_member_ids = [member.id for member in project.members]
    available_users = User.query.filter(
        User.role.in_(['项目经理', '实施顾问', '实习生']),
        ~User.id.in_(existing_member_ids)
    ).all()
    
    return render_template('project_edit.html', form=form, project=project,
                          departments=departments, 
                          project_managers=project_managers,
                          project_group_managers=project_group_managers,
                          parent_projects=parent_projects,
                          available_users=available_users)

@bp.route('/members/<int:project_id>')
@login_required
def project_members(project_id):
    """项目成员管理"""
    if not can_manage_project(current_user, project_id):
        flash('权限不足')
        return redirect(url_for('project.project_list'))
    
    project = Project.query.get_or_404(project_id)
    
    # 获取可添加的用户列表（排除已添加的成员）
    existing_member_ids = [member.id for member in project.members]
    available_users = User.query.filter(
        User.role.in_(['项目经理', '实施顾问', '实习生']),
        ~User.id.in_(existing_member_ids)
    ).all()
    
    # 创建添加成员表单
    add_member_form = ProjectMemberForm()
    add_member_form.user_id.choices = [(str(user.id), f"{user.username} ({user.role})") for user in available_users]
    
    # 创建移除成员表单
    from flask_wtf import FlaskForm
    remove_member_form = FlaskForm()
    
    return render_template('project_members.html', 
                          project=project, 
                          add_member_form=add_member_form,
                          remove_member_form=remove_member_form)

@bp.route('/add_member/<int:project_id>', methods=['POST'])
@login_required
def add_project_member(project_id):
    """添加项目成员"""
    if not can_manage_project(current_user, project_id):
        flash('权限不足')
        return redirect(url_for('project.project_list'))
    
    project = Project.query.get_or_404(project_id)
    
    # 获取可添加的用户列表（排除已添加的成员）
    existing_member_ids = [member.id for member in project.members]
    available_users = User.query.filter(
        User.role.in_(['项目经理', '实施顾问', '实习生']),
        ~User.id.in_(existing_member_ids)
    ).all()
    
    form = ProjectMemberForm()
    form.user_id.choices = [(str(user.id), f"{user.username} ({user.role})") for user in available_users]
    
    if form.validate_on_submit():
        user_id = form.user_id.data
        user = User.query.get(user_id)
        
        if user and user not in project.members:
            project.members.append(user)
            db.session.commit()
            flash(f'{user.username} 已添加到项目')
        else:
            flash('用户已是项目成员或用户不存在')
    
    return redirect(url_for('project.project_members', project_id=project_id))

@bp.route('/remove_member/<int:project_id>', methods=['POST'])
@login_required
def remove_project_member(project_id):
    """移除项目成员"""
    if not can_manage_project(current_user, project_id):
        return jsonify({
            'success': False,
            'message': '权限不足'
        })
    
    project = Project.query.get_or_404(project_id)
    user_id = request.form.get('user_id')
    
    if user_id:
        user = User.query.get(user_id)
        if user and user in project.members:
            project.members.remove(user)
            db.session.commit()
            return jsonify({
                'success': True,
                'message': f'{user.username} 已从项目中移除'
            })
        else:
            return jsonify({
                'success': False,
                'message': '用户不存在或不是项目成员'
            })
    else:
        return jsonify({
            'success': False,
            'message': '未提供用户ID'
        })

@bp.route('/<int:project_id>/change_manager', methods=['POST'])
@login_required
def change_project_manager(project_id):
    """变更项目经理"""
    if not can_manage_project(current_user, project_id):
        return jsonify({
            'success': False,
            'message': '权限不足'
        })
    
    project = Project.query.get_or_404(project_id)
    new_manager_id = request.form.get('manager_id')
    
    if not new_manager_id:
        return jsonify({
            'success': False,
            'message': '请选择新的项目经理'
        })
    
    new_manager = User.query.get(new_manager_id)
    if not new_manager or new_manager.role != '项目经理':
        return jsonify({
            'success': False,
            'message': '所选用户不是项目经理'
        })
    
    # 记录原项目经理
    old_manager_name = project.project_manager.username if project.project_manager else '无'
    
    # 更新项目经理
    project.project_manager_id = new_manager_id
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'项目经理已从 {old_manager_name} 变更为 {new_manager.username}'
    })

@bp.route('/search/managers', methods=['GET'])
@login_required
def search_project_managers():
    """搜索项目经理，排除当前项目的项目经理"""
    query = request.args.get('q', '')
    project_id = request.args.get('project_id', type=int)
    
    if not query or len(query) < 1:  # 降低最小搜索字符数，支持更灵活的搜索
        return jsonify({'managers': []})
    
    # 获取当前项目的项目经理ID
    current_manager_id = None
    if project_id:
        project = Project.query.get(project_id)
        if project:
            current_manager_id = project.project_manager_id
    
    # 模糊搜索项目经理，支持用户名、姓名、部门等多字段搜索
    search_pattern = f'%{query}%'
    managers_query = User.query.filter(
        User.role == '项目经理'
    ).filter(
        db.or_(
            User.username.ilike(search_pattern),
            User.email.ilike(search_pattern),
            # 如果User模型有real_name字段，可以添加
            # User.real_name.ilike(search_pattern),
        )
    )
    
    # 如果有当前项目经理，排除它
    if current_manager_id:
        managers_query = managers_query.filter(User.id != current_manager_id)
    
    # 增加搜索结果数量限制
    managers = managers_query.limit(20).all()
    
    result = []
    for manager in managers:
        # 高亮显示匹配的部分
        username = manager.username
        email = manager.email
        department = manager.department.name if manager.department else '无部门'
        
        # 计算匹配度，用于排序
        match_score = 0
        if query.lower() in username.lower():
            match_score += 10
        if query.lower() in email.lower():
            match_score += 5
        if query.lower() in department.lower():
            match_score += 3
            
        result.append({
            'id': manager.id,
            'username': username,
            'email': email,
            'department': department,
            'match_score': match_score
        })
    
    # 按匹配度排序
    result.sort(key=lambda x: x['match_score'], reverse=True)
    
    return jsonify({'managers': result})

@bp.route('/search/users', methods=['GET'])
@login_required
def search_users():
    """搜索用户，用于添加项目成员"""
    query = request.args.get('q', '')
    
    if not query or len(query) < 2:
        return jsonify({'users': []})
    
    # 模糊搜索用户，支持用户名、邮箱、部门等多字段搜索
    search_pattern = f'%{query}%'
    users_query = User.query.filter(
        db.or_(
            User.username.ilike(search_pattern),
            User.email.ilike(search_pattern),
            # 如果User模型有real_name字段，可以添加
            # User.real_name.ilike(search_pattern),
        )
    )
    
    # 限制搜索结果数量
    users = users_query.limit(50).all()
    
    result = []
    for user in users:
        # 计算匹配度，用于排序
        match_score = 0
        if query.lower() in user.username.lower():
            match_score += 10
        if query.lower() in user.email.lower():
            match_score += 5
        if user.department and query.lower() in user.department.name.lower():
            match_score += 3
            
        result.append({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'department': user.department.name if user.department else '无部门',
            'role': user.role,
            'match_score': match_score
        })
    
    # 按匹配度排序
    result.sort(key=lambda x: x['match_score'], reverse=True)
    
    return jsonify({'users': result})

@bp.route('/get_all_users', methods=['GET'])
@login_required
def get_all_users():
    """获取所有用户，用于添加项目成员"""
    users = User.query.all()
    
    result = []
    for user in users:
        result.append({
            'id': user.id,
            'username': user.username,
            'real_name': user.real_name,
            'email': user.email,
            'department': user.department.name if user.department else '无部门',
            'role': user.role
        })
    
    # 按用户名排序
    result.sort(key=lambda x: x['username'])
    
    response = jsonify({'users': result})
    response.headers['Content-Type'] = 'application/json; charset=utf-8'
    return response

@bp.route('/<int:project_id>/add_members', methods=['GET', 'POST'])
@login_required
def add_members(project_id):
    """批量添加项目成员"""
    if not can_manage_project(current_user, project_id):
        if request.method == 'GET':
            flash('权限不足')
            return redirect(url_for('project.project_members', project_id=project_id))
        else:
            return jsonify({'success': False, 'message': '权限不足'})
    
    project = Project.query.get_or_404(project_id)
    
    # GET请求：返回添加成员页面
    if request.method == 'GET':
        # 获取可添加的用户列表（排除已添加的成员）
        existing_member_ids = [member.id for member in project.members]
        available_users = User.query.filter(
            User.role.in_(['项目经理', '实施顾问', '实习生']),
            ~User.id.in_(existing_member_ids)
        ).all()
        
        return render_template('add_project_members.html', 
                              project=project, 
                              available_users=available_users)
    
    # POST请求：处理添加成员逻辑
    # 处理JSON请求
    if request.is_json:
        data = request.get_json()
        user_ids = data.get('user_ids', [])
    else:
        # 处理表单请求
        user_ids = request.form.getlist('user_ids')
        # 转换为整数
        user_ids = [int(uid) for uid in user_ids if uid.isdigit()]
    
    if not user_ids:
        return jsonify({'success': False, 'message': '请选择要添加的用户'})
    
    added_users = []
    already_members = []
    
    for user_id in user_ids:
        user = User.query.get(user_id)
        if not user:
            continue
            
        if user in project.members:
            already_members.append(user.username)
        else:
            project.members.append(user)
            added_users.append(user.username)
    
    db.session.commit()
    
    message = ''
    if added_users:
        message += f'成功添加 {len(added_users)} 名成员: {", ".join(added_users)}'
    if already_members:
        if message:
            message += '; '
        message += f'以下用户已是项目成员: {", ".join(already_members)}'
    
    response = jsonify({
        'success': True, 
        'message': message
    })
    response.headers['Content-Type'] = 'application/json; charset=utf-8'
    return response

@bp.route('/<int:project_id>/delete', methods=['POST'])
@login_required
def delete_project(project_id):
    """标记删除项目"""
    if not can_manage_project(current_user, project_id):
        return jsonify({'success': False, 'message': '权限不足'})
    
    project = Project.query.get_or_404(project_id)
    
    # 标记为已删除
    project.deleted = True
    db.session.commit()
    
    return jsonify({'success': True, 'message': f'项目 "{project.name}" 已标记删除'})

@bp.route('/<int:project_id>/add_member/<int:user_id>', methods=['POST'])
@login_required
def add_member_to_project(project_id, user_id):
    """添加项目成员API"""
    if not can_manage_project(current_user, project_id):
        return jsonify({'success': False, 'message': '权限不足'})
    
    project = Project.query.get_or_404(project_id)
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'})
    
    if user in project.members:
        return jsonify({'success': False, 'message': '用户已是项目成员'})
    
    project.members.append(user)
    db.session.commit()
    
    return jsonify({'success': True, 'message': f'{user.username} 已添加到项目'})

@bp.route('/<int:project_id>/remove_member/<int:user_id>', methods=['POST'])
@login_required
def remove_member_from_project(project_id, user_id):
    """移除项目成员API"""
    if not can_manage_project(current_user, project_id):
        return jsonify({'success': False, 'message': '权限不足'})
    
    project = Project.query.get_or_404(project_id)
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'})
    
    if user not in project.members:
        return jsonify({'success': False, 'message': '用户不是项目成员'})
    
    # 不能移除项目经理
    if user.id == project.manager_id:
        return jsonify({'success': False, 'message': '不能移除项目经理'})
    
    project.members.remove(user)
    db.session.commit()
    
    return jsonify({'success': True, 'message': f'{user.username} 已从项目中移除'})