// Jest 测试设置
// 在所有测试之前运行

// 模拟 Response 类
global.Response = class Response {
    constructor(body, init = {}) {
        this.body = body;
        this.status = init.status || 200;
        this.statusText = init.statusText || 'OK';
        this.headers = new Map(Object.entries(init.headers || {}));
        this.ok = this.status >= 200 && this.status < 300;
    }
    
    async json() {
        return JSON.parse(this.body);
    }
    
    clone() {
        return this;
    }
};

// 模拟 fetch API
global.fetch = jest.fn();

// 模拟 AbortController
global.AbortController = jest.fn().mockImplementation(() => ({
    signal: {},
    abort: jest.fn()
}));

// 模拟 performance API
global.performance = {
    now: jest.fn(() => Date.now()),
    mark: jest.fn(),
    measure: jest.fn(),
    clearMarks: jest.fn(),
    clearMeasures: jest.fn()
};

// 模拟 localStorage
const localStorageMock = {
    getItem: jest.fn(),
    setItem: jest.fn(),
    removeItem: jest.fn(),
    clear: jest.fn()
};
global.localStorage = localStorageMock;

// 模拟 document.getElementById
const originalGetElementById = document.getElementById;
document.getElementById = jest.fn((id) => {
    const mockElements = {
        'toastContainer': { 
            appendChild: jest.fn(), 
            innerHTML: '' 
        },
        'loadingOverlay': { 
            classList: { 
                add: jest.fn(), 
                remove: jest.fn() 
            } 
        },
        'topicModal': {
            classList: { add: jest.fn(), remove: jest.fn() },
            querySelector: jest.fn()
        },
        'modalClose': { addEventListener: jest.fn() },
        'logoutBtn': { addEventListener: jest.fn() },
        'refreshBtn': { addEventListener: jest.fn() },
        'topicSearch': { value: '', addEventListener: jest.fn() },
        'topicSearchBtn': { addEventListener: jest.fn() },
        'logLevel': { value: 'all', addEventListener: jest.fn() },
        'logSearch': { value: '', addEventListener: jest.fn() },
        'logSearchBtn': { addEventListener: jest.fn() },
        'uptime': { textContent: '' },
        'pageTitle': { textContent: '' },
        'modalTitle': { textContent: '' },
        'modalCategory': { textContent: '' },
        'modalLearnedCount': { textContent: '' },
        'modalQualityScore': { textContent: '' },
        'modalLastLearned': { textContent: '' },
        'modalConcepts': { innerHTML: '' },
        'modalPractices': { innerHTML: '' },
        'knowledgeStats': { innerHTML: '' },
        'graphContainer': { innerHTML: '', clientWidth: 800, querySelectorAll: jest.fn(() => []) },
        'activityList': { innerHTML: '' },
        'logList': { innerHTML: '' },
        'stat-topics': { textContent: '' },
        'stat-concepts': { textContent: '' },
        'stat-practices': { textContent: '' },
        'stat-skills': { textContent: '' },
        'progressFill': { style: { width: '' } },
        'progressText': { textContent: '' }
    };
    return mockElements[id] || originalGetElementById.call(document, id);
});

// 模拟 document.querySelectorAll
document.querySelectorAll = jest.fn((selector) => {
    if (selector === '.nav-item') {
        return [
            { dataset: { section: 'dashboard' }, classList: { remove: jest.fn(), add: jest.fn() }, addEventListener: jest.fn() },
            { dataset: { section: 'config' }, classList: { remove: jest.fn(), add: jest.fn() }, addEventListener: jest.fn() },
            { dataset: { section: 'knowledge' }, classList: { remove: jest.fn(), add: jest.fn() }, addEventListener: jest.fn() },
            { dataset: { section: 'topics' }, classList: { remove: jest.fn(), add: jest.fn() }, addEventListener: jest.fn() },
            { dataset: { section: 'logs' }, classList: { remove: jest.fn(), add: jest.fn() }, addEventListener: jest.fn() },
            { dataset: { section: 'skills' }, classList: { remove: jest.fn(), add: jest.fn() }, addEventListener: jest.fn() }
        ];
    }
    if (selector === '.section') {
        return [
            { id: 'dashboard', classList: { remove: jest.fn(), add: jest.fn() } },
            { id: 'config', classList: { remove: jest.fn(), add: jest.fn() } },
            { id: 'knowledge', classList: { remove: jest.fn(), add: jest.fn() } },
            { id: 'topics', classList: { remove: jest.fn(), add: jest.fn() } },
            { id: 'logs', classList: { remove: jest.fn(), add: jest.fn() } },
            { id: 'skills', classList: { remove: jest.fn(), add: jest.fn() } }
        ];
    }
    return [];
});

// 模拟 document.querySelector
document.querySelector = jest.fn((selector) => {
    if (selector === '#topicsTable tbody') {
        return {
            innerHTML: '',
            querySelectorAll: jest.fn(() => [])
        };
    }
    if (selector === '#skillsTable tbody') {
        return {
            innerHTML: '',
            querySelectorAll: jest.fn(() => [])
        };
    }
    if (selector === '#categoryTable tbody') {
        return {
            innerHTML: '',
            querySelectorAll: jest.fn(() => [])
        };
    }
    if (selector === '#topicsPagination') {
        return { innerHTML: '', querySelectorAll: jest.fn(() => []) };
    }
    if (selector === '#skillsPagination') {
        return { innerHTML: '', querySelectorAll: jest.fn(() => []) };
    }
    if (selector === '#topicModal .modal-backdrop') {
        return { addEventListener: jest.fn() };
    }
    return null;
});

// 模拟 document.createElement
document.createElement = jest.fn((tag) => {
    let _textContent = '';
    let _innerHTML = '';
    
    const elem = {
        tagName: tag.toUpperCase(),
        className: '',
        style: {},
        appendChild: jest.fn(),
        addEventListener: jest.fn(),
        get textContent() { return _textContent; },
        set textContent(v) { _textContent = String(v); },
        get innerHTML() { return _innerHTML; },
        set innerHTML(v) { _innerHTML = v; }
    };
    return elem;
});

// 清除所有 mock
beforeEach(() => {
    jest.clearAllMocks();
    localStorage.clear();
});
