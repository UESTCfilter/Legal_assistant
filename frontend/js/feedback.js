/**
 * 用户反馈模块
 * 点赞/点踩功能
 */

class FeedbackManager {
    constructor(apiBaseUrl = '') {
        this.apiBaseUrl = apiBaseUrl;
        this.feedbackCache = new Map(); // 缓存反馈状?
    }

    /**
     * 提交反馈
     * @param {string} conversationId - 对话ID
     * @param {number} messageIndex - 消息索引
     * @param {string} feedbackType - 'like' ?'dislike'
     * @param {string} comment - 可选的评论
     */
    async submitFeedback(conversationId, messageIndex, feedbackType, comment = null) {
        try {
            const response = await fetch(`${this.apiBaseUrl}/feedback/submit`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    conversation_id: conversationId,
                    message_index: messageIndex,
                    feedback_type: feedbackType,
                    comment: comment
                })
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            
            // 更新缓存
            const key = `${conversationId}_${messageIndex}`;
            this.feedbackCache.set(key, {
                type: feedbackType,
                comment: comment
            });

            return data;
        } catch (error) {
            console.error('提交反馈失败:', error);
            throw error;
        }
    }

    /**
     * 获取消息的反馈状?
     * @param {string} conversationId - 对话ID
     * @param {number} messageIndex - 消息索引
     */
    async getFeedback(conversationId, messageIndex) {
        const key = `${conversationId}_${messageIndex}`;
        
        // 检查缓?
        if (this.feedbackCache.has(key)) {
            return this.feedbackCache.get(key);
        }

        try {
            const response = await fetch(
                `${this.apiBaseUrl}/feedback/${conversationId}/${messageIndex}`
            );

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            
            if (data.has_feedback) {
                this.feedbackCache.set(key, {
                    type: data.feedback.feedback_type,
                    comment: data.feedback.comment
                });
            }

            return data;
        } catch (error) {
            console.error('获取反馈失败:', error);
            return { has_feedback: false };
        }
    }

    /**
     * 创建反馈按钮HTML
     * @param {string} conversationId - 对话ID
     * @param {number} messageIndex - 消息索引
     */
    createFeedbackButtons(conversationId, messageIndex) {
        const container = document.createElement('div');
        container.className = 'feedback-container';
        container.dataset.conversationId = conversationId;
        container.dataset.messageIndex = messageIndex;

        container.innerHTML = `
            <div class="feedback-buttons">
                <button class="feedback-btn like" data-type="like" title="有帮?>
                    <svg viewBox="0 0 24 24" width="16" height="16">
                        <path d="M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5" stroke="currentColor" stroke-width="2" fill="none"/>
                    </svg>
                    <span>有帮?/span>
                </button>
                <button class="feedback-btn dislike" data-type="dislike" title="无帮?>
                    <svg viewBox="0 0 24 24" width="16" height="16">
                        <path d="M10 14H5.236a2 2 0 01-1.789-2.894l3.5-7A2 2 0 018.736 3h4.018c.163 0 .326.02.485.06L17 4m-7 10v5a2 2 0 002 2h.095c.5 0 .905-.405.905-.905 0-.714.211-1.412.608-2.006L17 13V4m-7 10h2m5-10h2a2 2 0 012 2v6a2 2 0 01-2 2h-2.5" stroke="currentColor" stroke-width="2" fill="none"/>
                    </svg>
                    <span>无帮?/span>
                </button>
            </div>
            <div class="feedback-comment" style="display: none;">
                <textarea placeholder="请告诉我们原因（可选）..." rows="2"></textarea>
                <button class="feedback-submit">提交</button>
            </div>
            <div class="feedback-thanks" style="display: none;">
                ?感谢您的反馈?
            </div>
        `;

        // 绑定事件
        const likeBtn = container.querySelector('.feedback-btn.like');
        const dislikeBtn = container.querySelector('.feedback-btn.dislike');
        const commentBox = container.querySelector('.feedback-comment');
        const thanksBox = container.querySelector('.feedback-thanks');
        const commentInput = container.querySelector('textarea');
        const submitBtn = container.querySelector('.feedback-submit');

        const handleFeedback = async (type) => {
            // 显示评论输入?
            commentBox.style.display = 'block';
            likeBtn.disabled = true;
            dislikeBtn.disabled = true;

            // 高亮选中的按?
            if (type === 'like') {
                likeBtn.classList.add('active');
            } else {
                dislikeBtn.classList.add('active');
            }

            // 保存选择的类?
            container.dataset.selectedType = type;
        };

        likeBtn.addEventListener('click', () => handleFeedback('like'));
        dislikeBtn.addEventListener('click', () => handleFeedback('dislike'));

        submitBtn.addEventListener('click', async () => {
            const type = container.dataset.selectedType;
            const comment = commentInput.value.trim() || null;

            try {
                await this.submitFeedback(conversationId, messageIndex, type, comment);
                
                // 显示感谢信息
                commentBox.style.display = 'none';
                thanksBox.style.display = 'block';

                // 3秒后隐藏感谢信息
                setTimeout(() => {
                    thanksBox.style.display = 'none';
                }, 3000);
            } catch (error) {
                alert('提交反馈失败，请稍后重试');
                likeBtn.disabled = false;
                dislikeBtn.disabled = false;
            }
        });

        return container;
    }

    /**
     * 获取整体反馈统计
     */
    async getOverallStats() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/feedback/stats/overall`);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error('获取反馈统计失败:', error);
            return { like: 0, dislike: 0, total: 0, satisfaction_rate: 0 };
        }
    }
}

// 全局反馈管理器实?
const feedbackManager = new FeedbackManager('');

// 导出模块
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { FeedbackManager };
}
