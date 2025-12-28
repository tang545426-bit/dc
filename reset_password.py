from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    # 列出所有用户，让你确认
    users = User.query.all()
    print("当前所有用户：")
    for u in users:
        print(f"- {u.username} (role: {u.role}, active: {u.is_active})")

    # 请输入你要重置密码的用户名
    username = input("\n请输入要重置密码的用户名（通常是 admin）：").strip()
    user = User.query.filter_by(username=username).first()
    if not user:
        print("用户不存在！")
    else:
        new_password = input(f"请输入 {username} 的新密码（建议 123456）：").strip()
        if not new_password:
            new_password = "123456"  # 默认密码
        user.password_hash = generate_password_hash(new_password)
        db.session.commit()
        print(f"{username} 的密码已成功重置为：{new_password}")
        print("现在可以用新密码登录了！")