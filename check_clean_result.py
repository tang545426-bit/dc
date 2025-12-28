from app import create_app, db
from app.models import User, Department, Project, DailyReport

app = create_app()
with app.app_context():
    print(f'用户数量: {User.query.count()}')
    print(f'部门数量: {Department.query.count()}')
    print(f'项目数量: {Project.query.count()}')
    print(f'日报数量: {DailyReport.query.count()}')
    
    admin = User.query.filter_by(username='admin').first()
    print(f'Admin用户: {admin.username if admin else "None"}')
    
    # 显示部门列表
    departments = Department.query.all()
    print('\n部门列表:')
    for dept in departments:
        print(f'- {dept.name} (ID: {dept.id})')
        if dept.parent_id:
            parent = Department.query.get(dept.parent_id)
            print(f'  父部门: {parent.name if parent else "None"}')
        if dept.manager_id:
            manager = User.query.get(dept.manager_id)
            print(f'  负责人: {manager.username if manager else "None"}')