from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, DateField, HiddenField, SelectField, IntegerField, FileField, ValidationError
from wtforms.validators import DataRequired, Length, EqualTo, Email, Optional
import re

# 自定义验证器：用户名只能包含字母和数字
def validate_username_alphanumeric(form, field):
    if not re.match(r'^[a-zA-Z0-9]+$', field.data):
        raise ValidationError('用户名只能包含字母和数字')

class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), validate_username_alphanumeric])
    password = PasswordField('密码', validators=[DataRequired()])
    submit = SubmitField('登录')

class RegisterForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(3, 20), validate_username_alphanumeric])
    real_name = StringField('姓名', validators=[DataRequired(), Length(2, 20)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    password = PasswordField('密码', validators=[DataRequired()])
    confirm = PasswordField('确认密码', validators=[DataRequired(), EqualTo('password')])
    hire_date = DateField('入职日期', validators=[Optional()])
    role = HiddenField('角色', default='实施顾问')
    department = HiddenField('部门')
    submit = SubmitField('注册')

class UserForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(3, 20), validate_username_alphanumeric])
    real_name = StringField('姓名', validators=[DataRequired(), Length(2, 20)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    role = SelectField('角色', choices=[
        ('超级管理员', '超级管理员'),
        ('部门经理', '部门经理'),
        ('行业总监', '行业总监'),
        ('项目群经理', '项目群经理'),
        ('项目经理', '项目经理'),
        ('实施顾问', '实施顾问'),
        ('实习生', '实习生')
    ], validators=[DataRequired()])
    department_id = SelectField('部门', coerce=int, validators=[Optional()])
    mentor_id = SelectField('导师', coerce=int, validators=[Optional()])
    industry = StringField('所属行业', validators=[Optional()])
    hire_date = DateField('入职日期', validators=[Optional()])
    employment_status = SelectField('人员标签', choices=[
        ('未转正', '未转正'),
        ('已转正', '已转正')
    ], validators=[Optional()])
    confirmation_date = DateField('转正日期', validators=[Optional()])
    is_mentor = SelectField('是否导师', choices=[
        (1, '是'),
        (0, '否')
    ], coerce=int, default=0)
    is_active = SelectField('状态', choices=[(1, '启用'), (0, '停用')], coerce=int, default=1)
    submit = SubmitField('保存')

class SimpleUserForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(3, 20), validate_username_alphanumeric])
    real_name = StringField('姓名', validators=[DataRequired(), Length(2, 20)])
    email = StringField('邮箱', validators=[DataRequired(), Email()])
    submit = SubmitField('保存')

class ProjectForm(FlaskForm):
    name = StringField('项目名称', validators=[DataRequired()])
    code = StringField('项目编号', validators=[Optional()])
    description = TextAreaField('项目描述')
    industry = SelectField('所属行业', choices=[
        ('', '请选择行业'),
        ('金融', '金融'),
        ('电信', '电信'),
        ('政府', '政府'),
        ('教育', '教育'),
        ('医疗', '医疗'),
        ('能源', '能源'),
        ('交通', '交通'),
        ('制造', '制造'),
        ('零售', '零售'),
        ('其他', '其他')
    ], validators=[Optional()])
    department_id = SelectField('所属部门', coerce=int, validators=[Optional()])
    parent_id = SelectField('父项目', coerce=int, validators=[Optional()])
    project_manager_id = SelectField('项目经理', coerce=int, validators=[Optional()])
    project_group_manager_id = SelectField('项目群经理', coerce=int, validators=[Optional()])
    status = SelectField('项目状态', choices=[
        ('规划中', '规划中'),
        ('进行中', '进行中'),
        ('已暂停', '已暂停'),
        ('已完成', '已完成'),
        ('已取消', '已取消')
    ], default='规划中')
    priority = SelectField('优先级', choices=[
        ('低', '低'),
        ('中', '中'),
        ('高', '高'),
        ('紧急', '紧急')
    ], default='中')
    start_date = DateField('开始日期', validators=[Optional()])
    end_date = DateField('结束日期', validators=[Optional()])
    is_active = SelectField('状态', choices=[(1, '启用'), (0, '停用')], coerce=int, default=1)
    submit = SubmitField('保存')

class DailyReportForm(FlaskForm):
    content = TextAreaField('日报内容')
    summary = TextAreaField('今日总结')
    plan = TextAreaField('明日计划')
    date = DateField('日期', validators=[DataRequired()])
    project_id = SelectField('所属项目', coerce=int, validators=[DataRequired()])
    attachments = FileField('附件')
    submit = SubmitField('提交')

class ApprovalForm(FlaskForm):
    notes = TextAreaField('审批备注')
    submit = SubmitField('提交')

class ProjectMemberForm(FlaskForm):
    user_id = SelectField('选择用户', coerce=int, validators=[DataRequired()])
    submit = SubmitField('添加成员')

class SubmitDraftForm(FlaskForm):
    submit = SubmitField('提交')