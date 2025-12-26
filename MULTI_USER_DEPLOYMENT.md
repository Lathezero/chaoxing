# 多用户服务器部署指南

本文档说明如何将超星学习通自动化工具部署为多用户服务器应用。

## 功能特性

- **用户管理**: 每个用户拥有独立的系统账户
- **多账号支持**: 每个用户可以添加多个超星账号
- **权限管理**: 管理员可以查看所有用户和学习进度
- **任务持久化**: 任务在数据库中持久化，即使前端关闭也继续运行
- **进度隔离**: 每个用户只能看到自己的课程和任务进度

## 系统要求

- Python 3.8+
- Node.js 16+
- (可选) PostgreSQL 12+ (生产环境推荐，默认使用SQLite)

## 安装步骤

### 1. 安装依赖

```bash
# 克隆项目（如果还没有）
cd chaoxing

# 安装 Python 依赖
pip install -r requirements.txt

# 安装前端依赖
cd frontend
npm install
```

### 2. 初始化数据库

```bash
# 返回项目根目录
cd ..

# 运行初始化脚本
python init_data.py
```

按照提示创建第一个管理员用户。

### 3. 构建前端

```bash
cd frontend
npm run build
cd ..
```

### 4. 配置环境变量（可选）

创建 `.env` 文件（可选，用于生产环境）：

```bash
# JWT 密钥（必须修改为随机字符串）
JWT_SECRET_KEY=your-random-secret-key-change-in-production

# 数据库配置（可选，默认使用 SQLite）
DATABASE_URL=postgresql://user:password@localhost/chaoxing

# 加密密钥（用于加密超星密码，建议修改）
ENCRYPTION_KEY=your-32-byte-encryption-key
```

### 5. 启动服务器

#### 开发模式

```bash
# 终端1: 启动后端
python run_web.py

# 终端2: 启动前端（开发服务器）
cd frontend
npm run dev
```

#### 生产模式

```bash
# 使用 gunicorn 启动（推荐）
pip install gunicorn eventlet
gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:5000 run_web:app
```

或使用 Python 内置服务器：

```bash
python run_web.py
```

## 数据迁移

如果你有现有的 `config.ini` 配置文件，可以将其迁移到数据库：

```bash
python migrations/migrate_config.py
```

按照提示输入要迁移配置的用户名。

## 使用说明

### 管理员操作

1. 访问 `http://localhost:5000`
2. 使用初始化时创建的管理员账户登录
3. 在**管理员控制台**可以：
   - 查看所有用户
   - 查看运行中的任务
   - 修改用户角色

### 用户操作

1. 新用户点击注册创建账户
2. 登录后在**账号管理**页面添加超星账号
3. 在**课程**页面选择课程进行学习
4. 在**任务**页面查看学习进度

## 目录结构

```
chaoxing/
├── data/                      # 数据目录（自动创建）
│   └── chaoxing.db           # SQLite 数据库
├── web/                       # 后端代码
│   ├── models/               # 数据库模型
│   ├── routes/               # API 路由
│   ├── services/             # 业务逻辑
│   └── db.py                 # 数据库初始化
├── frontend/                  # 前端代码
│   ├── dist/                 # 构建输出（生产模式）
│   └── src/                  # 源代码
├── init_data.py              # 数据库初始化脚本
├── migrations/               # 数据迁移
└── run_web.py               # 启动脚本
```

## 数据库说明

### 表结构

- **users**: 系统用户
- **chaoxing_accounts**: 超星账号（密码加密存储）
- **user_configs**: 用户配置
- **tasks**: 任务记录
- **learning_records**: 学习进度记录

### 备份

```bash
# SQLite 备份
cp data/chaoxing.db data/chaoxing.db.backup

# PostgreSQL 备份
pg_dump chaoxing > backup.sql
```

## 常见问题

### 1. 数据库初始化失败

确保 `data` 目录有写入权限：

```bash
mkdir -p data
chmod 755 data
```

### 2. WebSocket 连接失败

检查防火墙设置，确保端口 5000 可访问。

### 3. 首次用户不是管理员

手动在数据库中修改：

```python
from web.db import get_db_session
from web.models import User

db = get_db_session()
user = db.query(User).first()
user.role = 'admin'
db.commit()
```

### 4. 任务无法启动

确保已设置默认超星账号。

## 安全建议

1. **修改默认密钥**: 生产环境必须修改 `JWT_SECRET_KEY` 和 `ENCRYPTION_KEY`
2. **使用 HTTPS**: 生产环境建议使用反向代理（Nginx）配置 HTTPS
3. **定期备份**: 定期备份数据库
4. **密码强度**: 建议用户使用强密码

## Nginx 配置示例（可选）

```nginx
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl;
    server_name your-domain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /socket.io {
        proxy_pass http://127.0.0.1:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

## 系统服务配置（Systemd）

创建 `/etc/systemd/system/chaoxing.service`：

```ini
[Unit]
Description=Chaoxing Automation Tool
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/chaoxing
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/gunicorn --worker-class eventlet -w 1 --bind 127.0.0.1:5000 run_web:app
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable chaoxing
sudo systemctl start chaoxing
sudo systemctl status chaoxing
```

## 监控和日志

- 后端日志：使用 `loguru` 输出到控制台
- 前端日志：浏览器开发者工具 Console
- 数据库日志：可配置 SQLAlchemy `echo=True` 查看SQL

## 更新升级

```bash
# 拉取最新代码
git pull

# 更新依赖
pip install -r requirements.txt
cd frontend && npm install

# 重新构建前端
npm run build

# 重启服务
sudo systemctl restart chaoxing
```

## 技术支持

遇到问题请提交 Issue：https://github.com/your-repo/issues
