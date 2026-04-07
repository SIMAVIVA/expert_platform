-- 测试任务数据 SQL 脚本
-- 用于生成丰富的测试数据，覆盖各种任务状态和场景

USE expert_platform;

-- ============================================
-- 说明：
-- 1. 本脚本假设已存在以下用户：
--    - admin (id=1, 管理员)
--    - expert1 (id=2, 专家)
--    - expert2 (id=3, 专家)
--    - expert3 (id=4, 专家)
-- 
-- 2. 如果用户ID不同，请先查询：
--    SELECT id, username, role FROM users;
--    然后调整下面的 publisher_id 和 assigned_to 值
-- ============================================

-- 清空现有任务数据（可选，如果需要重新插入）
-- DELETE FROM tasks;

-- ============================================
-- 插入测试任务数据
-- ============================================

-- 1. 待分配任务（pending）- 各种类型和优先级
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, priority, deadline, create_time) VALUES
('系统架构优化方案设计', 
 '需要对现有系统架构进行全面评估，提出优化方案。包括但不限于：性能优化、可扩展性改进、安全性增强等方面。', 
 '技术决策', '信息技术', 'pending', 1, 'high', DATE_ADD(NOW(), INTERVAL 7 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY)),

('数据库性能评估与优化', 
 '当前数据库在高并发场景下出现性能瓶颈，需要专家评估并提出优化建议。重点关注查询性能、索引优化、连接池配置等。', 
 '技术咨询', '信息技术', 'pending', 1, 'urgent', DATE_ADD(NOW(), INTERVAL 3 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY)),

('新项目风险评估报告', 
 '对即将启动的电商平台项目进行全面的风险评估，识别潜在风险点，并提出相应的风险控制措施。', 
 '风险决策', '电子商务', 'pending', 1, 'medium', DATE_ADD(NOW(), INTERVAL 14 DAY), NOW()),

('移动应用安全审计', 
 '对即将上线的移动应用进行安全审计，检查是否存在安全漏洞，确保用户数据安全。', 
 '技术决策', '移动互联网', 'pending', 1, 'high', DATE_ADD(NOW(), INTERVAL 10 DAY), DATE_SUB(NOW(), INTERVAL 3 DAY)),

('云计算迁移方案评估', 
 '评估将现有业务系统迁移到云平台的可行性，包括成本分析、技术方案、迁移策略等。', 
 '技术咨询', '云计算', 'pending', 1, 'medium', DATE_ADD(NOW(), INTERVAL 30 DAY), DATE_SUB(NOW(), INTERVAL 5 DAY));

-- 2. 已分配任务（assigned）- 已分配给专家但未接受
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, deadline, create_time) VALUES
('微服务架构改造方案', 
 '将现有单体应用改造为微服务架构，需要制定详细的改造方案，包括服务拆分策略、服务治理、数据一致性等。', 
 '技术决策', '软件架构', 'assigned', 1, 2, 'high', DATE_ADD(NOW(), INTERVAL 21 DAY), DATE_SUB(NOW(), INTERVAL 4 DAY)),

('API接口设计规范制定', 
 '制定统一的API接口设计规范，包括RESTful设计原则、版本管理、错误处理、安全认证等。', 
 '技术咨询', '软件开发', 'assigned', 1, 3, 'medium', DATE_ADD(NOW(), INTERVAL 14 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY));

-- 3. 进行中任务（in_progress）- 专家已接受并正在处理
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, deadline, accept_time, response_time, create_time) VALUES
('DevOps流程优化方案', 
 '优化现有的CI/CD流程，提高部署效率，减少部署错误。需要评估现有流程，提出改进建议并实施。', 
 '技术决策', 'DevOps', 'in_progress', 1, 2, 'high', DATE_ADD(NOW(), INTERVAL 7 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY), 30, DATE_SUB(NOW(), INTERVAL 3 DAY)),

('容器化部署方案设计', 
 '设计应用的容器化部署方案，包括Docker镜像构建、Kubernetes编排、服务发现、配置管理等。', 
 '技术咨询', '容器化', 'in_progress', 1, 3, 'medium', DATE_ADD(NOW(), INTERVAL 10 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY), 45, DATE_SUB(NOW(), INTERVAL 5 DAY)),

('数据备份与恢复策略', 
 '制定完善的数据备份与恢复策略，确保数据安全。包括备份频率、存储位置、恢复测试等。', 
 '技术决策', '数据管理', 'in_progress', 1, 4, 'urgent', DATE_ADD(NOW(), INTERVAL 5 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY), 20, DATE_SUB(NOW(), INTERVAL 2 DAY));

-- 4. 已完成任务（completed）- 任务已完成
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, deadline, accept_time, completion_time, response_time, create_time) VALUES
('代码审查规范制定', 
 '制定代码审查规范和流程，提高代码质量。包括审查标准、审查流程、工具使用等。', 
 '技术咨询', '软件开发', 'completed', 1, 2, 'medium', DATE_SUB(NOW(), INTERVAL 5 DAY), DATE_SUB(NOW(), INTERVAL 10 DAY), 60, DATE_SUB(NOW(), INTERVAL 15 DAY), DATE_SUB(NOW(), INTERVAL 5 DAY)),

('日志系统设计方案', 
 '设计统一的日志系统，包括日志收集、存储、查询、分析等功能。', 
 '技术决策', '系统运维', 'completed', 1, 3, 'high', DATE_SUB(NOW(), INTERVAL 3 DAY), DATE_SUB(NOW(), INTERVAL 8 DAY), 45, DATE_SUB(NOW(), INTERVAL 12 DAY), DATE_SUB(NOW(), INTERVAL 3 DAY)),

('监控告警系统优化', 
 '优化现有的监控告警系统，提高告警准确性和及时性，减少误报。', 
 '技术咨询', '系统运维', 'completed', 1, 4, 'medium', DATE_SUB(NOW(), INTERVAL 7 DAY), DATE_SUB(NOW(), INTERVAL 12 DAY), 30, DATE_SUB(NOW(), INTERVAL 18 DAY), DATE_SUB(NOW(), INTERVAL 7 DAY)),

('前端性能优化方案', 
 '分析前端性能瓶颈，提出优化方案并实施。包括代码分割、懒加载、缓存策略等。', 
 '技术决策', '前端开发', 'completed', 1, 2, 'high', DATE_SUB(NOW(), INTERVAL 10 DAY), DATE_SUB(NOW(), INTERVAL 15 DAY), 90, DATE_SUB(NOW(), INTERVAL 20 DAY), DATE_SUB(NOW(), INTERVAL 10 DAY));

-- 5. 已取消任务（cancelled）- 任务被取消
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, deadline, create_time) VALUES
('旧系统重构方案', 
 '原计划对旧系统进行重构，因业务调整已取消。', 
 '技术决策', '系统重构', 'cancelled', 1, NULL, 'low', DATE_ADD(NOW(), INTERVAL 30 DAY), DATE_SUB(NOW(), INTERVAL 20 DAY)),

('第三方服务集成评估', 
 '评估集成某第三方服务的可行性，因成本原因已取消。', 
 '技术咨询', '系统集成', 'cancelled', 1, NULL, 'medium', DATE_ADD(NOW(), INTERVAL 14 DAY), DATE_SUB(NOW(), INTERVAL 15 DAY));

-- 6. 已拒绝任务（rejected）- 专家拒绝接受
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, deadline, reject_time, reject_reason, create_time) VALUES
('区块链技术应用研究', 
 '研究区块链技术在业务场景中的应用可能性。', 
 '技术咨询', '区块链', 'rejected', 1, 2, 'low', DATE_ADD(NOW(), INTERVAL 20 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY), '专业领域不匹配，无法胜任', DATE_SUB(NOW(), INTERVAL 3 DAY)),

('AI算法优化咨询', 
 '对现有AI算法进行优化，提高准确率和效率。', 
 '技术咨询', '人工智能', 'rejected', 1, 3, 'medium', DATE_ADD(NOW(), INTERVAL 15 DAY), DATE_SUB(NOW(), INTERVAL 2 DAY), '时间冲突，无法按时完成', DATE_SUB(NOW(), INTERVAL 5 DAY));

-- 7. 已归档任务（archived）- 已完成并归档
INSERT INTO tasks (title, description, task_type, industry, status, publisher_id, assigned_to, priority, deadline, accept_time, completion_time, archive_time, response_time, create_time) VALUES
('用户权限管理系统设计', 
 '设计并实现用户权限管理系统，支持角色管理、权限分配等功能。', 
 '技术决策', '系统设计', 'archived', 1, 2, 'high', DATE_SUB(NOW(), INTERVAL 30 DAY), DATE_SUB(NOW(), INTERVAL 35 DAY), DATE_SUB(NOW(), INTERVAL 25 DAY), DATE_SUB(NOW(), INTERVAL 30 DAY), 120, DATE_SUB(NOW(), INTERVAL 40 DAY)),

('数据迁移方案实施', 
 '将数据从旧系统迁移到新系统，确保数据完整性和一致性。', 
 '技术咨询', '数据迁移', 'archived', 1, 3, 'urgent', DATE_SUB(NOW(), INTERVAL 20 DAY), DATE_SUB(NOW(), INTERVAL 25 DAY), DATE_SUB(NOW(), INTERVAL 15 DAY), DATE_SUB(NOW(), INTERVAL 20 DAY), 180, DATE_SUB(NOW(), INTERVAL 30 DAY)),

('安全漏洞修复方案', 
 '修复系统中发现的安全漏洞，并制定预防措施。', 
 '技术决策', '信息安全', 'archived', 1, 4, 'urgent', DATE_SUB(NOW(), INTERVAL 15 DAY), DATE_SUB(NOW(), INTERVAL 18 DAY), DATE_SUB(NOW(), INTERVAL 10 DAY), DATE_SUB(NOW(), INTERVAL 12 DAY), 60, DATE_SUB(NOW(), INTERVAL 25 DAY));

-- ============================================
-- 查询验证
-- ============================================

-- 查看插入的任务统计
SELECT 
    status AS '任务状态',
    COUNT(*) AS '任务数量',
    AVG(TIMESTAMPDIFF(DAY, create_time, NOW())) AS '平均创建天数'
FROM tasks
GROUP BY status
ORDER BY COUNT(*) DESC;

-- 查看各优先级的任务分布
SELECT 
    priority AS '优先级',
    status AS '状态',
    COUNT(*) AS '数量'
FROM tasks
GROUP BY priority, status
ORDER BY 
    FIELD(priority, 'urgent', 'high', 'medium', 'low'),
    FIELD(status, 'pending', 'assigned', 'in_progress', 'completed', 'cancelled', 'rejected', 'archived');

-- 查看各类型的任务分布
SELECT 
    task_type AS '任务类型',
    COUNT(*) AS '数量'
FROM tasks
GROUP BY task_type
ORDER BY COUNT(*) DESC;

-- 查看专家任务分配情况
SELECT 
    u.username AS '专家用户名',
    COUNT(t.id) AS '任务总数',
    SUM(CASE WHEN t.status = 'in_progress' THEN 1 ELSE 0 END) AS '进行中',
    SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) AS '已完成',
    SUM(CASE WHEN t.status = 'rejected' THEN 1 ELSE 0 END) AS '已拒绝'
FROM users u
LEFT JOIN tasks t ON u.id = t.assigned_to
WHERE u.role = 'expert'
GROUP BY u.id, u.username
ORDER BY COUNT(t.id) DESC;
