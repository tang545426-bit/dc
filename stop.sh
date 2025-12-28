#!/bin/bash

# 日报系统停止脚本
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

# 停止服务
stop_service() {
    log_info "正在停止日报系统..."
    
    stopped=false
    
    # 首先尝试使用PID文件
    if [ -f "app.pid" ]; then
        PID=$(cat app.pid)
        if ps -p $PID > /dev/null 2>&1; then
            # 检查是否是我们的进程
            CMD=$(ps -p $PID -o command= 2>/dev/null | grep "run.py" || true)
            if [ -n "$CMD" ]; then
                log_info "停止进程 PID: $PID"
                kill $PID
                stopped=true
                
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
                log_warning "PID文件存在但进程不是日报系统"
                rm -f app.pid
            fi
        else
            log_warning "PID文件存在但进程不存在"
            rm -f app.pid
        fi
    fi
    
    # 查找并停止所有run.py进程
    PIDS=$(ps aux | grep "python.*run.py" | grep -v grep | awk '{print $2}')
    if [ -n "$PIDS" ]; then
        log_info "发现运行中的进程: $PIDS"
        echo "$PIDS" | xargs kill 2>/dev/null || true
        stopped=true
        sleep 2
        
        # 检查是否还有进程在运行
        REMAINING=$(ps aux | grep "python.*run.py" | grep -v grep | awk '{print $2}')
        if [ -n "$REMAINING" ]; then
            log_warning "部分进程未响应停止信号，强制终止..."
            echo "$REMAINING" | xargs kill -9 2>/dev/null || true
        fi
    fi
    
    if [ "$stopped" = true ]; then
        log_success "日报系统已停止"
    else
        log_warning "未找到运行中的日报系统进程"
    fi
}

# 检查服务状态
check_service_status() {
    running=false
    
    # 首先检查PID文件
    if [ -f "app.pid" ]; then
        PID=$(cat app.pid)
        if ps -p $PID > /dev/null 2>&1; then
            CMD=$(ps -p $PID -o command= 2>/dev/null | grep "run.py" || true)
            if [ -n "$CMD" ]; then
                log_success "日报系统正在运行 (PID: $PID)"
                running=true
            else
                log_warning "PID文件存在但进程不是日报系统"
                rm -f app.pid
            fi
        else
            log_warning "PID文件存在但进程不存在"
            rm -f app.pid
        fi
    fi
    
    # 检查是否有run.py进程在运行
    if [ "$running" = false ]; then
        PIDS=$(ps aux | grep "python.*run.py" | grep -v grep | awk '{print $2}')
        if [ -n "$PIDS" ]; then
            log_warning "发现日报系统进程但没有PID文件: $PIDS"
            running=true
        fi
    fi
    
    if [ "$running" = false ]; then
        log_warning "日报系统未运行"
    fi
}

# 显示帮助信息
show_help() {
    echo
    echo "日报系统停止脚本"
    echo
    echo "用法: $0 [选项]"
    echo
    echo "选项:"
    echo "  -h, --help     显示此帮助信息"
    echo "  -s, --status   检查服务状态"
    echo "  -f, --force    强制停止所有Python进程"
    echo
    echo "默认行为: 停止日报系统服务"
    echo
}

# 强制停止所有Python进程
force_stop_all() {
    log_warning "强制停止所有Python进程..."
    
    # 查找所有Python进程
    PIDS=$(ps aux | grep "python" | grep -v grep | awk '{print $2}')
    if [ -n "$PIDS" ]; then
        echo "$PIDS" | xargs kill -9 2>/dev/null || true
        log_success "所有Python进程已停止"
    else
        log_warning "未找到Python进程"
    fi
    
    # 清理PID文件
    rm -f app.pid
}

# 解析命令行参数
case "${1:-}" in
    -h|--help)
        show_help
        exit 0
        ;;
    -s|--status)
        log_info "=== 日报系统状态检查 ==="
        echo
        check_service_status
        exit 0
        ;;
    -f|--force)
        log_info "=== 强制停止所有Python进程 ==="
        echo
        force_stop_all
        exit 0
        ;;
    "")
        # 正常停止流程
        log_info "=== 日报系统停止脚本 ==="
        echo
        stop_service
        echo
        log_info "停止脚本执行完成"
        ;;
    *)
        log_error "未知选项: $1"
        show_help
        exit 1
        ;;
esac