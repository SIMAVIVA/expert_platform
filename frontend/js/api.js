/**
 * API调用工具类
 * 封装所有与后端API的交互
 */

// API 基础地址：优先用 window.API_BASE_URL，否则用当前页面的 origin（刷新/不同 host 时也能正确请求）
const API_BASE_URL = (typeof window !== 'undefined' && (window.API_BASE_URL || window.location.origin)) || 'http://localhost:5000';

/**
 * 获取当前存储的token
 */
function getToken() {
    return localStorage.getItem('token') || sessionStorage.getItem('token');
}

/**
 * 获取当前用户角色
 */
function getUserRole() {
    return localStorage.getItem('userRole') || sessionStorage.getItem('userRole');
}

/**
 * 获取当前用户信息
 */
function getLoginUser() {
    const userStr = localStorage.getItem('loginUser') || sessionStorage.getItem('loginUser');
    if (!userStr) return null;
    try {
        return JSON.parse(userStr);
    } catch {
        return null;
    }
}

/**
 * 通用API请求函数
 * @param {string} url - API地址
 * @param {object} options - 请求选项
 */
async function apiRequest(url, options = {}) {
    const token = getToken();
    
    // 合并headers，确保Authorization不会被覆盖
    const defaultHeaders = {
        'Content-Type': 'application/json',
        ...(token && { 'Authorization': `Bearer ${token}` })
    };
    
    // 合并用户传入的headers，但确保Authorization优先
    const mergedHeaders = {
        ...defaultHeaders,
        ...(options.headers || {})
    };
    
    // 如果token存在，确保Authorization header始终存在
    if (token) {
        mergedHeaders['Authorization'] = `Bearer ${token}`;
    }
    
    // 创建options副本，移除headers避免覆盖
    const { headers: userHeaders, ...restOptions } = options;
    
    const defaultOptions = {
        headers: mergedHeaders,
        // 移除 credentials: 'include'，因为使用 token 认证，不需要 cookies
        // 当使用 credentials 时，浏览器不允许 Access-Control-Allow-Origin: *
        mode: 'cors',  // 明确指定CORS模式
        ...restOptions
    };

    try {
        const response = await fetch(`${API_BASE_URL}${url}`, defaultOptions);
        
        // 处理HTTP错误
        if (!response.ok) {
            // 处理401未授权错误 - 自动跳转到登录页
            if (response.status === 401) {
                // 清除本地存储的token
                localStorage.removeItem('token');
                localStorage.removeItem('userRole');
                localStorage.removeItem('loginUser');
                sessionStorage.removeItem('token');
                sessionStorage.removeItem('userRole');
                sessionStorage.removeItem('loginUser');
                
                // 跳转到登录页
                window.location.href = getLoginPagePath();
                return { code: 401, msg: '未授权，请重新登录' };
            }
            
            // 尝试解析错误响应
            let errorData;
            try {
                errorData = await response.json();
            } catch {
                errorData = { msg: `HTTP错误，状态码：${response.status}` };
            }
            throw new Error(errorData.msg || `HTTP错误，状态码：${response.status}`);
        }

        const result = await response.json();
        
        // 检查业务错误
        if (result.code !== 200) {
            // 处理业务层面的401错误（如token过期）
            if (result.code === 401) {
                // 清除本地存储的token
                localStorage.removeItem('token');
                localStorage.removeItem('userRole');
                localStorage.removeItem('loginUser');
                sessionStorage.removeItem('token');
                sessionStorage.removeItem('userRole');
                sessionStorage.removeItem('loginUser');
                
                // 跳转到登录页
                window.location.href = getLoginPagePath();
                return result;
            }
            throw new Error(result.msg || '请求失败');
        }
        
        return result;
    } catch (error) {
        console.error('API请求失败：', error);
        // 如果是网络错误，提供更友好的提示
        if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
            throw new Error('网络连接失败，请检查后端服务是否启动（http://localhost:5000）');
        }
        throw error;
    }
}

/**
 * 登录API
 * @param {string} username - 用户名
 * @param {string} password - 密码
 */
async function login(username, password) {
    return await apiRequest('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password })
    });
}

/**
 * 获取任务列表
 */
async function getTaskList() {
    return await apiRequest('/api/tasks/list', {
        method: 'GET'
    });
}

/**
 * 发布任务
 * @param {object} taskData - 任务数据 {title, task_type, description}
 */
async function publishTask(taskData) {
    return await apiRequest('/api/tasks/publish', {
        method: 'POST',
        body: JSON.stringify(taskData)
    });
}

/**
 * 获取登录页面的路径
 * 始终使用绝对路径 /login，确保从任意子路径（/expert/xxx、/admin/xxx）刷新都能正确跳转
 */
function getLoginPagePath() {
    return '/login';
}

/**
 * 退出登录
 */
function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('userRole');
    localStorage.removeItem('loginUser');
    sessionStorage.removeItem('token');
    sessionStorage.removeItem('userRole');
    sessionStorage.removeItem('loginUser');
    window.location.href = getLoginPagePath();
}

/**
 * 检查登录状态，未登录则跳转到登录页
 */
function checkAuth() {
    const token = getToken();
    if (!token) {
        window.location.href = getLoginPagePath();
        return false;
    }
    return true;
}

// 导出API函数
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        login,
        getTaskList,
        publishTask,
        logout,
        checkAuth,
        getToken,
        getUserRole,
        getLoginUser
    };
}

