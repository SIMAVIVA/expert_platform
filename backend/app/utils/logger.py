"""
日志工具模块
提供操作日志、系统日志、异常日志记录功能
"""
import os
import logging
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
import traceback
from datetime import datetime
from flask import request, g
import json

# 日志目录
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'logs')
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# 日志格式
FORMATTER = logging.Formatter(
    '[%(asctime)s] [%(levelname)s] [%(module)s:%(lineno)d] - %(message)s'
)

# 操作日志记录器
operation_logger = logging.getLogger('operation')
operation_logger.setLevel(logging.INFO)
operation_handler = TimedRotatingFileHandler(
    os.path.join(LOG_DIR, 'operation.log'),
    when='midnight',
    interval=1,
    backupCount=30
)
operation_handler.setFormatter(FORMATTER)
operation_logger.addHandler(operation_handler)

# 系统日志记录器
system_logger = logging.getLogger('system')
system_logger.setLevel(logging.INFO)
system_handler = RotatingFileHandler(
    os.path.join(LOG_DIR, 'system.log'),
    maxBytes=10 * 1024 * 1024,  # 10MB
    backupCount=10
)
system_handler.setFormatter(FORMATTER)
system_logger.addHandler(system_handler)

# 错误日志记录器
error_logger = logging.getLogger('error')
error_logger.setLevel(logging.ERROR)
error_handler = RotatingFileHandler(
    os.path.join(LOG_DIR, 'error.log'),
    maxBytes=10 * 1024 * 1024,  # 10MB
    backupCount=20
)
error_handler.setFormatter(FORMATTER)
error_logger.addHandler(error_handler)


def log_operation(user_id, username, action, module, details=None):
    """
    记录用户操作日志
    :param user_id: 用户ID
    :param username: 用户名
    :param action: 操作类型
    :param module: 模块名称
    :param details: 操作详情（字典）
    """
    try:
        # 如果request可用，获取IP和用户代理
        ip = request.remote_addr if request else '0.0.0.0'
        user_agent = request.user_agent.string if request and request.user_agent else 'Unknown'
        
        log_data = {
            'user_id': user_id,
            'username': username,
            'action': action,
            'module': module,
            'ip': ip,
            'user_agent': user_agent,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        if details:
            log_data['details'] = details
        
        # 尝试写入日志文件
        try:
            operation_logger.info(json.dumps(log_data, ensure_ascii=False))
        except Exception:
            # 如果写入失败，忽略错误
            pass
    except Exception:
        # 忽略所有错误
        pass


def log_system(message, level='info', module=None):
    """
    记录系统日志
    :param message: 日志消息
    :param level: 日志级别（info, warning, error）
    :param module: 模块名称
    """
    try:
        log_data = {
            'message': message,
            'module': module or 'system',
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        log_json = json.dumps(log_data, ensure_ascii=False)
        
        if level == 'warning':
            system_logger.warning(log_json)
        elif level == 'error':
            system_logger.error(log_json)
        else:
            system_logger.info(log_json)
    except Exception as e:
        error_logger.error(f"记录系统日志失败: {str(e)}")


def log_error(error, module=None, request_info=None):
    """
    记录错误日志
    :param error: 错误对象或错误消息
    :param module: 模块名称
    :param request_info: 请求信息（可选）
    """
    try:
        # 获取错误堆栈
        if isinstance(error, Exception):
            error_message = str(error)
            try:
                error_traceback = traceback.format_exc()
            except Exception:
                error_traceback = None
        else:
            error_message = str(error)
            error_traceback = None
        
        # 获取请求信息
        if request_info is None and 'request' in globals():
            try:
                request_info = {
                    'url': request.url,
                    'method': request.method,
                    'headers': dict(request.headers),
                    'args': request.args.to_dict(),
                    'form': request.form.to_dict() if request.form else None,
                    'json': request.get_json(silent=True)
                }
            except Exception:
                request_info = {'note': '无法获取请求信息'}
        
        log_data = {
            'error': error_message,
            'traceback': error_traceback,
            'module': module or 'unknown',
            'request': request_info,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # 尝试写入日志文件
        try:
            error_logger.error(json.dumps(log_data, ensure_ascii=False))
        except Exception:
            # 如果写入失败，忽略错误
            pass
    except Exception:
        # 忽略所有错误
        pass


# 创建数据库日志记录函数
def log_to_db(db_connection, user_id, action, module, details=None, status='success'):
    """
    将日志记录到数据库
    :param db_connection: 数据库连接
    :param user_id: 用户ID
    :param action: 操作类型
    :param module: 模块名称
    :param details: 操作详情（字典）
    :param status: 操作状态（success/failed）
    """
    try:
        cur = db_connection.cursor()
        
        ip = request.remote_addr if request else '0.0.0.0'
        user_agent = request.user_agent.string if request and request.user_agent else 'Unknown'
        details_json = json.dumps(details, ensure_ascii=False) if details else None
        
        cur.execute("""
            INSERT INTO system_logs (user_id, action, module, details, ip, user_agent, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (user_id, action, module, details_json, ip, user_agent, status))
        
        db_connection.commit()
        cur.close()
        
        return True
    except Exception as e:
        error_logger.error(f"数据库日志记录失败: {str(e)}")
        return False