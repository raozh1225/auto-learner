/**
 * Auto-Learner Dashboard Service Worker
 * 提供离线支持和资源缓存
 */

const CACHE_NAME = 'auto-learner-v9.0';
const STATIC_CACHE_NAME = 'auto-learner-static-v9.0';
const API_CACHE_NAME = 'auto-learner-api-v9.0';
const DATA_CACHE_NAME = 'auto-learner-data-v9.0';

// 需要缓存的静态资源
const STATIC_ASSETS = [
    '/',
    '/static/css/dashboard.css',
    '/static/js/dashboard.js',
    '/static/manifest.json',
    '/login'
];

// API 请求不缓存的路径
const API_NO_CACHE_PATHS = [
    '/api/login',
    '/api/logout',
    '/api/check-auth'
];

// 最大缓存数量
const MAX_API_CACHE_SIZE = 100;
const MAX_DATA_CACHE_SIZE = 50;

// 安装事件 - 缓存静态资源
self.addEventListener('install', (event) => {
    console.log('[SW] Installing...');
    
    event.waitUntil(
        caches.open(STATIC_CACHE_NAME)
            .then((cache) => {
                console.log('[SW] Caching static assets');
                return cache.addAll(STATIC_ASSETS);
            })
            .then(() => {
                console.log('[SW] Skip waiting');
                return self.skipWaiting();
            })
            .catch((error) => {
                console.error('[SW] Install failed:', error);
            })
    );
});

// 激活事件 - 清理旧缓存
self.addEventListener('activate', (event) => {
    console.log('[SW] Activating...');
    
    event.waitUntil(
        caches.keys()
            .then((cacheNames) => {
                return Promise.all(
                    cacheNames
                        .filter((name) => {
                            return name.startsWith('auto-learner-') && 
                                   name !== STATIC_CACHE_NAME &&
                                   name !== API_CACHE_NAME &&
                                   name !== DATA_CACHE_NAME;
                        })
                        .map((name) => {
                            console.log('[SW] Deleting old cache:', name);
                            return caches.delete(name);
                        })
                );
            })
            .then(() => {
                console.log('[SW] Claiming clients');
                return self.clients.claim();
            })
    );
});

// 请求拦截
self.addEventListener('fetch', (event) => {
    const { request } = event;
    const url = new URL(request.url);
    
    // 忽略非同源请求
    if (url.origin !== self.location.origin) {
        return;
    }
    
    // API 请求处理
    if (url.pathname.startsWith('/api/')) {
        event.respondWith(handleApiRequest(request, url));
        return;
    }
    
    // 静态资源处理
    if (isStaticAsset(url.pathname)) {
        event.respondWith(handleStaticRequest(request));
        return;
    }
    
    // HTML 页面处理
    if (request.mode === 'navigate') {
        event.respondWith(handleNavigationRequest(request));
        return;
    }
});

// 处理 API 请求
async function handleApiRequest(request, url) {
    // 不缓存的 API
    if (API_NO_CACHE_PATHS.some(path => url.pathname.startsWith(path))) {
        try {
            const response = await fetch(request);
            return response;
        } catch (error) {
            console.error('[SW] API request failed:', error);
            // 返回离线数据
            const cached = await caches.match(request);
            if (cached) {
                return cached;
            }
            return new Response(
                JSON.stringify({ error: '离线', offline: true }),
                { 
                    status: 503,
                    headers: { 'Content-Type': 'application/json' }
                }
            );
        }
    }
    
    // 网络优先策略
    try {
        const response = await fetch(request);
        
        // 缓存成功的 GET 请求
        if (request.method === 'GET' && response.ok) {
            const cache = await caches.open(API_CACHE_NAME);
            
            // 限制缓存大小
            await trimCache(cache, MAX_API_CACHE_SIZE);
            
            cache.put(request, response.clone());
        }
        
        return response;
    } catch (error) {
        console.log('[SW] API request failed, trying cache:', url.pathname);
        
        const cached = await caches.match(request);
        if (cached) {
            // 添加离线标记
            const headers = new Headers(cached.headers);
            headers.set('X-Cache-Status', 'offline');
            
            return new Response(cached.body, {
                status: cached.status,
                statusText: cached.statusText,
                headers: headers
            });
        }
        
        // 返回错误响应
        return new Response(
            JSON.stringify({ error: '网络不可用' }),
            { 
                status: 503,
                headers: { 'Content-Type': 'application/json' }
            }
        );
    }
}

// 处理静态资源请求
async function handleStaticRequest(request) {
    // 缓存优先策略
    const cached = await caches.match(request);
    
    if (cached) {
        // 后台更新缓存
        fetchAndCache(request, STATIC_CACHE_NAME);
        return cached;
    }
    
    // 网络获取并缓存
    try {
        const response = await fetch(request);
        if (response.ok) {
            const cache = await caches.open(STATIC_CACHE_NAME);
            cache.put(request, response.clone());
        }
        return response;
    } catch (error) {
        console.error('[SW] Static request failed:', error);
        return new Response('Offline', { status: 503 });
    }
}

// 处理导航请求
async function handleNavigationRequest(request) {
    try {
        // 网络优先获取最新页面
        const response = await fetch(request);
        return response;
    } catch (error) {
        // 离线返回缓存的首页
        const cached = await caches.match('/');
        if (cached) {
            return cached;
        }
        
        // 返回离线页面
        return new Response(
            generateOfflinePage(),
            { 
                status: 200,
                headers: { 'Content-Type': 'text/html' }
            }
        );
    }
}

// 后台获取并缓存
async function fetchAndCache(request, cacheName) {
    try {
        const response = await fetch(request);
        if (response.ok) {
            const cache = await caches.open(cacheName);
            cache.put(request, response);
        }
    } catch (error) {
        // 忽略错误
    }
}

// 清理缓存
async function trimCache(cache, maxSize) {
    const keys = await cache.keys();
    if (keys.length >= maxSize) {
        // 删除最早的条目
        const deleteCount = Math.floor(maxSize / 4);
        for (let i = 0; i < deleteCount; i++) {
            await cache.delete(keys[i]);
        }
    }
}

// 判断是否为静态资源
function isStaticAsset(pathname) {
    return pathname.match(/\.(css|js|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot|webp)$/);
}

// 生成离线页面
function generateOfflinePage() {
    return `
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>离线 - Auto-Learner</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #eee;
        }
        .offline-container {
            text-align: center;
            padding: 40px;
        }
        .icon {
            font-size: 80px;
            margin-bottom: 20px;
        }
        h1 {
            font-size: 2em;
            margin-bottom: 15px;
            color: #667eea;
        }
        p {
            color: #aaa;
            margin-bottom: 30px;
        }
        button {
            padding: 12px 30px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border: none;
            border-radius: 8px;
            color: white;
            font-size: 1em;
            cursor: pointer;
        }
        button:hover {
            opacity: 0.9;
        }
    </style>
</head>
<body>
    <div class="offline-container">
        <div class="icon">📡</div>
        <h1>您已离线</h1>
        <p>请检查网络连接后重试</p>
        <button onclick="location.reload()">重新加载</button>
    </div>
</body>
</html>
    `;
}

// 消息处理 - 支持缓存更新
self.addEventListener('message', (event) => {
    if (event.data === 'skipWaiting') {
        self.skipWaiting();
    }
    
    if (event.data === 'clearCache') {
        event.waitUntil(
            caches.keys().then((names) => {
                return Promise.all(names.map((name) => caches.delete(name)));
            })
        );
    }
    
    if (event.data === 'getCacheStatus') {
        event.ports[0].postMessage({
            caches: {
                static: STATIC_CACHE_NAME,
                api: API_CACHE_NAME,
                data: DATA_CACHE_NAME
            }
        });
    }
});

// 推送通知处理（预留）
self.addEventListener('push', (event) => {
    if (event.data) {
        const data = event.data.json();
        
        event.waitUntil(
            self.registration.showNotification(data.title || 'Auto-Learner', {
                body: data.body || '有新消息',
                icon: '/static/icon-192.png',
                badge: '/static/icon-192.png',
                tag: data.tag || 'default'
            })
        );
    }
});

// 通知点击处理
self.addEventListener('notificationclick', (event) => {
    event.notification.close();
    
    event.waitUntil(
        self.clients.matchAll({ type: 'window' })
            .then((clients) => {
                // 如果已有窗口，打开它
                for (const client of clients) {
                    if (client.url === '/' && 'focus' in client) {
                        return client.focus();
                    }
                }
                // 否则打开新窗口
                if (self.clients.openWindow) {
                    return self.clients.openWindow('/');
                }
            })
    );
});

console.log('[SW] Service Worker loaded');
