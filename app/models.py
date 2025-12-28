from . import db
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

class Department(db.Model):
    __tablename__ = 'department'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('department.id'))
    manager_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # 部门负责人
    
    # 明确指定外键关系，避免歧义
    parent = db.relationship('Department', remote_side=[id], backref='children')
    manager = db.relationship('User', foreign_keys=[manager_id], backref='managed_departments')

    def get_full_path(self):
        path = []
        current = self
        while current:
            path.append(current.name)
            current = current.parent
        return ' > '.join(reversed(path))

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    real_name = db.Column(db.String(80))  # 真实姓名
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(50), default='实施顾问')  # 超级管理员, 部门经理, 行业总监, 项目群经理, 项目经理, 实施顾问, 实习生
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'))
    is_active = db.Column(db.Boolean, default=True)  # 是否启用（停用时为False）
    deleted = db.Column(db.Boolean, default=False)  # 是否删除（删除时为True）
    
    # 新增字段
    mentor_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # 导师ID，实习生必须绑定导师
    industry = db.Column(db.String(100))  # 所属行业，用于行业总监管理
    hire_date = db.Column(db.Date)  # 入职日期
    employment_status = db.Column(db.String(20), default='未转正')  # 人员标签：已转正、未转正
    confirmation_date = db.Column(db.Date)  # 转正日期，只有已转正的才有值
    is_mentor = db.Column(db.Boolean, default=False)  # 是否为导师
    
    # 明确指定外键，避免歧义
    department = db.relationship('Department', foreign_keys=[department_id], backref='users')
    mentor = db.relationship('User', remote_side=[id], backref='mentees')  # 导师关系

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def joined_project_date(self, project):
        """获取用户加入项目的日期"""
        # 这里简化处理，实际项目中可以在project_members关联表中添加joined_at字段
        # 返回项目创建日期作为默认值
        return project.created_at.strftime('%Y-%m-%d') if project.created_at else '未知'

class Project(db.Model):
    __tablename__ = 'project'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(50))  # 项目编号
    description = db.Column(db.Text)
    industry = db.Column(db.String(100))  # 所属行业
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'))  # 所属部门
    parent_id = db.Column(db.Integer, db.ForeignKey('project.id'))  # 父项目ID，用于支持子项目
    manager_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # 项目经理ID
    project_manager_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # 项目经理ID（兼容性）
    project_group_manager_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # 项目群经理ID
    status = db.Column(db.String(20), default='规划中')  # 项目状态：规划中、进行中、已暂停、已完成、已取消
    priority = db.Column(db.String(10), default='中')  # 优先级：低、中、高、紧急
    start_date = db.Column(db.Date)  # 开始日期
    end_date = db.Column(db.Date)  # 结束日期
    is_active = db.Column(db.Boolean, default=True)
    deleted = db.Column(db.Boolean, default=False)  # 标记删除
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    department = db.relationship('Department', backref='projects')
    manager = db.relationship('User', foreign_keys=[manager_id], backref='managed_projects_new')
    project_manager = db.relationship('User', foreign_keys=[project_manager_id], backref='managed_projects')
    project_group_manager = db.relationship('User', foreign_keys=[project_group_manager_id], backref='managed_project_groups')
    parent = db.relationship('Project', remote_side=[id], backref='children')
    members = db.relationship('User', secondary='project_members', backref='joined_projects')
    
    @property
    def days_since_start(self):
        """计算项目开始以来的天数"""
        if not self.start_date:
            return 0
        from datetime import date
        return (date.today() - self.start_date).days

# 项目成员关联表
project_members = db.Table(
    'project_members',
    db.Column('project_id', db.Integer, db.ForeignKey('project.id'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('role_in_project', db.String(50), default='成员')  # 在项目中的角色
)

class DailyReport(db.Model):
    __tablename__ = 'daily_report'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'))  # 所属项目
    date = db.Column(db.Date, nullable=False)
    content = db.Column(db.Text, nullable=False)
    summary = db.Column(db.Text)
    plan = db.Column(db.Text)
    status = db.Column(db.String(20), default='draft')  # draft, pending, mentor_approved, pm_approved, pgm_approved, id_approved, rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 审批相关字段
    mentor_approved_at = db.Column(db.DateTime)  # 导师审批时间
    mentor_approval_notes = db.Column(db.Text)  # 导师审批备注
    mentor_rejected_at = db.Column(db.DateTime)  # 导师驳回时间
    mentor_rejected_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # 导师驳回人
    
    pm_approved_at = db.Column(db.DateTime)  # 项目经理审批时间
    pm_approval_notes = db.Column(db.Text)  # 项目经理审批备注
    pm_rejected_at = db.Column(db.DateTime)  # 项目经理驳回时间
    pm_rejected_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # 项目经理驳回人
    
    ppm_approved_at = db.Column(db.DateTime)  # 父项目项目经理审批时间
    ppm_approval_notes = db.Column(db.Text)  # 父项目项目经理审批备注
    ppm_rejected_at = db.Column(db.DateTime)  # 父项目项目经理驳回时间
    ppm_rejected_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # 父项目项目经理驳回人
    
    pgm_approved_at = db.Column(db.DateTime)  # 项目群经理审批时间
    pgm_approval_notes = db.Column(db.Text)  # 项目群经理审批备注
    pgm_rejected_at = db.Column(db.DateTime)  # 项目群经理驳回时间
    pgm_rejected_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # 项目群经理驳回人
    
    id_approved_at = db.Column(db.DateTime)  # 行业总监审批时间
    id_approval_notes = db.Column(db.Text)  # 行业总监审批备注
    id_rejected_at = db.Column(db.DateTime)  # 行业总监驳回时间
    id_rejected_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # 行业总监驳回人
    
    final_approved_at = db.Column(db.DateTime)  # 最终审批时间
    final_approved_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # 最终审批人
    final_approval_notes = db.Column(db.Text)  # 最终审批备注
    final_rejected_at = db.Column(db.DateTime)  # 最终驳回时间
    final_rejected_by = db.Column(db.Integer, db.ForeignKey('user.id'))  # 最终驳回人
    
    # 关系
    user = db.relationship('User', foreign_keys=[user_id], backref='reports')
    project = db.relationship('Project', backref='reports')
    final_approver = db.relationship('User', foreign_keys=[final_approved_by], backref='approved_reports')

class Comment(db.Model):
    __tablename__ = 'comment'
    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('daily_report.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    report = db.relationship('DailyReport', backref='comments')
    user = db.relationship('User')

class Attachment(db.Model):
    __tablename__ = 'attachment'
    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('daily_report.id'), nullable=False)
    filename = db.Column(db.String(200), nullable=False)
    path = db.Column(db.String(300), nullable=False)