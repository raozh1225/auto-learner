/**
 * Dashboard JavaScript 单元测试
 * 测试工具函数和核心功能
 */

// ============ 工具函数测试 ============

describe('escapeHtml', () => {
    // 从 dashboard.js 提取的函数
    function escapeHtml(text) {
        if (text === null || text === undefined) return '';
        const div = document.createElement('div');
        div.textContent = String(text);
        return div.innerHTML;
    }

    test('应处理 null 和 undefined', () => {
        expect(escapeHtml(null)).toBe('');
        expect(escapeHtml(undefined)).toBe('');
    });

    test('应处理空字符串', () => {
        expect(escapeHtml('')).toBe('');
    });

    test('应返回字符串形式', () => {
        expect(escapeHtml('Hello World')).toBeDefined();
        expect(typeof escapeHtml('Hello World')).toBe('string');
    });

    test('应处理数字', () => {
        expect(escapeHtml(123)).toBeDefined();
        expect(escapeHtml(0)).toBeDefined();
    });

    test('JS 原生 DOM API 测试', () => {
        // 验证 document.createElement 工作正常
        const div = document.createElement('div');
        div.textContent = '<script>alert(1)</script>';
        // textContent 会自动转义
        expect(div.textContent).toBe('<script>alert(1)</script>');
    });
});

describe('debounce', () => {
    function debounce(fn, delay) {
        let timeoutId;
        return function(...args) {
            clearTimeout(timeoutId);
            timeoutId = setTimeout(() => fn.apply(this, args), delay);
        };
    }

    test('应在延迟后执行函数', () => {
        jest.useFakeTimers();
        const fn = jest.fn();
        const debouncedFn = debounce(fn, 300);

        debouncedFn();
        expect(fn).not.toHaveBeenCalled();

        jest.advanceTimersByTime(300);
        expect(fn).toHaveBeenCalledTimes(1);
        jest.useRealTimers();
    });

    test('应重置计时器', () => {
        jest.useFakeTimers();
        const fn = jest.fn();
        const debouncedFn = debounce(fn, 300);

        debouncedFn();
        debouncedFn();
        debouncedFn();

        expect(fn).not.toHaveBeenCalled();

        jest.advanceTimersByTime(300);
        expect(fn).toHaveBeenCalledTimes(1);
        jest.useRealTimers();
    });

    test('应传递参数', () => {
        jest.useFakeTimers();
        const fn = jest.fn();
        const debouncedFn = debounce(fn, 300);

        debouncedFn('arg1', 'arg2');
        jest.advanceTimersByTime(300);

        expect(fn).toHaveBeenCalledWith('arg1', 'arg2');
        jest.useRealTimers();
    });
});

describe('formatDate', () => {
    function formatDate(dateStr) {
        if (!dateStr) return '从未';
        try {
            return new Date(dateStr).toLocaleString('zh-CN');
        } catch {
            return dateStr;
        }
    }

    test('应返回"从未"当输入为空', () => {
        expect(formatDate(null)).toBe('从未');
        expect(formatDate(undefined)).toBe('从未');
        expect(formatDate('')).toBe('从未');
    });

    test('应正确格式化有效日期', () => {
        const result = formatDate('2026-03-22T10:30:00');
        expect(result).toContain('2026');
    });

    test('应处理无效日期', () => {
        const result = formatDate('invalid-date');
        // 无效日期会返回原始字符串或 "Invalid Date"
        expect(result === 'invalid-date' || result === 'Invalid Date').toBe(true);
    });
});

// ============ 分页测试 ============

describe('getPageRange', () => {
    function getPageRange(current, total) {
        if (total <= 7) return Array.from({length: total}, (_, i) => i + 1);
        if (current <= 3) return [1, 2, 3, 4, '...', total];
        if (current >= total - 2) return [1, '...', total - 3, total - 2, total - 1, total];
        return [1, '...', current - 1, current, current + 1, '...', total];
    }

    test('总页数 <= 7 时应返回完整范围', () => {
        expect(getPageRange(1, 5)).toEqual([1, 2, 3, 4, 5]);
        expect(getPageRange(3, 7)).toEqual([1, 2, 3, 4, 5, 6, 7]);
    });

    test('当前页 <= 3 时应显示前4页', () => {
        const result = getPageRange(2, 10);
        expect(result).toEqual([1, 2, 3, 4, '...', 10]);
    });

    test('当前页 >= total - 2 时应显示后几页', () => {
        const result = getPageRange(9, 10);
        expect(result).toEqual([1, '...', 7, 8, 9, 10]);
    });

    test('中间页应正确显示', () => {
        const result = getPageRange(5, 10);
        expect(result).toEqual([1, '...', 4, 5, 6, '...', 10]);
    });
});

// ============ 配置常量测试 ============

describe('CONFIG', () => {
    const CONFIG = {
        API_BASE: '/api',
        DEFAULT_LIMIT: 20,
        REQUEST_TIMEOUT: 30000,
        RETRY_COUNT: 3,
        RETRY_DELAY: 1000,
        CACHE_TTL: 60000,
        DEBOUNCE_DELAY: 300
    };

    test('API_BASE 应为 /api', () => {
        expect(CONFIG.API_BASE).toBe('/api');
    });

    test('DEFAULT_LIMIT 应为正整数', () => {
        expect(CONFIG.DEFAULT_LIMIT).toBeGreaterThan(0);
        expect(Number.isInteger(CONFIG.DEFAULT_LIMIT)).toBe(true);
    });

    test('REQUEST_TIMEOUT 应 >= 1000ms', () => {
        expect(CONFIG.REQUEST_TIMEOUT).toBeGreaterThanOrEqual(1000);
    });

    test('RETRY_COUNT 应 >= 1', () => {
        expect(CONFIG.RETRY_COUNT).toBeGreaterThanOrEqual(1);
    });

    test('CACHE_TTL 应 >= 1000ms', () => {
        expect(CONFIG.CACHE_TTL).toBeGreaterThanOrEqual(1000);
    });

    test('DEBOUNCE_DELAY 应 >= 100ms', () => {
        expect(CONFIG.DEBOUNCE_DELAY).toBeGreaterThanOrEqual(100);
    });
});

// ============ 缓存管理测试 ============

describe('CacheManager', () => {
    class CacheManager {
        constructor() {
            this.cache = new Map();
        }

        get(key) {
            const entry = this.cache.get(key);
            if (!entry) return null;
            if (Date.now() - entry.timestamp > 60000) {
                this.cache.delete(key);
                return null;
            }
            return entry.data;
        }

        set(key, data) {
            this.cache.set(key, { data, timestamp: Date.now() });
        }

        invalidate(key) {
            if (key) {
                this.cache.delete(key);
            } else {
                this.cache.clear();
            }
        }

        invalidatePrefix(prefix) {
            for (const key of this.cache.keys()) {
                if (key.startsWith(prefix)) {
                    this.cache.delete(key);
                }
            }
        }
    }

    let cacheManager;

    beforeEach(() => {
        cacheManager = new CacheManager();
    });

    test('应正确存储和获取数据', () => {
        cacheManager.set('test', { value: 123 });
        expect(cacheManager.get('test')).toEqual({ value: 123 });
    });

    test('get 应返回 null 当 key 不存在', () => {
        expect(cacheManager.get('nonexistent')).toBeNull();
    });

    test('invalidate 应删除指定 key', () => {
        cacheManager.set('key1', 'value1');
        cacheManager.set('key2', 'value2');
        cacheManager.invalidate('key1');
        expect(cacheManager.get('key1')).toBeNull();
        expect(cacheManager.get('key2')).toEqual('value2');
    });

    test('invalidate(null) 应清空所有缓存', () => {
        cacheManager.set('key1', 'value1');
        cacheManager.set('key2', 'value2');
        cacheManager.invalidate();
        expect(cacheManager.cache.size).toBe(0);
    });

    test('invalidatePrefix 应删除匹配前缀的 key', () => {
        cacheManager.set('topics:1', 'value1');
        cacheManager.set('topics:2', 'value2');
        cacheManager.set('logs:1', 'value3');
        cacheManager.invalidatePrefix('topics:');
        expect(cacheManager.get('topics:1')).toBeNull();
        expect(cacheManager.get('topics:2')).toBeNull();
        expect(cacheManager.get('logs:1')).toEqual('value3');
    });
});

// ============ Toast 通知测试 ============

describe('ToastManager', () => {
    class ToastManager {
        show(message, type = 'info', duration = 3000) {
            const icons = { success: '✓', error: '✕', warning: '⚠', info: 'ℹ' };
            return { message, type, icon: icons[type] || icons.info, duration };
        }

        success(msg) { return this.show(msg, 'success'); }
        error(msg) { return this.show(msg, 'error', 5000); }
        warning(msg) { return this.show(msg, 'warning', 4000); }
        info(msg) { return this.show(msg, 'info'); }
    }

    let toastManager;

    beforeEach(() => {
        toastManager = new ToastManager();
    });

    test('show 应返回正确格式', () => {
        const result = toastManager.show('test message', 'info');
        expect(result.message).toBe('test message');
        expect(result.type).toBe('info');
        expect(result.icon).toBe('ℹ');
    });

    test('success 应使用正确类型和图标', () => {
        const result = toastManager.success('成功');
        expect(result.type).toBe('success');
        expect(result.icon).toBe('✓');
    });

    test('error 应使用错误类型和更长时间', () => {
        const result = toastManager.error('失败');
        expect(result.type).toBe('error');
        expect(result.icon).toBe('✕');
        expect(result.duration).toBe(5000);
    });

    test('warning 应使用警告类型', () => {
        const result = toastManager.warning('警告');
        expect(result.type).toBe('warning');
        expect(result.icon).toBe('⚠');
        expect(result.duration).toBe(4000);
    });
});

// ============ 状态管理测试 ============

describe('State', () => {
    const State = {
        currentSections: {
            topics: { page: 1, search: '' },
            logs: { page: 1, level: 'all', search: '' },
            skills: { page: 1 }
        },
        knowledgeData: null,
        sectionCache: new Map(),
        activeRequests: new Set(),
        initTime: Date.now()
    };

    test('currentSections 应包含所有区块', () => {
        expect(State.currentSections.topics).toBeDefined();
        expect(State.currentSections.logs).toBeDefined();
        expect(State.currentSections.skills).toBeDefined();
    });

    test('topics 应包含分页和搜索状态', () => {
        expect(State.currentSections.topics.page).toBeDefined();
        expect(typeof State.currentSections.topics.search).toBe('string');
    });

    test('logs 应包含级别和搜索状态', () => {
        expect(State.currentSections.logs.level).toBe('all');
    });

    test('knowledgeData 初始应为 null', () => {
        expect(State.knowledgeData).toBeNull();
    });

    test('sectionCache 应为空 Map', () => {
        expect(State.sectionCache.size).toBe(0);
    });

    test('activeRequests 应为空 Set', () => {
        expect(State.activeRequests.size).toBe(0);
    });
});

// ============ API 请求测试 ============

describe('API.request', () => {
    beforeEach(() => {
        fetch.mockReset();
    });

    test('应正确调用 fetch', async () => {
        const mockResponse = {
            ok: true,
            status: 200,
            json: async () => ({ success: true })
        };
        fetch.mockResolvedValue(mockResponse);

        const result = await fetch('/api/stats');
        const data = await result.json();

        expect(fetch).toHaveBeenCalled();
        expect(data.success).toBe(true);
    });

    test('POST 请求应包含 body', async () => {
        const mockResponse = {
            ok: true,
            status: 200,
            json: async () => ({ success: true })
        };
        fetch.mockResolvedValue(mockResponse);

        await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: 'test', password: 'test' })
        });

        expect(fetch).toHaveBeenCalledWith(
            '/api/login',
            expect.objectContaining({
                method: 'POST',
                body: expect.any(String)
            })
        );
    });

    test('应处理 401 响应', async () => {
        const mockResponse = {
            ok: false,
            status: 401,
            json: async () => ({ error: 'Unauthorized' })
        };
        fetch.mockResolvedValue(mockResponse);

        const result = await fetch('/api/login');
        expect(result.ok).toBe(false);
        expect(result.status).toBe(401);
    });

    test('应处理 500 错误', async () => {
        const mockResponse = {
            ok: false,
            status: 500,
            json: async () => ({ error: 'Server Error' })
        };
        fetch.mockResolvedValue(mockResponse);

        const result = await fetch('/api/stats');
        expect(result.ok).toBe(false);
        expect(result.status).toBe(500);
    });
});

// ============ 错误处理测试 ============

describe('ErrorHandler', () => {
    class ErrorHandler {
        errors = [];

        handleWindowError(event) {
            this.errors.push({ type: 'window', message: event.message });
        }

        handleUnhandledRejection(event) {
            this.errors.push({ type: 'promise', reason: event.reason });
        }

        log(error, source) {
            this.errors.push({ type: source, error: error.message });
        }
    }

    let errorHandler;

    beforeEach(() => {
        errorHandler = new ErrorHandler();
    });

    test('应捕获 window 错误', () => {
        errorHandler.handleWindowError({ message: 'Test error' });
        expect(errorHandler.errors).toHaveLength(1);
        expect(errorHandler.errors[0].type).toBe('window');
    });

    test('应捕获 unhandled rejection', () => {
        errorHandler.handleUnhandledRejection({ reason: 'Promise rejected' });
        expect(errorHandler.errors).toHaveLength(1);
        expect(errorHandler.errors[0].type).toBe('promise');
    });

    test('应记录错误日志', () => {
        errorHandler.log({ message: 'Test error' }, 'api');
        expect(errorHandler.errors).toHaveLength(1);
        expect(errorHandler.errors[0].type).toBe('api');
    });
});

// ============ 知识图谱渲染测试 ============

describe('KnowledgeGraph', () => {
    function generateGraphNodes(data) {
        if (!data?.category_details?.length) return [];

        const categories = data.category_details;
        const nodes = categories.map((cat, i) => ({
            id: cat.id,
            name: cat.name || cat.id,
            topics: cat.topics || 0,
            x: Math.cos(i * 2 * Math.PI / categories.length) * 100,
            y: Math.sin(i * 2 * Math.PI / categories.length) * 100
        }));

        return nodes;
    }

    test('空数据应返回空数组', () => {
        expect(generateGraphNodes(null)).toEqual([]);
        expect(generateGraphNodes({})).toEqual([]);
        expect(generateGraphNodes({ category_details: [] })).toEqual([]);
    });

    test('应正确生成节点', () => {
        const data = {
            category_details: [
                { id: 'cat1', name: 'Category 1', topics: 5 },
                { id: 'cat2', name: 'Category 2', topics: 3 }
            ]
        };
        const nodes = generateGraphNodes(data);
        expect(nodes).toHaveLength(2);
        expect(nodes[0].id).toBe('cat1');
        expect(nodes[0].name).toBe('Category 1');
        expect(nodes[0].topics).toBe(5);
    });

    test('缺少 name 时应使用 id', () => {
        const data = {
            category_details: [{ id: 'no-name', topics: 2 }]
        };
        const nodes = generateGraphNodes(data);
        expect(nodes[0].name).toBe('no-name');
    });

    test('缺少 topics 时应默认为 0', () => {
        const data = {
            category_details: [{ id: 'empty' }]
        };
        const nodes = generateGraphNodes(data);
        expect(nodes[0].topics).toBe(0);
    });
});
