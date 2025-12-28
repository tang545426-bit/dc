from app import create_app, db
from app.models import Department, User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    # 创建顶级部门
    top = Department(name='数据管理第一事业部')
    db.session.add(top)
    db.session.flush()

    industries = ['第一行业', '第二行业', '第三行业', '第四行业']
    directors = []
    for name in industries:
        dept = Department(name=name, parent_id=top.id)
        db.session.add(dept)
        db.session.flush()

        # 创建总监用户（密码统一 123456）
        director = User(
            username=f'{name}总监',
            role='行业总监',
            department_id=dept.id,
            is_active=True
        )
        director.set_password('123456')
        db.session.add(director)
        db.session.flush()

        # 设置部门负责人
        dept.manager_id = director.id
        directors.append(director)

    db.session.commit()
    print("默认部门结构和行业总监账号创建成功！")
    print("总监账号密码统一为：123456")