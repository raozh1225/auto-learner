// Auto-Learner 管理面板 JavaScript v9.0
// 优化版本：重试机制、全局错误处理、数据缓存、性能监控
(function() {
    'use strict';

    // ==================== 配置常量 ====================
    const CONFIG = {
        API_BASE: '/api',
        DEFAULT_LIMIT: 20,
        REQUEST_TIMEOUT: 30000,
        RETRY_COUNT: 3,
        RETRY_DELAY: 1000,
        CACHE_TTL: 60000, // 1分钟缓存
        DEBOUNCE_DELAY: 300
    };

    // ==================== 状态管理 ====================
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

    // ==================== 工具函数 ====================
    function escapeHtml(text) {
        if (text === null || text === undefined) return '';
        const div = document.createElement('div');
        div.textContent = String(text);
        return div.innerHTML;
    }

    function debounce(fn, delay) {
        let timeoutId;
        return function(...args) {
            clearTimeout(timeoutId);
            timeoutId = setTimeout(() => fn.apply(this, args), delay);
        };
    }

    function formatDate(dateStr) {
        if (!dateStr) return '从未';
        try {
            return new Date(dateStr).toLocaleString('zh-CN');
        } catch {
            return dateStr;
        }
    }

    // ==================== Toast 通知系统 ====================
    const ToastManager = {
        container: null,
        
        init() {
            this.container = document.getElementById('toastContainer');
        },
        
        show(message, type = 'info', duration = 3000) {
            if (!this.container) this.init();
            
            const icons = { success: '✓', error: '✕', warning: '⚠', info: 'ℹ' };
            const toast = document.createElement('div');
            toast.className = `toast toast-${type}`;
            toast.innerHTML = `
                <span class="toast-icon">${icons[type] || icons.info}</span>
                <span class="toast-message">${escapeHtml(message)}</span>
            `;
            
            this.container.appendChild(toast);
            requestAnimationFrame(() => toast.classList.add('show'));
            
            setTimeout(() => {
                toast.classList.remove('show');
                setTimeout(() => toast.remove(), 300);
            }, duration);
        },
        
        success(msg) { this.show(msg, 'success'); },
        error(msg) { this.show(msg, 'error', 5000); },
        warning(msg) { this.show(msg, 'warning', 4000); },
        info(msg) { this.show(msg, 'info'); }
    };

    // ==================== 加载状态管理 ====================
    const LoadingManager = {
        overlay: null,
        counters: new Map(),
        
        init() {
            this.overlay = document.getElementById('loadingOverlay');
        },
        
        show(key = 'default') {
            if (!this.overlay) this.init();
            this.counters.set(key, (this.counters.get(key) || 0) + 1);
            this.overlay.classList.add('active');
        },
        
        hide(key = 'default') {
            this.counters.set(key, Math.max(0, (this.counters.get(key) || 1) - 1));
            if (this.counters.get(key) === 0) {
                this.overlay.classList.remove('active');
            }
        },
        
        isActive() {
            return Array.from(this.counters.values()).some(v => v > 0);
        }
    };

    // ==================== 缓存管理 ====================
    const CacheManager = {
        cache: new Map(),
        
        get(key) {
            const entry = this.cache.get(key);
            if (!entry) return null;
            
            if (Date.now() - entry.timestamp > CONFIG.CACHE_TTL) {
                this.cache.delete(key);
                return null;
            }
            return entry.data;
        },
        
        set(key, data) {
            this.cache.set(key, { data, timestamp: Date.now() });
        },
        
        invalidate(key) {
            if (key) {
                this.cache.delete(key);
            } else {
                this.cache.clear();
            }
        },
        
        invalidatePrefix(prefix) {
            for (const key of this.cache.keys()) {
                if (key.startsWith(prefix)) {
                    this.cache.delete(key);
                }
            }
        }
    };

    // ==================== 性能监控 ====================
    const PerformanceMonitor = {
        metrics: new Map(),
        
        start(label) {
            this.metrics.set(label, { start: performance.now() });
        },
        
        end(label) {
            const metric = this.metrics.get(label);
            if (metric) {
                metric.duration = performance.now() - metric.start;
                metric.end = Date.now();
            }
            return metric?.duration;
        },
        
        getMetrics() {
            return Object.fromEntries(this.metrics);
        }
    };

    // ==================== 全局错误处理 ====================
    const ErrorHandler = {
        init() {
            window.addEventListener('error', (e) => this.handleWindowError(e));
            window.addEventListener('unhandledrejection', (e) => this.handleUnhandledRejection(e));
        },
        
        handleWindowError(event) {
            const error = event.error || new Error(event.message);
            this.log(error, 'window');
            ToastManager.error('页面发生错误，请刷新重试');
        },
        
        handleUnhandledRejection(event) {
            const error = event.reason;
            this.log(error, 'promise');
        },
        
        log(error, source) {
            console.error(`[${source.toUpperCase()}]`, error);
        }
    };

    // ==================== API 请求系统 ====================
    const API = {
        pendingControllers: new Map(),
        
        async request(endpoint, options = {}) {
            const cacheKey = `${endpoint}:${JSON.stringify(options)}`;
            const cached = CacheManager.get(cacheKey);
            if (cached && !options.noCache) {
                return cached;
            }
            
            PerformanceMonitor.start(cacheKey);
            
            const result = await this.requestWithRetry(
                `${CONFIG.API_BASE}${endpoint}`,
                { ...options, cacheKey }
            );
            
            PerformanceMonitor.end(cacheKey);
            
            if (result && !result.error) {
                CacheManager.set(cacheKey, result);
            }
            
            return result;
        },
        
        async requestWithRetry(url, options, attempt = 1) {
            const controller = new AbortController();
            const timeoutId = setTimeout(
                () => controller.abort(),
                CONFIG.REQUEST_TIMEOUT
            );
            
            this.pendingControllers.set(options.cacheKey || url, controller);
            
            try {
                const response = await fetch(url, {
                    ...options,
                    signal: controller.signal,
                    headers: {
                        'Content-Type': 'application/json',
                        ...options.headers
                    }
                });
                
                clearTimeout(timeoutId);
                this.pendingControllers.delete(options.cacheKey || url);
                
                if (response.status === 401) {
                    window.location.href = '/login';
                    throw new Error('Unauthorized');
                }
                
                if (response.status >= 500) {
                    if (attempt < CONFIG.RETRY_COUNT) {
                        await this.delay(CONFIG.RETRY_DELAY * attempt);
                        return this.requestWithRetry(url, options, attempt + 1);
                    }
                    throw new Error(`Server Error: ${response.status}`);
                }
                
                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}`);
                }
                
                const data = await response.json();
                return data;
                
            } catch (error) {
                clearTimeout(timeoutId);
                this.pendingControllers.delete(options.cacheKey || url);
                
                if (error.name === 'AbortError') {
                    ToastManager.error('请求超时，请重试');
                    throw error;
                }
                
                if (attempt < CONFIG.RETRY_COUNT && this.isRetryableError(error)) {
                    await this.delay(CONFIG.RETRY_DELAY * attempt);
                    return this.requestWithRetry(url, options, attempt + 1);
                }
                
                throw error;
            }
        },
        
        isRetryableError(error) {
            return error.message.includes('fetch') || 
                   error.message.includes('network') ||
                   error.message.includes('timeout');
        },
        
        delay(ms) {
            return new Promise(resolve => setTimeout(resolve, ms));
        },
        
        cancelRequest(key) {
            const controller = this.pendingControllers.get(key);
            if (controller) {
                controller.abort();
                this.pendingControllers.delete(key);
            }
        },
        
        cancelAllRequests() {
            for (const controller of this.pendingControllers.values()) {
                controller.abort();
            }
            this.pendingControllers.clear();
        }
    };

    // ==================== UI 组件 ====================
    function renderEmptyState(container, message = '暂无数据') {
        container.innerHTML = `<div class="empty-state">${escapeHtml(message)}</div>`;
    }
    
    function renderErrorState(container, message = '加载失败', onRetry = null) {
        container.innerHTML = `
            <div class="error-state">
                <span>${escapeHtml(message)}</span>
                ${onRetry ? '<button class="btn-small" onclick="window.dashboardRetry()">重试</button>' : ''}
            </div>
        `;
    }

    // ==================== 分页组件 ====================
    function renderPagination(containerId, currentPage, totalPages, onPageChange) {
        const container = document.getElementById(containerId);
        if (!container || totalPages <= 1) {
            if (container) container.innerHTML = '';
            return;
        }
        
        let html = '';
        
        if (currentPage > 1) {
            html += `<button class="page-btn" data-page="${currentPage - 1}">‹</button>`;
        }
        
        const range = getPageRange(currentPage, totalPages);
        for (const page of range) {
            if (page === '...') {
                html += `<span class="page-ellipsis">...</span>`;
            } else {
                html += `<button class="page-btn ${page === currentPage ? 'active' : ''}" data-page="${page}">${page}</button>`;
            }
        }
        
        if (currentPage < totalPages) {
            html += `<button class="page-btn" data-page="${currentPage + 1}">›</button>`;
        }
        
        container.innerHTML = html;
        
        container.querySelectorAll('.page-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const page = parseInt(btn.dataset.page);
                if (page !== currentPage && onPageChange) {
                    onPageChange(page);
                }
            });
        });
    }

    function getPageRange(current, total) {
        if (total <= 7) return Array.from({length: total}, (_, i) => i + 1);
        if (current <= 3) return [1, 2, 3, 4, '...', total];
        if (current >= total - 2) return [1, '...', total - 3, total - 2, total - 1, total];
        return [1, '...', current - 1, current, current + 1, '...', total];
    }

    // ==================== 配置网格 ====================
    function renderConfigGrid(containerId, config) {
        const container = document.getElementById(containerId);
        if (!container || !config) return;
        
        const rows = Object.entries(config).map(([key, value]) => `
            <div class="config-item">
                <span class="config-key">${escapeHtml(key)}</span>
                <span class="config-value" title="${escapeHtml(String(value))}">${escapeHtml(String(value))}</span>
            </div>
        `).join('');
        
        container.innerHTML = rows || '<div class="empty-state">暂无配置</div>';
    }

    // ==================== 导航管理 ====================
    const NavigationManager = {
        titles: {
            dashboard: '仪表盘',
            config: '配置信息',
            knowledge: '知识图谱',
            topics: '学习主题',
            logs: '执行日志',
            skills: '技能生成'
        },
        
        init() {
            const navItems = document.querySelectorAll('.nav-item');
            const sections = document.querySelectorAll('.section');
            const pageTitle = document.getElementById('pageTitle');
            
            navItems.forEach(item => {
                item.addEventListener('click', () => {
                    const section = item.dataset.section;
                    
                    navItems.forEach(n => n.classList.remove('active'));
                    item.classList.add('active');
                    
                    sections.forEach(s => s.classList.remove('active'));
                    document.getElementById(section)?.classList.add('active');
                    
                    pageTitle.textContent = this.titles[section] || section;
                    
                    SectionLoader.load(section);
                });
            });
        }
    };

    // ==================== 区块加载器 ====================
    const SectionLoader = {
        handlers: {},
        
        register(name, handler) {
            this.handlers[name] = handler;
        },
        
        load(name) {
            const handler = this.handlers[name];
            if (handler) {
                LoadingManager.show(name);
                handler().finally(() => LoadingManager.hide(name));
            }
        }
    };

    // ==================== 主题详情弹窗 ====================
    const TopicModal = {
        element: null,
        
        init() {
            this.element = document.getElementById('topicModal');
            document.getElementById('modalClose')?.addEventListener('click', () => this.close());
            document.querySelector('#topicModal .modal-backdrop')?.addEventListener('click', () => this.close());
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape') this.close();
            });
        },
        
        async open(category, topicName) {
            if (!this.element) this.init();
            
            document.getElementById('modalTitle').textContent = topicName;
            document.getElementById('modalCategory').textContent = category;
            document.getElementById('modalLearnedCount').textContent = '-';
            document.getElementById('modalQualityScore').textContent = '-';
            document.getElementById('modalLastLearned').textContent = '-';
            document.getElementById('modalConcepts').innerHTML = '<div class="loading">加载中...</div>';
            document.getElementById('modalPractices').innerHTML = '<div class="loading">加载中...</div>';
            
            this.element.classList.add('active');
            
            try {
                const data = await API.request(
                    `/knowledge/topic/${encodeURIComponent(category)}/${encodeURIComponent(topicName)}`
                );
                
                document.getElementById('modalCategory').textContent = data.category || category;
                document.getElementById('modalLearnedCount').textContent = data.learned_count || 0;
                document.getElementById('modalQualityScore').textContent = (data.quality_score || 0).toFixed(2);
                document.getElementById('modalLastLearned').textContent = formatDate(data.last_learned);
                
                const conceptsEl = document.getElementById('modalConcepts');
                if (data.concepts?.length > 0) {
                    conceptsEl.innerHTML = data.concepts.map(c => 
                        `<span class="concept-tag">${escapeHtml(c)}</span>`
                    ).join('');
                } else {
                    renderEmptyState(conceptsEl, '暂无概念');
                }
                
                const practicesEl = document.getElementById('modalPractices');
                if (data.practices?.length > 0) {
                    practicesEl.innerHTML = data.practices.map(p => 
                        `<span class="practice-tag">${escapeHtml(p)}</span>`
                    ).join('');
                } else {
                    renderEmptyState(practicesEl, '暂无实践');
                }
            } catch (error) {
                ToastManager.error('加载主题详情失败');
            }
        },
        
        close() {
            this.element?.classList.remove('active');
        }
    };

    // ==================== 知识图谱可视化 ====================
    const KnowledgeGraph = {
        render(data) {
            const container = document.getElementById('graphContainer');
            if (!container) return;
            
            if (!data?.category_details?.length) {
                container.innerHTML = '<div class="graph-placeholder">暂无图谱数据</div>';
                return;
            }
            
            const width = container.clientWidth || 800;
            const height = 400;
            const centerX = width / 2;
            const centerY = height / 2;
            const radius = Math.min(width, height) / 2 - 60;
            
            const categories = data.category_details;
            const angleStep = (2 * Math.PI) / categories.length;
            
            const nodes = categories.map((cat, i) => ({
                ...cat,
                x: centerX + radius * Math.cos(i * angleStep - Math.PI / 2),
                y: centerY + radius * Math.sin(i * angleStep - Math.PI / 2),
                color: `hsl(${i * (360 / categories.length)}, 60%, 55%)`
            }));
            
            const centerNode = {
                name: 'Auto-Learner',
                topics: data.topics || 0,
                x: centerX,
                y: centerY,
                color: '#667eea'
            };
            
            let svg = `<svg class="graph-svg" viewBox="0 0 ${width} ${height}">`;
            svg += `<defs>
                <filter id="glow">
                    <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
                    <feMerge><feMergeNode in="coloredBlur"/><feMergeNode in="SourceGraphic"/></feMerge>
                </filter>
            </defs>`;
            
            nodes.forEach(node => {
                svg += `<line class="graph-link" x1="${centerNode.x}" y1="${centerNode.y}" x2="${node.x}" y2="${node.y}"/>`;
            });
            
            nodes.forEach(node => {
                const r = 30 + Math.min(node.topics * 2, 20);
                svg += `
                    <g class="graph-node" data-id="${escapeHtml(node.id)}" data-name="${escapeHtml(node.name)}">
                        <circle cx="${node.x}" cy="${node.y}" r="${r}" fill="${node.color}" filter="url(#glow)"/>
                        <text x="${node.x}" y="${node.y + r + 15}" fill="#eee" font-size="11">${escapeHtml(node.name)}</text>
                        <text x="${node.x}" y="${node.y + 4}" fill="#fff" font-size="11" font-weight="bold">${node.topics}</text>
                    </g>`;
            });
            
            svg += `
                <g class="graph-node" data-id="center">
                    <circle cx="${centerNode.x}" cy="${centerNode.y}" r="45" fill="${centerNode.color}" filter="url(#glow)"/>
                    <text x="${centerNode.x}" y="${centerNode.y + 4}" fill="#fff" font-size="12" font-weight="bold">${centerNode.topics}</text>
                </g>`;
            
            svg += '</svg>';
            container.innerHTML = svg;
            
            container.querySelectorAll('.graph-node:not([data-id="center"])').forEach(node => {
                node.addEventListener('click', () => {
                    const id = node.dataset.id;
                    const cat = data.category_details.find(c => c.id === id);
                    if (cat) {
                        TopicModal.open(cat.id, cat.name);
                    }
                });
            });
        }
    };

    // ==================== 区块处理器注册 ====================
    SectionLoader.register('dashboard', async () => {
        try {
            const data = await API.request('/stats');
            
            document.getElementById('stat-topics').textContent = data.topics || 0;
            document.getElementById('stat-concepts').textContent = data.concepts || 0;
            document.getElementById('stat-practices').textContent = data.practices || 0;
            document.getElementById('stat-skills').textContent = data.skills || 0;
            
            const total = data.total_topics || 0;
            const learned = data.learned_topics || 0;
            const progress = total > 0 ? (learned / total * 100) : 0;
            
            document.getElementById('progressFill').style.width = `${progress}%`;
            document.getElementById('progressText').textContent = `${learned} / ${total} 主题`;
            
            await loadRecentActivity();
        } catch (error) {
            ToastManager.error('加载统计数据失败');
        }
    });

    SectionLoader.register('config', async () => {
        try {
            const [llm, search, learning, quality] = await Promise.allSettled([
                API.request('/config/llm'),
                API.request('/config/search'),
                API.request('/config/learning'),
                API.request('/config/quality')
            ]);
            
            renderConfigGrid('llmConfig', llm.value);
            renderConfigGrid('searchConfig', search.value);
            renderConfigGrid('learningConfig', learning.value);
            renderConfigGrid('qualityConfig', quality.value);
        } catch (error) {
            ToastManager.error('加载配置失败');
        }
    });

    SectionLoader.register('knowledge', async () => {
        try {
            const data = await API.request('/knowledge/graph');
            State.knowledgeData = data;
            
            document.getElementById('knowledgeStats').innerHTML = `
                <div class="stat-card">
                    <div class="stat-icon">📁</div>
                    <div class="stat-info">
                        <div class="stat-value">${data.categories || 0}</div>
                        <div class="stat-label">分类</div>
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-icon">📚</div>
                    <div class="stat-info">
                        <div class="stat-value">${data.topics || 0}</div>
                        <div class="stat-label">主题</div>
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-icon">💡</div>
                    <div class="stat-info">
                        <div class="stat-value">${data.concepts || 0}</div>
                        <div class="stat-label">概念</div>
                    </div>
                </div>
                <div class="stat-card">
                    <div class="stat-icon">⚡</div>
                    <div class="stat-info">
                        <div class="stat-value">${data.practices || 0}</div>
                        <div class="stat-label">实践</div>
                    </div>
                </div>
            `;
            
            const tbody = document.querySelector('#categoryTable tbody');
            if (tbody) {
                tbody.innerHTML = data.category_details?.map(cat => `
                    <tr data-category="${escapeHtml(cat.name || cat.id)}" data-id="${escapeHtml(cat.id)}">
                        <td>${escapeHtml(cat.name || cat.id)}</td>
                        <td>${cat.topics || 0}</td>
                        <td>${cat.concepts || 0}</td>
                        <td>${cat.practices || 0}</td>
                    </tr>
                `).join('') || '';
                
                tbody.querySelectorAll('tr').forEach(row => {
                    row.addEventListener('click', () => {
                        const catId = row.dataset.id;
                        const cat = data.category_details?.find(c => c.id === catId);
                        if (cat) {
                            TopicModal.open(cat.id, cat.name);
                        }
                    });
                });
            }
            
            KnowledgeGraph.render(data);
        } catch (error) {
            ToastManager.error('加载知识图谱失败');
        }
    });

    SectionLoader.register('topics', async () => {
        const page = State.currentSections.topics.page;
        const search = State.currentSections.topics.search;
        
        try {
            const params = new URLSearchParams({ page, limit: CONFIG.DEFAULT_LIMIT });
            if (search) params.set('search', search);
            
            const data = await API.request(`/topics?${params}`);
            const tbody = document.querySelector('#topicsTable tbody');
            
            if (tbody) {
                if (!data.topics?.length) {
                    renderEmptyState(tbody, '暂无主题');
                } else {
                    tbody.innerHTML = data.topics.map(topic => `
                        <tr data-name="${escapeHtml(topic.name)}">
                            <td>${escapeHtml(topic.name)}</td>
                            <td>${topic.learned_count || 0}</td>
                            <td>${topic.quality_score || 0}</td>
                            <td>${formatDate(topic.last_learned)}</td>
                        </tr>
                    `).join('');
                    
                    tbody.querySelectorAll('tr[data-name]').forEach(row => {
                        row.addEventListener('click', () => {
                            const topicName = row.dataset.name;
                            const category = State.knowledgeData?.category_details?.[0]?.id || 'default';
                            TopicModal.open(category, topicName);
                        });
                    });
                }
            }
            
            renderPagination('topicsPagination', data.page, data.pages, (p) => {
                State.currentSections.topics.page = p;
                SectionLoader.load('topics');
            });
        } catch (error) {
            ToastManager.error('加载主题列表失败');
        }
    });

    SectionLoader.register('logs', async () => {
        const level = State.currentSections.logs.level;
        const search = State.currentSections.logs.search;
        
        try {
            const params = new URLSearchParams({ limit: 50 });
            if (level !== 'all') params.set('level', level);
            if (search) params.set('search', search);
            
            const data = await API.request(`/logs?${params}`);
            const logList = document.getElementById('logList');
            
            if (!data.logs?.length) {
                renderEmptyState(logList, '暂无日志');
                return;
            }
            
            logList.innerHTML = data.logs.map(log => `
                <div class="log-item log-${log.level?.toLowerCase() || 'info'}">
                    <span class="log-time">${escapeHtml(log.time || '')}</span>
                    <span class="log-level level-${log.level?.toLowerCase() || 'info'}">${escapeHtml(log.level || 'INFO')}</span>
                    <span class="log-module">${escapeHtml(log.module || '')}</span>
                    <span class="log-message">${escapeHtml(log.message || '')}</span>
                </div>
            `).join('');
        } catch (error) {
            ToastManager.error('加载日志失败');
        }
    });

    SectionLoader.register('skills', async () => {
        try {
            const data = await API.request(`/skills?page=${State.currentSections.skills.page}&limit=${CONFIG.DEFAULT_LIMIT}`);
            const tbody = document.querySelector('#skillsTable tbody');
            
            if (tbody) {
                if (!data.skills?.length) {
                    renderEmptyState(tbody, '暂无技能');
                } else {
                    tbody.innerHTML = data.skills.map(skill => `
                        <tr>
                            <td>${escapeHtml(skill.name)}</td>
                            <td><span class="badge">${escapeHtml(skill.type)}</span></td>
                            <td>${formatDate(skill.created)}</td>
                        </tr>
                    `).join('');
                }
            }
            
            renderPagination('skillsPagination', data.page, data.pages, (p) => {
                State.currentSections.skills.page = p;
                SectionLoader.load('skills');
            });
        } catch (error) {
            ToastManager.error('加载技能列表失败');
        }
    });

    // ==================== 辅助函数 ====================
    async function loadRecentActivity() {
        try {
            const data = await API.request('/logs?limit=10');
            const activityList = document.getElementById('activityList');
            
            if (!data.logs?.length) {
                renderEmptyState(activityList, '暂无活动记录');
                return;
            }
            
            activityList.innerHTML = data.logs.map(log => `
                <div class="activity-item">
                    <span class="activity-level level-${log.level?.toLowerCase() || 'info'}">${escapeHtml(log.level || 'INFO')}</span>
                    <span class="activity-time">${escapeHtml(log.time || '')}</span>
                    <span class="activity-message">${escapeHtml(log.message || '')}</span>
                </div>
            `).join('');
        } catch (error) {
            renderErrorState(document.getElementById('activityList'), '加载失败');
        }
    }

    function updateUptime() {
        API.request('/health').then(data => {
            document.getElementById('uptime').textContent = `运行时间: ${data.uptime || '-'}`;
        }).catch(() => {});
    }

    async function logout() {
        try {
            await API.request('/logout', { method: 'POST', noCache: true });
            API.cancelAllRequests();
            window.location.href = '/login';
        } catch (error) {
            ToastManager.error('登出失败');
        }
    }

    // ==================== 全局重试函数 ====================
    window.dashboardRetry = function() {
        const activeSection = document.querySelector('.section.active');
        if (activeSection) {
            SectionLoader.load(activeSection.id);
        }
    };

    // ==================== 初始化 ====================
    async function init() {
        ErrorHandler.init();
        NavigationManager.init();
        TopicModal.init();
        
        try {
            const auth = await API.request('/check-auth', { noCache: true });
            if (!auth.authenticated) {
                window.location.href = '/login';
                return;
            }
        } catch (error) {
            window.location.href = '/login';
            return;
        }
        
        document.getElementById('logoutBtn')?.addEventListener('click', logout);
        
        document.getElementById('refreshBtn')?.addEventListener('click', () => {
            CacheManager.invalidate();
            const activeSection = document.querySelector('.section.active');
            if (activeSection) {
                SectionLoader.load(activeSection.id);
            }
            ToastManager.info('数据已刷新');
        });
        
        // 主题搜索
        const topicSearchInput = document.getElementById('topicSearch');
        const topicSearchBtn = document.getElementById('topicSearchBtn');
        
        const handleTopicSearch = debounce(() => {
            State.currentSections.topics.page = 1;
            SectionLoader.load('topics');
        }, CONFIG.DEBOUNCE_DELAY);
        
        topicSearchBtn?.addEventListener('click', () => {
            State.currentSections.topics.search = topicSearchInput?.value.trim() || '';
            handleTopicSearch();
        });
        
        topicSearchInput?.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                State.currentSections.topics.search = topicSearchInput.value.trim();
                handleTopicSearch();
            }
        });
        
        // 日志过滤
        document.getElementById('logLevel')?.addEventListener('change', (e) => {
            State.currentSections.logs.level = e.target.value;
            SectionLoader.load('logs');
        });
        
        const logSearchInput = document.getElementById('logSearch');
        const logSearchBtn = document.getElementById('logSearchBtn');
        
        const handleLogSearch = debounce(() => {
            SectionLoader.load('logs');
        }, CONFIG.DEBOUNCE_DELAY);
        
        logSearchBtn?.addEventListener('click', () => {
            State.currentSections.logs.search = logSearchInput?.value.trim() || '';
            handleLogSearch();
        });
        
        logSearchInput?.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                State.currentSections.logs.search = logSearchInput.value.trim();
                handleLogSearch();
            }
        });
        
        // 初始加载
        SectionLoader.load('dashboard');
        
        // 定期更新
        setInterval(updateUptime, 1000);
        updateUptime();
        
        // 性能报告（生产环境可移除）
        if (window.location.search.includes('debug')) {
            setInterval(() => {
                console.log('Performance:', PerformanceMonitor.getMetrics());
            }, 10000);
        }
    }

    // 启动
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
