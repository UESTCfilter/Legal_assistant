"""
联网搜索模块
提供实时法律信息搜索功能
"""

import os
import re
import json
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import httpx


@dataclass
class SearchResult:
    """搜索结果"""
    title: str
    url: str
    snippet: str
    source: str  # 来源网站
    publish_date: Optional[str] = None
    relevance_score: float = 0.0


class WebSearchService:
    """网络搜索服务"""
    
    # 搜索源配置
    SEARCH_SOURCES = {
        "法律法规": {
            "description": "搜索最新法律法规、司法解释",
            "keywords": ["site:gov.cn 法规", "site:court.gov.cn 司法解释", "法律法规"],
            "enabled": True
        },
        "法律新闻": {
            "description": "搜索法律相关新闻动态",
            "keywords": ["法律新闻", "司法动态", "立法进展"],
            "enabled": True
        },
        "典型案例": {
            "description": "搜索最新典型案例",
            "keywords": ["典型案例", "指导性案例", "公报案例"],
            "enabled": True
        },
        "普法知识": {
            "description": "搜索法律知识科普",
            "keywords": ["法律解读", "普法", "法律常识"],
            "enabled": True
        }
    }
    
    def __init__(self):
        self.cache = {}  # 简单缓存
        self.cache_ttl = 3600  # 缓存1小时
        
        # 可以配置的搜索API
        self.search_api_key = os.getenv("SEARCH_API_KEY")
        self.search_engine = os.getenv("SEARCH_ENGINE", "bing")  # bing, google, serpapi
    
    def search(self, query: str, source_type: str = None, limit: int = 5) -> List[SearchResult]:
        """
        执行网络搜索
        
        Args:
            query: 搜索关键词
            source_type: 搜索源类型（可选）
            limit: 返回结果数量
        
        Returns:
            搜索结果列表
        """
        # 检查缓存
        cache_key = f"{query}:{source_type}:{limit}"
        if cache_key in self.cache:
            cached_time, cached_results = self.cache[cache_key]
            if datetime.now() - cached_time < timedelta(seconds=self.cache_ttl):
                return cached_results
        
        # 构建搜索查询
        search_query = self._build_search_query(query, source_type)
        
        # 执行搜索（这里使用模拟数据或外部API）
        results = self._perform_search(search_query, limit)
        
        # 缓存结果
        self.cache[cache_key] = (datetime.now(), results)
        
        return results
    
    def _build_search_query(self, query: str, source_type: str = None) -> str:
        """构建搜索查询"""
        if source_type and source_type in self.SEARCH_SOURCES:
            # 添加来源限定
            source_config = self.SEARCH_SOURCES[source_type]
            # 使用第一个关键词作为搜索限定
            search_prefix = source_config["keywords"][0]
            return f"{search_prefix} {query}"
        return query
    
    def _perform_search(self, query: str, limit: int) -> List[SearchResult]:
        """
        执行实际搜索
        
        注意：这里可以使用不同的搜索方式：
        1. 调用外部搜索API（Bing API、Google Custom Search、SerpAPI等）
        2. 调用 Kimi 的 SearchWeb 工具（如果可用）
        3. 使用预置的搜索结果（演示模式）
        
        这里提供一个基于 httpx 的通用框架
        """
        results = []
        
        # 尝试调用外部搜索API
        if self.search_api_key:
            if self.search_engine == "bing":
                results = self._search_bing(query, limit)
            elif self.search_engine == "google":
                results = self._search_google(query, limit)
            elif self.search_engine == "serpapi":
                results = self._search_serpapi(query, limit)
        
        # 如果没有配置API或搜索失败，使用预置结果
        if not results:
            results = self._get_preset_results(query, limit)
        
        return results
    
    def _search_bing(self, query: str, limit: int) -> List[SearchResult]:
        """使用 Bing Search API"""
        try:
            endpoint = "https://api.bing.microsoft.com/v7.0/search"
            headers = {"Ocp-Apim-Subscription-Key": self.search_api_key}
            params = {"q": query, "count": limit, "mkt": "zh-CN"}
            
            with httpx.Client(timeout=10) as client:
                response = client.get(endpoint, headers=headers, params=params)
                if response.status_code == 200:
                    data = response.json()
                    results = []
                    for item in data.get("webPages", {}).get("value", []):
                        results.append(SearchResult(
                            title=item.get("name", ""),
                            url=item.get("url", ""),
                            snippet=item.get("snippet", ""),
                            source=self._extract_domain(item.get("url", "")),
                            publish_date=item.get("datePublished")
                        ))
                    return results
        except Exception as e:
            print(f"Bing搜索失败: {e}")
        return []
    
    def _search_google(self, query: str, limit: int) -> List[SearchResult]:
        """使用 Google Custom Search API"""
        try:
            # 需要配置 SEARCH_ENGINE_ID
            engine_id = os.getenv("GOOGLE_SEARCH_ENGINE_ID")
            endpoint = "https://www.googleapis.com/customsearch/v1"
            params = {
                "key": self.search_api_key,
                "cx": engine_id,
                "q": query,
                "num": limit,
                "lr": "lang_zh-CN"
            }
            
            with httpx.Client(timeout=10) as client:
                response = client.get(endpoint, params=params)
                if response.status_code == 200:
                    data = response.json()
                    results = []
                    for item in data.get("items", []):
                        results.append(SearchResult(
                            title=item.get("title", ""),
                            url=item.get("link", ""),
                            snippet=item.get("snippet", ""),
                            source=self._extract_domain(item.get("link", ""))
                        ))
                    return results
        except Exception as e:
            print(f"Google搜索失败: {e}")
        return []
    
    def _search_serpapi(self, query: str, limit: int) -> List[SearchResult]:
        """使用 SerpAPI (支持 Google、Bing 等)"""
        try:
            endpoint = "https://serpapi.com/search"
            params = {
                "q": query,
                "api_key": self.search_api_key,
                "engine": "google",
                "num": limit,
                "hl": "zh-cn"
            }
            
            with httpx.Client(timeout=10) as client:
                response = client.get(endpoint, params=params)
                if response.status_code == 200:
                    data = response.json()
                    results = []
                    for item in data.get("organic_results", []):
                        results.append(SearchResult(
                            title=item.get("title", ""),
                            url=item.get("link", ""),
                            snippet=item.get("snippet", ""),
                            source=self._extract_domain(item.get("link", ""))
                        ))
                    return results
        except Exception as e:
            print(f"SerpAPI搜索失败: {e}")
        return []
    
    def _get_preset_results(self, query: str, limit: int) -> List[SearchResult]:
        """
        获取预置的搜索结果（演示模式）
        
        在实际部署时，应该配置真实的搜索API
        """
        # 根据查询内容返回一些相关的预置结果
        preset_data = {
            "劳动法": [
                SearchResult(
                    title="《中华人民共和国劳动合同法》全文-国家法律法规数据库",
                    url="https://flk.npc.gov.cn/detail2.html?ZmY4MDgxODEyYjRmYzYxMzAxMmRiODA5NzBjMjA2MjU",
                    snippet="为了完善劳动合同制度，明确劳动合同双方当事人的权利和义务，保护劳动者的合法权益，构建和发展和谐稳定的劳动关系，制定本法。",
                    source="国家法律法规数据库",
                    relevance_score=0.95
                ),
                SearchResult(
                    title="最高人民法院关于审理劳动争议案件适用法律问题的解释（一）",
                    url="https://www.court.gov.cn/fabu-xiangqing-308961.html",
                    snippet="为正确审理劳动争议案件，根据《中华人民共和国民法典》《中华人民共和国劳动法》《中华人民共和国劳动合同法》等法律规定，结合审判实践，制定本解释。",
                    source="最高人民法院",
                    relevance_score=0.92
                )
            ],
            "离婚": [
                SearchResult(
                    title="《中华人民共和国民法典》婚姻家庭编-国家法律法规数据库",
                    url="https://flk.npc.gov.cn/detail2.html?ZmY4MDgxODEyYjRmYzYxMzAxMmRiODA5NzBjMjA2Mzc",
                    snippet="婚姻家庭受国家保护。实行婚姻自由、一夫一妻、男女平等的婚姻制度。保护妇女、未成年人、老年人、残疾人的合法权益。",
                    source="国家法律法规数据库",
                    relevance_score=0.95
                ),
                SearchResult(
                    title="最高人民法院关于适用《中华人民共和国民法典》婚姻家庭编的解释（一）",
                    url="https://www.court.gov.cn/fabu-xiangqing-305552.html",
                    snippet="正确审理婚姻家庭纠纷案件，根据《中华人民共和国民法典》《中华人民共和国民事诉讼法》等相关法律规定，结合审判实践，制定本解释。",
                    source="最高人民法院",
                    relevance_score=0.92
                )
            ],
            "欠钱": [
                SearchResult(
                    title="《中华人民共和国民法典》合同编-国家法律法规数据库",
                    url="https://flk.npc.gov.cn/detail2.html?ZmY4MDgxODEyYjRmYzYxMzAxMmRiODA5NzBjMjA2NDI",
                    snippet="借款合同是借款人向贷款人借款，到期返还借款并支付利息的合同。",
                    source="国家法律法规数据库",
                    relevance_score=0.95
                ),
                SearchResult(
                    title="最高人民法院关于审理民间借贷案件适用法律若干问题的规定",
                    url="https://www.court.gov.cn/fabu-xiangqing-306101.html",
                    snippet="为正确审理民间借贷纠纷案件，根据《中华人民共和国民法典》《中华人民共和国民事诉讼法》等法律规定，结合审判实践，制定本规定。",
                    source="最高人民法院",
                    relevance_score=0.93
                )
            ],
            "交通事故": [
                SearchResult(
                    title="《中华人民共和国道路交通安全法》-国家法律法规数据库",
                    url="https://flk.npc.gov.cn/detail2.html?ZmY4MDgxODE2ZjQzNWRhMjAxNmY2NmJhZjA3NTJkYTc",
                    snippet="为了维护道路交通秩序，预防和减少交通事故，保护人身安全，保护公民、法人和其他组织的财产安全及其他合法权益，提高通行效率，制定本法。",
                    source="国家法律法规数据库",
                    relevance_score=0.95
                ),
                SearchResult(
                    title="最高人民法院关于审理道路交通事故损害赔偿案件适用法律若干问题的解释",
                    url="https://www.court.gov.cn/fabu-xiangqing-301966.html",
                    snippet="为正确审理道路交通事故损害赔偿案件，根据《中华人民共和国民法典》《中华人民共和国道路交通安全法》等法律规定，结合审判实践，制定本解释。",
                    source="最高人民法院",
                    relevance_score=0.93
                )
            ]
        }
        
        # 查找匹配的预置结果
        results = []
        for keyword, items in preset_data.items():
            if keyword in query:
                results.extend(items)
        
        # 如果没有匹配，返回通用法律搜索结果
        if not results:
            results = [
                SearchResult(
                    title="国家法律法规数据库",
                    url="https://flk.npc.gov.cn/",
                    snippet="全国人大国家法律法规数据库，提供最新的法律法规查询服务。",
                    source="国家法律法规数据库",
                    relevance_score=0.8
                ),
                SearchResult(
                    title="最高人民法院官网",
                    url="https://www.court.gov.cn/",
                    snippet="最高人民法院官方网站，发布司法解释、典型案例、司法政策等。",
                    source="最高人民法院",
                    relevance_score=0.8
                ),
                SearchResult(
                    title="中国裁判文书网",
                    url="https://wenshu.court.gov.cn/",
                    snippet="全国法院裁判文书公开平台，可查询各类案件的裁判文书。",
                    source="中国裁判文书网",
                    relevance_score=0.75
                )
            ]
        
        return results[:limit]
    
    def _extract_domain(self, url: str) -> str:
        """从URL中提取域名"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc
            # 移除 www. 前缀
            if domain.startswith("www."):
                domain = domain[4:]
            return domain
        except:
            return url
    
    def search_for_legal_question(self, question: str, use_rag: bool = True) -> Dict[str, Any]:
        """
        针对法律问题进行搜索
        
        Args:
            question: 用户法律问题
            use_rag: 是否结合RAG知识库
        
        Returns:
            搜索结果和相关法律资源
        """
        results = {
            "search_results": [],
            "legal_sources": [],
            "suggestions": []
        }
        
        # 1. 执行网络搜索
        search_results = self.search(question, limit=5)
        results["search_results"] = [
            {
                "title": r.title,
                "url": r.url,
                "snippet": r.snippet,
                "source": r.source
            }
            for r in search_results
        ]
        
        # 2. 识别相关法律资源
        results["legal_sources"] = self._identify_legal_sources(question)
        
        # 3. 生成搜索建议
        results["suggestions"] = self._generate_search_suggestions(question)
        
        return results
    
    def _identify_legal_sources(self, question: str) -> List[Dict[str, str]]:
        """识别问题相关的法律资源"""
        sources = []
        
        # 关键词映射
        keyword_mapping = {
            "劳动": {"name": "《劳动合同法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "工资": {"name": "《劳动合同法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "加班": {"name": "《劳动法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "离婚": {"name": "《民法典》婚姻家庭编", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "结婚": {"name": "《民法典》婚姻家庭编", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "抚养": {"name": "《民法典》婚姻家庭编", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "合同": {"name": "《民法典》合同编", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "借款": {"name": "《民法典》合同编", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "债务": {"name": "《民法典》合同编", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "交通事故": {"name": "《道路交通安全法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "消费": {"name": "《消费者权益保护法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "买房": {"name": "《民法典》物权编", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "租房": {"name": "《民法典》合同编", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "刑事": {"name": "《刑法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "犯罪": {"name": "《刑法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "专利": {"name": "《专利法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "商标": {"name": "《商标法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
            "著作": {"name": "《著作权法》", "url": "https://flk.npc.gov.cn/", "type": "law"},
        }
        
        for keyword, source in keyword_mapping.items():
            if keyword in question:
                # 避免重复
                if not any(s["name"] == source["name"] for s in sources):
                    sources.append(source)
        
        # 默认添加通用资源
        if not sources:
            sources.append({"name": "《民法典》", "url": "https://flk.npc.gov.cn/", "type": "law"})
        
        return sources[:5]
    
    def _generate_search_suggestions(self, question: str) -> List[str]:
        """生成搜索建议"""
        suggestions = [
            f"{question} 最新规定",
            f"{question} 司法解释",
            f"{question} 典型案例"
        ]
        return suggestions
    
    def get_sources_info(self) -> Dict[str, Any]:
        """获取搜索源信息"""
        return {
            "sources": self.SEARCH_SOURCES,
            "note": "要启用实时搜索，请配置 SEARCH_API_KEY 环境变量（支持 Bing、Google、SerpAPI）"
        }


# 便捷函数
def search_web(query: str, source_type: str = None, limit: int = 5) -> List[Dict]:
    """便捷函数：执行网络搜索"""
    service = WebSearchService()
    results = service.search(query, source_type, limit)
    return [
        {
            "title": r.title,
            "url": r.url,
            "snippet": r.snippet,
            "source": r.source
        }
        for r in results
    ]


def search_for_legal_question(question: str) -> Dict[str, Any]:
    """便捷函数：针对法律问题搜索"""
    service = WebSearchService()
    return service.search_for_legal_question(question)
