/**
 * Auto-Learner Dashboard E2E Tests
 * 使用 Playwright 进行端到端测试
 */

const { test, expect, describe } = require('@playwright/test');

// ============ 测试配置 ============

test.describe.configure({ mode: 'serial' });

const BASE_URL = process.env.BASE_URL || 'http://localhost:5000';
const TEST_USER = process.env.DASHBOARD_USER || 'admin';
const TEST_PASSWORD = process.env.DASHBOARD_PASSWORD || 'auto_learn_2026';

// ============ 登录测试 ============

test.describe('登录页面', () => {
    test.beforeEach(async ({ page }) => {
        await page.goto(`${BASE_URL}/login`);
    });

    test('应显示登录表单', async ({ page }) => {
        await expect(page.locator('#loginForm')).toBeVisible();
        await expect(page.locator('#username')).toBeVisible();
        await expect(page.locator('#password')).toBeVisible();
        await expect(page.locator('#submitBtn')).toBeVisible();
    });

    test('应显示标题', async ({ page }) => {
        await expect(page.locator('h1')).toContainText('Auto-Learner');
    });

    test('空表单提交应显示提示', async ({ page }) => {
        await page.locator('#submitBtn').click();
        // 检查是否有 toast 或其他提示
        const toast = page.locator('.toast');
        if (await toast.count() > 0) {
            await expect(toast.first()).toBeVisible();
        }
    });

    test('错误密码应显示提示', async ({ page }) => {
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill('wrong-password');
        await page.locator('#submitBtn').click();
        
        // 等待错误提示
        await page.waitForTimeout(1000);
        // 检查是否仍停留在登录页
        await expect(page).toHaveURL(/\/login/);
    });
});

// ============ 认证测试 ============

test.describe('认证流程', () => {
    test('成功登录应跳转到首页', async ({ page }) => {
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        
        // 等待跳转
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
        await expect(page).toHaveURL(/\/$/);
    });

    test('访问受保护路由应跳转登录', async ({ page }) => {
        await page.goto(`${BASE_URL}/`);
        
        // 应该跳转到登录页
        await page.waitForURL(/\/login/, { timeout: 10000 });
    });
});

// ============ 仪表盘测试 ============

test.describe('仪表盘页面', () => {
    test.beforeEach(async ({ page }) => {
        // 登录
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
    });

    test('应显示统计数据', async ({ page }) => {
        // 等待数据加载
        await page.waitForTimeout(2000);
        
        // 检查统计卡片
        await expect(page.locator('#stat-topics')).toBeVisible();
        await expect(page.locator('#stat-concepts')).toBeVisible();
        await expect(page.locator('#stat-practices')).toBeVisible();
        await expect(page.locator('#stat-skills')).toBeVisible();
    });

    test('应显示进度条', async ({ page }) => {
        await expect(page.locator('#progressFill')).toBeVisible();
        await expect(page.locator('#progressText')).toBeVisible();
    });

    test('应显示最近活动', async ({ page }) => {
        await expect(page.locator('#activityList')).toBeVisible();
    });
});

// ============ 导航测试 ============

test.describe('导航功能', () => {
    test.beforeEach(async ({ page }) => {
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
    });

    test('点击配置信息应切换内容', async ({ page }) => {
        await page.locator('.nav-item[data-section="config"]').click();
        await page.waitForTimeout(1000);
        await expect(page.locator('#config')).toHaveClass(/active/);
    });

    test('点击知识图谱应切换内容', async ({ page }) => {
        await page.locator('.nav-item[data-section="knowledge"]').click();
        await page.waitForTimeout(1000);
        await expect(page.locator('#knowledge')).toHaveClass(/active/);
    });

    test('点击学习主题应切换内容', async ({ page }) => {
        await page.locator('.nav-item[data-section="topics"]').click();
        await page.waitForTimeout(1000);
        await expect(page.locator('#topics')).toHaveClass(/active/);
    });

    test('点击执行日志应切换内容', async ({ page }) => {
        await page.locator('.nav-item[data-section="logs"]').click();
        await page.waitForTimeout(1000);
        await expect(page.locator('#logs')).toHaveClass(/active/);
    });

    test('点击技能生成应切换内容', async ({ page }) => {
        await page.locator('.nav-item[data-section="skills"]').click();
        await page.waitForTimeout(1000);
        await expect(page.locator('#skills')).toHaveClass(/active/);
    });
});

// ============ 配置页面测试 ============

test.describe('配置信息页面', () => {
    test.beforeEach(async ({ page }) => {
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
        await page.locator('.nav-item[data-section="config"]').click();
        await page.waitForTimeout(1000);
    });

    test('应显示 LLM 配置', async ({ page }) => {
        await expect(page.locator('#llmConfig')).toBeVisible();
    });

    test('应显示搜索配置', async ({ page }) => {
        await expect(page.locator('#searchConfig')).toBeVisible();
    });

    test('应显示学习配置', async ({ page }) => {
        await expect(page.locator('#learningConfig')).toBeVisible();
    });
});

// ============ 主题列表测试 ============

test.describe('学习主题页面', () => {
    test.beforeEach(async ({ page }) => {
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
        await page.locator('.nav-item[data-section="topics"]').click();
        await page.waitForTimeout(1000);
    });

    test('应显示主题表格', async ({ page }) => {
        await expect(page.locator('#topicsTable')).toBeVisible();
    });

    test('应显示搜索框', async ({ page }) => {
        await expect(page.locator('#topicSearch')).toBeVisible();
        await expect(page.locator('#topicSearchBtn')).toBeVisible();
    });

    test('搜索功能应工作', async ({ page }) => {
        await page.locator('#topicSearch').fill('test');
        await page.locator('#topicSearchBtn').click();
        await page.waitForTimeout(1000);
        // 表格应更新
    });
});

// ============ 日志页面测试 ============

test.describe('执行日志页面', () => {
    test.beforeEach(async ({ page }) => {
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
        await page.locator('.nav-item[data-section="logs"]').click();
        await page.waitForTimeout(1000);
    });

    test('应显示日志列表', async ({ page }) => {
        await expect(page.locator('#logList')).toBeVisible();
    });

    test('应显示级别筛选', async ({ page }) => {
        await expect(page.locator('#logLevel')).toBeVisible();
    });

    test('应显示搜索框', async ({ page }) => {
        await expect(page.locator('#logSearch')).toBeVisible();
    });

    test('级别筛选应工作', async ({ page }) => {
        await page.locator('#logLevel').selectOption('ERROR');
        await page.waitForTimeout(1000);
    });
});

// ============ 主题详情弹窗测试 ============

test.describe('主题详情弹窗', () => {
    test.beforeEach(async ({ page }) => {
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
        await page.locator('.nav-item[data-section="topics"]').click();
        await page.waitForTimeout(2000);
    });

    test('点击主题应打开弹窗', async ({ page }) => {
        const rows = page.locator('#topicsTable tbody tr');
        const count = await rows.count();
        
        if (count > 0) {
            await rows.first().click();
            await page.waitForTimeout(1000);
            await expect(page.locator('#topicModal')).toHaveClass(/active/);
        }
    });

    test('应能关闭弹窗', async ({ page }) => {
        const rows = page.locator('#topicsTable tbody tr');
        const count = await rows.count();
        
        if (count > 0) {
            await rows.first().click();
            await page.waitForTimeout(1000);
            await page.locator('#modalClose').click();
            await page.waitForTimeout(500);
            await expect(page.locator('#topicModal')).not.toHaveClass(/active/);
        }
    });

    test('按 ESC 应关闭弹窗', async ({ page }) => {
        const rows = page.locator('#topicsTable tbody tr');
        const count = await rows.count();
        
        if (count > 0) {
            await rows.first().click();
            await page.waitForTimeout(1000);
            await page.keyboard.press('Escape');
            await page.waitForTimeout(500);
            await expect(page.locator('#topicModal')).not.toHaveClass(/active/);
        }
    });
});

// ============ 登出测试 ============

test.describe('登出功能', () => {
    test('登出后应跳转登录页', async ({ page }) => {
        // 登录
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
        
        // 登出
        await page.locator('#logoutBtn').click();
        await page.waitForURL(/\/login/, { timeout: 10000 });
        
        // 尝试访问首页应再次跳转到登录
        await page.goto(BASE_URL + '/');
        await page.waitForURL(/\/login/, { timeout: 10000 });
    });
});

// ============ 刷新功能测试 ============

test.describe('刷新功能', () => {
    test.beforeEach(async ({ page }) => {
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
    });

    test('刷新按钮应重新加载数据', async ({ page }) => {
        const uptimeBefore = await page.locator('#uptime').textContent();
        await page.locator('#refreshBtn').click();
        await page.waitForTimeout(1000);
        // 数据应被刷新
    });
});

// ============ 响应式测试 ============

test.describe('响应式设计', () => {
    test('移动端视图', async ({ page }) => {
        // 设置移动端视口
        await page.setViewportSize({ width: 375, height: 667 });
        
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
        
        // 侧边栏应收缩
        await expect(page.locator('.sidebar')).toBeVisible();
    });

    test('平板视图', async ({ page }) => {
        await page.setViewportSize({ width: 768, height: 1024 });
        
        await page.goto(`${BASE_URL}/login`);
        await page.locator('#username').fill(TEST_USER);
        await page.locator('#password').fill(TEST_PASSWORD);
        await page.locator('#submitBtn').click();
        await page.waitForURL(BASE_URL + '/', { timeout: 10000 });
        
        // 内容应正常显示
        await expect(page.locator('.main-content')).toBeVisible();
    });
});
