from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from datetime import datetime, date
import os

db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'change-this-to-a-strong-secret-key-2025'
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        'DATABASE_URL',
        'mysql+pymysql://root:liliao1122@localhost:3306/daily_report'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = os.path.join(app.static_folder, 'uploads')
    app.config['JSON_AS_ASCII'] = False  # 确保JSON响应使用UTF-8编码而不是ASCII
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    # 关键修正：使用带主蓝图前缀的端点
    login_manager.login_view = 'main.auth.login'
    login_manager.login_message = '请先登录'
    migrate.init_app(app, db)
    csrf.init_app(app)

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # 注册自定义过滤器
    @app.template_filter('days_ago')
    def days_ago(date_str):
        """计算日期距离今天多少天"""
        if not date_str:
            return "未知日期"
        
        try:
            # 尝试解析日期字符串
            if isinstance(date_str, str):
                # 处理多种日期格式
                if '-' in date_str:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                else:
                    # 尝试其他格式
                    date_obj = datetime.strptime(date_str, '%Y/%m/%d').date()
            else:
                date_obj = date_str
            
            today = date.today()
            delta = today - date_obj
            
            if delta.days == 0:
                return "今天"
            elif delta.days == 1:
                return "昨天"
            elif delta.days == 2:
                return "前天"
            elif delta.days < 7:
                return f"{delta.days}天前"
            elif delta.days < 30:
                weeks = delta.days // 7
                return f"{weeks}周前"
            elif delta.days < 365:
                months = delta.days // 30
                return f"{months}个月前"
            else:
                years = delta.days // 365
                return f"{years}年前"
        except Exception as e:
            print(f"日期解析错误: {e}, 日期字符串: {date_str}")
            return str(date_str)
    
    # 注册拆分后的路由蓝图
    from .routes import main_bp
    app.register_blueprint(main_bp)
    
    # 注册新的蓝图
    from .routes.project import bp as project_bp
    app.register_blueprint(project_bp)
    
    from .routes.approval import bp as approval_bp
    app.register_blueprint(approval_bp)

    return app