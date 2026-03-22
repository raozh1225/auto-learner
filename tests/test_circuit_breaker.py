#!/usr/bin/env python3
"""
熔断器模块测试
"""

import os
import sys
import time
import unittest

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))


class TestCircuitBreaker(unittest.TestCase):
    """熔断器测试"""
    
    def setUp(self):
        """每个测试前重置熔断器"""
        from circuit_breaker import CircuitBreaker, CircuitState
        self.CircuitState = CircuitState
        self.cb = CircuitBreaker(failure_threshold=3, recovery_timeout=2)
    
    def test_initial_state(self):
        """测试初始状态"""
        self.assertEqual(self.cb.state, self.CircuitState.CLOSED)
        self.assertTrue(self.cb.is_allowed())
    
    def test_failure_opens_circuit(self):
        """测试失败达到阈值后打开熔断"""
        for _ in range(3):
            self.cb.record_failure()
        
        self.assertEqual(self.cb.state, self.CircuitState.OPEN)
        self.assertFalse(self.cb.is_allowed())
    
    def test_success_resets(self):
        """测试半开状态下成功重置计数"""
        for _ in range(3):
            self.cb.record_failure()
        
        self.assertEqual(self.cb.state, self.CircuitState.OPEN)
        self.assertEqual(self.cb._failure_count, 3)
        
        time.sleep(2.1)
        self.cb.is_allowed()
        self.assertEqual(self.cb.state, self.CircuitState.HALF_OPEN)
        
        self.cb.record_success()
        self.assertEqual(self.cb._failure_count, 0)
        self.assertEqual(self.cb.state, self.CircuitState.CLOSED)
    
    def test_half_open_transition(self):
        """测试半开状态转换"""
        for _ in range(3):
            self.cb.record_failure()
        
        self.assertEqual(self.cb.state, self.CircuitState.OPEN)
        
        time.sleep(2.1)
        self.assertTrue(self.cb.is_allowed())
        self.assertEqual(self.cb.state, self.CircuitState.HALF_OPEN)
    
    def test_half_open_success_closes(self):
        """测试半开状态成功恢复到关闭"""
        for _ in range(3):
            self.cb.record_failure()
        
        time.sleep(2.1)
        self.cb.is_allowed()
        self.cb.record_success()
        
        self.assertEqual(self.cb.state, self.CircuitState.CLOSED)
    
    def test_half_open_failure_reopens(self):
        """测试半开状态失败重新打开"""
        for _ in range(3):
            self.cb.record_failure()
        
        time.sleep(2.1)
        self.cb.is_allowed()
        self.cb.record_failure()
        self.cb.record_failure()
        
        self.assertEqual(self.cb.state, self.CircuitState.OPEN)
    
    def test_stats(self):
        """测试统计信息"""
        self.cb.record_failure()
        self.cb.record_failure()
        
        stats = self.cb.get_stats()
        
        self.assertEqual(stats["failure_count"], 2)
        self.assertEqual(stats["state"], "CLOSED")
    
    def test_reset(self):
        """测试重置"""
        for _ in range(3):
            self.cb.record_failure()
        
        self.cb.reset()
        
        self.assertEqual(self.cb.state, self.CircuitState.CLOSED)
        self.assertEqual(self.cb._failure_count, 0)
        self.assertTrue(self.cb.is_allowed())
    
    def test_concurrent_access(self):
        """测试并发访问"""
        import threading
        
        def record_failures():
            for _ in range(5):
                self.cb.record_failure()
        
        threads = [threading.Thread(target=record_failures) for _ in range(3)]
        
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        stats = self.cb.get_stats()
        self.assertGreaterEqual(stats["failure_count"], 15)
        self.assertEqual(self.cb.state, self.CircuitState.OPEN)


class TestIsRetryableError(unittest.TestCase):
    """可重试错误判断测试"""
    
    def test_timeout_retryable(self):
        """测试超时可重试"""
        from llm_client import is_retryable_error
        
        class TimeoutError(Exception):
            pass
        
        self.assertTrue(is_retryable_error(TimeoutError("timeout")))
    
    def test_auth_error_not_retryable(self):
        """测试认证错误不可重试"""
        from llm_client import is_retryable_error
        
        class AuthError(Exception):
            pass
        
        result = is_retryable_error(AuthError("invalid api key"))
        self.assertFalse(result)
    
    def test_rate_limit_not_retryable(self):
        """测试限流不可重试"""
        from llm_client import is_retryable_error
        
        self.assertFalse(is_retryable_error(Exception("rate limit exceeded")))
    
    def test_server_error_retryable(self):
        """测试服务器错误可重试"""
        from llm_client import is_retryable_error
        
        self.assertTrue(is_retryable_error(Exception("500 internal server error")))
        self.assertTrue(is_retryable_error(Exception("502 Bad Gateway")))
        self.assertTrue(is_retryable_error(Exception("503 Service Unavailable")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
