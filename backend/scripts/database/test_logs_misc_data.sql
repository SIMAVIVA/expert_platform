-- 日志与综合业务测试数据脚本
-- 目标：
-- 1) 快速生成日志页面可用的操作/系统/异常日志数据
-- 2) 生成少量其他业务数据（任务、决策、预警、通知、社区）用于联调
-- 3) 支持重复执行：仅清理并重建带 [TEST_SEED] 前缀的数据

-- 注意：
-- 1) 请先在客户端选择正确数据库（或自行取消注释下一行并改成你的库名）
-- USE expert_platform;
-- 2) 本脚本依赖已存在基础表结构（建议先执行 init_db_complete.sql）

-- --------------------------------------------
-- 0) 基础用户ID（依赖 init_db_complete.sql 中默认账号）
-- --------------------------------------------
SET @admin_id = (
    SELECT id FROM users
    WHERE username = 'admin'
    ORDER BY id
    LIMIT 1
);
SET @admin_ops_id = (
    SELECT id FROM users
    WHERE username = 'admin_ops'
    ORDER BY id
    LIMIT 1
);
SET @expert1_id = (
    SELECT id FROM users
    WHERE username = 'expert1'
    ORDER BY id
    LIMIT 1
);
SET @expert2_id = (
    SELECT id FROM users
    WHERE username = 'expert2'
    ORDER BY id
    LIMIT 1
);
SET @expert3_id = (
    SELECT id FROM users
    WHERE username = 'expert3'
    ORDER BY id
    LIMIT 1
);
SET @expert4_id = (
    SELECT id FROM users
    WHERE username = 'expert4'
    ORDER BY id
    LIMIT 1
);

-- 兜底：若指定用户名不存在，则按角色回退
SET @admin_id = COALESCE(@admin_id, (SELECT id FROM users WHERE role = 'admin' ORDER BY id LIMIT 1));
SET @admin_ops_id = COALESCE(@admin_ops_id, @admin_id);
SET @expert1_id = COALESCE(@expert1_id, (SELECT id FROM users WHERE role = 'expert' ORDER BY id LIMIT 1));
SET @expert2_id = COALESCE(@expert2_id, @expert1_id);
SET @expert3_id = COALESCE(@expert3_id, @expert2_id);
SET @expert4_id = COALESCE(@expert4_id, @expert3_id);

-- --------------------------------------------
-- 1) 清理旧测试数据（仅清理 [TEST_SEED] 前缀）
-- --------------------------------------------
DELETE FROM admin_notifications WHERE title LIKE '[TEST_SEED]%';
DELETE FROM warnings WHERE title LIKE '[TEST_SEED]%';
DELETE FROM warning_rules WHERE rule_name LIKE '[TEST_SEED]%';

DELETE FROM decision_feedback
WHERE content LIKE '[TEST_SEED]%';

DELETE FROM decisions
WHERE title LIKE '[TEST_SEED]%';

DELETE FROM tasks
WHERE title LIKE '[TEST_SEED]%';

DELETE FROM community_comments
WHERE content LIKE '[TEST_SEED]%';

DELETE FROM community_topics
WHERE title LIKE '[TEST_SEED]%';

DELETE FROM operation_logs
WHERE description LIKE '[TEST_SEED]%';

DELETE FROM system_logs
WHERE message LIKE '[TEST_SEED]%';

DELETE FROM error_logs
WHERE error_message LIKE '[TEST_SEED]%';

-- --------------------------------------------
-- 2) 生成操作日志（operation_logs）
-- --------------------------------------------
INSERT INTO operation_logs (
    user_id, operation_type, module, target_id, target_type, description, ip_address, user_agent, create_time
) VALUES
(@admin_id,   'login',  'user',      @admin_id,  'user',     '[TEST_SEED] 管理员登录后台',                  '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 11 HOUR)),
(@admin_id,   'create', 'task',      NULL,       'task',     '[TEST_SEED] 创建任务草稿并分配专家',          '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 10 HOUR)),
(@admin_id,   'update', 'task',      NULL,       'task',     '[TEST_SEED] 更新任务截止时间与优先级',        '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 9 HOUR)),
(@expert3_id, 'create', 'decision',  NULL,       'decision', '[TEST_SEED] 提交决策方案初稿',                '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 8 HOUR)),
(@expert2_id, 'review', 'community', NULL,       'topic',    '[TEST_SEED] 社区帖子进入待审核状态',          '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 7 HOUR)),
(@admin_ops_id,'update','warning',   NULL,       'rule',     '[TEST_SEED] 调整预警规则阈值',                '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 6 HOUR)),
(@admin_id,   'publish','decision',  NULL,       'decision', '[TEST_SEED] 发布决策并通知相关人员',          '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 5 HOUR)),
(@expert1_id, 'logout', 'user',      @expert1_id,'user',     '[TEST_SEED] 专家退出登录',                    '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 4 HOUR)),
(@admin_id,   'delete', 'template',  NULL,       'template', '[TEST_SEED] 删除过期模板版本',                '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 3 HOUR)),
(@admin_ops_id,'review','expert',    @expert4_id,'expert',   '[TEST_SEED] 审核专家资质材料',                '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 2 HOUR)),
(@admin_id,   'update', 'team',      NULL,       'team',     '[TEST_SEED] 更新团队成员角色',                '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 90 MINUTE)),
(@admin_id,   'create', 'notification', NULL,    'notification', '[TEST_SEED] 创建系统通知公告',            '127.0.0.1', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', DATE_SUB(NOW(), INTERVAL 30 MINUTE));

-- --------------------------------------------
-- 3) 生成系统日志（system_logs）
-- --------------------------------------------
INSERT INTO system_logs (log_level, log_type, message, details, create_time) VALUES
('info',    'server',   '[TEST_SEED] 应用启动完成，监听 5000 端口',                           '{"module":"app","pid":9527}', DATE_SUB(NOW(), INTERVAL 9 HOUR)),
('info',    'api',      '[TEST_SEED] GET /api/admin/logs/operation 200',                    '{"duration_ms":38,"size":4096}', DATE_SUB(NOW(), INTERVAL 8 HOUR)),
('warning', 'api',      '[TEST_SEED] GET /api/admin/logs/system 查询耗时偏高',               '{"duration_ms":620,"threshold_ms":500}', DATE_SUB(NOW(), INTERVAL 7 HOUR)),
('error',   'database', '[TEST_SEED] decision_feedback 插入失败后自动回滚',                 '{"error":"deadlock","retry":1}', DATE_SUB(NOW(), INTERVAL 6 HOUR)),
('info',    'database', '[TEST_SEED] tasks 索引命中率提升',                                  '{"index":"idx_status","hit_rate":"97.2%"}', DATE_SUB(NOW(), INTERVAL 5 HOUR)),
('warning', 'server',   '[TEST_SEED] 磁盘可用空间低于 20%',                                  '{"disk":"C:","free_gb":18}', DATE_SUB(NOW(), INTERVAL 4 HOUR)),
('info',    'api',      '[TEST_SEED] POST /api/community/topics 201',                        '{"duration_ms":82}', DATE_SUB(NOW(), INTERVAL 3 HOUR)),
('error',   'api',      '[TEST_SEED] GET /api/admin/files/download 500',                     '{"exception":"FileNotFoundError"}', DATE_SUB(NOW(), INTERVAL 2 HOUR)),
('info',    'server',   '[TEST_SEED] 定时任务 completed: cleanup_temp_files',                '{"job":"cleanup_temp_files","elapsed_ms":157}', DATE_SUB(NOW(), INTERVAL 1 HOUR)),
('info',    'database', '[TEST_SEED] 日志归档批次执行完成',                                  '{"archived_rows":128}', DATE_SUB(NOW(), INTERVAL 25 MINUTE));

-- --------------------------------------------
-- 4) 生成异常日志（error_logs）
-- --------------------------------------------
INSERT INTO error_logs (
    error_type, error_code, error_message, stack_trace, user_id, request_url, request_method, request_params, create_time
) VALUES
('exception',  'E500_DECISION', '[TEST_SEED] 决策详情解析失败：JSONDecodeError', 'Traceback ... JSONDecodeError: Expecting value', @admin_id,   '/api/admin/decisions/12',        'GET',  '{"decision_id":12}', DATE_SUB(NOW(), INTERVAL 8 HOUR)),
('permission', 'E403_ROLE',     '[TEST_SEED] 权限不足：expert 访问 admin 接口',    'Traceback ... PermissionError',                    @expert1_id, '/api/admin/logs/operation',      'GET',  '{"page":1}',       DATE_SUB(NOW(), INTERVAL 7 HOUR)),
('data',       'E422_TASK',     '[TEST_SEED] 任务状态流转非法：completed->pending','Traceback ... ValueError',                         @admin_id,   '/api/tasks/update-status',        'POST', '{"status":"pending"}', DATE_SUB(NOW(), INTERVAL 6 HOUR)),
('exception',  'E500_DB',       '[TEST_SEED] 数据库连接超时',                        'Traceback ... OperationalError: timeout',          @admin_ops_id,'/api/admin/statistics/overview', 'GET',  '{}',               DATE_SUB(NOW(), INTERVAL 5 HOUR)),
('permission', 'E401_TOKEN',    '[TEST_SEED] Token 已过期',                         'Traceback ... Unauthorized',                       @expert2_id, '/api/expert/tasks/list',         'GET',  '{"page":1}',       DATE_SUB(NOW(), INTERVAL 4 HOUR)),
('data',       'E400_PARAM',    '[TEST_SEED] 参数格式错误：end_date 小于 start_date','Traceback ... BadRequest',                         @admin_id,   '/api/admin/logs/export',          'POST', '{"start_date":"2026-03-10","end_date":"2026-03-01"}', DATE_SUB(NOW(), INTERVAL 3 HOUR)),
('exception',  'E500_FILE',     '[TEST_SEED] 文件下载失败：路径不存在',               'Traceback ... FileNotFoundError',                  @admin_id,   '/api/admin/files/download',       'GET',  '{"resource_type":"decision"}', DATE_SUB(NOW(), INTERVAL 2 HOUR)),
('data',       'E409_DUPLICATE','[TEST_SEED] 重复提交点赞请求',                       'Traceback ... IntegrityError',                     @expert3_id, '/api/community/comments/5/like',  'POST', '{"comment_id":5}', DATE_SUB(NOW(), INTERVAL 70 MINUTE)),
('permission', 'E403_AUDIT',    '[TEST_SEED] 非管理员尝试修改审核规则',               'Traceback ... Forbidden',                          @expert4_id, '/api/community/admin/audit-config','PUT', '{"pass_score":80}', DATE_SUB(NOW(), INTERVAL 40 MINUTE)),
('exception',  'E500_UNKNOWN',  '[TEST_SEED] 未捕获异常：NoneType object has no attr','Traceback ... AttributeError',                     @admin_id,   '/api/admin/community/topics',     'GET',  '{"page":1}',       DATE_SUB(NOW(), INTERVAL 20 MINUTE));

-- --------------------------------------------
-- 5) 其他业务测试数据（任务/决策/预警/通知/社区）
-- --------------------------------------------
INSERT INTO tasks (
    title, description, task_type, industry, status, publisher_id, assigned_to, priority,
    deadline, accept_time, response_time, create_time
) VALUES
('[TEST_SEED] 日志链路稳定性评估', '评估后台日志采集、存储、检索链路的稳定性并给出优化建议。', '技术决策', '企业服务', 'in_progress', COALESCE(@admin_id, @admin_ops_id), @expert3_id, 'high',
 DATE_ADD(NOW(), INTERVAL 5 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY), 35, DATE_SUB(NOW(), INTERVAL 2 DAY)),
('[TEST_SEED] 社区自动审核策略复核', '复核社区自动审核规则，评估误杀率与漏检率。', '风险决策', '内容治理', 'assigned', COALESCE(@admin_ops_id, @admin_id), @expert2_id, 'medium',
 DATE_ADD(NOW(), INTERVAL 7 DAY), NULL, NULL, DATE_SUB(NOW(), INTERVAL 1 DAY));

INSERT INTO decisions (
    task_id, title, content, decision_file_url, decision_file_name, status, creator_id,
    reviewer_id, review_time, review_comment, publish_time, effect_index, adoption_rate, create_time
)
SELECT
    t.id,
    '[TEST_SEED] 日志采集与分级落地方案',
    '建议先统一字段规范，再分阶段推进采样策略和冷热分层，最后补齐告警联动。',
    '/uploads/decisions/test-seed-log-plan.pdf',
    'test-seed-log-plan.pdf',
    'published',
    @expert3_id,
    @admin_id,
    DATE_SUB(NOW(), INTERVAL 6 HOUR),
    '方案结构清晰，可直接进入试点。',
    DATE_SUB(NOW(), INTERVAL 5 HOUR),
    88.00,
    79.50,
    DATE_SUB(NOW(), INTERVAL 8 HOUR)
FROM tasks t
WHERE t.title = '[TEST_SEED] 日志链路稳定性评估'
LIMIT 1;

INSERT INTO warning_rules (rule_name, rule_type, rule_config, is_enabled, creator_id, create_time)
VALUES (
    '[TEST_SEED] 日志错误率阈值预警',
    'custom',
    '{"source":"system_logs","error_ratio_threshold":0.15,"window_minutes":30}',
    1,
    COALESCE(@admin_ops_id, @admin_id),
    DATE_SUB(NOW(), INTERVAL 2 DAY)
);

INSERT INTO warnings (
    rule_id, warning_type, target_id, target_type, severity, title, content, status, handler_id, handle_time, handle_comment, create_time
)
SELECT
    wr.id,
    'system',
    COALESCE(t.id, 0),
    'task',
    'high',
    '[TEST_SEED] 日志错误率超过阈值',
    '最近30分钟 error 日志占比超过 15%，请优先排查导出与下载链路。',
    'processing',
    @admin_id,
    DATE_SUB(NOW(), INTERVAL 50 MINUTE),
    '已分配排查人，等待结果回传。',
    DATE_SUB(NOW(), INTERVAL 1 HOUR)
FROM warning_rules wr
LEFT JOIN tasks t ON t.title = '[TEST_SEED] 日志链路稳定性评估'
WHERE wr.rule_name = '[TEST_SEED] 日志错误率阈值预警'
LIMIT 1;

INSERT INTO admin_notifications (
    user_id, notification_type, title, content, related_type, related_id, status, create_time
)
SELECT
    COALESCE(@admin_id, @admin_ops_id),
    'warning',
    '[TEST_SEED] 新的系统预警待处理',
    '日志错误率预警已触发，请前往系统日志和预警中心处理。',
    'warning',
    w.id,
    'unread',
    DATE_SUB(NOW(), INTERVAL 45 MINUTE)
FROM warnings w
WHERE w.title = '[TEST_SEED] 日志错误率超过阈值'
LIMIT 1;

INSERT INTO community_topics (
    title, content, author_id, category, field, status, is_pinned, view_count, like_count, comment_count, create_time
) VALUES
(
    '[TEST_SEED] 日志分页查询优化经验',
    '我们在日志页优化中，重点处理了筛选项布局、索引命中和慢查询回溯，欢迎交流补充。',
    COALESCE(@expert3_id, @expert1_id),
    '经验分享',
    '系统运维',
    'published',
    0,
    35,
    3,
    1,
    DATE_SUB(NOW(), INTERVAL 5 HOUR)
);

INSERT INTO community_comments (topic_id, author_id, content, status, create_time)
SELECT
    t.id,
    COALESCE(@expert1_id, @expert2_id),
    '[TEST_SEED] 建议补充导出任务异步化与下载追踪ID，定位会更快。',
    'published',
    DATE_SUB(NOW(), INTERVAL 4 HOUR)
FROM community_topics t
WHERE t.title = '[TEST_SEED] 日志分页查询优化经验'
LIMIT 1;

-- --------------------------------------------
-- 6) 快速验证
-- --------------------------------------------
SELECT 'operation_logs' AS table_name, COUNT(*) AS seeded_rows
FROM operation_logs
WHERE description LIKE '[TEST_SEED]%'
UNION ALL
SELECT 'system_logs', COUNT(*) FROM system_logs WHERE message LIKE '[TEST_SEED]%'
UNION ALL
SELECT 'error_logs', COUNT(*) FROM error_logs WHERE error_message LIKE '[TEST_SEED]%'
UNION ALL
SELECT 'tasks', COUNT(*) FROM tasks WHERE title LIKE '[TEST_SEED]%'
UNION ALL
SELECT 'decisions', COUNT(*) FROM decisions WHERE title LIKE '[TEST_SEED]%'
UNION ALL
SELECT 'warnings', COUNT(*) FROM warnings WHERE title LIKE '[TEST_SEED]%'
UNION ALL
SELECT 'admin_notifications', COUNT(*) FROM admin_notifications WHERE title LIKE '[TEST_SEED]%'
UNION ALL
SELECT 'community_topics', COUNT(*) FROM community_topics WHERE title LIKE '[TEST_SEED]%'
UNION ALL
SELECT 'community_comments', COUNT(*) FROM community_comments WHERE content LIKE '[TEST_SEED]%';
