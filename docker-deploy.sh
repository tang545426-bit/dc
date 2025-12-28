#!/bin/bash

# 日报系统 Docker 部署脚本
# 适用于 Linux 和 macOS 系统
# 作者: 日报系统开发团队
# 版本: 1.0

set -e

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

# 检查Docker是否安装
check_docker() {
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装，请先安装 Docker"
        log_info "安装指南: https://docs.docker.com/get-docker/"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose 未安装，请先安装 Docker Compose"
        log_info "安装指南: https://docs.docker.com/compose/install/"
        exit 1
    fi
    
    log_success "Docker 环境检查通过"
}

# 检查Docker服务状态
check_docker_status() {
    if ! docker info &> /dev/null; then
        log_error "Docker 服务未运行，请启动 Docker 服务"
        exit 1
    fi
    
    log_success "Docker 服务运行正常"
}

# 创建必要的目录
create_directories() {
    if [ ! -d "logs" ]; then
        mkdir -p logs
        log_info "创建日志目录: logs"
    fi
}

# 构建和启动服务
start_services() {
    log_info "构建 Docker 镜像..."
    docker-compose build
    
    log_info "启动服务..."
    docker-compose up -d
    
    log_info "等待服务启动..."
    sleep 10
    
    # 检查服务状态
    if docker-compose ps | grep -q "Up"; then
        log_success "服务启动成功！"
        log_info "Web 服务地址: http://localhost"
        log_info "使用 './docker-deploy.sh --logs' 查看日志"
        log_info "使用 './docker-deploy.sh --stop' 停止服务"
    else
        log_error "服务启动失败，请检查日志"
        docker-compose logs
        exit 1
    fi
}

# 停止服务
stop_services() {
    log_info "停止服务..."
    docker-compose down
    
    log_success "服务已停止"
}

# 查看日志
show_logs() {
    log_info "显示服务日志..."
    docker-compose logs -f
}

# 重启服务
restart_services() {
    log_info "重启服务..."
    docker-compose restart
    
    log_success "服务已重启"
}

# 更新服务
update_services() {
    log_info "更新服务..."
    
    # 停止服务
    docker-compose down
    
    # 重新构建镜像
    docker-compose build --no-cache
    
    # 启动服务
    docker-compose up -d
    
    log_success "服务更新完成"
}

# 数据库管理
manage_database() {
    case "$1" in
        init)
            log_info "初始化数据库..."
            docker-compose exec web python init_production_database.py
            ;;
        backup)
            log_info "备份数据库..."
            BACKUP_FILE="backup_$(date +%Y%m%d_%H%M%S).sql"
            docker-compose exec db mysqldump -u root -pliliao1122 daily_report > "$BACKUP_FILE"
            log_success "数据库备份完成: $BACKUP_FILE"
            ;;
        restore)
            if [ -z "$2" ]; then
                log_error "请指定备份文件"
                exit 1
            fi
            log_info "恢复数据库..."
            docker-compose exec -T db mysql -u root -pliliao1122 daily_report < "$2"
            log_success "数据库恢复完成"
            ;;
        *)
            log_error "未知操作: $1"
            log_info "可用操作: init, backup, restore <file>"
            exit 1
            ;;
    esac
}

# 显示帮助信息
show_help() {
    echo
    echo "日报系统 Docker 部署脚本"
    echo
    echo "用法: $0 [选项]"
    echo
    echo "选项:"
    echo "  -h, --help              显示此帮助信息"
    echo "  -s, --start             启动服务（默认）"
    echo "  -p, --stop              停止服务"
    echo "  -r, --restart           重启服务"
    echo "  -u, --update            更新服务"
    echo "  -l, --logs              查看日志"
    echo "  --db init               初始化数据库"
    echo "  --db backup             备份数据库"
    echo "  --db restore <file>     恢复数据库"
    echo
    echo "示例:"
    echo "  $0                      # 启动服务"
    echo "  $0 --stop               # 停止服务"
    echo "  $0 --db backup          # 备份数据库"
    echo "  $0 --db restore backup.sql  # 恢复数据库"
    echo
}

# 解析命令行参数
case "${1:-start}" in
    -h|--help)
        show_help
        exit 0
        ;;
    -s|--start|start)
        log_info "=== 日报系统 Docker 部署 ==="
        echo
        check_docker
        check_docker_status
        create_directories
        start_services
        ;;
    -p|--stop|stop)
        log_info "=== 停止服务 ==="
        echo
        stop_services
        ;;
    -r|--restart|restart)
        log_info "=== 重启服务 ==="
        echo
        restart_services
        ;;
    -u|--update|update)
        log_info "=== 更新服务 ==="
        echo
        update_services
        ;;
    -l|--logs|logs)
        show_logs
        ;;
    --db)
        manage_database "$2" "$3"
        ;;
    *)
        log_error "未知选项: $1"
        show_help
        exit 1
        ;;
esac