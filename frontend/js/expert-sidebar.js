/**
 * 专家端侧边栏统一配置
 * 用于所有专家端页面的侧边栏初始化
 */

/**
 * 初始化专家端侧边栏
 * 应在页面 DOMContentLoaded 时调用
 */
function initExpertSidebar() {
  // 确保 sidebar.js 已加载
  if (typeof generateExpertSidebar === 'undefined') {
    console.error('sidebar.js 未加载，请确保已引入 sidebar.js');
    return;
  }
  
  // 获取当前页面路径
  const currentPage = window.location.pathname;
  
  // 获取用户信息
  const user = getLoginUser();
  const userInfo = {
    name: user?.real_name || user?.name || user?.username || '专家用户',
    avatar: user?.avatar_url || 'https://adminlte.io/themes/v3/dist/img/user2-160x160.jpg'
  };
  
  // 生成侧边栏HTML
  const sidebarHTML = generateExpertSidebar(currentPage, userInfo);
  
  // 替换现有的侧边栏
  const existingSidebar = document.querySelector('.main-sidebar');
  if (existingSidebar && sidebarHTML) {
    existingSidebar.outerHTML = sidebarHTML;
    
    // 重新初始化AdminLTE的侧边栏功能
    if (typeof $ !== 'undefined') {
      // 初始化侧边栏搜索
      if ($.fn.sidebarSearch) {
        $('[data-widget="sidebar-search"]').sidebarSearch('toggle');
      }
      
      // 初始化树形菜单
      if ($.fn.tree) {
        $('[data-widget="treeview"]').Treeview('init');
      }
    }
    
    // 更新用户信息显示
    updateSidebarUserInfo(userInfo);
  }

  // 登录态通常只缓存 username；异步补齐 real_name 并刷新顶栏/侧栏展示
  hydrateExpertDisplayName();
}

/**
 * 更新侧边栏用户信息
 */
function updateSidebarUserInfo(userInfo) {
  const userNameEl = document.getElementById('sidebar-user-name');
  const userAvatarEl = document.getElementById('sidebar-user-avatar');
  
  if (userNameEl) {
    userNameEl.textContent = userInfo.name || '专家用户';
  }
  
  if (userAvatarEl) {
    userAvatarEl.src = userInfo.avatar || 'https://adminlte.io/themes/v3/dist/img/user2-160x160.jpg';
  }
}

function ensureMessageBadgeElement() {
  let badge = document.getElementById('message-count');
  if (badge) return badge;

  const messageMenuText = document.querySelector('a[href="/expert/message.html"] p');
  if (!messageMenuText) return null;

  badge = document.createElement('span');
  badge.id = 'message-count';
  badge.className = 'badge badge-danger right';
  badge.style.display = 'none';
  messageMenuText.appendChild(badge);
  return badge;
}

function renderSidebarMessageBadge(unread) {
  const badge = ensureMessageBadgeElement();
  if (!badge) return;
  if (unread > 0) {
    badge.textContent = unread > 99 ? '99+' : String(unread);
    badge.style.display = 'inline-block';
  } else {
    badge.textContent = '';
    badge.style.display = 'none';
  }
}

function applyDisplayNameToPage(displayName) {
  const safeName = displayName || '专家用户';
  const topNameEl = document.getElementById('user-name');
  const sideNameEl = document.getElementById('sidebar-user-name');
  const profileNameEl = document.getElementById('profile-name');
  const userInfoEl = document.getElementById('user-info');

  if (topNameEl) topNameEl.textContent = safeName;
  if (sideNameEl) sideNameEl.textContent = safeName;
  if (profileNameEl) profileNameEl.textContent = safeName;
  if (userInfoEl) userInfoEl.innerHTML = `${safeName}<small>专家端</small>`;
}

function saveMergedLoginUser(extraFields) {
  const base = getLoginUser() || {};
  const merged = { ...base, ...extraFields };
  const mergedStr = JSON.stringify(merged);
  if (localStorage.getItem('loginUser')) {
    localStorage.setItem('loginUser', mergedStr);
  }
  if (sessionStorage.getItem('loginUser')) {
    sessionStorage.setItem('loginUser', mergedStr);
  }
}

async function hydrateExpertDisplayName() {
  try {
    if (typeof getExpertInfo !== 'function') return;
    const result = await getExpertInfo();
    if (!result || result.code !== 200 || !result.data) return;

    const userPart = result.data.user || {};
    const expertPart = result.data.expert_info || {};
    const realName = expertPart.real_name || userPart.real_name || userPart.name || '';
    if (!realName) return;

    saveMergedLoginUser({ real_name: realName, name: realName });
    applyDisplayNameToPage(realName);
    updateSidebarUserInfo({ name: realName });
  } catch (err) {
    // 非关键能力：失败不影响页面主流程
    console.debug('补齐专家姓名失败（非关键）：', err);
  }
}

/**
 * 更新侧边栏徽章计数（延迟加载，不阻塞页面渲染）
 */
function updateSidebarBadges() {
  // 使用 requestIdleCallback 或延迟执行，避免阻塞页面渲染
  const updateBadges = () => {
    // 更新任务计数（使用轻量级API，只获取计数）
    const taskCountEl = document.getElementById('task-count');
    if (taskCountEl && typeof getTaskList === 'function') {
      // 使用 catch 避免错误阻塞
      getTaskList(1, 1, 'pending').then(result => {
        if (result && result.code === 200) {
          const pendingCount = result.data?.total || 0;
          taskCountEl.textContent = pendingCount > 0 ? pendingCount : '';
          taskCountEl.style.display = pendingCount > 0 ? 'inline-block' : 'none';
        }
      }).catch(err => {
        // 静默失败，不影响页面使用
        console.debug('获取任务计数失败（非关键）：', err);
      });
    }
    
    // 更新反馈计数（需要实现对应的API）
    const feedbackCountEl = document.getElementById('feedback-count');
    if (feedbackCountEl) {
      // TODO: 实现获取反馈计数的API调用
      // feedbackCountEl.textContent = count;
    }
    
    // 更新消息计数（使用消息统计接口，显示未读数量）
    ensureMessageBadgeElement();
    if (typeof getMessageStats === 'function') {
      getMessageStats().then(result => {
        if (result && result.code === 200) {
          const unread = Number(result.data?.unread) || 0;
          renderSidebarMessageBadge(unread);
        }
      }).catch(err => {
        console.debug('获取消息计数失败（非关键）：', err);
      });
    }
    
    // 更新聊天计数（需要实现对应的API）
    const chatCountEl = document.getElementById('chat-count');
    if (chatCountEl) {
      // TODO: 实现获取聊天计数的API调用
      // chatCountEl.textContent = count;
    }
  };
  
  // 优先使用 requestIdleCallback，否则延迟执行
  if (window.requestIdleCallback) {
    requestIdleCallback(updateBadges, { timeout: 2000 });
  } else {
    // 延迟2秒执行，确保页面已渲染完成
    setTimeout(updateBadges, 2000);
  }
}

// 页面加载完成后自动初始化侧边栏（优化：立即显示，延迟初始化功能）
(function() {
  const initSidebar = () => {
    // 立即初始化侧边栏HTML结构（同步，快速显示）
    initExpertSidebar();
    
    // 延迟初始化AdminLTE功能（需要jQuery）
    const initAdminLTE = () => {
      if (typeof $ !== 'undefined' && $.fn) {
        // 初始化侧边栏搜索
        if ($.fn.sidebarSearch) {
          $('[data-widget="sidebar-search"]').sidebarSearch('toggle');
        }
        
        // 初始化树形菜单
        if ($.fn.tree) {
          $('[data-widget="treeview"]').Treeview('init');
        }
      } else {
        // jQuery未加载，延迟重试
        setTimeout(initAdminLTE, 100);
      }
    };
    
    // 延迟初始化AdminLTE功能
    if (document.readyState === 'complete') {
      setTimeout(initAdminLTE, 100);
    } else {
      window.addEventListener('load', () => {
        setTimeout(initAdminLTE, 100);
      });
    }
    
    // 延迟更新徽章，不阻塞页面渲染
    updateSidebarBadges();
    // 首屏快速刷新一次，避免用户感知不到角标
    setTimeout(updateSidebarBadges, 300);
    // 全局定时刷新，保持角标实时
    setInterval(updateSidebarBadges, 30000);
    // 页面重新获得焦点时刷新
    window.addEventListener('focus', updateSidebarBadges);
  };
  
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initSidebar);
  } else {
    // 页面已加载完成，立即初始化
    initSidebar();
  }
})();

