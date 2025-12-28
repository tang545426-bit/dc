from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user, login_user, logout_user
from .. import db
from ..models import User
from ..forms import LoginForm, RegisterForm

bp = Blueprint('auth', __name__)

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.common.dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.is_active and user.check_password(form.password.data):
            login_user(user)
            # 登录成功后重定向到仪表盘（带 main 前缀）
            return redirect(url_for('main.common.dashboard'))
        flash('用户名、密码错误或账号已停用')
    return render_template('login.html', form=form)

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated and current_user.role != 'admin':
        return redirect(url_for('main.common.dashboard'))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(username=form.username.data).first():
            flash('用户名已存在')
        elif User.query.filter_by(email=form.email.data).first():
            flash('邮箱已存在')
        else:
            user = User(username=form.username.data, real_name=form.real_name.data, email=form.email.data, role=form.role.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash('注册成功')
            return redirect(url_for('main.auth.login'))
    return render_template('register.html', form=form)

@bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.auth.login'))

@bp.route('/update_profile', methods=['POST'])
@login_required
def update_profile():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'success': False, 'message': '无效的请求数据'}), 400
        
        real_name = data.get('real_name', '').strip()
        email = data.get('email', '').strip()
        
        # 验证必填字段
        if not real_name:
            return jsonify({'success': False, 'message': '请填写姓名'}), 400
        
        if not email:
            return jsonify({'success': False, 'message': '请填写邮箱'}), 400
        
        # 检查邮箱是否已被其他用户使用
        existing_user = User.query.filter(User.email == email, User.id != current_user.id).first()
        if existing_user:
            return jsonify({'success': False, 'message': '邮箱已被其他用户使用'}), 400
        
        # 更新用户信息
        current_user.real_name = real_name
        current_user.email = email
        db.session.commit()
        
        # 打印调试信息
        print(f"用户 {current_user.username} 更新了个人信息: real_name={real_name}, email={email}")
        
        return jsonify({'success': True, 'message': '个人信息更新成功'})
    
    except Exception as e:
        db.session.rollback()
        print(f"更新个人信息时出错: {str(e)}")
        return jsonify({'success': False, 'message': f'更新失败: {str(e)}'}), 500

@bp.route('/test_profile')
@login_required
def test_profile():
    return render_template('test_profile_frontend.html')

@bp.route('/test_profile_original')
@login_required
def test_profile_original():
    return render_template('test_profile_update.html')