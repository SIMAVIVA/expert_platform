"""
页面路由（返回HTML模板）
"""
from flask import Blueprint, render_template, redirect, request, send_from_directory, Response, make_response
import app
import os

# 创建蓝图
pages_bp = Blueprint('pages', __name__)


def get_frontend_path():
    """
    获取前端文件目录路径
    """
    try:
        # 获取backend目录的父目录，然后找到frontend目录
        # __file__ = backend/app/routes/pages.py
        # os.path.dirname(__file__) = backend/app/routes
        # os.path.dirname(os.path.dirname(__file__)) = backend/app
        # os.path.dirname(os.path.dirname(os.path.dirname(__file__))) = backend
        # os.path.dirname(backend) = 项目根目录
        current_file = os.path.abspath(__file__)  # 获取当前文件的绝对路径
        routes_dir = os.path.dirname(current_file)  # backend/app/routes
        app_dir = os.path.dirname(routes_dir)   # backend/app
        backend_dir = os.path.dirname(app_dir) # backend
        parent_dir = os.path.dirname(backend_dir)  # 项目根目录
        frontend_dir = os.path.join(parent_dir, 'frontend')
        # 返回绝对路径
        abs_path = os.path.abspath(frontend_dir)
        
        # 验证路径是否存在
        if not os.path.exists(abs_path):
            raise FileNotFoundError(f'前端目录不存在: {abs_path}')
        
        return abs_path
    except Exception as e:
        # 如果路径计算失败，尝试使用相对路径
        import sys
        # 获取项目根目录（假设从backend目录运行）
        if hasattr(sys, '_getframe'):
            frame = sys._getframe(1)
            filename = frame.f_globals.get('__file__', '')
            if filename:
                backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(filename))))
                parent_dir = os.path.dirname(backend_dir)
                frontend_dir = os.path.join(parent_dir, 'frontend')
                abs_path = os.path.abspath(frontend_dir)
                if os.path.exists(abs_path):
                    return abs_path
        
        # 最后的备选方案：使用当前工作目录
        cwd = os.getcwd()
        if 'backend' in cwd:
            # 如果在backend目录中，向上找frontend
            parent = os.path.dirname(cwd)
            frontend_dir = os.path.join(parent, 'frontend')
            if os.path.exists(frontend_dir):
                return os.path.abspath(frontend_dir)
        
        raise FileNotFoundError(f'无法找到前端目录: {str(e)}')


@pages_bp.route('/')
def index():
    """
    根路由，根据登录状态跳转
    """
    token = request.headers.get('Authorization')
    if token and token in app.token_store:
        role = app.token_store[token]['role']
        if role == 'admin':
            return redirect('/admin_index')
        elif role == 'expert':
            return redirect('/expert_index')
    return redirect('/login')


@pages_bp.route('/login')
def login_page():
    """
    登录页面
    """
    try:
        frontend_path = get_frontend_path()
        # 新结构：pages/auth/login.html
        login_file = os.path.join(frontend_path, 'pages', 'auth', 'login.html')
        # 兼容旧结构
        if not os.path.exists(login_file):
            login_file = os.path.join(frontend_path, 'login.html')
        
        if not os.path.exists(login_file):
            error_msg = f'登录页面文件不存在: {login_file}'
            print(f'[ERROR] {error_msg}')
            return f'<h1>500 内部服务器错误</h1><p>{error_msg}</p><p>请检查前端文件是否存在。</p>', 500
        
        with open(login_file, 'r', encoding='utf-8') as f:
            content = f.read()
            response = make_response(content)
            response.headers['Content-Type'] = 'text/html; charset=utf-8'
            response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
            return response
    except FileNotFoundError as e:
        error_msg = f'前端目录或文件未找到: {str(e)}'
        print(f'[ERROR] {error_msg}')
        return f'<h1>500 内部服务器错误</h1><p>{error_msg}</p><p>请检查项目结构是否正确。</p>', 500
    except Exception as e:
        import traceback
        error_msg = f'登录页面加载失败: {str(e)}'
        traceback_str = traceback.format_exc()
        print(f'[ERROR] {error_msg}')
        print(f'[TRACEBACK] {traceback_str}')
        return f'<h1>500 内部服务器错误</h1><p>{error_msg}</p><pre>{traceback_str}</pre>', 500


@pages_bp.route('/register')
@pages_bp.route('/register.html')
def register_page():
    """
    注册页面
    """
    try:
        frontend_path = get_frontend_path()
        # 新结构：pages/auth/register.html
        register_file = os.path.join(frontend_path, 'pages', 'auth', 'register.html')
        # 兼容旧结构
        if not os.path.exists(register_file):
            register_file = os.path.join(frontend_path, 'register.html')
        
        if not os.path.exists(register_file):
            error_msg = f'注册页面文件不存在: {register_file}'
            print(f'[ERROR] {error_msg}')
            return f'<h1>500 内部服务器错误</h1><p>{error_msg}</p><p>请检查前端文件是否存在。</p>', 500
        
        with open(register_file, 'r', encoding='utf-8') as f:
            content = f.read()
            response = make_response(content)
            response.headers['Content-Type'] = 'text/html; charset=utf-8'
            response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
            return response
    except FileNotFoundError as e:
        error_msg = f'前端目录或文件未找到: {str(e)}'
        print(f'[ERROR] {error_msg}')
        return f'<h1>500 内部服务器错误</h1><p>{error_msg}</p><p>请检查项目结构是否正确。</p>', 500
    except Exception as e:
        import traceback
        error_msg = f'注册页面加载失败: {str(e)}'
        traceback_str = traceback.format_exc()
        print(f'[ERROR] {error_msg}')
        print(f'[TRACEBACK] {traceback_str}')
        return f'<h1>500 内部服务器错误</h1><p>{error_msg}</p><pre>{traceback_str}</pre>', 500


@pages_bp.route('/admin_index')
def admin_index():
    """
    管理员首页
    """
    try:
        frontend_path = get_frontend_path()
        # 新结构：pages/admin_index.html
        admin_file = os.path.join(frontend_path, 'pages', 'admin_index.html')
        # 兼容旧结构
        if not os.path.exists(admin_file):
            admin_file = os.path.join(frontend_path, 'admin_index.html')
        if os.path.exists(admin_file):
            with open(admin_file, 'r', encoding='utf-8') as f:
                response = make_response(f.read())
                response.headers['Content-Type'] = 'text/html; charset=utf-8'
                response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
                return response
        else:
            return render_template('admin_index.html')
    except Exception as e:
        return f'管理员页面加载失败：{str(e)}', 500


@pages_bp.route('/expert_index')
@pages_bp.route('/expert')
def expert_index():
    """
    专家首页
    """
    try:
        frontend_path = get_frontend_path()
        # 新结构：pages/expert_index.html
        expert_file = os.path.join(frontend_path, 'pages', 'expert_index.html')
        # 兼容旧结构
        if not os.path.exists(expert_file):
            expert_file = os.path.join(frontend_path, 'expert_index.html')
        if os.path.exists(expert_file):
            with open(expert_file, 'r', encoding='utf-8') as f:
                response = make_response(f.read())
                response.headers['Content-Type'] = 'text/html; charset=utf-8'
                response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
                return response
        else:
            return render_template('expert_index.html')
    except Exception as e:
        return f'专家页面加载失败：{str(e)}', 500


@pages_bp.route('/expert/<path:filename>')
def expert_page(filename):
    """
    专家端子页面路由
    支持 expert/information.html, expert/tasks.html 等
    也支持静态文件（CSS、JS、图片等）
    """
    try:
        frontend_path = get_frontend_path()
        # 新结构：pages/expert/filename
        expert_file = os.path.join(frontend_path, 'pages', 'expert', filename)
        # 兼容旧结构
        if not os.path.exists(expert_file):
            expert_file = os.path.join(frontend_path, 'expert', filename)
        if os.path.exists(expert_file):
            # 判断文件类型
            if filename.endswith('.html'):
                # HTML文件
                with open(expert_file, 'r', encoding='utf-8') as f:
                    response = make_response(f.read())
                    response.headers['Content-Type'] = 'text/html; charset=utf-8'
                    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                    response.headers['Pragma'] = 'no-cache'
                    response.headers['Expires'] = '0'
                    return response
            else:
                # 静态文件（CSS、JS、图片等）
                # 新结构：pages/expert
                expert_dir = os.path.join(frontend_path, 'pages', 'expert')
                if not os.path.exists(expert_dir):
                    expert_dir = os.path.join(frontend_path, 'expert')
                return send_from_directory(expert_dir, filename)
        else:
            return f'文件不存在：{filename}', 404
    except Exception as e:
        return f'文件加载失败：{str(e)}', 500


@pages_bp.route('/admin/<path:filename>')
def admin_page(filename):
    """
    管理员端子页面路由
    支持 admin/experts.html, admin/tasks.html 等
    也支持静态文件（CSS、JS、图片等）
    """
    try:
        frontend_path = get_frontend_path()
        # 新结构：pages/admin/filename
        admin_file = os.path.join(frontend_path, 'pages', 'admin', filename)
        # 兼容旧结构
        if not os.path.exists(admin_file):
            admin_file = os.path.join(frontend_path, 'admin', filename)
        if os.path.exists(admin_file):
            # 判断文件类型
            if filename.endswith('.html'):
                # HTML文件
                with open(admin_file, 'r', encoding='utf-8') as f:
                    response = make_response(f.read())
                    response.headers['Content-Type'] = 'text/html; charset=utf-8'
                    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                    response.headers['Pragma'] = 'no-cache'
                    response.headers['Expires'] = '0'
                    return response
            else:
                # 静态文件（CSS、JS、图片等）
                # 新结构：pages/admin
                admin_dir = os.path.join(frontend_path, 'pages', 'admin')
                if not os.path.exists(admin_dir):
                    admin_dir = os.path.join(frontend_path, 'admin')
                return send_from_directory(admin_dir, filename)
        else:
            return f'文件不存在：{filename}', 404
    except Exception as e:
        return f'文件加载失败：{str(e)}', 500
