@echo off
REM 日报系统 Docker 部署脚本 (Windows版本)
REM 作者: 日报系统开发团队
REM 版本: 1.0

setlocal enabledelayedexpansion

REM 颜色定义
set "RED=[91m"
set "GREEN=[92m"
set "YELLOW=[93m"
set "BLUE=[94m"
set "NC=[0m"

REM 日志函数
:log_info
echo %BLUE%[INFO]%NC% %~1
goto :eof

:log_success
echo %GREEN%[SUCCESS]%NC% %~1
goto :eof

:log_warning
echo %YELLOW%[WARNING]%NC% %~1
goto :eof

:log_error
echo %RED%[ERROR]%NC% %~1
goto :eof

REM 检查Docker是否安装
:check_docker
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    call :log_error "Docker 未安装，请先安装 Docker Desktop"
    call :log_info "下载地址: https://www.docker.com/products/docker-desktop"
    pause
    exit /b 1
)

docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    call :log_error "Docker Compose 未安装，请先安装 Docker Compose"
    pause
    exit /b 1
)

call :log_success "Docker 环境检查通过"
goto :eof

REM 检查Docker服务状态
:check_docker_status
docker info >nul 2>&1
if %errorlevel% neq 0 (
    call :log_error "Docker 服务未运行，请启动 Docker Desktop"
    pause
    exit /b 1
)

call :log_success "Docker 服务运行正常"
goto :eof

REM 创建必要的目录
:create_directories
if not exist "logs" (
    mkdir logs
    call :log_info "创建日志目录: logs"
)
goto :eof

REM 构建和启动服务
:start_services
call :log_info "构建 Docker 镜像..."
docker-compose build

call :log_info "启动服务..."
docker-compose up -d

call :log_info "等待服务启动..."
timeout /t 10 >nul

REM 检查服务状态
docker-compose ps | find "Up" >nul
if %errorlevel% equ 0 (
    call :log_success "服务启动成功！"
    call :log_info "Web 服务地址: http://localhost"
    call :log_info "使用 'docker-deploy.bat --logs' 查看日志"
    call :log_info "使用 'docker-deploy.bat --stop' 停止服务"
) else (
    call :log_error "服务启动失败，请检查日志"
    docker-compose logs
    pause
    exit /b 1
)
goto :eof

REM 停止服务
:stop_services
call :log_info "停止服务..."
docker-compose down

call :log_success "服务已停止"
goto :eof

REM 查看日志
:show_logs
call :log_info "显示服务日志..."
docker-compose logs -f
goto :eof

REM 重启服务
:restart_services
call :log_info "重启服务..."
docker-compose restart

call :log_success "服务已重启"
goto :eof

REM 更新服务
:update_services
call :log_info "更新服务..."

REM 停止服务
docker-compose down

REM 重新构建镜像
docker-compose build --no-cache

REM 启动服务
docker-compose up -d

call :log_success "服务更新完成"
goto :eof

REM 数据库管理
:manage_database
if "%1"=="init" (
    call :log_info "初始化数据库..."
    docker-compose exec web python init_production_database.py
    goto :eof
)
if "%1"=="backup" (
    call :log_info "备份数据库..."
    for /f "tokens=1-3 delims=/ " %%a in ('date /t') do set "datestamp=%%c-%%a-%%b"
    for /f "tokens=1-2 delims=: " %%a in ('time /t') do set "timestamp=%%a-%%b"
    set "timestamp=!timestamp: =!"
    set "BACKUP_FILE=backup_!datestamp!_!timestamp!.sql"
    docker-compose exec db mysqldump -u root -pliliao1122 daily_report > "!BACKUP_FILE!"
    call :log_success "数据库备份完成: !BACKUP_FILE!"
    goto :eof
)
if "%1"=="restore" (
    if "%2"=="" (
        call :log_error "请指定备份文件"
        pause
        exit /b 1
    )
    call :log_info "恢复数据库..."
    docker-compose exec -T db mysql -u root -pliliao1122 daily_report < "%2"
    call :log_success "数据库恢复完成"
    goto :eof
)

call :log_error "未知操作: %1"
call :log_info "可用操作: init, backup, restore <file>"
pause
exit /b 1

REM 显示帮助信息
:show_help
echo.
echo 日报系统 Docker 部署脚本
echo.
echo 用法: %~nx0 [选项]
echo.
echo 选项:
echo   -h, --help              显示此帮助信息
echo   -s, --start             启动服务（默认）
echo   -p, --stop              停止服务
echo   -r, --restart           重启服务
echo   -u, --update            更新服务
echo   -l, --logs              查看日志
echo   --db init               初始化数据库
echo   --db backup             备份数据库
echo   --db restore ^<file^>     恢复数据库
echo.
echo 示例:
echo   %~nx0                    # 启动服务
echo   %~nx0 --stop             # 停止服务
echo   %~nx0 --db backup        # 备份数据库
echo   %~nx0 --db restore backup.sql  # 恢复数据库
echo.
goto :eof

REM 主函数
:main
REM 解析命令行参数
if "%1"=="-h" goto show_help
if "%1"=="--help" goto show_help
if "%1"=="-s" goto start_only
if "%1"=="--start" goto start_only
if "%1"=="-p" goto stop_only
if "%1"=="--stop" goto stop_only
if "%1"=="-r" goto restart_only
if "%1"=="--restart" goto restart_only
if "%1"=="-u" goto update_only
if "%1"=="--update" goto update_only
if "%1"=="-l" goto logs_only
if "%1"=="--logs" goto logs_only
if "%1"=="--db" goto db_only

REM 默认启动流程
call :log_info "=== 日报系统 Docker 部署 ==="
echo.
call :check_docker
call :check_docker_status
call :create_directories
call :start_services
goto :eof

:start_only
call :log_info "=== 启动服务 ==="
echo.
call :start_services
goto :eof

:stop_only
call :log_info "=== 停止服务 ==="
echo.
call :stop_services
goto :eof

:restart_only
call :log_info "=== 重启服务 ==="
echo.
call :restart_services
goto :eof

:update_only
call :log_info "=== 更新服务 ==="
echo.
call :update_services
goto :eof

:logs_only
call :show_logs
goto :eof

:db_only
call :manage_database %2 %3
goto :eof

REM 执行主函数
call :main %*