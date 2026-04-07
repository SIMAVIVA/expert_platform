"""
管理员端API路由
"""
from flask import Blueprint, request, jsonify, send_file, after_this_request
from app import mysql
from app.utils.auth import verify_token
from functools import wraps
import os
import tempfile
import zipfile
from datetime import datetime

# 创建蓝图
admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """管理员权限装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'code': 401, 'msg': '未授权'}), 401
        
        user_info = verify_token(token)
        if not user_info:
            return jsonify({'code': 401, 'msg': 'Token无效或已过期'}), 401
        
        if user_info.get('role') != 'admin':
            return jsonify({'code': 403, 'msg': '权限不足，需要管理员权限'}), 403
        
        # 将用户信息传递给路由函数
        kwargs['admin_info'] = user_info
        return f(*args, **kwargs)
    return decorated_function


def _ensure_admin_notification_table(cur):
    """确保管理员通知表存在"""
    cur.execute("""
        SELECT COUNT(*) AS cnt
        FROM information_schema.tables
        WHERE table_schema = DATABASE()
          AND table_name = 'admin_notifications'
    """)
    row = cur.fetchone() or {}
    if row.get('cnt', 0) == 0:
        cur.execute("""
            CREATE TABLE admin_notifications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL COMMENT '管理员用户ID',
                notification_type VARCHAR(50) NOT NULL COMMENT '通知类型：task/decision/review/system/warning',
                title VARCHAR(255) NOT NULL COMMENT '通知标题',
                content TEXT COMMENT '通知内容',
                related_type VARCHAR(50) COMMENT '关联对象类型：task/decision/warning/request',
                related_id INT COMMENT '关联对象ID',
                status ENUM('unread','read','deleted') DEFAULT 'unread' COMMENT '状态',
                create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_notification_type (notification_type),
                INDEX idx_status (status),
                INDEX idx_create_time (create_time)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='管理员系统通知表'
        """)


# ============================================
# 专家管理相关接口
# ============================================

@admin_bp.route('/experts', methods=['GET'])
@admin_required
def get_experts(admin_info):
    """
    获取专家列表
    支持分页、搜索、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        status = request.args.get('status', '')  # enabled, disabled, resigned, deleted
        level = request.args.get('level', '')  # 1-5
        qualification_status = request.args.get('qualification_status', '')  # pending, approved, rejected
        
        # 构建查询条件
        where_conditions = ["u.role = 'expert'"]
        params = []
        
        if search:
            where_conditions.append("(u.username LIKE %s OR ei.real_name LIKE %s OR ei.organization LIKE %s)")
            search_pattern = f'%{search}%'
            params.extend([search_pattern, search_pattern, search_pattern])
        
        if status:
            where_conditions.append("u.status = %s")
            params.append(status)
        
        if level:
            where_conditions.append("u.level = %s")
            params.append(int(level))
        
        if qualification_status:
            where_conditions.append("u.qualification_status = %s")
            params.append(qualification_status)
        
        where_clause = " AND ".join(where_conditions)
        
        # 查询总数
        count_sql = f"""
            SELECT COUNT(*) as total
            FROM users u
            LEFT JOIN expert_info ei ON u.id = ei.user_id
            WHERE {where_clause}
        """
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                u.id, u.username, u.status, u.level, u.qualification_status,
                u.create_time, u.update_time,
                ei.real_name, ei.email, ei.organization, ei.position, 
                ei.research_field, ei.phone
            FROM users u
            LEFT JOIN expert_info ei ON u.id = ei.user_id
            WHERE {where_clause}
            ORDER BY u.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        experts = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取专家列表成功',
            'data': {
                'list': experts,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取专家列表失败：{str(e)}'}), 500


@admin_bp.route('/experts/<int:expert_id>', methods=['GET'])
@admin_required
def get_expert_detail(admin_info, expert_id):
    """
    获取专家详情
    """
    try:
        cur = mysql.connection.cursor()
        
        # 查询专家基本信息
        cur.execute("""
            SELECT u.*, ei.*
            FROM users u
            LEFT JOIN expert_info ei ON u.id = ei.user_id
            WHERE u.id = %s AND u.role = 'expert'
        """, (expert_id,))
        expert = cur.fetchone()
        
        if not expert:
            return jsonify({'code': 404, 'msg': '专家不存在'}), 404
        
        # 查询资质材料
        cur.execute("""
            SELECT * FROM expert_qualifications
            WHERE user_id = %s
            ORDER BY create_time DESC
        """, (expert_id,))
        qualifications = cur.fetchall()
        
        # 查询任务统计
        cur.execute("""
            SELECT 
                COUNT(*) as total_tasks,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_tasks,
                AVG(response_time) as avg_response_time
            FROM tasks
            WHERE assigned_to = %s
        """, (expert_id,))
        task_stats = cur.fetchone()
        
        # 查询决策统计
        cur.execute("""
            SELECT 
                COUNT(*) as total_decisions,
                AVG(adoption_rate) as avg_adoption_rate,
                AVG(effect_index) as avg_effect_index
            FROM decisions
            WHERE creator_id = %s
        """, (expert_id,))
        decision_stats = cur.fetchone()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取专家详情成功',
            'data': {
                'expert': expert,
                'qualifications': qualifications,
                'task_stats': task_stats,
                'decision_stats': decision_stats
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取专家详情失败：{str(e)}'}), 500


@admin_bp.route('/experts/<int:expert_id>/qualification', methods=['POST'])
@admin_required
def review_qualification(admin_info, expert_id):
    """
    审核专家资质
    """
    try:
        data = request.get_json()
        qualification_id = data.get('qualification_id')
        status = data.get('status')  # approved, rejected
        review_comment = data.get('review_comment', '')
        
        if status not in ['approved', 'rejected']:
            return jsonify({'code': 400, 'msg': '审核状态无效'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查表结构，获取列名
        cur.execute("""
            SELECT COLUMN_NAME 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_SCHEMA = DATABASE() 
            AND TABLE_NAME = 'expert_qualifications'
        """)
        columns = [col['COLUMN_NAME'] for col in cur.fetchall()]
        print(f"审核资质表结构列名: {columns}")
        
        # 根据实际表结构决定使用哪些字段
        if 'reviewer_id' in columns:
            # 有 reviewer_id 字段
            cur.execute("""
                UPDATE expert_qualifications
                SET status = %s, reviewer_id = %s, review_time = NOW(), review_comment = %s
                WHERE id = %s AND user_id = %s
            """, (status, admin_info['user_id'], review_comment, qualification_id, expert_id))
        else:
            # 没有 reviewer_id 字段
            cur.execute("""
                UPDATE expert_qualifications
                SET status = %s, review_time = NOW(), review_comment = %s
                WHERE id = %s AND user_id = %s
            """, (status, review_comment, qualification_id, expert_id))
        
        if cur.rowcount == 0:
            cur.close()
            return jsonify({'code': 404, 'msg': '资质材料不存在'}), 404
        
        # 检查是否所有资质都已审核
        cur.execute("""
            SELECT COUNT(*) as pending_count
            FROM expert_qualifications
            WHERE user_id = %s AND status = 'pending'
        """, (expert_id,))
        pending_count = cur.fetchone()['pending_count']
        
        # 如果所有资质都已审核通过，更新用户资质状态
        if pending_count == 0:
            cur.execute("""
                SELECT COUNT(*) as rejected_count
                FROM expert_qualifications
                WHERE user_id = %s AND status = 'rejected'
            """, (expert_id,))
            rejected_count = cur.fetchone()['rejected_count']
            
            if rejected_count == 0:
                # 所有资质都通过
                cur.execute("""
                    UPDATE users
                    SET qualification_status = 'approved'
                    WHERE id = %s
                """, (expert_id,))
            else:
                # 有被驳回的
                cur.execute("""
                    UPDATE users
                    SET qualification_status = 'rejected'
                    WHERE id = %s
                """, (expert_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '审核成功',
            'data': {'qualification_id': qualification_id, 'status': status}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'审核失败：{str(e)}'}), 500


@admin_bp.route('/experts/<int:expert_id>/level', methods=['PUT'])
@admin_required
def update_expert_level(admin_info, expert_id):
    """
    更新专家等级
    """
    try:
        data = request.get_json()
        level = data.get('level')
        
        if not level or not isinstance(level, int) or level < 1 or level > 5:
            return jsonify({'code': 400, 'msg': '专家等级必须在1-5之间'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查专家是否存在
        cur.execute("SELECT id FROM users WHERE id = %s AND role = 'expert'", (expert_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '专家不存在'}), 404
        
        # 更新等级
        cur.execute("UPDATE users SET level = %s WHERE id = %s", (level, expert_id))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新专家等级成功',
            'data': {'expert_id': expert_id, 'level': level}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'}), 500


@admin_bp.route('/experts/<int:expert_id>/status', methods=['PUT'])
@admin_required
def update_expert_status(admin_info, expert_id):
    """
    更新专家状态（启用/禁用/离职/注销）
    """
    try:
        data = request.get_json()
        status = data.get('status')
        
        if status not in ['enabled', 'disabled', 'resigned', 'deleted']:
            return jsonify({'code': 400, 'msg': '状态值无效'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查专家是否存在
        cur.execute("SELECT id FROM users WHERE id = %s AND role = 'expert'", (expert_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '专家不存在'}), 404
        
        # 更新状态
        cur.execute("UPDATE users SET status = %s WHERE id = %s", (status, expert_id))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新专家状态成功',
            'data': {'expert_id': expert_id, 'status': status}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'}), 500


@admin_bp.route('/experts/<int:expert_id>', methods=['DELETE'])
@admin_required
def delete_expert(admin_info, expert_id):
    """
    删除专家（软删除，将状态设为deleted）
    """
    try:
        cur = mysql.connection.cursor()
        
        # 检查专家是否存在
        cur.execute("SELECT id FROM users WHERE id = %s AND role = 'expert'", (expert_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '专家不存在'}), 404
        
        # 软删除
        cur.execute("UPDATE users SET status = 'deleted' WHERE id = %s", (expert_id,))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '删除专家成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除失败：{str(e)}'}), 500


# ============================================
# 团队管理相关接口
# ============================================

@admin_bp.route('/teams', methods=['GET'])
@admin_required
def get_teams(admin_info):
    """
    获取团队列表
    支持分页、搜索、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        status = request.args.get('status', '')  # enabled, disabled, deleted
        level = request.args.get('level', '')  # 1-5
        qualification_status = request.args.get('qualification_status', '')  # pending, approved, rejected
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if search:
            where_conditions.append("(t.name LIKE %s OR t.description LIKE %s)")
            search_pattern = f'%{search}%'
            params.extend([search_pattern, search_pattern])
        
        if status:
            where_conditions.append("t.status = %s")
            params.append(status)
        
        if level:
            where_conditions.append("t.level = %s")
            params.append(int(level))
        
        if qualification_status:
            where_conditions.append("t.qualification_status = %s")
            params.append(qualification_status)
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"""
            SELECT COUNT(*) as total
            FROM teams t
            WHERE {where_clause}
        """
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
            WHERE {where_clause}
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


@admin_bp.route('/teams/<int:team_id>', methods=['GET'])
@admin_required
def get_team_detail(admin_info, team_id):
    """
    获取团队详情
    """
    try:
        cur = mysql.connection.cursor()
        
        # 查询团队基本信息
        cur.execute("""
            SELECT t.*, u.username as leader_username, ei.real_name as leader_name
            FROM teams t
            LEFT JOIN users u ON t.leader_id = u.id
            LEFT JOIN expert_info ei ON t.leader_id = ei.user_id
            WHERE t.id = %s
        """, (team_id,))
        team = cur.fetchone()
        
        if not team:
            return jsonify({'code': 404, 'msg': '团队不存在'}), 404
        
        # 查询团队成员
        cur.execute("""
            SELECT 
                tm.*,
                u.username, u.status as user_status, u.level,
                ei.real_name, ei.organization, ei.position
            FROM team_members tm
            LEFT JOIN users u ON tm.user_id = u.id
            LEFT JOIN expert_info ei ON tm.user_id = ei.user_id
            WHERE tm.team_id = %s
            ORDER BY tm.role DESC, tm.join_time ASC
        """, (team_id,))
        members = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取团队详情成功',
            'data': {
                'team': team,
                'members': members
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取团队详情失败：{str(e)}'}), 500


@admin_bp.route('/teams/<int:team_id>/qualification', methods=['POST'])
@admin_required
def review_team_qualification(admin_info, team_id):
    """
    审核团队资质
    """
    try:
        data = request.get_json()
        status = data.get('status')  # approved, rejected
        review_comment = data.get('review_comment', '')
        
        if status not in ['approved', 'rejected']:
            return jsonify({'code': 400, 'msg': '审核状态无效'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查团队是否存在
        cur.execute("SELECT id FROM teams WHERE id = %s", (team_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '团队不存在'}), 404
        
        # 更新团队资质审核状态
        cur.execute("""
            UPDATE teams
            SET qualification_status = %s, reviewer_id = %s, review_time = NOW(), review_comment = %s
            WHERE id = %s
        """, (status, admin_info['user_id'], review_comment, team_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '审核成功',
            'data': {'team_id': team_id, 'status': status}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'审核失败：{str(e)}'}), 500


@admin_bp.route('/teams/<int:team_id>/level', methods=['PUT'])
@admin_required
def update_team_level(admin_info, team_id):
    """
    更新团队等级
    """
    try:
        data = request.get_json()
        level = data.get('level')
        
        if not level or not isinstance(level, int) or level < 1 or level > 5:
            return jsonify({'code': 400, 'msg': '团队等级必须在1-5之间'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查团队是否存在
        cur.execute("SELECT id FROM teams WHERE id = %s", (team_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '团队不存在'}), 404
        
        # 更新等级
        cur.execute("UPDATE teams SET level = %s WHERE id = %s", (level, team_id))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新团队等级成功',
            'data': {'team_id': team_id, 'level': level}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'}), 500


@admin_bp.route('/teams/<int:team_id>/status', methods=['PUT'])
@admin_required
def update_team_status(admin_info, team_id):
    """
    更新团队状态（启用/禁用/注销）
    """
    try:
        data = request.get_json()
        status = data.get('status')
        
        if status not in ['enabled', 'disabled', 'deleted']:
            return jsonify({'code': 400, 'msg': '状态值无效'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查团队是否存在
        cur.execute("SELECT id FROM teams WHERE id = %s", (team_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '团队不存在'}), 404
        
        # 更新状态
        cur.execute("UPDATE teams SET status = %s WHERE id = %s", (status, team_id))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新团队状态成功',
            'data': {'team_id': team_id, 'status': status}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'}), 500


@admin_bp.route('/teams/<int:team_id>/leader', methods=['PUT'])
@admin_required
def update_team_leader(admin_info, team_id):
    """
    更新团队负责人
    """
    try:
        data = request.get_json()
        leader_id = data.get('leader_id')
        
        if not leader_id:
            return jsonify({'code': 400, 'msg': '负责人ID不能为空'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查团队是否存在
        cur.execute("SELECT id FROM teams WHERE id = %s", (team_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '团队不存在'}), 404
        
        # 检查新负责人是否存在且是专家
        cur.execute("SELECT id FROM users WHERE id = %s AND role = 'expert' AND status = 'enabled'", (leader_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 400, 'msg': '负责人必须是启用的专家'}), 400
        
        # 更新负责人
        cur.execute("UPDATE teams SET leader_id = %s WHERE id = %s", (leader_id, team_id))
        
        # 更新团队成员角色
        cur.execute("UPDATE team_members SET role = 'member' WHERE team_id = %s", (team_id,))
        cur.execute("""
            INSERT INTO team_members (team_id, user_id, role, status)
            VALUES (%s, %s, 'leader', 'active')
            ON DUPLICATE KEY UPDATE role = 'leader', status = 'active'
        """, (team_id, leader_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新团队负责人成功',
            'data': {'team_id': team_id, 'leader_id': leader_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'}), 500


@admin_bp.route('/teams/<int:team_id>', methods=['DELETE'])
@admin_required
def delete_team(admin_info, team_id):
    """
    删除团队（软删除，将状态设为deleted）
    """
    try:
        cur = mysql.connection.cursor()
        
        # 检查团队是否存在
        cur.execute("SELECT id FROM teams WHERE id = %s", (team_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '团队不存在'}), 404
        
        # 软删除
        cur.execute("UPDATE teams SET status = 'deleted' WHERE id = %s", (team_id,))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '删除团队成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除失败：{str(e)}'}), 500


# ============================================
# 数据统计相关接口
# ============================================

@admin_bp.route('/statistics', methods=['GET'])
@admin_required
def get_statistics(admin_info):
    """
    获取统计数据
    包括：专家绩效、任务统计等
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        # 构建时间条件
        date_condition = ""
        date_params = []
        if start_date and end_date:
            date_condition = "AND t.create_time BETWEEN %s AND %s"
            date_params = [start_date, end_date]
        
        # 1. 任务统计
        cur.execute(f"""
            SELECT 
                COUNT(*) as total_tasks,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending_tasks,
                SUM(CASE WHEN status = 'assigned' THEN 1 ELSE 0 END) as assigned_tasks,
                SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) as in_progress_tasks,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_tasks,
                SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) as cancelled_tasks
            FROM tasks t
            WHERE 1=1 {date_condition}
        """, date_params)
        task_stats = cur.fetchone()
        
        # 2. 任务发布频率（按天统计）
        cur.execute(f"""
            SELECT 
                DATE(create_time) as date,
                COUNT(*) as count
            FROM tasks
            WHERE 1=1 {date_condition}
            GROUP BY DATE(create_time)
            ORDER BY date DESC
            LIMIT 30
        """, date_params)
        task_frequency = cur.fetchall()
        
        # 3. 任务类型分布
        cur.execute(f"""
            SELECT 
                task_type,
                COUNT(*) as count
            FROM tasks
            WHERE 1=1 {date_condition}
            GROUP BY task_type
        """, date_params)
        task_type_distribution = cur.fetchall()
        
        # 4. 专家绩效统计
        task_date_clause = f" AND t.create_time BETWEEN %s AND %s" if date_condition else ""
        decision_date_clause = f" AND d.create_time BETWEEN %s AND %s" if date_condition else ""
        expert_perf_params = date_params * 2 if date_condition else []
        cur.execute(f"""
            SELECT 
                u.id,
                u.username,
                ei.real_name,
                u.level,
                COUNT(DISTINCT t.id) as total_tasks,
                SUM(CASE WHEN t.status = 'completed' THEN 1 ELSE 0 END) as completed_tasks,
                AVG(t.response_time) as avg_response_time,
                COUNT(DISTINCT d.id) as total_decisions,
                AVG(d.adoption_rate) as avg_adoption_rate,
                AVG(d.effect_index) as avg_effect_index
            FROM users u
            LEFT JOIN expert_info ei ON u.id = ei.user_id
            LEFT JOIN tasks t ON u.id = t.assigned_to{task_date_clause}
            LEFT JOIN decisions d ON u.id = d.creator_id{decision_date_clause}
            WHERE u.role = 'expert' AND u.status = 'enabled'
            GROUP BY u.id, u.username, ei.real_name, u.level
            HAVING total_tasks > 0 OR total_decisions > 0
            ORDER BY completed_tasks DESC, avg_adoption_rate DESC
            LIMIT 20
        """, expert_perf_params)
        expert_performance = cur.fetchall()
        
        # 5. 任务接受/完成率统计
        cur.execute(f"""
            SELECT 
                COUNT(*) as total_published,
                SUM(CASE WHEN status != 'pending' THEN 1 ELSE 0 END) as accepted_count,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_count,
                ROUND(SUM(CASE WHEN status != 'pending' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as accept_rate,
                ROUND(SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) as completion_rate
            FROM tasks
            WHERE 1=1 {date_condition}
        """, date_params)
        task_rates = cur.fetchone()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取统计数据成功',
            'data': {
                'task_stats': task_stats,
                'task_frequency': task_frequency,
                'task_type_distribution': task_type_distribution,
                'expert_performance': expert_performance,
                'task_rates': task_rates
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取统计数据失败：{str(e)}'}), 500


# ============================================
# 模板管理相关接口
# ============================================

@admin_bp.route('/templates', methods=['GET'])
@admin_required
def get_templates(admin_info):
    """
    获取决策模板列表
    支持分页、搜索
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if search:
            where_conditions.append("(name LIKE %s OR description LIKE %s)")
            search_pattern = f'%{search}%'
            params.extend([search_pattern, search_pattern])
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM decision_templates WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT dt.*, u.username as creator_name
            FROM decision_templates dt
            LEFT JOIN users u ON dt.creator_id = u.id
            WHERE {where_clause}
            ORDER BY dt.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        templates = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取模板列表成功',
            'data': {
                'list': templates,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取模板列表失败：{str(e)}'}), 500


@admin_bp.route('/templates/<int:template_id>', methods=['GET'])
@admin_required
def get_template_detail(admin_info, template_id):
    """
    获取模板详情
    """
    try:
        cur = mysql.connection.cursor()
        
        cur.execute("""
            SELECT dt.*, u.username as creator_name
            FROM decision_templates dt
            LEFT JOIN users u ON dt.creator_id = u.id
            WHERE dt.id = %s
        """, (template_id,))
        template = cur.fetchone()
        
        if not template:
            return jsonify({'code': 404, 'msg': '模板不存在'}), 404
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取模板详情成功',
            'data': {'template': template}
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取模板详情失败：{str(e)}'}), 500


@admin_bp.route('/templates', methods=['POST'])
@admin_required
def create_template(admin_info):
    """
    创建决策模板
    """
    try:
        data = request.get_json()
        name = data.get('name')
        description = data.get('description', '')
        category = data.get('category', '')
        
        if not name:
            return jsonify({'code': 400, 'msg': '模板名称不能为空'}), 400
        
        cur = mysql.connection.cursor()
        
        template_file_url = data.get('template_file_url', '')
        
        cur.execute("""
            INSERT INTO decision_templates (name, description, template_file_url, category, creator_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (name, description, template_file_url, category, admin_info['user_id']))
        
        template_id = cur.lastrowid
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '创建模板成功',
            'data': {'template_id': template_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'创建模板失败：{str(e)}'}), 500


@admin_bp.route('/templates/<int:template_id>', methods=['PUT'])
@admin_required
def update_template(admin_info, template_id):
    """
    更新决策模板
    """
    try:
        data = request.get_json()
        cur = mysql.connection.cursor()
        
        # 检查模板是否存在
        cur.execute("SELECT id FROM decision_templates WHERE id = %s", (template_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '模板不存在'}), 404
        
        # 构建更新字段
        update_fields = []
        params = []
        
        if 'name' in data:
            update_fields.append("name = %s")
            params.append(data['name'])
        
        if 'description' in data:
            update_fields.append("description = %s")
            params.append(data['description'])
        
        if 'category' in data:
            update_fields.append("category = %s")
            params.append(data['category'])
        
        if 'template_file_url' in data:
            update_fields.append("template_file_url = %s")
            params.append(data['template_file_url'])
        
        if 'status' in data:
            update_fields.append("status = %s")
            params.append(data['status'])
        
        if not update_fields:
            cur.close()
            return jsonify({'code': 400, 'msg': '没有要更新的字段'}), 400
        
        params.append(template_id)
        update_sql = f"UPDATE decision_templates SET {', '.join(update_fields)} WHERE id = %s"
        cur.execute(update_sql, params)
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新模板成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'}), 500


@admin_bp.route('/templates/<int:template_id>', methods=['DELETE'])
@admin_required
def delete_template(admin_info, template_id):
    """
    删除决策模板
    """
    try:
        cur = mysql.connection.cursor()
        
        # 检查模板是否存在
        cur.execute("SELECT id FROM decision_templates WHERE id = %s", (template_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '模板不存在'}), 404
        
        # 检查是否有任务使用此模板
        cur.execute("SELECT COUNT(*) as count FROM tasks WHERE template_id = %s", (template_id,))
        task_count = cur.fetchone()['count']
        if task_count > 0:
            cur.close()
            return jsonify({'code': 400, 'msg': f'该模板已被{task_count}个任务使用，无法删除'}), 400
        
        cur.execute("DELETE FROM decision_templates WHERE id = %s", (template_id,))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '删除模板成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除失败：{str(e)}'}), 500


# ============================================
# 决策管理相关接口
# ============================================

@admin_bp.route('/decisions', methods=['GET'])
@admin_required
def get_decisions(admin_info):
    """
    获取决策列表
    支持分页、搜索、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        status = request.args.get('status', '')  # draft, pending, approved, rejected, published, deleted
        task_id = request.args.get('task_id', '')
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if search:
            where_conditions.append("(d.title LIKE %s OR d.content LIKE %s)")
            search_pattern = f'%{search}%'
            params.extend([search_pattern, search_pattern])
        
        if status:
            where_conditions.append("d.status = %s")
            params.append(status)
        
        if task_id:
            where_conditions.append("d.task_id = %s")
            params.append(int(task_id))
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM decisions d WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                d.*,
                t.title as task_title,
                u1.username as creator_name,
                ei1.real_name as creator_real_name,
                u2.username as reviewer_name,
                ei2.real_name as reviewer_real_name
            FROM decisions d
            LEFT JOIN tasks t ON d.task_id = t.id
            LEFT JOIN users u1 ON d.creator_id = u1.id
            LEFT JOIN expert_info ei1 ON d.creator_id = ei1.user_id
            LEFT JOIN users u2 ON d.reviewer_id = u2.id
            LEFT JOIN expert_info ei2 ON d.reviewer_id = ei2.user_id
            WHERE {where_clause}
            ORDER BY d.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        decisions = cur.fetchall()
        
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


@admin_bp.route('/decisions/<int:decision_id>', methods=['GET'])
@admin_required
def get_decision_detail(admin_info, decision_id):
    """
    获取决策详情
    """
    try:
        cur = mysql.connection.cursor()
        
        # 查询决策基本信息
        cur.execute("""
            SELECT 
                d.*,
                t.title as task_title, t.description as task_description,
                u1.username as creator_name,
                ei1.real_name as creator_real_name, ei1.organization as creator_org,
                u2.username as reviewer_name,
                ei2.real_name as reviewer_real_name
            FROM decisions d
            LEFT JOIN tasks t ON d.task_id = t.id
            LEFT JOIN users u1 ON d.creator_id = u1.id
            LEFT JOIN expert_info ei1 ON d.creator_id = ei1.user_id
            LEFT JOIN users u2 ON d.reviewer_id = u2.id
            LEFT JOIN expert_info ei2 ON d.reviewer_id = ei2.user_id
            WHERE d.id = %s
        """, (decision_id,))
        decision = cur.fetchone()
        
        if not decision:
            return jsonify({'code': 404, 'msg': '决策不存在'}), 404
        
        # 查询关联专家
        cur.execute("""
            SELECT 
                de.*,
                u.username, u.level,
                ei.real_name, ei.organization, ei.position
            FROM decision_experts de
            LEFT JOIN users u ON de.expert_id = u.id
            LEFT JOIN expert_info ei ON de.expert_id = ei.user_id
            WHERE de.decision_id = %s
        """, (decision_id,))
        experts = cur.fetchall()
        
        # 查询关联团队
        cur.execute("""
            SELECT 
                dt.*,
                t.name as team_name, t.level as team_level
            FROM decision_teams dt
            LEFT JOIN teams t ON dt.team_id = t.id
            WHERE dt.decision_id = %s
        """, (decision_id,))
        teams = cur.fetchall()
        
        # 查询决策词条
        cur.execute("""
            SELECT * FROM decision_terms
            WHERE decision_id = %s
            ORDER BY create_time ASC
        """, (decision_id,))
        terms = cur.fetchall()
        
        # 查询反馈统计
        cur.execute("""
            SELECT 
                COUNT(*) as total_feedback,
                AVG(effect_rating) as avg_rating,
                SUM(CASE WHEN feedback_type = 'effect' THEN 1 ELSE 0 END) as effect_count,
                SUM(CASE WHEN feedback_type = 'problem' THEN 1 ELSE 0 END) as problem_count
            FROM decision_feedback
            WHERE decision_id = %s
        """, (decision_id,))
        feedback_stats = cur.fetchone()
        
        # 查询任务附件（含专家提交决策时上传的附件，管理员可见）
        task_id = decision.get('task_id')
        attachments = []
        if task_id:
            cur.execute("""
                SELECT ta.*, u.username as uploader_name
                FROM task_attachments ta
                LEFT JOIN users u ON ta.uploader_id = u.id
                WHERE ta.task_id = %s
                ORDER BY ta.upload_time DESC
            """, (task_id,))
            attachments = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取决策详情成功',
            'data': {
                'decision': decision,
                'experts': experts,
                'teams': teams,
                'terms': terms,
                'feedback_stats': feedback_stats,
                'attachments': attachments
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取决策详情失败：{str(e)}'}), 500


@admin_bp.route('/decisions/<int:decision_id>/review', methods=['POST'])
@admin_required
def review_decision(admin_info, decision_id):
    """
    审核决策（通过/驳回）
    """
    try:
        data = request.get_json()
        status = data.get('status')  # approved, rejected
        review_comment = data.get('review_comment', '')
        
        if status not in ['approved', 'rejected']:
            return jsonify({'code': 400, 'msg': '审核状态无效'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查决策是否存在
        cur.execute("SELECT id, status, task_id FROM decisions WHERE id = %s", (decision_id,))
        decision = cur.fetchone()
        if not decision:
            cur.close()
            return jsonify({'code': 404, 'msg': '决策不存在'}), 404
        
        if decision['status'] != 'pending':
            cur.close()
            return jsonify({'code': 400, 'msg': '只能审核待审核状态的决策'}), 400
        
        # 更新审核状态
        cur.execute("""
            UPDATE decisions
            SET status = %s, reviewer_id = %s, review_time = NOW(), review_comment = %s
            WHERE id = %s
        """, (status, admin_info['user_id'], review_comment, decision_id))
        
        # 驳回时：将任务状态改回 in_progress，以便专家根据驳回意见修改决策
        if status == 'rejected' and decision.get('task_id'):
            cur.execute("""
                UPDATE tasks
                SET status = 'in_progress', completion_time = NULL
                WHERE id = %s AND status = 'completed'
            """, (decision['task_id'],))
        # 通过时：将任务状态设为已完成
        elif status == 'approved' and decision.get('task_id'):
            cur.execute("""
                UPDATE tasks
                SET status = 'completed', completion_time = NOW()
                WHERE id = %s
            """, (decision['task_id'],))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '审核成功',
            'data': {'decision_id': decision_id, 'status': status}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'审核失败：{str(e)}'}), 500


@admin_bp.route('/decisions/<int:decision_id>/publish', methods=['POST'])
@admin_required
def publish_decision(admin_info, decision_id):
    """
    发布决策
    """
    try:
        cur = mysql.connection.cursor()
        
        # 检查决策是否存在且已审核通过
        cur.execute("SELECT id, status FROM decisions WHERE id = %s", (decision_id,))
        decision = cur.fetchone()
        if not decision:
            cur.close()
            return jsonify({'code': 404, 'msg': '决策不存在'}), 404
        
        if decision['status'] != 'approved':
            cur.close()
            return jsonify({'code': 400, 'msg': '只能发布已审核通过的决策'}), 400
        
        # 更新为已发布状态
        cur.execute("""
            UPDATE decisions
            SET status = 'published', publish_time = NOW()
            WHERE id = %s
        """, (decision_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '发布成功',
            'data': {'decision_id': decision_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'发布失败：{str(e)}'}), 500


@admin_bp.route('/decisions/<int:decision_id>/experts', methods=['POST'])
@admin_required
def add_decision_expert(admin_info, decision_id):
    """
    添加决策关联专家
    """
    try:
        data = request.get_json()
        expert_id = data.get('expert_id')
        role = data.get('role', 'collaborator')  # creator, collaborator, reviewer
        
        if not expert_id:
            return jsonify({'code': 400, 'msg': '专家ID不能为空'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查决策是否存在
        cur.execute("SELECT id FROM decisions WHERE id = %s", (decision_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '决策不存在'}), 404
        
        # 检查专家是否存在
        cur.execute("SELECT id FROM users WHERE id = %s AND role = 'expert'", (expert_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 400, 'msg': '专家不存在'}), 400
        
        # 添加关联（使用ON DUPLICATE KEY UPDATE处理重复）
        cur.execute("""
            INSERT INTO decision_experts (decision_id, expert_id, role)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE role = VALUES(role)
        """, (decision_id, expert_id, role))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '添加专家成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'添加失败：{str(e)}'}), 500


@admin_bp.route('/decisions/<int:decision_id>/experts/<int:expert_id>', methods=['DELETE'])
@admin_required
def remove_decision_expert(admin_info, decision_id, expert_id):
    """
    移除决策关联专家
    """
    try:
        cur = mysql.connection.cursor()
        
        cur.execute("""
            DELETE FROM decision_experts
            WHERE decision_id = %s AND expert_id = %s
        """, (decision_id, expert_id))
        
        if cur.rowcount == 0:
            cur.close()
            return jsonify({'code': 404, 'msg': '关联关系不存在'}), 404
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '移除专家成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'移除失败：{str(e)}'}), 500


@admin_bp.route('/decisions/<int:decision_id>/terms', methods=['POST'])
@admin_required
def add_decision_term(admin_info, decision_id):
    """
    添加决策词条
    """
    try:
        data = request.get_json()
        term_key = data.get('term_key')
        term_value = data.get('term_value')
        term_type = data.get('term_type', '')
        
        if not term_key or not term_value:
            return jsonify({'code': 400, 'msg': '词条键和值不能为空'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查决策是否存在
        cur.execute("SELECT id FROM decisions WHERE id = %s", (decision_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '决策不存在'}), 404
        
        # 添加词条
        cur.execute("""
            INSERT INTO decision_terms (decision_id, term_key, term_value, term_type)
            VALUES (%s, %s, %s, %s)
        """, (decision_id, term_key, term_value, term_type))
        
        term_id = cur.lastrowid
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '添加词条成功',
            'data': {'term_id': term_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'添加失败：{str(e)}'}), 500


@admin_bp.route('/decisions/<int:decision_id>/terms/<int:term_id>', methods=['DELETE'])
@admin_required
def delete_decision_term(admin_info, decision_id, term_id):
    """
    删除决策词条
    """
    try:
        cur = mysql.connection.cursor()
        
        cur.execute("""
            DELETE FROM decision_terms
            WHERE id = %s AND decision_id = %s
        """, (term_id, decision_id))
        
        if cur.rowcount == 0:
            cur.close()
            return jsonify({'code': 404, 'msg': '词条不存在'}), 404
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '删除词条成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除失败：{str(e)}'}), 500


# ============================================
# 决策反馈管理相关接口
# ============================================

@admin_bp.route('/decisions/<int:decision_id>/feedback', methods=['POST'])
@admin_required
def create_decision_feedback(admin_info, decision_id):
    """
    添加决策反馈（任务完成后管理员给出决策执行反馈）
    """
    try:
        data = request.get_json()
        feedback_type = data.get('feedback_type', 'effect')  # effect, problem, suggestion
        content = data.get('content', '').strip()
        effect_rating = data.get('effect_rating')  # 1-5 可选
        
        if not content:
            return jsonify({'code': 400, 'msg': '反馈内容不能为空'}), 400
        
        if feedback_type not in ['effect', 'problem', 'suggestion']:
            return jsonify({'code': 400, 'msg': '反馈类型无效'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查决策是否存在
        cur.execute("SELECT id FROM decisions WHERE id = %s", (decision_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '决策不存在'}), 404
        
        cur.execute("""
            INSERT INTO decision_feedback (decision_id, feedback_type, content, effect_rating, feedbacker_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (decision_id, feedback_type, content, effect_rating, admin_info['user_id']))
        
        feedback_id = cur.lastrowid
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '添加反馈成功',
            'data': {'feedback_id': feedback_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'添加反馈失败：{str(e)}'}), 500


@admin_bp.route('/feedback', methods=['GET'])
@admin_required
def get_feedback_list(admin_info):
    """
    获取决策反馈列表
    支持分页、搜索、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        decision_id = request.args.get('decision_id', '')
        feedback_type = request.args.get('feedback_type', '')  # effect, problem, suggestion
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if search:
            where_conditions.append("df.content LIKE %s")
            search_pattern = f'%{search}%'
            params.append(search_pattern)
        
        if decision_id:
            where_conditions.append("df.decision_id = %s")
            params.append(int(decision_id))
        
        if feedback_type:
            where_conditions.append("df.feedback_type = %s")
            params.append(feedback_type)
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM decision_feedback df WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                df.*,
                d.title as decision_title,
                u.username as feedbacker_name,
                ei.real_name as feedbacker_real_name, ei.organization as feedbacker_org
            FROM decision_feedback df
            LEFT JOIN decisions d ON df.decision_id = d.id
            LEFT JOIN users u ON df.feedbacker_id = u.id
            LEFT JOIN expert_info ei ON df.feedbacker_id = ei.user_id
            WHERE {where_clause}
            ORDER BY df.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        feedbacks = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取反馈列表成功',
            'data': {
                'list': feedbacks,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取反馈列表失败：{str(e)}'}), 500


@admin_bp.route('/feedback/<int:feedback_id>', methods=['GET'])
@admin_required
def get_feedback_detail(admin_info, feedback_id):
    """
    获取反馈详情
    """
    try:
        cur = mysql.connection.cursor()
        
        cur.execute("""
            SELECT 
                df.*,
                d.title as decision_title, d.content as decision_content,
                u.username as feedbacker_name,
                ei.real_name as feedbacker_real_name, ei.organization as feedbacker_org
            FROM decision_feedback df
            LEFT JOIN decisions d ON df.decision_id = d.id
            LEFT JOIN users u ON df.feedbacker_id = u.id
            LEFT JOIN expert_info ei ON df.feedbacker_id = ei.user_id
            WHERE df.id = %s
        """, (feedback_id,))
        feedback = cur.fetchone()
        
        if not feedback:
            return jsonify({'code': 404, 'msg': '反馈不存在'}), 404
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取反馈详情成功',
            'data': {'feedback': feedback}
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取反馈详情失败：{str(e)}'}), 500


@admin_bp.route('/decisions/<int:decision_id>/effect-index', methods=['PUT'])
@admin_required
def update_decision_effect_index(admin_info, decision_id):
    """
    更新决策效果指数
    """
    try:
        data = request.get_json()
        effect_index = data.get('effect_index')
        
        if effect_index is None or not isinstance(effect_index, (int, float)) or effect_index < 0 or effect_index > 100:
            return jsonify({'code': 400, 'msg': '效果指数必须在0-100之间'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查决策是否存在
        cur.execute("SELECT id FROM decisions WHERE id = %s", (decision_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '决策不存在'}), 404
        
        # 更新效果指数
        cur.execute("UPDATE decisions SET effect_index = %s WHERE id = %s", (effect_index, decision_id))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新效果指数成功',
            'data': {'decision_id': decision_id, 'effect_index': effect_index}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新失败：{str(e)}'}), 500


@admin_bp.route('/feedback/<int:feedback_id>/reply', methods=['POST'])
@admin_required
def reply_feedback(admin_info, feedback_id):
    """
    回复反馈
    """
    try:
        data = request.get_json()
        reply_content = data.get('reply_content', '').strip()
        
        if not reply_content:
            return jsonify({'code': 400, 'msg': '回复内容不能为空'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查反馈是否存在
        cur.execute("SELECT id FROM decision_feedback WHERE id = %s", (feedback_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '反馈不存在'}), 404
        
        # 更新回复
        cur.execute("""
            UPDATE decision_feedback
            SET reply_content = %s, reply_time = NOW()
            WHERE id = %s
        """, (reply_content, feedback_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '回复成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'回复失败：{str(e)}'}), 500


# ============================================
# 日志管理相关接口
# ============================================

@admin_bp.route('/logs/operation', methods=['GET'])
@admin_required
def get_operation_logs(admin_info):
    """
    获取操作日志列表
    支持分页、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        operation_type = request.args.get('operation_type', '').strip()
        module = request.args.get('module', '').strip()
        user_id = request.args.get('user_id', '').strip()
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if operation_type:
            where_conditions.append("ol.operation_type = %s")
            params.append(operation_type)
        
        if module:
            where_conditions.append("ol.module = %s")
            params.append(module)
        
        if user_id:
            where_conditions.append("ol.user_id = %s")
            params.append(int(user_id))
        
        if start_date:
            where_conditions.append("ol.create_time >= %s")
            params.append(start_date)
        
        if end_date:
            where_conditions.append("ol.create_time <= %s")
            params.append(end_date + ' 23:59:59')
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM operation_logs ol WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                ol.*,
                u.username,
                ei.real_name
            FROM operation_logs ol
            LEFT JOIN users u ON ol.user_id = u.id
            LEFT JOIN expert_info ei ON ol.user_id = ei.user_id
            WHERE {where_clause}
            ORDER BY ol.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        logs = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取操作日志成功',
            'data': {
                'list': logs,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取操作日志失败：{str(e)}'}), 500


@admin_bp.route('/logs/system', methods=['GET'])
@admin_required
def get_system_logs(admin_info):
    """
    获取系统日志列表
    支持分页、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        log_level = request.args.get('log_level', '').strip()
        log_type = request.args.get('log_type', '').strip()
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if log_level:
            where_conditions.append("sl.log_level = %s")
            params.append(log_level)
        
        if log_type:
            where_conditions.append("sl.log_type = %s")
            params.append(log_type)
        
        if start_date:
            where_conditions.append("sl.create_time >= %s")
            params.append(start_date)
        
        if end_date:
            where_conditions.append("sl.create_time <= %s")
            params.append(end_date + ' 23:59:59')
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM system_logs sl WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT sl.*
            FROM system_logs sl
            WHERE {where_clause}
            ORDER BY sl.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        logs = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取系统日志成功',
            'data': {
                'list': logs,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取系统日志失败：{str(e)}'}), 500


@admin_bp.route('/logs/error', methods=['GET'])
@admin_required
def get_error_logs(admin_info):
    """
    获取异常日志列表
    支持分页、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        error_type = request.args.get('error_type', '').strip()
        user_id = request.args.get('user_id', '').strip()
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if error_type:
            where_conditions.append("el.error_type = %s")
            params.append(error_type)
        
        if user_id:
            where_conditions.append("el.user_id = %s")
            params.append(int(user_id))
        
        if start_date:
            where_conditions.append("el.create_time >= %s")
            params.append(start_date)
        
        if end_date:
            where_conditions.append("el.create_time <= %s")
            params.append(end_date + ' 23:59:59')
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM error_logs el WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                el.*,
                u.username,
                ei.real_name
            FROM error_logs el
            LEFT JOIN users u ON el.user_id = u.id
            LEFT JOIN expert_info ei ON el.user_id = ei.user_id
            WHERE {where_clause}
            ORDER BY el.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        logs = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取异常日志成功',
            'data': {
                'list': logs,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取异常日志失败：{str(e)}'}), 500


@admin_bp.route('/logs/export', methods=['POST'])
@admin_required
def export_logs(admin_info):
    """
    导出日志
    支持导出操作日志、系统日志、异常日志
    """
    try:
        data = request.get_json(force=True) or {}
        log_type = data.get('log_type', 'operation')  # operation, system, error
        export_format = data.get('format', 'csv')  # csv, excel
        filters = data.get('filters', {})
        
        cur = mysql.connection.cursor()
        
        # 根据日志类型构建查询
        if log_type == 'operation':
            table = 'operation_logs'
            where_conditions = []
            params = []
            
            if filters.get('operation_type'):
                where_conditions.append("operation_type = %s")
                params.append(filters['operation_type'])
            if filters.get('module'):
                where_conditions.append("module = %s")
                params.append(filters['module'])
            if filters.get('start_date'):
                where_conditions.append("create_time >= %s")
                params.append(filters['start_date'])
            if filters.get('end_date'):
                where_conditions.append("create_time <= %s")
                params.append(filters['end_date'] + ' 23:59:59')
            
            where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
            sql = f"SELECT * FROM {table} WHERE {where_clause} ORDER BY create_time DESC LIMIT 10000"
            cur.execute(sql, params)
            
        elif log_type == 'system':
            table = 'system_logs'
            where_conditions = []
            params = []
            
            if filters.get('log_level'):
                where_conditions.append("log_level = %s")
                params.append(filters['log_level'])
            if filters.get('log_type'):
                where_conditions.append("log_type = %s")
                params.append(filters['log_type'])
            if filters.get('start_date'):
                where_conditions.append("create_time >= %s")
                params.append(filters['start_date'])
            if filters.get('end_date'):
                where_conditions.append("create_time <= %s")
                params.append(filters['end_date'] + ' 23:59:59')
            
            where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
            sql = f"SELECT * FROM {table} WHERE {where_clause} ORDER BY create_time DESC LIMIT 10000"
            cur.execute(sql, params)
            
        else:  # error
            table = 'error_logs'
            where_conditions = []
            params = []
            
            if filters.get('error_type'):
                where_conditions.append("error_type = %s")
                params.append(filters['error_type'])
            if filters.get('start_date'):
                where_conditions.append("create_time >= %s")
                params.append(filters['start_date'])
            if filters.get('end_date'):
                where_conditions.append("create_time <= %s")
                params.append(filters['end_date'] + ' 23:59:59')
            
            where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
            sql = f"SELECT * FROM {table} WHERE {where_clause} ORDER BY create_time DESC LIMIT 10000"
            cur.execute(sql, params)
        
        logs = cur.fetchall()
        cur.close()
        
        # 生成CSV格式（简化版，实际应该使用pandas或openpyxl）
        import csv
        import io
        from datetime import datetime
        
        output = io.StringIO()
        
        if logs:
            # 获取表头
            headers = list(logs[0].keys())
            writer = csv.DictWriter(output, fieldnames=headers)
            writer.writeheader()
            
            # 写入数据
            for log in logs:
                # 转换datetime对象为字符串
                row = {}
                for key, value in log.items():
                    if isinstance(value, datetime):
                        row[key] = value.strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        row[key] = value
                writer.writerow(row)
        
        csv_content = output.getvalue()
        output.close()
        
        # 返回CSV内容（前端可以下载）
        return jsonify({
            'code': 200,
            'msg': '导出成功',
            'data': {
                'content': csv_content,
                'filename': f'{log_type}_logs_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv',
                'format': export_format
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'导出失败：{str(e)}'}), 500


# ============================================
# 异常预警相关接口
# ============================================

@admin_bp.route('/warnings', methods=['GET'])
@admin_required
def get_warnings(admin_info):
    """
    获取预警列表
    支持分页、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        warning_type = request.args.get('warning_type', '').strip()
        severity = request.args.get('severity', '').strip()
        status = request.args.get('status', '').strip()
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if warning_type:
            where_conditions.append("w.warning_type = %s")
            params.append(warning_type)
        
        if severity:
            where_conditions.append("w.severity = %s")
            params.append(severity)
        
        if status:
            where_conditions.append("w.status = %s")
            params.append(status)
        
        if start_date:
            where_conditions.append("w.create_time >= %s")
            params.append(start_date)
        
        if end_date:
            where_conditions.append("w.create_time <= %s")
            params.append(end_date + ' 23:59:59')
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM warnings w WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                w.*,
                u.username as handler_name,
                ei.real_name as handler_real_name
            FROM warnings w
            LEFT JOIN users u ON w.handler_id = u.id
            LEFT JOIN expert_info ei ON w.handler_id = ei.user_id
            WHERE {where_clause}
            ORDER BY w.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        warnings = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取预警列表成功',
            'data': {
                'list': warnings,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取预警列表失败：{str(e)}'}), 500


@admin_bp.route('/warnings/<int:warning_id>', methods=['GET'])
@admin_required
def get_warning_detail(admin_info, warning_id):
    """
    获取预警详情
    """
    try:
        cur = mysql.connection.cursor()
        
        # 查询预警基本信息
        cur.execute("""
            SELECT 
                w.*,
                u.username as handler_name,
                ei.real_name as handler_real_name,
                wr.rule_name,
                wr.rule_type
            FROM warnings w
            LEFT JOIN users u ON w.handler_id = u.id
            LEFT JOIN expert_info ei ON w.handler_id = ei.user_id
            LEFT JOIN warning_rules wr ON w.rule_id = wr.id
            WHERE w.id = %s
        """, (warning_id,))
        warning = cur.fetchone()
        
        if not warning:
            return jsonify({'code': 404, 'msg': '预警不存在'}), 404
        
        # 根据预警类型查询关联对象详情
        related_info = None
        if warning['warning_type'] == 'decision' and warning['target_id']:
            cur.execute("""
                SELECT d.*, u.username as creator_name, ei.real_name as creator_real_name
                FROM decisions d
                LEFT JOIN users u ON d.creator_id = u.id
                LEFT JOIN expert_info ei ON d.creator_id = ei.user_id
                WHERE d.id = %s
            """, (warning['target_id'],))
            related_info = cur.fetchone()
        elif warning['warning_type'] == 'task' and warning['target_id']:
            cur.execute("""
                SELECT t.*, u.username as publisher_name, ei.real_name as publisher_real_name
                FROM tasks t
                LEFT JOIN users u ON t.publisher_id = u.id
                LEFT JOIN expert_info ei ON t.publisher_id = ei.user_id
                WHERE t.id = %s
            """, (warning['target_id'],))
            related_info = cur.fetchone()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取预警详情成功',
            'data': {
                'warning': warning,
                'related_info': related_info
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取预警详情失败：{str(e)}'}), 500


@admin_bp.route('/warnings/<int:warning_id>/process', methods=['POST'])
@admin_required
def process_warning(admin_info, warning_id):
    """
    处理预警
    """
    try:
        data = request.get_json(force=True) or {}
        status = data.get('status', 'resolved')  # resolved, ignored
        handle_comment = data.get('handle_comment', '').strip()
        
        cur = mysql.connection.cursor()
        
        # 更新预警状态
        cur.execute("""
            UPDATE warnings
            SET status = %s,
                handler_id = %s,
                handle_time = NOW(),
                handle_comment = %s
            WHERE id = %s
        """, (status, admin_info['user_id'], handle_comment, warning_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '处理预警成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'处理预警失败：{str(e)}'}), 500


@admin_bp.route('/warnings/rules', methods=['GET'])
@admin_required
def get_warning_rules(admin_info):
    """
    获取预警规则列表
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        rule_type = request.args.get('rule_type', '').strip()
        is_enabled = request.args.get('is_enabled', '').strip()
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if rule_type:
            where_conditions.append("wr.rule_type = %s")
            params.append(rule_type)
        
        if is_enabled:
            where_conditions.append("wr.is_enabled = %s")
            params.append(int(is_enabled))
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询列表
        sql = f"""
            SELECT 
                wr.*,
                u.username as creator_name
            FROM warning_rules wr
            LEFT JOIN users u ON wr.creator_id = u.id
            WHERE {where_clause}
            ORDER BY wr.create_time DESC
        """
        cur.execute(sql, params)
        rules = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取预警规则列表成功',
            'data': rules
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取预警规则列表失败：{str(e)}'}), 500


@admin_bp.route('/warnings/rules', methods=['POST'])
@admin_required
def create_warning_rule(admin_info):
    """
    创建预警规则
    """
    try:
        data = request.get_json(force=True) or {}
        rule_name = data.get('rule_name', '').strip()
        rule_type = data.get('rule_type', '').strip()
        rule_config = data.get('rule_config', {})
        is_enabled = data.get('is_enabled', True)
        
        if not rule_name or not rule_type:
            return jsonify({'code': 400, 'msg': '规则名称和类型不能为空'}), 400
        
        import json
        rule_config_json = json.dumps(rule_config, ensure_ascii=False)
        
        cur = mysql.connection.cursor()
        
        cur.execute("""
            INSERT INTO warning_rules (rule_name, rule_type, rule_config, is_enabled, creator_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (rule_name, rule_type, rule_config_json, is_enabled, admin_info['user_id']))
        
        mysql.connection.commit()
        rule_id = cur.lastrowid
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '创建预警规则成功',
            'data': {'id': rule_id}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'创建预警规则失败：{str(e)}'}), 500


@admin_bp.route('/warnings/rules/<int:rule_id>', methods=['PUT'])
@admin_required
def update_warning_rule(admin_info, rule_id):
    """
    更新预警规则
    """
    try:
        data = request.get_json(force=True) or {}
        rule_name = data.get('rule_name', '').strip()
        rule_type = data.get('rule_type', '').strip()
        rule_config = data.get('rule_config', {})
        is_enabled = data.get('is_enabled')
        
        cur = mysql.connection.cursor()
        
        # 构建更新字段
        update_fields = []
        params = []
        
        if rule_name:
            update_fields.append("rule_name = %s")
            params.append(rule_name)
        
        if rule_type:
            update_fields.append("rule_type = %s")
            params.append(rule_type)
        
        if rule_config:
            import json
            rule_config_json = json.dumps(rule_config, ensure_ascii=False)
            update_fields.append("rule_config = %s")
            params.append(rule_config_json)
        
        if is_enabled is not None:
            update_fields.append("is_enabled = %s")
            params.append(int(is_enabled))
        
        if not update_fields:
            return jsonify({'code': 400, 'msg': '没有需要更新的字段'}), 400
        
        params.append(rule_id)
        
        sql = f"UPDATE warning_rules SET {', '.join(update_fields)} WHERE id = %s"
        cur.execute(sql, params)
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '更新预警规则成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新预警规则失败：{str(e)}'}), 500


@admin_bp.route('/warnings/rules/<int:rule_id>', methods=['DELETE'])
@admin_required
def delete_warning_rule(admin_info, rule_id):
    """
    删除预警规则
    """
    try:
        cur = mysql.connection.cursor()
        
        cur.execute("DELETE FROM warning_rules WHERE id = %s", (rule_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '删除预警规则成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除预警规则失败：{str(e)}'}), 500


@admin_bp.route('/decisions/<int:decision_id>/versions', methods=['GET'])
@admin_required
def get_decision_versions(admin_info, decision_id):
    """
    获取决策版本链（用于迭代历史查看）
    """
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT id, task_id, parent_decision_id
            FROM decisions
            WHERE id = %s AND status <> 'deleted'
        """, (decision_id,))
        seed = cur.fetchone()
        if not seed:
            cur.close()
            return jsonify({'code': 404, 'msg': '决策不存在'}), 404

        # 找到根版本
        root_id = seed['id']
        parent_id = seed.get('parent_decision_id')
        while parent_id:
            cur.execute("SELECT id, parent_decision_id FROM decisions WHERE id = %s", (parent_id,))
            p = cur.fetchone()
            if not p:
                break
            root_id = p['id']
            parent_id = p.get('parent_decision_id')

        # 拉取同任务全部决策后，筛出同一版本链
        cur.execute("""
            SELECT
                d.id, d.task_id, d.title, d.status, d.version, d.parent_decision_id,
                d.creator_id, d.reviewer_id, d.review_comment, d.create_time, d.review_time, d.publish_time,
                u.username AS creator_name, r.username AS reviewer_name
            FROM decisions d
            LEFT JOIN users u ON d.creator_id = u.id
            LEFT JOIN users r ON d.reviewer_id = r.id
            WHERE d.task_id = %s AND d.status <> 'deleted'
            ORDER BY d.create_time ASC
        """, (seed['task_id'],))
        all_rows = cur.fetchall()
        cur.close()

        row_map = {row['id']: row for row in all_rows}
        chain_ids = {root_id}
        changed = True
        while changed:
            changed = False
            for row in all_rows:
                pid = row.get('parent_decision_id')
                if pid in chain_ids and row['id'] not in chain_ids:
                    chain_ids.add(row['id'])
                    changed = True

        versions = [row_map[i] for i in chain_ids if i in row_map]
        versions.sort(key=lambda x: (x.get('version') or 1, x.get('create_time')))

        return jsonify({
            'code': 200,
            'msg': '获取决策版本成功',
            'data': {
                'root_decision_id': root_id,
                'list': versions
            }
        }), 200
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取决策版本失败：{str(e)}'}), 500


@admin_bp.route('/decisions/<int:decision_id>/diff', methods=['GET'])
@admin_required
def get_decision_diff(admin_info, decision_id):
    """
    决策版本对比
    参数:
      from: 对比起始版本ID
      to: 对比目标版本ID
    """
    try:
        from_id = request.args.get('from', '').strip()
        to_id = request.args.get('to', '').strip()
        cur = mysql.connection.cursor()

        if to_id.isdigit():
            right_id = int(to_id)
        else:
            right_id = decision_id

        if from_id.isdigit():
            left_id = int(from_id)
        else:
            # 默认与父版本比较
            cur.execute("SELECT parent_decision_id FROM decisions WHERE id = %s", (right_id,))
            row = cur.fetchone() or {}
            left_id = row.get('parent_decision_id')
            if not left_id:
                cur.close()
                return jsonify({'code': 400, 'msg': '缺少可对比的父版本，请传入 from 参数'}), 400

        cur.execute("""
            SELECT id, title, content, decision_file_name, decision_file_url, version, parent_decision_id, create_time
            FROM decisions
            WHERE id IN (%s, %s) AND status <> 'deleted'
        """, (left_id, right_id))
        rows = cur.fetchall()
        cur.close()

        if len(rows) < 2:
            return jsonify({'code': 404, 'msg': '对比版本不存在'}), 404

        by_id = {r['id']: r for r in rows}
        left = by_id.get(left_id)
        right = by_id.get(right_id)
        if not left or not right:
            return jsonify({'code': 404, 'msg': '对比版本不存在'}), 404

        changed_fields = []
        for key in ['title', 'content', 'decision_file_name', 'decision_file_url']:
            if (left.get(key) or '') != (right.get(key) or ''):
                changed_fields.append(key)

        return jsonify({
            'code': 200,
            'msg': '获取版本对比成功',
            'data': {
                'from': left,
                'to': right,
                'changed_fields': changed_fields
            }
        }), 200
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取版本对比失败：{str(e)}'}), 500


# ============================================
# 系统通知相关接口
# ============================================

@admin_bp.route('/notifications', methods=['GET'])
@admin_required
def get_admin_notifications(admin_info):
    """
    获取管理员通知列表
    支持分页、类型/状态/时间筛选、关键词检索
    """
    try:
        cur = mysql.connection.cursor()
        _ensure_admin_notification_table(cur)

        user_id = admin_info['user_id']
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        notification_type = request.args.get('type', '').strip()
        status = request.args.get('status', '').strip()  # unread/read/all/deleted
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        search = request.args.get('search', '').strip()

        where_conditions = ["user_id = %s"]
        params = [user_id]

        if notification_type:
            where_conditions.append("notification_type = %s")
            params.append(notification_type)

        if status:
            if status == 'all':
                where_conditions.append("status <> 'deleted'")
            else:
                where_conditions.append("status = %s")
                params.append(status)
        else:
            where_conditions.append("status <> 'deleted'")

        if start_date:
            where_conditions.append("create_time >= %s")
            params.append(f"{start_date} 00:00:00")
        if end_date:
            where_conditions.append("create_time <= %s")
            params.append(f"{end_date} 23:59:59")

        if search:
            where_conditions.append("(title LIKE %s OR content LIKE %s)")
            like = f"%{search}%"
            params.extend([like, like])

        where_clause = " AND ".join(where_conditions)

        cur.execute(f"SELECT COUNT(*) AS total FROM admin_notifications WHERE {where_clause}", params)
        total = (cur.fetchone() or {}).get('total', 0)

        offset = (page - 1) * per_page
        cur.execute(f"""
            SELECT
                id, notification_type, title, content,
                related_type, related_id, status, create_time, update_time
            FROM admin_notifications
            WHERE {where_clause}
            ORDER BY create_time DESC
            LIMIT %s OFFSET %s
        """, params + [per_page, offset])
        rows = cur.fetchall()
        cur.close()

        return jsonify({
            'code': 200,
            'msg': '获取通知列表成功',
            'data': {
                'list': rows,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取通知列表失败：{str(e)}'}), 500


@admin_bp.route('/notifications/stats', methods=['GET'])
@admin_required
def get_admin_notification_stats(admin_info):
    """获取管理员通知统计"""
    try:
        cur = mysql.connection.cursor()
        _ensure_admin_notification_table(cur)

        user_id = admin_info['user_id']
        cur.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'unread' THEN 1 ELSE 0 END) AS unread,
                SUM(CASE WHEN DATE(create_time) = CURDATE() AND status <> 'deleted' THEN 1 ELSE 0 END) AS today
            FROM admin_notifications
            WHERE user_id = %s AND status <> 'deleted'
        """, (user_id,))
        row = cur.fetchone() or {}
        cur.close()

        return jsonify({
            'code': 200,
            'msg': '获取通知统计成功',
            'data': {
                'total': row.get('total', 0) or 0,
                'unread': row.get('unread', 0) or 0,
                'today': row.get('today', 0) or 0
            }
        }), 200
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取通知统计失败：{str(e)}'}), 500


@admin_bp.route('/notifications/mark-read', methods=['PUT'])
@admin_required
def mark_admin_notifications_read(admin_info):
    """批量标记管理员通知已读"""
    try:
        data = request.get_json(force=True) or {}
        ids = data.get('notification_ids', [])
        if not isinstance(ids, list) or not ids:
            return jsonify({'code': 400, 'msg': '请提供 notification_ids'}), 400

        valid_ids = [int(i) for i in ids if str(i).isdigit()]
        if not valid_ids:
            return jsonify({'code': 400, 'msg': 'notification_ids 无效'}), 400

        cur = mysql.connection.cursor()
        _ensure_admin_notification_table(cur)

        user_id = admin_info['user_id']
        placeholders = ",".join(["%s"] * len(valid_ids))
        sql = f"""
            UPDATE admin_notifications
            SET status = 'read'
            WHERE user_id = %s
              AND id IN ({placeholders})
              AND status <> 'deleted'
        """
        cur.execute(sql, [user_id] + valid_ids)
        mysql.connection.commit()
        affected = cur.rowcount
        cur.close()

        return jsonify({'code': 200, 'msg': '标记已读成功', 'data': {'updated': affected}}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'标记已读失败：{str(e)}'}), 500


@admin_bp.route('/notifications/mark-all-read', methods=['PUT'])
@admin_required
def mark_all_admin_notifications_read(admin_info):
    """标记当前管理员全部通知为已读"""
    try:
        cur = mysql.connection.cursor()
        _ensure_admin_notification_table(cur)

        user_id = admin_info['user_id']
        cur.execute("""
            UPDATE admin_notifications
            SET status = 'read'
            WHERE user_id = %s
              AND status = 'unread'
        """, (user_id,))
        mysql.connection.commit()
        affected = cur.rowcount
        cur.close()

        return jsonify({'code': 200, 'msg': '全部标记已读成功', 'data': {'updated': affected}}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'全部标记已读失败：{str(e)}'}), 500


@admin_bp.route('/notifications', methods=['DELETE'])
@admin_required
def delete_admin_notifications(admin_info):
    """批量删除管理员通知（软删除）"""
    try:
        data = request.get_json(force=True) or {}
        ids = data.get('notification_ids', [])
        if not isinstance(ids, list) or not ids:
            return jsonify({'code': 400, 'msg': '请提供 notification_ids'}), 400

        valid_ids = [int(i) for i in ids if str(i).isdigit()]
        if not valid_ids:
            return jsonify({'code': 400, 'msg': 'notification_ids 无效'}), 400

        cur = mysql.connection.cursor()
        _ensure_admin_notification_table(cur)

        user_id = admin_info['user_id']
        placeholders = ",".join(["%s"] * len(valid_ids))
        sql = f"""
            UPDATE admin_notifications
            SET status = 'deleted'
            WHERE user_id = %s
              AND id IN ({placeholders})
        """
        cur.execute(sql, [user_id] + valid_ids)
        mysql.connection.commit()
        affected = cur.rowcount
        cur.close()

        return jsonify({'code': 200, 'msg': '删除通知成功', 'data': {'deleted': affected}}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'删除通知失败：{str(e)}'}), 500


def _resolve_download_item(cur, resource_type, resource_id):
    """
    根据资源类型与ID解析下载文件
    返回: {file_name, file_url} 或 None
    """
    if resource_type == 'expert_qualification':
        cur.execute("""
            SELECT material_name AS file_name, file_url
            FROM expert_qualifications
            WHERE id = %s
        """, (resource_id,))
        return cur.fetchone()

    if resource_type == 'team_qualification':
        cur.execute("""
            SELECT CONCAT(name, '-团队资质') AS file_name, qualification_file_url AS file_url
            FROM teams
            WHERE id = %s
        """, (resource_id,))
        return cur.fetchone()

    if resource_type == 'decision_attachment':
        cur.execute("""
            SELECT decision_file_name AS file_name, decision_file_url AS file_url
            FROM decisions
            WHERE id = %s
        """, (resource_id,))
        return cur.fetchone()

    if resource_type == 'task_attachment':
        cur.execute("""
            SELECT file_name, file_url
            FROM task_attachments
            WHERE id = %s
        """, (resource_id,))
        return cur.fetchone()

    return None


def _to_abs_upload_path(file_url):
    """
    将 /uploads/xxx 转换为上传目录绝对路径
    """
    if not file_url:
        return None
    upload_root = admin_bp.root_path
    # admin_bp.root_path = backend/app/routes, 回到 backend
    backend_dir = os.path.dirname(os.path.dirname(upload_root))
    uploads_dir = os.path.join(backend_dir, 'uploads')

    rel = file_url.strip()
    if rel.startswith('/uploads/'):
        rel = rel[len('/uploads/'):]
    elif rel.startswith('uploads/'):
        rel = rel[len('uploads/'):]

    abs_path = os.path.normpath(os.path.join(uploads_dir, rel))
    # 防止目录穿越
    if not abs_path.startswith(os.path.normpath(uploads_dir)):
        return None
    return abs_path


@admin_bp.route('/files/download', methods=['GET'])
@admin_required
def download_single_file(admin_info):
    """
    单文件下载
    参数:
      - resource_type: expert_qualification/team_qualification/decision_attachment/task_attachment
      - resource_id: 对应表主键ID
    """
    try:
        resource_type = request.args.get('resource_type', '').strip()
        resource_id = request.args.get('resource_id', '').strip()
        if not resource_type or not resource_id.isdigit():
            return jsonify({'code': 400, 'msg': '参数错误'}), 400

        cur = mysql.connection.cursor()
        row = _resolve_download_item(cur, resource_type, int(resource_id))
        cur.close()
        if not row or not row.get('file_url'):
            return jsonify({'code': 404, 'msg': '文件不存在'}), 404

        abs_path = _to_abs_upload_path(row.get('file_url'))
        if not abs_path or not os.path.exists(abs_path):
            return jsonify({'code': 404, 'msg': '文件不存在或未上传'}), 404

        download_name = row.get('file_name') or os.path.basename(abs_path)
        return send_file(abs_path, as_attachment=True, download_name=download_name)
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'下载失败：{str(e)}'}), 500


@admin_bp.route('/files/batch-download', methods=['POST'])
@admin_required
def download_batch_files(admin_info):
    """
    批量打包下载（zip）
    body:
    {
      "items": [{"resource_type":"task_attachment","resource_id":1}, ...]
    }
    """
    try:
        data = request.get_json(force=True) or {}
        items = data.get('items', [])
        if not isinstance(items, list) or not items:
            return jsonify({'code': 400, 'msg': 'items 不能为空'}), 400

        cur = mysql.connection.cursor()
        files_to_zip = []
        for item in items:
            resource_type = str(item.get('resource_type', '')).strip()
            resource_id = str(item.get('resource_id', '')).strip()
            if not resource_type or not resource_id.isdigit():
                continue
            row = _resolve_download_item(cur, resource_type, int(resource_id))
            if not row or not row.get('file_url'):
                continue
            abs_path = _to_abs_upload_path(row.get('file_url'))
            if abs_path and os.path.exists(abs_path):
                files_to_zip.append({
                    'path': abs_path,
                    'name': row.get('file_name') or os.path.basename(abs_path)
                })
        cur.close()

        if not files_to_zip:
            return jsonify({'code': 404, 'msg': '没有可下载的文件'}), 404

        temp_dir = tempfile.gettempdir()
        zip_name = f"admin-download-{datetime.now().strftime('%Y%m%d%H%M%S')}.zip"
        zip_path = os.path.join(temp_dir, zip_name)

        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            used_names = set()
            for item in files_to_zip:
                name = item['name']
                base, ext = os.path.splitext(name)
                idx = 1
                while name in used_names:
                    idx += 1
                    name = f"{base}_{idx}{ext}"
                used_names.add(name)
                zf.write(item['path'], arcname=name)

        @after_this_request
        def cleanup(response):
            try:
                if os.path.exists(zip_path):
                    os.remove(zip_path)
            except Exception:
                pass
            return response

        return send_file(zip_path, as_attachment=True, download_name=zip_name, mimetype='application/zip')
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'批量下载失败：{str(e)}'}), 500