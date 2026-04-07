/**
 * 统一的侧边栏组件
 * 用于生成管理员端和专家端的侧边栏菜单
 */

/**
 * 生成管理员端侧边栏HTML
 * @param {string} currentPage - 当前页面路径，用于高亮当前菜单项
 * @param {object} userInfo - 用户信息 {name, avatar}
 * @returns {string} 侧边栏HTML
 */
function generateAdminSidebar(currentPage = '', userInfo = {}) {
  const userName = userInfo.name || '管理员';
  const userAvatar = userInfo.avatar || 'https://ui-avatars.com/api/?name=' + encodeURIComponent(userName) + '&background=4e73df&color=ffffff';
  
  // 判断当前菜单项是否激活
  const isActive = (path) => {
    if (!currentPage) return '';
    if (path === '/admin_index' && currentPage === '/admin_index') return 'active';
    if (currentPage.includes(path)) return 'active';
    return '';
  };
  
  const isMenuOpen = (paths) => {
    if (!currentPage) return '';
    return paths.some(path => currentPage.includes(path)) ? 'menu-open' : '';
  };

  return `
    <aside class="main-sidebar sidebar-light-primary elevation-4">
      <a href="/admin_index" class="brand-link">
        <img src="https://adminlte.io/themes/v3/dist/img/AdminLTELogo.png" alt="AdminLTE Logo" class="brand-image img-circle elevation-3" style="opacity: .8">
        <span class="brand-text font-weight-light">智能决策系统</span>
      </a>

      <div class="sidebar">
        <!-- 用户面板 -->
        <div class="user-panel mt-3 pb-3 mb-3 d-flex">
          <div class="image">
            <img src="${userAvatar}" class="img-circle elevation-2" alt="User Image" id="sidebar-user-avatar">
          </div>
          <div class="info">
            <a href="#" class="d-block" id="sidebar-user-name">${userName}</a>
            <small class="text-muted">管理员端</small>
          </div>
        </div>

        <!-- 侧边栏搜索 -->
        <div class="form-inline">
          <div class="input-group" data-widget="sidebar-search">
            <input class="form-control form-control-sidebar" type="search" placeholder="搜索" aria-label="Search">
            <div class="input-group-append">
              <button class="btn btn-sidebar">
                <i class="fas fa-search fa-fw"></i>
              </button>
            </div>
          </div>
        </div>

        <!-- 菜单 -->
        <nav class="mt-2">
          <ul class="nav nav-pills nav-sidebar flex-column" data-widget="treeview" role="menu" data-accordion="false">
            <!-- 仪表盘 -->
            <li class="nav-item ${isMenuOpen(['/admin_index', '/admin/statistics'])}">
              <a href="/admin_index" class="nav-link ${isActive('/admin_index')}">
                <i class="nav-icon fas fa-tachometer-alt"></i>
                <p>
                  仪表盘
                  <i class="right fas fa-angle-left"></i>
                </p>
              </a>
              <ul class="nav nav-treeview">
                <li class="nav-item">
                  <a href="/admin_index" class="nav-link ${isActive('/admin_index')}">
                    <i class="far fa-circle nav-icon"></i>
                    <p>总览</p>
                  </a>
                </li>
                <li class="nav-item">
                  <a href="/admin/statistics.html" class="nav-link ${isActive('/admin/statistics')}">
                    <i class="far fa-circle nav-icon"></i>
                    <p>数据统计</p>
                  </a>
                </li>
              </ul>
            </li>

            <!-- 用户管理 -->
            <li class="nav-header">用户管理</li>
            <li class="nav-item">
              <a href="/admin/experts.html" class="nav-link ${isActive('/admin/experts')}">
                <i class="nav-icon fas fa-user-tie"></i>
                <p>
                  专家管理
                  <span class="badge badge-info right" id="expert-count-badge">0</span>
                </p>
              </a>
            </li>
            <li class="nav-item">
              <a href="/admin/teams.html" class="nav-link ${isActive('/admin/teams')}">
                <i class="nav-icon fas fa-users"></i>
                <p>团队管理</p>
              </a>
            </li>

            <!-- 任务管理 -->
            <li class="nav-header">任务管理</li>
            <li class="nav-item">
              <a href="/admin/tasks.html" class="nav-link ${isActive('/admin/tasks') && !currentPage.includes('publish') ? 'active' : ''}">
                <i class="nav-icon fas fa-tasks"></i>
                <p>
                  任务列表
                  <span class="badge badge-danger right" id="task-count-badge">0</span>
                </p>
              </a>
            </li>
            <li class="nav-item">
              <a href="/admin/tasks.html?action=publish" class="nav-link ${isActive('publish')}">
                <i class="nav-icon fas fa-plus-circle"></i>
                <p>发布任务</p>
              </a>
            </li>

            <!-- 决策管理 -->
            <li class="nav-header">决策管理</li>
            <li class="nav-item">
              <a href="/admin/decisions.html" class="nav-link ${isActive('/admin/decisions')}">
                <i class="nav-icon fas fa-lightbulb"></i>
                <p>决策列表</p>
              </a>
            </li>
            <li class="nav-item">
              <a href="/admin/templates.html" class="nav-link ${isActive('/admin/templates')}">
                <i class="nav-icon fas fa-file-alt"></i>
                <p>决策模板</p>
              </a>
            </li>

            <!-- 内容管理 -->
            <li class="nav-header">内容管理</li>
            <li class="nav-item">
              <a href="/admin/feedback.html" class="nav-link ${isActive('/admin/feedback')}">
                <i class="nav-icon fas fa-comment-dots"></i>
                <p>
                  反馈管理
                  <span class="badge badge-success right" id="feedback-count-badge">0</span>
                </p>
              </a>
            </li>
            <li class="nav-item">
              <a href="/admin/community.html" class="nav-link ${isActive('/admin/community')}">
                <i class="nav-icon fas fa-comments"></i>
                <p>社区管理</p>
              </a>
            </li>

            <!-- 系统管理 -->
            <li class="nav-header">系统管理</li>
            <li class="nav-item">
              <a href="/admin/warnings.html" class="nav-link ${isActive('/admin/warnings')}">
                <i class="nav-icon fas fa-exclamation-triangle"></i>
                <p>
                  异常预警
                  <span class="badge badge-danger right" id="warnings-count-badge">0</span>
                </p>
              </a>
            </li>
            <li class="nav-item">
              <a href="/admin/logs.html" class="nav-link ${isActive('/admin/logs')}">
                <i class="nav-icon fas fa-file-alt"></i>
                <p>系统日志</p>
              </a>
            </li>
          </ul>
        </nav>
      </div>
    </aside>
  `;
}

/**
 * 生成专家端侧边栏HTML
 * @param {string} currentPage - 当前页面路径，用于高亮当前菜单项
 * @param {object} userInfo - 用户信息 {name, avatar}
 * @returns {string} 侧边栏HTML
 */
function generateExpertSidebar(currentPage = '', userInfo = {}) {
  const userName = userInfo.name || '专家用户';
  const userAvatar = userInfo.avatar || 'https://adminlte.io/themes/v3/dist/img/user2-160x160.jpg';
  
  // 获取当前查询字符串
  const currentSearch = typeof window !== 'undefined' ? window.location.search : '';
  
  // 判断当前菜单项是否激活
  const isActive = (path) => {
    if (!currentPage) return '';
    if (path === '/expert_index' && currentPage === '/expert_index') return 'active';
    if (currentPage.includes(path)) return 'active';
    return '';
  };
  
  // 判断带查询参数的菜单项是否激活
  const isActiveWithQuery = (path, query) => {
    if (!isActive(path)) return '';
    if (query && currentSearch.includes(query)) return 'active';
    if (!query && !currentSearch) return 'active';
    return '';
  };
  
  // 判断菜单项是否激活（排除特定查询参数）
  const isActiveExcludingQuery = (path, excludeQueries = []) => {
    if (!isActive(path)) return '';
    // 如果没有查询参数，则激活
    if (!currentSearch) return 'active';
    // 如果查询参数中包含排除的查询参数，则不激活
    for (const excludeQuery of excludeQueries) {
      if (currentSearch.includes(excludeQuery)) return '';
    }
    // 否则激活
    return 'active';
  };
  
  const isMenuOpen = (paths) => {
    if (!currentPage) return '';
    return paths.some(path => currentPage.includes(path)) ? 'menu-open' : '';
  };

  return `
    <aside class="main-sidebar sidebar-light-primary elevation-4">
      <a href="/expert_index" class="brand-link">
        <img src="https://adminlte.io/themes/v3/dist/img/AdminLTELogo.png" alt="AdminLTE Logo" class="brand-image img-circle elevation-3" style="opacity: .8">
        <span class="brand-text font-weight-light">智能决策系统</span>
      </a>

      <div class="sidebar">
        <!-- 用户面板 -->
        <div class="user-panel mt-3 pb-3 mb-3 d-flex">
          <div class="image">
            <img src="${userAvatar}" class="img-circle elevation-2" alt="User Image" id="sidebar-user-avatar">
          </div>
          <div class="info">
            <a href="#" class="d-block" id="sidebar-user-name">${userName}</a>
            <small class="text-muted">专家端</small>
          </div>
        </div>

        <!-- 侧边栏搜索 -->
        <div class="form-inline">
          <div class="input-group" data-widget="sidebar-search">
            <input class="form-control form-control-sidebar" type="search" placeholder="搜索" aria-label="Search">
            <div class="input-group-append">
              <button class="btn btn-sidebar">
                <i class="fas fa-search fa-fw"></i>
              </button>
            </div>
          </div>
        </div>

        <!-- 菜单 -->
        <nav class="mt-2">
          <ul class="nav nav-pills nav-sidebar flex-column" data-widget="treeview" role="menu" data-accordion="false">
            <!-- 仪表盘 -->
            <li class="nav-item ${isMenuOpen(['/expert_index', '/expert/statistics', '/expert/data'])}">
              <a href="/expert_index" class="nav-link ${isActive('/expert_index')}">
                <i class="nav-icon fas fa-tachometer-alt"></i>
                <p>
                  仪表盘
                  <i class="right fas fa-angle-left"></i>
                </p>
              </a>
              <ul class="nav nav-treeview">
                <li class="nav-item">
                  <a href="/expert_index" class="nav-link ${isActive('/expert_index')}">
                    <i class="far fa-circle nav-icon"></i>
                    <p>总览</p>
                  </a>
                </li>
                <li class="nav-item">
                  <a href="/expert/statistics.html" class="nav-link ${isActive('/expert/statistics')}">
                    <i class="far fa-circle nav-icon"></i>
                    <p>数据展示</p>
                  </a>
                </li>
              </ul>
            </li>

            <!-- 个人信息 -->
            <li class="nav-header">个人信息</li>
            <li class="nav-item">
              <a href="/expert/information.html" class="nav-link ${isActive('/expert/information')}">
                <i class="nav-icon fas fa-user"></i>
                <p>个人信息</p>
              </a>
            </li>

            <!-- 消息提醒（紧跟个人信息） -->
            <li class="nav-item">
              <a href="/expert/message.html" class="nav-link ${isActive('/expert/message')}">
                <i class="nav-icon fas fa-bell"></i>
                <p>
                  消息提醒
                  <span class="badge badge-danger right" id="message-count" style="display:none;"></span>
                </p>
              </a>
            </li>

            <!-- 任务处理 -->
            <li class="nav-header">任务处理</li>
            <li class="nav-item">
              <a href="/expert/tasks.html" class="nav-link ${isActive('/expert/tasks')}">
                <i class="nav-icon fas fa-tasks"></i>
                <p>任务中心</p>
              </a>
            </li>

            <!-- 决策迭代 -->
            <li class="nav-header">决策迭代</li>
            <li class="nav-item">
              <a href="/expert/decisions.html" class="nav-link ${isActiveExcludingQuery('/expert/decisions', ['tab=history', 'tab=feedback'])}">
                <i class="nav-icon fas fa-lightbulb"></i>
                <p>我的决策</p>
              </a>
            </li>

            <!-- 团队组建 -->
            <li class="nav-header">团队组建</li>
            <li class="nav-item">
              <a href="/expert/teams.html?tab=my-teams" class="nav-link ${isActive('/expert/teams')}">
                <i class="nav-icon fas fa-users"></i>
                <p>我的团队</p>
              </a>
            </li>

            <!-- 好友通信 -->
            <li class="nav-header">好友通信</li>
            <li class="nav-item">
              <a href="/expert/friends.html?tab=list" class="nav-link ${isActiveWithQuery('/expert/friends', 'list')}">
                <i class="nav-icon fas fa-user-friends"></i>
                <p>好友管理</p>
              </a>
            </li>
            <li class="nav-item">
              <a href="/expert/chat.html" class="nav-link ${isActiveExcludingQuery('/expert/chat', ['tab=groups'])}">
                <i class="nav-icon fas fa-comments"></i>
                <p>即时通信</p>
              </a>
            </li>

            <!-- 专家社区 -->
            <li class="nav-header">专家社区</li>
            <li class="nav-item">
              <a href="/expert/community.html" class="nav-link ${isActive('/expert/community')}">
                <i class="nav-icon fas fa-comments"></i>
                <p>社区交流</p>
              </a>
            </li>
          </ul>
        </nav>
      </div>
    </aside>
  `;
}

/**
 * 初始化侧边栏
 * @param {string} role - 角色：'admin' 或 'expert'
 * @param {string} currentPage - 当前页面路径
 * @param {object} userInfo - 用户信息
 */
function initSidebar(role, currentPage, userInfo = {}) {
  // 获取当前页面路径
  if (!currentPage) {
    currentPage = window.location.pathname;
  }
  
  // 根据角色生成侧边栏
  let sidebarHTML = '';
  if (role === 'admin') {
    sidebarHTML = generateAdminSidebar(currentPage, userInfo);
  } else if (role === 'expert') {
    sidebarHTML = generateExpertSidebar(currentPage, userInfo);
  }
  
  // 替换现有的侧边栏
  const existingSidebar = document.querySelector('.main-sidebar');
  if (existingSidebar && sidebarHTML) {
    existingSidebar.outerHTML = sidebarHTML;
    // 重新初始化AdminLTE的侧边栏功能
    if (typeof $ !== 'undefined' && $.fn.sidebarSearch) {
      $('[data-widget="sidebar-search"]').sidebarSearch('toggle');
    }
  }
}
