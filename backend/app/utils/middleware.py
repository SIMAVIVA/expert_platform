"""
中间件工具模块
提供请求处理中间件
"""
import time
from functools import wraps
from flask import request, g
from app import mysql
from app.utils.auth import verify_token
from app.utils.logger import log_error, log_system


def log_request(f):
    """
    请求日志记录中间件
    记录API请求的访问日志
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 记录请求开始时间
        start_time = time.time()
        
        # 获取用户信息
        user_id = None
        token = request.headers.get('Authorization')
        if token:
            user_info = verify_token(token)
            if user_info:
                user_id = user_info.get('user_id')
        
        # 保存到g对象，供视图函数使用
        g.user_id = user_id
        g.request_start_time = start_time
        
        # 执行视图函数
        response = f(*args, **kwargs)
        
        # 计算响应时间
        response_time = int((time.time() - start_time) * 1000)  # 毫秒
        
        # 记录访问日志
        try:
            # 获取请求信息
            method = request.method
            url = request.url
            status_code = response.status_code if hasattr(response, 'status_code') else 200
            ip = request.remote_addr
            user_agent = request.user_agent.string if request.user_agent else 'Unknown'
            
            # 尝试记录到数据库（如果表存在）
            try:
                cur = mysql.connection.cursor()
                cur.execute("""
                    INSERT INTO api_logs (user_id, method, url, status_code, response_time, ip, user_agent)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (user_id, method, url, status_code, response_time, ip, user_agent))
                mysql.connection.commit()
                cur.close()
            except Exception:
                # 如果表不存在，忽略错误
                pass
            
            # 记录到系统日志（仅记录错误请求）
            if status_code >= 400:
                log_system(
                    f"API请求错误: {method} {url} - {status_code}",
                    level='warning',
                    module='api'
                )
        except Exception as e:
            log_error(e, module='middleware', request_info={
                'method': request.method,
                'url': request.url,
                'user_id': user_id
            })
        
        return response
    
    return decorated_function


def error_handler(app):
    """
    全局错误处理器
    记录未捕获的异常
    """
    @app.errorhandler(Exception)
    def handle_exception(e):
        log_error(e, module='global', request_info={
            'method': request.method,
            'url': request.url,
            'headers': dict(request.headers),
            'args': request.args.to_dict(),
            'form': request.form.to_dict() if request.form else None,
            'json': request.get_json(silent=True)
        })
        
        return {
            'code': 500,
            'msg': '服务器内部错误'
        }, 500