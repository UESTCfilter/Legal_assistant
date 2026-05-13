/**


 * 知识图谱可视化模块


 */





class KnowledgeGraphVisualizer {


    constructor(containerId, apiBaseUrl = '') {


        this.container = document.getElementById(containerId);


        this.apiBaseUrl = apiBaseUrl;


        this.svg = null;


        this.simulation = null;


        this.nodes = [];


        this.edges = [];


        this.transform = { x: 0, y: 0, k: 1 };


        this.selectedNode = null;


        


        this.colors = {


            concept: '#e74c3c',


            law: '#c0392b',


            document: '#2ecc71',


            keyword: '#1e3a5f',


            default: '#95a5a6'


        };





        this.init();


    }





    init() {


        if (!this.container) {


            console.error('知识图谱容器不存在');


            return;


        }





        // 创建SVG


        this.svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');


        this.svg.setAttribute('width', '100%');


        this.svg.setAttribute('height', '100%');


        this.svg.style.cursor = 'grab';


        


        // 创建主要的g元素用于变换


        this.mainGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g');


        this.svg.appendChild(this.mainGroup);


        


        // 创建边和节点的组


        this.edgesGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g');


        this.nodesGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g');


        this.labelsGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g');


        


        this.mainGroup.appendChild(this.edgesGroup);


        this.mainGroup.appendChild(this.nodesGroup);


        this.mainGroup.appendChild(this.labelsGroup);


        


        this.container.appendChild(this.svg);





        // 添加缩放和平移


        this.setupZoomPan();


        


        // 添加图例


        this.addLegend();


        


        // 添加控制按钮


        this.addControls();


    }





    setupZoomPan() {


        let isDragging = false;


        let startX, startY;





        this.svg.addEventListener('mousedown', (e) => {


            if (e.target === this.svg || e.target === this.mainGroup) {


                isDragging = true;


                startX = e.clientX - this.transform.x;


                startY = e.clientY - this.transform.y;


                this.svg.style.cursor = 'grabbing';


            }


        });





        window.addEventListener('mousemove', (e) => {


            if (isDragging) {


                this.transform.x = e.clientX - startX;


                this.transform.y = e.clientY - startY;


                this.updateTransform();


            }


        });





        window.addEventListener('mouseup', () => {


            isDragging = false;


            this.svg.style.cursor = 'grab';


        });





        this.svg.addEventListener('wheel', (e) => {


            e.preventDefault();


            const scaleFactor = e.deltaY > 0 ? 0.9 : 1.1;


            this.transform.k *= scaleFactor;


            this.transform.k = Math.max(0.1, Math.min(5, this.transform.k));


            this.updateTransform();


        });


    }





    updateTransform() {


        this.mainGroup.setAttribute(


            'transform',


            `translate(${this.transform.x}, ${this.transform.y}) scale(${this.transform.k})`


        );


    }





    addLegend() {


        const legend = document.createElement('div');


        legend.className = 'graph-legend';


        legend.innerHTML = `


            <h4>图例</h4>


            <div class="legend-item">


                <span class="legend-dot" style="background: ${this.colors.concept}"></span>


                <span>法律概念</span>


            </div>


            <div class="legend-item">


                <span class="legend-dot" style="background: ${this.colors.law}"></span>


                <span>法律法规</span>


            </div>


            <div class="legend-item">


                <span class="legend-dot" style="background: ${this.colors.document}"></span>


                <span>知识文档</span>


            </div>


            <div class="legend-item">


                <span class="legend-dot" style="background: ${this.colors.keyword}"></span>


                <span>关键词</span>


            </div>


        `;


        this.container.appendChild(legend);


    }





    addControls() {


        const controls = document.createElement('div');


        controls.className = 'graph-controls';


        controls.innerHTML = `


            <button id="reset-view" title="重置视图">


                <svg viewBox="0 0 24 24" width="20" height="20">


                    <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" fill="none" stroke="currentColor" stroke-width="2"/>


                    <path d="M3 3v5h5" fill="none" stroke="currentColor" stroke-width="2"/>


                </svg>


            </button>


            <button id="zoom-in" title="放大">


                <svg viewBox="0 0 24 24" width="20" height="20">


                    <circle cx="11" cy="11" r="8" fill="none" stroke="currentColor" stroke-width="2"/>


                    <path d="M21 21l-4.35-4.35M11 8v6M8 11h6" stroke="currentColor" stroke-width="2"/>


                </svg>


            </button>


            <button id="zoom-out" title="缩小">


                <svg viewBox="0 0 24 24" width="20" height="20">


                    <circle cx="11" cy="11" r="8" fill="none" stroke="currentColor" stroke-width="2"/>


                    <path d="M21 21l-4.35-4.35M8 11h6" stroke="currentColor" stroke-width="2"/>


                </svg>


            </button>


        `;


        this.container.appendChild(controls);





        // 绑定事件


        controls.querySelector('#reset-view').addEventListener('click', () => {


            this.transform = { x: 0, y: 0, k: 1 };


            this.updateTransform();


        });





        controls.querySelector('#zoom-in').addEventListener('click', () => {


            this.transform.k = Math.min(5, this.transform.k * 1.2);


            this.updateTransform();


        });





        controls.querySelector('#zoom-out').addEventListener('click', () => {


            this.transform.k = Math.max(0.1, this.transform.k / 1.2);


            this.updateTransform();


        });


    }





    async loadGraph(maxNodes = 50) {


        try {


            this.showLoading();


            


            const response = await fetch(


                `${this.apiBaseUrl}/knowledge/graph?max_nodes=${maxNodes}`


            );


            


            if (!response.ok) {


                throw new Error(`HTTP error! status: ${response.status}`);


            }





            const data = await response.json();


            this.nodes = data.nodes || [];


            this.edges = data.edges || [];


            


            this.render();


            this.hideLoading();


        } catch (error) {


            console.error('加载知识图谱失败:', error);


            this.showError('加载知识图谱失败');


        }


    }





    render() {


        // 清空现有内容


        this.edgesGroup.innerHTML = '';


        this.nodesGroup.innerHTML = '';


        this.labelsGroup.innerHTML = '';





        // 计算中心点


        const centerX = this.container.clientWidth / 2;


        const centerY = this.container.clientHeight / 2;





        // 渲染边


        this.edges.forEach(edge => {


            const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');


            line.setAttribute('x1', edge.source.x + centerX);


            line.setAttribute('y1', edge.source.y + centerY);


            line.setAttribute('x2', edge.target.x + centerX);


            line.setAttribute('y2', edge.target.y + centerY);


            line.setAttribute('stroke', edge.color || '#bdc3c7');


            line.setAttribute('stroke-width', Math.max(1, edge.weight || 1));


            line.setAttribute('opacity', '0.6');


            this.edgesGroup.appendChild(line);


        });





        // 渲染节点


        this.nodes.forEach(node => {


            const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');


            g.setAttribute('transform', `translate(${node.x + centerX}, ${node.y + centerY})`);


            g.style.cursor = 'pointer';


            


            // 节点圆形


            const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');


            circle.setAttribute('r', node.size || 10);


            circle.setAttribute('fill', node.color || this.colors[node.category] || this.colors.default);


            circle.setAttribute('stroke', '#fff');


            circle.setAttribute('stroke-width', '2');


            circle.setAttribute('class', 'graph-node');


            


            // 添加交互


            g.addEventListener('mouseenter', () => {


                circle.setAttribute('r', (node.size || 10) * 1.2);


                this.showTooltip(node, node.x + centerX, node.y + centerY);


            });


            


            g.addEventListener('mouseleave', () => {


                circle.setAttribute('r', node.size || 10);


                this.hideTooltip();


            });





            g.addEventListener('click', () => {


                this.onNodeClick(node);


            });





            g.appendChild(circle);


            this.nodesGroup.appendChild(g);





            // 节点标签


            if (node.size > 15 || node.category === 'document') {


                const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');


                text.setAttribute('x', node.x + centerX);


                text.setAttribute('y', node.y + centerY + (node.size || 10) + 15);


                text.setAttribute('text-anchor', 'middle');


                text.setAttribute('font-size', '12');


                text.setAttribute('fill', '#2c3e50');


                text.textContent = node.label;


                this.labelsGroup.appendChild(text);


            }


        });


    }





    showTooltip(node, x, y) {


        let tooltip = document.getElementById('graph-tooltip');


        if (!tooltip) {


            tooltip = document.createElement('div');


            tooltip.id = 'graph-tooltip';


            tooltip.className = 'graph-tooltip';


            this.container.appendChild(tooltip);


        }





        const rect = this.container.getBoundingClientRect();


        tooltip.style.left = (x + 10) + 'px';


        tooltip.style.top = (y - 30) + 'px';


        tooltip.innerHTML = `


            <strong>${node.label}</strong><br>


            <small>${this.getCategoryName(node.category)}</small>


            ${node.properties?.frequency ? `<br><small>出现次数: ${node.properties.frequency}</small>` : ''}


        `;


        tooltip.style.display = 'block';


    }





    hideTooltip() {


        const tooltip = document.getElementById('graph-tooltip');


        if (tooltip) {


            tooltip.style.display = 'none';


        }


    }





    getCategoryName(category) {


        const names = {


            concept: '法律概念',


            law: '法律法规',


            document: '知识文档',


            keyword: '关键词',


        };


        return names[category] || category;


    }





    onNodeClick(node) {


        this.selectedNode = node;


        


        // 高亮相关边和节点


        this.highlightConnections(node.id);


        


        // 触发回调


        if (this.onNodeSelect) {


            this.onNodeSelect(node);


        }


    }





    highlightConnections(nodeId) {


        // 重置所有元素


        this.nodesGroup.querySelectorAll('circle').forEach(c => {


            c.setAttribute('opacity', '0.3');


        });


        this.edgesGroup.querySelectorAll('line').forEach(l => {


            l.setAttribute('opacity', '0.1');


        });





        // 找到相关节点


        const connectedNodes = new Set([nodeId]);


        this.edges.forEach((edge, index) => {


            if (edge.source.id === nodeId || edge.target.id === nodeId) {


                connectedNodes.add(edge.source.id || edge.source);


                connectedNodes.add(edge.target.id || edge.target);


                


                // 高亮边


                const line = this.edgesGroup.children[index];


                if (line) {


                    line.setAttribute('opacity', '1');


                    line.setAttribute('stroke-width', '3');


                }


            }


        });





        // 高亮节点


        this.nodes.forEach((node, index) => {


            if (connectedNodes.has(node.id)) {


                const circle = this.nodesGroup.children[index]?.querySelector('circle');


                if (circle) {


                    circle.setAttribute('opacity', '1');


                }


            }


        });


    }





    resetHighlight() {


        this.nodesGroup.querySelectorAll('circle').forEach(c => {


            c.setAttribute('opacity', '1');


        });


        this.edgesGroup.querySelectorAll('line').forEach(l => {


            l.setAttribute('opacity', '0.6');


            l.setAttribute('stroke-width', Math.max(1, l.getAttribute('stroke-width')));


        });


    }





    async searchGraph(query, depth = 2) {


        try {


            this.showLoading();


            


            console.log(`搜索知识图谱: query=${query}, depth=${depth}`);


            


            const response = await fetch(`${this.apiBaseUrl}/knowledge/graph/search`, {


                method: 'POST',


                headers: {


                    'Content-Type': 'application/json',


                },


                body: JSON.stringify({ query, depth })


            });





            if (!response.ok) {


                throw new Error(`HTTP error! status: ${response.status}`);


            }





            const data = await response.json();


            console.log('搜索结果:', data);


            


            if (data.status === 'success') {


                this.nodes = data.nodes || [];


                this.edges = data.edges || [];


                


                if (this.nodes.length === 0) {


                    this.showError(`未找到与 "${query}" 相关的内容`);


                } else {


                    this.hideError();


                    this.render();


                }


            } else {


                this.showError(data.detail || '搜索失败');


            }


            


            this.hideLoading();


        } catch (error) {


            console.error('搜索知识图谱失败:', error);


            this.hideLoading();


            this.showError('搜索失败: ' + error.message);


        }


    }





    showLoading() {


        let loading = document.getElementById('graph-loading');


        if (!loading) {


            loading = document.createElement('div');


            loading.id = 'graph-loading';


            loading.className = 'graph-loading';


            loading.innerHTML = '<div class="loading-spinner"></div><span>加载中...</span>';


            this.container.appendChild(loading);


        }


        loading.style.display = 'flex';


    }





    hideLoading() {


        const loading = document.getElementById('graph-loading');


        if (loading) {


            loading.style.display = 'none';


        }


    }





    showError(message) {


        this.hideLoading(); // 确保隐藏加载中


        


        let error = document.getElementById('graph-error');


        if (!error) {


            error = document.createElement('div');


            error.id = 'graph-error';


            error.className = 'graph-error';


            error.style.cssText = 'position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);background:white;padding:20px;border-radius:8px;box-shadow:0 4px 12px rgba(0,0,0,0.15);text-align:center;color:#e74c3c;z-index:100;';


            this.container.appendChild(error);


        }


        error.innerHTML = `<div style="font-size:24px;margin-bottom:8px;">⚠️</div><div>${message}</div>`;


        error.style.display = 'block';


    }


    


    hideError() {


        const error = document.getElementById('graph-error');


        if (error) {


            error.style.display = 'none';


        }


    }


}





// 全局知识图谱可视化器实例


let knowledgeGraphVisualizer = null;





// 初始化函数


function initKnowledgeGraph(containerId) {


    knowledgeGraphVisualizer = new KnowledgeGraphVisualizer(containerId);


    knowledgeGraphVisualizer.loadGraph(50);


    return knowledgeGraphVisualizer;


}





// 导出模块


if (typeof module !== 'undefined' && module.exports) {


    module.exports = { KnowledgeGraphVisualizer, initKnowledgeGraph };


}


