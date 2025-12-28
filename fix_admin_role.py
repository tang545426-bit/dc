#!/usr/bin/env python
"""
修复admin用户角色
"""
from app import create_app, db
from app.models import User

def fix_admin_role():
    app = create_app()
    with app.app_context():
        admin_user = User.query.filter_by(username='admin').first()
        if admin_user:
            admin_user.role = '超级管理员'
            db.session.commit()
            print(f"已将用户 {admin_user.username} 的角色更新为 '{admin_user.role}'")
        else:
            print("未找到admin用户")

if __name__ == '__main__':
    fix_admin_role()