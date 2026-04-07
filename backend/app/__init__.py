"""
Flask应用初始化文件
"""
from flask import Flask, request
from flask_cors import CORS
from app.config import Config
import pymysql

# 让PyMySQL伪装成MySQLdb（解决Windows上MySQLdb安装困难的问题）
pymysql.install_as_MySQLdb()

# 导入Flask-MySQLdb（现在会使用PyMySQL作为后端）
from flask_mysqldb import MySQL

# 临时存储token（毕业设计用，生产环境替换为Redis/数据库）
token_store = {}

# 初始化MySQL扩展（在create_app外部初始化，以便在路由中使用）
mysql = MySQL()


def create_app(config_class=Config):
    """
    应用工厂函数
    """
    import os
    backend_dir = os.path.dirname(os.path.dirname(__file__))
    template_dir = os.path.join(backend_dir, 'templates')
    frontend_dir = os.path.abspath(os.path.join(backend_dir, '..', 'frontend'))
    
    app = Flask(
        __name__,
        template_folder=template_dir,  # 指定模板目录
        static_folder=None  # 禁用默认 /static 路由，避免与自定义静态路由冲突
    )
    app.config.from_object(config_class)
    # 默认静态文件缓存时长（秒）
    app.config.setdefault('SEND_FILE_MAX_AGE_DEFAULT', 86400)
    
    # 初始化MySQL
    mysql.init_app(app)
    
    # 禁用日志初始化，避免可能的错误
    pass
    
    # 初始化CORS - 允许所有来源的跨域请求（开发环境）
    # 配置为允许所有路由的跨域请求，确保前后端完全联通
    # 注意：不使用 credentials（cookies），因为使用 token 认证
    # 如果使用 credentials，必须指定具体的源，不能使用 '*'
    CORS(app, 
         resources={
             r"/*": {
                 "origins": "*",  # 允许所有来源（不使用 credentials 时可以使用 *）
                 "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
                 "allow_headers": ["Content-Type", "Authorization", "X-Requested-With", "Accept"],
                 "expose_headers": ["Content-Type", "Authorization"],
                 "max_age": 3600
             }
         },
         automatic_options=True)  # 自动处理 OPTIONS 请求
    
    # 添加 before_request 钩子，确保 CORS 预检请求正确处理
    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS":
            response = app.make_default_options_response()
            headers = response.headers
            headers['Access-Control-Allow-Origin'] = '*'
            headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS, PATCH'
            headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-Requested-With, Accept'
            headers['Access-Control-Max-Age'] = '3600'
            return response

    @app.after_request
    def optimize_response(response):
        """
        响应优化：
        1) 对文本响应启用 gzip 压缩（降低传输体积）
        2) 对动态接口补充轻量缓存控制头（避免中间层错误缓存）
        """
        try:
            import gzip

            # 仅压缩可压缩类型，且避免对已压缩响应重复处理
            content_type = (response.headers.get('Content-Type') or '').lower()
            should_compress = (
                response.status_code == 200 and
                'Content-Encoding' not in response.headers and
                ('gzip' in (request.headers.get('Accept-Encoding') or '').lower()) and
                any(t in content_type for t in [
                    'application/json', 'text/html', 'text/css', 'application/javascript', 'text/javascript'
                ])
            )

            if should_compress:
                data = response.get_data()
                if data and len(data) > 1024:
                    compressed = gzip.compress(data, compresslevel=5)
                    response.set_data(compressed)
                    response.headers['Content-Encoding'] = 'gzip'
                    response.headers['Content-Length'] = str(len(compressed))
                    vary = response.headers.get('Vary', '')
                    response.headers['Vary'] = f"{vary}, Accept-Encoding".strip(', ')
        except Exception:
            # 压缩失败时保持原响应，避免影响业务
            pass

        # API 默认禁用缓存，防止数据陈旧
        if request.path.startswith('/api/'):
            response.headers.setdefault('Cache-Control', 'no-store')
        return response
    
    # 禁用全局错误处理器，避免可能的错误
    pass
    
    # 注册蓝图
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    
    # 注册管理员端蓝图
    try:
        from app.routes.admin import admin_bp
        app.register_blueprint(admin_bp, url_prefix='/api/admin')
    except ImportError:
        pass
    
    # 注册其他蓝图（如果存在）
    try:
        from app.routes.tasks import tasks_bp
        app.register_blueprint(tasks_bp, url_prefix='/api/tasks')
    except ImportError:
        pass
    
    try:
        from app.routes.users import users_bp
        app.register_blueprint(users_bp, url_prefix='/api/users')
    except ImportError:
        pass
    
    try:
        from app.routes.expert import expert_bp
        app.register_blueprint(expert_bp, url_prefix='/api/expert')
    except ImportError:
        pass
    
    try:
        from app.routes.community import community_bp
        app.register_blueprint(community_bp, url_prefix='/api/community')
    except ImportError:
        pass
    
    try:
        from app.routes.upload import upload_bp
        app.register_blueprint(upload_bp, url_prefix='/api/upload')
    except ImportError:
        pass
    
    # 注册静态文件路由（用于服务CSS、JS等前端资源）
    # 注意：这些路由必须在页面路由之前注册，但HTML文件会被页面路由优先处理
    @app.route('/css/<path:filename>')
    def serve_css(filename):
        """服务CSS文件"""
        from flask import send_from_directory
        return send_from_directory(
            os.path.join(frontend_dir, 'css'),
            filename,
            max_age=604800
        )
    
    @app.route('/js/<path:filename>')
    def serve_js(filename):
        """服务JS文件"""
        from flask import send_from_directory
        return send_from_directory(
            os.path.join(frontend_dir, 'js'),
            filename,
            max_age=604800
        )
    
    @app.route('/images/<path:filename>')
    def serve_images(filename):
        """服务图片文件"""
        from flask import send_from_directory
        images_dir = os.path.join(frontend_dir, 'images')
        if os.path.exists(images_dir):
            return send_from_directory(images_dir, filename, max_age=2592000)
        return '', 404
    
    # 注册页面路由（可选，仅用于开发测试）
    # 注意：前后端分离架构下，前端应独立运行，不依赖后端返回HTML
    # 生产环境应移除或禁用此路由，只保留 RESTful API
    try:
        from app.routes.pages import pages_bp
        app.register_blueprint(pages_bp)
    except ImportError:
        # 如果 pages.py 不存在，跳过（生产环境推荐）
        pass
    
    @app.route('/favicon.ico')
    def favicon():
        """返回空favicon，避免404错误"""
        from flask import Response
        return Response('', mimetype='image/x-icon')
    
    @app.route('/static/<path:path>')
    def serve_static(path):
        """处理静态文件请求，映射到backend/static目录"""
        from flask import send_from_directory
        static_dir = os.path.join(backend_dir, 'static')
        return send_from_directory(static_dir, path, max_age=2592000)
    
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        """提供上传的文件"""
        from flask import send_from_directory
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename, max_age=2592000)
    
    return app


def get_db():
    """
    获取数据库连接（使用PyMySQL）
    """
    import pymysql
    from app.config import Config
    
    connection = pymysql.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
        port=Config.MYSQL_PORT,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    return connection
