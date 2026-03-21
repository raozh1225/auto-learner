#!/usr/bin/env python3
"""
熔断器模块 - 实现熔断器模式
当服务连续失败时自动熔断，避免级联故障
"""

import time
import threading
from enum import Enum
from typing import Optional, Callable


class CircuitState(Enum):
    """熔断器状态"""
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class CircuitBreaker:
    """熔断器实现"""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 30,
        half_open_max_calls: int = 3
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time: Optional[float] = None
        self._half_open_calls = 0
        self._lock = threading.RLock()
    
    @property
    def state(self) -> CircuitState:
        """获取当前状态"""
        with self._lock:
            if self._state == CircuitState.OPEN:
                if self._last_failure_time and time.time() - self._last_failure_time >= self.recovery_timeout:
                    self._state = CircuitState.HALF_OPEN
                    self._half_open_calls = 0
            return self._state
    
    def is_allowed(self) -> bool:
        """检查是否允许请求"""
        current_state = self.state
        if current_state == CircuitState.CLOSED:
            return True
        elif current_state == CircuitState.OPEN:
            return False
        else:
            with self._lock:
                if self._half_open_calls < self.half_open_max_calls:
                    self._half_open_calls += 1
                    return True
                return False
    
    def record_success(self) -> None:
        """记录成功"""
        with self._lock:
            if self._state == CircuitState.HALF_OPEN:
                self._state = CircuitState.CLOSED
                self._failure_count = 0
    
    def record_failure(self) -> None:
        """记录失败"""
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            
            if self._state == CircuitState.HALF_OPEN:
                self._state = CircuitState.OPEN
            elif self._failure_count >= self.failure_threshold:
                self._state = CircuitState.OPEN
    
    def reset(self) -> None:
        """重置熔断器"""
        with self._lock:
            self._state = CircuitState.CLOSED
            self._failure_count = 0
            self._last_failure_time = None
    
    def get_stats(self) -> dict:
        """获取统计信息"""
        return {
            "state": self.state.value,
            "failure_count": self._failure_count,
            "last_failure_time": self._last_failure_time
        }


if __name__ == "__main__":
    cb = CircuitBreaker(failure_threshold=3, recovery_timeout=5)
    
    print("=" * 50)
    print("熔断器测试")
    print("=" * 50)
    
    for i in range(5):
        if cb.is_allowed():
            cb.record_failure()
            print(f"第 {i+1} 次调用失败，当前状态: {cb.state.value}")
        else:
            print(f"熔断器已打开，拒绝第 {i+1} 次调用")
    
    print(f"当前状态: {cb.get_stats()}")
    print("=" * 50)
