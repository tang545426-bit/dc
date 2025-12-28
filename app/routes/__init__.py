from flask import Blueprint

# 导入所有子模块的蓝图
from .auth import bp as auth_bp
from .common import bp as common_bp
from .daily import bp as daily_bp
from .report import bp as report_bp
from .admin_user import bp as admin_user_bp
from .admin_dept import bp as admin_dept_bp

# 主蓝图（可选，用于挂载所有子蓝图）
main_bp = Blueprint('main', __name__)

# 注册子蓝图（可选前缀）
main_bp.register_blueprint(auth_bp)
main_bp.register_blueprint(common_bp)
main_bp.register_blueprint(daily_bp)
main_bp.register_blueprint(report_bp)
main_bp.register_blueprint(admin_user_bp, url_prefix='/admin')
main_bp.register_blueprint(admin_dept_bp, url_prefix='/admin')
