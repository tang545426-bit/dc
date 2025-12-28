@echo off
REM 日报系统一键安装脚本 (Windows版本)
REM 作者: 日报系统开发团队
REM 版本: 1.0

setlocal enabledelayedexpansion

REM 颜色定义 (Windows 10+ 支持 ANSI 转义序列)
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

REM 检查管理员权限
:check_admin
net session >nul 2>&1
if %errorLevel% == 0 (
    call :log_error "请不要使用管理员权限运行此脚本"
    call :log_info "使用普通用户权限运行此脚本"
    pause
    exit /b 1
)
goto :eof

REM 检查Python是否安装
:check_python
call :log_info "检查Python安装..."
python --version >nul 2>&1
if %errorLevel% neq 0 (
    call :log_error "未找到Python，请先安装Python 3.11或更高版本"
    call :log_info "下载地址: https://www.python.org/downloads/"
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
call :log_info "当前Python版本: %PYTHON_VERSION%"

REM 检查Python版本是否为3.11+
python -c "import sys; exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if %errorLevel% neq 0 (
    call :log_warning "建议使用Python 3.11或更高版本"
    set /p continue="是否继续安装? (y/n): "
    if /i not "!continue!"=="y" exit /b 1
)
goto :eof

REM 检查Git是否安装
:check_git
call :log_info "检查Git安装..."
git --version >nul 2>&1
if %errorLevel% neq 0 (
    call :log_error "未找到Git，请先安装Git"
    call :log_info "下载地址: https://git-scm.com/download/win"
    pause
    exit /b 1
)
goto :eof

REM 安装系统依赖
:install_system_deps
call :log_info "检查系统依赖..."

REM 检查Python是否已安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    call :log_error "Python未安装，请先安装Python 3.8或更高版本"
    pause
    exit /b 1
)

REM 检查pip是否已安装
python -m pip --version >nul 2>&1
if %errorlevel% neq 0 (
    call :log_error "pip未安装，请先安装pip"
    pause
    exit /b 1
)

call :log_success "系统依赖检查完成"
goto :eof

REM 配置数据库连接
:get_db_config
call :log_info "配置数据库连接..."

set /p DB_HOST="请输入MySQL主机地址 (默认: localhost): "
if "%DB_HOST%"=="" set DB_HOST=localhost

set /p DB_PORT="请输入MySQL端口 (默认: 3306): "
if "%DB_PORT%"=="" set DB_PORT=3306

set /p DB_NAME="请输入数据库名称 (默认: daily_report): "
if "%DB_NAME%"=="" set DB_NAME=daily_report

set /p DB_USER="请输入数据库用户名 (默认: report_user): "
if "%DB_USER%"=="" set DB_USER=report_user

set /p DB_PASSWORD="请输入数据库密码: "

REM 创建.env文件
echo # 数据库配置 > .env
echo DB_HOST=%DB_HOST% >> .env
echo DB_PORT=%DB_PORT% >> .env
echo DB_NAME=%DB_NAME% >> .env
echo DB_USER=%DB_USER% >> .env
echo DB_PASSWORD=%DB_PASSWORD% >> .env
echo. >> .env
echo # Flask配置 >> .env
echo FLASK_ENV=production >> .env
echo SECRET_KEY=your-secret-key-change-this-in-production >> .env

call :log_success "数据库配置已保存到.env文件"
goto :eof

REM 验证数据库连接
:verify_db_connection
call :log_info "验证数据库连接..."

python -c "import pymysql; conn = pymysql.connect(host='%DB_HOST%', port=%DB_PORT%, user='%DB_USER%', password='%DB_PASSWORD%', database='%DB_NAME%'); print('数据库连接成功'); conn.close()" 2>nul
if %errorlevel% neq 0 (
    call :log_error "数据库连接失败，请检查配置"
    goto get_db_config
)

call :log_success "数据库连接验证成功"

REM 初始化数据库
:init_database
call :log_info "初始化数据库表结构和数据..."

REM 检查初始化脚本是否存在
if not exist "init_production_database.py" (
    call :log_error "找不到数据库初始化脚本 init_production_database.py"
    pause
    exit /b 1
)

REM 运行数据库初始化脚本
python init_production_database.py
if %errorlevel% neq 0 (
    call :log_error "数据库初始化失败"
    pause
    exit /b 1
)

call :log_success "数据库初始化完成"
goto :eof

REM 设置项目目录
:setup_project_dir
call :log_info "设置项目目录..."
set "DEFAULT_DIR=%USERPROFILE%\daily-report-system"
set /p INSTALL_DIR="请输入安装目录 (默认: %DEFAULT_DIR%): "
if "%INSTALL_DIR%"=="" set INSTALL_DIR=%DEFAULT_DIR%

if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
cd /d "%INSTALL_DIR%"
call :log_success "项目目录设置完成: %INSTALL_DIR%"
goto :eof

REM 设置项目代码
:setup_project
call :log_info "设置项目代码..."
if exist ".git" (
    call :log_info "更新现有项目..."
    git pull origin main
) else (
    call :log_info "克隆项目..."
    set /p REPO_URL="请输入项目仓库地址: "
    git clone "%REPO_URL%" .
)
call :log_success "项目代码设置完成"
goto :eof

REM 创建Python虚拟环境
:create_venv
call :log_info "创建Python虚拟环境..."
python -m venv venv
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
call :log_success "虚拟环境创建完成"
goto :eof

REM 安装Python依赖
:install_python_deps
call :log_info "安装Python依赖包..."

call venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if %errorlevel% neq 0 (
    call :log_error "Python依赖安装失败"
    pause
    exit /b 1
)

call :log_success "Python依赖安装完成"
goto :eof

REM 创建环境配置文件
:create_env_file
call :log_info "创建环境配置文件..."
REM 生成随机密钥
for /f "delims=" %%i in ('python -c "import secrets; print(secrets.token_hex(32))"') do set SECRET_KEY=%%i

(
echo # 数据库配置
echo DATABASE_URL=mysql+pymysql://%DB_USER%:%DB_PASSWORD%@%DB_HOST%:%DB_PORT%/%DB_NAME%
echo.
echo # Flask配置
echo SECRET_KEY=%SECRET_KEY%
echo FLASK_ENV=production
echo DEBUG=False
echo.
echo # 其他配置
echo JSON_AS_ASCII=False
) > .env
call :log_success "环境配置文件创建完成"
goto :eof

REM 初始化数据库
:init_database
call :log_info "初始化数据库..."
call venv\Scripts\activate.bat
python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all(); print('数据库表创建成功')"

if %errorlevel% neq 0 (
    call :log_error "数据库初始化失败"
    pause
    exit /b 1
)

call :log_success "数据库初始化完成"
goto :eof

REM 创建Windows服务
:create_windows_service
call :log_info "创建Windows服务..."
set /p CREATE_SERVICE="是否创建Windows服务? (y/n): "
if /i not "%CREATE_SERVICE%"=="y" goto :eof

REM 下载NSSM (Non-Sucking Service Manager)
if not exist "nssm.exe" (
    call :log_info "下载NSSM..."
    powershell -Command "Invoke-WebRequest -Uri 'https://nssm.cc/release/nssm-2.24.zip' -OutFile 'nssm.zip'"
    powershell -Command "Expand-Archive -Path 'nssm.zip' -DestinationPath '.'"
    copy nssm-2.24\win64\nssm.exe .
    rmdir /s /q nssm-2.24
    del nssm.zip
)

REM 安装服务
nssm install DailyReport "%INSTALL_DIR%\venv\Scripts\python.exe" "%INSTALL_DIR%\run.py"
nssm set DailyReport AppDirectory "%INSTALL_DIR%"
nssm set DailyReport DisplayName "日报系统"
nssm set DailyReport Description "日报系统服务"
nssm set DailyReport Start SERVICE_AUTO_START

call :log_success "Windows服务创建完成"
goto :eof

REM 启动服务
:start_services
call :log_info "启动服务..."
set /p START_SERVICE="是否立即启动服务? (y/n): "
if /i not "%START_SERVICE%"=="y" goto :eof

REM 启动Windows服务
if exist "nssm.exe" (
    net start DailyReport
    if %errorLevel% equ 0 (
        call :log_success "服务启动成功"
    ) else (
        call :log_error "服务启动失败"
    )
) else (
    call :log_info "以开发模式启动应用..."
    start cmd /k "call venv\Scripts\activate.bat && python run.py"
    call :log_info "应用已在新窗口中启动"
)
goto :eof

REM 显示安装结果
:show_result
call :log_success "安装完成！"
echo.
echo ==========================================
echo 日报系统安装信息
echo ==========================================
echo 安装目录: %INSTALL_DIR%
echo 访问地址: http://localhost:5000
echo 默认账号: 各行业总监 (密码: 123456)
echo.
echo 服务管理:
if exist "nssm.exe" (
    echo   启动服务: net start DailyReport
    echo   停止服务: net stop DailyReport
    echo   查看状态: sc query DailyReport
) else (
    echo   启动应用: call venv\Scripts\activate.bat ^&^& python run.py
)
echo.
echo 数据库信息:
echo   主机: %DB_HOST%:%DB_PORT%
echo   数据库: %DB_NAME%
echo   用户: %DB_USER%
echo ==========================================
goto :eof

REM 主函数
:main
echo ==========================================
echo 日报系统一键安装脚本 (Windows版本)
echo ==========================================
echo.

REM 检查管理员权限
call :check_admin

REM 检查Python是否安装
call :check_python

REM 检查Git是否安装
call :check_git

REM 获取数据库配置
call :get_db_config
call :verify_db_connection

REM 设置项目目录
call :setup_project_dir

REM 设置项目代码
call :setup_project

REM 创建Python虚拟环境
call :create_venv

REM 安装Python依赖
call :install_python_deps

REM 创建环境配置文件
call :create_env_file

REM 初始化数据库
call :init_database

REM 创建Windows服务
call :create_windows_service

REM 启动服务
call :start_services

REM 显示安装结果
call :show_result

pause
goto :eof

REM 运行主函数
call :main %*