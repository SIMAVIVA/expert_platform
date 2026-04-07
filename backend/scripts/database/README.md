# 数据库初始化说明

## 文件说明

- `init_db_complete.sql` - 完整的数据库初始化SQL脚本（推荐使用）
- `init_database.py` - Python执行脚本，自动执行SQL文件
- `test_tasks_data.sql` - 任务场景测试数据脚本（可选）
- `test_logs_misc_data.sql` - 日志与综合业务测试数据脚本（可重复执行，使用`[TEST_SEED]`前缀）

> 说明：旧版 `init_db.sql` 与 `init_db_extended.sql` 已移除，统一使用 `init_db_complete.sql`。

## 快速开始

### 方法1：使用Python脚本（推荐）

```bash
# 在backend目录下执行
python scripts/database/init_database.py
```

脚本会自动：
- 连接到MySQL服务器
- 创建数据库（如果不存在）
- 执行所有SQL语句创建表结构
- 插入初始测试数据

### 方法2：直接在MySQL客户端执行

1. 打开MySQL客户端（如MySQL Workbench、Navicat或命令行）
2. 连接到MySQL服务器
3. 执行 `init_db_complete.sql` 文件中的所有SQL语句

### 方法3：使用命令行

```bash
mysql -u root -p < backend/scripts/database/init_db_complete.sql
```

### 导入补充测试数据（日志/通知/预警/社区）

```bash
mysql -u root -p < backend/scripts/database/test_logs_misc_data.sql
```

> 说明：该脚本只会清理并重建带 `[TEST_SEED]` 前缀的数据，适合反复联调。

## 数据库结构说明

### 主要表结构

1. **用户相关表**
   - `users` - 用户表
   - `expert_info` - 专家信息表
   - `expert_qualifications` - 专家资质材料表（使用material_name和material_type字段）

2. **团队相关表**
   - `teams` - 团队表
   - `team_members` - 团队成员表

3. **模板相关表**
   - `decision_templates` - 决策模板表
     - 包含 `template_file_url` 字段（模板文件URL）
     - 不包含 `template_content` 字段（已删除）
     - 包含 `category` 字段（分类）

4. **任务相关表**
   - `tasks` - 任务表
   - `task_attachments` - 任务附件表
   - `task_collaborators` - 任务协作者表

5. **决策相关表**
   - `decisions` - 决策表
     - 包含 `decision_file_url` 字段（决策文件URL）
     - 包含 `decision_file_name` 字段（决策文件名）
   - `decision_experts` - 决策关联专家表
   - `decision_terms` - 决策词条表
   - `decision_teams` - 决策关联团队表
   - `decision_feedback` - 决策反馈表

6. **社交相关表**
   - `friendships` - 好友关系表
   - `chat_groups` - 聊天群组表
   - `chat_group_members` - 群组成员表
   - `chat_messages` - 聊天消息表

7. **社区相关表**
   - `community_topics` - 社区话题表
   - `community_comments` - 社区评论表
   - `community_likes` - 社区点赞表
   - `community_favorites` - 社区收藏表

8. **日志相关表**
   - `operation_logs` - 操作日志表
   - `system_logs` - 系统日志表
   - `error_logs` - 异常日志表

9. **预警相关表**
   - `warning_rules` - 预警规则表
   - `warnings` - 预警记录表

## 初始测试数据

脚本会自动插入以下测试用户：

| 用户名 | 密码 | 角色 | 说明 |
|--------|------|------|------|
| admin | admin123 | admin | 管理员账号 |
| expert1 | expert123 | expert | 专家账号1（3级） |
| expert2 | expert123 | expert | 专家账号2（2级） |

## 重要变更说明

### 1. decision_templates 表
- ❌ 已删除：`template_content` 字段
- ❌ 已删除：`task_type` 字段
- ✅ 新增：`template_file_url` 字段（模板文件URL）
- ✅ 新增：`category` 字段（分类）

### 2. decisions 表
- ✅ 新增：`decision_file_url` 字段（决策文件URL）
- ✅ 新增：`decision_file_name` 字段（决策文件名）

### 3. expert_qualifications 表
- ✅ 使用：`material_name` 和 `material_type` 字段（与代码保持一致）

## 注意事项

1. **执行前备份**：如果数据库中已有数据，请先备份
2. **配置检查**：确保 `backend/app/config.py` 中的数据库配置正确
3. **权限要求**：执行脚本需要MySQL的CREATE、DROP、ALTER权限
4. **字符集**：数据库使用 `utf8mb4` 字符集，支持emoji和特殊字符

## 故障排查

### 问题1：连接失败
- 检查MySQL服务是否启动
- 检查 `config.py` 中的数据库配置
- 检查MySQL用户权限

### 问题2：表已存在错误
- 脚本会自动删除已存在的表，如果仍有错误，请手动删除相关表后重试

### 问题3：外键约束错误
- 脚本已处理外键检查，如果仍有问题，请检查表创建顺序

## 版本历史

- **v2.0** (当前版本)
  - 整合所有最新字段
  - 删除template_content字段
  - 添加template_file_url、decision_file_url、decision_file_name字段
  - 统一expert_qualifications表结构

- **v1.0**
  - 初始版本
