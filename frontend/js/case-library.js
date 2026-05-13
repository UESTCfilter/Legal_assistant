/**
 * 案例库模块
 */

class CaseLibrary {
    constructor() {
        this.API_BASE = window.location.origin;
        this.categories = [];
        this.cases = [];
        this.currentCategory = '全部';
        this.currentCase = null;
        this.loaded = false;
    }

    /**
     * 加载案例分类
     */
    async loadCategories() {
        try {
            const response = await fetch(`${this.API_BASE}/cases/categories`);
            const data = await response.json();
            if (data.status === 'success') {
                this.categories = data.categories;
                return data.categories;
            }
            return [];
        } catch (error) {
            console.error('加载分类失败:', error);
            return [];
        }
    }

    /**
     * 加载案例列表
     */
    async loadCases(category = '全部', limit = 200) {
        try {
            const url = new URL(`${this.API_BASE}/cases`);
            if (category && category !== '全部') {
                url.searchParams.append('category', category);
            }
            url.searchParams.append('limit', limit);

            const response = await fetch(url);
            const data = await response.json();
            if (data.status === 'success') {
                this.cases = data.cases;
                return data;
            }
            return { cases: [], total: 0 };
        } catch (error) {
            console.error('加载案例失败:', error);
            return { cases: [], total: 0 };
        }
    }

    /**
     * 搜索案例
     */
    async searchCases(query, category = null, limit = 10) {
        try {
            const response = await fetch(`${this.API_BASE}/cases/search`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query, category, limit })
            });

            const data = await response.json();
            if (data.status === 'success') {
                return data.cases;
            }
            return [];
        } catch (error) {
            console.error('搜索案例失败:', error);
            return [];
        }
    }

    /**
     * 获取案例详情
     */
    async getCaseDetail(caseId) {
        try {
            const response = await fetch(`${this.API_BASE}/cases/${caseId}`);
            const data = await response.json();
            if (data.status === 'success') {
                this.currentCase = data.case;
                return data;
            }
            return null;
        } catch (error) {
            console.error('获取案例详情失败:', error);
            return null;
        }
    }

    /**
     * 根据问题推荐案例
     */
    async recommendCases(question, limit = 5) {
        try {
            const response = await fetch(`${this.API_BASE}/cases/recommend`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                body: `question=${encodeURIComponent(question)}&limit=${limit}`
            });

            const data = await response.json();
            if (data.status === 'success') {
                return data.cases;
            }
            return [];
        } catch (error) {
            console.error('推荐案例失败:', error);
            return [];
        }
    }

    /**
     * 渲染案例库主界面
     */
    render() {
        return `
            <div class="case-library-container">
                <div class="case-library-header">
                    <h2>📚 案例库</h2>
                    <p>典型案例参考，了解司法实践</p>
                    <button class="btn-secondary" onclick="caseLibrary.showCreateForm()" style="margin-top:12px;">➕ 新增案例</button>
                </div>
                
                <!-- 搜索框 -->
                <div class="case-search-bar">
                    <input type="text" id="case-search-input" 
                        placeholder="搜索案例标题、关键词..." 
                        class="case-search-input"
                        onkeypress="if(event.key==='Enter') caseLibrary.handleSearch()">
                    <button class="case-search-btn" onclick="caseLibrary.handleSearch()">🔍 搜索</button>
                </div>
                
                <!-- 分类标签 -->
                <div class="case-categories" id="case-categories">
                    ${this.renderCategories()}
                </div>
                
                <!-- 案例列表 -->
                <div class="case-list" id="case-list">
                    <div class="case-loading">
                        <div class="loading"></div>
                        <p>加载中...</p>
                    </div>
                </div>
            </div>
            
            <!-- 案例详情弹窗 -->
            <div class="case-modal" id="case-modal" style="display:none;">
                <div class="case-modal-content" id="case-modal-content">
                    <!-- 动态加载详情 -->
                </div>
            </div>
            
            <!-- 新增案例弹窗 -->
            <div class="case-modal" id="case-create-modal" style="display:none;">
                <div class="case-modal-content" id="case-create-modal-content" style="max-height:85vh;overflow-y:auto;">
                    ${this.renderCreateForm()}
                </div>
            </div>
        `;
    }
    
    /**
     * 渲染新增案例表单
     */
    renderCreateForm() {
        return `
            <div class="case-detail">
                <button class="case-modal-close" onclick="caseLibrary.closeCreateModal()">×</button>
                <div class="case-detail-header">
                    <h2>➕ 新增案例</h2>
                </div>
                <form id="case-create-form" onsubmit="caseLibrary.submitCreate(event)">
                    <div class="case-section">
                        <label>案例标题 *</label>
                        <input type="text" name="title" required style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;">
                    </div>
                    <div class="case-section">
                        <label>案件类型 *</label>
                        <input type="text" name="category" required placeholder="如：劳动纠纷、婚姻家庭、合同纠纷" style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;">
                    </div>
                    <div class="case-section">
                        <label>案号</label>
                        <input type="text" name="case_number" placeholder="(2023)京01民终1234号" style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;">
                    </div>
                    <div class="case-section">
                        <label>审理法院</label>
                        <input type="text" name="court" placeholder="北京市第一中级人民法院" style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;">
                    </div>
                    <div class="case-section">
                        <label>判决日期</label>
                        <input type="date" name="judgment_date" style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;">
                    </div>
                    <div class="case-section">
                        <label>案例来源</label>
                        <input type="text" name="case_source" placeholder="最高人民法院公报 / 地方典型案例 / 用户添加" style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;">
                    </div>
                    <div class="case-section">
                        <label>案情简介 *</label>
                        <textarea name="case_summary" required rows="4" placeholder="简述案件事实经过..." style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;resize:vertical;"></textarea>
                    </div>
                    <div class="case-section">
                        <label>裁判要点（每行一条）</label>
                        <textarea name="judgment_points" rows="3" placeholder="要点1\n要点2\n要点3" style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;resize:vertical;"></textarea>
                    </div>
                    <div class="case-section">
                        <label>判决结果</label>
                        <textarea name="judgment_result" rows="2" placeholder="法院判决内容..." style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;resize:vertical;"></textarea>
                    </div>
                    <div class="case-section">
                        <label>相关法条（每行一条）</label>
                        <textarea name="relevant_laws" rows="2" placeholder="《民法典》第XX条\n《劳动合同法》第XX条" style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;resize:vertical;"></textarea>
                    </div>
                    <div class="case-section">
                        <label>参考价值</label>
                        <textarea name="reference_value" rows="2" placeholder="该案例的指导意义和参考价值..." style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;resize:vertical;"></textarea>
                    </div>
                    <div class="case-section">
                        <label>关键词（用逗号分隔）</label>
                        <input type="text" name="keywords" placeholder="关键词1, 关键词2, 关键词3" style="width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;margin-top:4px;">
                    </div>
                    <div style="display:flex;gap:12px;justify-content:flex-end;margin-top:16px;">
                        <button type="button" class="btn-secondary" onclick="caseLibrary.closeCreateModal()">取消</button>
                        <button type="submit" class="send-btn" style="width:auto;padding:10px 24px;">保存案例</button>
                    </div>
                </form>
            </div>
        `;
    }
    
    /**
     * 显示创建表单
     */
    showCreateForm() {
        const modal = document.getElementById('case-create-modal');
        modal.style.display = 'flex';
    }
    
    /**
     * 关闭创建表单
     */
    closeCreateModal() {
        document.getElementById('case-create-modal').style.display = 'none';
    }
    
    /**
     * 提交创建
     */
    async submitCreate(event) {
        event.preventDefault();
        const form = event.target;
        const btn = form.querySelector('button[type="submit"]');
        btn.disabled = true;
        btn.textContent = '保存中...';
        
        const formData = new FormData(form);
        const data = {
            title: formData.get('title'),
            category: formData.get('category'),
            case_source: formData.get('case_source') || '用户添加',
            case_number: formData.get('case_number') || null,
            judgment_date: formData.get('judgment_date') || null,
            court: formData.get('court') || null,
            case_summary: formData.get('case_summary'),
            judgment_points: (formData.get('judgment_points') || '').split('\n').filter(s => s.trim()),
            judgment_result: formData.get('judgment_result') || '',
            relevant_laws: (formData.get('relevant_laws') || '').split('\n').filter(s => s.trim()),
            reference_value: formData.get('reference_value') || '',
            keywords: (formData.get('keywords') || '').split(/[,，]/).map(s => s.trim()).filter(s => s)
        };
        
        try {
            const response = await fetch(`${this.API_BASE}/cases`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });
            const result = await response.json();
            if (result.status === 'success') {
                alert('案例创建成功！');
                this.closeCreateModal();
                form.reset();
                // 刷新列表
                await this.init();
            } else {
                alert('创建失败: ' + (result.detail || '未知错误'));
            }
        } catch (error) {
            alert('创建失败: ' + error.message);
        } finally {
            btn.disabled = false;
            btn.textContent = '保存案例';
        }
    }

    /**
     * 渲染分类标签
     */
    renderCategories() {
        if (this.categories.length === 0) {
            return '<div class="category-tags-loading">加载中...</div>';
        }
        
        return `
            <div class="category-tags">
                ${this.categories.map(cat => `
                    <button class="category-tag ${cat.name === this.currentCategory ? 'active' : ''}"
                            onclick="caseLibrary.selectCategory('${cat.name}')">
                        ${cat.name}
                        <span class="count">${cat.count}</span>
                    </button>
                `).join('')}
            </div>
        `;
    }

    /**
     * 渲染案例列表
     */
    renderCaseList(cases) {
        if (cases.length === 0) {
            return '<div class="case-empty">暂无相关案例</div>';
        }
        
        return cases.map(caseItem => `
            <div class="case-card" onclick="caseLibrary.showCaseDetail('${caseItem.id}')">
                <div class="case-card-header">
                    <span class="case-category">${caseItem.category}</span>
                    <span class="case-date">${caseItem.judgment_date || ''}</span>
                </div>
                <h3 class="case-title">${caseItem.title}</h3>
                <p class="case-summary">${this.truncateText(caseItem.case_summary, 100)}</p>
                <div class="case-footer">
                    <span class="case-court">${caseItem.court || caseItem.case_source}</span>
                    <span class="case-keywords">
                        ${caseItem.keywords.slice(0, 3).map(k => `<span class="keyword-tag">${k}</span>`).join('')}
                    </span>
                </div>
            </div>
        `).join('');
    }

    /**
     * 渲染案例详情
     */
    renderCaseDetail(data) {
        const caseItem = data.case;
        const relatedCases = data.related_cases || [];
        
        return `
            <div class="case-detail">
                <button class="case-modal-close" onclick="caseLibrary.closeModal()">×</button>
                
                <div class="case-detail-header">
                    <span class="case-detail-category">${caseItem.category}</span>
                    <h2>${caseItem.title}</h2>
                    <div class="case-meta">
                        ${caseItem.case_number ? `<span>案号：${caseItem.case_number}</span>` : ''}
                        ${caseItem.court ? `<span>法院：${caseItem.court}</span>` : ''}
                        ${caseItem.judgment_date ? `<span>日期：${caseItem.judgment_date}</span>` : ''}
                    </div>
                </div>
                
                <div class="case-detail-content">
                    <section class="case-section">
                        <h4>📋 案情简介</h4>
                        <p>${caseItem.case_summary.replace(/\n/g, '<br>')}</p>
                    </section>
                    
                    <section class="case-section">
                        <h4>⚖️ 裁判要点</h4>
                        <ul>
                            ${caseItem.judgment_points.map(point => `<li>${point}</li>`).join('')}
                        </ul>
                    </section>
                    
                    <section class="case-section">
                        <h4>📌 判决结果</h4>
                        <p>${caseItem.judgment_result.replace(/\n/g, '<br>')}</p>
                    </section>
                    
                    <section class="case-section">
                        <h4>📖 相关法条</h4>
                        <div class="law-tags">
                            ${caseItem.relevant_laws.map(law => `<span class="law-tag">${law}</span>`).join('')}
                        </div>
                    </section>
                    
                    <section class="case-section">
                        <h4>💡 参考价值</h4>
                        <p>${caseItem.reference_value}</p>
                    </section>
                    
                    ${relatedCases.length > 0 ? `
                    <section class="case-section">
                        <h4>🔗 相关案例</h4>
                        <div class="related-cases">
                            ${relatedCases.map(c => `
                                <div class="related-case-item" onclick="caseLibrary.showCaseDetail('${c.id}')">
                                    <span class="related-case-title">${c.title}</span>
                                    <span class="related-case-category">${c.category}</span>
                                </div>
                            `).join('')}
                        </div>
                    </section>
                    ` : ''}
                </div>
            </div>
        `;
    }

    /**
     * 初始化
     */
    async init() {
        // 加载分类
        await this.loadCategories();
        document.getElementById('case-categories').innerHTML = this.renderCategories();
        
        // 加载案例
        await this.loadCaseList();
    }

    /**
     * 加载案例列表
     */
    async loadCaseList() {
        const listContainer = document.getElementById('case-list');
        listContainer.innerHTML = '<div class="case-loading"><div class="loading"></div><p>加载中...</p></div>';
        
        const data = await this.loadCases(this.currentCategory);
        listContainer.innerHTML = this.renderCaseList(data.cases);
    }

    /**
     * 选择分类
     */
    async selectCategory(category) {
        this.currentCategory = category;
        
        // 更新UI
        document.querySelectorAll('.category-tag').forEach(tag => {
            tag.classList.toggle('active', tag.textContent.includes(category));
        });
        
        // 重新加载
        await this.loadCaseList();
    }

    /**
     * 搜索处理
     */
    async handleSearch() {
        const query = document.getElementById('case-search-input').value.trim();
        if (!query) {
            await this.loadCaseList();
            return;
        }
        
        const listContainer = document.getElementById('case-list');
        listContainer.innerHTML = '<div class="case-loading"><div class="loading"></div><p>搜索中...</p></div>';
        
        const results = await this.searchCases(query, this.currentCategory);
        listContainer.innerHTML = this.renderCaseList(results);
    }

    /**
     * 显示案例详情
     */
    async showCaseDetail(caseId) {
        const modal = document.getElementById('case-modal');
        const content = document.getElementById('case-modal-content');
        
        content.innerHTML = '<div class="case-loading"><div class="loading"></div><p>加载中...</p></div>';
        modal.style.display = 'flex';
        
        const data = await this.getCaseDetail(caseId);
        if (data) {
            content.innerHTML = this.renderCaseDetail(data);
        } else {
            content.innerHTML = '<div class="case-error">加载失败</div>';
        }
    }

    /**
     * 关闭弹窗
     */
    closeModal() {
        document.getElementById('case-modal').style.display = 'none';
    }

    /**
     * 截断文本
     */
    truncateText(text, maxLength) {
        if (!text || text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    }
}

// 全局实例
const caseLibrary = new CaseLibrary();
