from datetime import datetime, timedelta
from .models import DailyReport

def generate_weekly_report(user_id, year, week_num):
    # 计算周一日期
    first_day_of_year = datetime(year, 1, 1)
    days_to_monday = (7 - first_day_of_year.weekday()) % 7 + (week_num - 1) * 7
    start_date = first_day_of_year + timedelta(days=days_to_monday)
    end_date = start_date + timedelta(days=6)

    reports = DailyReport.query.filter(
        DailyReport.user_id == user_id,
        DailyReport.date.between(start_date.date(), end_date.date())
    ).order_by(DailyReport.date).all()

    content = "<h2>周报（{start} ~ {end}）</h2>".format(
        start=start_date.strftime('%Y-%m-%d'),
        end=end_date.strftime('%Y-%m-%d')
    )
    for r in reports:
        content += f"<h3>{r.date} 日报</h3>{r.content}<hr>"
    if not reports:
        content += "<p>本周无日报记录</p>"
    return content