"""
专家端API路由
"""
from flask import Blueprint, request, jsonify
from app import mysql
from app.utils.auth import verify_token
from functools import wraps

# 创建蓝图
expert_bp = Blueprint('expert', __name__)


def _clamp_percentage(value):
    """将采纳率限制在 0~100 区间，兼容 0~1 存储格式。"""
    if value is None:
        return 0
    try:
        num = float(value)
    except (TypeError, ValueError):
        return 0
    if 0 < num <= 1:
        num *= 100
    return round(max(0, min(100, num)), 2)


def expert_required(f):
    """专家权限装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'code': 401, 'msg': '未授权'}), 401
        
        user_info = verify_token(token)
        if not user_info:
            return jsonify({'code': 401, 'msg': 'Token无效或已过期'}), 401
        
        if user_info.get('role') != 'expert':
            return jsonify({'code': 403, 'msg': '权限不足，需要专家权限'}), 403
        
        # 将用户信息传递给路由函数
        kwargs['expert_info'] = user_info
        return f(*args, **kwargs)
    return decorated_function


# ============================================
# 任务处理相关接口
# ============================================

@expert_bp.route('/tasks', methods=['GET'])
@expert_required
def get_expert_tasks(expert_info):
    """
    获取专家的任务列表
    支持分页、状态筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        status = request.args.get('status', '')  # pending, in_progress, completed, rejected
        
        expert_id = expert_info['user_id']
        
        # 构建查询条件
        where_conditions = [
            "(t.assigned_to = %s OR t.id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))"
        ]
        params = [expert_id, expert_id]
        
        if status:
            where_conditions.append("t.status = %s")
            params.append(status)
        
        where_clause = " AND ".join(where_conditions)
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM tasks t WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                t.*,
                u.username as publisher_name,
                ei.real_name as publisher_real_name
            FROM tasks t
            LEFT JOIN users u ON t.publisher_id = u.id
            LEFT JOIN expert_info ei ON t.publisher_id = ei.user_id
            WHERE {where_clause}
            ORDER BY t.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        tasks = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取任务列表成功',
            'data': {
                'list': tasks,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取任务列表失败：{str(e)}'}), 500


@expert_bp.route('/tasks/<int:task_id>/accept', methods=['POST'])
@expert_required
def accept_task(expert_info, task_id):
    """
    接受任务
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查任务是否存在且分配给该专家
        cur.execute("""
            SELECT id, status, assigned_to
            FROM tasks
            WHERE id = %s AND (assigned_to = %s OR id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))
        """, (task_id, expert_id, expert_id))
        task = cur.fetchone()
        
        if not task:
            cur.close()
            return jsonify({'code': 404, 'msg': '任务不存在或无权访问'}), 404
        
        if task['status'] != 'assigned' and task['status'] != 'pending':
            cur.close()
            return jsonify({'code': 400, 'msg': '任务状态不允许接受'}), 400
        
        # 更新任务状态为进行中
        cur.execute("""
            UPDATE tasks
            SET status = 'in_progress', accept_time = NOW()
            WHERE id = %s
        """, (task_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '接受任务成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'接受任务失败：{str(e)}'}), 500


@expert_bp.route('/tasks/<int:task_id>/reject', methods=['POST'])
@expert_required
def reject_task(expert_info, task_id):
    """
    拒绝任务
    """
    try:
        data = request.get_json() or {}
        reject_reason = data.get('reject_reason', '')
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查任务是否存在且分配给该专家
        cur.execute("""
            SELECT id, status, assigned_to
            FROM tasks
            WHERE id = %s AND (assigned_to = %s OR id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))
        """, (task_id, expert_id, expert_id))
        task = cur.fetchone()
        
        if not task:
            cur.close()
            return jsonify({'code': 404, 'msg': '任务不存在或无权访问'}), 404
        
        if task['status'] not in ['assigned', 'pending']:
            cur.close()
            return jsonify({'code': 400, 'msg': '任务状态不允许拒绝'}), 400
        
        # 更新任务状态为已拒绝
        cur.execute("""
            UPDATE tasks
            SET status = 'rejected', reject_reason = %s, reject_time = NOW()
            WHERE id = %s
        """, (reject_reason, task_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '拒绝任务成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'拒绝任务失败：{str(e)}'}), 500


@expert_bp.route('/tasks/<int:task_id>/decision', methods=['POST'])
@expert_required
def submit_decision(expert_info, task_id):
    """
    提交决策方案
    """
    try:
        data = request.get_json()
        title = data.get('title')
        content = data.get('content')
        terms = data.get('terms', [])  # 决策词条列表
        
        if not title or not content:
            return jsonify({'code': 400, 'msg': '决策标题和内容不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查任务是否存在且分配给该专家
        cur.execute("""
            SELECT id, status, assigned_to
            FROM tasks
            WHERE id = %s AND (assigned_to = %s OR id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))
        """, (task_id, expert_id, expert_id))
        task = cur.fetchone()
        
        if not task:
            cur.close()
            return jsonify({'code': 404, 'msg': '任务不存在或无权访问'}), 404
        
        if task['status'] != 'in_progress':
            cur.close()
            return jsonify({'code': 400, 'msg': '任务状态不允许提交决策'}), 400
        
        # 获取决策文件信息
        decision_file_url = data.get('decision_file_url', '')
        decision_file_name = data.get('decision_file_name', '')
        
        # 创建决策
        cur.execute("""
            INSERT INTO decisions (task_id, title, content, decision_file_url, decision_file_name, status, creator_id)
            VALUES (%s, %s, %s, %s, %s, 'pending', %s)
        """, (task_id, title, content, decision_file_url, decision_file_name, expert_id))
        
        decision_id = cur.lastrowid
        
        # 添加决策词条
        for term in terms:
            cur.execute("""
                INSERT INTO decision_terms (decision_id, term_key, term_value, term_type)
                VALUES (%s, %s, %s, %s)
            """, (decision_id, term.get('key'), term.get('value'), term.get('type', '')))
        
        # 专家提交的附件存入任务附件表，管理员可在任务/决策详情中查看
        attachments = data.get('attachments', [])
        for att in attachments:
            cur.execute("""
                INSERT INTO task_attachments (task_id, file_name, file_url, file_size, file_type, uploader_id)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                task_id,
                att.get('file_name') or '未命名',
                att.get('file_url') or '',
                att.get('file_size') or 0,
                att.get('file_type') or '',
                expert_id
            ))
        
        # 更新任务状态为已完成
        cur.execute("""
            UPDATE tasks
            SET status = 'completed', completion_time = NOW()
            WHERE id = %s
        """, (task_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '提交决策方案成功',
            'data': {'decision_id': decision_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'提交决策失败：{str(e)}'}), 500


@expert_bp.route('/tasks/<int:task_id>/collaborators', methods=['POST'])
@expert_required
def invite_collaborator(expert_info, task_id):
    """
    邀请协作者
    """
    try:
        data = request.get_json()
        collaborator_id = data.get('collaborator_id')
        
        if not collaborator_id:
            return jsonify({'code': 400, 'msg': '协作者ID不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查任务是否存在且分配给该专家
        cur.execute("""
            SELECT id, assigned_to
            FROM tasks
            WHERE id = %s AND assigned_to = %s
        """, (task_id, expert_id))
        task = cur.fetchone()
        
        if not task:
            cur.close()
            return jsonify({'code': 404, 'msg': '任务不存在或无权操作'}), 404
        
        # 检查协作者是否存在且是专家
        cur.execute("SELECT id FROM users WHERE id = %s AND role = 'expert' AND status = 'enabled'", (collaborator_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 400, 'msg': '协作者不存在或不可用'}), 400
        
        # 添加协作者（使用ON DUPLICATE KEY UPDATE处理重复）
        cur.execute("""
            INSERT INTO task_collaborators (task_id, user_id, role, status)
            VALUES (%s, %s, 'collaborator', 'active')
            ON DUPLICATE KEY UPDATE status = 'active'
        """, (task_id, collaborator_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '邀请协作者成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'邀请协作者失败：{str(e)}'}), 500


# ============================================
# 个人信息相关接口
# ============================================

@expert_bp.route('/info', methods=['GET'])
@expert_required
def get_expert_info(expert_info):
    """
    获取专家个人信息
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 查询用户基本信息
        cur.execute("SELECT * FROM users WHERE id = %s", (expert_id,))
        user = cur.fetchone()
        
        # 查询专家详细信息
        cur.execute("SELECT * FROM expert_info WHERE user_id = %s", (expert_id,))
        expert_info_detail = cur.fetchone()
        
        # 查询资质材料
        cur.execute("""
            SELECT * FROM expert_qualifications
            WHERE user_id = %s
            ORDER BY create_time DESC
        """, (expert_id,))
        qualifications = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取专家信息成功',
            'data': {
                'user': user,
                'expert_info': expert_info_detail,
                'qualifications': qualifications,
                'has_info': expert_info_detail is not None
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取专家信息失败：{str(e)}'}), 500


@expert_bp.route('/info', methods=['POST', 'PUT'])
@expert_required
def update_expert_info(expert_info):
    """
    更新专家个人信息
    POST: 创建新的专家信息
    PUT: 更新已有的专家信息
    """
    try:
        data = request.get_json()
        expert_id = expert_info['user_id']
        
        cur = mysql.connection.cursor()
        
        # 检查是否已有专家信息
        cur.execute("SELECT id FROM expert_info WHERE user_id = %s", (expert_id,))
        existing = cur.fetchone()
        
        # 输出调试信息
        print(f"更新专家信息: user_id={expert_id}, method={request.method}, data={data}, existing={existing}")
        
        # 根据请求方法和现有数据决定操作
        # PUT方法要求已有数据，POST方法要求无数据
        if request.method == 'PUT' and not existing:
            return jsonify({'code': 400, 'msg': '没有找到专家信息，请先创建'}), 400
        
        if existing:
            # 更新专家信息
            update_fields = []
            params = []
            
            if 'real_name' in data:
                update_fields.append("real_name = %s")
                params.append(data['real_name'])
            if 'phone' in data:
                update_fields.append("phone = %s")
                params.append(data['phone'])
            if 'email' in data:
                update_fields.append("email = %s")
                params.append(data['email'])
            if 'organization' in data:
                update_fields.append("organization = %s")
                params.append(data['organization'])
            if 'position' in data:
                update_fields.append("position = %s")
                params.append(data['position'])
            if 'research_field' in data:
                update_fields.append("research_field = %s")
                params.append(data['research_field'])
            if 'bio' in data:
                update_fields.append("bio = %s")
                params.append(data['bio'])
            
            if update_fields:
                params.append(expert_id)
                update_sql = f"UPDATE expert_info SET {', '.join(update_fields)} WHERE user_id = %s"
                cur.execute(update_sql, params)
        else:
            # 创建专家信息
            cur.execute("""
                INSERT INTO expert_info (
                    user_id, real_name, phone, email, organization, position, research_field, bio
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                expert_id,
                data.get('real_name', ''),
                data.get('phone', ''),
                data.get('email', ''),
                data.get('organization', ''),
                data.get('position', ''),
                data.get('research_field', ''),
                data.get('bio', '')
            ))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新专家信息成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新专家信息失败：{str(e)}'}), 500


@expert_bp.route('/decisions', methods=['GET'])
@expert_required
def get_expert_decisions(expert_info):
    """
    获取专家的决策列表
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        status = request.args.get('status', '')
        
        # 构建查询条件
        where_conditions = ["d.creator_id = %s"]
        params = [expert_id]
        
        if status:
            where_conditions.append("d.status = %s")
            params.append(status)
        
        where_clause = " AND ".join(where_conditions)
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM decisions d WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                d.*,
                t.title as task_title
            FROM decisions d
            LEFT JOIN tasks t ON d.task_id = t.id
            WHERE {where_clause}
            ORDER BY d.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        decisions = cur.fetchall()
        for d in decisions:
            d['adoption_rate'] = _clamp_percentage(d.get('adoption_rate'))
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取决策列表成功',
            'data': {
                'list': decisions,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取决策列表失败：{str(e)}'}), 500


@expert_bp.route('/qualifications', methods=['POST'])
@expert_required
def upload_qualification(expert_info):
    """
    上传资质材料
    """
    try:
        data = request.get_json()
        # 支持两种字段名，优先使用新字段名
        material_name = data.get('name') or data.get('material_name')
        material_type = data.get('type') or data.get('material_type', '')
        file_url = data.get('file_url', '')
        file_size = data.get('file_size', 0)
        
        if not material_name:
            return jsonify({'code': 400, 'msg': '材料名称不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查表是否存在
        cur.execute("""
            SELECT COUNT(*) as count
            FROM information_schema.tables
            WHERE table_schema = DATABASE()
            AND table_name = 'expert_qualifications'
        """)
        table_exists = cur.fetchone()['count'] > 0
        
        if not table_exists:
            # 创建表
            cur.execute("""
                CREATE TABLE IF NOT EXISTS expert_qualifications (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    name VARCHAR(255) NOT NULL COMMENT '材料名称',
                    type VARCHAR(100) COMMENT '材料类型',
                    file_url VARCHAR(255) COMMENT '文件URL',
                    file_size INT DEFAULT 0 COMMENT '文件大小(字节)',
                    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending' COMMENT '审核状态',
                    review_comment TEXT COMMENT '审核意见',
                    review_time DATETIME COMMENT '审核时间',
                    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_user_id (user_id),
                    INDEX idx_status (status)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
        # 检查表结构，获取列名
        cur.execute("""
            SELECT COLUMN_NAME 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = DATABASE() 
            AND TABLE_NAME = 'expert_qualifications'
        """)
        columns = [col['COLUMN_NAME'] for col in cur.fetchall()]
        print(f"表结构列名: {columns}")
        
        # 根据实际表结构决定使用哪些字段名
        if 'material_name' in columns and 'material_type' in columns:
            # 使用 material_name 和 material_type 字段
            cur.execute("""
                INSERT INTO expert_qualifications (user_id, material_name, material_type, file_url, file_size, status)
                VALUES (%s, %s, %s, %s, %s, 'pending')
            """, (expert_id, material_name, material_type, file_url, file_size))
        elif 'name' in columns and 'type' in columns:
            # 使用 name 和 type 字段
            cur.execute("""
                INSERT INTO expert_qualifications (user_id, name, type, file_url, file_size, status)
                VALUES (%s, %s, %s, %s, %s, 'pending')
            """, (expert_id, material_name, material_type, file_url, file_size))
        else:
            # 如果表结构不符合预期，尝试创建表
            print("表结构不符合预期，尝试创建新表")
            cur.execute("DROP TABLE IF EXISTS expert_qualifications")
            cur.execute("""
                CREATE TABLE expert_qualifications (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    material_name VARCHAR(255) NOT NULL COMMENT '材料名称',
                    material_type VARCHAR(100) COMMENT '材料类型',
                    file_url VARCHAR(255) COMMENT '文件URL',
                    file_size INT DEFAULT 0 COMMENT '文件大小(字节)',
                    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending' COMMENT '审核状态',
                    review_comment TEXT COMMENT '审核意见',
                    review_time DATETIME COMMENT '审核时间',
                    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_user_id (user_id),
                    INDEX idx_status (status)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            # 插入数据
        cur.execute("""
            INSERT INTO expert_qualifications (user_id, material_name, material_type, file_url, file_size, status)
            VALUES (%s, %s, %s, %s, %s, 'pending')
        """, (expert_id, material_name, material_type, file_url, file_size))
        
        qualification_id = cur.lastrowid
        
        # 更新用户资质状态为待审核
        cur.execute("""
            UPDATE users
            SET qualification_status = 'pending'
            WHERE id = %s AND qualification_status != 'approved'
        """, (expert_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '上传资质材料成功',
            'data': {'qualification_id': qualification_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'上传失败：{str(e)}'}), 500


# ============================================
# 决策迭代相关接口
# ============================================

@expert_bp.route('/decisions/<int:decision_id>', methods=['GET'])
@expert_required
def get_expert_decision_detail(expert_info, decision_id):
    """
    获取专家决策详情（包含反馈）
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 查询决策基本信息
        cur.execute("""
            SELECT 
                d.*,
                t.title as task_title, t.description as task_description
            FROM decisions d
            LEFT JOIN tasks t ON d.task_id = t.id
            WHERE d.id = %s AND d.creator_id = %s
        """, (decision_id, expert_id))
        decision = cur.fetchone()
        
        if not decision:
            return jsonify({'code': 404, 'msg': '决策不存在或无权访问'}), 404
        
        # 查询决策词条
        cur.execute("""
            SELECT * FROM decision_terms
            WHERE decision_id = %s
            ORDER BY create_time ASC
        """, (decision_id,))
        terms = cur.fetchall()
        
        # 查询反馈列表
        cur.execute("""
            SELECT 
                df.*,
                u.username as feedbacker_name,
                ei.real_name as feedbacker_real_name
            FROM decision_feedback df
            LEFT JOIN users u ON df.feedbacker_id = u.id
            LEFT JOIN expert_info ei ON df.feedbacker_id = ei.user_id
            WHERE df.decision_id = %s
            ORDER BY df.create_time DESC
        """, (decision_id,))
        feedbacks = cur.fetchall()
        decision['adoption_rate'] = _clamp_percentage(decision.get('adoption_rate'))
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取决策详情成功',
            'data': {
                'decision': decision,
                'terms': terms,
                'feedbacks': feedbacks
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取决策详情失败：{str(e)}'}), 500


@expert_bp.route('/decisions/<int:decision_id>/feedback', methods=['POST'])
@expert_required
def reply_feedback(expert_info, decision_id):
    """
    回复决策反馈
    """
    try:
        data = request.get_json()
        feedback_id = data.get('feedback_id')
        reply_content = data.get('reply_content', '').strip()
        
        if not feedback_id or not reply_content:
            return jsonify({'code': 400, 'msg': '反馈ID和回复内容不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查决策是否存在且是该专家创建的
        cur.execute("SELECT id FROM decisions WHERE id = %s AND creator_id = %s", (decision_id, expert_id))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '决策不存在或无权访问'}), 404
        
        # 检查反馈是否存在
        cur.execute("SELECT id FROM decision_feedback WHERE id = %s AND decision_id = %s", (feedback_id, decision_id))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '反馈不存在'}), 404
        
        # 更新反馈回复（注意：decision_feedback表可能没有reply_content字段，需要检查表结构）
        # 如果表结构不支持，可以考虑在决策表中添加回复字段或创建新表
        # 这里假设可以通过更新决策的review_comment字段来存储回复
        cur.execute("""
            UPDATE decision_feedback
            SET reply_content = %s, reply_time = NOW()
            WHERE id = %s AND decision_id = %s
        """, (reply_content, feedback_id, decision_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '回复成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'回复失败：{str(e)}'}), 500


@expert_bp.route('/decisions/<int:decision_id>/iterate', methods=['POST'])
@expert_required
def iterate_decision(expert_info, decision_id):
    """
    决策迭代（基于反馈创建新版本决策）
    """
    try:
        data = request.get_json()
        title = data.get('title')
        content = data.get('content')
        terms = data.get('terms', [])
        iteration_reason = data.get('iteration_reason', '')
        attachments = data.get('attachments', [])
        
        if not title or not content:
            return jsonify({'code': 400, 'msg': '决策标题和内容不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查原决策是否存在且是该专家创建的
        cur.execute("""
            SELECT id, task_id, version
            FROM decisions
            WHERE id = %s AND creator_id = %s
        """, (decision_id, expert_id))
        original_decision = cur.fetchone()
        
        if not original_decision:
            cur.close()
            return jsonify({'code': 404, 'msg': '决策不存在或无权访问'}), 404
        
        # 创建新版本决策
        new_version = original_decision['version'] + 1
        cur.execute("""
            INSERT INTO decisions (
                task_id, title, content, status, creator_id, 
                parent_decision_id, version
            )
            VALUES (%s, %s, %s, 'pending', %s, %s, %s)
        """, (
            original_decision['task_id'],
            title,
            content,
            expert_id,
            decision_id,
            new_version
        ))
        
        new_decision_id = cur.lastrowid
        
        # 添加决策词条
        for term in terms:
            cur.execute("""
                INSERT INTO decision_terms (decision_id, term_key, term_value, term_type)
                VALUES (%s, %s, %s, %s)
            """, (new_decision_id, term.get('key'), term.get('value'), term.get('type', '')))

        # 迭代时支持上传附件，统一存入任务附件表
        for att in attachments:
            cur.execute("""
                INSERT INTO task_attachments (task_id, file_name, file_url, file_size, file_type, uploader_id)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                original_decision['task_id'],
                att.get('file_name') or '未命名',
                att.get('file_url') or '',
                att.get('file_size') or 0,
                att.get('file_type') or '',
                expert_id
            ))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '决策迭代成功',
            'data': {
                'decision_id': new_decision_id,
                'version': new_version
            }
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'决策迭代失败：{str(e)}'}), 500


# ============================================
# 数据统计相关接口
# ============================================

@expert_bp.route('/statistics/trends', methods=['GET'])
@expert_required
def get_work_trends(expert_info):
    """
    获取工作参数趋势数据
    支持按天/按周/按月统计
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 获取查询参数
        time_dimension = request.args.get('dimension', 'day')  # day, week, month
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        
        # 构建时间条件
        date_condition = ""
        date_params = []
        if start_date and end_date:
            date_condition = " AND t.create_time BETWEEN %s AND %s"
            date_params = [start_date, end_date + ' 23:59:59']
        
        # 根据时间维度构建分组SQL
        if time_dimension == 'day':
            date_format = "DATE_FORMAT(t.create_time, '%%Y-%%m-%%d')"
            group_by = date_format
        elif time_dimension == 'week':
            date_format = "CONCAT(YEAR(t.create_time), '-W', LPAD(WEEK(t.create_time), 2, '0'))"
            group_by = date_format
        else:  # month
            date_format = "DATE_FORMAT(t.create_time, '%%Y-%%m')"
            group_by = date_format
        
        # 查询任务接收数量
        cur.execute(f"""
            SELECT 
                {date_format} as date_label,
                COUNT(*) as task_received
            FROM tasks t
            WHERE (t.assigned_to = %s OR t.id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))
            {date_condition}
            GROUP BY {group_by}
            ORDER BY date_label
        """, [expert_id, expert_id] + date_params)
        task_received = cur.fetchall()
        
        # 查询任务完成数量
        cur.execute(f"""
            SELECT 
                {date_format} as date_label,
                COUNT(*) as task_completed
            FROM tasks t
            WHERE (t.assigned_to = %s OR t.id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))
            AND t.status = 'completed'
            {date_condition}
            GROUP BY {group_by}
            ORDER BY date_label
        """, [expert_id, expert_id] + date_params)
        task_completed = cur.fetchall()
        
        # 查询决策提交数量
        cur.execute(f"""
            SELECT 
                {date_format.replace('t.create_time', 'd.create_time')} as date_label,
                COUNT(*) as decision_submitted
            FROM decisions d
            WHERE d.creator_id = %s
            {date_condition.replace('t.create_time', 'd.create_time')}
            GROUP BY {group_by.replace('t.create_time', 'd.create_time')}
            ORDER BY date_label
        """, [expert_id] + date_params)
        decision_submitted = cur.fetchall()
        
        cur.close()
        
        # 合并数据
        trends_data = {}
        for item in task_received:
            date = item['date_label']
            if date not in trends_data:
                trends_data[date] = {'date': date, 'task_received': 0, 'task_completed': 0, 'decision_submitted': 0}
            trends_data[date]['task_received'] = item['task_received']
        
        for item in task_completed:
            date = item['date_label']
            if date not in trends_data:
                trends_data[date] = {'date': date, 'task_received': 0, 'task_completed': 0, 'decision_submitted': 0}
            trends_data[date]['task_completed'] = item['task_completed']
        
        for item in decision_submitted:
            date = item['date_label']
            if date not in trends_data:
                trends_data[date] = {'date': date, 'task_received': 0, 'task_completed': 0, 'decision_submitted': 0}
            trends_data[date]['decision_submitted'] = item['decision_submitted']
        
        trends_list = sorted(trends_data.values(), key=lambda x: x['date'])
        
        return jsonify({
            'code': 200,
            'msg': '获取趋势数据成功',
            'data': trends_list
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取趋势数据失败：{str(e)}'}), 500


@expert_bp.route('/statistics/efficiency', methods=['GET'])
@expert_required
def get_task_efficiency(expert_info):
    """
    获取任务处理效率统计
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 获取查询参数
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        
        # 构建时间条件
        date_condition = ""
        date_params = []
        if start_date and end_date:
            date_condition = " AND t.create_time BETWEEN %s AND %s"
            date_params = [start_date, end_date + ' 23:59:59']
        
        # 查询任务统计
        cur.execute(f"""
            SELECT 
                COUNT(*) as total_tasks,
                SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) as completed_tasks,
                SUM(CASE WHEN t.status = 'rejected' THEN 1 ELSE 0 END) as rejected_tasks,
                AVG(t.response_time) as avg_response_time,
                AVG(CASE WHEN t.status = 'completed' THEN t.completion_time ELSE NULL END) as avg_completion_time
            FROM tasks t
            WHERE (t.assigned_to = %s OR t.id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))
            {date_condition}
        """, [expert_id, expert_id] + date_params)
        efficiency_stats = cur.fetchone()
        
        # 计算完成率和拒绝率
        total = efficiency_stats['total_tasks'] or 0
        completed = efficiency_stats['completed_tasks'] or 0
        rejected = efficiency_stats['rejected_tasks'] or 0
        
        completion_rate = (completed / total * 100) if total > 0 else 0
        rejection_rate = (rejected / total * 100) if total > 0 else 0
        
        # 查询历史对比数据（上一个时间段）
        historical_stats = None
        if start_date and end_date:
            try:
                from datetime import datetime, timedelta
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                end_dt = datetime.strptime(end_date, '%Y-%m-%d')
                period_days = (end_dt - start_dt).days
                
                hist_start = (start_dt - timedelta(days=period_days + 1)).strftime('%Y-%m-%d')
                hist_end = (start_dt - timedelta(days=1)).strftime('%Y-%m-%d')
                
                cur.execute(f"""
                    SELECT 
                        COUNT(*) as total_tasks,
                        SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) as completed_tasks,
                        AVG(t.response_time) as avg_response_time
                    FROM tasks t
                    WHERE (t.assigned_to = %s OR t.id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))
                    AND t.create_time BETWEEN %s AND %s
                """, [expert_id, expert_id, hist_start, hist_end + ' 23:59:59'])
                historical_stats = cur.fetchone()
            except Exception:
                pass
        
        cur.close()
        
        result = {
            'total_tasks': total,
            'completed_tasks': completed,
            'rejected_tasks': rejected,
            'completion_rate': round(completion_rate, 2),
            'rejection_rate': round(rejection_rate, 2),
            'avg_response_time': round(efficiency_stats['avg_response_time'] or 0, 2),
            'avg_completion_time': round(efficiency_stats['avg_completion_time'] or 0, 2)
        }
        
        if historical_stats:
            hist_total = historical_stats['total_tasks'] or 0
            hist_completed = historical_stats['completed_tasks'] or 0
            hist_avg_response = historical_stats['avg_response_time'] or 0
            
            result['historical'] = {
                'total_tasks': hist_total,
                'completed_tasks': hist_completed,
                'completion_rate': round((hist_completed / hist_total * 100) if hist_total > 0 else 0, 2),
                'avg_response_time': round(hist_avg_response, 2)
            }
        
        return jsonify({
            'code': 200,
            'msg': '获取效率统计成功',
            'data': result
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取效率统计失败：{str(e)}'}), 500


@expert_bp.route('/statistics/decisions', methods=['GET'])
@expert_required
def get_decision_comparison(expert_info):
    """
    获取决策效果对比数据
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 获取查询参数
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        decision_ids = request.args.get('decision_ids', '').strip()  # 逗号分隔的决策ID列表
        
        # 构建时间条件
        date_condition = ""
        date_params = []
        if start_date and end_date:
            date_condition = " AND d.create_time BETWEEN %s AND %s"
            date_params = [start_date, end_date + ' 23:59:59']
        
        # 构建决策ID条件
        id_condition = ""
        if decision_ids:
            ids = [int(id.strip()) for id in decision_ids.split(',') if id.strip().isdigit()]
            if ids:
                id_condition = " AND d.id IN (" + ",".join(['%s'] * len(ids)) + ")"
                date_params = ids + date_params
        
        # 查询决策数据（使用预聚合子查询，兼容 ONLY_FULL_GROUP_BY）
        cur.execute(f"""
            SELECT
                d.id,
                d.title,
                d.create_time,
                (
                    SELECT COUNT(*)
                    FROM decisions d_child
                    WHERE d_child.parent_decision_id = d.id
                ) AS iteration_count,
                d.effect_index,
                COALESCE(fb.avg_feedback_rating, 0) AS avg_feedback_rating,
                COALESCE(fb.feedback_count, 0) AS feedback_count
            FROM decisions d
            LEFT JOIN (
                SELECT
                    decision_id,
                    AVG(effect_rating) AS avg_feedback_rating,
                    COUNT(*) AS feedback_count
                FROM decision_feedback
                GROUP BY decision_id
            ) fb ON fb.decision_id = d.id
            WHERE d.creator_id = %s
            {id_condition}
            {date_condition}
            ORDER BY d.create_time DESC
            LIMIT 50
        """, [expert_id] + date_params)
        decisions = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取决策对比数据成功',
            'data': decisions
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取决策对比数据失败：{str(e)}'}), 500


@expert_bp.route('/statistics/export', methods=['POST'])
@expert_required
def export_statistics(expert_info):
    """
    导出统计数据
    """
    try:
        data = request.get_json(force=True) or {}
        export_type = data.get('type', 'trends')  # trends, efficiency, decisions
        filters = data.get('filters', {})
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        import csv
        import io
        from datetime import datetime
        
        output = io.StringIO()
        
        if export_type == 'trends':
            # 导出趋势数据
            time_dimension = filters.get('dimension', 'day')
            start_date = filters.get('start_date', '')
            end_date = filters.get('end_date', '')
            
            date_condition = ""
            date_params = []
            if start_date and end_date:
                date_condition = " AND t.create_time BETWEEN %s AND %s"
                date_params = [start_date, end_date + ' 23:59:59']
            
            if time_dimension == 'day':
                date_format = "DATE_FORMAT(t.create_time, '%%Y-%%m-%%d')"
                group_by = "DATE(t.create_time)"
            elif time_dimension == 'week':
                date_format = "CONCAT(YEAR(t.create_time), '-W', LPAD(WEEK(t.create_time), 2, '0'))"
                group_by = "YEARWEEK(t.create_time)"
            else:
                date_format = "DATE_FORMAT(t.create_time, '%%Y-%%m')"
                group_by = "DATE_FORMAT(t.create_time, '%%Y-%%m')"
            
            cur.execute(f"""
                SELECT 
                    {date_format} as date_label,
                    COUNT(*) as task_received,
                    SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) as task_completed,
                    (SELECT COUNT(*) FROM decisions d WHERE d.creator_id = %s AND {date_format.replace('t.create_time', 'd.create_time')} = {date_format}) as decision_submitted
                FROM tasks t
                WHERE (t.assigned_to = %s OR t.id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))
                {date_condition}
                GROUP BY {group_by}
                ORDER BY date_label
            """, [expert_id, expert_id, expert_id] + date_params)
            
            rows = cur.fetchall()
            writer = csv.DictWriter(output, fieldnames=['日期', '任务接收数', '任务完成数', '决策提交数'])
            writer.writeheader()
            for row in rows:
                writer.writerow({
                    '日期': row['date_label'],
                    '任务接收数': row['task_received'],
                    '任务完成数': row['task_completed'],
                    '决策提交数': row['decision_submitted']
                })
        
        elif export_type == 'efficiency':
            # 导出效率数据
            start_date = filters.get('start_date', '')
            end_date = filters.get('end_date', '')
            
            date_condition = ""
            date_params = []
            if start_date and end_date:
                date_condition = " AND t.create_time BETWEEN %s AND %s"
                date_params = [start_date, end_date + ' 23:59:59']
            
            cur.execute(f"""
                SELECT 
                    t.id,
                    t.title,
                    t.status,
                    t.response_time,
                    t.completion_time,
                    t.create_time
                FROM tasks t
                WHERE (t.assigned_to = %s OR t.id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))
                {date_condition}
                ORDER BY t.create_time DESC
            """, [expert_id, expert_id] + date_params)
            
            rows = cur.fetchall()
            writer = csv.DictWriter(output, fieldnames=['任务ID', '任务标题', '状态', '响应时间(小时)', '完成时间(小时)', '创建时间'])
            writer.writeheader()
            for row in rows:
                writer.writerow({
                    '任务ID': row['id'],
                    '任务标题': row['title'],
                    '状态': row['status'],
                    '响应时间(小时)': row['response_time'] or 0,
                    '完成时间(小时)': row['completion_time'] or 0,
                    '创建时间': row['create_time'].strftime('%Y-%m-%d %H:%M:%S') if row['create_time'] else ''
                })
        
        else:  # decisions
            # 导出决策对比数据
            start_date = filters.get('start_date', '')
            end_date = filters.get('end_date', '')
            
            date_condition = ""
            date_params = []
            if start_date and end_date:
                date_condition = " AND d.create_time BETWEEN %s AND %s"
                date_params = [start_date, end_date + ' 23:59:59']
            
            cur.execute(f"""
                SELECT
                    d.id,
                    d.title,
                    (
                        SELECT COUNT(*)
                        FROM decisions d_child
                        WHERE d_child.parent_decision_id = d.id
                    ) AS iteration_count,
                    d.effect_index,
                    COALESCE(fb.avg_feedback_rating, 0) AS avg_feedback_rating,
                    COALESCE(fb.feedback_count, 0) AS feedback_count,
                    d.create_time
                FROM decisions d
                LEFT JOIN (
                    SELECT
                        decision_id,
                        AVG(effect_rating) AS avg_feedback_rating,
                        COUNT(*) AS feedback_count
                    FROM decision_feedback
                    GROUP BY decision_id
                ) fb ON fb.decision_id = d.id
                WHERE d.creator_id = %s
                {date_condition}
                ORDER BY d.create_time DESC
            """, [expert_id] + date_params)
            
            rows = cur.fetchall()
            writer = csv.DictWriter(output, fieldnames=['决策ID', '决策标题', '迭代次数', '效果指数', '平均反馈评分', '反馈数量', '创建时间'])
            writer.writeheader()
            for row in rows:
                writer.writerow({
                    '决策ID': row['id'],
                    '决策标题': row['title'],
                    '迭代次数': int(row.get('iteration_count') or 0),
                    '效果指数': f"{row['effect_index'] or 0:.2f}",
                    '平均反馈评分': f"{row['avg_feedback_rating'] or 0:.2f}",
                    '反馈数量': row['feedback_count'],
                    '创建时间': row['create_time'].strftime('%Y-%m-%d %H:%M:%S') if row['create_time'] else ''
                })
        
        csv_content = output.getvalue()
        output.close()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '导出成功',
            'data': {
                'content': csv_content,
                'filename': f'expert_statistics_{export_type}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv',
                'format': 'csv'
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'导出失败：{str(e)}'}), 500


# ============================================
# 团队组建相关接口
# ============================================

@expert_bp.route('/teams', methods=['GET'])
@expert_required
def get_expert_teams(expert_info):
    """
    获取专家的团队列表
    支持分页、筛选
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        role = request.args.get('role', '')  # leader, member, all
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if role == 'leader':
            # 只查询作为负责人的团队
            where_conditions.append("t.leader_id = %s")
            params.append(expert_id)
        elif role == 'member':
            # 只查询作为成员的团队
            where_conditions.append("""
                t.id IN (SELECT team_id FROM team_members WHERE user_id = %s AND role = 'member')
            """)
            params.append(expert_id)
        else:
            # 查询所有相关团队（负责人或成员）
            where_conditions.append("""
                (t.leader_id = %s OR t.id IN (SELECT team_id FROM team_members WHERE user_id = %s))
            """)
            params.extend([expert_id, expert_id])
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM teams t WHERE {where_clause} AND t.status != 'deleted'"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                t.*,
                u.username as leader_username,
                ei.real_name as leader_name,
                (SELECT COUNT(*) FROM team_members WHERE team_id = t.id AND status = 'active') as member_count
            FROM teams t
            LEFT JOIN users u ON t.leader_id = u.id
            LEFT JOIN expert_info ei ON t.leader_id = ei.user_id
            WHERE {where_clause} AND t.status != 'deleted'
            ORDER BY t.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        teams = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取团队列表成功',
            'data': {
                'list': teams,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取团队列表失败：{str(e)}'}), 500


@expert_bp.route('/teams', methods=['POST'])
@expert_required
def create_team(expert_info):
    """
    创建团队
    """
    try:
        data = request.get_json(force=True) or {}
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        research_field = data.get('research_field', '').strip()
        
        if not name:
            return jsonify({'code': 400, 'msg': '团队名称不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 创建团队
        cur.execute("""
            INSERT INTO teams (name, description, leader_id, status, qualification_status)
            VALUES (%s, %s, %s, 'enabled', 'pending')
        """, (name, description, expert_id))
        
        team_id = cur.lastrowid
        
        # 添加创建者为负责人
        cur.execute("""
            INSERT INTO team_members (team_id, user_id, role, status)
            VALUES (%s, %s, 'leader', 'active')
        """, (team_id, expert_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '创建团队成功',
            'data': {'team_id': team_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'创建团队失败：{str(e)}'}), 500


@expert_bp.route('/teams/<int:team_id>', methods=['GET'])
@expert_required
def get_team_detail(expert_info, team_id):
    """
    获取团队详情
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 查询团队基本信息
        cur.execute("""
            SELECT 
                t.*,
                u.username as leader_username,
                ei.real_name as leader_name
            FROM teams t
            LEFT JOIN users u ON t.leader_id = u.id
            LEFT JOIN expert_info ei ON t.leader_id = ei.user_id
            WHERE t.id = %s AND t.status != 'deleted'
        """, (team_id,))
        team = cur.fetchone()
        
        if not team:
            return jsonify({'code': 404, 'msg': '团队不存在'}), 404
        
        # 检查权限（必须是团队成员）
        cur.execute("""
            SELECT role FROM team_members
            WHERE team_id = %s AND user_id = %s AND status = 'active'
        """, (team_id, expert_id))
        member = cur.fetchone()
        
        if not member:
            return jsonify({'code': 403, 'msg': '无权查看该团队'}), 403
        
        # 查询团队成员
        cur.execute("""
            SELECT 
                tm.*,
                u.username, u.status as user_status, u.level,
                ei.real_name, ei.organization, ei.position, ei.research_field
            FROM team_members tm
            LEFT JOIN users u ON tm.user_id = u.id
            LEFT JOIN expert_info ei ON tm.user_id = ei.user_id
            WHERE tm.team_id = %s AND tm.status = 'active'
            ORDER BY tm.role DESC, tm.join_time ASC
        """, (team_id,))
        members = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取团队详情成功',
            'data': {
                'team': team,
                'members': members,
                'is_leader': member['role'] == 'leader'
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取团队详情失败：{str(e)}'}), 500


@expert_bp.route('/teams/<int:team_id>', methods=['PUT'])
@expert_required
def update_team(expert_info, team_id):
    """
    修改团队信息
    只有负责人可以修改
    """
    try:
        data = request.get_json(force=True) or {}
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        leader_id = data.get('leader_id')
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查是否是负责人
        cur.execute("""
            SELECT role FROM team_members
            WHERE team_id = %s AND user_id = %s AND role = 'leader' AND status = 'active'
        """, (team_id, expert_id))
        member = cur.fetchone()
        
        if not member:
            return jsonify({'code': 403, 'msg': '只有负责人可以修改团队信息'}), 403
        
        # 构建更新字段
        update_fields = []
        params = []
        
        if name:
            update_fields.append("name = %s")
            params.append(name)
        
        if description is not None:
            update_fields.append("description = %s")
            params.append(description)
        
        if leader_id and leader_id != expert_id:
            # 检查新负责人是否是团队成员
            cur.execute("""
                SELECT user_id FROM team_members
                WHERE team_id = %s AND user_id = %s AND status = 'active'
            """, (team_id, leader_id))
            if not cur.fetchone():
                cur.close()
                return jsonify({'code': 400, 'msg': '新负责人必须是团队成员'}), 400
            
            # 更新负责人
            update_fields.append("leader_id = %s")
            params.append(leader_id)
            
            # 更新成员角色
            cur.execute("""
                UPDATE team_members SET role = 'member'
                WHERE team_id = %s AND role = 'leader'
            """, (team_id,))
            cur.execute("""
                UPDATE team_members SET role = 'leader'
                WHERE team_id = %s AND user_id = %s
            """, (team_id, leader_id))
        
        if not update_fields:
            cur.close()
            return jsonify({'code': 400, 'msg': '没有需要更新的字段'}), 400
        
        params.append(team_id)
        sql = f"UPDATE teams SET {', '.join(update_fields)} WHERE id = %s"
        cur.execute(sql, params)
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '修改团队信息成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'修改团队信息失败：{str(e)}'}), 500


@expert_bp.route('/teams/<int:team_id>', methods=['DELETE'])
@expert_required
def delete_team(expert_info, team_id):
    """
    删除团队
    只有负责人可以删除
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查是否是负责人
        cur.execute("""
            SELECT role FROM team_members
            WHERE team_id = %s AND user_id = %s AND role = 'leader' AND status = 'active'
        """, (team_id, expert_id))
        member = cur.fetchone()
        
        if not member:
            return jsonify({'code': 403, 'msg': '只有负责人可以删除团队'}), 403
        
        # 软删除团队
        cur.execute("UPDATE teams SET status = 'deleted' WHERE id = %s", (team_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '删除团队成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除团队失败：{str(e)}'}), 500


@expert_bp.route('/teams/<int:team_id>/members', methods=['GET'])
@expert_required
def get_team_members(expert_info, team_id):
    """
    获取团队成员列表
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查是否是团队成员
        cur.execute("""
            SELECT role FROM team_members
            WHERE team_id = %s AND user_id = %s AND status = 'active'
        """, (team_id, expert_id))
        member = cur.fetchone()
        
        if not member:
            return jsonify({'code': 403, 'msg': '无权查看该团队'}), 403
        
        # 查询团队成员
        cur.execute("""
            SELECT 
                tm.*,
                u.username, u.status as user_status, u.level,
                ei.real_name, ei.organization, ei.position, ei.research_field
            FROM team_members tm
            LEFT JOIN users u ON tm.user_id = u.id
            LEFT JOIN expert_info ei ON tm.user_id = ei.user_id
            WHERE tm.team_id = %s AND tm.status = 'active'
            ORDER BY tm.role DESC, tm.join_time ASC
        """, (team_id,))
        members = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取成员列表成功',
            'data': members
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取成员列表失败：{str(e)}'}), 500


@expert_bp.route('/teams/<int:team_id>/members', methods=['POST'])
@expert_required
def add_team_member(expert_info, team_id):
    """
    添加团队成员
    只有负责人可以添加成员
    """
    try:
        data = request.get_json(force=True) or {}
        user_id = data.get('user_id')
        username = data.get('username', '').strip()
        
        if not user_id and not username:
            return jsonify({'code': 400, 'msg': '用户ID或用户名不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查是否是负责人
        cur.execute("""
            SELECT role FROM team_members
            WHERE team_id = %s AND user_id = %s AND role = 'leader' AND status = 'active'
        """, (team_id, expert_id))
        member = cur.fetchone()
        
        if not member:
            return jsonify({'code': 403, 'msg': '只有负责人可以添加成员'}), 403
        
        # 如果提供了用户名，查找用户ID
        if username and not user_id:
            cur.execute("""
                SELECT id FROM users WHERE username = %s AND role = 'expert' AND status = 'enabled'
            """, (username,))
            user = cur.fetchone()
            if not user:
                cur.close()
                return jsonify({'code': 404, 'msg': '用户不存在或不可用'}), 404
            user_id = user['id']
        
        # 检查用户是否是专家
        cur.execute("SELECT id FROM users WHERE id = %s AND role = 'expert' AND status = 'enabled'", (user_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 400, 'msg': '用户必须是启用的专家'}), 400
        
        # 检查是否已经是成员
        cur.execute("""
            SELECT id FROM team_members
            WHERE team_id = %s AND user_id = %s
        """, (team_id, user_id))
        if cur.fetchone():
            cur.close()
            return jsonify({'code': 400, 'msg': '该用户已经是团队成员'}), 400
        
        # 添加成员
        cur.execute("""
            INSERT INTO team_members (team_id, user_id, role, status)
            VALUES (%s, %s, 'member', 'active')
        """, (team_id, user_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '添加成员成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'添加成员失败：{str(e)}'}), 500


@expert_bp.route('/teams/<int:team_id>/members/<int:member_id>', methods=['DELETE'])
@expert_required
def remove_team_member(expert_info, team_id, member_id):
    """
    删除团队成员
    负责人不能删除自己
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查是否是负责人
        cur.execute("""
            SELECT role FROM team_members
            WHERE team_id = %s AND user_id = %s AND role = 'leader' AND status = 'active'
        """, (team_id, expert_id))
        member = cur.fetchone()
        
        if not member:
            return jsonify({'code': 403, 'msg': '只有负责人可以删除成员'}), 403
        
        # 检查要删除的成员是否是负责人
        cur.execute("""
            SELECT role FROM team_members
            WHERE team_id = %s AND user_id = %s AND status = 'active'
        """, (team_id, member_id))
        target_member = cur.fetchone()
        
        if not target_member:
            return jsonify({'code': 404, 'msg': '成员不存在'}), 404
        
        if target_member['role'] == 'leader':
            return jsonify({'code': 400, 'msg': '不能删除负责人'}), 400
        
        # 删除成员（软删除）
        cur.execute("""
            UPDATE team_members SET status = 'inactive'
            WHERE team_id = %s AND user_id = %s
        """, (team_id, member_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '删除成员成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除成员失败：{str(e)}'}), 500


@expert_bp.route('/teams/<int:team_id>/qualifications', methods=['POST'])
@expert_required
def upload_team_qualification(expert_info, team_id):
    """
    上传团队资质材料
    只有负责人可以上传
    """
    try:
        # 检查文件上传
        if 'file' not in request.files:
            return jsonify({'code': 400, 'msg': '请选择文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'code': 400, 'msg': '请选择文件'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查是否是负责人
        cur.execute("""
            SELECT role FROM team_members
            WHERE team_id = %s AND user_id = %s AND role = 'leader' AND status = 'active'
        """, (team_id, expert_id))
        member = cur.fetchone()
        
        if not member:
            return jsonify({'code': 403, 'msg': '只有负责人可以上传资质材料'}), 403
        
        # 保存文件
        import os
        from werkzeug.utils import secure_filename
        from datetime import datetime
        
        upload_folder = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'uploads', 'team_qualifications')
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)
        
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{team_id}_{timestamp}_{filename}"
        filepath = os.path.join(upload_folder, filename)
        file.save(filepath)
        
        file_url = f"/uploads/team_qualifications/{filename}"
        
        # 更新团队资质文件
        cur.execute("""
            UPDATE teams 
            SET qualification_file_url = %s, qualification_status = 'pending'
            WHERE id = %s
        """, (file_url, team_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '上传资质材料成功',
            'data': {'file_url': file_url}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'上传资质材料失败：{str(e)}'}), 500


@expert_bp.route('/teams/search-experts', methods=['GET'])
@expert_required
def search_experts(expert_info):
    """
    搜索专家（用于添加团队成员）
    """
    try:
        search = request.args.get('search', '').strip()
        
        if not search:
            return jsonify({'code': 400, 'msg': '搜索关键词不能为空'}), 400
        
        cur = mysql.connection.cursor()
        
        # 搜索专家
        cur.execute("""
            SELECT 
                u.id, u.username, u.status, u.level,
                ei.real_name, ei.organization, ei.position, ei.research_field
            FROM users u
            LEFT JOIN expert_info ei ON u.id = ei.user_id
            WHERE u.role = 'expert' 
            AND u.status = 'enabled'
            AND (u.username LIKE %s OR ei.real_name LIKE %s)
            LIMIT 20
        """, (f'%{search}%', f'%{search}%'))
        experts = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '搜索成功',
            'data': experts
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'搜索失败：{str(e)}'}), 500


# ============================================
# 好友通信相关接口
# ============================================

@expert_bp.route('/friends', methods=['GET'])
@expert_required
def get_friends(expert_info):
    """
    获取好友列表
    支持搜索、筛选
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 获取查询参数
        search = request.args.get('search', '').strip()
        status = request.args.get('status', 'accepted')  # pending, accepted, blocked
        
        # 构建查询条件
        where_conditions = ["f.user_id = %s", "f.status = %s"]
        params = [expert_id, status]
        
        if search:
            where_conditions.append("(u.username LIKE %s OR ei.real_name LIKE %s)")
            search_pattern = f'%{search}%'
            params.extend([search_pattern, search_pattern])
        
        where_clause = " AND ".join(where_conditions)
        
        # 查询好友列表
        sql = f"""
            SELECT 
                f.*,
                u.id as friend_user_id,
                u.username as friend_username,
                u.status as friend_status,
                ei.real_name as friend_real_name,
                ei.organization as friend_organization,
                ei.position as friend_position
            FROM friendships f
            LEFT JOIN users u ON f.friend_id = u.id
            LEFT JOIN expert_info ei ON f.friend_id = ei.user_id
            WHERE {where_clause}
            ORDER BY f.update_time DESC
        """
        cur.execute(sql, params)
        friends = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取好友列表成功',
            'data': friends
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取好友列表失败：{str(e)}'}), 500


@expert_bp.route('/friends/requests', methods=['GET'])
@expert_required
def get_friend_requests(expert_info):
    """
    获取好友申请列表（收到的申请）
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 查询收到的申请（friend_id = expert_id 且 status = pending）
        cur.execute("""
            SELECT 
                f.*,
                u.id as requester_id,
                u.username as requester_username,
                ei.real_name as requester_real_name,
                ei.organization as requester_organization
            FROM friendships f
            LEFT JOIN users u ON f.user_id = u.id
            LEFT JOIN expert_info ei ON f.user_id = ei.user_id
            WHERE f.friend_id = %s AND f.status = 'pending'
            ORDER BY f.create_time DESC
        """, (expert_id,))
        requests = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取好友申请列表成功',
            'data': requests
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取好友申请列表失败：{str(e)}'}), 500


@expert_bp.route('/friends', methods=['POST'])
@expert_required
def add_friend(expert_info):
    """
    添加好友（发送好友申请）
    支持通过用户ID或用户名添加
    """
    try:
        data = request.get_json(force=True) or {}
        friend_id = data.get('friend_id')
        username = data.get('username', '').strip()
        
        if not friend_id and not username:
            return jsonify({'code': 400, 'msg': '用户ID或用户名不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 如果提供了用户名，查找用户ID
        if username and not friend_id:
            cur.execute("""
                SELECT id FROM users WHERE username = %s AND role = 'expert' AND status = 'enabled'
            """, (username,))
            user = cur.fetchone()
            if not user:
                cur.close()
                return jsonify({'code': 404, 'msg': '用户不存在或不可用'}), 404
            friend_id = user['id']
        
        # 不能添加自己
        if friend_id == expert_id:
            cur.close()
            return jsonify({'code': 400, 'msg': '不能添加自己为好友'}), 400
        
        # 检查是否已经是好友
        cur.execute("""
            SELECT id, status FROM friendships
            WHERE (user_id = %s AND friend_id = %s) OR (user_id = %s AND friend_id = %s)
        """, (expert_id, friend_id, friend_id, expert_id))
        existing = cur.fetchone()
        
        if existing:
            if existing['status'] == 'accepted':
                cur.close()
                return jsonify({'code': 400, 'msg': '已经是好友'}), 400
            elif existing['status'] == 'pending':
                cur.close()
                return jsonify({'code': 400, 'msg': '好友申请已发送，等待对方同意'}), 400
        
        # 发送好友申请
        cur.execute("""
            INSERT INTO friendships (user_id, friend_id, status)
            VALUES (%s, %s, 'pending')
        """, (expert_id, friend_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '好友申请已发送'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'添加好友失败：{str(e)}'}), 500


@expert_bp.route('/friends/<int:friendship_id>/accept', methods=['PUT'])
@expert_required
def accept_friend_request(expert_info, friendship_id):
    """
    同意好友申请
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查申请是否存在且是发给当前用户的
        cur.execute("""
            SELECT * FROM friendships
            WHERE id = %s AND friend_id = %s AND status = 'pending'
        """, (friendship_id, expert_id))
        friendship = cur.fetchone()
        
        if not friendship:
            cur.close()
            return jsonify({'code': 404, 'msg': '好友申请不存在'}), 404
        
        # 更新状态为已接受
        cur.execute("""
            UPDATE friendships SET status = 'accepted'
            WHERE id = %s
        """, (friendship_id,))
        
        # 创建反向好友关系（如果不存在）
        cur.execute("""
            INSERT INTO friendships (user_id, friend_id, status)
            VALUES (%s, %s, 'accepted')
            ON DUPLICATE KEY UPDATE status = 'accepted'
        """, (expert_id, friendship['user_id']))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '已同意好友申请'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'同意好友申请失败：{str(e)}'}), 500


@expert_bp.route('/friends/<int:friendship_id>/reject', methods=['PUT'])
@expert_required
def reject_friend_request(expert_info, friendship_id):
    """
    拒绝好友申请
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查申请是否存在且是发给当前用户的
        cur.execute("""
            SELECT * FROM friendships
            WHERE id = %s AND friend_id = %s AND status = 'pending'
        """, (friendship_id, expert_id))
        friendship = cur.fetchone()
        
        if not friendship:
            cur.close()
            return jsonify({'code': 404, 'msg': '好友申请不存在'}), 404
        
        # 删除申请
        cur.execute("DELETE FROM friendships WHERE id = %s", (friendship_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '已拒绝好友申请'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'拒绝好友申请失败：{str(e)}'}), 500


@expert_bp.route('/friends/<int:friend_id>', methods=['DELETE'])
@expert_required
def delete_friend(expert_info, friend_id):
    """
    删除好友（解除好友关系）
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 删除双向好友关系
        cur.execute("""
            DELETE FROM friendships
            WHERE (user_id = %s AND friend_id = %s) OR (user_id = %s AND friend_id = %s)
        """, (expert_id, friend_id, friend_id, expert_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '已删除好友'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除好友失败：{str(e)}'}), 500


@expert_bp.route('/chat/groups', methods=['GET'])
@expert_required
def get_chat_groups(expert_info):
    """
    获取聊天群组列表
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 查询用户所在的群组
        cur.execute("""
            SELECT 
                cg.*,
                u.username as creator_username,
                ei.real_name as creator_name,
                (SELECT COUNT(*) FROM chat_group_members WHERE group_id = cg.id) as member_count
            FROM chat_groups cg
            LEFT JOIN users u ON cg.creator_id = u.id
            LEFT JOIN expert_info ei ON cg.creator_id = ei.user_id
            WHERE cg.id IN (SELECT group_id FROM chat_group_members WHERE user_id = %s)
            ORDER BY cg.create_time DESC
        """, (expert_id,))
        groups = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取群组列表成功',
            'data': groups
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取群组列表失败：{str(e)}'}), 500


@expert_bp.route('/chat/groups', methods=['POST'])
@expert_required
def create_chat_group(expert_info):
    """
    创建聊天群组
    """
    try:
        data = request.get_json(force=True) or {}
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        member_ids = data.get('member_ids', [])  # 成员ID列表
        
        if not name:
            return jsonify({'code': 400, 'msg': '群组名称不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 创建群组
        cur.execute("""
            INSERT INTO chat_groups (name, description, creator_id)
            VALUES (%s, %s, %s)
        """, (name, description, expert_id))
        
        group_id = cur.lastrowid
        
        # 添加创建者为成员
        cur.execute("""
            INSERT INTO chat_group_members (group_id, user_id)
            VALUES (%s, %s)
        """, (group_id, expert_id))
        
        # 添加其他成员
        for member_id in member_ids:
            if member_id != expert_id:  # 不重复添加自己
                cur.execute("""
                    INSERT INTO chat_group_members (group_id, user_id)
                    VALUES (%s, %s)
                """, (group_id, member_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '创建群组成功',
            'data': {'group_id': group_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'创建群组失败：{str(e)}'}), 500


@expert_bp.route('/chat/groups/<int:group_id>/members', methods=['GET'])
@expert_required
def get_group_members(expert_info, group_id):
    """
    获取群组成员列表
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查是否是群组成员
        cur.execute("""
            SELECT id FROM chat_group_members
            WHERE group_id = %s AND user_id = %s
        """, (group_id, expert_id))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 403, 'msg': '无权查看该群组'}), 403
        
        # 查询成员列表
        cur.execute("""
            SELECT 
                cgm.*,
                u.username, u.status as user_status,
                ei.real_name, ei.organization, ei.position
            FROM chat_group_members cgm
            LEFT JOIN users u ON cgm.user_id = u.id
            LEFT JOIN expert_info ei ON cgm.user_id = ei.user_id
            WHERE cgm.group_id = %s
            ORDER BY cgm.join_time ASC
        """, (group_id,))
        members = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取成员列表成功',
            'data': members
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取成员列表失败：{str(e)}'}), 500


@expert_bp.route('/chat/messages', methods=['GET'])
@expert_required
def get_chat_messages(expert_info):
    """
    获取聊天消息
    支持私聊和群聊
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 获取查询参数
        friend_id = request.args.get('friend_id', '').strip()
        group_id = request.args.get('group_id', '').strip()
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        
        if not friend_id and not group_id:
            return jsonify({'code': 400, 'msg': 'friend_id或group_id不能为空'}), 400
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if group_id:
            # 群聊消息
            where_conditions.append("cm.group_id = %s")
            params.append(int(group_id))
            
            # 检查是否是群组成员
            cur.execute("""
                SELECT id FROM chat_group_members
                WHERE group_id = %s AND user_id = %s
            """, (int(group_id), expert_id))
            if not cur.fetchone():
                cur.close()
                return jsonify({'code': 403, 'msg': '无权查看该群组消息'}), 403
        else:
            # 私聊消息
            where_conditions.append("""
                ((cm.sender_id = %s AND cm.receiver_id = %s) OR (cm.sender_id = %s AND cm.receiver_id = %s))
            """)
            params.extend([expert_id, int(friend_id), int(friend_id), expert_id])
        
        where_clause = " AND ".join(where_conditions)
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM chat_messages cm WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询消息列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                cm.*,
                u.username as sender_username,
                ei.real_name as sender_real_name
            FROM chat_messages cm
            LEFT JOIN users u ON cm.sender_id = u.id
            LEFT JOIN expert_info ei ON cm.sender_id = ei.user_id
            WHERE {where_clause}
            ORDER BY cm.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        messages = cur.fetchall()
        
        # 标记消息为已读（仅私聊消息，群聊消息暂不标记）
        if friend_id:
            cur.execute("""
                UPDATE chat_messages
                SET is_read = 1
                WHERE sender_id = %s AND receiver_id = %s AND is_read = 0
            """, (int(friend_id), expert_id))
        # 群聊消息的已读标记需要单独的表来记录，当前暂不处理
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取消息列表成功',
            'data': {
                'list': messages,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取消息列表失败：{str(e)}'}), 500


@expert_bp.route('/chat/messages', methods=['POST'])
@expert_required
def send_message(expert_info):
    """
    发送消息
    支持私聊和群聊
    """
    try:
        data = request.get_json(force=True) or {}
        receiver_id = data.get('receiver_id')
        group_id = data.get('group_id')
        message_type = data.get('message_type', 'text')
        content = data.get('content', '').strip()
        file_url = data.get('file_url', '').strip()
        
        if not content and not file_url:
            return jsonify({'code': 400, 'msg': '消息内容不能为空'}), 400
        
        if not receiver_id and not group_id:
            return jsonify({'code': 400, 'msg': 'receiver_id或group_id不能为空'}), 400
        
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查权限
        if group_id:
            # 群聊：检查是否是群组成员
            cur.execute("""
                SELECT id FROM chat_group_members
                WHERE group_id = %s AND user_id = %s
            """, (group_id, expert_id))
            if not cur.fetchone():
                cur.close()
                return jsonify({'code': 403, 'msg': '无权在该群组发送消息'}), 403
        else:
            # 私聊：检查是否是好友
            cur.execute("""
                SELECT id FROM friendships
                WHERE ((user_id = %s AND friend_id = %s) OR (user_id = %s AND friend_id = %s))
                AND status = 'accepted'
            """, (expert_id, receiver_id, receiver_id, expert_id))
            if not cur.fetchone():
                cur.close()
                return jsonify({'code': 403, 'msg': '只能向好友发送消息'}), 403
        
        # 插入消息
        cur.execute("""
            INSERT INTO chat_messages (group_id, sender_id, receiver_id, message_type, content, file_url, is_read)
            VALUES (%s, %s, %s, %s, %s, %s, 0)
        """, (group_id, expert_id, receiver_id, message_type, content, file_url))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '发送消息成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'发送消息失败：{str(e)}'}), 500


@expert_bp.route('/chat/messages/<int:message_id>', methods=['DELETE'])
@expert_required
def delete_message(expert_info, message_id):
    """
    删除消息（仅限自己发送的消息，且2分钟内）
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 检查消息是否存在且是当前用户发送的
        cur.execute("""
            SELECT * FROM chat_messages
            WHERE id = %s AND sender_id = %s
            AND TIMESTAMPDIFF(MINUTE, create_time, NOW()) <= 2
        """, (message_id, expert_id))
        message = cur.fetchone()
        
        if not message:
            cur.close()
            return jsonify({'code': 404, 'msg': '消息不存在或已超过撤回时间（2分钟）'}), 404
        
        # 删除消息
        cur.execute("DELETE FROM chat_messages WHERE id = %s", (message_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '删除消息成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除消息失败：{str(e)}'}), 500


@expert_bp.route('/chat/unread-count', methods=['GET'])
@expert_required
def get_unread_count(expert_info):
    """
    获取未读消息数量
    """
    try:
        cur = mysql.connection.cursor()
        expert_id = expert_info['user_id']
        
        # 查询未读消息数量
        cur.execute("""
            SELECT COUNT(*) as total
            FROM chat_messages
            WHERE receiver_id = %s AND is_read = 0
        """, (expert_id,))
        unread_count = cur.fetchone()['total']
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取未读消息数量成功',
            'data': {'unread_count': unread_count}
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取未读消息数量失败：{str(e)}'}), 500


# ============================================
# 消息提醒相关接口
# ============================================

def _ensure_message_table(cur):
    """确保专家消息表存在"""
    cur.execute("""
        SELECT COUNT(*) AS cnt
        FROM information_schema.tables
        WHERE table_schema = DATABASE()
          AND table_name = 'expert_messages'
    """)
    exists = cur.fetchone()['cnt'] > 0
    if not exists:
        cur.execute("""
            CREATE TABLE expert_messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL COMMENT '接收人用户ID',
                type VARCHAR(50) NOT NULL DEFAULT 'system' COMMENT '消息类型',
                status ENUM('unread','read','deleted') DEFAULT 'unread' COMMENT '消息状态',
                title VARCHAR(255) DEFAULT NULL COMMENT '标题',
                content TEXT COMMENT '内容',
                related_type VARCHAR(50) DEFAULT NULL COMMENT '关联对象类型',
                related_id INT DEFAULT NULL COMMENT '关联对象ID',
                sender_id INT DEFAULT NULL COMMENT '发送人ID',
                sender_name VARCHAR(100) DEFAULT NULL COMMENT '发送人名称快照',
                extra JSON NULL COMMENT '额外数据',
                create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                read_time DATETIME NULL,
                INDEX idx_user_status (user_id, status),
                INDEX idx_type (type),
                INDEX idx_create_time (create_time)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)


def _sync_expert_messages_from_events(cur, user_id):
    """
    将真实业务事件同步到 expert_messages（幂等）
    当前覆盖：
    1) 私聊未读消息（chat_messages）
    2) 指派给当前专家的待处理任务（tasks）
    """
    # 1) 同步私聊未读消息 -> friend 类型
    cur.execute("""
        INSERT INTO expert_messages
            (user_id, type, status, title, content, related_type, related_id, sender_id, sender_name, create_time)
        SELECT
            %s AS user_id,
            'friend' AS type,
            'unread' AS status,
            CONCAT('来自', COALESCE(ei.real_name, u.username, '未知用户'), '的新消息') AS title,
            cm.content AS content,
            'chat_message' AS related_type,
            cm.id AS related_id,
            cm.sender_id AS sender_id,
            COALESCE(ei.real_name, u.username, '未知用户') AS sender_name,
            cm.create_time AS create_time
        FROM chat_messages cm
        LEFT JOIN users u ON cm.sender_id = u.id
        LEFT JOIN expert_info ei ON cm.sender_id = ei.user_id
        WHERE cm.receiver_id = %s
          AND cm.is_read = 0
          AND cm.content IS NOT NULL
          AND NOT EXISTS (
              SELECT 1
              FROM expert_messages em
              WHERE em.user_id = %s
                AND em.related_type = 'chat_message'
                AND em.related_id = cm.id
          )
    """, (user_id, user_id, user_id))

    # 2) 同步任务指派通知 -> task 类型（每个任务仅生成一条）
    cur.execute("""
        INSERT INTO expert_messages
            (user_id, type, status, title, content, related_type, related_id, sender_id, sender_name, create_time)
        SELECT
            %s AS user_id,
            'task' AS type,
            'unread' AS status,
            CONCAT('您有新的任务待处理：', t.title) AS title,
            COALESCE(t.description, '') AS content,
            'task' AS related_type,
            t.id AS related_id,
            t.publisher_id AS sender_id,
            COALESCE(ei_pub.real_name, u_pub.username, '系统') AS sender_name,
            t.create_time AS create_time
        FROM tasks t
        LEFT JOIN users u_pub ON t.publisher_id = u_pub.id
        LEFT JOIN expert_info ei_pub ON t.publisher_id = ei_pub.user_id
        WHERE t.assigned_to = %s
          AND t.status IN ('pending', 'assigned', 'in_progress')
          AND NOT EXISTS (
              SELECT 1
              FROM expert_messages em
              WHERE em.user_id = %s
                AND em.related_type = 'task'
                AND em.related_id = t.id
          )
    """, (user_id, user_id, user_id))

    # 3) 同步收到的好友申请 -> friend 类型
    cur.execute("""
        INSERT INTO expert_messages
            (user_id, type, status, title, content, related_type, related_id, sender_id, sender_name, create_time)
        SELECT
            %s AS user_id,
            'friend' AS type,
            'unread' AS status,
            CONCAT('收到新的好友申请：', COALESCE(ei_req.real_name, u_req.username, '未知用户')) AS title,
            COALESCE(
              CONCAT('来自 ', COALESCE(ei_req.real_name, u_req.username, '未知用户'), ' 的好友申请，待处理。'),
              '您有一条新的好友申请待处理。'
            ) AS content,
            'friend_request' AS related_type,
            f.id AS related_id,
            f.user_id AS sender_id,
            COALESCE(ei_req.real_name, u_req.username, '未知用户') AS sender_name,
            f.create_time AS create_time
        FROM friendships f
        LEFT JOIN users u_req ON f.user_id = u_req.id
        LEFT JOIN expert_info ei_req ON f.user_id = ei_req.user_id
        WHERE f.friend_id = %s
          AND f.status = 'pending'
          AND NOT EXISTS (
              SELECT 1
              FROM expert_messages em
              WHERE em.user_id = %s
                AND em.related_type = 'friend_request'
                AND em.related_id = f.id
          )
    """, (user_id, user_id, user_id))


@expert_bp.route('/messages', methods=['GET'])
@expert_required
def get_messages(expert_info):
    """
    获取消息提醒列表（支持筛选与分页）
    """
    try:
        cur = mysql.connection.cursor()
        _ensure_message_table(cur)

        user_id = expert_info['user_id']
        _sync_expert_messages_from_events(cur, user_id)
        mysql.connection.commit()

        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        msg_type = request.args.get('type', '').strip()
        status = request.args.get('status', '').strip()  # unread / read
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        search = request.args.get('search', '').strip()

        where_conditions = ["em.user_id = %s", "em.status <> 'deleted'"]
        params = [user_id]

        if msg_type:
            where_conditions.append("em.type = %s")
            params.append(msg_type)

        if status in ['unread', 'read']:
            where_conditions.append("em.status = %s")
            params.append(status)

        if start_date:
            where_conditions.append("em.create_time >= %s")
            params.append(start_date + " 00:00:00")

        if end_date:
            where_conditions.append("em.create_time <= %s")
            params.append(end_date + " 23:59:59")

        if search:
            where_conditions.append("(em.title LIKE %s OR em.content LIKE %s)")
            kw = f"%{search}%"
            params.extend([kw, kw])

        where_clause = " AND ".join(where_conditions)

        # 统计总数
        count_sql = f"SELECT COUNT(*) AS total FROM expert_messages em WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']

        # 列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT
                em.*,
                u.username AS sender_username,
                ei.real_name AS sender_real_name
            FROM expert_messages em
            LEFT JOIN users u ON em.sender_id = u.id
            LEFT JOIN expert_info ei ON em.sender_id = ei.user_id
            WHERE {where_clause}
            ORDER BY em.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        messages = cur.fetchall()
        cur.close()

        # 兼容前端字段
        for msg in messages:
            if 'sender_name' in msg and msg['sender_name']:
                msg['sender_name'] = msg['sender_name']
            else:
                msg['sender_name'] = msg.get('sender_real_name') or msg.get('sender_username') or ''

        return jsonify({
            'code': 200,
            'msg': '获取消息列表成功',
            'data': {
                'list': messages,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取消息列表失败：{str(e)}'}), 500


@expert_bp.route('/messages/<int:message_id>', methods=['GET'])
@expert_required
def get_message_detail(expert_info, message_id):
    """
    获取单条消息详情
    """
    try:
        cur = mysql.connection.cursor()
        _ensure_message_table(cur)

        user_id = expert_info['user_id']
        cur.execute("""
            SELECT em.*, u.username AS sender_username, ei.real_name AS sender_real_name
            FROM expert_messages em
            LEFT JOIN users u ON em.sender_id = u.id
            LEFT JOIN expert_info ei ON em.sender_id = ei.user_id
            WHERE em.id = %s AND em.user_id = %s AND em.status <> 'deleted'
        """, (message_id, user_id))
        msg = cur.fetchone()
        cur.close()

        if not msg:
            return jsonify({'code': 404, 'msg': '消息不存在'}), 404

        if 'sender_name' in msg and msg['sender_name']:
            msg['sender_name'] = msg['sender_name']
        else:
            msg['sender_name'] = msg.get('sender_real_name') or msg.get('sender_username') or ''

        return jsonify({'code': 200, 'msg': '获取消息详情成功', 'data': msg}), 200

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取消息详情失败：{str(e)}'}), 500


@expert_bp.route('/messages/mark-read', methods=['PUT'])
@expert_required
def mark_messages_read(expert_info):
    """
    批量标记消息为已读
    """
    try:
        data = request.get_json(force=True) or {}
        ids = data.get('message_ids') or []
        if not ids:
            return jsonify({'code': 400, 'msg': 'message_ids 不能为空'}), 400

        cur = mysql.connection.cursor()
        _ensure_message_table(cur)

        user_id = expert_info['user_id']
        placeholders = ",".join(["%s"] * len(ids))
        sql = f"""
            UPDATE expert_messages
            SET status = 'read', read_time = NOW()
            WHERE user_id = %s AND status = 'unread' AND id IN ({placeholders})
        """
        cur.execute(sql, [user_id] + ids)

        # 反向同步聊天消息已读状态（仅关联 chat_message 的提醒）
        cur.execute(f"""
            UPDATE chat_messages cm
            JOIN expert_messages em
              ON em.related_type = 'chat_message'
             AND em.related_id = cm.id
            SET cm.is_read = 1
            WHERE em.user_id = %s
              AND em.id IN ({placeholders})
        """, [user_id] + ids)
        mysql.connection.commit()
        cur.close()

        return jsonify({'code': 200, 'msg': '标记为已读成功'}), 200

    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'标记为已读失败：{str(e)}'}), 500


@expert_bp.route('/messages/mark-all-read', methods=['PUT'])
@expert_required
def mark_all_messages_read(expert_info):
    """
    将当前用户所有未读消息标记为已读
    """
    try:
        cur = mysql.connection.cursor()
        _ensure_message_table(cur)

        user_id = expert_info['user_id']
        # 先同步一次，避免“有未读聊天但提醒表为空”时全部已读不生效
        _sync_expert_messages_from_events(cur, user_id)

        cur.execute("""
            UPDATE expert_messages
            SET status = 'read', read_time = NOW()
            WHERE user_id = %s AND status = 'unread'
        """, (user_id,))

        # 同步聊天表未读 -> 已读
        cur.execute("""
            UPDATE chat_messages
            SET is_read = 1
            WHERE receiver_id = %s AND is_read = 0
        """, (user_id,))
        mysql.connection.commit()
        cur.close()

        return jsonify({'code': 200, 'msg': '全部标记为已读成功'}), 200

    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'全部标记为已读失败：{str(e)}'}), 500


@expert_bp.route('/messages', methods=['DELETE'])
@expert_required
def delete_messages_api(expert_info):
    """
    批量删除消息（软删除）
    """
    try:
        data = request.get_json(force=True) or {}
        ids = data.get('message_ids') or []
        if not ids:
            return jsonify({'code': 400, 'msg': 'message_ids 不能为空'}), 400

        cur = mysql.connection.cursor()
        _ensure_message_table(cur)

        user_id = expert_info['user_id']
        placeholders = ",".join(["%s"] * len(ids))
        sql = f"""
            UPDATE expert_messages
            SET status = 'deleted'
            WHERE user_id = %s AND id IN ({placeholders})
        """
        cur.execute(sql, [user_id] + ids)
        mysql.connection.commit()
        cur.close()

        return jsonify({'code': 200, 'msg': '删除消息成功'}), 200

    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除消息失败：{str(e)}'}), 500


@expert_bp.route('/messages/stats', methods=['GET'])
@expert_required
def get_message_stats(expert_info):
    """
    获取消息统计：总数、未读数、今日消息数
    """
    try:
        cur = mysql.connection.cursor()
        _ensure_message_table(cur)

        user_id = expert_info['user_id']
        _sync_expert_messages_from_events(cur, user_id)
        mysql.connection.commit()

        # 总数 & 未读
        cur.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'unread' THEN 1 ELSE 0 END) AS unread
            FROM expert_messages
            WHERE user_id = %s AND status <> 'deleted'
        """, (user_id,))
        row = cur.fetchone() or {}

        # 今日
        cur.execute("""
            SELECT COUNT(*) AS today
            FROM expert_messages
            WHERE user_id = %s
              AND status <> 'deleted'
              AND DATE(create_time) = CURDATE()
        """, (user_id,))
        today_row = cur.fetchone() or {}

        cur.close()

        return jsonify({
            'code': 200,
            'msg': '获取消息统计成功',
            'data': {
                'total': row.get('total', 0) or 0,
                'unread': row.get('unread', 0) or 0,
                'today': today_row.get('today', 0) or 0
            }
        }), 200

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取消息统计失败：{str(e)}'}), 500