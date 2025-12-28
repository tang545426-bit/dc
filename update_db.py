from app import create_app, db
from app.models import User
from datetime import date

app = create_app()
with app.app_context():
    users = User.query.all()
    print(f'Updating {len(users)} users...')
    
    for user in users:
        # Set default values if they are None
        if user.employment_status is None:
            user.employment_status = '未转正'
        
        if user.is_mentor is None:
            user.is_mentor = False
        
        # For demo purposes, let's make admin a mentor and mark as confirmed
        if user.username == 'admin':
            user.is_mentor = True
            user.employment_status = '已转正'
            user.confirmation_date = date(2023, 1, 1)
        
        # Set a sample hire date if not set
        if user.hire_date is None:
            user.hire_date = date(2023, 1, 1)
    
    db.session.commit()
    print('Database updated successfully!')
    
    # Verify the updates
    mentors = User.query.filter_by(is_mentor=True).all()
    print(f'Total mentors: {len(mentors)}')
    for m in mentors:
        print(f'Mentor: {m.username} ({m.role}) - {m.employment_status}')
    
    confirmed_users = User.query.filter_by(employment_status='已转正').all()
    print(f'Total confirmed users: {len(confirmed_users)}')
    for u in confirmed_users:
        print(f'Confirmed user: {u.username} ({u.role})')