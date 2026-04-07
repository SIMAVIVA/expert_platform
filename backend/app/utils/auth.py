"""
认证工具函数
"""
import jwt
from datetime import datetime, timedelta
from app.config import Config


def generate_jwt(user_id, username, role, expiration_hours=1):
    """
    生成JWT令牌
    
    Args:
        user_id: 用户ID
        username: 用户名
        role: 用户角色
        expiration_hours: 过期时间（小时），默认1小时
    
    Returns:
        str: JWT令牌
    """
    payload = {
        'user_id': user_id,
        'username': username,
        'role': role,
        'exp': datetime.utcnow() + timedelta(hours=expiration_hours),
        'iat': datetime.utcnow()
    }
    
    token = jwt.encode(
        payload,
        Config.JWT_SECRET_KEY,
        algorithm=Config.JWT_ALGORITHM
    )
    
    # jwt.encode在pyjwt 2.0+返回字符串，旧版本返回bytes
    if isinstance(token, bytes):
        return token.decode('utf-8')
    return token


def verify_jwt(token):
    """
    验证JWT令牌
    
    Args:
        token: JWT令牌字符串
    
    Returns:
        dict: 解码后的payload，如果验证失败返回None
    """
    try:
        payload = jwt.decode(
            token,
            Config.JWT_SECRET_KEY,
            algorithms=[Config.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def verify_token(token):
    """
    验证Token（verify_jwt的别名，保持向后兼容）
    支持 Bearer 前缀，自动剥离
    """
    if not token or not isinstance(token, str):
        return None
    token = token.strip()
    if token.upper().startswith('BEARER '):
        token = token[7:].strip()
    return verify_jwt(token)
