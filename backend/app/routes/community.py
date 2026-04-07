"""
专家社区API路由
"""
from flask import Blueprint, request, jsonify
from app import mysql
from app.utils.auth import verify_token
from functools import wraps
import re
import json

# 创建蓝图
community_bp = Blueprint('community', __name__)


def _default_audit_config():
    return {
        'base_score': 100,
        'pass_score': 75,
        'review_score': 60,
        'ad_keywords': [
            '加v', '私聊', '返利', '兼职', '推广', '微信', 'qq', '联系', '咨询',
            '代理', '加盟', '投资', '理财', '贷款', '刷单', '赚钱', '月入', '日赚'
        ],
        'high_risk_keywords': ['色情', '暴力', '赌博', '毒品', '诈骗', '传销', '政治敏感']
    }


def _load_audit_config(cur):
    """
    从 warning_rules 中读取社区自动审核配置（rule_name=社区自动审核规则）
    """
    cfg = _default_audit_config()
    try:
        cur.execute("""
            SELECT rule_config
            FROM warning_rules
            WHERE rule_type = 'custom' AND rule_name = '社区自动审核规则'
            ORDER BY id DESC
            LIMIT 1
        """)
        row = cur.fetchone()
        if not row:
            return cfg
        raw = row.get('rule_config')
        if not raw:
            return cfg
        data = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(data, dict):
            return cfg
        for k in ['base_score', 'pass_score', 'review_score']:
            if k in data:
                try:
                    cfg[k] = int(data[k])
                except Exception:
                    pass
        for k in ['ad_keywords', 'high_risk_keywords']:
            if k in data and isinstance(data[k], list):
                cfg[k] = [str(x).strip() for x in data[k] if str(x).strip()]
        return cfg
    except Exception:
        return cfg


class CommunityAutoAuditEngine:
    """
    社区自动审核评分引擎（参考 dafen.py）
    - 高危违规：直接拒绝
    - 分数 >= 75：自动通过发布
    - 60 <= 分数 < 75：进入人工审核
    - 分数 < 60：自动拒绝
    """
    def __init__(self, config=None):
        cfg = config or _default_audit_config()
        self.base_score = int(cfg.get('base_score', 100))
        self.pass_score = int(cfg.get('pass_score', 75))
        self.review_score = int(cfg.get('review_score', 60))
        self.AD_KEYWORDS = cfg.get('ad_keywords') or _default_audit_config()['ad_keywords']
        self.HIGH_RISK_KEYWORDS = cfg.get('high_risk_keywords') or _default_audit_config()['high_risk_keywords']

    def _is_gibberish(self, content):
        content_lower = (content or '').lower()
        keyboard_patterns = [
            r'qwerty', r'asdfgh', r'zxcvbn', r'123456', r'abcdef',
            r'[qwertyuiop]{4,}', r'[asdfghjkl]{4,}', r'[zxcvbnm]{4,}'
        ]
        for pattern in keyboard_patterns:
            if re.search(pattern, content_lower):
                return True
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', content or ''))
        total_chars = len(content or '')
        if total_chars > 10 and chinese_chars / total_chars < 0.3:
            return True
        return False

    def _has_repeated_chars(self, content):
        return bool(re.search(r'(.)\1{5,}', content or ''))

    def score_content_validity(self, content):
        deduction = 0
        reasons = []
        text = (content or '').strip()
        if not text:
            return {'deduction': 40, 'reasons': ['内容为空']}
        n = len(text)
        if n < 5:
            deduction += 20
            reasons.append(f'内容过短({n}字，<5字)')
        elif n < 10:
            deduction += 10
            reasons.append(f'内容较短({n}字，5-10字)')
        if self._is_gibberish(text):
            deduction += 20
            reasons.append('检测到乱码/键盘序列')
        if self._has_repeated_chars(text):
            deduction += 15
            reasons.append('检测到连续重复字符≥6个')
        return {'deduction': min(deduction, 40), 'reasons': reasons}

    def score_ad_risk(self, content):
        text = (content or '').lower()
        matched = [kw for kw in self.AD_KEYWORDS if kw in text]
        cnt = len(matched)
        if cnt >= 3:
            return {'deduction': 30, 'reasons': [f'命中广告关键词≥3个({cnt}个)'], 'matched_keywords': matched}
        if cnt >= 2:
            return {'deduction': 20, 'reasons': [f'命中广告关键词≥2个({cnt}个)'], 'matched_keywords': matched}
        if cnt >= 1:
            return {'deduction': 10, 'reasons': [f'命中广告关键词≥1个({cnt}个)'], 'matched_keywords': matched}
        return {'deduction': 0, 'reasons': [], 'matched_keywords': matched}

    def score_violation_risk(self, content):
        text = (content or '').lower()
        hits = [kw for kw in self.HIGH_RISK_KEYWORDS if kw in text]
        is_high_risk = len(hits) > 0
        if is_high_risk:
            return {
                'deduction': 60,
                'reasons': [f"命中高危标签: {', '.join(hits)}"],
                'high_risk_tags': hits,
                'is_high_risk': True
            }
        return {'deduction': 0, 'reasons': [], 'high_risk_tags': [], 'is_high_risk': False}

    def calculate_total_score(self, content):
        v = self.score_content_validity(content)
        a = self.score_ad_risk(content)
        r = self.score_violation_risk(content)
        total_deduction = v['deduction'] + a['deduction'] + r['deduction']
        return {
            'base_score': self.base_score,
            'final_score': max(0, self.base_score - total_deduction),
            'total_deduction': total_deduction,
            'validity': v,
            'ad_risk': a,
            'violation_risk': r,
            'is_high_risk': r['is_high_risk']
        }

    def evaluate(self, text):
        score = self.calculate_total_score(text or '')
        final_score = score['final_score']
        if score['is_high_risk']:
            return {
                'status': 'rejected',
                'review_comment': '自动审核拒绝：命中高危违规内容',
                'score_result': score
            }
        if final_score >= self.pass_score:
            return {
                'status': 'published',
                'review_comment': '自动审核通过',
                'score_result': score
            }
        if final_score >= self.review_score:
            return {
                'status': 'pending',
                'review_comment': '自动审核：需人工复核',
                'score_result': score
            }
        return {
            'status': 'rejected',
            'review_comment': '自动审核拒绝：内容质量或风险评分不达标',
            'score_result': score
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
        
        kwargs['admin_info'] = user_info
        return f(*args, **kwargs)
    return decorated_function


# ============================================
# 话题相关接口
# ============================================

@community_bp.route('/topics', methods=['GET'])
@login_required
def get_topics(user_info):
    """
    获取话题列表
    支持分页、搜索、筛选
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        research_field = request.args.get('research_field', '')
        author_name = request.args.get('author_name', '').strip()
        start_date = request.args.get('start_date', '').strip()
        end_date = request.args.get('end_date', '').strip()
        sort_by = request.args.get('sort_by', 'time')  # time, hot
        
        # 构建查询条件
        where_conditions = ["ct.status = 'published'"]
        params = []
        
        if search:
            where_conditions.append("(ct.title LIKE %s OR ct.content LIKE %s)")
            search_pattern = f'%{search}%'
            params.extend([search_pattern, search_pattern])
        
        if research_field:
            where_conditions.append("ct.field = %s")
            params.append(research_field)

        if author_name:
            where_conditions.append("(u.username LIKE %s OR ei.real_name LIKE %s)")
            author_pattern = f'%{author_name}%'
            params.extend([author_pattern, author_pattern])

        if start_date:
            where_conditions.append("ct.create_time >= %s")
            params.append(f"{start_date} 00:00:00")
        if end_date:
            where_conditions.append("ct.create_time <= %s")
            params.append(f"{end_date} 23:59:59")
        
        where_clause = " AND ".join(where_conditions)
        
        # 排序
        order_by = "ct.create_time DESC"
        if sort_by == 'hot':
            order_by = "(ct.view_count + ct.comment_count * 2 + ct.like_count * 3) DESC"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM community_topics ct WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                ct.*,
                u.username as author_name,
                ei.real_name as author_real_name,
                ei.organization as author_org,
                (SELECT COUNT(*) FROM community_likes WHERE target_type = 'topic' AND target_id = ct.id) as like_count,
                (SELECT COUNT(*) FROM community_comments WHERE topic_id = ct.id) as comment_count
            FROM community_topics ct
            LEFT JOIN users u ON ct.author_id = u.id
            LEFT JOIN expert_info ei ON ct.author_id = ei.user_id
            WHERE {where_clause}
            ORDER BY {order_by}
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        topics = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取话题列表成功',
            'data': {
                'list': topics,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取话题列表失败：{str(e)}'}), 500


@community_bp.route('/topics/<int:topic_id>', methods=['GET'])
@login_required
def get_topic_detail(user_info, topic_id):
    """
    获取话题详情
    """
    try:
        cur = mysql.connection.cursor()
        
        # 查询话题基本信息
        cur.execute("""
            SELECT 
                ct.*,
                u.username as author_name,
                ei.real_name as author_real_name,
                ei.organization as author_org
            FROM community_topics ct
            LEFT JOIN users u ON ct.author_id = u.id
            LEFT JOIN expert_info ei ON ct.author_id = ei.user_id
            WHERE ct.id = %s
        """, (topic_id,))
        topic = cur.fetchone()
        
        if not topic:
            return jsonify({'code': 404, 'msg': '话题不存在'}), 404
        
        # 增加浏览量
        cur.execute("UPDATE community_topics SET view_count = view_count + 1 WHERE id = %s", (topic_id,))
        
        # 查询评论列表
        cur.execute("""
            SELECT 
                cc.*,
                u.username as commenter_name,
                ei.real_name as commenter_real_name,
                (SELECT COUNT(*) FROM community_likes cl WHERE cl.target_type = 'comment' AND cl.target_id = cc.id) AS like_count
            FROM community_comments cc
            LEFT JOIN users u ON cc.author_id = u.id
            LEFT JOIN expert_info ei ON cc.author_id = ei.user_id
            WHERE cc.topic_id = %s AND (cc.status = 'published' OR cc.author_id = %s)
            ORDER BY cc.create_time ASC
        """, (topic_id, user_info['user_id']))
        comments = cur.fetchall()

        # 标记当前用户对评论的点赞状态
        user_id = user_info['user_id']
        for comment in comments:
            cur.execute(
                "SELECT id FROM community_likes WHERE target_type = 'comment' AND target_id = %s AND user_id = %s",
                (comment['id'], user_id)
            )
            comment['is_liked'] = cur.fetchone() is not None
        
        # 查询点赞数
        cur.execute("SELECT COUNT(*) as count FROM community_likes WHERE target_type = 'topic' AND target_id = %s", (topic_id,))
        like_count = cur.fetchone()['count']
        
        # 查询当前用户是否已点赞
        cur.execute("SELECT id FROM community_likes WHERE target_type = 'topic' AND target_id = %s AND user_id = %s", (topic_id, user_id))
        is_liked = cur.fetchone() is not None
        
        # 查询当前用户是否已收藏
        cur.execute("SELECT id FROM community_favorites WHERE topic_id = %s AND user_id = %s", (topic_id, user_id))
        is_favorited = cur.fetchone() is not None
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取话题详情成功',
            'data': {
                'topic': topic,
                'comments': comments,
                'like_count': like_count,
                'is_liked': is_liked,
                'is_favorited': is_favorited
            }
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'获取话题详情失败：{str(e)}'}), 500


@community_bp.route('/topics', methods=['POST'])
@login_required
def create_topic(user_info):
    """
    发布话题
    """
    try:
        data = request.get_json()
        title = data.get('title')
        content = data.get('content')
        research_field = data.get('research_field', '')
        
        if not title or not content:
            return jsonify({'code': 400, 'msg': '话题标题和内容不能为空'}), 400
        
        cur = mysql.connection.cursor()
        author_id = user_info['user_id']
        
        # 自动审核（规则可配置）
        cfg = _load_audit_config(cur)
        audit = CommunityAutoAuditEngine(cfg).evaluate(f"{title}\n{content}")
        auto_status = audit['status']
        auto_review_comment = audit['review_comment']

        # 插入话题
        cur.execute("""
            INSERT INTO community_topics (title, content, field, author_id, status, review_comment, review_time)
            VALUES (%s, %s, %s, %s, %s, %s, NOW())
        """, (title, content, research_field, author_id, auto_status, auto_review_comment))
        
        topic_id = cur.lastrowid
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '话题发布成功' if auto_status == 'published' else ('话题已提交，等待人工审核' if auto_status == 'pending' else '话题未通过自动审核'),
            'data': {
                'topic_id': topic_id,
                'audit_status': auto_status,
                'audit_comment': auto_review_comment,
                'audit_score': audit['score_result']['final_score']
            }
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'发布话题失败：{str(e)}'}), 500


@community_bp.route('/topics/<int:topic_id>/like', methods=['POST'])
@login_required
def toggle_like(user_info, topic_id):
    """
    点赞/取消点赞话题
    """
    try:
        cur = mysql.connection.cursor()
        user_id = user_info['user_id']
        
        # 检查是否已点赞
        cur.execute(
            "SELECT id FROM community_likes WHERE target_type = 'topic' AND target_id = %s AND user_id = %s",
            (topic_id, user_id)
        )
        existing = cur.fetchone()
        
        if existing:
            # 取消点赞
            cur.execute("DELETE FROM community_likes WHERE target_type = 'topic' AND target_id = %s AND user_id = %s", (topic_id, user_id))
            action = '取消点赞'
        else:
            # 点赞
            cur.execute("INSERT INTO community_likes (target_type, target_id, user_id) VALUES ('topic', %s, %s)", (topic_id, user_id))
            action = '点赞'
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': f'{action}成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'{action}失败：{str(e)}'}), 500


@community_bp.route('/topics/<int:topic_id>/favorite', methods=['POST'])
@login_required
def toggle_favorite(user_info, topic_id):
    """
    收藏/取消收藏话题
    """
    try:
        cur = mysql.connection.cursor()
        user_id = user_info['user_id']
        
        # 检查是否已收藏
        cur.execute("SELECT id FROM community_favorites WHERE topic_id = %s AND user_id = %s", (topic_id, user_id))
        existing = cur.fetchone()
        
        if existing:
            # 取消收藏
            cur.execute("DELETE FROM community_favorites WHERE topic_id = %s AND user_id = %s", (topic_id, user_id))
            action = '取消收藏'
        else:
            # 收藏
            cur.execute("INSERT INTO community_favorites (topic_id, user_id) VALUES (%s, %s)", (topic_id, user_id))
            action = '收藏'
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': f'{action}成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'{action}失败：{str(e)}'}), 500


# ============================================
# 评论相关接口
# ============================================

@community_bp.route('/topics/<int:topic_id>/comments', methods=['POST'])
@login_required
def create_comment(user_info, topic_id):
    """
    发表评论
    """
    try:
        data = request.get_json()
        content = data.get('content')
        parent_id = data.get('parent_id')  # 回复的评论ID（可选）
        
        if not content or not content.strip():
            return jsonify({'code': 400, 'msg': '评论内容不能为空'}), 400
        
        cur = mysql.connection.cursor()
        commenter_id = user_info['user_id']
        
        # 检查话题是否存在
        cur.execute("SELECT id FROM community_topics WHERE id = %s", (topic_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '话题不存在'}), 404
        
        # 自动审核评论内容（规则可配置）
        cfg = _load_audit_config(cur)
        audit = CommunityAutoAuditEngine(cfg).evaluate(content.strip())
        auto_status = audit['status']

        # 插入评论
        cur.execute("""
            INSERT INTO community_comments (topic_id, author_id, content, parent_id, status)
            VALUES (%s, %s, %s, %s, %s)
        """, (topic_id, commenter_id, content.strip(), parent_id, auto_status))
        
        comment_id = cur.lastrowid
        
        # 仅已发布评论计入评论数
        if auto_status == 'published':
            cur.execute("UPDATE community_topics SET comment_count = comment_count + 1 WHERE id = %s", (topic_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '评论发布成功' if auto_status == 'published' else ('评论提交成功，等待审核' if auto_status == 'pending' else '评论未通过自动审核'),
            'data': {
                'comment_id': comment_id,
                'audit_status': auto_status,
                'audit_comment': audit['review_comment'],
                'audit_score': audit['score_result']['final_score']
            }
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'发表评论失败：{str(e)}'}), 500


@community_bp.route('/comments/<int:comment_id>/like', methods=['POST'])
@login_required
def toggle_comment_like(user_info, comment_id):
    """
    点赞/取消点赞评论
    """
    action = '操作'
    try:
        cur = mysql.connection.cursor()
        user_id = user_info['user_id']

        # 检查评论是否存在
        cur.execute("SELECT id FROM community_comments WHERE id = %s", (comment_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '评论不存在'}), 404

        cur.execute(
            "SELECT id FROM community_likes WHERE target_type = 'comment' AND target_id = %s AND user_id = %s",
            (comment_id, user_id)
        )
        existing = cur.fetchone()

        if existing:
            cur.execute(
                "DELETE FROM community_likes WHERE target_type = 'comment' AND target_id = %s AND user_id = %s",
                (comment_id, user_id)
            )
            action = '取消点赞'
        else:
            cur.execute(
                "INSERT INTO community_likes (target_type, target_id, user_id) VALUES ('comment', %s, %s)",
                (comment_id, user_id)
            )
            action = '点赞'

        mysql.connection.commit()
        cur.close()
        return jsonify({'code': 200, 'msg': f'{action}成功'}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'{action}失败：{str(e)}'}), 500


# ============================================
# 管理员社区管理接口
# ============================================

@community_bp.route('/topics/<int:topic_id>/report', methods=['POST'])
@login_required
def report_topic(user_info, topic_id):
    """
    举报话题
    """
    try:
        data = request.get_json(force=True) or {}
        reason = (data.get('reason') or '').strip()
        if not reason:
            return jsonify({'code': 400, 'msg': '举报原因不能为空'}), 400

        cur = mysql.connection.cursor()
        reporter_id = user_info['user_id']

        cur.execute("SELECT id FROM community_topics WHERE id = %s AND status <> 'deleted'", (topic_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '话题不存在'}), 404

        cur.execute("""
            SELECT id
            FROM community_reports
            WHERE reporter_id = %s
              AND target_type = 'topic'
              AND target_id = %s
              AND status = 'pending'
            LIMIT 1
        """, (reporter_id, topic_id))
        if cur.fetchone():
            cur.close()
            return jsonify({'code': 400, 'msg': '已提交举报，请勿重复提交'}), 400

        cur.execute("""
            INSERT INTO community_reports (reporter_id, target_type, target_id, reason, status)
            VALUES (%s, 'topic', %s, %s, 'pending')
        """, (reporter_id, topic_id, reason))

        report_id = cur.lastrowid
        mysql.connection.commit()
        cur.close()

        return jsonify({'code': 200, 'msg': '举报提交成功', 'data': {'report_id': report_id}}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'举报提交失败：{str(e)}'}), 500


@community_bp.route('/comments/<int:comment_id>/report', methods=['POST'])
@login_required
def report_comment(user_info, comment_id):
    """
    举报评论
    """
    try:
        data = request.get_json(force=True) or {}
        reason = (data.get('reason') or '').strip()
        if not reason:
            return jsonify({'code': 400, 'msg': '举报原因不能为空'}), 400

        cur = mysql.connection.cursor()
        reporter_id = user_info['user_id']

        cur.execute("SELECT id FROM community_comments WHERE id = %s AND status <> 'deleted'", (comment_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '评论不存在'}), 404

        cur.execute("""
            SELECT id
            FROM community_reports
            WHERE reporter_id = %s
              AND target_type = 'comment'
              AND target_id = %s
              AND status = 'pending'
            LIMIT 1
        """, (reporter_id, comment_id))
        if cur.fetchone():
            cur.close()
            return jsonify({'code': 400, 'msg': '已提交举报，请勿重复提交'}), 400

        cur.execute("""
            INSERT INTO community_reports (reporter_id, target_type, target_id, reason, status)
            VALUES (%s, 'comment', %s, %s, 'pending')
        """, (reporter_id, comment_id, reason))

        report_id = cur.lastrowid
        mysql.connection.commit()
        cur.close()

        return jsonify({'code': 200, 'msg': '举报提交成功', 'data': {'report_id': report_id}}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'举报提交失败：{str(e)}'}), 500


@community_bp.route('/admin/topics', methods=['GET'])
@admin_required
def admin_get_topics(admin_info):
    """
    管理员获取话题列表（包括待审核的）
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        status = request.args.get('status', '')  # pending, published, rejected, deleted
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if search:
            where_conditions.append("(ct.title LIKE %s OR ct.content LIKE %s)")
            search_pattern = f'%{search}%'
            params.extend([search_pattern, search_pattern])
        
        if status:
            where_conditions.append("ct.status = %s")
            params.append(status)
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM community_topics ct WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                ct.*,
                u.username as author_name,
                ei.real_name as author_real_name,
                ei.organization as author_org
            FROM community_topics ct
            LEFT JOIN users u ON ct.author_id = u.id
            LEFT JOIN expert_info ei ON ct.author_id = ei.user_id
            WHERE {where_clause}
            ORDER BY ct.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        topics = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取话题列表成功',
            'data': {
                'list': topics,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取话题列表失败：{str(e)}'}), 500


@community_bp.route('/admin/topics/<int:topic_id>/review', methods=['POST'])
@admin_required
def admin_review_topic(admin_info, topic_id):
    """
    审核话题
    """
    try:
        data = request.get_json()
        action = data.get('action')  # approve, reject
        reason = data.get('reason', '')
        
        if action not in ['approve', 'reject']:
            return jsonify({'code': 400, 'msg': '无效的操作'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查话题是否存在
        cur.execute("SELECT id, status FROM community_topics WHERE id = %s", (topic_id,))
        topic = cur.fetchone()
        
        if not topic:
            cur.close()
            return jsonify({'code': 404, 'msg': '话题不存在'}), 404
        
        if topic['status'] not in ['pending', 'rejected']:
            cur.close()
            return jsonify({'code': 400, 'msg': f'话题状态为{topic["status"]}，不能审核'}), 400
        
        # 更新话题状态
        new_status = 'published' if action == 'approve' else 'rejected'
        cur.execute("UPDATE community_topics SET status = %s WHERE id = %s", (new_status, topic_id))
        
        # 如果是拒绝，记录拒绝原因
        if action == 'reject' and reason:
            # 这里可以添加记录拒绝原因的逻辑，例如发送通知给作者
            pass
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '审核成功',
            'data': {'status': new_status}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'审核失败：{str(e)}'}), 500


@community_bp.route('/admin/topics/<int:topic_id>/pin', methods=['POST'])
@admin_required
def admin_pin_topic(admin_info, topic_id):
    """
    置顶/取消置顶话题
    """
    try:
        data = request.get_json()
        is_pinned = data.get('is_pinned', False)
        
        cur = mysql.connection.cursor()
        
        # 检查话题是否存在
        cur.execute("SELECT id FROM community_topics WHERE id = %s", (topic_id,))
        if not cur.fetchone():
            cur.close()
            return jsonify({'code': 404, 'msg': '话题不存在'}), 404
        
        # 更新置顶状态
        cur.execute("UPDATE community_topics SET is_pinned = %s WHERE id = %s", (is_pinned, topic_id))
        
        mysql.connection.commit()
        cur.close()
        
        action = "置顶" if is_pinned else "取消置顶"
        return jsonify({
            'code': 200,
            'msg': f'{action}成功'
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'操作失败：{str(e)}'}), 500


@community_bp.route('/admin/comments', methods=['GET'])
@admin_required
def admin_get_comments(admin_info):
    """
    管理员获取评论列表
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        status = request.args.get('status', '')
        topic_id = request.args.get('topic_id')
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if status:
            where_conditions.append("cc.status = %s")
            params.append(status)
        
        if topic_id:
            where_conditions.append("cc.topic_id = %s")
            params.append(topic_id)
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM community_comments cc WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                cc.*,
                u.username as author_name,
                ei.real_name as author_real_name,
                ct.title as topic_title
            FROM community_comments cc
            LEFT JOIN users u ON cc.author_id = u.id
            LEFT JOIN expert_info ei ON cc.author_id = ei.user_id
            LEFT JOIN community_topics ct ON cc.topic_id = ct.id
            WHERE {where_clause}
            ORDER BY cc.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        comments = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取评论列表成功',
            'data': {
                'list': comments,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取评论列表失败：{str(e)}'}), 500


@community_bp.route('/admin/comments/<int:comment_id>/review', methods=['POST'])
@admin_required
def admin_review_comment(admin_info, comment_id):
    """
    审核评论
    """
    try:
        data = request.get_json()
        action = data.get('action')  # approve, reject
        
        if action not in ['approve', 'reject']:
            return jsonify({'code': 400, 'msg': '无效的操作'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查评论是否存在
        cur.execute("SELECT id, status FROM community_comments WHERE id = %s", (comment_id,))
        comment = cur.fetchone()
        
        if not comment:
            cur.close()
            return jsonify({'code': 404, 'msg': '评论不存在'}), 404
        
        old_status = comment['status']
        # 更新评论状态
        new_status = 'published' if action == 'approve' else 'rejected'
        cur.execute("UPDATE community_comments SET status = %s WHERE id = %s", (new_status, comment_id))

        # 同步更新话题评论计数（仅 published 计数）
        if old_status != 'published' and new_status == 'published':
            cur.execute("""
                UPDATE community_topics
                SET comment_count = comment_count + 1
                WHERE id = (SELECT topic_id FROM community_comments WHERE id = %s)
            """, (comment_id,))
        elif old_status == 'published' and new_status != 'published':
            cur.execute("""
                UPDATE community_topics
                SET comment_count = GREATEST(comment_count - 1, 0)
                WHERE id = (SELECT topic_id FROM community_comments WHERE id = %s)
            """, (comment_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '审核成功',
            'data': {'status': new_status}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'审核失败：{str(e)}'}), 500


@community_bp.route('/admin/reports', methods=['GET'])
@admin_required
def admin_get_reports(admin_info):
    """
    获取举报列表
    """
    try:
        cur = mysql.connection.cursor()
        
        # 获取查询参数
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        status = request.args.get('status', '')
        
        # 构建查询条件
        where_conditions = []
        params = []
        
        if status:
            where_conditions.append("cr.status = %s")
            params.append(status)
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        # 查询总数
        count_sql = f"SELECT COUNT(*) as total FROM community_reports cr WHERE {where_clause}"
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']
        
        # 查询列表
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT 
                cr.*,
                u.username as reporter_name
            FROM community_reports cr
            LEFT JOIN users u ON cr.reporter_id = u.id
            WHERE {where_clause}
            ORDER BY cr.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        reports = cur.fetchall()
        
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '获取举报列表成功',
            'data': {
                'list': reports,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取举报列表失败：{str(e)}'}), 500


@community_bp.route('/admin/reports/<int:report_id>/process', methods=['POST'])
@admin_required
def admin_process_report(admin_info, report_id):
    """
    处理举报
    """
    try:
        data = request.get_json()
        action = data.get('action')  # process, reject
        
        if action not in ['process', 'reject']:
            return jsonify({'code': 400, 'msg': '无效的操作'}), 400
        
        cur = mysql.connection.cursor()
        
        # 检查举报是否存在
        cur.execute("SELECT * FROM community_reports WHERE id = %s", (report_id,))
        report = cur.fetchone()
        
        if not report:
            cur.close()
            return jsonify({'code': 404, 'msg': '举报不存在'}), 404
        
        # 更新举报状态
        new_status = 'processed' if action == 'process' else 'rejected'
        cur.execute("UPDATE community_reports SET status = %s WHERE id = %s", (new_status, report_id))
        
        # 如果是处理举报，根据举报类型执行相应操作
        if action == 'process':
            target_type = report['target_type']
            target_id = report['target_id']
            
            if target_type == 'topic':
                # 删除话题
                cur.execute("UPDATE community_topics SET status = 'deleted' WHERE id = %s", (target_id,))
            elif target_type == 'comment':
                # 删除评论
                cur.execute("UPDATE community_comments SET status = 'deleted' WHERE id = %s", (target_id,))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({
            'code': 200,
            'msg': '处理成功',
            'data': {'status': new_status}
        }), 200
        
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'处理失败：{str(e)}'}), 500


@community_bp.route('/admin/audit-config', methods=['GET'])
@admin_required
def admin_get_audit_config(admin_info):
    """
    获取社区自动审核规则配置
    """
    try:
        cur = mysql.connection.cursor()
        cfg = _load_audit_config(cur)
        cur.close()
        return jsonify({'code': 200, 'msg': '获取配置成功', 'data': cfg}), 200
    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取配置失败：{str(e)}'}), 500


@community_bp.route('/admin/audit-config', methods=['PUT'])
@admin_required
def admin_update_audit_config(admin_info):
    """
    更新社区自动审核规则配置（存储到 warning_rules）
    """
    try:
        data = request.get_json(force=True) or {}
        cfg = _default_audit_config()

        for k in ['base_score', 'pass_score', 'review_score']:
            if k in data:
                cfg[k] = int(data[k])
        for k in ['ad_keywords', 'high_risk_keywords']:
            val = data.get(k, cfg[k])
            if isinstance(val, str):
                val = [x.strip() for x in val.split(',') if x.strip()]
            if isinstance(val, list):
                cfg[k] = [str(x).strip() for x in val if str(x).strip()]

        # 校验阈值
        if cfg['base_score'] <= 0:
            return jsonify({'code': 400, 'msg': 'base_score 必须大于0'}), 400
        if not (0 <= cfg['review_score'] <= cfg['pass_score'] <= cfg['base_score']):
            return jsonify({'code': 400, 'msg': '阈值需满足 0 <= review_score <= pass_score <= base_score'}), 400

        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT id FROM warning_rules
            WHERE rule_type = 'custom' AND rule_name = '社区自动审核规则'
            ORDER BY id DESC
            LIMIT 1
        """)
        row = cur.fetchone()
        cfg_json = json.dumps(cfg, ensure_ascii=False)
        if row:
            cur.execute("""
                UPDATE warning_rules
                SET rule_config = %s, update_time = NOW()
                WHERE id = %s
            """, (cfg_json, row['id']))
        else:
            cur.execute("""
                INSERT INTO warning_rules (rule_name, rule_type, rule_config, is_enabled, creator_id, create_time)
                VALUES ('社区自动审核规则', 'custom', %s, 1, %s, NOW())
            """, (cfg_json, admin_info['user_id']))
        mysql.connection.commit()
        cur.close()

        return jsonify({'code': 200, 'msg': '更新配置成功', 'data': cfg}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'code': 500, 'msg': f'更新配置失败：{str(e)}'}), 500


# ============================================
# 我的话题 / 我的收藏
# ============================================

@community_bp.route('/my/topics', methods=['GET'])
@login_required
def get_my_topics(user_info):
    """
    获取当前专家自己的话题列表（支持分页）
    """
    try:
        cur = mysql.connection.cursor()

        user_id = user_info['user_id']
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        status = request.args.get('status', '').strip()  # 可选：pending/published/rejected/deleted

        where_conditions = ["ct.author_id = %s"]
        params = [user_id]

        if status:
            where_conditions.append("ct.status = %s")
            params.append(status)
        else:
            # 默认排除已删除
            where_conditions.append("ct.status <> 'deleted'")

        where_clause = " AND ".join(where_conditions)

        # 统计总数
        count_sql = f"""
            SELECT COUNT(*) AS total
            FROM community_topics ct
            WHERE {where_clause}
        """
        cur.execute(count_sql, params)
        total = cur.fetchone()['total']

        # 列表查询
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT
                ct.*,
                u.username AS author_name,
                ei.real_name AS author_real_name,
                ei.organization AS author_org,
                (SELECT COUNT(*) FROM community_likes WHERE target_type = 'topic' AND target_id = ct.id) AS like_count,
                (SELECT COUNT(*) FROM community_comments WHERE topic_id = ct.id) AS comment_count
            FROM community_topics ct
            LEFT JOIN users u ON ct.author_id = u.id
            LEFT JOIN expert_info ei ON ct.author_id = ei.user_id
            WHERE {where_clause}
            ORDER BY ct.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, params + [per_page, offset])
        topics = cur.fetchall()

        cur.close()

        return jsonify({
            'code': 200,
            'msg': '获取我的话题成功',
            'data': {
                'list': topics,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取我的话题失败：{str(e)}'}), 500


@community_bp.route('/my/favorites', methods=['GET'])
@login_required
def get_my_favorites(user_info):
    """
    获取当前专家收藏的话题列表（支持分页）
    """
    try:
        cur = mysql.connection.cursor()

        user_id = user_info['user_id']
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))

        # 只展示未删除且已发布的话题
        where_clause = "ct.status = 'published' AND ct.status <> 'deleted'"

        # 统计总数
        count_sql = f"""
            SELECT COUNT(*) AS total
            FROM community_favorites cf
            JOIN community_topics ct ON cf.topic_id = ct.id
            WHERE cf.user_id = %s AND {where_clause}
        """
        cur.execute(count_sql, (user_id,))
        total = cur.fetchone()['total']

        # 列表查询
        offset = (page - 1) * per_page
        list_sql = f"""
            SELECT
                ct.*,
                cf.create_time AS favorite_time,
                u.username AS author_name,
                ei.real_name AS author_real_name,
                ei.organization AS author_org,
                (SELECT COUNT(*) FROM community_likes WHERE target_type = 'topic' AND target_id = ct.id) AS like_count,
                (SELECT COUNT(*) FROM community_comments WHERE topic_id = ct.id) AS comment_count
            FROM community_favorites cf
            JOIN community_topics ct ON cf.topic_id = ct.id
            LEFT JOIN users u ON ct.author_id = u.id
            LEFT JOIN expert_info ei ON ct.author_id = ei.user_id
            WHERE cf.user_id = %s AND {where_clause}
            ORDER BY cf.create_time DESC
            LIMIT %s OFFSET %s
        """
        cur.execute(list_sql, (user_id, per_page, offset))
        favorites = cur.fetchall()

        cur.close()

        return jsonify({
            'code': 200,
            'msg': '获取收藏列表成功',
            'data': {
                'list': favorites,
                'total': total,
                'page': page,
                'per_page': per_page,
                'total_pages': (total + per_page - 1) // per_page
            }
        }), 200

    except Exception as e:
        return jsonify({'code': 500, 'msg': f'获取收藏列表失败：{str(e)}'}), 500
