# 日报系统启动脚本使用说明

## 概述

日报系统提供了跨平台的启动和停止脚本，支持后台运行和自动日志记录。

## 文件说明

### Windows 平台
- `start.bat` - Windows后台启动脚本
- `stop.bat` - Windows停止脚本

### Linux/macOS 平台
- `start.sh` - Linux/macOS后台启动脚本
- `stop.sh` - Linux/macOS停止脚本

## 使用方法

### 启动服务

#### Windows
```cmd
# 正常启动
start.bat

# 查看帮助
start.bat --help

# 检查服务状态
start.bat --status

# 重启服务
start.bat --restart
```

#### Linux/macOS
```bash
# 确保脚本有执行权限
chmod +x *.sh

# 正常启动
./start.sh

# 查看帮助
./start.sh --help

# 检查服务状态
./start.sh --status

# 重启服务
./start.sh --restart
```

### 停止服务

#### Windows
```cmd
# 正常停止
stop.bat

# 查看帮助
stop.bat --help

# 检查服务状态
stop.bat --status

# 强制停止所有Python进程
stop.bat --force
```

#### Linux/macOS
```bash
# 正常停止
./stop.sh

# 查看帮助
./stop.sh --help

# 检查服务状态
./stop.sh --status

# 强制停止所有Python进程
./stop.sh --force
```

## 功能特性

### 启动脚本功能
1. **后台运行** - 服务在后台运行，不会阻塞终端
2. **日志记录** - 自动创建日志文件，记录所有输出
3. **进程管理** - 自动检测和管理进程状态
4. **重复启动保护** - 防止重复启动服务
5. **PID管理** - Linux/macOS使用PID文件管理进程

### 停止脚本功能
1. **优雅停止** - 首先发送正常停止信号
2. **强制停止** - 如有必要可强制终止进程
3. **状态检查** - 可查看当前服务状态
4. **进程清理** - 清理所有相关进程和PID文件

## 日志管理

### 日志文件位置
- Windows: `logs\app-YYYY-MM-DD.log`
- Linux/macOS: `logs/app-YYYY-MM-DD.log`

### 日志文件命名
日志文件按日期命名，每天生成一个新的日志文件，例如：
- `logs/app-2023-12-28.log`

### 日志内容
- 应用程序输出
- 错误信息
- 启动和停止记录

## 注意事项

1. **虚拟环境** - 启动前确保已创建虚拟环境
2. **权限** - Linux/macOS需要给脚本添加执行权限
3. **端口占用** - 确保应用使用的端口未被占用
4. **日志空间** - 定期清理日志文件以节省磁盘空间

## 故障排除

### 服务无法启动
1. 检查虚拟环境是否存在
2. 查看日志文件了解错误信息
3. 确认数据库连接正常
4. 检查端口是否被占用

### 服务无法停止
1. 使用 `--force` 选项强制停止
2. 手动查找并终止相关进程
3. 删除PID文件（Linux/macOS）

### 日志文件过大
1. 定期删除旧日志文件
2. 配置日志轮转
3. 使用日志压缩工具

## 示例

### 完整启动流程
```bash
# 1. 安装系统
./install.sh

# 2. 启动服务
./start.sh

# 3. 检查状态
./start.sh --status

# 4. 查看日志
tail -f logs/app-$(date +%Y-%m-%d).log

# 5. 停止服务
./stop.sh
```

### Windows环境
```cmd
# 1. 安装系统
install.bat

# 2. 启动服务
start.bat

# 3. 检查状态
start.bat --status

# 4. 查看日志
type logs\app-%date:~0,4%-%date:~5,2%-%date:~8,2%.log

# 5. 停止服务
stop.bat
```