"""
任务相关API路由
"""
from flask import Blueprint, request, jsonify
from app import mysql
from app.utils.auth import verify_token
from functools import wraps


def _normalize_deadline(deadline_val):
    """将前端 datetime-local 格式转为 MySQL DATETIME 格式"""
    if not deadline_val:
        return deadline_val
    if isinstance(deadline_val, str) and 'T' in deadline_val:
        s = deadline_val.replace('T', ' ')[:19]
        if len(s) == 16:
            s += ':00'
        return s
    return deadline_val


# 创建蓝图
tasks_bp = Blueprint('tasks', __name__)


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


def admin_required(f):
    """管理员权限装饰器"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        user_info = kwargs.get('user_info')
        if user_info.get('role') != 'admin':
            return jsonify({'code': 403, 'msg': '权限不足，需要管理员权限'}), 403
        return f(*args, **kwargs)
    return decorated_function


# ============================================
# 任务发布相关接口（管理员）
# ============================================

@tasks_bp.route('/publish', methods=['POST'])
@admin_required
def publish_task(user_info):
    """
    发布任务
    支持自动分发和手动分发
    """
    try:
        data = request.get_json()
        title = data.get('title')
        description = data.get('description', '')
        task_type = data.get('task_type')
        industry = data.get('industry', '')
        priority = data.get('priority', 'medium')
        deadline = data.get('deadline')
        template_id = data.get('template_id')
        
        # 分发方式：auto（自动）或 manual（手动）
        assign_mode = data.get('assign_mode', 'manual')  # auto, manual
        assigned_to = data.get('assigned_to')  # 专家ID（手动分发）
        team_id = data.get('team_id')  # 团队ID（手动分发）
        
        # 自动分发参数
        research_field = data.get('research_field', '')  # 研究领域（自动分发）
        max_load = data.get('max_load', 5)  # 最大负荷（自动分发）
        
        # 验证必填字段
        if not title or not task_type:
            return jsonify({'code': 400, 'msg': '任务标题和类型不能为空'}), 400
        
        cur = mysql.connection.cursor()
        publisher_id = user_info['user_id']
        
        # 自动分发逻辑
        if assign_mode == 'auto':
            # 根据研究领域和负荷选择专家
            assigned_to = None
            team_id = None
            
            if research_field:
                # 查询符合条件的专家（按负荷排序）
                cur.execute("""
                    SELECT u.id, u.level,
                        (SELECT COUNT(*) FROM tasks WHERE assigned_to = u.id AND status IN ('pending', 'assigned', 'in_progress')) as current_load
                    FROM users u
                    LEFT JOIN expert_info ei ON u.id = ei.user_id
                    WHERE u.role = 'expert' 
                        AND u.status = 'enabled'
                        AND (ei.research_field = %s OR ei.research_field LIKE %s)
                    ORDER BY current_load ASC, u.level DESC
                    LIMIT 1
                """, (research_field, f'%{research_field}%'))
                
                expert = cur.fetchone()
                if expert and expert['current_load'] < max_load:
                    assigned_to = expert['id']
        
        # 插入任务（截止时间转为 MySQL 格式）
        deadline_normalized = _normalize_deadline(deadline)
        cur.execute("""
            INSERT INTO tasks (
                title, description, task_type, industry, status,
                publisher_id, assigned_to, team_id, template_id,
                priority, deadline
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            title, description, task_type, industry,
            'assigned' if (assigned_to or team_id) else 'pending',
            publisher_id, assigned_to, team_id, template_id,
            priority, deadline_normalized
        ))
        
        task_id = cur.lastrowid
        
        # 处理附件（如果有）
        attachments = data.get('attachments', [])
        for attachment in attachments:
            cur.execute("""
                INSERT INTO task_attachments (task_id, file_name, file_url, file_size, file_type, uploader_id)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                task_id,
                attachment.get('file_name'),
                attachment.get('file_url'),
                attachment.get('file_size'),
                attachment.get('file_type'),
                publisher_id
            ))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '任务发布成功',
            'data': {
                'task_id': task_id,
                'assigned_to': assigned_to,
                'team_id': team_id
            }
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'发布任务失败：{str(e)}'}), 500


@tasks_bp.route('/list', methods=['GET'])
@login_required
def get_task_list(user_info):
    """
    获取任务列表
    支持分页、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        status = request.args.get('status', '')
        task_type = request.args.get('task_type', '')
        industry = request.args.get('industry', '')
        search = request.args.get('search', '').strip()
        
        # 角色相关筛选
        role = user_info.get('role')
        if role == 'expert':
            # 专家只能看到分配给自己的任务或作为协作者参与的任务
            assigned_to = user_info.get('user_id')
            where_conditions = ["(t.assigned_to = %s OR t.id IN (SELECT task_id FROM task_collaborators WHERE user_id = %s))"]
            params = [assigned_to, assigned_to]
        else:
            # 管理员可以看到所有任务
            where_conditions = []
            params = []
        
        # 添加其他筛选条件
        if status:
            where_conditions.append("t.status = %s")
            params.append(status)
        
        if task_type:
            where_conditions.append("t.task_type = %s")
            params.append(task_type)
        
        if industry:
            where_conditions.append("t.industry = %s")
            params.append(industry)
        
        if search:
            where_conditions.append("(t.title LIKE %s OR t.description LIKE %s)")
            search_pattern = f'%{search}%'
            params.extend([search_pattern, search_pattern])
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM tasks t WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                t.*,
                u1.username as publisher_name,
                u2.username as assigned_expert_name,
                tm.name as assigned_team_name,
                dt.name as template_name
            FROM tasks t
            LEFT JOIN users u1 ON t.publisher_id = u1.id
            LEFT JOIN users u2 ON t.assigned_to = u2.id
            LEFT JOIN teams tm ON t.team_id = tm.id
            LEFT JOIN decision_templates dt ON t.template_id = dt.id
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


@tasks_bp.route('/<int:task_id>', methods=['GET'])
@login_required
def get_task_detail(user_info, task_id):
    """
    获取任务详情
    """
    try:
        cur = mysql.connection.cursor()
        
        # 查询任务基本信息（包含模板文件信息）
        cur.execute("""
            SELECT 
                t.*,
                u1.username as publisher_name,
                u2.username as assigned_expert_name,
                tm.name as assigned_team_name,
                dt.name as template_name,
                dt.template_file_url as template_file_url
            FROM tasks t
            LEFT JOIN users u1 ON t.publisher_id = u1.id
            LEFT JOIN users u2 ON t.assigned_to = u2.id
            LEFT JOIN teams tm ON t.team_id = tm.id
            LEFT JOIN decision_templates dt ON t.template_id = dt.id
            WHERE t.id = %s
        """, (task_id,))
        task = cur.fetchone()
        
        if not task:
            return jsonify({'code': 404, 'msg': '任务不存在'}), 404
        
        # 权限检查：专家只能查看分配给自己的任务
        role = user_info.get('role')
        if role == 'expert':
            user_id = user_info.get('user_id')
            if task['assigned_to'] != user_id:
                # 检查是否是协作者
                cur.execute("SELECT id FROM task_collaborators WHERE task_id = %s AND user_id = %s", (task_id, user_id))
                if not cur.fetchone():
                    cur.close()
                    return jsonify({'code': 403, 'msg': '无权查看此任务'}), 403
        
        # 查询附件
        cur.execute("""
            SELECT ta.*, u.username as uploader_name
            FROM task_attachments ta
            LEFT JOIN users u ON ta.uploader_id = u.id
            WHERE ta.task_id = %s
            ORDER BY ta.upload_time DESC
        """, (task_id,))
        attachments = cur.fetchall()
        
        # 查询协作者
        cur.execute("""
            SELECT 
                tc.*,
                u.username, u.level,
                ei.real_name, ei.organization
            FROM task_collaborators tc
            LEFT JOIN users u ON tc.user_id = u.id
            LEFT JOIN expert_info ei ON tc.user_id = ei.user_id
            WHERE tc.task_id = %s
        """, (task_id,))
        collaborators = cur.fetchall()
        
        # 任务完成后查询关联决策（供管理员添加反馈）
        decision_info = None
        if task.get('status') == 'completed':
            cur.execute("""
                SELECT id, title, status
                FROM decisions
                WHERE task_id = %s
                ORDER BY create_time DESC
                LIMIT 1
            """, (task_id,))
            decision_info = cur.fetchone()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取任务详情成功',
            'data': {
                'task': task,
                'attachments': attachments,
                'collaborators': collaborators,
                'decision': decision_info
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取任务详情失败：{str(e)}'}), 500


@tasks_bp.route('/<int:task_id>', methods=['PUT'])
@admin_required
def update_task(user_info, task_id):
    """
    更新任务信息（管理员）
    """
    try:
        data = request.get_json()
        cur = mysql.connection.cursor()
        
        # 检查任务是否存在
        cur.execute("SELECT id FROM tasks WHERE id = %s", (task_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '任务不存在'}), 404
        
        # 构建更新字段
        update_fields = []
        params = []
        
        if 'title' in data:
            update_fields.append("title = %s")
            params.append(data['title'])
        
        if 'description' in data:
            update_fields.append("description = %s")
            params.append(data['description'])
        
        if 'task_type' in data:
            update_fields.append("task_type = %s")
            params.append(data['task_type'])
        
        if 'industry' in data:
            update_fields.append("industry = %s")
            params.append(data['industry'])
        
        if 'priority' in data:
            update_fields.append("priority = %s")
            params.append(data['priority'])
        
        if 'deadline' in data:
            update_fields.append("deadline = %s")
            params.append(_normalize_deadline(data['deadline']))
        
        if 'assigned_to' in data:
            update_fields.append("assigned_to = %s")
            params.append(data['assigned_to'])
            if data['assigned_to']:
                update_fields.append("status = 'assigned'")
        
        if 'team_id' in data:
            update_fields.append("team_id = %s")
            params.append(data['team_id'])
            if data['team_id']:
                update_fields.append("status = 'assigned'")
        
        if 'status' in data:
            update_fields.append("status = %s")
            params.append(data['status'])
        
        if not update_fields:
            cur.close()
            return jsonify({'code': 400, 'msg': '没有要更新的字段'}), 400
        
        params.append(task_id)
        update_sql = f"UPDATE tasks SET {', '.join(update_fields)} WHERE id = %s"
        cur.execute(update_sql, params)
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新任务成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'}), 500


@tasks_bp.route('/<int:task_id>/archive', methods=['POST'])
@admin_required
def archive_task(user_info, task_id):
    """
    归档任务（管理员）
    """
    try:
        cur = mysql.connection.cursor()
        
        cur.execute("UPDATE tasks SET status = 'archived', archive_time = NOW() WHERE id = %s", (task_id,))
        
        if cur.rowcount == 0:
            cur.close()
            return jsonify({'code': 404, 'msg': '任务不存在'}), 404
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '归档任务成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'归档失败：{str(e)}'}), 500


@tasks_bp.route('/<int:task_id>', methods=['DELETE'])
@admin_required
def delete_task(user_info, task_id):
    """
    删除任务（管理员）
    """
    try:
        cur = mysql.connection.cursor()
        
        # 检查任务状态
        cur.execute("SELECT status FROM tasks WHERE id = %s", (task_id,))
        task = cur.fetchone()
        
        if not task:
            cur.close()
            return jsonify({'code': 404, 'msg': '任务不存在'}), 404
        
        # 只有待分配或已取消的任务可以删除
        if task['status'] not in ['pending', 'cancelled']:
            cur.close()
            return jsonify({'code': 400, 'msg': '只能删除待分配或已取消的任务'}), 400
        
        cur.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '删除任务成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除失败：{str(e)}'}), 500
