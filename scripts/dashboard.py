#!/usr/bin/env python3
"""
Auto-Learner 管理面板
提供前端UI查看学习进度、日志、配置等信息
"""

import os
import sys
import hashlib
import secrets
import re
from functools import wraps
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, jsonify, request, session, redirect, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from config import LLM, SEARXNG, LEARNING, PATHS, QUALITY_THRESHOLDS
from logger import logger

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')

app = Flask(__name__, 
            template_folder=TEMPLATES_DIR,
            static_folder=STATIC_DIR,
            static_url_path='/static')
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.secret_key = secrets.token_hex(32)

DASHBOARD_USERS: Dict[str, Dict] = {}
DASHBOARD_ENABLED = os.environ.get("DASHBOARD_ENABLED", "true").lower() == "true"
DASHBOARD_USER = os.environ.get("DASHBOARD_USER", "admin")
DASHBOARD_PASSWORD = os.environ.get("DASHBOARD_PASSWORD", "")
DASHBOARD_PASSWORD_HASH = generate_password_hash(DASHBOARD_PASSWORD) if DASHBOARD_PASSWORD else None

@app.after_request
def add_security_headers(response):
    """添加安全响应头"""
    csp = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; font-src 'self' data:"
    response.headers['Content-Security-Policy'] = csp
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response


def escape_html(text: str) -> str:
    """HTML转义，防止XSS"""
    if not text:
        return ""
    html_escape_table = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#x27;",
        "/": "&#x2F;",
    }
    return "".join(html_escape_table.get(c, c) for c in str(text))


def require_auth(f):
    """认证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not DASHBOARD_ENABLED:
            return jsonify({'error': 'Dashboard disabled'}), 403
        
        if not session.get('authenticated'):
            if request.is_json:
                return jsonify({'error': 'Unauthorized'}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/login')
def login():
    """登录页面"""
    if session.get('authenticated'):
        return redirect(url_for('index'))
    return render_template('login.html', 
                          error=request.args.get('error'),
                          dashboard_user=DASHBOARD_USER)


@app.route('/api/login', methods=['POST'])
def api_login():
    """登录API"""
    if not DASHBOARD_ENABLED:
        return jsonify({'error': 'Dashboard disabled'}), 403
    
    data = request.get_json() or {}
    username = data.get('username', '')
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    if username == DASHBOARD_USER and DASHBOARD_PASSWORD_HASH:
        if check_password_hash(DASHBOARD_PASSWORD_HASH, password):
            session['authenticated'] = True
            session['login_time'] = datetime.now().isoformat()
            return jsonify({'success': True})
    
    return jsonify({'error': 'Invalid credentials'}), 401


@app.route('/api/logout', methods=['POST'])
def api_logout():
    """登出API"""
    session.clear()
    return jsonify({'success': True})


@app.route('/api/check-auth')
def check_auth():
    """检查认证状态"""
    return jsonify({
        'authenticated': session.get('authenticated', False),
        'user': DASHBOARD_USER if session.get('authenticated') else None
    })


@app.route('/')
@require_auth
def index():
    """主页"""
    return render_template('dashboard.html', 
                          version='8.0',
                          user=session.get('user', DASHBOARD_USER))


@app.route('/api/stats')
@require_auth
def get_stats():
    """获取统计信息"""
    try:
        from knowledge_graph import KnowledgeGraph
        from topic_manager import load_topics
        
        kg = KnowledgeGraph()
        summary = kg.get_summary()
        topics = load_topics()
        
        topic_list = topics.get('topics', [])
        learned_count = sum(1 for t in topic_list if t.get('learned_count', 0) > 0)
        
        return jsonify({
            'topics': summary.get('topics', 0),
            'categories': summary.get('categories', 0),
            'concepts': _count_concepts(kg),
            'practices': _count_practices(kg),
            'skills': _count_skills(kg),
            'templates': _count_templates(kg),
            'total_topics': len(topic_list),
            'learned_topics': learned_count,
            'cache_stats': _get_cache_stats()
        })
    except Exception as e:
        logger.error(f"Stats error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/config/<config_type>')
@require_auth
def get_config(config_type):
    """获取配置信息"""
    configs = {
        'llm': LLM,
        'search': SEARXNG,
        'learning': LEARNING,
        'quality': QUALITY_THRESHOLDS
    }
    
    if config_type in configs:
        config = _sanitize_config(configs[config_type])
        return jsonify(config)
    
    return jsonify({'error': 'Config not found'}), 404


@app.route('/api/knowledge/graph')
@require_auth
def get_knowledge_graph():
    """获取知识图谱信息"""
    try:
        from knowledge_graph import KnowledgeGraph
        
        kg = KnowledgeGraph()
        data = kg.data
        
        category_details = []
        total_concepts = 0
        total_practices = 0
        
        for cat_id, cat in data.get('categories', {}).items():
            topics = cat.get('topics', [])
            concepts = sum(len(t.get('concepts', [])) for t in topics)
            practices = sum(len(t.get('practices', [])) for t in topics)
            total_concepts += concepts
            total_practices += practices
            
            category_details.append({
                'id': escape_html(cat_id),
                'name': escape_html(cat.get('name', cat_id)),
                'topics': len(topics),
                'concepts': concepts,
                'practices': practices
            })
        
        return jsonify({
            'categories': len(data.get('categories', {})),
            'topics': sum(len(cat.get('topics', [])) for cat in data.get('categories', {}).values()),
            'concepts': total_concepts,
            'practices': total_practices,
            'last_updated': escape_html(data.get('last_updated', '')),
            'category_details': category_details
        })
    except Exception as e:
        logger.error(f"Knowledge graph error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/knowledge/topic/<category>/<topic_name>')
@require_auth
def get_topic_detail(category: str, topic_name: str):
    """获取主题详情"""
    try:
        from knowledge_graph import KnowledgeGraph
        from urllib.parse import unquote
        
        topic_name = unquote(topic_name)
        kg = KnowledgeGraph()
        
        topic = kg.find_topic_by_name(category, topic_name)
        if not topic:
            return jsonify({'error': 'Topic not found'}), 404
        
        return jsonify({
            'name': escape_html(topic.get('name', '')),
            'category': escape_html(category),
            'concepts': _sanitize_list(topic.get('concepts', [])),
            'practices': _sanitize_list(topic.get('practices', [])),
            'learned_count': topic.get('learned_count', 0),
            'quality_score': topic.get('quality_score', 0),
            'last_learned': escape_html(topic.get('last_learned', ''))
        })
    except Exception as e:
        logger.error(f"Topic detail error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/topics')
@require_auth
def get_topics():
    """获取主题列表"""
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 20))
        search = request.args.get('search', '').strip()
        
        from topic_manager import load_topics
        
        topics = load_topics()
        topic_list = topics.get('topics', [])
        
        if search:
            search_lower = search.lower()
            topic_list = [t for t in topic_list if search_lower in t.get('name', '').lower()]
        
        total = len(topic_list)
        start = (page - 1) * limit
        end = start + limit
        paginated = topic_list[start:end]
        
        return jsonify({
            'topics': [_sanitize_topic(t) for t in paginated],
            'total': total,
            'page': page,
            'limit': limit,
            'pages': (total + limit - 1) // limit
        })
    except Exception as e:
        logger.error(f"Topics error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/logs')
@require_auth
def get_logs():
    """获取日志"""
    limit = min(int(request.args.get('limit', 100)), 500)
    level = request.args.get('level', 'all').upper()
    search = request.args.get('search', '').strip()
    
    try:
        log_file = os.path.join(PATHS.get('skill_dir', '.'), 'logs', 'auto-learner.log')
        logs = []
        
        if os.path.exists(log_file):
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                for line in reversed(lines[-limit*3:]):
                    parsed = _parse_log_line(line)
                    if parsed:
                        if level != 'ALL' and parsed.get('level', '').upper() != level:
                            continue
                        if search and search.lower() not in parsed.get('message', '').lower():
                            continue
                        logs.append(parsed)
                        if len(logs) >= limit:
                            break
        
        return jsonify({'logs': logs, 'total': len(logs)})
    except Exception as e:
        logger.error(f"Logs error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/skills')
@require_auth
def get_skills():
    """获取技能列表"""
    try:
        from knowledge_graph import KnowledgeGraph
        
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        
        kg = KnowledgeGraph()
        skills = kg.data.get('skills', [])
        
        total = len(skills)
        start = (page - 1) * limit
        end = start + limit
        paginated = skills[start:end]
        
        return jsonify({
            'skills': [{
                'name': escape_html(s.get('name', '')),
                'type': escape_html(s.get('type', '')),
                'created': escape_html(s.get('created_at', ''))
            } for s in paginated],
            'total': total,
            'page': page,
            'limit': limit,
            'pages': (total + limit - 1) // limit if total > 0 else 0
        })
    except Exception as e:
        logger.error(f"Skills error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/health')
def health_check():
    """健康检查"""
    health_info = {
        'status': 'ok',
        'timestamp': datetime.now().isoformat(),
        'uptime': _get_uptime()
    }
    
    try:
        from llm_client import _llm_circuit_breaker
        cb_stats = _llm_circuit_breaker.get_stats()
        health_info['circuit_breaker'] = cb_stats
        
        if cb_stats.get('state') == 'OPEN':
            health_info['status'] = 'degraded'
    except:
        pass
    
    return jsonify(health_info)


def _sanitize_config(config: Dict) -> Dict:
    """清理配置中的敏感信息"""
    sanitized = {}
    for key, value in config.items():
        if key == 'api_key' and value:
            sanitized[key] = value[:10] + '...' if len(str(value)) > 10 else '***'
        elif key == 'password' and value:
            sanitized[key] = '***'
        else:
            sanitized[key] = value
    return sanitized


def _sanitize_list(items: List) -> List:
    """清理列表数据"""
    if isinstance(items, list):
        return [escape_html(str(item)) if not isinstance(item, dict) else {
            k: escape_html(str(v)) for k, v in item.items()
        } for item in items]
    return []


def _sanitize_topic(topic: Dict) -> Dict:
    """清理主题数据"""
    return {
        'name': escape_html(topic.get('name', '')),
        'learned_count': topic.get('learned_count', 0),
        'quality_score': round(topic.get('quality_score', 0), 2),
        'last_learned': escape_html(topic.get('last_learned', '从未'))
    }


def _count_concepts(kg) -> int:
    """统计概念数"""
    return sum(
        len(t.get('concepts', []))
        for cat in kg.data.get('categories', {}).values()
        for t in cat.get('topics', [])
    )


def _count_practices(kg) -> int:
    """统计实践数"""
    return sum(
        len(t.get('practices', []))
        for cat in kg.data.get('categories', {}).values()
        for t in cat.get('topics', [])
    )


def _count_templates(kg) -> int:
    """统计模板数"""
    return len(kg.data.get('entities', {}).get('templates', []))


def _count_skills(kg) -> int:
    """统计技能数"""
    return len(kg.data.get('skills', []))


def _get_cache_stats() -> Dict:
    """获取缓存统计"""
    try:
        from cache_manager import get_cache_stats
        return get_cache_stats()
    except:
        return {}


def _parse_log_line(line: str) -> Optional[Dict]:
    """解析日志行"""
    try:
        parts = line.strip().split(' - ', 3)
        if len(parts) >= 4:
            return {
                'time': escape_html(parts[0]),
                'module': escape_html(parts[1]),
                'level': escape_html(parts[2]),
                'message': escape_html(parts[3])
            }
        elif len(parts) >= 3:
            return {
                'time': escape_html(parts[0]),
                'module': '',
                'level': escape_html(parts[1]),
                'message': escape_html(parts[2])
            }
        return {'time': '', 'level': 'INFO', 'message': escape_html(line.strip())}
    except:
        return None


_start_time = datetime.now()


def _get_uptime() -> str:
    """获取运行时间"""
    delta = datetime.now() - _start_time
    hours, remainder = divmod(int(delta.total_seconds()), 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}h {minutes}m {seconds}s"


def run_dashboard(port: int = 5000, debug: bool = False):
    """运行管理面板"""
    if not DASHBOARD_ENABLED:
        print("[WARNING] Dashboard is disabled. Set DASHBOARD_ENABLED=true to enable.")
    
    if not DASHBOARD_PASSWORD:
        print("[WARNING] No dashboard password set. Set DASHBOARD_PASSWORD env var for security.")
    
    print(f"Starting Auto-Learner Dashboard on http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=debug)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Auto-Learner Dashboard')
    parser.add_argument('--port', type=int, default=5000, help='Port to run on')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    args = parser.parse_args()
    
    run_dashboard(args.port, args.debug)
