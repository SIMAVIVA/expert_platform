/**
 * 专家端API调用工具类
 * 扩展基础API，添加专家专用接口
 */

/**
 * 获取专家信息
 */
async function getExpertInfo() {
    return await apiRequest('/api/expert/info', { method: 'GET' });
}

/**
 * 更新专家信息
 * @param {object} expertData - 专家信息数据
 */
async function updateExpertInfo(expertData) {
    // 判断是创建还是更新
    // 注意：has_info参数不应该发送到服务器，只用于判断方法
    const has_info = expertData.has_info;
    delete expertData.has_info;  // 从请求数据中移除
    
    const method = has_info ? 'PUT' : 'POST';
    console.log('更新专家信息:', { method, data: expertData });
    
    return await apiRequest('/api/expert/info', {
        method: method,
        body: JSON.stringify(expertData)
    });
}

/**
 * 获取专家任务列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} status - 状态筛选
 */
async function getTaskList(page = 1, perPage = 20, status = '') {
    let url = `/api/expert/tasks?page=${page}&per_page=${perPage}`;
    if (status) url += `&status=${status}`;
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
 * 接受任务
 * @param {number} taskId - 任务ID
 */
async function acceptTask(taskId) {
    return await apiRequest(`/api/expert/tasks/${taskId}/accept`, {
        method: 'POST'
    });
}

/**
 * 拒绝任务
 * @param {number} taskId - 任务ID
 * @param {string} rejectReason - 拒绝原因（可选）
 */
async function rejectTask(taskId, rejectReason = '') {
    return await apiRequest(`/api/expert/tasks/${taskId}/reject`, {
        method: 'POST',
        body: JSON.stringify({ reject_reason: rejectReason })
    });
}

/**
 * 提交决策方案
 * @param {number} taskId - 任务ID
 * @param {string} title - 决策标题
 * @param {string} content - 决策内容
 * @param {array} terms - 决策词条列表（可选）
 * @param {array} attachments - 附件列表（可选）[{file_name, file_url, file_size, file_type}]
 * @param {string} decisionFileUrl - 决策文件URL（doc/docx/pdf）
 * @param {string} decisionFileName - 决策文件名
 */
async function submitDecision(taskId, title, content, terms = [], attachments = [], decisionFileUrl = '', decisionFileName = '') {
    return await apiRequest(`/api/expert/tasks/${taskId}/decision`, {
        method: 'POST',
        body: JSON.stringify({
            title: title,
            content: content,
            terms: terms,
            decision_file_url: decisionFileUrl,
            decision_file_name: decisionFileName,
            attachments: attachments
        })
    });
}

/**
 * 邀请协作者
 * @param {number} taskId - 任务ID
 * @param {number} collaboratorId - 协作者ID
 */
async function inviteCollaborator(taskId, collaboratorId) {
    return await apiRequest(`/api/expert/tasks/${taskId}/collaborators`, {
        method: 'POST',
        body: JSON.stringify({ collaborator_id: collaboratorId })
    });
}

/**
 * 获取专家的决策列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} status - 状态筛选
 */
async function getDecisionList(page = 1, perPage = 20, status = '') {
    let url = `/api/expert/decisions?page=${page}&per_page=${perPage}`;
    if (status) url += `&status=${status}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 上传资质材料
 * @param {string} materialName - 材料名称
 * @param {string} materialType - 材料类型
 * @param {string} fileUrl - 文件URL
 * @param {number} fileSize - 文件大小（字节）
 */
async function uploadQualification(materialName, materialType, fileUrl, fileSize) {
    return await apiRequest('/api/expert/qualifications', {
        method: 'POST',
        body: JSON.stringify({
            material_name: materialName,  // 使用与后端表结构匹配的字段名
            material_type: materialType,  // 使用与后端表结构匹配的字段名
            file_url: fileUrl,
            file_size: fileSize
        })
    });
}

/**
 * 获取决策详情（包含反馈）
 * @param {number} decisionId - 决策ID
 */
async function getDecisionDetail(decisionId) {
    return await apiRequest(`/api/expert/decisions/${decisionId}`, { method: 'GET' });
}

/**
 * 回复反馈
 * @param {number} decisionId - 决策ID
 * @param {number} feedbackId - 反馈ID
 * @param {string} replyContent - 回复内容
 */
async function replyFeedback(decisionId, feedbackId, replyContent) {
    return await apiRequest(`/api/expert/decisions/${decisionId}/feedback`, {
        method: 'POST',
        body: JSON.stringify({
            feedback_id: feedbackId,
            reply_content: replyContent
        })
    });
}

/**
 * 决策迭代
 * @param {number} decisionId - 原决策ID
 * @param {string} title - 新决策标题
 * @param {string} content - 新决策内容
 * @param {array} terms - 决策词条列表
 * @param {array} attachments - 附件列表（可选）[{file_name, file_url, file_size, file_type}]
 * @param {string} iterationReason - 迭代原因
 */
async function iterateDecision(decisionId, title, content, terms = [], attachments = [], iterationReason = '') {
    return await apiRequest(`/api/expert/decisions/${decisionId}/iterate`, {
        method: 'POST',
        body: JSON.stringify({
            title: title,
            content: content,
            terms: terms,
            attachments: attachments,
            iteration_reason: iterationReason
        })
    });
}

/**
 * 上传头像
 * @param {File} file - 头像文件
 */
async function uploadAvatar(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    const token = localStorage.getItem('token') || sessionStorage.getItem('token');
    
    return await fetch('/api/upload/avatar', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${token}`
        },
        body: formData
    }).then(response => {
        if (!response.ok) {
            throw new Error(`HTTP错误，状态码：${response.status}`);
        }
        return response.json();
    });
}

/**
 * 上传文件
 * @param {File} file - 文件对象
 * @param {string} category - 文件分类（如：qualification, attachment等）
 * @param {string} type - 文件类型（如：image, document等）
 */
async function uploadFile(file, category = 'general', type = 'all') {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', category);
    formData.append('type', type);
    
    const token = localStorage.getItem('token') || sessionStorage.getItem('token');
    
    return await fetch('/api/upload/file', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${token}`
        },
        body: formData
    }).then(response => {
        if (!response.ok) {
            throw new Error(`HTTP错误，状态码：${response.status}`);
        }
        return response.json();
    });
}

// ============================================
// 数据统计相关API
// ============================================

/**
 * 获取工作参数趋势数据
 * @param {string} dimension - 时间维度：day/week/month
 * @param {string} startDate - 开始日期
 * @param {string} endDate - 结束日期
 */
async function getWorkTrends(dimension = 'day', startDate = '', endDate = '') {
    let url = `/api/expert/statistics/trends?dimension=${dimension}`;
    if (startDate) url += `&start_date=${startDate}`;
    if (endDate) url += `&end_date=${endDate}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取任务处理效率统计
 * @param {string} startDate - 开始日期
 * @param {string} endDate - 结束日期
 */
async function getTaskEfficiency(startDate = '', endDate = '') {
    const params = [];
    if (startDate) params.push(`start_date=${encodeURIComponent(startDate)}`);
    if (endDate) params.push(`end_date=${encodeURIComponent(endDate)}`);
    let url = `/api/expert/statistics/efficiency`;
    if (params.length > 0) url += `?${params.join('&')}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取决策效果对比数据
 * @param {string} startDate - 开始日期
 * @param {string} endDate - 结束日期
 * @param {string} decisionIds - 决策ID列表（逗号分隔）
 */
async function getDecisionComparison(startDate = '', endDate = '', decisionIds = '') {
    const params = [];
    if (startDate) params.push(`start_date=${encodeURIComponent(startDate)}`);
    if (endDate) params.push(`end_date=${encodeURIComponent(endDate)}`);
    if (decisionIds) params.push(`decision_ids=${encodeURIComponent(decisionIds)}`);
    let url = `/api/expert/statistics/decisions`;
    if (params.length > 0) url += `?${params.join('&')}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 导出统计数据
 * @param {string} type - 导出类型：trends/efficiency/decisions
 * @param {object} filters - 筛选条件
 */
async function exportStatistics(type = 'trends', filters = {}) {
    return await apiRequest('/api/expert/statistics/export', {
        method: 'POST',
        body: JSON.stringify({
            type: type,
            filters: filters
        })
    });
}

// ============================================
// 团队组建相关API
// ============================================

/**
 * 获取我的团队列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} role - 角色筛选：leader/member/all
 */
async function getMyTeams(page = 1, perPage = 20, role = '') {
    let url = `/api/expert/teams?page=${page}&per_page=${perPage}`;
    if (role) url += `&role=${role}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取团队详情
 * @param {number} teamId - 团队ID
 */
async function getTeamDetail(teamId) {
    return await apiRequest(`/api/expert/teams/${teamId}`, { method: 'GET' });
}

/**
 * 创建团队
 * @param {object} teamData - 团队数据
 */
async function createTeam(teamData) {
    return await apiRequest('/api/expert/teams', {
        method: 'POST',
        body: JSON.stringify(teamData)
    });
}

/**
 * 更新团队信息
 * @param {number} teamId - 团队ID
 * @param {object} teamData - 团队数据
 */
async function updateTeam(teamId, teamData) {
    return await apiRequest(`/api/expert/teams/${teamId}`, {
        method: 'PUT',
        body: JSON.stringify(teamData)
    });
}

/**
 * 删除团队
 * @param {number} teamId - 团队ID
 */
async function deleteTeam(teamId) {
    return await apiRequest(`/api/expert/teams/${teamId}`, {
        method: 'DELETE'
    });
}

/**
 * 获取团队成员列表
 * @param {number} teamId - 团队ID
 */
async function getTeamMembers(teamId) {
    return await apiRequest(`/api/expert/teams/${teamId}/members`, { method: 'GET' });
}

/**
 * 添加团队成员
 * @param {number} teamId - 团队ID
 * @param {number} userId - 用户ID
 * @param {string} username - 用户名（可选）
 */
async function addTeamMember(teamId, userId = null, username = '') {
    return await apiRequest(`/api/expert/teams/${teamId}/members`, {
        method: 'POST',
        body: JSON.stringify({
            user_id: userId,
            username: username
        })
    });
}

/**
 * 删除团队成员
 * @param {number} teamId - 团队ID
 * @param {number} memberId - 成员ID
 */
async function removeTeamMember(teamId, memberId) {
    return await apiRequest(`/api/expert/teams/${teamId}/members/${memberId}`, {
        method: 'DELETE'
    });
}

/**
 * 上传团队资质材料
 * @param {number} teamId - 团队ID
 * @param {File} file - 文件对象
 */
async function uploadTeamQualification(teamId, file) {
    const formData = new FormData();
    formData.append('file', file);
    
    const token = localStorage.getItem('token') || sessionStorage.getItem('token');
    
    return await fetch(`/api/expert/teams/${teamId}/qualifications`, {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${token}`
        },
        body: formData
    }).then(response => {
        if (!response.ok) {
            throw new Error(`HTTP错误，状态码：${response.status}`);
        }
        return response.json();
    });
}

/**
 * 搜索专家（用于添加团队成员）
 * @param {string} search - 搜索关键词
 */
async function searchExperts(search) {
    return await apiRequest(`/api/expert/teams/search-experts?search=${encodeURIComponent(search)}`, { method: 'GET' });
}

/**
 * 获取其他团队列表（公开团队）
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} search - 搜索关键词
 * @param {string} field - 领域筛选
 */
async function getOtherTeams(page = 1, perPage = 20, search = '', field = '') {
    let url = `/api/expert/teams/public?page=${page}&per_page=${perPage}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    if (field) url += `&field=${encodeURIComponent(field)}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 删除团队资质材料
 * @param {number} teamId - 团队ID
 * @param {number} materialId - 资质材料ID
 */
async function deleteTeamQualification(teamId, materialId) {
    return await apiRequest(`/api/expert/teams/${teamId}/qualifications/${materialId}`, {
        method: 'DELETE'
    });
}

/**
 * 更新团队成员角色
 * @param {number} teamId - 团队ID
 * @param {number} userId - 成员用户ID
 * @param {string} role - 角色：leader/admin/member
 */
async function updateTeamMemberRole(teamId, userId, role) {
    return await apiRequest(`/api/expert/teams/${teamId}/members/${userId}/role`, {
        method: 'PUT',
        body: JSON.stringify({ role: role })
    });
}

// ============================================
// 好友通信相关API
// ============================================

/**
 * 获取好友列表
 * @param {string} search - 搜索关键词
 * @param {string} status - 状态筛选：pending/accepted/blocked
 */
async function getFriends(search = '', status = 'accepted') {
    let url = `/api/expert/friends?status=${status}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取好友申请列表
 */
async function getFriendRequests() {
    return await apiRequest('/api/expert/friends/requests', { method: 'GET' });
}

/**
 * 添加好友（发送好友申请）
 * @param {number} friendId - 好友ID（可选）
 * @param {string} username - 用户名（可选）
 */
async function addFriend(friendId = null, username = '') {
    return await apiRequest('/api/expert/friends', {
        method: 'POST',
        body: JSON.stringify({
            friend_id: friendId,
            username: username
        })
    });
}

/**
 * 同意好友申请
 * @param {number} friendshipId - 好友关系ID
 */
async function acceptFriendRequest(friendshipId) {
    return await apiRequest(`/api/expert/friends/${friendshipId}/accept`, {
        method: 'PUT'
    });
}

/**
 * 拒绝好友申请
 * @param {number} friendshipId - 好友关系ID
 */
async function rejectFriendRequest(friendshipId) {
    return await apiRequest(`/api/expert/friends/${friendshipId}/reject`, {
        method: 'PUT'
    });
}

/**
 * 获取专家公开信息（用于查看其他专家详情）
 * @param {number} expertId - 专家ID
 */
async function getExpertPublicInfo(expertId) {
    return await apiRequest(`/api/expert/experts/${expertId}/public`, { method: 'GET' });
}

/**
 * 删除好友
 * @param {number} friendId - 好友ID
 */
async function deleteFriend(friendId) {
    return await apiRequest(`/api/expert/friends/${friendId}`, {
        method: 'DELETE'
    });
}

/**
 * 获取聊天群组列表
 */
async function getChatGroups() {
    return await apiRequest('/api/expert/chat/groups', { method: 'GET' });
}

/**
 * 创建聊天群组
 * @param {object} groupData - 群组数据
 */
async function createChatGroup(groupData) {
    return await apiRequest('/api/expert/chat/groups', {
        method: 'POST',
        body: JSON.stringify(groupData)
    });
}

/**
 * 获取群组成员列表
 * @param {number} groupId - 群组ID
 */
async function getGroupMembers(groupId) {
    return await apiRequest(`/api/expert/chat/groups/${groupId}/members`, { method: 'GET' });
}

/**
 * 获取聊天消息
 * @param {number} friendId - 好友ID（私聊）
 * @param {number} groupId - 群组ID（群聊）
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 */
async function getChatMessages(friendId = null, groupId = null, page = 1, perPage = 50) {
    let url = `/api/expert/chat/messages?page=${page}&per_page=${perPage}`;
    if (friendId) url += `&friend_id=${friendId}`;
    if (groupId) url += `&group_id=${groupId}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 发送消息
 * @param {object} messageData - 消息数据
 */
async function sendMessage(messageData) {
    return await apiRequest('/api/expert/chat/messages', {
        method: 'POST',
        body: JSON.stringify(messageData)
    });
}

/**
 * 删除消息（撤回）
 * @param {number} messageId - 消息ID
 */
async function deleteMessage(messageId) {
    return await apiRequest(`/api/expert/chat/messages/${messageId}`, {
        method: 'DELETE'
    });
}

/**
 * 获取未读消息数量
 */
async function getUnreadCount() {
    return await apiRequest('/api/expert/chat/unread-count', { method: 'GET' });
}

// ============================================
// 消息提醒相关API
// ============================================

/**
 * 获取消息提醒列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} type - 消息类型筛选
 * @param {string} status - 消息状态筛选：unread/read/all
 * @param {string} startDate - 开始日期
 * @param {string} endDate - 结束日期
 * @param {string} search - 搜索关键词
 */
async function getMessages(page = 1, perPage = 20, type = '', status = '', startDate = '', endDate = '', search = '') {
    let url = `/api/expert/messages?page=${page}&per_page=${perPage}`;
    if (type) url += `&type=${encodeURIComponent(type)}`;
    if (status) url += `&status=${status}`;
    if (startDate) url += `&start_date=${encodeURIComponent(startDate)}`;
    if (endDate) url += `&end_date=${encodeURIComponent(endDate)}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取消息详情
 * @param {number} messageId - 消息ID
 */
async function getMessageDetail(messageId) {
    return await apiRequest(`/api/expert/messages/${messageId}`, { method: 'GET' });
}

/**
 * 标记消息为已读
 * @param {number|array} messageIds - 消息ID或消息ID数组
 */
async function markMessagesAsRead(messageIds) {
    const ids = Array.isArray(messageIds) ? messageIds : [messageIds];
    return await apiRequest('/api/expert/messages/mark-read', {
        method: 'PUT',
        body: JSON.stringify({ message_ids: ids })
    });
}

/**
 * 标记所有消息为已读
 */
async function markAllMessagesAsRead() {
    return await apiRequest('/api/expert/messages/mark-all-read', {
        method: 'PUT'
    });
}

/**
 * 删除消息
 * @param {number|array} messageIds - 消息ID或消息ID数组
 */
async function deleteMessages(messageIds) {
    const ids = Array.isArray(messageIds) ? messageIds : [messageIds];
    return await apiRequest('/api/expert/messages', {
        method: 'DELETE',
        body: JSON.stringify({ message_ids: ids })
    });
}

/**
 * 获取未读消息统计
 */
async function getMessageStats() {
    return await apiRequest('/api/expert/messages/stats', { method: 'GET' });
}
