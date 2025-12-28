#!/bin/bash

# 日报系统一键安装脚本
# 适用于 Ubuntu/Debian 和 CentOS/RHEL 系统
# 作者: 日报系统开发团队
# 版本: 1.0

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否为root用户
check_root() {
    if [[ $EUID -eq 0 ]]; then
        log_error "请不要使用root用户运行此脚本"
        log_info "创建普通用户并使用sudo运行此脚本"
        exit 1
    fi
}

# 检测操作系统
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        if [ -f /etc/debian_version ]; then
            OS="debian"
            log_info "检测到 Debian/Ubuntu 系统"
        elif [ -f /etc/redhat-release ]; then
            OS="redhat"
            log_info "检测到 RedHat/CentOS 系统"
        else
            log_error "不支持的Linux发行版"
            exit 1
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
        log_info "检测到 macOS 系统"
    else
        log_error "不支持的操作系统: $OSTYPE"
        exit 1
    fi
}

# 检查命令是否存在
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# 安装系统依赖
install_system_deps() {
    log_info "检查系统依赖..."
    
    # 检查Python是否已安装
    if ! command_exists python3; then
        log_error "Python3未安装，请先安装Python 3.8或更高版本"
        exit 1
    fi
    
    # 检查pip是否已安装
    if ! python3 -m pip --version &> /dev/null; then
        log_error "pip未安装，请先安装pip"
        exit 1
    fi
    
    log_success "系统依赖检查完成"
}

# 检查Python版本
check_python_version() {
    log_info "检查Python版本..."
    
    if command_exists python3; then
        PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
        log_info "当前Python版本: $PYTHON_VERSION"
        
        # 检查是否为Python 3.11+
        if python3 -c 'import sys; exit(0 if sys.version_info >= (3, 11) else 1)'; then
            log_success "Python版本满足要求 (3.11+)"
        else
            log_warning "建议使用Python 3.11或更高版本"
            read -p "是否继续安装? (y/n): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                exit 1
            fi
        fi
    else
        log_error "未找到Python3，请先安装Python 3.11+"
        exit 1
    fi
}

# 配置数据库连接
configure_database() {
    log_info "配置数据库连接..."
    
    # 获取数据库配置
    read -p "请输入MySQL主机地址 (默认: localhost): " DB_HOST
    DB_HOST=${DB_HOST:-localhost}
    
    read -p "请输入MySQL端口 (默认: 3306): " DB_PORT
    DB_PORT=${DB_PORT:-3306}
    
    read -p "请输入数据库名称 (默认: daily_report): " DB_NAME
    DB_NAME=${DB_NAME:-daily_report}
    
    read -p "请输入数据库用户名 (默认: report_user): " DB_USER
    DB_USER=${DB_USER:-report_user}
    
    read -s -p "请输入数据库密码: " DB_PASSWORD
    echo
    
    # 创建.env文件
    cat > .env << EOF
# 数据库配置
DB_HOST=$DB_HOST
DB_PORT=$DB_PORT
DB_NAME=$DB_NAME
DB_USER=$DB_USER
DB_PASSWORD=$DB_PASSWORD

# Flask配置
FLASK_ENV=production
SECRET_KEY=your-secret-key-change-this-in-production
EOF
    
    log_success "数据库配置已保存到.env文件"
}

# 验证数据库连接
verify_database_connection() {
    log_info "验证数据库连接..."
    
    # 检查pymysql是否已安装
    if ! python3 -c "import pymysql" 2>/dev/null; then
        log_info "安装pymysql..."
        python3 -m pip install pymysql
    fi
    
    # 验证数据库连接
    python3 -c "
import pymysql
try:
    conn = pymysql.connect(
        host='$DB_HOST',
        port=$DB_PORT,
        user='$DB_USER',
        password='$DB_PASSWORD',
        database='$DB_NAME'
    )
    print('数据库连接成功')
    conn.close()
except Exception as e:
    print(f'数据库连接失败: {e}')
    exit(1)
"
    
    if [ $? -ne 0 ]; then
        log_error "数据库连接失败，请检查配置"
        configure_database
    fi
    
    log_success "数据库连接验证成功"
}

# 初始化数据库
init_database() {
    log_info "初始化数据库表结构和数据..."
    
    # 检查初始化脚本是否存在
    if [ ! -f "init_production_database.py" ]; then
        log_error "找不到数据库初始化脚本 init_production_database.py"
        exit 1
    fi
    
    # 运行数据库初始化脚本
    python3 init_production_database.py
    
    if [ $? -ne 0 ]; then
        log_error "数据库初始化失败"
        exit 1
    fi
    
    log_success "数据库初始化完成"
}

# 创建项目目录
setup_project_dir() {
    log_info "设置项目目录..."
    
    # 默认安装目录
    DEFAULT_DIR="$HOME/daily-report-system"
    read -p "请输入安装目录 [$DEFAULT_DIR]: " INSTALL_DIR
    INSTALL_DIR=${INSTALL_DIR:-$DEFAULT_DIR}
    
    # 创建目录
    mkdir -p "$INSTALL_DIR"
    cd "$INSTALL_DIR"
    
    log_success "项目目录设置完成: $INSTALL_DIR"
}

# 克隆或更新项目
setup_project() {
    log_info "设置项目代码..."
    
    if [ -d ".git" ]; then
        log_info "更新现有项目..."
        git pull origin main
    else
        log_info "克隆项目..."
        # 这里需要替换为实际的项目仓库地址
        read -p "请输入项目仓库地址: " REPO_URL
        git clone "$REPO_URL" .
    fi
    
    log_success "项目代码设置完成"
}

# 创建Python虚拟环境
create_venv() {
    log_info "创建Python虚拟环境..."
    
    python3 -m venv venv
    
    # 激活虚拟环境
    source venv/bin/activate
    
    # 升级pip
    pip install --upgrade pip
    
    log_success "虚拟环境创建完成"
}

# 安装Python依赖
install_python_deps() {
    log_info "安装Python依赖..."
    
    # 确保虚拟环境已激活
    source venv/bin/activate
    
    # 安装依赖
    pip install -r requirements.txt
    
    log_success "Python依赖安装完成"
}

# 创建环境配置文件
create_env_file() {
    log_info "创建环境配置文件..."
    
    # 生成随机密钥
    SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
    
    # 创建.env文件
    cat > .env <<EOF
# 数据库配置
DATABASE_URL=mysql+pymysql://$DB_USER:$DB_PASSWORD@$DB_HOST:$DB_PORT/$DB_NAME

# Flask配置
SECRET_KEY=$SECRET_KEY
FLASK_ENV=production
DEBUG=False

# 其他配置
JSON_AS_ASCII=False
EOF
    
    log_success "环境配置文件创建完成"
}

# 初始化数据库
init_database() {
    log_info "初始化数据库..."
    
    # 确保虚拟环境已激活
    source venv/bin/activate
    
    # 运行数据库初始化脚本
    python init_db.py
    
    if [ $? -ne 0 ]; then
        log_error "数据库初始化失败"
        exit 1
    fi
    
    log_success "数据库初始化完成"
}

# 创建systemd服务文件
create_systemd_service() {
    log_info "创建systemd服务..."
    
    CURRENT_USER=$(whoami)
    SERVICE_FILE="/etc/systemd/system/daily-report.service"
    
    sudo tee $SERVICE_FILE > /dev/null <<EOF
[Unit]
Description=Daily Report System
After=network.target

[Service]
Type=simple
User=$CURRENT_USER
WorkingDirectory=$INSTALL_DIR
Environment=PATH=$INSTALL_DIR/venv/bin
ExecStart=$INSTALL_DIR/venv/bin/gunicorn -b 127.0.0.1:5000 run:app
Restart=always

[Install]
WantedBy=multi-user.target
EOF
    
    # 重新加载systemd并启用服务
    sudo systemctl daemon-reload
    sudo systemctl enable daily-report
    
    log_success "systemd服务创建完成"
}

# 配置Nginx
setup_nginx() {
    log_info "配置Nginx..."
    
    NGINX_CONFIG="/etc/nginx/sites-available/daily-report"
    
    sudo tee $NGINX_CONFIG > /dev/null <<EOF
server {
    listen 80;
    server_name _;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
    
    location /static {
        alias $INSTALL_DIR/app/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
EOF
    
    # 启用配置
    sudo ln -sf $NGINX_CONFIG /etc/nginx/sites-enabled/
    sudo rm -f /etc/nginx/sites-enabled/default
    
    # 测试配置
    sudo nginx -t
    
    if [ $? -eq 0 ]; then
        sudo systemctl reload nginx
        log_success "Nginx配置完成"
    else
        log_error "Nginx配置测试失败"
        exit 1
    fi
}

# 启动服务
start_services() {
    log_info "启动服务..."
    
    # 启动应用服务
    sudo systemctl start daily-report
    
    # 检查服务状态
    sleep 2
    if sudo systemctl is-active --quiet daily-report; then
        log_success "应用服务启动成功"
    else
        log_error "应用服务启动失败"
        sudo systemctl status daily-report
        exit 1
    fi
    
    # 启动Nginx
    sudo systemctl start nginx
    sudo systemctl enable nginx
    
    if sudo systemctl is-active --quiet nginx; then
        log_success "Nginx服务启动成功"
    else
        log_error "Nginx服务启动失败"
        sudo systemctl status nginx
        exit 1
    fi
}

# 显示安装结果
show_result() {
    log_success "安装完成！"
    echo
    echo "=========================================="
    echo "日报系统安装信息"
    echo "=========================================="
    echo "安装目录: $INSTALL_DIR"
    echo "访问地址: http://$(hostname -I | awk '{print $1}')"
    echo "默认账号: 各行业总监 (密码: 123456)"
    echo
    echo "服务管理命令:"
    echo "  启动服务: sudo systemctl start daily-report"
    echo "  停止服务: sudo systemctl stop daily-report"
    echo "  重启服务: sudo systemctl restart daily-report"
    echo "  查看状态: sudo systemctl status daily-report"
    echo
    echo "应用日志:"
    echo "  sudo journalctl -u daily-report -f"
    echo
    echo "数据库信息:"
    echo "  主机: $DB_HOST:$DB_PORT"
    echo "  数据库: $DB_NAME"
    echo "  用户: $DB_USER"
    echo "=========================================="
}

# 主函数
main() {
    echo "=========================================="
    echo "日报系统一键安装脚本"
    echo "=========================================="
    echo
    
    # 检查root权限
    check_root
    
    # 检测操作系统
    detect_os
    
    # 检查Python版本
    check_python_version
    
    # 安装系统依赖
    install_system_deps
    
    # 设置项目目录
    setup_project_dir
    
    # 设置项目代码
    setup_project
    
    # 创建虚拟环境
    create_venv
    
    # 安装Python依赖
    install_python_deps
    
    # 配置数据库
    configure_database
    
    # 验证数据库连接
    verify_database_connection
    
    # 初始化数据库
    init_database
    
    # 创建systemd服务
    create_systemd_service
    
    # 配置Nginx
    setup_nginx
    
    # 启动服务
    start_services
    
    # 显示安装结果
    show_result
}

# 运行主函数
main "$@"