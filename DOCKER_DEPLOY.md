# 日报系统 Docker 部署指南

## 概述

日报系统支持使用 Docker 进行容器化部署，提供了一键部署、管理和维护的完整解决方案。

## 系统要求

### 基础要求
- Docker 20.10+
- Docker Compose 2.0+
- 至少 2GB 可用内存
- 至少 5GB 可用磁盘空间

### 平台支持
- Windows 10/11 (Docker Desktop)
- macOS (Docker Desktop)
- Linux (Docker Engine + Docker Compose)

## 快速开始

### 1. 安装 Docker

#### Windows
1. 下载 [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop)
2. 安装并启动 Docker Desktop
3. 确保 WSL 2 后端已启用

#### macOS
1. 下载 [Docker Desktop for Mac](https://www.docker.com/products/docker-desktop)
2. 安装并启动 Docker Desktop

#### Linux (Ubuntu/Debian)
```bash
# 安装 Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 安装 Docker Compose
sudo apt-get install docker-compose-plugin

# 将用户添加到 docker 组
sudo usermod -aG docker $USER
newgrp docker
```

### 2. 部署系统

#### Windows
```cmd
# 启动服务
docker-deploy.bat

# 或者使用 PowerShell
.\docker-deploy.bat
```

#### Linux/macOS
```bash
# 添加执行权限
chmod +x docker-deploy.sh

# 启动服务
./docker-deploy.sh
```

### 3. 访问系统

部署完成后，通过浏览器访问：
- Web 界面: http://localhost
- 默认管理员账号: admin
- 默认密码: admin

## 详细使用说明

### 部署脚本功能

#### Windows (docker-deploy.bat)
```cmd
# 启动服务（默认）
docker-deploy.bat
docker-deploy.bat --start

# 停止服务
docker-deploy.bat --stop

# 重启服务
docker-deploy.bat --restart

# 更新服务
docker-deploy.bat --update

# 查看日志
docker-deploy.bat --logs

# 数据库管理
docker-deploy.bat --db init      # 初始化数据库
docker-deploy.bat --db backup    # 备份数据库
docker-deploy.bat --db restore backup.sql  # 恢复数据库

# 查看帮助
docker-deploy.bat --help
```

#### Linux/macOS (docker-deploy.sh)
```bash
# 启动服务（默认）
./docker-deploy.sh
./docker-deploy.sh --start

# 停止服务
./docker-deploy.sh --stop

# 重启服务
./docker-deploy.sh --restart

# 更新服务
./docker-deploy.sh --update

# 查看日志
./docker-deploy.sh --logs

# 数据库管理
./docker-deploy.sh --db init      # 初始化数据库
./docker-deploy.sh --db backup    # 备份数据库
./docker-deploy.sh --db restore backup.sql  # 恢复数据库

# 查看帮助
./docker-deploy.sh --help
```

### Docker Compose 直接使用

如果您更喜欢直接使用 Docker Compose：

```bash
# 构建并启动服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down

# 重新构建镜像
docker-compose build --no-cache

# 进入容器
docker-compose exec web bash
docker-compose exec db mysql -u root -pliliao1122
```

## 架构说明

### 服务组件

日报系统 Docker 部署包含三个主要服务：

1. **web** - 应用服务
   - 基于 Python 3.11-slim 镜像
   - 使用 Gunicorn 作为 WSGI 服务器
   - 暴露端口 5000

2. **db** - 数据库服务
   - 使用 MySQL 8.0 镜像
   - 数据持久化存储
   - 自动初始化数据库结构

3. **nginx** - 反向代理服务
   - 使用 Nginx 最新镜像
   - 提供静态文件服务
   - 负载均衡和 SSL 终止（可配置）

### 数据持久化

- **数据库数据**: 存储在 Docker 卷 `mysql_data` 中
- **应用日志**: 挂载到主机的 `logs` 目录
- **静态文件**: 挂载到主机的 `app/static` 目录

### 网络配置

- 所有服务在同一个 Docker 网络中
- 只有 nginx 服务暴露到主机网络
- 内部服务通过服务名通信

## 高级配置

### 自定义配置

#### 1. 修改数据库密码
编辑 `docker-compose.yml` 文件：
```yaml
db:
  environment:
    MYSQL_ROOT_PASSWORD: your_new_password  # 修改密码
```

同时更新 web 服务的环境变量：
```yaml
web:
  environment:
    DATABASE_URL: mysql://root:your_new_password@db:3306/daily_report
```

#### 2. 修改端口
编辑 `docker-compose.yml` 文件：
```yaml
services:
  nginx:
    ports:
      - "8080:80"  # 修改为 8080 端口
```

#### 3. 启用 HTTPS
1. 准备 SSL 证书文件
2. 修改 nginx 配置文件
3. 更新 docker-compose.yml 挂载证书

### 性能优化

#### 1. 调整 Gunicorn 工作进程数
编辑 `Dockerfile`：
```dockerfile
CMD ["gunicorn", "-b", "0.0.0.0:5000", "--workers", "8", "--timeout", "120", "run:app"]
```

#### 2. 配置 MySQL 参数
在 `docker-compose.yml` 中添加：
```yaml
db:
  command: --innodb-buffer-pool-size=512M --max-connections=200
```

#### 3. 启用 Redis 缓存（可选）
添加 Redis 服务配置：
```yaml
redis:
  image: redis:alpine
  restart: unless-stopped
```

## 备份和恢复

### 自动备份脚本

创建定期备份任务：

#### Linux/macOS (cron)
```bash
# 编辑 crontab
crontab -e

# 添加每日凌晨 2 点备份
0 2 * * * /path/to/daily-report-system/docker-deploy.sh --db backup
```

#### Windows (任务计划程序)
1. 打开任务计划程序
2. 创建基本任务
3. 设置触发器为每日
4. 操作为运行程序：`docker-deploy.bat --db backup`

### 手动备份和恢复

```bash
# 备份数据库
./docker-deploy.sh --db backup

# 恢复数据库
./docker-deploy.sh --db restore backup_2023-12-28.sql
```

## 监控和日志

### 查看实时日志
```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f web
docker-compose logs -f db
docker-compose logs -f nginx
```

### 监控资源使用
```bash
# 查看容器资源使用情况
docker stats

# 查看磁盘使用情况
docker system df
```

## 故障排除

### 常见问题

1. **端口冲突**
   - 检查端口是否被占用
   - 修改 docker-compose.yml 中的端口映射

2. **数据库连接失败**
   - 检查数据库服务是否正常启动
   - 验证数据库连接参数
   - 查看数据库服务日志

3. **内存不足**
   - 增加 Docker Desktop 内存限制
   - 优化应用内存使用

4. **权限问题**
   - 确保用户在 docker 组中（Linux）
   - 检查文件挂载权限

### 日志位置

- **应用日志**: `logs/app-YYYY-MM-DD.log`
- **Nginx 日志**: Docker 容器内 `/var/log/nginx/`
- **MySQL 日志**: Docker 容器内 `/var/log/mysql/`

### 重置系统

```bash
# 完全重置（删除所有数据）
docker-compose down -v
docker system prune -f
docker volume prune -f

# 重新部署
./docker-deploy.sh
```

## 安全建议

1. **更改默认密码**
   - 修改数据库 root 密码
   - 更改应用管理员密码

2. **网络隔离**
   - 不要直接暴露数据库服务
   - 使用防火墙限制访问

3. **定期更新**
   - 更新基础镜像
   - 更新应用依赖

4. **备份策略**
   - 定期备份数据库
   - 备份配置文件

## 生产环境部署

### 生产环境检查清单

- [ ] 更改所有默认密码
- [ ] 配置 HTTPS
- [ ] 设置防火墙规则
- [ ] 配置日志轮转
- [ ] 设置监控告警
- [ ] 制定备份计划
- [ ] 性能测试
- [ ] 安全扫描

### 扩展部署

对于高可用需求，可以考虑：

1. **负载均衡**
   - 多个 web 服务实例
   - 使用 Nginx 负载均衡

2. **数据库集群**
   - MySQL 主从复制
   - 使用 Redis 集群

3. **容器编排**
   - 使用 Kubernetes
   - 使用 Docker Swarm

## 技术支持

如果遇到问题，请：

1. 查看本文档的故障排除部分
2. 检查容器日志
3. 搜索已知问题
4. 提交 Issue 并提供详细信息

---

*最后更新: 2023-12-28*