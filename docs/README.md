# 专家决策智能辅助系统

## 项目简介

专家决策智能辅助系统是一个基于前后端分离架构的 Web 应用系统，用于辅助专家进行决策任务管理。

## 当前代码能力（2026-03）

- 已完成双端核心业务闭环：管理员端（用户/任务/决策/反馈/社区/预警/日志/通知）与专家端（任务处理、决策迭代、数据展示、团队好友、聊天、社区、消息提醒）。
- 已完成消息提醒主链路：消息列表、详情、已读与批量操作、全局侧边栏未读角标；并接入聊天未读、待处理任务、好友申请事件同步。
- 已完成主要性能优化：核心前端依赖本地静态资源优先加载，降低外网 CDN 波动影响。
- 已提供部署交付材料与脚本：部署文档、打包配置、上线检查清单、一键启动脚本。

## 架构说明

本项目采用**前后端分离架构**：

- **前端**: 位于 `frontend` 文件夹，使用 **Bootstrap 框架**构建用户界面
- **后端**: 位于 `backend` 文件夹，使用 **Flask 框架**构建 **RESTful API**
- **数据库**: **MySQL**
- **通信方式**: 前后端通过 HTTP 接口联通

### 技术栈

#### 前端
- **UI框架**: Bootstrap 5.3.0 / Bootstrap 4.6.2
- **管理后台模板**: AdminLTE 3.2
- **图标库**: Font Awesome 6.4.0
- **图表库**: Chart.js 4.4.8
- **JavaScript库**: jQuery 3.7.1

#### 后端
- **框架**: Flask 3.1.2
- **数据库**: MySQL（使用 PyMySQL 和 Flask-MySQLdb）
- **跨域支持**: Flask-CORS
- **认证**: JWT Token
- **API 风格**: RESTful

#### 数据库
- **数据库**: MySQL 5.7+ 或 MySQL 8.0+

## 项目结构

```
expert_platform/
├── frontend/              # 前端代码（Bootstrap界面）
│   ├── index.html        # 首页
│   ├── login.html        # 登录页面
│   ├── admin_index.html  # 管理员首页
│   ├── expert_index.html # 专家首页
│   ├── admin/            # 管理员端页面
│   ├── expert/           # 专家端页面
│   ├── css/              # 样式文件
│   └── js/               # JavaScript文件
├── backend/              # 后端代码（Flask RESTful API）
│   ├── app/              # Flask应用
│   │   ├── __init__.py   # 应用初始化
│   │   ├── config.py     # 配置文件
│   │   ├── routes/       # API路由
│   │   └── utils/        # 工具函数
│   ├── run.py            # 启动文件
│   ├── requirements.txt  # Python依赖
│   └── scripts/          # 数据库初始化与迁移脚本
└── README.md            # 项目说明（本文件）
```

## 快速开始

### 1. 环境要求

- Python 3.8+
- MySQL 5.7+ 或 MySQL 8.0+
- 现代浏览器（Chrome、Firefox、Edge等）

### 2. 数据库配置

1. 创建 MySQL 数据库：
```sql
CREATE DATABASE expert_platform DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

2. 执行初始化脚本（推荐）：
```bash
python backend/scripts/database/init_database.py
```

### 3. 后端启动

```bash
# 进入后端目录
cd backend

# 创建虚拟环境（推荐）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置数据库（修改 backend/app/config.py）
# MYSQL_HOST = 'localhost'
# MYSQL_USER = 'root'
# MYSQL_PASSWORD = 'your_password'
# MYSQL_DB = 'expert_platform'

# 启动后端服务
python run.py
```

### 3.1 Windows 一键启动（推荐）

项目根目录提供：

```bash
start_backend.bat
```

脚本会自动完成：

- 检查/创建 `backend/venv`
- 安装 `backend/requirements.txt`
- 启动 `backend/run.py`

后端服务将在 `http://localhost:5000` 启动。

### 4. 前端启动

```bash
# 进入前端目录
cd frontend

# 使用Python启动HTTP服务器
python -m http.server 8080

# 或使用Node.js的http-server
npx http-server -p 8080
```

前端服务将在 `http://localhost:8080` 启动。

### 5. 访问系统

**方式1：直接通过后端访问（推荐，最简单）**

后端已配置页面路由，可以直接访问：
- **登录页面**：`http://localhost:5000/login`
- **管理员首页**：`http://localhost:5000/admin_index`
- **专家首页**：`http://localhost:5000/expert_index`

**方式2：启动独立前端服务（可选）**

如果需要独立的前端服务：
```bash
cd frontend
python -m http.server 8080
```
然后访问：`http://localhost:8080`

**测试账号**：
- **管理员**: `admin` / `admin123`
- **专家**: `expert1` / `expert123`

**注意**：如果网页加载不出来，请参考 [网页加载问题排查.md](网页加载问题排查.md)

## 开发说明

### 前后端分离开发流程

1. **后端开发**: 
   - 在 `backend/app/routes/` 下创建新的 API 路由
   - 遵循 RESTful API 规范
   - 返回统一的 JSON 格式

2. **前端开发**:
   - 在 `frontend` 目录下创建 HTML 页面
   - 使用 Bootstrap 组件构建界面
   - 通过 `js/api.js` 中的函数调用后端 API

3. **接口联调**:
   - 前端通过 `fetch` API 调用后端接口
   - 后端返回 JSON 数据
   - 前端根据返回数据更新界面

### API 接口规范

所有 API 接口遵循统一的响应格式：

```json
{
    "code": 200,           // 状态码：200成功，400参数错误，401未授权，403权限不足，500服务器错误
    "msg": "操作成功",      // 提示信息
    "data": {}             // 返回数据（可选）
}
```

### 认证方式

- 登录成功后，后端返回 JWT Token
- 前端将 Token 存储在 localStorage 或 sessionStorage
- 后续请求在请求头中携带：`Authorization: {token}`

## 目录说明

### frontend/ - 前端代码

所有前端界面定位到 `frontend` 文件夹，使用 Bootstrap 框架构建用户界面。

详细说明请参考：[frontend/README.md](frontend/README.md)

### backend/ - 后端代码

后端定位到 `backend` 文件夹，使用 Flask 框架构建 RESTful API。

详细说明请参考：[backend/README.md](backend/README.md)

## 部署与交付文档

- 部署启动：`docs/部署与启动文档.md`
- 打包说明：`docs/打包配置说明.md`
- 上线检查：`docs/deploy_checklist.md`

## 注意事项

1. **前后端分离**: 
   - 前端独立运行，不依赖后端返回 HTML
   - 后端只提供 RESTful API，返回 JSON 数据
   - 前后端通过 HTTP 接口通信

2. **跨域配置**: 
   - 后端已配置 CORS，允许跨域请求
   - 开发环境允许所有来源，生产环境应限制允许的来源

3. **数据库配置**: 
   - 确保 MySQL 服务已启动
   - 修改 `backend/app/config.py` 中的数据库配置
   - 或使用环境变量配置

4. **Token 管理**: 
   - 当前使用内存存储 token，重启服务后 token 会失效
   - 生产环境建议使用 Redis 或数据库存储

5. **Bootstrap 版本**: 
   - 不同页面可能使用不同版本的 Bootstrap
   - 注意组件 API 的差异

## 测试账号

数据库初始化后会创建以下测试账号：

- **管理员**: 
  - 用户名: `admin`
  - 密码: `admin123`

- **专家**: 
  - 用户名: `expert1` / `expert2`
  - 密码: `expert123`

## 常见问题

### 1. 前端无法连接后端

- 检查后端服务是否启动（`http://localhost:5000`）
- 检查 `frontend/js/api.js` 中的 `API_BASE_URL` 配置
- 检查浏览器控制台的错误信息

### 2. 跨域错误

- 确保后端已配置 CORS（`backend/app/__init__.py`）
- 检查请求头是否包含 `Authorization`

### 3. 数据库连接失败

- 检查 MySQL 服务是否启动
- 检查 `backend/app/config.py` 中的数据库配置
- 检查数据库用户权限

### 4. Token 失效

- Token 有效期为 1 小时（可在 `backend/app/config.py` 中配置）
- 重启后端服务后，内存中的 token 会失效
- 重新登录获取新 token


## 更新日志

### v1.2.0 (2026-03-17)
- 修复并增强专家端消息提醒链路（含侧边栏全局未读角标）。
- 消息同步接入真实业务事件（聊天未读、待处理任务、好友申请）。
- 多页面静态依赖调整为本地优先加载，提升加载稳定性。
- 补充部署、打包、上线检查与一键启动文档/脚本。

### v1.0.0 (2026-01-07)
- 初始版本发布
- 完成前后端分离架构搭建
- 完成用户认证功能
- 完成任务管理功能
- 完成用户管理功能
- 使用 Bootstrap 框架构建前端界面
- 使用 Flask 框架构建 RESTful API
- 集成 MySQL 数据库

## 许可证

本项目为毕业设计项目，仅供学习使用。

## 联系方式

如有问题，请联系项目维护者。
