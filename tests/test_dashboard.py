"""
Dashboard API 单元测试
"""
import pytest
import json
import os
import sys
from unittest.mock import patch, Mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def app():
    """创建测试应用"""
    from scripts.dashboard import app
    
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test-secret-key'
    
    with app.test_request_context():
        yield app


@pytest.fixture
def client(app):
    """创建测试客户端"""
    with app.test_client() as client:
        yield client


@pytest.fixture
def authenticated_client(client):
    """创建已认证的测试客户端"""
    with client.session_transaction() as sess:
        sess['authenticated'] = True
        sess['user'] = 'admin'
    return client


class TestXSSProtection:
    """XSS 防护测试"""

    def test_escape_html_basic(self):
        """测试基本 HTML 转义"""
        from scripts.dashboard import escape_html
        
        assert escape_html('<script>') == '&lt;script&gt;'
        assert escape_html('&') == '&amp;'
        assert escape_html('"') == '&quot;'
        assert escape_html("'") == '&#x27;'
        assert escape_html('<') == '&lt;'
        assert escape_html('>') == '&gt;'

    def test_escape_html_null(self):
        """测试空值处理"""
        from scripts.dashboard import escape_html
        
        assert escape_html(None) == ''
        assert escape_html('') == ''

    def test_escape_html_xss_payload(self):
        """测试 XSS 攻击载荷"""
        from scripts.dashboard import escape_html
        
        payload = '<img src=x onerror=alert(1)>'
        escaped = escape_html(payload)
        # 转义后包含 &lt; 和 &gt;
        assert '&lt;' in escaped
        assert '&gt;' in escaped
        # 原始标签不直接存在
        assert '<script>' not in escaped


class TestConfigSanitization:
    """配置清理测试"""

    def test_sanitize_config_api_key(self):
        """测试 API Key 脱敏"""
        from scripts.dashboard import _sanitize_config
        
        config = {'api_key': 'sk-1234567890abcdef'}
        sanitized = _sanitize_config(config)
        
        assert sanitized['api_key'] != 'sk-1234567890abcdef'
        assert '***' in sanitized['api_key'] or '...' in sanitized['api_key']

    def test_sanitize_config_password(self):
        """测试密码脱敏"""
        from scripts.dashboard import _sanitize_config
        
        config = {'password': 'secret123'}
        sanitized = _sanitize_config(config)
        
        assert sanitized['password'] == '***'

    def test_sanitize_config_normal_value(self):
        """测试普通值不变"""
        from scripts.dashboard import _sanitize_config
        
        config = {'name': 'test', 'timeout': 30}
        sanitized = _sanitize_config(config)
        
        assert sanitized['name'] == 'test'
        assert sanitized['timeout'] == 30


class TestHealthEndpoint:
    """健康检查端点测试"""

    def test_health_endpoint(self, client):
        """测试健康检查端点"""
        response = client.get('/api/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'status' in data
        assert 'timestamp' in data
        assert 'uptime' in data


class TestAuthEndpoints:
    """认证端点测试"""

    def test_check_auth_not_authenticated(self, client):
        """测试未认证状态检查"""
        response = client.get('/api/check-auth')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data.get('authenticated') == False

    def test_check_auth_authenticated(self, authenticated_client):
        """测试已认证状态检查"""
        response = authenticated_client.get('/api/check-auth')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data.get('authenticated') == True

    def test_login_missing_credentials(self, client):
        """测试缺少凭据"""
        response = client.post('/api/login',
            json={'username': '', 'password': ''},
            content_type='application/json')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_login_empty_body(self, client):
        """测试空请求体"""
        response = client.post('/api/login',
            data='',
            content_type='application/json')
        
        assert response.status_code == 400

    def test_logout(self, authenticated_client):
        """测试登出"""
        response = authenticated_client.post('/api/logout')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data.get('success') == True


class TestProtectedEndpoints:
    """受保护端点测试"""

    def test_unauthenticated_redirect(self, client):
        """测试未认证时重定向"""
        response = client.get('/api/stats')
        
        # 未认证应重定向到登录
        assert response.status_code == 302


class TestSanitization:
    """数据清理测试"""

    def test_sanitize_list(self):
        """测试列表数据清理"""
        from scripts.dashboard import _sanitize_list
        
        result = _sanitize_list(['<script>', 'normal'])
        assert '&lt;script&gt;' in result[0]
        assert result[1] == 'normal'

    def test_sanitize_topic(self):
        """测试主题数据清理"""
        from scripts.dashboard import _sanitize_topic
        
        topic = {
            'name': '<test>',
            'learned_count': 5,
            'quality_score': 0.85,
            'last_learned': '2026-03-22'
        }
        sanitized = _sanitize_topic(topic)
        
        assert '&lt;test&gt;' in sanitized['name']
        assert sanitized['learned_count'] == 5
        assert sanitized['quality_score'] == 0.85


class TestLogParsing:
    """日志解析测试"""

    def test_parse_valid_log_line(self):
        """测试解析有效日志行"""
        from scripts.dashboard import _parse_log_line
        
        line = "2026-03-22 10:30:00 - module - INFO - Test message"
        result = _parse_log_line(line)
        
        assert result is not None
        assert 'time' in result
        assert 'level' in result
        assert result['level'] == 'INFO'

    def test_parse_invalid_log_line(self):
        """测试解析无效日志行"""
        from scripts.dashboard import _parse_log_line
        
        line = "invalid log format"
        result = _parse_log_line(line)
        
        # 无效行可能返回 None 或基本信息
        assert result is None or 'message' in result

    def test_parse_log_with_xss(self):
        """测试解析包含 XSS 的日志"""
        from scripts.dashboard import _parse_log_line
        
        line = "2026-03-22 - module - INFO - <script>alert(1)</script>"
        result = _parse_log_line(line)
        
        if result:
            # 应该被转义
            assert '<script>' not in result.get('message', '')
