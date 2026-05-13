/**
 * 用户认证模块
 * 提供登录、注册、token管理等功能
 */

class AuthManager {
    constructor() {
        this.token = localStorage.getItem('access_token');
        try {
            this.user = JSON.parse(localStorage.getItem('user') || 'null');
        } catch (e) {
            this.user = null;
            localStorage.removeItem('user');
        }
        this.API_BASE = window.location.origin;
    }

    /**
     * 检查是否已登录
     */
    isLoggedIn() {
        return !!this.token;
    }

    /**
     * 获取当前用户
     */
    getUser() {
        return this.user;
    }

    /**
     * 获取请求头（包含token）
     */
    getAuthHeaders() {
        const headers = {
            'Content-Type': 'application/json'
        };
        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }
        return headers;
    }

    /**
     * 用户注册
     */
    async register(username, email, password) {
        try {
            const response = await fetch(`${this.API_BASE}/auth/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, email, password })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || '注册失败');
            }

            // 保存token和用户信息
            this.token = data.access_token;
            this.user = data.user;
            localStorage.setItem('access_token', this.token);
            localStorage.setItem('user', JSON.stringify(this.user));

            return { success: true, data };
        } catch (error) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 用户登录
     */
    async login(username, password) {
        try {
            const response = await fetch(`${this.API_BASE}/auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || '登录失败');
            }

            // 保存token和用户信?
            this.token = data.access_token;
            this.user = data.user;
            localStorage.setItem('access_token', this.token);
            localStorage.setItem('user', JSON.stringify(this.user));

            return { success: true, data };
        } catch (error) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 用户登出
     */
    async logout() {
        try {
            if (this.token) {
                await fetch(`${this.API_BASE}/auth/logout`, {
                    method: 'POST',
                    headers: this.getAuthHeaders()
                });
            }
        } catch (e) {
            console.error('登出请求失败:', e);
        }

        // 清除本地存储
        this.token = null;
        this.user = null;
        localStorage.removeItem('access_token');
        localStorage.removeItem('user');
    }

    /**
     * 获取当前用户信息
     */
    async fetchUserInfo() {
        if (!this.token) return null;

        try {
            const response = await fetch(`${this.API_BASE}/auth/me`, {
                headers: this.getAuthHeaders()
            });

            if (!response.ok) {
                // Token可能已过?
                if (response.status === 401) {
                    this.logout();
                }
                return null;
            }

            const data = await response.json();
            this.user = data.user;
            localStorage.setItem('user', JSON.stringify(this.user));
            return data;
        } catch (error) {
            console.error('获取用户信息失败:', error);
            return null;
        }
    }

    /**
     * 确保用户已登录（用于保护路由?
     */
    requireAuth() {
        if (!this.isLoggedIn()) {
            this.showLoginModal();
            return false;
        }
        return true;
    }

    /**
     * 显示登录弹窗
     */
    showLoginModal() {
        const modal = document.getElementById('auth-modal');
        if (modal) {
            modal.style.display = 'flex';
            this.switchTab('login');
        }
    }

    /**
     * 隐藏登录弹窗
     */
    hideLoginModal() {
        const modal = document.getElementById('auth-modal');
        if (modal) {
            modal.style.display = 'none';
        }
    }

    /**
     * 切换登录/注册标签
     */
    switchTab(tab) {
        const loginForm = document.getElementById('login-form');
        const registerForm = document.getElementById('register-form');
        const loginTab = document.getElementById('login-tab');
        const registerTab = document.getElementById('register-tab');

        if (tab === 'login') {
            loginForm.style.display = 'block';
            registerForm.style.display = 'none';
            loginTab.classList.add('active');
            registerTab.classList.remove('active');
        } else {
            loginForm.style.display = 'none';
            registerForm.style.display = 'block';
            loginTab.classList.remove('active');
            registerTab.classList.add('active');
        }
    }

    /**
     * 更新UI显示
     */
    updateUI() {
        const userSection = document.getElementById('user-section');
        const loginBtn = document.getElementById('login-btn');
        const userInfo = document.getElementById('user-info');
        const username = document.getElementById('username-display');

        if (this.isLoggedIn() && this.user) {
            // 已登录状?
            if (loginBtn) loginBtn.style.display = 'none';
            if (userInfo) userInfo.style.display = 'flex';
            if (username) username.textContent = this.user.username;
        } else {
            // 未登录状?
            if (loginBtn) loginBtn.style.display = 'block';
            if (userInfo) userInfo.style.display = 'none';
        }
    }
}

// 全局认证管理器实?
const auth = new AuthManager();

// 页面加载时更新UI
document.addEventListener('DOMContentLoaded', () => {
    auth.updateUI();
    
    // 如果已登录，获取最新用户信?
    if (auth.isLoggedIn()) {
        auth.fetchUserInfo().then(() => {
            auth.updateUI();
        });
    }
});
