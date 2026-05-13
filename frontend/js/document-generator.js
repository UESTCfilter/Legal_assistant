/**
 * 文书生成模块
 */

class DocumentGenerator {
    constructor() {
        this.API_BASE = window.location.origin;
        this.templates = [];
        this.currentDoc = null;
        this.loaded = false;
    }

    /**
     * 获取文书模板列表
     */
    async loadTemplates() {
        try {
            const response = await fetch(`${this.API_BASE}/document/templates`);
            const data = await response.json();
            if (data.status === 'success') {
                this.templates = data.templates;
                return data.templates;
            }
            return [];
        } catch (error) {
            console.error('加载模板失败:', error);
            return [];
        }
    }

    /**
     * 生成文书
     */
    async generateDocument(docType, caseDescription, additionalInfo = null) {
        const headers = {
            'Content-Type': 'application/json'
        };
        
        if (auth.isLoggedIn()) {
            headers['Authorization'] = `Bearer ${auth.token}`;
        }

        try {
            const response = await fetch(`${this.API_BASE}/document/generate`, {
                method: 'POST',
                headers,
                body: JSON.stringify({
                    doc_type: docType,
                    case_description: caseDescription,
                    additional_info: additionalInfo
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || '生成失败');
            }

            this.currentDoc = data;
            return { success: true, data };
        } catch (error) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 预览文书
     */
    async previewDocument(docType, caseInfo) {
        try {
            const response = await fetch(`${this.API_BASE}/document/preview`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    doc_type: docType,
                    case_info: caseInfo
                })
            });

            const data = await response.json();

            if (data.status === 'success') {
                return { success: true, content: data.content };
            }
            throw new Error('预览失败');
        } catch (error) {
            return { success: false, error: error.message };
        }
    }

    /**
     * 获取用户生成的文书列表
     */
    async getUserDocuments() {
        if (!auth.isLoggedIn()) return [];

        try {
            const response = await fetch(`${this.API_BASE}/user/documents/generated`, {
                headers: auth.getAuthHeaders()
            });

            const data = await response.json();
            if (data.status === 'success') {
                return data.documents;
            }
            return [];
        } catch (error) {
            console.error('获取文书列表失败:', error);
            return [];
        }
    }

    /**
     * 渲染文书生成器界面
     */
    render() {
        return `
            <div class="docgen-container">
                <div class="docgen-header">
                    <h2>📝 法律文书生成</h2>
                    <p>根据案情自动生成专业法律文书</p>
                </div>
                
                <div class="docgen-form">
                    <div class="form-group">
                        <label>选择文书类型</label>
                        <select id="doc-type-select" class="docgen-select" onchange="docGen.onTemplateChange()">
                            <option value="">请选择文书类型...</option>
                            ${this.templates.map(t => `
                                <option value="${t.name}">${t.name} - ${t.description}</option>
                            `).join('')}
                        </select>
                    </div>
                    
                    <div class="form-group" id="required-fields" style="display:none;">
                        <label>需要填写的信息</label>
                        <div class="required-fields-list" id="fields-list"></div>
                    </div>
                    
                    <div class="form-group">
                        <label>案情描述 <span class="hint">（请尽量详细描述案件经过、时间、人物、诉求等）</span></label>
                        <textarea id="case-description" class="docgen-textarea" 
                            placeholder="例如：我是张三，2023年5月入职某公司担任程序员，月薪15000元。公司一直未与我签订劳动合同，也未缴纳社保。2024年3月，公司无故将我辞退，未支付任何经济补偿。我要求公司支付双倍工资差额、经济补偿金和补缴社保。"
                            rows="8"></textarea>
                    </div>
                    
                    <button class="docgen-submit" id="generate-btn" onclick="docGen.generate()">
                        <span class="btn-text">生成文书</span>
                        <span class="btn-loading" style="display:none;">生成中...</span>
                    </button>
                </div>
                
                <div class="docgen-result" id="docgen-result" style="display:none;">
                    <div class="result-header">
                        <h3>生成结果</h3>
                        <div class="result-actions">
                            <button class="btn-secondary" onclick="docGen.copyToClipboard()">📋 复制</button>
                            <button class="btn-primary" onclick="docGen.downloadTxt()">💾 下载</button>
                        </div>
                    </div>
                    <div class="result-content">
                        <div class="result-info" id="result-info"></div>
                        <pre class="document-content" id="document-content"></pre>
                    </div>
                </div>
                
                <div class="docgen-error" id="docgen-error" style="display:none;"></div>
            </div>
        `;
    }

    /**
     * 模板选择变化时
     */
    onTemplateChange() {
        const select = document.getElementById('doc-type-select');
        const templateName = select.value;
        const fieldsDiv = document.getElementById('required-fields');
        const fieldsList = document.getElementById('fields-list');
        
        if (!templateName) {
            fieldsDiv.style.display = 'none';
            return;
        }
        
        const template = this.templates.find(t => t.name === templateName);
        if (template) {
            fieldsList.innerHTML = template.required_fields.map(f => 
                `<span class="field-tag">${f}</span>`
            ).join('');
            fieldsDiv.style.display = 'block';
        }
    }

    /**
     * 生成文书
     */
    async generate() {
        const docType = document.getElementById('doc-type-select').value;
        const caseDescription = document.getElementById('case-description').value.trim();
        const btn = document.getElementById('generate-btn');
        const btnText = btn.querySelector('.btn-text');
        const btnLoading = btn.querySelector('.btn-loading');
        const errorDiv = document.getElementById('docgen-error');
        const resultDiv = document.getElementById('docgen-result');
        
        // 验证
        if (!docType) {
            errorDiv.textContent = '请选择文书类型';
            errorDiv.style.display = 'block';
            return;
        }
        
        if (!caseDescription || caseDescription.length < 20) {
            errorDiv.textContent = '案情描述过于简单，请至少输入20个字以上';
            errorDiv.style.display = 'block';
            return;
        }
        
        // 检查登录状态
        if (!auth.isLoggedIn()) {
            auth.showLoginModal();
            return;
        }
        
        errorDiv.style.display = 'none';
        btn.disabled = true;
        btnText.style.display = 'none';
        btnLoading.style.display = 'inline';
        
        const result = await this.generateDocument(docType, caseDescription);
        
        btn.disabled = false;
        btnText.style.display = 'inline';
        btnLoading.style.display = 'none';
        
        if (result.success) {
            this.showResult(result.data);
        } else {
            errorDiv.textContent = result.error;
            errorDiv.style.display = 'block';
        }
    }

    /**
     * 显示生成结果
     */
    showResult(data) {
        const resultDiv = document.getElementById('docgen-result');
        const infoDiv = document.getElementById('result-info');
        const contentPre = document.getElementById('document-content');
        
        infoDiv.innerHTML = `
            <div class="info-item"><strong>文书类型：</strong>${data.doc_type}</div>
            <div class="info-item"><strong>文书标题：</strong>${data.title}</div>
            <div class="info-item"><strong>生成时间：</strong>${new Date(data.generated_at).toLocaleString()}</div>
            <div class="info-item"><strong>案件摘要：</strong>${data.summary}</div>
        `;
        
        contentPre.textContent = data.content;
        resultDiv.style.display = 'block';
        resultDiv.scrollIntoView({ behavior: 'smooth' });
    }

    /**
     * 复制到剪贴板
     */
    async copyToClipboard() {
        if (!this.currentDoc) return;
        
        try {
            await navigator.clipboard.writeText(this.currentDoc.content);
            alert('已复制到剪贴板');
        } catch (err) {
            // 降级方案
            const textarea = document.createElement('textarea');
            textarea.value = this.currentDoc.content;
            document.body.appendChild(textarea);
            textarea.select();
            document.execCommand('copy');
            document.body.removeChild(textarea);
            alert('已复制到剪贴板');
        }
    }

    /**
     * 下载为文本文件
     */
    downloadTxt() {
        if (!this.currentDoc) return;
        
        const blob = new Blob([this.currentDoc.content], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${this.currentDoc.title}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }
}

// 全局实例
const docGen = new DocumentGenerator();
