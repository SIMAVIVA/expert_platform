/**
 * 专家社区API调用工具类
 */

/**
 * 获取话题列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} search - 搜索关键词
 * @param {string} researchField - 研究领域筛选
 * @param {string} sortBy - 排序方式：time/hot
 * @param {string} authorName - 发布人筛选
 * @param {string} startDate - 开始日期
 * @param {string} endDate - 结束日期
 */
async function getTopicList(page = 1, perPage = 20, search = '', researchField = '', sortBy = 'time', authorName = '', startDate = '', endDate = '') {
    let url = `/api/community/topics?page=${page}&per_page=${perPage}&sort_by=${sortBy}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    if (researchField) url += `&research_field=${encodeURIComponent(researchField)}`;
    if (authorName) url += `&author_name=${encodeURIComponent(authorName)}`;
    if (startDate) url += `&start_date=${encodeURIComponent(startDate)}`;
    if (endDate) url += `&end_date=${encodeURIComponent(endDate)}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取话题详情
 * @param {number} topicId - 话题ID
 */
async function getTopicDetail(topicId) {
    return await apiRequest(`/api/community/topics/${topicId}`, { method: 'GET' });
}

/**
 * 发布话题
 * @param {string} title - 话题标题
 * @param {string} content - 话题内容
 * @param {string} researchField - 研究领域
 */
async function createTopic(title, content, researchField = '') {
    return await apiRequest('/api/community/topics', {
        method: 'POST',
        body: JSON.stringify({
            title: title,
            content: content,
            research_field: researchField
        })
    });
}

/**
 * 点赞/取消点赞话题
 * @param {number} topicId - 话题ID
 */
async function toggleTopicLike(topicId) {
    return await apiRequest(`/api/community/topics/${topicId}/like`, {
        method: 'POST'
    });
}

/**
 * 收藏/取消收藏话题
 * @param {number} topicId - 话题ID
 */
async function toggleTopicFavorite(topicId) {
    return await apiRequest(`/api/community/topics/${topicId}/favorite`, {
        method: 'POST'
    });
}

/**
 * 发表评论
 * @param {number} topicId - 话题ID
 * @param {string} content - 评论内容
 * @param {number} parentId - 父评论ID（可选，用于回复）
 */
async function createComment(topicId, content, parentId = null) {
    return await apiRequest(`/api/community/topics/${topicId}/comments`, {
        method: 'POST',
        body: JSON.stringify({
            content: content,
            parent_id: parentId
        })
    });
}

/**
 * 点赞/取消点赞评论
 * @param {number} commentId - 评论ID
 */
async function toggleCommentLike(commentId) {
    return await apiRequest(`/api/community/comments/${commentId}/like`, {
        method: 'POST'
    });
}

/**
 * 更新话题
 * @param {number} topicId - 话题ID
 * @param {string} title - 话题标题
 * @param {string} content - 话题内容
 * @param {string} researchField - 研究领域
 */
async function updateTopic(topicId, title, content, researchField = '') {
    return await apiRequest(`/api/community/topics/${topicId}`, {
        method: 'PUT',
        body: JSON.stringify({
            title: title,
            content: content,
            research_field: researchField
        })
    });
}

/**
 * 删除话题
 * @param {number} topicId - 话题ID
 */
async function deleteTopic(topicId) {
    return await apiRequest(`/api/community/topics/${topicId}`, {
        method: 'DELETE'
    });
}

/**
 * 获取我的话题列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 * @param {string} status - 状态筛选（pending/published/rejected）
 */
async function getMyTopics(page = 1, perPage = 20, status = '') {
    let url = `/api/community/my/topics?page=${page}&per_page=${perPage}`;
    if (status) url += `&status=${encodeURIComponent(status)}`;
    return await apiRequest(url, { method: 'GET' });
}

/**
 * 获取我的收藏列表
 * @param {number} page - 页码
 * @param {number} perPage - 每页数量
 */
async function getMyFavorites(page = 1, perPage = 20) {
    return await apiRequest(`/api/community/my/favorites?page=${page}&per_page=${perPage}`, { method: 'GET' });
}