-- ============================================
-- 专家决策智能辅助系统 - 完整数据库初始化脚本
-- 版本：2.0
-- 说明：包含所有功能模块所需的表结构，可在空白数据库内一步到位执行
-- ============================================

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS expert_platform DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE expert_platform;

-- 临时关闭外键检查
SET FOREIGN_KEY_CHECKS = 0;

-- 删除已存在的表（按依赖关系倒序删除）
DROP TABLE IF EXISTS decision_teams;
DROP TABLE IF EXISTS decision_feedback;
DROP TABLE IF EXISTS decision_experts;
DROP TABLE IF EXISTS decision_terms;
DROP TABLE IF EXISTS decisions;
DROP TABLE IF EXISTS decision_templates;
DROP TABLE IF EXISTS task_attachments;
DROP TABLE IF EXISTS task_collaborators;
DROP TABLE IF EXISTS chat_messages;
DROP TABLE IF EXISTS chat_group_members;
DROP TABLE IF EXISTS chat_groups;
DROP TABLE IF EXISTS friendships;
DROP TABLE IF EXISTS community_favorites;
DROP TABLE IF EXISTS community_likes;
DROP TABLE IF EXISTS community_comments;
DROP TABLE IF EXISTS community_topics;
DROP TABLE IF EXISTS community_reports;
DROP TABLE IF EXISTS team_members;
DROP TABLE IF EXISTS teams;
DROP TABLE IF EXISTS expert_qualifications;
DROP TABLE IF EXISTS warnings;
DROP TABLE IF EXISTS warning_rules;
DROP TABLE IF EXISTS admin_notifications;
DROP TABLE IF EXISTS error_logs;
DROP TABLE IF EXISTS system_logs;
DROP TABLE IF EXISTS operation_logs;
DROP TABLE IF EXISTS expert_info;
DROP TABLE IF EXISTS tasks;
DROP TABLE IF EXISTS users;

SET FOREIGN_KEY_CHECKS = 1;

-- ============================================
-- 1. 用户相关表
-- ============================================

-- 用户表（扩展）
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名',
    password VARCHAR(255) NOT NULL COMMENT '密码（SHA256加密）',
    role ENUM('admin', 'expert') NOT NULL DEFAULT 'expert' COMMENT '角色',
    status ENUM('enabled', 'disabled', 'resigned', 'deleted') NOT NULL DEFAULT 'enabled' COMMENT '账号状态',
    level INT DEFAULT 1 COMMENT '专家等级（1-5级）',
    qualification_status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending' COMMENT '资质审核状态',
    last_login_time DATETIME COMMENT '最后登录时间',
    last_login_ip VARCHAR(50) COMMENT '最后登录IP',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_username (username),
    INDEX idx_role (role),
    INDEX idx_status (status),
    INDEX idx_level (level),
    INDEX idx_qualification_status (qualification_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 专家信息表（扩展）
CREATE TABLE expert_info (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE COMMENT '关联用户ID',
    real_name VARCHAR(50) COMMENT '真实姓名',
    gender ENUM('male', 'female', 'other') COMMENT '性别',
    phone VARCHAR(20) COMMENT '手机号码',
    email VARCHAR(100) COMMENT '电子邮箱',
    organization VARCHAR(200) COMMENT '所属单位',
    position VARCHAR(100) COMMENT '职位/职称',
    research_field VARCHAR(100) COMMENT '研究领域',
    expertise_areas TEXT COMMENT '擅长方向（JSON数组）',
    past_cases TEXT COMMENT '过往决策案例（JSON数组）',
    bio TEXT COMMENT '个人简介',
    avatar_url VARCHAR(255) COMMENT '头像URL',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_organization (organization),
    INDEX idx_research_field (research_field)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='专家信息表';

-- 专家资质材料表（使用material_name和material_type字段）
CREATE TABLE expert_qualifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '专家ID',
    material_name VARCHAR(255) NOT NULL COMMENT '材料名称',
    material_type VARCHAR(100) COMMENT '材料类型',
    file_url VARCHAR(500) COMMENT '资质文件URL',
    file_size INT DEFAULT 0 COMMENT '文件大小（字节）',
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending' COMMENT '审核状态',
    reviewer_id INT COMMENT '审核人ID',
    review_time DATETIME COMMENT '审核时间',
    review_comment TEXT COMMENT '审核意见',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (reviewer_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_user_id (user_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='专家资质材料表';

-- ============================================
-- 2. 团队相关表
-- ============================================

-- 团队表
CREATE TABLE teams (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '团队名称',
    description TEXT COMMENT '团队描述',
    leader_id INT NOT NULL COMMENT '负责人ID',
    level INT DEFAULT 1 COMMENT '团队等级（1-5级）',
    qualification_status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending' COMMENT '资质审核状态',
    status ENUM('enabled', 'disabled', 'deleted') DEFAULT 'enabled' COMMENT '团队状态',
    qualification_file_url VARCHAR(500) COMMENT '资质文件URL',
    reviewer_id INT COMMENT '审核人ID',
    review_time DATETIME COMMENT '审核时间',
    review_comment TEXT COMMENT '审核意见',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (leader_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY (reviewer_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_leader_id (leader_id),
    INDEX idx_status (status),
    INDEX idx_qualification_status (qualification_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='团队表';

-- 团队成员表
CREATE TABLE team_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    team_id INT NOT NULL COMMENT '团队ID',
    user_id INT NOT NULL COMMENT '成员ID',
    role ENUM('leader', 'member') DEFAULT 'member' COMMENT '角色',
    join_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '加入时间',
    status ENUM('active', 'inactive') DEFAULT 'active' COMMENT '成员状态',
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uk_team_user (team_id, user_id),
    INDEX idx_team_id (team_id),
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='团队成员表';

-- ============================================
-- 3. 决策模板表（需要在任务表之前创建）
-- ============================================

-- 决策模板表（已删除template_content字段，添加template_file_url字段）
CREATE TABLE decision_templates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '模板名称',
    description TEXT COMMENT '模板描述',
    category VARCHAR(50) COMMENT '分类',
    template_file_url VARCHAR(500) COMMENT '模板文件URL（doc/docx）',
    status ENUM('active', 'inactive') DEFAULT 'active' COMMENT '状态',
    creator_id INT NOT NULL COMMENT '创建人ID',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (creator_id) REFERENCES users(id) ON DELETE RESTRICT,
    INDEX idx_category (category),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='决策模板表';

-- ============================================
-- 4. 任务相关表
-- ============================================

-- 任务表（扩展）
CREATE TABLE tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL COMMENT '任务标题',
    description TEXT COMMENT '任务描述',
    task_type VARCHAR(50) NOT NULL COMMENT '任务类型',
    industry VARCHAR(50) COMMENT '行业分类',
    status ENUM('pending', 'assigned', 'in_progress', 'completed', 'cancelled', 'rejected', 'archived') NOT NULL DEFAULT 'pending' COMMENT '任务状态',
    publisher_id INT NOT NULL COMMENT '发布人ID',
    assigned_to INT COMMENT '分配给专家ID',
    team_id INT COMMENT '分配给团队ID',
    template_id INT COMMENT '关联决策模板ID',
    priority ENUM('low', 'medium', 'high', 'urgent') DEFAULT 'medium' COMMENT '优先级',
    deadline DATETIME COMMENT '截止时间',
    accept_time DATETIME COMMENT '专家接受任务时间',
    reject_time DATETIME COMMENT '专家拒绝任务时间',
    reject_reason VARCHAR(500) COMMENT '拒绝原因',
    response_time INT COMMENT '响应时间（分钟）',
    completion_time DATETIME COMMENT '完成时间',
    archive_time DATETIME COMMENT '归档时间',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (publisher_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE SET NULL,
    FOREIGN KEY (template_id) REFERENCES decision_templates(id) ON DELETE SET NULL,
    INDEX idx_publisher (publisher_id),
    INDEX idx_assigned (assigned_to),
    INDEX idx_team (team_id),
    INDEX idx_status (status),
    INDEX idx_task_type (task_type),
    INDEX idx_industry (industry),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='任务表';

-- 任务附件表
CREATE TABLE task_attachments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    task_id INT NOT NULL COMMENT '任务ID',
    file_name VARCHAR(255) NOT NULL COMMENT '文件名',
    file_url VARCHAR(500) NOT NULL COMMENT '文件URL',
    file_size INT COMMENT '文件大小（字节）',
    file_type VARCHAR(50) COMMENT '文件类型',
    uploader_id INT NOT NULL COMMENT '上传人ID',
    upload_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '上传时间',
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (uploader_id) REFERENCES users(id) ON DELETE RESTRICT,
    INDEX idx_task_id (task_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='任务附件表';

-- 任务协作者表
CREATE TABLE task_collaborators (
    id INT AUTO_INCREMENT PRIMARY KEY,
    task_id INT NOT NULL COMMENT '任务ID',
    user_id INT NOT NULL COMMENT '协作者ID',
    role ENUM('primary', 'assistant') DEFAULT 'assistant' COMMENT '角色',
    join_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '加入时间',
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uk_task_user (task_id, user_id),
    INDEX idx_task_id (task_id),
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='任务协作者表';

-- ============================================
-- 5. 决策相关表
-- ============================================

-- 决策表（添加decision_file_url和decision_file_name字段）
CREATE TABLE decisions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    task_id INT NOT NULL COMMENT '关联任务ID',
    title VARCHAR(200) NOT NULL COMMENT '决策方案标题',
    content TEXT NOT NULL COMMENT '决策方案内容',
    decision_file_url VARCHAR(500) COMMENT '决策文件URL（doc/docx/pdf）',
    decision_file_name VARCHAR(255) COMMENT '决策文件名',
    status ENUM('draft', 'pending', 'approved', 'rejected', 'published', 'deleted') DEFAULT 'draft' COMMENT '状态',
    creator_id INT NOT NULL COMMENT '创建人ID',
    reviewer_id INT COMMENT '审核人ID',
    review_time DATETIME COMMENT '审核时间',
    review_comment TEXT COMMENT '审核意见',
    publish_time DATETIME COMMENT '发布时间',
    effect_index DECIMAL(5,2) DEFAULT 0 COMMENT '效果指数（0-100）',
    adoption_rate DECIMAL(5,2) DEFAULT 0 COMMENT '采纳率（0-100）',
    version INT DEFAULT 1 COMMENT '版本号',
    parent_decision_id INT COMMENT '父决策ID（用于迭代）',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE RESTRICT,
    FOREIGN KEY (creator_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY (reviewer_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (parent_decision_id) REFERENCES decisions(id) ON DELETE SET NULL,
    INDEX idx_task_id (task_id),
    INDEX idx_creator_id (creator_id),
    INDEX idx_status (status),
    INDEX idx_parent_decision (parent_decision_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='决策表';

-- 决策关联专家表
CREATE TABLE decision_experts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    decision_id INT NOT NULL COMMENT '决策ID',
    expert_id INT NOT NULL COMMENT '专家ID',
    role ENUM('creator', 'collaborator', 'reviewer') DEFAULT 'collaborator' COMMENT '角色',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (decision_id) REFERENCES decisions(id) ON DELETE CASCADE,
    FOREIGN KEY (expert_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uk_decision_expert (decision_id, expert_id),
    INDEX idx_decision_id (decision_id),
    INDEX idx_expert_id (expert_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='决策关联专家表';

-- 决策词条表
CREATE TABLE decision_terms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    decision_id INT NOT NULL COMMENT '决策ID',
    term_key VARCHAR(100) NOT NULL COMMENT '词条键',
    term_value TEXT NOT NULL COMMENT '词条值',
    term_type VARCHAR(50) COMMENT '词条类型',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (decision_id) REFERENCES decisions(id) ON DELETE CASCADE,
    INDEX idx_decision_id (decision_id),
    INDEX idx_term_key (term_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='决策词条表';

-- 决策关联团队表
CREATE TABLE decision_teams (
    id INT AUTO_INCREMENT PRIMARY KEY,
    decision_id INT NOT NULL COMMENT '决策ID',
    team_id INT NOT NULL COMMENT '团队ID',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (decision_id) REFERENCES decisions(id) ON DELETE CASCADE,
    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE CASCADE,
    UNIQUE KEY uk_decision_team (decision_id, team_id),
    INDEX idx_decision_id (decision_id),
    INDEX idx_team_id (team_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='决策关联团队表';

-- 决策反馈表
CREATE TABLE decision_feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    decision_id INT NOT NULL COMMENT '决策ID',
    feedback_type ENUM('effect', 'problem', 'suggestion') DEFAULT 'effect' COMMENT '反馈类型',
    content TEXT NOT NULL COMMENT '反馈内容',
    effect_rating INT COMMENT '效果评分（1-5）',
    feedbacker_id INT NOT NULL COMMENT '反馈人ID',
    reply_content TEXT COMMENT '回复内容',
    reply_time DATETIME COMMENT '回复时间',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (decision_id) REFERENCES decisions(id) ON DELETE CASCADE,
    FOREIGN KEY (feedbacker_id) REFERENCES users(id) ON DELETE RESTRICT,
    INDEX idx_decision_id (decision_id),
    INDEX idx_feedbacker_id (feedbacker_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='决策反馈表';

-- ============================================
-- 6. 社交相关表
-- ============================================

-- 好友关系表
CREATE TABLE friendships (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    friend_id INT NOT NULL COMMENT '好友ID',
    status ENUM('pending', 'accepted', 'blocked') DEFAULT 'pending' COMMENT '状态',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (friend_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uk_user_friend (user_id, friend_id),
    INDEX idx_user_id (user_id),
    INDEX idx_friend_id (friend_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='好友关系表';

-- 聊天群组表
CREATE TABLE chat_groups (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL COMMENT '群组名称',
    description TEXT COMMENT '群组描述',
    creator_id INT NOT NULL COMMENT '创建人ID',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (creator_id) REFERENCES users(id) ON DELETE RESTRICT,
    INDEX idx_creator_id (creator_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天群组表';

-- 群组成员表
CREATE TABLE chat_group_members (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT NOT NULL COMMENT '群组ID',
    user_id INT NOT NULL COMMENT '成员ID',
    join_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (group_id) REFERENCES chat_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uk_group_user (group_id, user_id),
    INDEX idx_group_id (group_id),
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='群组成员表';

-- 聊天消息表
CREATE TABLE chat_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    group_id INT COMMENT '群组ID（群聊）',
    sender_id INT COMMENT '发送人ID（私聊时使用）',
    receiver_id INT COMMENT '接收人ID（私聊时使用）',
    message_type ENUM('text', 'image', 'file') DEFAULT 'text' COMMENT '消息类型',
    content TEXT NOT NULL COMMENT '消息内容',
    file_url VARCHAR(500) COMMENT '文件URL',
    is_read TINYINT(1) DEFAULT 0 COMMENT '是否已读',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (group_id) REFERENCES chat_groups(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_group_id (group_id),
    INDEX idx_sender_id (sender_id),
    INDEX idx_receiver_id (receiver_id),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天消息表';

-- ============================================
-- 7. 社区相关表
-- ============================================

-- 社区话题表
CREATE TABLE community_topics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL COMMENT '话题标题',
    content TEXT NOT NULL COMMENT '话题内容',
    author_id INT NOT NULL COMMENT '作者ID',
    category VARCHAR(50) COMMENT '分类',
    field VARCHAR(100) COMMENT '领域',
    status ENUM('pending', 'published', 'rejected', 'deleted') DEFAULT 'pending' COMMENT '审核状态',
    is_pinned TINYINT(1) DEFAULT 0 COMMENT '是否置顶',
    is_archived TINYINT(1) DEFAULT 0 COMMENT '是否归档',
    view_count INT DEFAULT 0 COMMENT '浏览次数',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    comment_count INT DEFAULT 0 COMMENT '评论数',
    reviewer_id INT COMMENT '审核人ID',
    review_time DATETIME COMMENT '审核时间',
    review_comment TEXT COMMENT '审核意见',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (author_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY (reviewer_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_author_id (author_id),
    INDEX idx_status (status),
    INDEX idx_category (category),
    INDEX idx_field (field),
    INDEX idx_is_pinned (is_pinned),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='社区话题表';

-- 社区评论表
CREATE TABLE community_comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    topic_id INT NOT NULL COMMENT '话题ID',
    author_id INT NOT NULL COMMENT '作者ID',
    content TEXT NOT NULL COMMENT '评论内容',
    parent_id INT COMMENT '父评论ID（回复）',
    status ENUM('pending', 'published', 'rejected', 'deleted') DEFAULT 'pending' COMMENT '审核状态',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    reviewer_id INT COMMENT '审核人ID',
    review_time DATETIME COMMENT '审核时间',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (topic_id) REFERENCES community_topics(id) ON DELETE CASCADE,
    FOREIGN KEY (author_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY (parent_id) REFERENCES community_comments(id) ON DELETE CASCADE,
    FOREIGN KEY (reviewer_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_topic_id (topic_id),
    INDEX idx_author_id (author_id),
    INDEX idx_parent_id (parent_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='社区评论表';

-- 社区点赞表
CREATE TABLE community_likes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    target_type ENUM('topic', 'comment') NOT NULL COMMENT '目标类型',
    target_id INT NOT NULL COMMENT '目标ID',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY uk_user_target (user_id, target_type, target_id),
    INDEX idx_user_id (user_id),
    INDEX idx_target (target_type, target_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='社区点赞表';

-- 社区收藏表
CREATE TABLE community_favorites (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '用户ID',
    topic_id INT NOT NULL COMMENT '话题ID',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES community_topics(id) ON DELETE CASCADE,
    UNIQUE KEY uk_user_topic (user_id, topic_id),
    INDEX idx_user_id (user_id),
    INDEX idx_topic_id (topic_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='社区收藏表';

-- 社区举报表
CREATE TABLE community_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reporter_id INT NOT NULL COMMENT '举报人ID',
    target_type ENUM('topic', 'comment') NOT NULL COMMENT '举报对象类型',
    target_id INT NOT NULL COMMENT '举报对象ID',
    reason TEXT NOT NULL COMMENT '举报原因',
    status ENUM('pending', 'processed', 'rejected') DEFAULT 'pending' COMMENT '处理状态',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (reporter_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_target (target_type, target_id),
    INDEX idx_status (status),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='社区举报表';

-- ============================================
-- 8. 日志相关表
-- ============================================

-- 操作日志表
CREATE TABLE operation_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT COMMENT '用户ID',
    operation_type VARCHAR(50) NOT NULL COMMENT '操作类型：login, logout, create, update, delete等',
    module VARCHAR(50) COMMENT '模块：user, task, decision等',
    target_id INT COMMENT '目标ID',
    target_type VARCHAR(50) COMMENT '目标类型',
    description TEXT COMMENT '操作描述',
    ip_address VARCHAR(50) COMMENT 'IP地址',
    user_agent TEXT COMMENT '用户代理',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_user_id (user_id),
    INDEX idx_operation_type (operation_type),
    INDEX idx_module (module),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='操作日志表';

-- 系统日志表
CREATE TABLE system_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    log_level ENUM('info', 'warning', 'error') DEFAULT 'info' COMMENT '日志级别',
    log_type VARCHAR(50) NOT NULL COMMENT '日志类型：server, api, database等',
    message TEXT NOT NULL COMMENT '日志消息',
    details TEXT COMMENT '详细信息（JSON格式）',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_log_level (log_level),
    INDEX idx_log_type (log_type),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统日志表';

-- 异常日志表
CREATE TABLE error_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    error_type VARCHAR(50) NOT NULL COMMENT '错误类型：exception, permission, data等',
    error_code VARCHAR(50) COMMENT '错误代码',
    error_message TEXT NOT NULL COMMENT '错误消息',
    stack_trace TEXT COMMENT '堆栈跟踪',
    user_id INT COMMENT '用户ID',
    request_url VARCHAR(500) COMMENT '请求URL',
    request_method VARCHAR(10) COMMENT '请求方法',
    request_params TEXT COMMENT '请求参数（JSON格式）',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_error_type (error_type),
    INDEX idx_user_id (user_id),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='异常日志表';

-- 管理员通知表
CREATE TABLE admin_notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL COMMENT '管理员用户ID',
    notification_type VARCHAR(50) NOT NULL COMMENT '通知类型：task/decision/review/system/warning',
    title VARCHAR(255) NOT NULL COMMENT '通知标题',
    content TEXT COMMENT '通知内容',
    related_type VARCHAR(50) COMMENT '关联对象类型：task/decision/warning/request',
    related_id INT COMMENT '关联对象ID',
    status ENUM('unread', 'read', 'deleted') DEFAULT 'unread' COMMENT '状态',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_notification_type (notification_type),
    INDEX idx_status (status),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='管理员系统通知表';

-- ============================================
-- 9. 预警相关表
-- ============================================

-- 预警规则表
CREATE TABLE warning_rules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    rule_name VARCHAR(100) NOT NULL COMMENT '规则名称',
    rule_type ENUM('decision', 'task', 'custom') NOT NULL COMMENT '规则类型',
    rule_config TEXT NOT NULL COMMENT '规则配置（JSON格式）',
    is_enabled TINYINT(1) DEFAULT 1 COMMENT '是否启用',
    creator_id INT NOT NULL COMMENT '创建人ID',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (creator_id) REFERENCES users(id) ON DELETE RESTRICT,
    INDEX idx_rule_type (rule_type),
    INDEX idx_is_enabled (is_enabled)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='预警规则表';

-- 预警记录表
CREATE TABLE warnings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    rule_id INT COMMENT '规则ID',
    warning_type ENUM('decision', 'task', 'system') NOT NULL COMMENT '预警类型',
    target_id INT NOT NULL COMMENT '目标ID',
    target_type VARCHAR(50) NOT NULL COMMENT '目标类型',
    severity ENUM('low', 'medium', 'high', 'critical') DEFAULT 'medium' COMMENT '严重程度',
    title VARCHAR(200) NOT NULL COMMENT '预警标题',
    content TEXT NOT NULL COMMENT '预警内容',
    status ENUM('pending', 'processing', 'resolved', 'ignored') DEFAULT 'pending' COMMENT '处理状态',
    handler_id INT COMMENT '处理人ID',
    handle_time DATETIME COMMENT '处理时间',
    handle_comment TEXT COMMENT '处理意见',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (rule_id) REFERENCES warning_rules(id) ON DELETE SET NULL,
    FOREIGN KEY (handler_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_warning_type (warning_type),
    INDEX idx_target (target_type, target_id),
    INDEX idx_status (status),
    INDEX idx_severity (severity),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='预警记录表';

-- ============================================
-- 10. 插入初始测试数据
-- ============================================

-- 插入用户数据（密码使用SHA256加密）
-- admin密码：admin123
-- expert密码：expert123
INSERT INTO users (username, password, role, status, level) VALUES
('admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin', 'enabled', 5),
('expert1', '34a6c1a9600377c8dc05ea00380f406fb52e8104e921dc6bd5869bfdf1516164', 'expert', 'enabled', 3),
('expert2', '34a6c1a9600377c8dc05ea00380f406fb52e8104e921dc6bd5869bfdf1516164', 'expert', 'enabled', 4),
('expert3', '34a6c1a9600377c8dc05ea00380f406fb52e8104e921dc6bd5869bfdf1516164', 'expert', 'enabled', 2);

-- 插入专家信息
INSERT INTO expert_info (user_id, real_name, email, organization, position, research_field) VALUES
(2, '张专家', 'expert1@example.com', 'XX大学', '教授', '人工智能'),
(3, '王专家', 'expert2@example.com', 'XX大学', '高级工程师', '人工智能'),
(4, '李专家', 'expert3@example.com', 'XX研究院', '高级工程师', '大数据');

-- 追加管理员与专家账号（用于管理端/专家端展示）
INSERT INTO users (username, password, role, status, level) VALUES
('admin2', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin', 'enabled', 4),
('admin_ops', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'admin', 'enabled', 4),
('expert3', '34a6c1a9600377c8dc05ea00380f406fb52e8104e921dc6bd5869bfdf1516164', 'expert', 'enabled', 4),
('expert4', '34a6c1a9600377c8dc05ea00380f406fb52e8104e921dc6bd5869bfdf1516164', 'expert', 'enabled', 1);

INSERT INTO expert_info (user_id, real_name, email, organization, position, research_field, expertise_areas, bio)
SELECT u.id, '王专家', 'expert3@example.com', '智策科技', '技术总监', '云计算',
       '["云原生","微服务","DevOps"]', '长期从事企业云平台迁移与系统可靠性建设。'
FROM users u WHERE u.username = 'expert3';

INSERT INTO expert_info (user_id, real_name, email, organization, position, research_field, expertise_areas, bio)
SELECT u.id, '赵专家', 'expert4@example.com', '数据创新实验室', '数据科学家', '机器学习',
       '["推荐系统","A/B测试","特征工程"]', '专注推荐系统与增长实验，擅长从业务指标反推模型优化。'
FROM users u WHERE u.username = 'expert4';

-- 决策模板（差异化分类）
INSERT INTO decision_templates (name, description, category, template_file_url, status, creator_id)
SELECT '技术选型模板-云原生', '用于云原生改造任务的技术选型分析。', '技术选型', '/uploads/templates/cloud-native-template.docx', 'active', u.id
FROM users u WHERE u.username = 'admin';

INSERT INTO decision_templates (name, description, category, template_file_url, status, creator_id)
SELECT '风险评估模板-数据安全', '用于数据安全与合规的风险评估。', '风险评估', '/uploads/templates/security-risk-template.docx', 'active', u.id
FROM users u WHERE u.username = 'admin2';

-- 团队与成员
INSERT INTO teams (name, description, leader_id, level, qualification_status, status, qualification_file_url)
SELECT '云平台攻坚队', '负责高并发业务的云化改造与成本优化。', u.id, 4, 'approved', 'enabled', '/uploads/team_qualifications/cloud_team.pdf'
FROM users u WHERE u.username = 'expert3';

INSERT INTO teams (name, description, leader_id, level, qualification_status, status, qualification_file_url)
SELECT '智能推荐实验组', '聚焦推荐系统迭代与用户增长实验。', u.id, 3, 'pending', 'enabled', '/uploads/team_qualifications/reco_team.pdf'
FROM users u WHERE u.username = 'expert2';

INSERT INTO team_members (team_id, user_id, role, status)
SELECT t.id, u.id, 'leader', 'active'
FROM teams t
JOIN users u ON u.username = 'expert3'
WHERE t.name = '云平台攻坚队';

INSERT INTO team_members (team_id, user_id, role, status)
SELECT t.id, u.id, 'member', 'active'
FROM teams t
JOIN users u ON u.username IN ('expert1', 'expert4')
WHERE t.name = '云平台攻坚队';

INSERT INTO team_members (team_id, user_id, role, status)
SELECT t.id, u.id, 'leader', 'active'
FROM teams t
JOIN users u ON u.username = 'expert2'
WHERE t.name = '智能推荐实验组';

INSERT INTO team_members (team_id, user_id, role, status)
SELECT t.id, u.id, 'member', 'active'
FROM teams t
JOIN users u ON u.username IN ('expert1', 'expert3')
WHERE t.name = '智能推荐实验组';

-- 任务（覆盖多状态）
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, team_id, template_id, priority, deadline, accept_time, response_time, create_time)
SELECT
  '政务系统云原生改造方案',
  '需在不影响现网业务的前提下完成容器化改造，输出分阶段迁移路线与回滚策略。',
  '技术决策', '政务数字化', 'in_progress',
  p.id, a.id, t.id, dt.id, 'urgent',
  DATE_ADD(NOW(), INTERVAL 10 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY), 35, DATE_SUB(NOW(), INTERVAL 4 DAY)
FROM users p
JOIN users a ON a.username = 'expert3'
JOIN teams t ON t.name = '云平台攻坚队'
JOIN decision_templates dt ON dt.name = '技术选型模板-云原生'
WHERE p.username = 'admin';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, template_id, priority, deadline, create_time)
SELECT
  '电商推荐策略复盘',
  '对近三个月推荐效果进行归因分析，形成策略迭代建议并评估收益风险。',
  '技术咨询', '电子商务', 'assigned',
  p.id, a.id, dt.id, 'high',
  DATE_ADD(NOW(), INTERVAL 7 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY)
FROM users p
JOIN users a ON a.username = 'expert4'
JOIN decision_templates dt ON dt.name = '风险评估模板-数据安全'
WHERE p.username = 'admin2';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, priority, deadline, create_time)
SELECT
  '日志平台统一治理',
  '统一业务日志采集规范，减少日志孤岛并提升故障定位效率。',
  '技术决策', '企业服务', 'pending',
  p.id, 'medium', DATE_ADD(NOW(), INTERVAL 14 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY)
FROM users p
WHERE p.username = 'admin_ops';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, deadline, accept_time, completion_time, response_time, create_time)
SELECT
  '模型服务降本评估',
  '对线上模型服务进行资源评估和弹性策略优化，平衡成本与时延。',
  '风险决策', '人工智能', 'completed',
  p.id, a.id, 'high',
  DATE_SUB(NOW(), INTERVAL 1 DAY), DATE_SUB(NOW(), INTERVAL 8 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY), 60, DATE_SUB(NOW(), INTERVAL 10 DAY)
FROM users p
JOIN users a ON a.username = 'expert2'
WHERE p.username = 'admin';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, reject_time, reject_reason, create_time)
SELECT
  '区块链溯源方案论证',
  '论证供应链场景下区块链溯源方案的投入产出比。',
  '技术咨询', '供应链', 'rejected',
  p.id, a.id, 'low',
  DATE_SUB(NOW(), INTERVAL 1 DAY), '当前排期冲突，建议改派。', DATE_SUB(NOW(), INTERVAL 5 DAY)
FROM users p
JOIN users a ON a.username = 'expert1'
WHERE p.username = 'admin2';

-- 任务协作者
INSERT INTO task_collaborators (task_id, user_id, role)
SELECT t.id, u.id, 'assistant'
FROM tasks t
JOIN users u ON u.username = 'expert1'
WHERE t.title = '政务系统云原生改造方案';

INSERT INTO task_collaborators (task_id, user_id, role)
SELECT t.id, u.id, 'assistant'
FROM tasks t
JOIN users u ON u.username = 'expert3'
WHERE t.title = '模型服务降本评估';

-- 决策与反馈（覆盖 pending/published）
INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id, publish_time, effect_index, adoption_rate, create_time)
SELECT
  t.id,
  '云原生改造三阶段实施方案',
  '第一阶段完成网关与配置中心迁移；第二阶段服务拆分与灰度；第三阶段全链路压测与降本优化。',
  '/uploads/decisions/cloud-migration-v1.pdf',
  'cloud-migration-v1.pdf',
  'published',
  u.id,
  DATE_SUB(NOW(), INTERVAL 1 DAY),
  82.5, 76.0,
  DATE_SUB(NOW(), INTERVAL 2 DAY)
FROM tasks t
JOIN users u ON u.username = 'expert3'
WHERE t.title = '政务系统云原生改造方案';

INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id, effect_index, adoption_rate, create_time)
SELECT
  t.id,
  '推荐策略实验设计草案',
  '建议采用双层召回+重排，新增多目标约束，并在高价值用户群体先行灰度实验。',
  '/uploads/decisions/reco-exp-draft.docx',
  'reco-exp-draft.docx',
  'pending',
  u.id,
  0, 0,
  DATE_SUB(NOW(), INTERVAL 1 DAY)
FROM tasks t
JOIN users u ON u.username = 'expert4'
WHERE t.title = '电商推荐策略复盘';

INSERT INTO decision_terms (decision_id, term_key, term_value, term_type)
SELECT d.id, 'SLA目标', '核心接口P95 < 120ms', 'performance'
FROM decisions d WHERE d.title = '云原生改造三阶段实施方案';

INSERT INTO decision_terms (decision_id, term_key, term_value, term_type)
SELECT d.id, '资源策略', '非高峰自动缩容至50%', 'cost'
FROM decisions d WHERE d.title = '云原生改造三阶段实施方案';

INSERT INTO decision_feedback (decision_id, feedback_type, content, effect_rating, feedbacker_id, reply_content, reply_time, create_time)
SELECT d.id, 'effect', '首周灰度后错误率下降明显，建议扩大流量比例。', 5, u.id, '已纳入下一阶段计划。', DATE_SUB(NOW(), INTERVAL 8 HOUR), DATE_SUB(NOW(), INTERVAL 12 HOUR)
FROM decisions d
JOIN users u ON u.username = 'admin'
WHERE d.title = '云原生改造三阶段实施方案';

-- 社区话题/评论/点赞/收藏（差异化内容）
INSERT INTO community_topics (title, content, author_id, category, field, status, is_pinned, view_count, like_count, comment_count, create_time)
SELECT
  '生产环境灰度发布实践：如何避免回滚风暴',
  '我们在最近一次大促前完成了灰度发布流程改造，核心在于发布门禁、可观测性和自动回滚阈值的组合配置。',
  u.id, '经验分享', '云计算', 'published', 1, 268, 14, 3, DATE_SUB(NOW(), INTERVAL 3 DAY)
FROM users u WHERE u.username = 'expert3';

INSERT INTO community_topics (title, content, author_id, category, field, status, is_pinned, view_count, like_count, comment_count, create_time)
SELECT
  '推荐系统中“短期点击率”和“长期留存”的冲突如何平衡？',
  '欢迎讨论多目标优化中的权重设置、样本构造与离线评估指标的取舍经验。',
  u.id, '讨论提问', '机器学习', 'published', 0, 189, 9, 2, DATE_SUB(NOW(), INTERVAL 2 DAY)
FROM users u WHERE u.username = 'expert4';

INSERT INTO community_topics (title, content, author_id, category, field, status, is_pinned, view_count, like_count, comment_count, create_time)
SELECT
  '数据权限分级落地记录（含踩坑）',
  '从表级到字段级权限的迁移过程中，最容易忽略的是缓存层与导出链路的权限透传。',
  u.id, '经验分享', '大数据', 'pending', 0, 52, 1, 0, DATE_SUB(NOW(), INTERVAL 1 DAY)
FROM users u WHERE u.username = 'expert2';

INSERT INTO community_comments (topic_id, author_id, content, status, create_time)
SELECT t.id, u.id, '我们也遇到过类似问题，建议把回滚阈值拆成错误率和延迟两条线。', 'published', DATE_SUB(NOW(), INTERVAL 2 DAY)
FROM community_topics t
JOIN users u ON u.username = 'expert1'
WHERE t.title = '生产环境灰度发布实践：如何避免回滚风暴';

INSERT INTO community_comments (topic_id, author_id, content, status, create_time)
SELECT t.id, u.id, '同意，另外可以增加用户分层的长期指标观测窗口。', 'published', DATE_SUB(NOW(), INTERVAL 1 DAY)
FROM community_topics t
JOIN users u ON u.username = 'expert3'
WHERE t.title = '推荐系统中“短期点击率”和“长期留存”的冲突如何平衡？';

INSERT INTO community_likes (user_id, target_type, target_id, create_time)
SELECT u.id, 'topic', t.id, DATE_SUB(NOW(), INTERVAL 1 DAY)
FROM users u
JOIN community_topics t ON t.title = '生产环境灰度发布实践：如何避免回滚风暴'
WHERE u.username IN ('expert1', 'expert2', 'expert4');

INSERT INTO community_likes (user_id, target_type, target_id, create_time)
SELECT u.id, 'topic', t.id, DATE_SUB(NOW(), INTERVAL 8 HOUR)
FROM users u
JOIN community_topics t ON t.title = '推荐系统中“短期点击率”和“长期留存”的冲突如何平衡？'
WHERE u.username IN ('expert1', 'expert2');

INSERT INTO community_favorites (user_id, topic_id, create_time)
SELECT u.id, t.id, DATE_SUB(NOW(), INTERVAL 6 HOUR)
FROM users u
JOIN community_topics t ON t.title = '生产环境灰度发布实践：如何避免回滚风暴'
WHERE u.username = 'expert4';

INSERT INTO community_favorites (user_id, topic_id, create_time)
SELECT u.id, t.id, DATE_SUB(NOW(), INTERVAL 3 HOUR)
FROM users u
JOIN community_topics t ON t.title = '推荐系统中“短期点击率”和“长期留存”的冲突如何平衡？'
WHERE u.username = 'expert3';

-- 好友关系与群聊（用于聊天页面展示）
INSERT INTO friendships (user_id, friend_id, status, create_time)
SELECT u1.id, u2.id, 'accepted', DATE_SUB(NOW(), INTERVAL 7 DAY)
FROM users u1 JOIN users u2 ON u2.username = 'expert2'
WHERE u1.username = 'expert1';

INSERT INTO friendships (user_id, friend_id, status, create_time)
SELECT u1.id, u2.id, 'accepted', DATE_SUB(NOW(), INTERVAL 7 DAY)
FROM users u1 JOIN users u2 ON u2.username = 'expert1'
WHERE u1.username = 'expert2';

INSERT INTO friendships (user_id, friend_id, status, create_time)
SELECT u1.id, u2.id, 'pending', DATE_SUB(NOW(), INTERVAL 1 DAY)
FROM users u1 JOIN users u2 ON u2.username = 'expert4'
WHERE u1.username = 'expert3';

INSERT INTO chat_groups (name, description, creator_id, create_time)
SELECT '云改造项目群', '讨论政务系统云原生改造相关事项。', u.id, DATE_SUB(NOW(), INTERVAL 3 DAY)
FROM users u WHERE u.username = 'expert3';

INSERT INTO chat_group_members (group_id, user_id, join_time)
SELECT g.id, u.id, DATE_SUB(NOW(), INTERVAL 3 DAY)
FROM chat_groups g
JOIN users u ON u.username IN ('expert1', 'expert2', 'expert3')
WHERE g.name = '云改造项目群';

INSERT INTO chat_messages (group_id, sender_id, message_type, content, is_read, create_time)
SELECT g.id, u.id, 'text', '我先整理现网依赖拓扑，今晚同步一版风险点。', 0, DATE_SUB(NOW(), INTERVAL 20 HOUR)
FROM chat_groups g
JOIN users u ON u.username = 'expert3'
WHERE g.name = '云改造项目群';

INSERT INTO chat_messages (group_id, sender_id, message_type, content, is_read, create_time)
SELECT g.id, u.id, 'text', '收到，我补充压测基线和回滚阈值建议。', 0, DATE_SUB(NOW(), INTERVAL 18 HOUR)
FROM chat_groups g
JOIN users u ON u.username = 'expert1'
WHERE g.name = '云改造项目群';

-- 预警规则/预警记录（用于预警展示）
INSERT INTO warning_rules (rule_name, rule_type, rule_config, is_enabled, creator_id, create_time)
SELECT '任务超期预警', 'task', '{"threshold_hours": 48, "levels": ["high","urgent"]}', 1, u.id, DATE_SUB(NOW(), INTERVAL 10 DAY)
FROM users u WHERE u.username = 'admin_ops';

INSERT INTO warnings (rule_id, warning_type, target_id, target_type, severity, title, content, status, create_time)
SELECT wr.id, 'task', t.id, 'task', 'high', '任务接近截止时间', '任务“电商推荐策略复盘”剩余时间不足24小时，请关注进度。', 'pending', DATE_SUB(NOW(), INTERVAL 4 HOUR)
FROM warning_rules wr
JOIN tasks t ON t.title = '电商推荐策略复盘'
WHERE wr.rule_name = '任务超期预警';

-- 管理员系统通知（用于系统通知页面展示）
INSERT INTO admin_notifications (user_id, notification_type, title, content, related_type, related_id, status, create_time)
SELECT u.id, 'task', '任务被专家拒绝', '专家 expert2 拒绝了任务“边缘节点调度策略验证”，拒绝原因：当前研究方向不匹配，建议改派云平台专家。', 'task', t.id, 'unread', DATE_SUB(NOW(), INTERVAL 6 HOUR)
FROM users u
JOIN tasks t ON t.title = '边缘节点调度策略验证'
WHERE u.username = 'admin_ops';

INSERT INTO admin_notifications (user_id, notification_type, title, content, related_type, related_id, status, create_time)
SELECT u.id, 'decision', '收到新的决策提交', '专家 expert3 已提交决策“云原生改造三阶段实施方案”，请尽快审核。', 'decision', d.id, 'unread', DATE_SUB(NOW(), INTERVAL 1 DAY)
FROM users u
JOIN decisions d ON d.title = '云原生改造三阶段实施方案'
WHERE u.username = 'admin';

INSERT INTO admin_notifications (user_id, notification_type, title, content, related_type, related_id, status, create_time)
SELECT u.id, 'warning', '系统生成异常预警', '系统检测到高优先级任务预警，请及时处理。', 'warning', w.id, 'read', DATE_SUB(NOW(), INTERVAL 3 HOUR)
FROM users u
JOIN warnings w ON w.title = '任务接近截止时间'
WHERE u.username = 'admin_ops';

-- 补充更多差异化任务与决策（用于统计/列表/详情展示）
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, deadline, accept_time, response_time, create_time)
SELECT
  '医疗影像AI质控策略评估',
  '评估多中心医疗影像场景下的模型漂移风险，提出分层质控与回滚策略。',
  '风险决策', '医疗健康', 'in_progress',
  p.id, a.id, 'high', DATE_ADD(NOW(), INTERVAL 12 DAY),
  DATE_SUB(NOW(), INTERVAL 1 DAY), 50, DATE_SUB(NOW(), INTERVAL 3 DAY)
FROM users p
JOIN users a ON a.username = 'expert4'
WHERE p.username = 'admin2';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, deadline, completion_time, response_time, create_time)
SELECT
  '跨区域数据同步链路优化',
  '优化跨区域主从同步链路，降低高峰期延迟和丢包风险。',
  '技术决策', '金融科技', 'completed',
  p.id, a.id, 'urgent', DATE_SUB(NOW(), INTERVAL 2 DAY),
  DATE_SUB(NOW(), INTERVAL 1 DAY), 40, DATE_SUB(NOW(), INTERVAL 9 DAY)
FROM users p
JOIN users a ON a.username = 'expert3'
WHERE p.username = 'admin_ops';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, team_id, priority, deadline, create_time)
SELECT
  '知识库问答系统上线评审',
  '上线前评审包括召回策略、敏感内容过滤与服务容量评估。',
  '技术咨询', '企业服务', 'assigned',
  p.id, t.id, 'medium', DATE_ADD(NOW(), INTERVAL 9 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY)
FROM users p
JOIN teams t ON t.name = '智能推荐实验组'
WHERE p.username = 'admin';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, reject_time, reject_reason, create_time)
SELECT
  '边缘节点调度策略验证',
  '验证边缘节点在突发流量场景下的调度策略与资源弹性。',
  '技术咨询', '物联网', 'rejected',
  p.id, a.id, 'medium', DATE_SUB(NOW(), INTERVAL 6 HOUR), '当前研究方向不匹配，建议改派云平台专家。', DATE_SUB(NOW(), INTERVAL 4 DAY)
FROM users p
JOIN users a ON a.username = 'expert2'
WHERE p.username = 'admin_ops';

-- 新增任务协作者
INSERT INTO task_collaborators (task_id, user_id, role)
SELECT t.id, u.id, 'assistant'
FROM tasks t
JOIN users u ON u.username = 'expert4'
WHERE t.title = '跨区域数据同步链路优化';

INSERT INTO task_collaborators (task_id, user_id, role)
SELECT t.id, u.id, 'assistant'
FROM tasks t
JOIN users u ON u.username = 'expert1'
WHERE t.title = '医疗影像AI质控策略评估';

-- 补充更多决策（覆盖 approved/rejected/draft）
INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id, reviewer_id, review_time, review_comment, publish_time, effect_index, adoption_rate, create_time)
SELECT
  t.id,
  '数据同步链路双通道改造方案',
  '采用主备双通道与按业务优先级分流，异常时自动降级到容灾链路。',
  '/uploads/decisions/sync-dual-channel.pdf',
  'sync-dual-channel.pdf',
  'approved',
  c.id,
  r.id,
  DATE_SUB(NOW(), INTERVAL 20 HOUR),
  '方案完整，可按阶段实施。',
  DATE_SUB(NOW(), INTERVAL 18 HOUR),
  79.3, 70.1,
  DATE_SUB(NOW(), INTERVAL 2 DAY)
FROM tasks t
JOIN users c ON c.username = 'expert3'
JOIN users r ON r.username = 'admin'
WHERE t.title = '跨区域数据同步链路优化';

INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id, reviewer_id, review_time, review_comment, effect_index, adoption_rate, create_time)
SELECT
  t.id,
  '医疗影像漂移监测闭环提案',
  '构建线上漂移监测、离线回灌评估、人工抽检三段闭环，按科室分桶治理。',
  '/uploads/decisions/medical-drift-loop.docx',
  'medical-drift-loop.docx',
  'rejected',
  c.id,
  r.id,
  DATE_SUB(NOW(), INTERVAL 10 HOUR),
  '需补充实施成本评估与合规边界说明。',
  0, 0,
  DATE_SUB(NOW(), INTERVAL 1 DAY)
FROM tasks t
JOIN users c ON c.username = 'expert4'
JOIN users r ON r.username = 'admin2'
WHERE t.title = '医疗影像AI质控策略评估';

INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id, effect_index, adoption_rate, create_time)
SELECT
  t.id,
  '知识库问答系统上线检查清单（草稿）',
  '草稿包含召回命中阈值、上下文窗口策略、敏感词拦截和人工兜底流程。',
  '/uploads/decisions/kb-launch-checklist-draft.docx',
  'kb-launch-checklist-draft.docx',
  'draft',
  c.id,
  0, 0,
  DATE_SUB(NOW(), INTERVAL 5 HOUR)
FROM tasks t
JOIN users c ON c.username = 'expert2'
WHERE t.title = '知识库问答系统上线评审';

-- 决策协作与词条
INSERT INTO decision_experts (decision_id, expert_id, role)
SELECT d.id, u.id, 'collaborator'
FROM decisions d
JOIN users u ON u.username = 'expert4'
WHERE d.title = '数据同步链路双通道改造方案';

INSERT INTO decision_terms (decision_id, term_key, term_value, term_type)
SELECT d.id, '回滚目标', '故障切换时间 < 5分钟', 'risk'
FROM decisions d
WHERE d.title = '数据同步链路双通道改造方案';

INSERT INTO decision_terms (decision_id, term_key, term_value, term_type)
SELECT d.id, '抽检比例', '高风险样本每日抽检 >= 2%', 'quality'
FROM decisions d
WHERE d.title = '医疗影像漂移监测闭环提案';

INSERT INTO decision_feedback (decision_id, feedback_type, content, effect_rating, feedbacker_id, create_time)
SELECT d.id, 'suggestion', '建议增加灰度阶段的业务告警阈值和责任人机制。', 4, u.id, DATE_SUB(NOW(), INTERVAL 6 HOUR)
FROM decisions d
JOIN users u ON u.username = 'admin_ops'
WHERE d.title = '数据同步链路双通道改造方案';

-- 补充跨月份历史数据（用于趋势图按日/周/月展示）
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, create_time, accept_time, completion_time, response_time)
SELECT
  '历史任务-云资源成本审计（3个月前）',
  '对多云资源账单进行成本归因和冗余资源识别。',
  '技术咨询', '云计算', 'completed',
  p.id, a.id, 'medium',
  DATE_SUB(NOW(), INTERVAL 95 DAY),
  DATE_SUB(NOW(), INTERVAL 93 DAY),
  DATE_SUB(NOW(), INTERVAL 88 DAY),
  90
FROM users p JOIN users a ON a.username = 'expert3'
WHERE p.username = 'admin';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, create_time, accept_time, completion_time, response_time)
SELECT
  '历史任务-推荐系统冷启动策略（2个月前）',
  '优化新用户与新物料场景下的冷启动策略。',
  '技术决策', '电子商务', 'completed',
  p.id, a.id, 'high',
  DATE_SUB(NOW(), INTERVAL 72 DAY),
  DATE_SUB(NOW(), INTERVAL 70 DAY),
  DATE_SUB(NOW(), INTERVAL 65 DAY),
  60
FROM users p JOIN users a ON a.username = 'expert4'
WHERE p.username = 'admin2';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, create_time, accept_time, response_time)
SELECT
  '历史任务-跨域数据权限梳理（2个月前）',
  '梳理多系统数据权限边界，形成统一访问控制建议。',
  '风险决策', '大数据', 'in_progress',
  p.id, a.id, 'high',
  DATE_SUB(NOW(), INTERVAL 60 DAY),
  DATE_SUB(NOW(), INTERVAL 58 DAY),
  110
FROM users p JOIN users a ON a.username = 'expert2'
WHERE p.username = 'admin_ops';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, create_time, reject_time, reject_reason)
SELECT
  '历史任务-边缘设备日志采样优化（1个月前）',
  '优化边缘日志采样与回传策略，减少带宽消耗。',
  '技术咨询', '物联网', 'rejected',
  p.id, a.id, 'low',
  DATE_SUB(NOW(), INTERVAL 45 DAY),
  DATE_SUB(NOW(), INTERVAL 43 DAY),
  '当期项目冲突，无法投入足够时间。'
FROM users p JOIN users a ON a.username = 'expert1'
WHERE p.username = 'admin';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, create_time, accept_time, completion_time, response_time)
SELECT
  '历史任务-模型推理链路压测（1个月前）',
  '对模型推理服务进行全链路压测并输出容量建议。',
  '技术决策', '人工智能', 'completed',
  p.id, a.id, 'urgent',
  DATE_SUB(NOW(), INTERVAL 34 DAY),
  DATE_SUB(NOW(), INTERVAL 33 DAY),
  DATE_SUB(NOW(), INTERVAL 28 DAY),
  40
FROM users p JOIN users a ON a.username = 'expert3'
WHERE p.username = 'admin2';

INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, create_time)
SELECT
  '历史任务-知识图谱质量复核（半个月前）',
  '对知识图谱关系质量与冲突规则进行专项复核。',
  '技术咨询', '企业服务', 'assigned',
  p.id, a.id, 'medium',
  DATE_SUB(NOW(), INTERVAL 16 DAY)
FROM users p JOIN users a ON a.username = 'expert4'
WHERE p.username = 'admin_ops';

-- 历史决策（跨月份）
INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id, reviewer_id, review_time, publish_time, effect_index, adoption_rate, create_time)
SELECT
  t.id,
  '历史决策-云成本优化分层治理方案',
  '按业务线建立分层预算与弹性阈值，结合闲置资源回收机制。',
  '/uploads/decisions/history-cloud-cost.pdf',
  'history-cloud-cost.pdf',
  'published',
  c.id,
  r.id,
  DATE_SUB(NOW(), INTERVAL 90 DAY),
  DATE_SUB(NOW(), INTERVAL 89 DAY),
  75.2, 68.4,
  DATE_SUB(NOW(), INTERVAL 92 DAY)
FROM tasks t
JOIN users c ON c.username = 'expert3'
JOIN users r ON r.username = 'admin'
WHERE t.title = '历史任务-云资源成本审计（3个月前）';

INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id, reviewer_id, review_time, publish_time, effect_index, adoption_rate, create_time)
SELECT
  t.id,
  '历史决策-推荐冷启动双轨方案',
  '采用规则兜底与轻量模型并行，逐步切换到个性化策略。',
  '/uploads/decisions/history-cold-start.docx',
  'history-cold-start.docx',
  'approved',
  c.id,
  r.id,
  DATE_SUB(NOW(), INTERVAL 66 DAY),
  DATE_SUB(NOW(), INTERVAL 65 DAY),
  81.8, 74.6,
  DATE_SUB(NOW(), INTERVAL 69 DAY)
FROM tasks t
JOIN users c ON c.username = 'expert4'
JOIN users r ON r.username = 'admin2'
WHERE t.title = '历史任务-推荐系统冷启动策略（2个月前）';

INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id, create_time)
SELECT
  t.id,
  '历史决策-权限边界治理草案',
  '草案阶段，待补充跨域审计链路与追责闭环。',
  '/uploads/decisions/history-data-permission-draft.docx',
  'history-data-permission-draft.docx',
  'draft',
  c.id,
  DATE_SUB(NOW(), INTERVAL 57 DAY)
FROM tasks t
JOIN users c ON c.username = 'expert2'
WHERE t.title = '历史任务-跨域数据权限梳理（2个月前）';

INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id, reviewer_id, review_time, review_comment, create_time)
SELECT
  t.id,
  '历史决策-推理链路容量分级预案',
  '将容量按高峰、平峰、低峰分级，结合熔断和降级策略。',
  '/uploads/decisions/history-inference-capacity.pdf',
  'history-inference-capacity.pdf',
  'rejected',
  c.id,
  r.id,
  DATE_SUB(NOW(), INTERVAL 27 DAY),
  '请补充故障演练数据与业务影响评估。',
  DATE_SUB(NOW(), INTERVAL 30 DAY)
FROM tasks t
JOIN users c ON c.username = 'expert3'
JOIN users r ON r.username = 'admin_ops'
WHERE t.title = '历史任务-模型推理链路压测（1个月前）';

-- ============================================
-- 脚本执行完成
-- ============================================
-- 说明：
-- 1. 所有表结构已创建完成
-- 2. 已包含所有最新字段（template_file_url, decision_file_url, decision_file_name等）
-- 3. expert_qualifications表使用material_name和material_type字段
-- 4. decision_templates表已删除template_content字段，添加template_file_url和category字段
-- 5. 已插入初始测试用户数据
-- ============================================
