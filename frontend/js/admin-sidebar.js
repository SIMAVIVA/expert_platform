/**
 * 管理员端统一侧边栏组件
 * 提供统一的侧边栏HTML生成函数
 */

/**
 * 生成管理员端侧边栏HTML
 * @param {string} currentPage - 当前页面路径，用于高亮当前菜单项
 * @param {object} userInfo - 用户信息 {name, avatar}
 * @param {object} badges - 徽章数据 {experts, tasks, decisions, feedback}
 * @returns {string} 侧边栏HTML
 */
function generateAdminSidebar(currentPage = '', userInfo = {}, badges = {}) {
  const userName = userInfo.name || '管理员';
  const userAvatar = userInfo.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(userName)}&background=4e73df&color=ffffff`;
  
  // 判断当前菜单项是否激活
  const isActive = (paths) => {
    if (!currentPage) return '';
    if (typeof paths === 'string') paths = [paths];
    return paths.some(path => currentPage.includes(path)) ? 'active' : '';
  };
  
  // 判断菜单是否展开
  const isMenuOpen = (paths) => {
    if (!currentPage) return '';
    if (typeof paths === 'string') paths = [paths];
    return paths.some(path => currentPage.includes(path)) ? 'menu-open' : '';
  };

  // 获取徽章数量
  const getBadge = (key) => {
    const count = badges[key] || 0;
    return count > 0 ? `<span class="badge badge-danger right" id="${key}-count-badge">${count}</span>` : '';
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
            <input class="form-control form-control-sidebar" type="search" placeholder="搜索功能..." aria-label="Search" id="sidebar-search-input">
            <div class="input-group-append">
              <button class="btn btn-sidebar" type="button">
                <i class="fas fa-search fa-fw"></i>
              </button>
            </div>
          </div>
        </div>

        <!-- 菜单 -->
        <nav class="mt-2">
          <ul class="nav nav-pills nav-sidebar flex-column" data-widget="treeview" role="menu" data-accordion="false">
            
            <!-- 工作台 -->
            <li class="nav-item ${isMenuOpen(['/admin_index', '/admin/statistics'])}">
              <a href="#" class="nav-link ${isActive(['/admin_index', '/admin/statistics'])}">
                <i class="nav-icon fas fa-tachometer-alt"></i>
                <p>
                  工作台
                  <i class="right fas fa-angle-left"></i>
                </p>
              </a>
              <ul class="nav nav-treeview">
                <li class="nav-item">
                  <a href="/admin_index" class="nav-link ${isActive('/admin_index')}">
                    <i class="far fa-circle nav-icon"></i>
                    <p>仪表盘</p>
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
            <li class="nav-header">
              <i class="nav-icon fas fa-users-cog"></i>
              用户管理
            </li>
            <li class="nav-item">
              <a href="/admin/experts.html" class="nav-link ${isActive('/admin/experts')}">
                <i class="nav-icon fas fa-user-tie"></i>
                <p>
                  专家管理
                  ${getBadge('experts')}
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
            <li class="nav-header">
              <i class="nav-icon fas fa-tasks"></i>
              任务管理
            </li>
            <li class="nav-item">
              <a href="/admin/tasks.html" class="nav-link ${isActive('/admin/tasks') && !currentPage.includes('publish') ? 'active' : ''}">
                <i class="nav-icon fas fa-list-ul"></i>
                <p>
                  任务列表
                  ${getBadge('tasks')}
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
            <li class="nav-header">
              <i class="nav-icon fas fa-lightbulb"></i>
              决策管理
            </li>
            <li class="nav-item">
              <a href="/admin/decisions.html" class="nav-link ${isActive('/admin/decisions')}">
                <i class="nav-icon fas fa-clipboard-list"></i>
                <p>
                  决策列表
                  ${getBadge('decisions')}
                </p>
              </a>
            </li>
            <li class="nav-item">
              <a href="/admin/templates.html" class="nav-link ${isActive('/admin/templates')}">
                <i class="nav-icon fas fa-file-alt"></i>
                <p>决策模板</p>
              </a>
            </li>

            <!-- 内容管理 -->
            <li class="nav-header">
              <i class="nav-icon fas fa-comments"></i>
              内容管理
            </li>
            <li class="nav-item">
              <a href="/admin/feedback.html" class="nav-link ${isActive('/admin/feedback')}">
                <i class="nav-icon fas fa-comment-dots"></i>
                <p>
                  反馈管理
                  ${getBadge('feedback')}
                </p>
              </a>
            </li>

            <!-- 系统管理 -->
            <li class="nav-header">
              <i class="nav-icon fas fa-cog"></i>
              系统管理
            </li>
            <li class="nav-item">
              <a href="/admin/notifications.html" class="nav-link ${isActive('/admin/notifications')}">
                <i class="nav-icon fas fa-bell"></i>
                <p>系统通知</p>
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
 * 初始化管理员侧边栏
 * @param {string} currentPage - 当前页面路径
 * @param {object} userInfo - 用户信息
 * @param {object} badges - 徽章数据
 */
function initAdminSidebar(currentPage, userInfo = {}, badges = {}) {
  // 获取当前页面路径
  if (!currentPage) {
    currentPage = window.location.pathname;
  }
  
  // 生成侧边栏HTML
  const sidebarHTML = generateAdminSidebar(currentPage, userInfo, badges);
  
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
  }
}

/**
 * 更新侧边栏徽章数据
 * @param {object} badges - 徽章数据
 */
function updateSidebarBadges(badges) {
  Object.keys(badges).forEach(key => {
    const badgeElement = document.getElementById(`${key}-count-badge`);
    if (badgeElement) {
      const count = badges[key] || 0;
      if (count > 0) {
        badgeElement.textContent = count;
        badgeElement.style.display = 'inline-block';
      } else {
        badgeElement.style.display = 'none';
      }
    }
  });
}
