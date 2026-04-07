from flask import Blueprint, request, jsonify
from app import mysql
from app.utils.auth import generate_jwt
import hashlib
import re
from datetime import datetime
from app.utils.logger import log_operation, log_error

# 创建蓝图（接口模块）
auth_bp = Blueprint('auth', __name__)

# 密码加密函数（SHA256加密）
def encrypt_password(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

# 健康检查接口（用于前端检查后端连接）
@auth_bp.route('/health', methods=['GET', 'OPTIONS'])
def health_check():
    """
    健康检查接口，用于前端检查后端连接状态
    """
    from datetime import datetime
    return jsonify({
        'code': 200,
        'msg': '后端服务正常',
        'data': {
            'status': 'ok',
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'service': 'expert_platform_backend'
        }
    }), 200


# 处理 OPTIONS 预检请求
@auth_bp.route('/login', methods=['OPTIONS'])
def login_options():
    """处理 CORS 预检请求"""
    response = jsonify({'code': 200, 'msg': 'OK'})
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Requested-With')
    response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
    response.headers.add('Access-Control-Max-Age', '3600')
    return response, 200

# 登录接口：POST请求，接收用户名和密码
@auth_bp.route('/login', methods=['POST'])
def login():
    # 获取前端传来的用户名和密码
    # 使用 force=True 强制解析 JSON，即使 Content-Type 不正确
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'code': 400, 'msg': f'请求格式错误：{str(e)}'}), 400
    
    if data is None:
        return jsonify({'code': 400, 'msg': '请求格式错误，请使用 JSON 格式'}), 400
    
    username = data.get('username')
    password = data.get('password')
    
    # 验证参数是否完整
    if not username or not password:
        return jsonify({'code': 400, 'msg': '用户名或密码不能为空'}), 400
    
    try:
        # 连接数据库，查询用户
        cur = mysql.connection.cursor()
        # 密码比对：数据库中存储的是加密后的密码，所以要先加密前端传来的密码
        encrypted_pwd = encrypt_password(password)
        cur.execute(
            "SELECT id, username, role, status FROM users WHERE username = %s AND password = %s",
            (username, encrypted_pwd)
        )
        user = cur.fetchone()
        cur.close()
        
        # 验证用户是否存在、账号是否启用
        if not user:
            # 完全跳过日志记录，避免任何可能的错误
            pass
                
            return jsonify({'code': 401, 'msg': '用户名或密码错误'}), 401
        
        # 获取用户信息（DictCursor返回字典格式）
        user_id = user.get('id') if isinstance(user, dict) else user[0]
        username = user.get('username') if isinstance(user, dict) else user[1]
        role = user.get('role') if isinstance(user, dict) else user[2]
        status = user.get('status') if isinstance(user, dict) else user[3]
        
        if status != 'enabled':
            return jsonify({'code': 403, 'msg': '账号已被禁用'}), 403
        
        # 生成JWT令牌（有效期1小时）
        token = generate_jwt(user_id=user_id, username=username, role=role)
        
        # 记录登录日志
        try:
            # 完全跳过日志记录，避免任何可能的错误
            pass
            
            # 完全跳过操作日志记录
            pass
        except Exception as e:
            # 忽略所有日志记录错误
            pass
        
        # 返回登录成功结果
        return jsonify({
            'code': 200,
            'msg': '登录成功',
            'data': {
                'token': token,
                'user_id': user_id,
                'username': username,
                'role': role
            }
        }), 200
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'登录失败：{str(e)}'}), 500


# 专家注册接口
@auth_bp.route('/register', methods=['POST'])
def register():
    """
    专家注册接口
    接收用户名、密码、邮箱等基本信息
    """
    try:
        data = request.get_json(force=True)
    except Exception as e:
        return jsonify({'code': 400, 'msg': f'请求格式错误：{str(e)}'}), 400
    
    if data is None:
        return jsonify({'code': 400, 'msg': '请求格式错误，请使用 JSON 格式'}), 400
    
    # 获取注册信息
    username = data.get('username', '').strip()
    password = data.get('password', '')
    email = data.get('email', '').strip()
    real_name = data.get('real_name', '').strip()
    phone = data.get('phone', '').strip()
    organization = data.get('organization', '').strip()
    
    # 验证必填字段
    if not username or not password:
        return jsonify({'code': 400, 'msg': '用户名和密码不能为空'}), 400
    
    # 验证用户名格式（字母、数字、下划线，2-20位）
    if not re.match(r'^[a-zA-Z0-9_]{2,20}$', username):
        return jsonify({'code': 400, 'msg': '用户名只能包含字母、数字和下划线，长度为2-20位'}), 400
    
    # 验证密码长度（6-32位）
    if len(password) < 6 or len(password) > 32:
        return jsonify({'code': 400, 'msg': '密码长度需在6-32位之间'}), 400
    
    # 验证邮箱格式
    if email and not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
        return jsonify({'code': 400, 'msg': '邮箱格式不正确'}), 400
    
    try:
        # 连接数据库
        cur = mysql.connection.cursor()
        
        # 检查用户名是否已存在
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cur.fetchone():
            cur.close()
            return jsonify({'code': 400, 'msg': '用户名已存在'}), 400
        
        # 检查邮箱是否已存在（如果提供）
        if email:
            cur.execute("SELECT id FROM expert_info WHERE email = %s", (email,))
            if cur.fetchone():
                cur.close()
                return jsonify({'code': 400, 'msg': '邮箱已被使用'}), 400
        
        # 加密密码
        encrypted_pwd = encrypt_password(password)
        
        # 插入用户记录
        cur.execute("""
            INSERT INTO users (username, password, role, status, qualification_status, create_time)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            username, 
            encrypted_pwd, 
            'expert',  # 角色为专家
            'enabled',  # 默认启用
            'pending',  # 资质状态默认为待审核
            datetime.now()
        ))
        
        # 获取新用户ID
        user_id = cur.lastrowid
        
        # 如果提供了专家信息，则插入专家信息表
        if real_name or email or phone or organization:
            cur.execute("""
                INSERT INTO expert_info (user_id, real_name, email, phone, organization)
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, real_name, email, phone, organization))
        
        # 提交事务
        mysql.connection.commit()
        cur.close()
        
        # 生成JWT令牌（有效期1小时）
        token = generate_jwt(user_id=user_id, username=username, role='expert')
        
        # 返回注册成功结果
        return jsonify({
            'code': 200,
            'msg': '注册成功',
            'data': {
                'token': token,
                'user_id': user_id,
                'username': username,
                'role': 'expert'
            }
        }), 200
        
    except Exception as e:
        # 回滚事务
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'注册失败：{str(e)}'}), 500
