@echo off
REM 日报系统停止脚本 (Windows版本)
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

REM 停止服务
:stop_service
call :log_info "正在停止日报系统..."

set found=0
REM 查找所有运行run.py的Python进程
for /f "tokens=2 delims=," %%A in ('tasklist /FI "IMAGENAME eq python.exe" /FO CSV ^| find "python.exe"') do (
    for /f "tokens=1 delims= " %%a in ("%%A") do (
        wmic process where "ProcessId=%%a" get CommandLine /value | find "run.py" >nul
        if !errorlevel! equ 0 (
            set found=1
            call :log_info "停止进程 PID: %%a"
            taskkill /PID %%a /F >nul 2>&1
        )
    )
)

if !found! equ 1 (
    call :log_success "日报系统已停止"
) else (
    call :log_warning "未找到运行中的日报系统进程"
)
goto :eof

REM 检查服务状态
:check_service_status
set found=0
for /f "tokens=2 delims=," %%A in ('tasklist /FI "IMAGENAME eq python.exe" /FO CSV ^| find "python.exe"') do (
    for /f "tokens=1 delims= " %%a in ("%%A") do (
        wmic process where "ProcessId=%%a" get CommandLine /value | find "run.py" >nul
        if !errorlevel! equ 0 (
            set found=1
            call :log_success "日报系统正在运行 (PID: %%a)"
        )
    )
)

if !found! equ 0 (
    call :log_warning "日报系统未运行"
)
goto :eof

REM 显示帮助信息
:show_help
echo.
echo 日报系统停止脚本
echo.
echo 用法: stop.bat [选项]
echo.
echo 选项:
echo   -h, --help     显示此帮助信息
echo   -s, --status   检查服务状态
echo   -f, --force    强制停止所有Python进程
echo.
echo 默认行为: 停止日报系统服务
echo.
goto :eof

REM 强制停止所有Python进程
:force_stop_all
call :log_warning "强制停止所有Python进程..."
taskkill /IM python.exe /F >nul 2>&1
call :log_success "所有Python进程已停止"
goto :eof

REM 主函数
:main
REM 解析命令行参数
if "%1"=="-h" goto show_help
if "%1"=="--help" goto show_help
if "%1"=="-s" goto check_status_only
if "%1"=="--status" goto check_status_only
if "%1"=="-f" goto force_stop_all
if "%1"=="--force" goto force_stop_all

REM 正常停止流程
call :log_info "=== 日报系统停止脚本 ==="
echo.
call :stop_service
echo.
call :log_info "停止脚本执行完成"
goto :eof

REM 仅检查状态
:check_status_only
call :log_info "=== 日报系统状态检查 ==="
echo.
call :check_service_status
goto :eof

REM 执行主函数
call :main %*