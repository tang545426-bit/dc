@echo off
REM 日报系统后台启动脚本 (Windows版本)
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

REM 检查虚拟环境
:check_venv
if not exist "venv\Scripts\activate.bat" (
    call :log_error "虚拟环境不存在，请先运行安装脚本"
    pause
    exit /b 1
)
goto :eof

REM 检查是否已运行
:check_running
tasklist /FI "IMAGENAME eq python.exe" /FO CSV | find "python.exe" >nul
if %errorlevel% equ 0 (
    for /f "tokens=2 delims=," %%A in ('tasklist /FI "IMAGENAME eq python.exe" /FO CSV ^| find "python.exe"') do (
        for /f "tokens=1 delims= " %%a in ("%%A") do (
            wmic process where "ProcessId=%%a" get CommandLine /value | find "run.py" >nul
            if !errorlevel! equ 0 (
                call :log_warning "日报系统已在运行中 (PID: %%a)"
                set /p continue="是否要重新启动? (y/n): "
                if /i "!continue!" neq "y" (
                    exit /b 0
                )
                call :stop_service
            )
        )
    )
)
goto :eof

REM 停止服务
:stop_service
call :log_info "停止正在运行的日报系统..."
for /f "tokens=2 delims=," %%A in ('tasklist /FI "IMAGENAME eq python.exe" /FO CSV ^| find "python.exe"') do (
    for /f "tokens=1 delims= " %%a in ("%%A") do (
        wmic process where "ProcessId=%%a" get CommandLine /value | find "run.py" >nul
        if !errorlevel! equ 0 (
            taskkill /PID %%a /F >nul 2>&1
            call :log_info "已停止进程 PID: %%a"
        )
    )
)
timeout /t 2 >nul
goto :eof

REM 创建日志目录
:create_log_dir
if not exist "logs" (
    mkdir logs
    call :log_info "创建日志目录: logs"
)
goto :eof

REM 启动服务
:start_service
call :log_info "启动日报系统后台服务..."

REM 获取当前日期时间作为日志文件名
for /f "tokens=2 delims==" %%a in ('wmic OS Get localdatetime /value') do set "dt=%%a"
set "YY=%dt:~2,2%" & set "YYYY=%dt:~0,4%" & set "MM=%dt:~4,2%" & set "DD=%dt:~6,2%"
set "HH=%dt:~8,2%" & set "Min=%dt:~10,2%" & set "Sec=%dt:~12,2%"
set "datestamp=%YYYY%-%MM%-%DD%" & set "timestamp=%HH%-%Min%-%Sec%"

REM 启动后台服务
start /B cmd /C "call venv\Scripts\activate.bat && python run.py > logs\app-%datestamp%.log 2>&1"

REM 等待服务启动
timeout /t 3 >nul

REM 检查服务是否成功启动
call :check_service_status
if %errorlevel% equ 0 (
    call :log_success "日报系统已成功启动"
    call :log_info "日志文件: logs\app-%datestamp%.log"
    call :log_info "使用 stop.bat 脚本可以停止服务"
) else (
    call :log_error "日报系统启动失败，请检查日志文件"
)
goto :eof

REM 检查服务状态
:check_service_status
tasklist /FI "IMAGENAME eq python.exe" /FO CSV | find "python.exe" >nul
if %errorlevel% neq 0 (
    exit /b 1
)

for /f "tokens=2 delims=," %%A in ('tasklist /FI "IMAGENAME eq python.exe" /FO CSV ^| find "python.exe"') do (
    for /f "tokens=1 delims= " %%a in ("%%A") do (
        wmic process where "ProcessId=%%a" get CommandLine /value | find "run.py" >nul
        if !errorlevel! equ 0 (
            exit /b 0
        )
    )
)
exit /b 1

REM 显示帮助信息
:show_help
echo.
echo 日报系统后台启动脚本
echo.
echo 用法: start.bat [选项]
echo.
echo 选项:
echo   -h, --help     显示此帮助信息
echo   -s, --status   检查服务状态
echo   -r, --restart  重启服务
echo.
echo 默认行为: 启动服务（如果已运行则提示）
echo.
goto :eof

REM 主函数
:main
REM 解析命令行参数
if "%1"=="-h" goto show_help
if "%1"=="--help" goto show_help
if "%1"=="-s" goto check_status_only
if "%1"=="--status" goto check_status_only
if "%1"=="-r" goto restart_service
if "%1"=="--restart" goto restart_service

REM 正常启动流程
call :log_info "=== 日报系统后台启动脚本 ==="
echo.

call :check_venv
call :check_running
call :create_log_dir
call :start_service

echo.
call :log_info "启动脚本执行完成"
goto :eof

REM 仅检查状态
:check_status_only
call :check_service_status
if %errorlevel% equ 0 (
    call :log_success "日报系统正在运行"
) else (
    call :log_warning "日报系统未运行"
)
goto :eof

REM 重启服务
:restart_service
call :log_info "重启日报系统..."
call :check_venv
call :stop_service
call :create_log_dir
call :start_service
goto :eof

REM 执行主函数
call :main %*