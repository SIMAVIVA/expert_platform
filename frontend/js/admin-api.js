/**
 * 管理员端API调用工具类
 * 扩展基础API，添加管理员专用接口
 */

// ============================================
// 专家管理相关API
// ============================================

/**
 * 获取专家列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} search - 搜索关键词
 * @param {string} status - 状态筛选
 * @param {string} level - 等级筛选
 * @param {string} qualificationStatus - 资质状态筛选
 */
async function getExpertList(page = 1, perPage = 20, search = '', status = '', level = '', qualificationStatus = '') {
    let url = `/api/admin/experts?page=${page}&per_page=${perPage}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    if (status) url += `&status=${status}`;
    if (level) url += `&level=${level}`;
    if (qualificationStatus) url += `&qualification_status=${qualificationStatus}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取专家详情
 * @param {number} expertId - 专家ID
 */
async function getExpertDetail(expertId) {
    return await apiRequest(`/api/admin/experts/${expertId}`, { method: 'GET' });
}

/**
 * 审核专家资质
 * @param {number} expertId - 专家ID
 * @param {number} qualificationId - 资质ID
 * @param {string} status - 审核状态：approved/rejected
 * @param {string} reviewComment - 审核意见
 */
async function reviewQualification(expertId, qualificationId, status, reviewComment = '') {
    return await apiRequest(`/api/admin/experts/${expertId}/qualification`, {
        method: 'POST',
        body: JSON.stringify({
            qualification_id: qualificationId,
            status: status,
            review_comment: reviewComment
        })
    });
}

/**
 * 更新专家等级
 * @param {number} expertId - 专家ID
 * @param {number} level - 等级（1-5）
 */
async function updateExpertLevel(expertId, level) {
    return await apiRequest(`/api/admin/experts/${expertId}/level`, {
        method: 'PUT',
        body: JSON.stringify({ level })
    });
}

/**
 * 更新专家状态
 * @param {number} expertId - 专家ID
 * @param {string} status - 状态：enabled/disabled/resigned/deleted
 */
async function updateExpertStatus(expertId, status) {
    return await apiRequest(`/api/admin/experts/${expertId}/status`, {
        method: 'PUT',
        body: JSON.stringify({ status })
    });
}

/**
 * 删除专家（软删除）
 * @param {number} expertId - 专家ID
 */
async function deleteExpert(expertId) {
    return await apiRequest(`/api/admin/experts/${expertId}`, {
        method: 'DELETE'
    });
}

// ============================================
// 团队管理相关API
// ============================================

/**
 * 获取团队列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} search - 搜索关键词
 * @param {string} status - 状态筛选
 * @param {string} level - 等级筛选
 * @param {string} qualificationStatus - 资质状态筛选
 */
async function getTeamList(page = 1, perPage = 20, search = '', status = '', level = '', qualificationStatus = '') {
    let url = `/api/admin/teams?page=${page}&per_page=${perPage}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    if (status) url += `&status=${status}`;
    if (level) url += `&level=${level}`;
    if (qualificationStatus) url += `&qualification_status=${qualificationStatus}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取团队详情
 * @param {number} teamId - 团队ID
 */
async function getTeamDetail(teamId) {
    return await apiRequest(`/api/admin/teams/${teamId}`, { method: 'GET' });
}

/**
 * 审核团队资质
 * @param {number} teamId - 团队ID
 * @param {string} status - 审核状态：approved/rejected
 * @param {string} reviewComment - 审核意见
 */
async function reviewTeamQualification(teamId, status, reviewComment = '') {
    return await apiRequest(`/api/admin/teams/${teamId}/qualification`, {
        method: 'POST',
        body: JSON.stringify({
            status: status,
            review_comment: reviewComment
        })
    });
}

/**
 * 更新团队等级
 * @param {number} teamId - 团队ID
 * @param {number} level - 等级（1-5）
 */
async function updateTeamLevel(teamId, level) {
    return await apiRequest(`/api/admin/teams/${teamId}/level`, {
        method: 'PUT',
        body: JSON.stringify({ level })
    });
}

/**
 * 更新团队状态
 * @param {number} teamId - 团队ID
 * @param {string} status - 状态：enabled/disabled/deleted
 */
async function updateTeamStatus(teamId, status) {
    return await apiRequest(`/api/admin/teams/${teamId}/status`, {
        method: 'PUT',
        body: JSON.stringify({ status })
    });
}

/**
 * 更新团队负责人
 * @param {number} teamId - 团队ID
 * @param {number} leaderId - 负责人ID
 */
async function updateTeamLeader(teamId, leaderId) {
    return await apiRequest(`/api/admin/teams/${teamId}/leader`, {
        method: 'PUT',
        body: JSON.stringify({ leader_id: leaderId })
    });
}

/**
 * 删除团队（软删除）
 * @param {number} teamId - 团队ID
 */
async function deleteTeam(teamId) {
    return await apiRequest(`/api/admin/teams/${teamId}`, {
        method: 'DELETE'
    });
}

// ============================================
// 数据统计相关API
// ============================================

/**
 * 获取统计数据
 * @param {string} startDate - 开始日期（可选）
 * @param {string} endDate - 结束日期（可选）
 */
async function getStatistics(startDate = '', endDate = '') {
    let url = '/api/admin/statistics';
    const params = [];
    if (startDate) params.push(`start_date=${encodeURIComponent(startDate)}`);
    if (endDate) params.push(`end_date=${encodeURIComponent(endDate)}`);
    if (params.length > 0) url += '?' + params.join('&');
    return await apiRequest(url, { method: 'GET' });
}

// ============================================
// 系统通知相关API
// ============================================

/**
 * 获取管理员通知列表
 */
async function getAdminNotifications(page = 1, perPage = 20, type = '', status = '', startDate = '', endDate = '', search = '') {
    let url = `/api/admin/notifications?page=${page}&per_page=${perPage}`;
    if (type) url += `&type=${encodeURIComponent(type)}`;
    if (status) url += `&status=${encodeURIComponent(status)}`;
    if (startDate) url += `&start_date=${encodeURIComponent(startDate)}`;
    if (endDate) url += `&end_date=${encodeURIComponent(endDate)}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取管理员通知统计
 */
async function getAdminNotificationStats() {
    return await apiRequest('/api/admin/notifications/stats', { method: 'GET' });
}

/**
 * 批量标记管理员通知为已读
 */
async function markAdminNotificationsRead(notificationIds) {
    const ids = Array.isArray(notificationIds) ? notificationIds : [notificationIds];
    return await apiRequest('/api/admin/notifications/mark-read', {
        method: 'PUT',
        body: JSON.stringify({ notification_ids: ids })
    });
}

/**
 * 标记全部管理员通知为已读
 */
async function markAllAdminNotificationsRead() {
    return await apiRequest('/api/admin/notifications/mark-all-read', {
        method: 'PUT'
    });
}

/**
 * 批量删除管理员通知（软删除）
 */
async function deleteAdminNotifications(notificationIds) {
    const ids = Array.isArray(notificationIds) ? notificationIds : [notificationIds];
    return await apiRequest('/api/admin/notifications', {
        method: 'DELETE',
        body: JSON.stringify({ notification_ids: ids })
    });
}

/**
 * 管理员单文件下载（通过隐藏iframe触发浏览器下载）
 */
function adminDownloadFile(resourceType, resourceId) {
    const token = localStorage.getItem('token') || sessionStorage.getItem('token') || '';
    const base = (typeof window !== 'undefined' && (window.API_BASE_URL || window.location.origin)) || '';
    const url = `${base}/api/admin/files/download?resource_type=${encodeURIComponent(resourceType)}&resource_id=${encodeURIComponent(resourceId)}`;

    fetch(url, {
        method: 'GET',
        headers: token ? { 'Authorization': `Bearer ${token}` } : {}
    }).then(async response => {
        if (!response.ok) {
            let msg = `下载失败（${response.status}）`;
            try {
                const err = await response.json();
                msg = err.msg || msg;
            } catch {}
            throw new Error(msg);
        }
        const blob = await response.blob();
        const disposition = response.headers.get('content-disposition') || '';
        let filename = 'download.bin';
        const m = disposition.match(/filename\*=UTF-8''([^;]+)|filename="?([^"]+)"?/i);
        if (m) filename = decodeURIComponent(m[1] || m[2] || filename);
        const link = document.createElement('a');
        link.href = URL.createObjectURL(blob);
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }).catch(err => {
        if (typeof showToast === 'function') {
            showToast(err.message || '下载失败', 'danger');
        } else {
            alert(err.message || '下载失败');
        }
    });
}

/**
 * 管理员批量文件打包下载
 * items: [{resource_type, resource_id}]
 */
async function adminBatchDownloadFiles(items) {
    const token = localStorage.getItem('token') || sessionStorage.getItem('token') || '';
    const base = (typeof window !== 'undefined' && (window.API_BASE_URL || window.location.origin)) || '';
    const url = `${base}/api/admin/files/batch-download`;
    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        },
        body: JSON.stringify({ items: items || [] })
    });
    if (!response.ok) {
        let msg = `批量下载失败（${response.status}）`;
        try {
            const err = await response.json();
            msg = err.msg || msg;
        } catch {}
        throw new Error(msg);
    }
    const blob = await response.blob();
    const disposition = response.headers.get('content-disposition') || '';
    let filename = 'batch-download.zip';
    const m = disposition.match(/filename\*=UTF-8''([^;]+)|filename="?([^"]+)"?/i);
    if (m) filename = decodeURIComponent(m[1] || m[2] || filename);
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

// ============================================
// 任务管理相关API
// ============================================

/**
 * 发布任务
 * @param {object} taskData - 任务数据
 * @param {string} taskData.title - 任务标题
 * @param {string} taskData.description - 任务描述
 * @param {string} taskData.task_type - 任务类型
 * @param {string} taskData.industry - 行业分类
 * @param {string} taskData.priority - 优先级：low/medium/high/urgent
 * @param {string} taskData.deadline - 截止时间
 * @param {number} taskData.template_id - 模板ID
 * @param {string} taskData.assign_mode - 分发方式：auto/manual
 * @param {number} taskData.assigned_to - 分配的专家ID（手动分发）
 * @param {number} taskData.team_id - 分配的团队ID（手动分发）
 * @param {string} taskData.research_field - 研究领域（自动分发）
 * @param {number} taskData.max_load - 最大负荷（自动分发）
 * @param {array} taskData.attachments - 附件列表
 */
async function publishTask(taskData) {
    return await apiRequest('/api/tasks/publish', {
        method: 'POST',
        body: JSON.stringify(taskData)
    });
}

/**
 * 获取任务列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} status - 状态筛选
 * @param {string} taskType - 任务类型筛选
 * @param {string} industry - 行业筛选
 * @param {string} search - 搜索关键词
 */
async function getTaskList(page = 1, perPage = 20, status = '', taskType = '', industry = '', search = '') {
    let url = `/api/tasks/list?page=${page}&per_page=${perPage}`;
    if (status) url += `&status=${status}`;
    if (taskType) url += `&task_type=${taskType}`;
    if (industry) url += `&industry=${industry}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取任务详情
 * @param {number} taskId - 任务ID
 */
async function getTaskDetail(taskId) {
    return await apiRequest(`/api/tasks/${taskId}`, { method: 'GET' });
}

/**
 * 更新任务信息
 * @param {number} taskId - 任务ID
 * @param {object} taskData - 更新的任务数据
 */
async function updateTask(taskId, taskData) {
    return await apiRequest(`/api/tasks/${taskId}`, {
        method: 'PUT',
        body: JSON.stringify(taskData)
    });
}

/**
 * 归档任务
 * @param {number} taskId - 任务ID
 */
async function archiveTask(taskId) {
    return await apiRequest(`/api/tasks/${taskId}/archive`, {
        method: 'POST'
    });
}

/**
 * 删除任务
 * @param {number} taskId - 任务ID
 */
async function deleteTask(taskId) {
    return await apiRequest(`/api/tasks/${taskId}`, {
        method: 'DELETE'
    });
}

// ============================================
// 模板管理相关API
// ============================================

/**
 * 获取模板列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} search - 搜索关键词
 */
async function getTemplateList(page = 1, perPage = 20, search = '') {
    let url = `/api/admin/templates?page=${page}&per_page=${perPage}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取模板详情
 * @param {number} templateId - 模板ID
 */
async function getTemplateDetail(templateId) {
    return await apiRequest(`/api/admin/templates/${templateId}`, { method: 'GET' });
}

/**
 * 创建模板
 * @param {object} templateData - 模板数据
 */
async function createTemplate(templateData) {
    return await apiRequest('/api/admin/templates', {
        method: 'POST',
        body: JSON.stringify(templateData)
    });
}

/**
 * 更新模板
 * @param {number} templateId - 模板ID
 * @param {object} templateData - 模板数据
 */
async function updateTemplate(templateId, templateData) {
    return await apiRequest(`/api/admin/templates/${templateId}`, {
        method: 'PUT',
        body: JSON.stringify(templateData)
    });
}

/**
 * 删除模板
 * @param {number} templateId - 模板ID
 */
async function deleteTemplate(templateId) {
    return await apiRequest(`/api/admin/templates/${templateId}`, {
        method: 'DELETE'
    });
}

// ============================================
// 决策管理相关API
// ============================================

/**
 * 获取决策列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} search - 搜索关键词
 * @param {string} status - 状态筛选
 * @param {number} taskId - 任务ID筛选
 */
async function getDecisionList(page = 1, perPage = 20, search = '', status = '', taskId = '') {
    let url = `/api/admin/decisions?page=${page}&per_page=${perPage}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    if (status) url += `&status=${status}`;
    if (taskId) url += `&task_id=${taskId}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取决策详情
 * @param {number} decisionId - 决策ID
 */
async function getDecisionDetail(decisionId) {
    return await apiRequest(`/api/admin/decisions/${decisionId}`, { method: 'GET' });
}

/**
 * 审核决策
 * @param {number} decisionId - 决策ID
 * @param {string} status - 审核状态：approved/rejected
 * @param {string} reviewComment - 审核意见
 */
async function reviewDecision(decisionId, status, reviewComment = '') {
    return await apiRequest(`/api/admin/decisions/${decisionId}/review`, {
        method: 'POST',
        body: JSON.stringify({
            status: status,
            review_comment: reviewComment
        })
    });
}

/**
 * 发布决策
 * @param {number} decisionId - 决策ID
 */
async function publishDecision(decisionId) {
    return await apiRequest(`/api/admin/decisions/${decisionId}/publish`, {
        method: 'POST'
    });
}

/**
 * 添加决策关联专家
 * @param {number} decisionId - 决策ID
 * @param {number} expertId - 专家ID
 * @param {string} role - 角色：creator/collaborator/reviewer
 */
async function addDecisionExpert(decisionId, expertId, role = 'collaborator') {
    return await apiRequest(`/api/admin/decisions/${decisionId}/experts`, {
        method: 'POST',
        body: JSON.stringify({
            expert_id: expertId,
            role: role
        })
    });
}

/**
 * 移除决策关联专家
 * @param {number} decisionId - 决策ID
 * @param {number} expertId - 专家ID
 */
async function removeDecisionExpert(decisionId, expertId) {
    return await apiRequest(`/api/admin/decisions/${decisionId}/experts/${expertId}`, {
        method: 'DELETE'
    });
}

/**
 * 添加决策词条
 * @param {number} decisionId - 决策ID
 * @param {string} termKey - 词条键
 * @param {string} termValue - 词条值
 * @param {string} termType - 词条类型（可选）
 */
async function addDecisionTerm(decisionId, termKey, termValue, termType = '') {
    return await apiRequest(`/api/admin/decisions/${decisionId}/terms`, {
        method: 'POST',
        body: JSON.stringify({
            term_key: termKey,
            term_value: termValue,
            term_type: termType
        })
    });
}

/**
 * 获取决策版本历史
 */
async function getDecisionVersions(decisionId) {
    return await apiRequest(`/api/admin/decisions/${decisionId}/versions`, { method: 'GET' });
}

/**
 * 获取决策版本对比
 */
async function getDecisionDiff(decisionId, fromId = '', toId = '') {
    const params = [];
    if (fromId) params.push(`from=${encodeURIComponent(fromId)}`);
    if (toId) params.push(`to=${encodeURIComponent(toId)}`);
    let url = `/api/admin/decisions/${decisionId}/diff`;
    if (params.length) url += `?${params.join('&')}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 删除决策词条
 * @param {number} decisionId - 决策ID
 * @param {number} termId - 词条ID
 */
async function deleteDecisionTerm(decisionId, termId) {
    return await apiRequest(`/api/admin/decisions/${decisionId}/terms/${termId}`, {
        method: 'DELETE'
    });
}

// ============================================
// 决策反馈管理相关API
// ============================================

/**
 * 获取反馈列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} search - 搜索关键词
 * @param {number} decisionId - 决策ID筛选
 * @param {string} feedbackType - 反馈类型筛选：effect/problem/suggestion
 */
async function getFeedbackList(page = 1, perPage = 20, search = '', decisionId = '', feedbackType = '') {
    let url = `/api/admin/feedback?page=${page}&per_page=${perPage}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    if (decisionId) url += `&decision_id=${decisionId}`;
    if (feedbackType) url += `&feedback_type=${feedbackType}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取反馈详情
 * @param {number} feedbackId - 反馈ID
 */
async function getFeedbackDetail(feedbackId) {
    return await apiRequest(`/api/admin/feedback/${feedbackId}`, { method: 'GET' });
}

/**
 * 更新决策效果指数
 * @param {number} decisionId - 决策ID
 * @param {number} effectIndex - 效果指数（0-100）
 */
async function updateDecisionEffectIndex(decisionId, effectIndex) {
    return await apiRequest(`/api/admin/decisions/${decisionId}/effect-index`, {
        method: 'PUT',
        body: JSON.stringify({ effect_index: effectIndex })
    });
}

/**
 * 添加决策反馈（任务完成后管理员给出决策执行反馈）
 * @param {number} decisionId - 决策ID
 * @param {string} feedbackType - 反馈类型：effect/problem/suggestion
 * @param {string} content - 反馈内容
 * @param {number} effectRating - 效果评分 1-5（可选）
 */
async function createDecisionFeedback(decisionId, feedbackType, content, effectRating) {
    return await apiRequest(`/api/admin/decisions/${decisionId}/feedback`, {
        method: 'POST',
        body: JSON.stringify({
            feedback_type: feedbackType,
            content: content,
            effect_rating: effectRating
        })
    });
}

/**
 * 回复反馈
 * @param {number} feedbackId - 反馈ID
 * @param {string} replyContent - 回复内容
 */
async function replyFeedback(feedbackId, replyContent) {
    return await apiRequest(`/api/admin/feedback/${feedbackId}/reply`, {
        method: 'POST',
        body: JSON.stringify({ reply_content: replyContent })
    });
}

// ============================================
// 日志管理相关API
// ============================================

/**
 * 获取操作日志列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} operationType - 操作类型筛选
 * @param {string} module - 模块筛选
 * @param {string} userId - 用户ID筛选
 * @param {string} startDate - 开始日期
 * @param {string} endDate - 结束日期
 */
async function getOperationLogs(page = 1, perPage = 20, operationType = '', module = '', userId = '', startDate = '', endDate = '') {
    let url = `/api/admin/logs/operation?page=${page}&per_page=${perPage}`;
    if (operationType) url += `&operation_type=${encodeURIComponent(operationType)}`;
    if (module) url += `&module=${encodeURIComponent(module)}`;
    if (userId) url += `&user_id=${userId}`;
    if (startDate) url += `&start_date=${startDate}`;
    if (endDate) url += `&end_date=${endDate}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取系统日志列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} logLevel - 日志级别筛选（info/warning/error）
 * @param {string} logType - 日志类型筛选
 * @param {string} startDate - 开始日期
 * @param {string} endDate - 结束日期
 */
async function getSystemLogs(page = 1, perPage = 20, logLevel = '', logType = '', startDate = '', endDate = '') {
    let url = `/api/admin/logs/system?page=${page}&per_page=${perPage}`;
    if (logLevel) url += `&log_level=${logLevel}`;
    if (logType) url += `&log_type=${encodeURIComponent(logType)}`;
    if (startDate) url += `&start_date=${startDate}`;
    if (endDate) url += `&end_date=${endDate}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取异常日志列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} errorType - 错误类型筛选
 * @param {string} userId - 用户ID筛选
 * @param {string} startDate - 开始日期
 * @param {string} endDate - 结束日期
 */
async function getErrorLogs(page = 1, perPage = 20, errorType = '', userId = '', startDate = '', endDate = '') {
    let url = `/api/admin/logs/error?page=${page}&per_page=${perPage}`;
    if (errorType) url += `&error_type=${encodeURIComponent(errorType)}`;
    if (userId) url += `&user_id=${userId}`;
    if (startDate) url += `&start_date=${startDate}`;
    if (endDate) url += `&end_date=${endDate}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 导出日志
 * @param {string} logType - 日志类型：operation/system/error
 * @param {string} format - 导出格式：csv/excel
 * @param {object} filters - 筛选条件
 */
async function exportLogs(logType = 'operation', format = 'csv', filters = {}) {
    return await apiRequest(`/api/admin/logs/export`, {
        method: 'POST',
        body: JSON.stringify({
            log_type: logType,
            format: format,
            filters: filters
        })
    });
}

// ============================================
// 异常预警相关API
// ============================================

/**
 * 获取预警列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} warningType - 预警类型筛选（decision/task/system）
 * @param {string} severity - 严重程度筛选（low/medium/high/critical）
 * @param {string} status - 处理状态筛选（pending/processing/resolved/ignored）
 * @param {string} startDate - 开始日期
 * @param {string} endDate - 结束日期
 */
async function getWarnings(page = 1, perPage = 20, warningType = '', severity = '', status = '', startDate = '', endDate = '') {
    let url = `/api/admin/warnings?page=${page}&per_page=${perPage}`;
    if (warningType) url += `&warning_type=${warningType}`;
    if (severity) url += `&severity=${severity}`;
    if (status) url += `&status=${status}`;
    if (startDate) url += `&start_date=${startDate}`;
    if (endDate) url += `&end_date=${endDate}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取预警详情
 * @param {number} warningId - 预警ID
 */
async function getWarningDetail(warningId) {
    return await apiRequest(`/api/admin/warnings/${warningId}`, { method: 'GET' });
}

/**
 * 处理预警
 * @param {number} warningId - 预警ID
 * @param {string} status - 处理状态：resolved/ignored
 * @param {string} handleComment - 处理意见
 */
async function processWarning(warningId, status = 'resolved', handleComment = '') {
    return await apiRequest(`/api/admin/warnings/${warningId}/process`, {
        method: 'POST',
        body: JSON.stringify({
            status: status,
            handle_comment: handleComment
        })
    });
}

/**
 * 获取预警规则列表
 * @param {string} ruleType - 规则类型筛选（decision/task/custom）
 * @param {boolean} isEnabled - 是否启用筛选
 */
async function getWarningRules(ruleType = '', isEnabled = '') {
    let url = `/api/admin/warnings/rules`;
    const params = [];
    if (ruleType) params.push(`rule_type=${ruleType}`);
    if (isEnabled !== '') params.push(`is_enabled=${isEnabled ? 1 : 0}`);
    if (params.length > 0) url += '?' + params.join('&');
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 创建预警规则
 * @param {object} ruleData - 规则数据
 */
async function createWarningRule(ruleData) {
    return await apiRequest(`/api/admin/warnings/rules`, {
        method: 'POST',
        body: JSON.stringify(ruleData)
    });
}

/**
 * 更新预警规则
 * @param {number} ruleId - 规则ID
 * @param {object} ruleData - 规则数据
 */
async function updateWarningRule(ruleId, ruleData) {
    return await apiRequest(`/api/admin/warnings/rules/${ruleId}`, {
        method: 'PUT',
        body: JSON.stringify(ruleData)
    });
}

/**
 * 删除预警规则
 * @param {number} ruleId - 规则ID
 */
async function deleteWarningRule(ruleId) {
    return await apiRequest(`/api/admin/warnings/rules/${ruleId}`, {
        method: 'DELETE'
    });
}
