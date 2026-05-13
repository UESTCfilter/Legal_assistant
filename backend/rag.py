"""
RAG (检索增强生成) 模块 - 优化版
使用混合检索：语义检索 + 关键词检索 (BM25)
"""

import os
import hashlib
import re
import math
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from collections import Counter
import json
import pickle

from config import settings, get_rag_data_path
from logger import get_logger
from embedding_service import embedding_manager

logger = get_logger("rag")


# ============ 数据模型 ============

@dataclass
class RetrievedChunk:
    """检索到的文档块"""
    content: str
    source: str
    score: float
    page: Optional[int] = None
    chunk_index: int = 0

@dataclass
class RAGResponse:
    """RAG 响应结果"""
    answer: str
    sources: List[Dict]


# ============ 法律文本专用分块器 ============

class LegalTextSplitter:
    """专为法律文本优化的分块器
    
    特点：
    1. 优先按法条边界分块
    2. 保持条文完整性
    3. 添加上下文信息
    """
    
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        self.chunk_size = chunk_size or settings.RAG_CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.RAG_CHUNK_OVERLAP
        logger.debug(f"文本分块器初始化: size={self.chunk_size}, overlap={self.chunk_overlap}")
        
    def split_text(self, text: str, source: str = "") -> List[str]:
        """将法律文本分割成块"""
        # 首先尝试按法条分割
        articles = self._extract_articles(text)
        
        if articles:
            return self._merge_articles(articles)
        
        # 如果不是标准法条格式，按语义分割
        return self._semantic_split(text)
    
    def _extract_articles(self, text: str) -> List[Dict]:
        """提取法条结构"""
        articles = []
        
        # 匹配第X条/第X章等法律条文格式
        patterns = [
            r'(第[一二三四五六七八九十百千零]+条[^\n]*\n[^第]*?(?=第[一二三四五六七八九十百千零]+条|$))',  # 第X条
            r'(第\s*\d+\s*条[^\n]*\n[^第]*?(?=第\s*\d+\s*条|$))',  # 数字条款
            r'(第[一二三四五六七八九十]+章[^\n]*\n[^第]*?(?=第[一二三四五六七八九十]+章|$))',  # 第X章
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.DOTALL)
            for match in matches:
                content = match.group(1).strip()
                if len(content) > 20:  # 过滤太短的
                    articles.append({
                        'content': content,
                        'start': match.start(),
                        'end': match.end()
                    })
        
        # 去重并排序
        articles = sorted(articles, key=lambda x: x['start'])
        
        # 合并重叠部分
        merged = []
        for article in articles:
            if merged and article['start'] < merged[-1]['end']:
                # 有重叠，保留更长的
                if len(article['content']) > len(merged[-1]['content']):
                    merged[-1] = article
            else:
                merged.append(article)
        
        return merged
    
    def _merge_articles(self, articles: List[Dict]) -> List[str]:
        """合并法条，确保每块不超过最大长度"""
        chunks = []
        current_chunk = []
        current_size = 0
        
        for article in articles:
            article_text = article['content']
            article_size = len(article_text)
            
            # 如果单个法条就超过 chunk_size，单独成块
            if article_size > self.chunk_size:
                if current_chunk:
                    chunks.append('\n\n'.join(current_chunk))
                    current_chunk = []
                    current_size = 0
                chunks.append(article_text)
                continue
            
            # 尝试添加到当前块
            if current_size + article_size > self.chunk_size and current_chunk:
                # 保存当前块
                chunks.append('\n\n'.join(current_chunk))
                
                # 保留重叠
                overlap_chunk = []
                overlap_size = 0
                for item in reversed(current_chunk):
                    if overlap_size + len(item) > self.chunk_overlap:
                        break
                    overlap_chunk.insert(0, item)
                    overlap_size += len(item)
                
                current_chunk = overlap_chunk
                current_size = overlap_size
            
            current_chunk.append(article_text)
            current_size += article_size
        
        # 添加最后一个块
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))
        
        return chunks if chunks else [articles[0]['content']] if articles else []
    
    def _semantic_split(self, text: str) -> List[str]:
        """按语义分割（用于非法律条文格式）"""
        # 按段落分割
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        chunks = []
        current_chunk = []
        current_size = 0
        
        for para in paragraphs:
            para_size = len(para)
            
            if current_size + para_size > self.chunk_size and current_chunk:
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = []
                current_size = 0
            
            current_chunk.append(para)
            current_size += para_size
        
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))
        
        return chunks if chunks else [text]


# ============ 混合 Embedding ============

class HybridEmbedding:
    """混合 Embedding 策略
    
    结合：
    1. TF-IDF 关键词权重
    2. 词频哈希向量
    3. 法律关键词增强
    """
    
    def __init__(self, dim: int = None):
        self.dim = dim or settings.RAG_EMBEDDING_DIM
        self.stopwords = self._load_stopwords()
        self.legal_keywords = self._load_legal_keywords()
        self.idf_cache = {}
        
    def _load_stopwords(self) -> set:
        """加载停用词"""
        return set([
            '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', 
            '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这', 
            '那', '这些', '那些', '之', '与', '及', '等', '或', '但', '而', '因为', '所以', '如果', 
            '即使', '虽然', '可以', '应当', '根据', '依照', '按照', '以及', '但是', '或者'
        ])
    
    def _load_legal_keywords(self) -> Dict[str, float]:
        """加载法律关键词及其权重"""
        return {
            # 劳动法相关
            '劳动合同': 2.0, '工资': 2.0, '加班费': 2.0, '经济补偿': 2.0, '试用期': 2.0,
            '解除': 1.5, '终止': 1.5, '赔偿金': 1.8, '社保': 1.8, '工伤': 2.0,
            # 婚姻家庭
            '离婚': 2.0, '抚养': 2.0, '财产分割': 2.0, '夫妻共同财产': 2.0, '继承': 2.0,
            '遗嘱': 1.8, '子女': 1.5, '赡养': 1.8, '婚姻': 1.5,
            # 合同
            '违约': 2.0, '合同': 1.5, '赔偿': 1.5, '履行': 1.5, '担保': 1.8, '借款': 1.8,
            # 交通
            '交通事故': 2.0, '责任': 1.5, '保险': 1.8, '驾驶': 1.5, '违章': 1.8,
            # 刑法
            '故意伤害': 2.0, '盗窃': 2.0, '诈骗': 2.0, '抢劫': 2.0, '犯罪': 1.8,
            '量刑': 1.8, '自首': 1.8, '共同犯罪': 1.8,
            # 消费者权益
            '退货': 2.0, '退款': 2.0, '质量': 1.8, '欺诈': 2.0, '赔偿': 1.8,
            # 侵权
            '侵权': 2.0, '损害赔偿': 2.0, '医疗费': 2.0, '误工费': 2.0, '残疾赔偿金': 2.0,
            # 其他
            '起诉': 1.5, '诉讼': 1.5, '证据': 1.8, '时效': 1.8, '仲裁': 1.8, '调解': 1.5
        }
    
    def _tokenize(self, text: str) -> List[str]:
        """中文分词"""
        words = []
        text = text.lower()
        
        # 先尝试匹配法律关键词（多字词）
        remaining = text
        for keyword in sorted(self.legal_keywords.keys(), key=len, reverse=True):
            if keyword in remaining:
                remaining = remaining.replace(keyword, ' ')
                words.append(keyword)
        
        # 对剩余部分进行单字/词分词
        i = 0
        while i < len(remaining):
            ch = remaining[i]
            if ch in ' \t\n\r，。！？、；：""''（）【】《》':
                i += 1
                continue
            
            # 数字
            if ch.isdigit():
                j = i
                while j < len(remaining) and remaining[j].isdigit():
                    j += 1
                words.append(remaining[i:j])
                i = j
                continue
            
            # 字母
            if ch.isalpha():
                j = i
                while j < len(remaining) and remaining[j].isalpha():
                    j += 1
                words.append(remaining[i:j])
                i = j
                continue
            
            # 汉字
            if '\u4e00' <= ch <= '\u9fff':
                words.append(ch)
            
            i += 1
        
        return [w for w in words if w not in self.stopwords and len(w) > 0]
    
    def _compute_tf_idf(self, words: List[str]) -> Dict[str, float]:
        """计算 TF-IDF 权重"""
        if not words:
            return {}
        
        # 词频
        word_counts = Counter(words)
        total_words = len(words)
        tf = {word: count / total_words for word, count in word_counts.items()}
        
        # 结合法律关键词权重
        weights = {}
        for word in word_counts:
            base_weight = tf[word]
            legal_boost = self.legal_keywords.get(word, 1.0)
            weights[word] = base_weight * legal_boost
        
        return weights
    
    def embed(self, text: str) -> List[float]:
        """获取文本的向量表示"""
        words = self._tokenize(text)
        
        if not words:
            return [0.0] * self.dim
        
        # 计算 TF-IDF 权重
        weights = self._compute_tf_idf(words)
        
        # 构建向量
        vec = [0.0] * self.dim
        
        for word, weight in weights.items():
            # 使用多个哈希位置
            hash_val = int(hashlib.md5(word.encode('utf-8')).hexdigest(), 16)
            
            # 使用 trigram 增强
            positions = [
                hash_val % self.dim,
                (hash_val // self.dim) % self.dim,
                (hash_val // (self.dim ** 2)) % self.dim
            ]
            
            for pos in positions:
                vec[pos] += weight
        
        # 归一化
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        
        return vec


# ============ BM25 关键词检索 ============

class BM25Retriever:
    """BM25 关键词检索"""
    
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.documents = []
        self.tokenized_docs = []
        self.doc_freqs = Counter()
        self.avg_doc_len = 0
        self.N = 0
        
    def add_document(self, doc_id: str, text: str):
        """添加文档"""
        tokens = self._tokenize(text)
        self.documents.append({
            'id': doc_id,
            'text': text,
            'length': len(tokens)
        })
        self.tokenized_docs.append(tokens)
        
        # 更新文档频率
        unique_tokens = set(tokens)
        self.doc_freqs.update(unique_tokens)
        
        # 更新平均长度
        self.N = len(self.documents)
        self.avg_doc_len = sum(d['length'] for d in self.documents) / self.N if self.N > 0 else 0
    
    def _tokenize(self, text: str) -> List[str]:
        """中文分词（优化版）
        
        使用jieba进行专业中文分词，效果更好
        """
        try:
            import jieba
            import jieba.posseg as pseg
            # 加载法律词典
            legal_terms = [
                '劳动合同', '经济补偿', '赔偿金', '社会保险', '加班费',
                '试用期', '解除合同', '违约责任', '损害赔偿', '精神损害',
                '知识产权', '不正当竞争', '商业秘密', '竞业限制',
                '夫妻共同财产', '婚前财产', '抚养费', '赡养费',
                '交通事故', '人身损害', '医疗费', '误工费', '残疾赔偿金',
                '行政复议', '行政诉讼', '行政处罚', '行政许可'
            ]
            for term in legal_terms:
                jieba.add_word(term, freq=1000)
            
            words = []
            for word, flag in pseg.cut(text):
                # 过滤停用词和标点
                if flag in ['x', 'w', 'u', 'c', 'p', 'm', 'q']:
                    continue
                if len(word.strip()) > 0:
                    words.append(word)
            return words
        except ImportError:
            # 回退到简单分词
            logger.warning("jieba未安装，使用简单分词。建议: pip install jieba")
            words = []
            for i in range(len(text) - 1):
                if '\u4e00' <= text[i] <= '\u9fff' and '\u4e00' <= text[i+1] <= '\u9fff':
                    words.append(text[i:i+2])
            words.extend([c for c in text if '\u4e00' <= c <= '\u9fff'])
            return words
    
    def search(self, query: str, top_k: int = 5) -> List[Tuple[str, float]]:
        """检索"""
        query_tokens = self._tokenize(query)
        scores = []
        
        for idx, doc_tokens in enumerate(self.tokenized_docs):
            score = self._score(query_tokens, doc_tokens)
            scores.append((self.documents[idx]['id'], score))
        
        # 排序并返回 top_k
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]
    
    def _score(self, query_tokens: List[str], doc_tokens: List[str]) -> float:
        """计算 BM25 分数"""
        if not doc_tokens:
            return 0.0
        
        doc_len = len(doc_tokens)
        doc_counter = Counter(doc_tokens)
        
        score = 0.0
        for token in query_tokens:
            if token not in doc_counter:
                continue
            
            # IDF
            df = self.doc_freqs.get(token, 0)
            idf = math.log((self.N - df + 0.5) / (df + 0.5) + 1)
            
            # TF 部分
            tf = doc_counter[token]
            tf_component = (tf * (self.k1 + 1)) / (tf + self.k1 * (1 - self.b + self.b * doc_len / self.avg_doc_len))
            
            score += idf * tf_component
        
        return score


# ============ RAG 管理器 ============

class RAGManager:
    """RAG 知识库管理器 - 混合检索版"""
    
    def __init__(self, collection_name: str = "legal_docs"):
        self.collection_name = collection_name
        self.text_splitter = LegalTextSplitter(
            chunk_size=settings.RAG_CHUNK_SIZE,
            chunk_overlap=settings.RAG_CHUNK_OVERLAP
        )
        self.embedding = embedding_manager
        self.dimension = embedding_manager.dimension
        logger.info(f"Using embedding provider: {embedding_manager.provider_name}, dim={self.dimension}")
        self.chunks: List[Dict] = []
        self.data_path = get_rag_data_path()
        self.bm25_retriever = BM25Retriever()
        self.load_from_disk()
        logger.info(f"RAG管理器初始化完成，当前共有 {len(self.chunks)} 个文档块")
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度（已归一化向量）"""
        # 两个向量都已归一化，点积即余弦相似度
        return sum(a * b for a, b in zip(vec1, vec2))
    
    def load_document(self, file_path: str) -> str:
        """加载文档内容"""
        ext = os.path.splitext(file_path)[1].lower()
        
        if ext in ['.txt', '.md']:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        elif ext == '.pdf':
            try:
                import PyPDF2
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    text = ''
                    for page in reader.pages:
                        text += page.extract_text() + '\n'
                    return text
            except ImportError:
                raise ValueError("读取 PDF 需要安装 PyPDF2: pip install PyPDF2")
        elif ext in ['.docx', '.doc']:
            try:
                import docx
                doc = docx.Document(file_path)
                return '\n'.join([para.text for para in doc.paragraphs])
            except ImportError:
                raise ValueError("读取 Word 需要安装 python-docx: pip install python-docx")
        else:
            raise ValueError(f"不支持的文档格式: {ext}")
    
    def add_document(self, file_path: str) -> Dict:
        """添加文档到知识库"""
        content = self.load_document(file_path)
        source = os.path.basename(file_path)
        return self.add_text(content, source)
    
    def add_text(self, text: str, source: str = "manual") -> Dict:
        """直接添加文本到知识库"""
        # 分块
        chunks = self.text_splitter.split_text(text, source)
        added_chunks = []
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{source}_{i}_{hashlib.md5(chunk.encode()).hexdigest()[:8]}"
            embedding = self.embedding.embed(chunk)
            
            chunk_data = {
                "id": chunk_id,
                "content": chunk,
                "source": source,
                "embedding": embedding,
                "chunk_index": i,
                "total_chunks": len(chunks)
            }
            
            self.chunks.append(chunk_data)
            added_chunks.append(chunk_data)
            
            # 添加到 BM25
            self.bm25_retriever.add_document(chunk_id, chunk)
        
        self.save_to_disk()
        logger.info(f"添加文档 '{source}': {len(chunks)} 个块")
        
        return {
            "source": source,
            "chunks_added": len(chunks),
            "status": "success"
        }
    
    def search(self, query: str, top_k: int = None) -> List[RetrievedChunk]:
        """混合检索：语义检索 + 关键词检索（优化版）
        
        优化点：
        1. 使用堆(Heap)快速获取top-k，避免全排序 O(n log k) vs O(n log n)
        2. 语义检索分数使用 sigmoid 归一化，更稳定
        3. BM25 分数使用 min-max 归一化
        4. 融合时加入互增强：同时出现在两种检索中的chunk获得额外权重
        """
        top_k = top_k or settings.RAG_TOP_K
        
        if not self.chunks:
            return []
        
        # 1. 语义检索 - 使用堆快速获取 top_k*2
        query_embedding = self.embedding.embed(query)
        semantic_scores = []
        for chunk in self.chunks:
            score = self._cosine_similarity(query_embedding, chunk["embedding"])
            semantic_scores.append((score, chunk))
        
        # 使用 nlargest 避免全排序，O(n log k) 复杂度
        import heapq
        top_semantic = heapq.nlargest(top_k * 2, semantic_scores, key=lambda x: x[0])
        
        # 2. 关键词检索 (BM25)
        bm25_results = self.bm25_retriever.search(query, top_k=top_k * 2)
        bm25_dict = {doc_id: score for doc_id, score in bm25_results}
        
        # 3. 融合两种检索结果
        chunk_scores = {}
        
        # 语义检索分数 (sigmoid 归一化到 0-1，更稳定)
        if top_semantic:
            for score, chunk in top_semantic:
                # sigmoid 归一化：将 [-1, 1] 映射到 [0, 1]
                normalized_score = 1.0 / (1.0 + math.exp(-5.0 * (score - 0.5)))
                chunk_scores[chunk['id']] = {
                    'chunk': chunk,
                    'sem_score': normalized_score,
                    'bm25_score': 0,
                    'in_both': False
                }
        
        # BM25 分数 (min-max 归一化)
        if bm25_results:
            max_bm25 = bm25_results[0][1]
            min_bm25 = bm25_results[-1][1] if len(bm25_results) > 1 else 0
            bm25_range = max_bm25 - min_bm25 if max_bm25 > min_bm25 else 1.0
            
            for doc_id, score in bm25_results:
                normalized_bm25 = (score - min_bm25) / bm25_range
                if doc_id in chunk_scores:
                    chunk_scores[doc_id]['bm25_score'] = normalized_bm25
                    chunk_scores[doc_id]['in_both'] = True  # 标记：同时出现在两种检索中
                else:
                    for chunk in self.chunks:
                        if chunk['id'] == doc_id:
                            chunk_scores[doc_id] = {
                                'chunk': chunk,
                                'sem_score': 0,
                                'bm25_score': normalized_bm25,
                                'in_both': False
                            }
                            break
        
        # 4. 计算融合分数（带互增强）
        results = []
        for item in chunk_scores.values():
            # 加权融合
            combined_score = (
                item['sem_score'] * settings.RAG_SEMANTIC_WEIGHT + 
                item['bm25_score'] * settings.RAG_BM25_WEIGHT
            )
            
            # 互增强：同时出现在语义和关键词检索中的chunk，额外加分
            if item['in_both']:
                combined_score += 0.1  # 互增强权重
            
            results.append((item['chunk'], combined_score))
        
        # 排序并返回
        results.sort(key=lambda x: x[1], reverse=True)
        
        return [
            RetrievedChunk(
                content=chunk["content"],
                source=chunk["source"],
                score=round(score, 4),
                page=None,
                chunk_index=chunk["chunk_index"]
            )
            for chunk, score in results[:top_k]
        ]
    
    def delete_document(self, source_name: str) -> Dict:
        """删除指定来源的所有文档块"""
        original_count = len(self.chunks)
        self.chunks = [c for c in self.chunks if c["source"] != source_name]
        deleted = original_count - len(self.chunks)
        self.save_to_disk()
        
        # 重建 BM25 索引
        self.bm25_retriever = BM25Retriever()
        for chunk in self.chunks:
            self.bm25_retriever.add_document(chunk['id'], chunk['content'])
        
        logger.info(f"删除文档 '{source_name}': {deleted} 个块")
        return {"deleted": deleted, "source": source_name}
    
    def clear_all(self) -> Dict:
        """清空知识库所有内容（统一入口）"""
        original_count = len(self.chunks)
        self.chunks = []
        self.bm25_retriever = BM25Retriever()
        self.save_to_disk()
        logger.info(f"清空知识库: {original_count} 个块已删除")
        return {"deleted": original_count, "status": "cleared"}
    
    def save_to_disk(self):
        """保存到磁盘（使用JSON替代pickle，更安全）"""
        try:
            data_file = os.path.join(self.data_path, "chunks.json")
            # 将embedding转为可JSON序列化的格式
            serializable_chunks = []
            for chunk in self.chunks:
                chunk_copy = chunk.copy()
                # embedding是float列表，JSON可直接序列化
                serializable_chunks.append(chunk_copy)
            
            with open(data_file, "w", encoding="utf-8") as f:
                json.dump(serializable_chunks, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存知识库失败: {e}")
    
    def load_from_disk(self):
        """从磁盘加载（使用JSON替代pickle，更安全）"""
        # 优先尝试JSON格式
        json_file = os.path.join(self.data_path, "chunks.json")
        pkl_file = os.path.join(self.data_path, "chunks.pkl")
        
        if os.path.exists(json_file):
            try:
                with open(json_file, "r", encoding="utf-8") as f:
                    self.chunks = json.load(f)
                
                # 重建 BM25 索引
                for chunk in self.chunks:
                    self.bm25_retriever.add_document(chunk['id'], chunk['content'])
                
                logger.info(f"从磁盘加载 {len(self.chunks)} 个文档块 (JSON格式)")
            except Exception as e:
                logger.error(f"加载知识库失败: {e}")
                self.chunks = []
        elif os.path.exists(pkl_file):
            # 兼容旧版pickle格式
            try:
                import pickle
                with open(pkl_file, "rb") as f:
                    self.chunks = pickle.load(f)
                
                # 重建 BM25 索引
                for chunk in self.chunks:
                    self.bm25_retriever.add_document(chunk['id'], chunk['content'])
                
                logger.info(f"从磁盘加载 {len(self.chunks)} 个文档块 (Pickle兼容模式)")
                logger.warning("⚠️ 建议将知识库迁移到JSON格式以提升安全性")
            except Exception as e:
                logger.error(f"加载知识库失败: {e}")
                self.chunks = []


# ============ 法律 RAG 回答生成 ============

LEGAL_RAG_PROMPT = """你是一位专业的中国法律顾问。请基于以下参考材料回答用户的问题。

【参考材料】
{context}

【用户问题】
{question}

请遵循以下原则：
1. **优先基于参考材料作答**：回答必须基于提供的参考材料，如果材料不足，明确说明
2. **准确引用法律条文**：在回答中标注具体的法律名称和条款，如 [来源: 劳动合同法第47条]
3. **结构清晰**：分点说明，使用通俗易懂的语言
4. **专业严谨**：对于不确定的内容，明确告知"根据现有材料无法确定"
5. **重大案件建议**：涉及重大法律问题，建议咨询专业律师
6. **不编造信息**：绝不可编造参考材料中不存在的内容

请给出完整、专业的法律回答："""

LEGAL_RAG_PROMPT_WITH_HISTORY = """你是一位专业的中国法律顾问。请基于以下参考材料和对话历史回答用户的当前问题。

【参考材料】
{context}

【对话历史】
{history}

【用户当前问题】
{question}

请遵循以下原则：
1. **理解上下文**：结合对话历史理解用户的当前问题
2. **优先基于参考材料作答**：回答必须基于提供的参考材料，如果材料不足，明确说明
3. **准确引用法律条文**：在回答中标注具体的法律名称和条款，如 [来源: 劳动合同法第47条]
4. **结构清晰**：分点说明，使用通俗易懂的语言
5. **专业严谨**：对于不确定的内容，明确告知"根据现有材料无法确定"
6. **重大案件建议**：涉及重大法律问题，建议咨询专业律师
7. **不编造信息**：绝不可编造参考材料中不存在的内容

请给出完整、专业的法律回答："""


def get_relevance_level(score: float) -> str:
    """根据分数获取相关度等级"""
    if score >= settings.RAG_RELEVANCE_THRESHOLD_HIGH:
        return "高"
    elif score >= settings.RAG_RELEVANCE_THRESHOLD_MEDIUM:
        return "中"
    else:
        return "低"


def generate_rag_answer(question: str, chunks: List[RetrievedChunk], client) -> RAGResponse:
    """基于检索结果生成带引用的回答"""
    
    # 构建上下文，增加相关性标记
    context_parts = []
    sources = []
    
    for i, chunk in enumerate(chunks):
        relevance = get_relevance_level(chunk.score)
        context_parts.append(f"[参考 {i+1}] {chunk.content}\n来源: {chunk.source} (相关度: {relevance})")
        sources.append({
            "content": chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content,
            "source": chunk.source,
            "relevance_score": chunk.score
        })
    
    context = "\n\n".join(context_parts)
    
    # 调用大模型
    prompt = LEGAL_RAG_PROMPT.format(context=context, question=question)
    
    try:
        response = client.chat.completions.create(
            model=settings.MOONSHOT_MODEL,
            messages=[
                {"role": "system", "content": "你是一位严谨的中国法律顾问，擅长基于参考资料回答法律问题。你必须准确引用法律条文，绝不编造信息。"},
                {"role": "user", "content": prompt}
            ],
            temperature=settings.MOONSHOT_TEMPERATURE,
            max_tokens=settings.MOONSHOT_MAX_TOKENS
        )
        answer = response.choices[0].message.content
    except Exception as e:
        logger.error(f"生成RAG回答失败: {e}")
        answer = f"生成回答时出错: {str(e)}"
    
    return RAGResponse(answer=answer, sources=sources)


def generate_rag_answer_with_history(question: str, chunks: List[RetrievedChunk], client, conversation) -> RAGResponse:
    """基于检索结果生成带引用的回答（支持对话历史）"""
    from typing import TYPE_CHECKING
    if TYPE_CHECKING:
        from main import Conversation

    # 构建上下文
    context_parts = []
    sources = []
    
    for i, chunk in enumerate(chunks):
        relevance = get_relevance_level(chunk.score)
        context_parts.append(f"[参考 {i+1}] {chunk.content}\n来源: {chunk.source} (相关度: {relevance})")
        sources.append({
            "content": chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content,
            "source": chunk.source,
            "relevance_score": chunk.score
        })
    
    context = "\n\n".join(context_parts)
    
    # 构建对话历史
    history_parts = []
    for msg in conversation.messages:
        if msg["role"] == "user":
            history_parts.append(f"用户: {msg['content']}")
        elif msg["role"] == "assistant":
            history_parts.append(f"AI助手: {msg['content'][:100]}..." if len(msg['content']) > 100 else f"AI助手: {msg['content']}")
    
    history = "\n".join(history_parts[-settings.CONVERSATION_MAX_HISTORY_MESSAGES:])
    
    # 调用大模型
    prompt = LEGAL_RAG_PROMPT_WITH_HISTORY.format(
        context=context, 
        history=history,
        question=question
    )
    
    try:
        response = client.chat.completions.create(
            model=settings.MOONSHOT_MODEL,
            messages=[
                {"role": "system", "content": "你是一位严谨的中国法律顾问，擅长基于参考资料回答法律问题。你必须准确引用法律条文，绝不编造信息。"},
                {"role": "user", "content": prompt}
            ],
            temperature=settings.MOONSHOT_TEMPERATURE,
            max_tokens=settings.MOONSHOT_MAX_TOKENS
        )
        answer = response.choices[0].message.content
    except Exception as e:
        logger.error(f"生成RAG回答失败: {e}")
        answer = f"生成回答时出错: {str(e)}"
    
    return RAGResponse(answer=answer, sources=sources)


# 全局 RAG 管理器实例
rag_manager = RAGManager()
