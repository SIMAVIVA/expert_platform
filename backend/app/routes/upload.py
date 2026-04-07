"""
文件上传相关路由
"""
from flask import Blueprint, request, jsonify, current_app
import os
import uuid
from werkzeug.utils import secure_filename
from app.utils.auth import verify_token
from functools import wraps

# 创建蓝图
upload_bp = Blueprint('upload', __name__)

# 允许的文件扩展名
ALLOWED_EXTENSIONS = {
    'image': {'png', 'jpg', 'jpeg', 'gif'},
    'document': {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx'},
    'all': {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt'}
}

def login_required(f):
    """登录验证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'code': 401, 'msg': '未授权'}), 401
        
        user_info = verify_token(token)
        if not user_info:
            return jsonify({'code': 401, 'msg': 'Token无效或已过期'}), 401
        
        kwargs['user_info'] = user_info
        return f(*args, **kwargs)
    return decorated_function


def allowed_file(filename, file_type='all'):
    """检查文件扩展名是否允许"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS.get(file_type, ALLOWED_EXTENSIONS['all'])


@upload_bp.route('/avatar', methods=['POST'])
@login_required
def upload_avatar(user_info):
    """
    上传用户头像
    """
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return jsonify({'code': 400, 'msg': '没有文件'}), 400
        
        file = request.files['file']
        
        # 检查文件是否为空
        if file.filename == '':
            return jsonify({'code': 400, 'msg': '没有选择文件'}), 400
        
        # 检查文件类型
        if not allowed_file(file.filename, 'image'):
            return jsonify({'code': 400, 'msg': '不支持的文件类型'}), 400
        
        # 创建安全的文件名
        filename = secure_filename(file.filename)
        # 生成唯一文件名
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        
        # 确保上传目录存在
        upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], 'avatars')
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)
        
        # 保存文件
        file_path = os.path.join(upload_folder, unique_filename)
        file.save(file_path)
        
        # 生成文件URL
        file_url = f"/uploads/avatars/{unique_filename}"
        
        # 更新用户头像
        from app import mysql
        user_id = user_info['user_id']
        
        # 检查是否已有专家信息
        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM expert_info WHERE user_id = %s", (user_id,))
        existing = cur.fetchone()
        
        if existing:
            # 更新头像
            cur.execute("UPDATE expert_info SET avatar_url = %s WHERE user_id = %s", (file_url, user_id))
        else:
            # 创建专家信息
            cur.execute("""
                INSERT INTO expert_info (user_id, avatar_url)
                VALUES (%s, %s)
            """, (user_id, file_url))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '头像上传成功',
            'data': {
                'file_url': file_url
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'上传失败：{str(e)}'}), 500


@upload_bp.route('/file', methods=['POST'])
@login_required
def upload_file(user_info):
    """
    上传通用文件
    支持模板文件（doc/docx）和决策文件（doc/docx/pdf）
    """
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return jsonify({'code': 400, 'msg': '没有文件'}), 400
        
        file = request.files['file']
        
        # 检查文件是否为空
        if file.filename == '':
            return jsonify({'code': 400, 'msg': '没有选择文件'}), 400
        
        # 检查文件类型
        file_type = request.form.get('type', 'all')
        category = request.form.get('category', 'general')
        
        # 根据类别限制文件类型
        if category == 'templates':
            # 模板文件只允许doc/docx
            if not allowed_file(file.filename, 'document') or not file.filename.lower().endswith(('.doc', '.docx')):
                return jsonify({'code': 400, 'msg': '模板文件只支持doc/docx格式'}), 400
        elif category == 'decisions':
            # 决策文件允许doc/docx/pdf
            if not allowed_file(file.filename, 'document') or not file.filename.lower().endswith(('.doc', '.docx', '.pdf')):
                return jsonify({'code': 400, 'msg': '决策文件只支持doc/docx/pdf格式'}), 400
        else:
            if not allowed_file(file.filename, file_type):
                return jsonify({'code': 400, 'msg': '不支持的文件类型'}), 400
        
        # 创建安全的文件名
        filename = secure_filename(file.filename)
        # 生成唯一文件名
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        
        # 确保上传目录存在
        upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], category)
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)
        
        # 保存文件
        file_path = os.path.join(upload_folder, unique_filename)
        file.save(file_path)
        
        # 生成文件URL
        file_url = f"/uploads/{category}/{unique_filename}"
        
        return jsonify({
            'code': 200,
            'msg': '文件上传成功',
            'data': {
                'file_name': filename,
                'file_url': file_url,
                'file_size': os.path.getsize(file_path),
                'file_type': file.content_type
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'上传失败：{str(e)}'}), 500


@upload_bp.route('/download/<path:file_path>', methods=['GET'])
@login_required
def download_file(user_info, file_path):
    """
    下载文件
    支持模板文件和决策文件下载
    """
    try:
        from flask import send_from_directory, abort
        
        # 安全检查：确保文件路径在uploads目录下
        if not file_path.startswith('uploads/'):
            return jsonify({'code': 400, 'msg': '无效的文件路径'}), 400
        
        # 移除uploads/前缀，获取相对路径
        relative_path = file_path.replace('uploads/', '', 1)
        
        # 获取上传目录
        upload_folder = current_app.config['UPLOAD_FOLDER']
        
        # 分离目录和文件名
        if '/' in relative_path:
            folder, filename = relative_path.rsplit('/', 1)
            file_dir = os.path.join(upload_folder, folder)
        else:
            file_dir = upload_folder
            filename = relative_path
        
        # 检查文件是否存在
        file_full_path = os.path.join(file_dir, filename)
        if not os.path.exists(file_full_path):
            return jsonify({'code': 404, 'msg': '文件不存在'}), 404
        
        # 发送文件
        return send_from_directory(file_dir, filename, as_attachment=True)
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'下载失败：{str(e)}'}), 500