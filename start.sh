#!/bin/bash

# 日报系统后台启动脚本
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

# 检查虚拟环境
check_venv() {
    if [ ! -f "venv/bin/activate" ] && [ ! -f "venv/Scripts/activate" ]; then
        log_error "虚拟环境不存在，请先运行安装脚本"
        exit 1
    fi
}

# 检查是否已运行
check_running() {
    if [ -f "app.pid" ]; then
        PID=$(cat app.pid)
        if ps -p $PID > /dev/null 2>&1; then
            # 检查是否是我们的进程
            CMD=$(ps -p $PID -o command= 2>/dev/null | grep "run.py" || true)
            if [ -n "$CMD" ]; then
                log_warning "日报系统已在运行中 (PID: $PID)"
                read -p "是否要重新启动? (y/n): " -n 1 -r
                echo
                if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                    exit 0
                fi
                stop_service
            else
                # PID文件存在但进程不是我们的，删除PID文件
                rm -f app.pid
            fi
        else
            # PID文件存在但进程不存在，删除PID文件
            rm -f app.pid
        fi
    fi
}

# 停止服务
stop_service() {
    log_info "停止正在运行的日报系统..."
    
    if [ -f "app.pid" ]; then
        PID=$(cat app.pid)
        if ps -p $PID > /dev/null 2>&1; then
            kill $PID
            log_info "已发送停止信号给进程 $PID"
            
            # 等待进程停止
            for i in {1..10}; do
                if ! ps -p $PID > /dev/null 2>&1; then
                    log_success "进程已停止"
                    rm -f app.pid
                    return 0
                fi
                sleep 1
            done
            
            # 如果进程仍在运行，强制终止
            log_warning "进程未响应停止信号，强制终止..."
            kill -9 $PID 2>/dev/null || true
            rm -f app.pid
        else
            log_warning "PID文件存在但进程不存在，清理PID文件"
            rm -f app.pid
        fi
    else
        # 尝试查找并停止所有run.py进程
        PIDS=$(ps aux | grep "python.*run.py" | grep -v grep | awk '{print $2}')
        if [ -n "$PIDS" ]; then
            log_info "发现运行中的进程，正在停止..."
            echo "$PIDS" | xargs kill 2>/dev/null || true
            sleep 2
            # 强制终止仍在运行的进程
            PIDS=$(ps aux | grep "python.*run.py" | grep -v grep | awk '{print $2}')
            if [ -n "$PIDS" ]; then
                echo "$PIDS" | xargs kill -9 2>/dev/null || true
            fi
        fi
    fi
}

# 创建日志目录
create_log_dir() {
    if [ ! -d "logs" ]; then
        mkdir -p logs
        log_info "创建日志目录: logs"
    fi
}

# 启动服务
start_service() {
    log_info "启动日报系统后台服务..."
    
    # 获取当前日期时间作为日志文件名
    DATESTAMP=$(date +"%Y-%m-%d")
    TIMESTAMP=$(date +"%H-%M-%S")
    LOG_FILE="logs/app-${DATESTAMP}.log"
    
    # 激活虚拟环境
    if [ -f "venv/bin/activate" ]; then
        source venv/bin/activate
    else
        source venv/Scripts/activate
    fi
    
    # 启动后台服务
    nohup python run.py > "$LOG_FILE" 2>&1 &
    PID=$!
    
    # 保存PID
    echo $PID > app.pid
    
    # 等待服务启动
    sleep 3
    
    # 检查服务是否成功启动
    if ps -p $PID > /dev/null 2>&1; then
        log_success "日报系统已成功启动 (PID: $PID)"
        log_info "日志文件: $LOG_FILE"
        log_info "使用 ./stop.sh 脚本可以停止服务"
        log_info "使用 ./start.sh --status 可以检查服务状态"
    else
        log_error "日报系统启动失败，请检查日志文件: $LOG_FILE"
        rm -f app.pid
        exit 1
    fi
}

# 检查服务状态
check_service_status() {
    if [ -f "app.pid" ]; then
        PID=$(cat app.pid)
        if ps -p $PID > /dev/null 2>&1; then
            CMD=$(ps -p $PID -o command= 2>/dev/null | grep "run.py" || true)
            if [ -n "$CMD" ]; then
                log_success "日报系统正在运行 (PID: $PID)"
                return 0
            else
                log_warning "PID文件存在但进程不是日报系统"
                rm -f app.pid
                return 1
            fi
        else
            log_warning "PID文件存在但进程不存在"
            rm -f app.pid
            return 1
        fi
    else
        # 检查是否有run.py进程在运行
        PIDS=$(ps aux | grep "python.*run.py" | grep -v grep | awk '{print $2}')
        if [ -n "$PIDS" ]; then
            log_warning "发现日报系统进程但没有PID文件: $PIDS"
            return 0
        else
            log_warning "日报系统未运行"
            return 1
        fi
    fi
}

# 显示帮助信息
show_help() {
    echo
    echo "日报系统后台启动脚本"
    echo
    echo "用法: $0 [选项]"
    echo
    echo "选项:"
    echo "  -h, --help     显示此帮助信息"
    echo "  -s, --status   检查服务状态"
    echo "  -r, --restart  重启服务"
    echo
    echo "默认行为: 启动服务（如果已运行则提示）"
    echo
}

# 解析命令行参数
case "${1:-}" in
    -h|--help)
        show_help
        exit 0
        ;;
    -s|--status)
        check_service_status
        exit $?
        ;;
    -r|--restart)
        log_info "重启日报系统..."
        check_venv
        stop_service
        create_log_dir
        start_service
        exit 0
        ;;
    "")
        # 正常启动流程
        log_info "=== 日报系统后台启动脚本 ==="
        echo
        check_venv
        check_running
        create_log_dir
        start_service
        echo
        log_info "启动脚本执行完成"
        ;;
    *)
        log_error "未知选项: $1"
        show_help
        exit 1
        ;;
esac