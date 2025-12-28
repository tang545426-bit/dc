# 日报系统安装部署手册

## 目录
1. [系统概述](#系统概述)
2. [环境要求](#环境要求)
3. [安装方式](#安装方式)
4. [手动安装步骤](#手动安装步骤)
5. [Docker安装](#docker安装)
6. [配置说明](#配置说明)
7. [常见问题](#常见问题)

## 系统概述

日报系统是一个基于Flask的Web应用，用于管理日报提交、审批和项目人员管理。系统支持多种用户角色，包括实习生、导师、部门经理、行业总监和管理员。

主要功能：
- 日报提交与审批
- 项目管理与人员分配
- 部门与用户管理
- 数据统计与报表

## 环境要求

### 基础环境
- Python 3.11+
- MySQL 5.7+ / 8.0+
- Nginx (可选，生产环境推荐)

### 系统要求
- 操作系统：Windows 10+, Linux (Ubuntu 18.04+), macOS 10.14+
- 内存：最低2GB，推荐4GB+
- 磁盘空间：最低1GB可用空间

### 依赖软件
- Git
- Python 3.11+
- MySQL Server
- pip (Python包管理器)

## 安装方式

本系统提供两种安装方式：

1. **一键安装脚本**（推荐）
   - 适用于快速部署和开发环境
   - 自动处理依赖安装和配置

2. **Docker容器化部署**
   - 适用于生产环境
   - 提供更好的隔离性和可移植性

3. **手动安装**
   - 适用于需要自定义配置的场景
   - 提供更多控制选项

## 手动安装步骤

### 1. 克隆项目

```bash
git clone <项目仓库地址>
cd daily-report-system-trae
```

### 2. 创建Python虚拟环境

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. 安装Python依赖

```bash
pip install -r requirements.txt
```

### 4. 数据库配置

#### 4.1 安装MySQL

**Windows:**
- 下载MySQL Community Server安装包
- 安装过程中设置root密码

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install mysql-server
sudo mysql_secure_installation
```

**CentOS/RHEL:**
```bash
sudo yum install mysql-server
sudo systemctl start mysqld
sudo mysql_secure_installation
```

#### 4.2 创建数据库

```sql
mysql -u root -p
CREATE DATABASE daily_report CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'report_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON daily_report.* TO 'report_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### 5. 配置应用

创建环境变量文件 `.env`：

```bash
# 数据库配置
DATABASE_URL=mysql+pymysql://report_user:your_password@localhost:3306/daily_report
SECRET_KEY=your-secret-key-here

# 可选配置
FLASK_ENV=development
DEBUG=True
```

### 6. 初始化数据库

```bash
python init_db.py
```

### 7. 启动应用

#### 开发环境
```bash
python run.py
```

#### 生产环境
```bash
gunicorn -b 0.0.0.0:5000 run:app
```

### 8. 配置Nginx（可选）

创建Nginx配置文件 `/etc/nginx/sites-available/daily-report`：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /static {
        alias /path/to/daily-report-system-trae/app/static;
    }
}
```

启用配置：
```bash
sudo ln -s /etc/nginx/sites-available/daily-report /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Docker安装

### 1. 使用Docker Compose（推荐）

```bash
# 克隆项目
git clone <项目仓库地址>
cd daily-report-system-trae

# 构建并启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f
```

### 2. 单独使用Docker

```bash
# 构建镜像
docker build -t daily-report .

# 运行容器
docker run -d -p 5000:5000 \
  -e DATABASE_URL=mysql+pymysql://user:password@host:3306/daily_report \
  --name daily-report-container \
  daily-report
```

### 3. Docker环境配置

创建 `.env` 文件：
```bash
DATABASE_URL=mysql+pymysql://report_user:your_password@db:3306/daily_report
SECRET_KEY=your-secret-key-here
```

## 配置说明

### 数据库配置

系统使用MySQL作为主数据库。主要配置项：

- `DATABASE_URL`: 数据库连接字符串
- `SQLALCHEMY_TRACK_MODIFICATIONS`: SQLAlchemy配置，建议设为False

### 应用配置

- `SECRET_KEY`: Flask密钥，用于会话加密
- `UPLOAD_FOLDER`: 文件上传目录
- `JSON_AS_ASCII`: JSON响应编码设置

### 用户角色说明

系统支持以下用户角色：
- 实习生：提交日报
- 导师：审批日报
- 部门经理：管理本部门用户和项目
- 行业总监：管理行业部门
- 管理员：系统全局管理

### 默认账号

系统初始化后，会创建以下默认账号：
- 用户名：各行业名称+总监（如"第一行业总监"）
- 密码：123456
- 角色：行业总监

## 常见问题

### 1. 数据库连接失败

**问题**：应用启动时提示数据库连接错误

**解决方案**：
- 检查MySQL服务是否运行
- 验证数据库用户名和密码
- 确认数据库已创建
- 检查防火墙设置

### 2. 模块导入错误

**问题**：ImportError: No module named 'xxx'

**解决方案**：
- 确保虚拟环境已激活
- 重新安装依赖：`pip install -r requirements.txt`
- 检查Python版本兼容性

### 3. 权限问题

**问题**：文件或数据库权限错误

**解决方案**：
- 确保应用有写入上传目录的权限
- 检查数据库用户权限
- Linux环境下检查文件所有权

### 4. 端口占用

**问题**：端口5000已被占用

**解决方案**：
- 修改run.py中的端口号
- 或停止占用端口的服务：
  ```bash
  # Linux/macOS
  sudo lsof -i :5000
  sudo kill -9 PID
  
  # Windows
  netstat -ano | findstr :5000
  taskkill /PID PID /F
  ```

### 5. Docker相关问题

**问题**：容器启动失败

**解决方案**：
- 检查Docker是否正确安装
- 查看容器日志：`docker logs container_name`
- 确认端口映射正确
- 检查环境变量配置

### 6. 性能优化

**建议**：
- 生产环境使用Gunicorn或uWSGI
- 配置数据库连接池
- 启用Nginx反向代理
- 使用Redis缓存（可选）

### 7. 安全配置

**建议**：
- 更改默认SECRET_KEY
- 使用强密码
- 启用HTTPS
- 定期备份数据库
- 限制数据库访问权限

## 维护与更新

### 数据库备份

```bash
mysqldump -u report_user -p daily_report > backup_$(date +%Y%m%d).sql
```

### 应用更新

```bash
# 拉取最新代码
git pull origin main

# 更新依赖
pip install -r requirements.txt

# 运行数据库迁移（如果有）
flask db upgrade

# 重启应用
```

### 日志查看

- 应用日志：查看控制台输出或配置日志文件
- Nginx日志：`/var/log/nginx/`
- MySQL日志：`/var/log/mysql/`

---

如需更多帮助，请查看项目文档或提交Issue。