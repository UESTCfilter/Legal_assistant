"""
知识图谱模块
提供知识库可视化和图谱生成功能
"""

import re
import json
import math
from typing import List, Dict, Set, Tuple, Optional
from dataclasses import dataclass, field
from collections import defaultdict, Counter
import heapq

from rag import rag_manager
from logger import get_logger

logger = get_logger("knowledge_graph")


@dataclass
class GraphNode:
    """图谱节点"""
    id: str
    label: str
    category: str  # 'keyword', 'document', 'concept', 'law'
    size: float = 10.0
    color: str = "#1e3a5f"
    x: float = 0.0
    y: float = 0.0
    properties: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "label": self.label,
            "category": self.category,
            "size": self.size,
            "color": self.color,
            "x": self.x,
            "y": self.y,
            "properties": self.properties
        }


@dataclass
class GraphEdge:
    """图谱边"""
    source: str
    target: str
    weight: float = 1.0
    label: str = ""
    color: str = "#999"
    
    def to_dict(self) -> Dict:
        return {
            "source": self.source,
            "target": self.target,
            "weight": self.weight,
            "label": self.label,
            "color": self.color
        }


class KnowledgeGraphBuilder:
    """知识图谱构建器"""
    
    # 法律关键词词典（扩展版）
    LEGAL_KEYWORDS = {
        # 劳动法
        "劳动合同": {"category": "concept", "color": "#e74c3c"},
        "工资": {"category": "concept", "color": "#e74c3c"},
        "加班费": {"category": "concept", "color": "#e74c3c"},
        "经济补偿": {"category": "concept", "color": "#e74c3c"},
        "经济补偿金": {"category": "concept", "color": "#e74c3c"},
        "赔偿金": {"category": "concept", "color": "#e74c3c"},
        "试用期": {"category": "concept", "color": "#e74c3c"},
        "工伤": {"category": "concept", "color": "#e74c3c"},
        "工伤保险": {"category": "concept", "color": "#e74c3c"},
        "社保": {"category": "concept", "color": "#e74c3c"},
        "社会保险": {"category": "concept", "color": "#e74c3c"},
        "养老保险": {"category": "concept", "color": "#e74c3c"},
        "医疗保险": {"category": "concept", "color": "#e74c3c"},
        "辞退": {"category": "concept", "color": "#e74c3c"},
        "解雇": {"category": "concept", "color": "#e74c3c"},
        "解除劳动合同": {"category": "concept", "color": "#e74c3c"},
        "违法解除": {"category": "concept", "color": "#e74c3c"},
        "未签劳动合同": {"category": "concept", "color": "#e74c3c"},
        "双倍工资": {"category": "concept", "color": "#e74c3c"},
        "年休假": {"category": "concept", "color": "#e74c3c"},
        "带薪年假": {"category": "concept", "color": "#e74c3c"},
        "调岗": {"category": "concept", "color": "#e74c3c"},
        "降薪": {"category": "concept", "color": "#e74c3c"},
        "竞业限制": {"category": "concept", "color": "#e74c3c"},
        "培训服务期": {"category": "concept", "color": "#e74c3c"},
        "劳务派遣": {"category": "concept", "color": "#e74c3c"},
        "三期女职工": {"category": "concept", "color": "#e74c3c"},
        "职业病": {"category": "concept", "color": "#e74c3c"},
        "劳动仲裁": {"category": "concept", "color": "#e74c3c"},
        "劳动诉讼": {"category": "concept", "color": "#e74c3c"},
        "劳动争议调解仲裁法": {"category": "law", "color": "#c0392b"},
        
        # 婚姻家庭
        "离婚": {"category": "concept", "color": "#9b59b6"},
        "抚养权": {"category": "concept", "color": "#9b59b6"},
        "抚养费": {"category": "concept", "color": "#9b59b6"},
        "财产分割": {"category": "concept", "color": "#9b59b6"},
        "夫妻共同财产": {"category": "concept", "color": "#9b59b6"},
        "婚前财产": {"category": "concept", "color": "#9b59b6"},
        "个人财产": {"category": "concept", "color": "#9b59b6"},
        "继承": {"category": "concept", "color": "#9b59b6"},
        "法定继承": {"category": "concept", "color": "#9b59b6"},
        "遗嘱": {"category": "concept", "color": "#9b59b6"},
        "遗嘱继承": {"category": "concept", "color": "#9b59b6"},
        "赡养": {"category": "concept", "color": "#9b59b6"},
        "彩礼": {"category": "concept", "color": "#9b59b6"},
        "彩礼返还": {"category": "concept", "color": "#9b59b6"},
        "家暴": {"category": "concept", "color": "#9b59b6"},
        "家庭暴力": {"category": "concept", "color": "#9b59b6"},
        "人身保护令": {"category": "concept", "color": "#9b59b6"},
        "探望权": {"category": "concept", "color": "#9b59b6"},
        "离婚损害赔偿": {"category": "concept", "color": "#9b59b6"},
        "重婚": {"category": "concept", "color": "#9b59b6"},
        "同居": {"category": "concept", "color": "#9b59b6"},
        "婚姻法司法解释": {"category": "law", "color": "#c0392b"},
        "反家庭暴力法": {"category": "law", "color": "#c0392b"},
        
        # 合同
        "违约": {"category": "concept", "color": "#3498db"},
        "合同": {"category": "concept", "color": "#3498db"},
        "合同效力": {"category": "concept", "color": "#3498db"},
        "无效合同": {"category": "concept", "color": "#3498db"},
        "可撤销合同": {"category": "concept", "color": "#3498db"},
        "赔偿": {"category": "concept", "color": "#3498db"},
        "损害赔偿": {"category": "concept", "color": "#3498db"},
        "履行": {"category": "concept", "color": "#3498db"},
        "继续履行": {"category": "concept", "color": "#3498db"},
        "担保": {"category": "concept", "color": "#3498db"},
        "保证": {"category": "concept", "color": "#3498db"},
        "抵押": {"category": "concept", "color": "#3498db"},
        "质押": {"category": "concept", "color": "#3498db"},
        "借款": {"category": "concept", "color": "#3498db"},
        "民间借贷": {"category": "concept", "color": "#3498db"},
        "利率": {"category": "concept", "color": "#3498db"},
        "利息": {"category": "concept", "color": "#3498db"},
        "定金": {"category": "concept", "color": "#3498db"},
        "违约金": {"category": "concept", "color": "#3498db"},
        "格式条款": {"category": "concept", "color": "#3498db"},
        "情势变更": {"category": "concept", "color": "#3498db"},
        "不可抗力": {"category": "concept", "color": "#3498db"},
        "债权转让": {"category": "concept", "color": "#3498db"},
        "债务转移": {"category": "concept", "color": "#3498db"},
        "连带责任": {"category": "concept", "color": "#3498db"},
        "一般保证": {"category": "concept", "color": "#3498db"},
        "保证期间": {"category": "concept", "color": "#3498db"},
        
        # 房产
        "房产": {"category": "concept", "color": "#2ecc71"},
        "房屋租赁": {"category": "concept", "color": "#2ecc71"},
        "租金": {"category": "concept", "color": "#2ecc71"},
        "押金": {"category": "concept", "color": "#2ecc71"},
        "物业": {"category": "concept", "color": "#2ecc71"},
        "物业费": {"category": "concept", "color": "#2ecc71"},
        "产权证": {"category": "concept", "color": "#2ecc71"},
        "房产证": {"category": "concept", "color": "#2ecc71"},
        "购房": {"category": "concept", "color": "#2ecc71"},
        "二手房": {"category": "concept", "color": "#2ecc71"},
        "商品房": {"category": "concept", "color": "#2ecc71"},
        "开发商": {"category": "concept", "color": "#2ecc71"},
        "延期交房": {"category": "concept", "color": "#2ecc71"},
        "一房二卖": {"category": "concept", "color": "#2ecc71"},
        "装修": {"category": "concept", "color": "#2ecc71"},
        "拆迁补偿": {"category": "concept", "color": "#2ecc71"},
        "城市房地产管理法": {"category": "law", "color": "#c0392b"},
        "物业管理条例": {"category": "law", "color": "#c0392b"},
        
        # 交通
        "交通事故": {"category": "concept", "color": "#f39c12"},
        "责任认定": {"category": "concept", "color": "#f39c12"},
        "主次责任": {"category": "concept", "color": "#f39c12"},
        "全责": {"category": "concept", "color": "#f39c12"},
        "保险理赔": {"category": "concept", "color": "#f39c12"},
        "交强险": {"category": "concept", "color": "#f39c12"},
        "商业三者险": {"category": "concept", "color": "#f39c12"},
        "酒驾": {"category": "concept", "color": "#f39c12"},
        "醉驾": {"category": "concept", "color": "#f39c12"},
        "肇事逃逸": {"category": "concept", "color": "#f39c12"},
        "无证驾驶": {"category": "concept", "color": "#f39c12"},
        "违章": {"category": "concept", "color": "#f39c12"},
        "超速": {"category": "concept", "color": "#f39c12"},
        "闯红灯": {"category": "concept", "color": "#f39c12"},
        "伤残鉴定": {"category": "concept", "color": "#f39c12"},
        "残疾赔偿金": {"category": "concept", "color": "#f39c12"},
        "误工费": {"category": "concept", "color": "#f39c12"},
        "护理费": {"category": "concept", "color": "#f39c12"},
        "营养费": {"category": "concept", "color": "#f39c12"},
        "精神损害抚慰金": {"category": "concept", "color": "#f39c12"},
        "被扶养人生活费": {"category": "concept", "color": "#f39c12"},
        
        # 刑事
        "盗窃": {"category": "concept", "color": "#e67e22"},
        "多次盗窃": {"category": "concept", "color": "#e67e22"},
        "入户盗窃": {"category": "concept", "color": "#e67e22"},
        "诈骗": {"category": "concept", "color": "#e67e22"},
        "电信诈骗": {"category": "concept", "color": "#e67e22"},
        "合同诈骗": {"category": "concept", "color": "#e67e22"},
        "集资诈骗": {"category": "concept", "color": "#e67e22"},
        "故意伤害": {"category": "concept", "color": "#e67e22"},
        "轻伤": {"category": "concept", "color": "#e67e22"},
        "重伤": {"category": "concept", "color": "#e67e22"},
        "抢劫": {"category": "concept", "color": "#e67e22"},
        "抢夺": {"category": "concept", "color": "#e67e22"},
        "敲诈勒索": {"category": "concept", "color": "#e67e22"},
        "自首": {"category": "concept", "color": "#e67e22"},
        "坦白": {"category": "concept", "color": "#e67e22"},
        "立功": {"category": "concept", "color": "#e67e22"},
        "正当防卫": {"category": "concept", "color": "#e67e22"},
        "防卫过当": {"category": "concept", "color": "#e67e22"},
        "紧急避险": {"category": "concept", "color": "#e67e22"},
        "共同犯罪": {"category": "concept", "color": "#e67e22"},
        "从犯": {"category": "concept", "color": "#e67e22"},
        "胁从犯": {"category": "concept", "color": "#e67e22"},
        "教唆犯": {"category": "concept", "color": "#e67e22"},
        "累犯": {"category": "concept", "color": "#e67e22"},
        "缓刑": {"category": "concept", "color": "#e67e22"},
        "假释": {"category": "concept", "color": "#e67e22"},
        "减刑": {"category": "concept", "color": "#e67e22"},
        "取保候审": {"category": "concept", "color": "#e67e22"},
        "拘留": {"category": "concept", "color": "#e67e22"},
        "逮捕": {"category": "concept", "color": "#e67e22"},
        "看守所": {"category": "concept", "color": "#e67e22"},
        "监狱": {"category": "concept", "color": "#e67e22"},
        "量刑": {"category": "concept", "color": "#e67e22"},
        "罚金": {"category": "concept", "color": "#e67e22"},
        "没收财产": {"category": "concept", "color": "#e67e22"},
        "剥夺政治权利": {"category": "concept", "color": "#e67e22"},
        "危险驾驶": {"category": "concept", "color": "#e67e22"},
        "交通肇事": {"category": "concept", "color": "#e67e22"},
        "危险驾驶罪": {"category": "concept", "color": "#e67e22"},
        "交通肇事罪": {"category": "concept", "color": "#e67e22"},
        "帮信罪": {"category": "concept", "color": "#e67e22"},
        "帮助信息网络犯罪活动罪": {"category": "concept", "color": "#e67e22"},
        "掩饰隐瞒犯罪所得": {"category": "concept", "color": "#e67e22"},
        "非法经营": {"category": "concept", "color": "#e67e22"},
        "组织领导传销": {"category": "concept", "color": "#e67e22"},
        "非法吸收公众存款": {"category": "concept", "color": "#e67e22"},
        "行贿": {"category": "concept", "color": "#e67e22"},
        "受贿": {"category": "concept", "color": "#e67e22"},
        "贪污": {"category": "concept", "color": "#e67e22"},
        "挪用公款": {"category": "concept", "color": "#e67e22"},
        "职务侵占": {"category": "concept", "color": "#e67e22"},
        "挪用资金": {"category": "concept", "color": "#e67e22"},
        "徇私枉法": {"category": "concept", "color": "#e67e22"},
        
        # 消费者权益
        "七天无理由退货": {"category": "concept", "color": "#16a085"},
        "退货": {"category": "concept", "color": "#16a085"},
        "退款": {"category": "concept", "color": "#16a085"},
        "换货": {"category": "concept", "color": "#16a085"},
        "质量": {"category": "concept", "color": "#16a085"},
        "三包": {"category": "concept", "color": "#16a085"},
        "欺诈": {"category": "concept", "color": "#16a085"},
        "虚假宣传": {"category": "concept", "color": "#16a085"},
        "假一赔三": {"category": "concept", "color": "#16a085"},
        "惩罚性赔偿": {"category": "concept", "color": "#16a085"},
        "食品安全": {"category": "concept", "color": "#16a085"},
        "十倍赔偿": {"category": "concept", "color": "#16a085"},
        "价格欺诈": {"category": "concept", "color": "#16a085"},
        "个人信息保护": {"category": "concept", "color": "#16a085"},
        
        # 债务纠纷
        "借条": {"category": "concept", "color": "#8e44ad"},
        "欠条": {"category": "concept", "color": "#8e44ad"},
        "诉讼时效": {"category": "concept", "color": "#8e44ad"},
        "时效中断": {"category": "concept", "color": "#8e44ad"},
        "债务人": {"category": "concept", "color": "#8e44ad"},
        "债权人": {"category": "concept", "color": "#8e44ad"},
        "连带债务": {"category": "concept", "color": "#8e44ad"},
        "债务免除": {"category": "concept", "color": "#8e44ad"},
        "债务抵销": {"category": "concept", "color": "#8e44ad"},
        "债权转让": {"category": "concept", "color": "#8e44ad"},
        "债务重组": {"category": "concept", "color": "#8e44ad"},
        
        # 知识产权
        "商标": {"category": "concept", "color": "#d35400"},
        "商标侵权": {"category": "concept", "color": "#d35400"},
        "商标注册": {"category": "concept", "color": "#d35400"},
        "专利": {"category": "concept", "color": "#d35400"},
        "专利侵权": {"category": "concept", "color": "#d35400"},
        "发明专利": {"category": "concept", "color": "#d35400"},
        "实用新型": {"category": "concept", "color": "#d35400"},
        "外观设计": {"category": "concept", "color": "#d35400"},
        "著作权": {"category": "concept", "color": "#d35400"},
        "版权": {"category": "concept", "color": "#d35400"},
        "软件著作权": {"category": "concept", "color": "#d35400"},
        "抄袭": {"category": "concept", "color": "#d35400"},
        "剽窃": {"category": "concept", "color": "#d35400"},
        "商业秘密": {"category": "concept", "color": "#d35400"},
        "不正当竞争": {"category": "concept", "color": "#d35400"},
        "假冒": {"category": "concept", "color": "#d35400"},
        "仿冒": {"category": "concept", "color": "#d35400"},
        "侵权赔偿": {"category": "concept", "color": "#d35400"},
        
        # 公司商事
        "股东": {"category": "concept", "color": "#27ae60"},
        "股权": {"category": "concept", "color": "#27ae60"},
        "股权转让": {"category": "concept", "color": "#27ae60"},
        "股东会": {"category": "concept", "color": "#27ae60"},
        "董事会": {"category": "concept", "color": "#27ae60"},
        "监事会": {"category": "concept", "color": "#27ae60"},
        "公司章程": {"category": "concept", "color": "#27ae60"},
        "注册资本": {"category": "concept", "color": "#27ae60"},
        "实缴": {"category": "concept", "color": "#27ae60"},
        "认缴": {"category": "concept", "color": "#27ae60"},
        "公司解散": {"category": "concept", "color": "#27ae60"},
        "公司清算": {"category": "concept", "color": "#27ae60"},
        "破产": {"category": "concept", "color": "#27ae60"},
        "破产重整": {"category": "concept", "color": "#27ae60"},
        "破产清算": {"category": "concept", "color": "#27ae60"},
        "债权人会议": {"category": "concept", "color": "#27ae60"},
        "股权代持": {"category": "concept", "color": "#27ae60"},
        "对赌协议": {"category": "concept", "color": "#27ae60"},
        
        # 行政法
        "行政处罚": {"category": "concept", "color": "#2980b9"},
        "行政拘留": {"category": "concept", "color": "#2980b9"},
        "罚款": {"category": "concept", "color": "#2980b9"},
        "吊销许可证": {"category": "concept", "color": "#2980b9"},
        "责令停产停业": {"category": "concept", "color": "#2980b9"},
        "行政许可": {"category": "concept", "color": "#2980b9"},
        "行政复议": {"category": "concept", "color": "#2980b9"},
        "行政诉讼": {"category": "concept", "color": "#2980b9"},
        "行政赔偿": {"category": "concept", "color": "#2980b9"},
        "国家赔偿": {"category": "concept", "color": "#2980b9"},
        "听证": {"category": "concept", "color": "#2980b9"},
        "政府信息公开": {"category": "concept", "color": "#2980b9"},
        
        # 侵权
        "侵权": {"category": "concept", "color": "#c0392b"},
        "人身损害": {"category": "concept", "color": "#c0392b"},
        "财产损害": {"category": "concept", "color": "#c0392b"},
        "医疗损害": {"category": "concept", "color": "#c0392b"},
        "产品责任": {"category": "concept", "color": "#c0392b"},
        "网络侵权": {"category": "concept", "color": "#c0392b"},
        "名誉权": {"category": "concept", "color": "#c0392b"},
        "肖像权": {"category": "concept", "color": "#c0392b"},
        "隐私权": {"category": "concept", "color": "#c0392b"},
        "个人信息": {"category": "concept", "color": "#c0392b"},
        
        # 法律名称
        "劳动合同法": {"category": "law", "color": "#c0392b"},
        "民法典": {"category": "law", "color": "#c0392b"},
        "刑法": {"category": "law", "color": "#c0392b"},
        "劳动法": {"category": "law", "color": "#c0392b"},
        "消费者权益保护法": {"category": "law", "color": "#c0392b"},
        "道路交通安全法": {"category": "law", "color": "#c0392b"},
        "公司法": {"category": "law", "color": "#c0392b"},
        "知识产权法": {"category": "law", "color": "#c0392b"},
        "社会保险法": {"category": "law", "color": "#c0392b"},
        "工伤保险条例": {"category": "law", "color": "#c0392b"},
        "民事诉讼法": {"category": "law", "color": "#c0392b"},
        "刑事诉讼法": {"category": "law", "color": "#c0392b"},
        "行政诉讼法": {"category": "law", "color": "#c0392b"},
        "税收征收管理法": {"category": "law", "color": "#c0392b"},
        "环境保护法": {"category": "law", "color": "#c0392b"},
        "网络安全法": {"category": "law", "color": "#c0392b"},
        "数据安全法": {"category": "law", "color": "#c0392b"},
        "个人信息保护法": {"category": "law", "color": "#c0392b"},
        "食品安全法": {"category": "law", "color": "#c0392b"},
        "药品管理法": {"category": "law", "color": "#c0392b"},
        "广告法": {"category": "law", "color": "#c0392b"},
        "产品质量法": {"category": "law", "color": "#c0392b"},
        "反垄断法": {"category": "law", "color": "#c0392b"},
        "反不正当竞争法": {"category": "law", "color": "#c0392b"},
        "商标法": {"category": "law", "color": "#c0392b"},
        "专利法": {"category": "law", "color": "#c0392b"},
        "著作权法": {"category": "law", "color": "#c0392b"},
        "证券法": {"category": "law", "color": "#c0392b"},
        "保险法": {"category": "law", "color": "#c0392b"},
        "仲裁法": {"category": "law", "color": "#c0392b"},
        "公证法": {"category": "law", "color": "#c0392b"},
    }
    
    def __init__(self):
        self.nodes: Dict[str, GraphNode] = {}
        self.edges: List[GraphEdge] = []
        self.keyword_freq: Counter = Counter()
        
    def extract_keywords(self, text: str) -> List[str]:
        """从文本中提取法律关键词"""
        found_keywords = []
        for keyword in self.LEGAL_KEYWORDS:
            if keyword in text:
                found_keywords.append(keyword)
        return found_keywords
    
    def calculate_cooccurrence(self, chunks: List[Dict]) -> Dict[Tuple[str, str], int]:
        """计算关键词共现"""
        cooccurrence = defaultdict(int)
        
        for chunk in chunks:
            content = chunk.get("content", "")
            keywords_in_chunk = self.extract_keywords(content)
            
            # 统计共现
            for i, kw1 in enumerate(keywords_in_chunk):
                self.keyword_freq[kw1] += 1
                for kw2 in keywords_in_chunk[i+1:]:
                    pair = tuple(sorted([kw1, kw2]))
                    cooccurrence[pair] += 1
        
        return cooccurrence
    
    def build_graph(self, max_nodes: int = 50, min_edge_weight: int = 1) -> Dict[str, List]:
        """
        构建知识图谱
        
        Args:
            max_nodes: 最大节点数
            min_edge_weight: 最小边权重
        """
        self.nodes = {}
        self.edges = []
        self.keyword_freq = Counter()
        
        # 获取所有知识片段
        chunks = rag_manager.chunks
        if not chunks:
            logger.warning("知识库为空，无法构建图谱")
            return {"nodes": [], "edges": []}
        
        logger.info(f"开始构建知识图谱，共 {len(chunks)} 个知识片段")
        
        # 1. 提取文档节点
        document_keywords = defaultdict(set)
        for chunk in chunks:
            source = chunk.get("source", "未知")
            content = chunk.get("content", "")
            keywords = self.extract_keywords(content)
            document_keywords[source].update(keywords)
            
            # 统计关键词频率
            for kw in keywords:
                self.keyword_freq[kw] += 1
        
        # 2. 计算共现关系
        cooccurrence = self.calculate_cooccurrence(chunks)
        
        # 3. 选择高频关键词作为节点
        top_keywords = [kw for kw, _ in self.keyword_freq.most_common(max_nodes)]
        
        # 4. 创建关键词节点
        for i, keyword in enumerate(top_keywords):
            keyword_info = self.LEGAL_KEYWORDS.get(keyword, {})
            category = keyword_info.get("category", "keyword")
            color = keyword_info.get("color", "#1e3a5f")
            
            # 节点大小基于频率
            size = 10 + math.log(self.keyword_freq[keyword] + 1) * 5
            
            self.nodes[keyword] = GraphNode(
                id=keyword,
                label=keyword,
                category=category,
                size=size,
                color=color,
                x=math.cos(2 * math.pi * i / len(top_keywords)) * 200,
                y=math.sin(2 * math.pi * i / len(top_keywords)) * 200,
                properties={"frequency": self.keyword_freq[keyword]}
            )
        
        # 5. 创建边（基于共现）
        edge_set = set()
        for (kw1, kw2), weight in cooccurrence.items():
            if kw1 in self.nodes and kw2 in self.nodes and weight >= min_edge_weight:
                edge_key = tuple(sorted([kw1, kw2]))
                if edge_key not in edge_set:
                    edge_set.add(edge_key)
                    self.edges.append(GraphEdge(
                        source=kw1,
                        target=kw2,
                        weight=weight,
                        label=f"共现{weight}次",
                        color="#bdc3c7"
                    ))
        
        # 6. 添加文档-关键词关联边
        doc_colors = {
            "劳动合同法": "#e8f4f8",
            "民法典": "#fff3cd",
            "刑法": "#f8d7da",
            "劳动法": "#d4edda",
            "消费者权益": "#e2e3e5",
            "道路交通安全法": "#cce5ff",
            "公司法": "#d1ecf1",
            "知识产权": "#d8d8d8",
        }
        
        for doc_name, keywords in list(document_keywords.items())[:10]:  # 只显示前10个文档
            # 创建文档节点
            doc_id = f"doc_{doc_name}"
            if doc_id not in self.nodes:
                # 根据文档名称确定颜色
                doc_color = "#ecf0f1"
                for key, color in doc_colors.items():
                    if key in doc_name:
                        doc_color = color
                        break
                
                self.nodes[doc_id] = GraphNode(
                    id=doc_id,
                    label=doc_name[:20] + "..." if len(doc_name) > 20 else doc_name,
                    category="document",
                    size=15,
                    color=doc_color,
                    x=0,
                    y=0,
                    properties={"document_name": doc_name}
                )
            
            # 连接文档和关键词
            for kw in keywords:
                if kw in self.nodes:
                    self.edges.append(GraphEdge(
                        source=doc_id,
                        target=kw,
                        weight=1,
                        label="包含",
                        color="#95a5a6"
                    ))
        
        # 7. 应用力导向布局算法
        self._apply_force_layout()
        
        logger.info(f"知识图谱构建完成: {len(self.nodes)} 个节点, {len(self.edges)} 条边")
        
        return {
            "nodes": [n.to_dict() for n in self.nodes.values()],
            "edges": [e.to_dict() for e in self.edges]
        }
    
    def _apply_force_layout(self, iterations: int = 100):
        """应用简单的力导向布局算法"""
        nodes_list = list(self.nodes.values())
        if not nodes_list:
            return
        
        # 参数
        repulsion = 5000  # 斥力
        attraction = 0.01  # 引力
        damping = 0.8  # 阻尼
        
        # 初始化速度
        velocities = {n.id: [0.0, 0.0] for n in nodes_list}
        
        for _ in range(iterations):
            # 计算斥力
            for i, node1 in enumerate(nodes_list):
                for node2 in nodes_list[i+1:]:
                    dx = node1.x - node2.x
                    dy = node1.y - node2.y
                    dist = math.sqrt(dx*dx + dy*dy)
                    if dist < 1:
                        dist = 1
                    
                    force = repulsion / (dist * dist)
                    fx = force * dx / dist
                    fy = force * dy / dist
                    
                    velocities[node1.id][0] += fx
                    velocities[node1.id][1] += fy
                    velocities[node2.id][0] -= fx
                    velocities[node2.id][1] -= fy
            
            # 计算引力（边连接）
            for edge in self.edges:
                if edge.source in self.nodes and edge.target in self.nodes:
                    node1 = self.nodes[edge.source]
                    node2 = self.nodes[edge.target]
                    
                    dx = node2.x - node1.x
                    dy = node2.y - node1.y
                    dist = math.sqrt(dx*dx + dy*dy)
                    if dist < 1:
                        dist = 1
                    
                    force = attraction * dist * edge.weight
                    fx = force * dx / dist
                    fy = force * dy / dist
                    
                    velocities[node1.id][0] += fx
                    velocities[node1.id][1] += fy
                    velocities[node2.id][0] -= fx
                    velocities[node2.id][1] -= fy
            
            # 更新位置
            for node in nodes_list:
                velocities[node.id][0] *= damping
                velocities[node.id][1] *= damping
                node.x += velocities[node.id][0]
                node.y += velocities[node.id][1]
    
    def get_keyword_statistics(self) -> Dict:
        """获取关键词统计信息"""
        return {
            "total_keywords": len(self.keyword_freq),
            "top_keywords": [
                {"keyword": kw, "count": count}
                for kw, count in self.keyword_freq.most_common(20)
            ],
            "keyword_by_category": self._categorize_keywords()
        }
    
    def _categorize_keywords(self) -> Dict[str, List[Dict]]:
        """按类别分类关键词"""
        categories = defaultdict(list)
        for keyword, count in self.keyword_freq.most_common(50):
            keyword_info = self.LEGAL_KEYWORDS.get(keyword, {})
            category = keyword_info.get("category", "other")
            categories[category].append({
                "keyword": keyword,
                "count": count
            })
        return dict(categories)
    
    def search_subgraph(self, query: str, depth: int = 2) -> Dict[str, List]:
        """
        搜索子图谱
        
        支持两种搜索模式：
        1. 直接匹配节点标签
        2. 通过RAG检索知识库内容，提取关键词构建动态子图
        
        Args:
            query: 查询关键词
            depth: 搜索深度
        """
        if not self.nodes:
            self.build_graph()
        
        # 找到匹配的起始节点（直接标签匹配）
        start_nodes = []
        for node_id, node in self.nodes.items():
            if query.lower() in node.label.lower():
                start_nodes.append(node_id)
        
        # 如果没有直接匹配，尝试通过RAG搜索知识库构建动态子图
        if not start_nodes and len(query) >= 1:
            logger.info(f"节点标签未匹配，尝试RAG搜索: {query}")
            return self._search_via_rag(query, depth)
        
        if not start_nodes:
            return {"nodes": [], "edges": []}
        
        # BFS搜索子图
        visited = set(start_nodes)
        current_level = set(start_nodes)
        
        for _ in range(depth):
            next_level = set()
            for edge in self.edges:
                if edge.source in current_level and edge.target not in visited:
                    next_level.add(edge.target)
                    visited.add(edge.target)
                elif edge.target in current_level and edge.source not in visited:
                    next_level.add(edge.source)
                    visited.add(edge.source)
            current_level = next_level
        
        # 构建子图
        subgraph_nodes = [self.nodes[nid].to_dict() for nid in visited if nid in self.nodes]
        subgraph_edges = [
            e.to_dict() for e in self.edges
            if e.source in visited and e.target in visited
        ]
        
        return {
            "nodes": subgraph_nodes,
            "edges": subgraph_edges,
            "query": query,
            "start_nodes": start_nodes
        }
    
    def _search_via_rag(self, query: str, depth: int = 2) -> Dict[str, List]:
        """
        通过RAG知识库搜索构建动态子图
        """
        try:
            # 1. 使用RAG搜索知识库
            rag_results = rag_manager.search(query, top_k=10)
            if not rag_results:
                logger.info(f"RAG未找到相关内容: {query}")
                return {"nodes": [], "edges": []}
            
            logger.info(f"RAG搜索返回 {len(rag_results)} 个结果")
            
            # 2. 从搜索结果中提取关键词
            found_keywords = set()
            keyword_sources = defaultdict(list)  # 记录每个关键词来源的文档
            
            for chunk in rag_results:
                content = chunk.content
                source = chunk.source
                
                for keyword in self.LEGAL_KEYWORDS:
                    if keyword in content and keyword not in found_keywords:
                        found_keywords.add(keyword)
                        keyword_sources[keyword].append(source)
            
            if not found_keywords:
                logger.info(f"RAG结果中未提取到关键词: {query}")
                return {"nodes": [], "edges": []}
            
            logger.info(f"从RAG结果中提取到 {len(found_keywords)} 个关键词")
            
            # 3. 构建动态子图
            dynamic_nodes = {}
            dynamic_edges = []
            
            # 添加查询节点作为中心
            dynamic_nodes[f"query_{query}"] = GraphNode(
                id=f"query_{query}",
                label=query,
                category="query",
                size=25,
                color="#e74c3c",
                x=0,
                y=0,
                properties={"type": "search_query"}
            )
            
            # 添加关键词节点
            for i, keyword in enumerate(found_keywords):
                keyword_info = self.LEGAL_KEYWORDS.get(keyword, {})
                category = keyword_info.get("category", "keyword")
                color = keyword_info.get("color", "#3498db")
                
                # 节点大小基于相关度分数（如果该关键词在已有图谱中）
                size = 15
                if keyword in self.nodes:
                    size = self.nodes[keyword].size
                
                angle = 2 * math.pi * i / len(found_keywords)
                radius = 180
                
                dynamic_nodes[keyword] = GraphNode(
                    id=keyword,
                    label=keyword,
                    category=category,
                    size=size,
                    color=color,
                    x=math.cos(angle) * radius,
                    y=math.sin(angle) * radius,
                    properties={
                        "frequency": self.keyword_freq.get(keyword, 1),
                        "sources": list(set(keyword_sources.get(keyword, [])))[:3]
                    }
                )
                
                # 连接查询节点和关键词
                dynamic_edges.append(GraphEdge(
                    source=f"query_{query}",
                    target=keyword,
                    weight=2,
                    label="相关",
                    color="#e74c3c"
                ))
            
            # 4. 添加关键词之间的共现边（基于已有图谱）
            edge_set = set()
            for edge in self.edges:
                if edge.source in found_keywords and edge.target in found_keywords:
                    pair = tuple(sorted([edge.source, edge.target]))
                    if pair not in edge_set:
                        edge_set.add(pair)
                        dynamic_edges.append(GraphEdge(
                            source=edge.source,
                            target=edge.target,
                            weight=edge.weight,
                            label=edge.label,
                            color="#bdc3c7"
                        ))
            
            # 5. 如果关键词之间没有边，添加查询词所在文档的关联
            if len(dynamic_edges) <= len(found_keywords):
                # 添加文档节点作为桥梁
                for i, chunk in enumerate(rag_results[:5]):
                    doc_id = f"doc_{chunk.source}_{i}"
                    if doc_id not in dynamic_nodes:
                        dynamic_nodes[doc_id] = GraphNode(
                            id=doc_id,
                            label=chunk.source[:15] + "..." if len(chunk.source) > 15 else chunk.source,
                            category="document",
                            size=12,
                            color="#ecf0f1",
                            x=math.cos(2 * math.pi * i / 5) * 100,
                            y=math.sin(2 * math.pi * i / 5) * 100,
                            properties={"source": chunk.source}
                        )
                        
                        # 连接查询和文档
                        dynamic_edges.append(GraphEdge(
                            source=f"query_{query}",
                            target=doc_id,
                            weight=1,
                            label="来源",
                            color="#95a5a6"
                        ))
                    
                    # 连接文档和该文档中的关键词
                    for keyword in found_keywords:
                        if keyword in chunk.content:
                            dynamic_edges.append(GraphEdge(
                                source=doc_id,
                                target=keyword,
                                weight=1,
                                label="包含",
                                color="#95a5a6"
                            ))
            
            return {
                "nodes": [n.to_dict() for n in dynamic_nodes.values()],
                "edges": [e.to_dict() for e in dynamic_edges],
                "query": query,
                "start_nodes": list(found_keywords),
                "search_mode": "rag"
            }
            
        except Exception as e:
            logger.error(f"RAG搜索构建子图失败: {e}")
            return {"nodes": [], "edges": []}


# 全局知识图谱构建器实例
graph_builder = KnowledgeGraphBuilder()


def get_knowledge_graph(max_nodes: int = 50) -> Dict:
    """获取知识图谱数据"""
    return graph_builder.build_graph(max_nodes=max_nodes)


def get_graph_statistics() -> Dict:
    """获取图谱统计信息"""
    return graph_builder.get_keyword_statistics()


def search_graph(query: str, depth: int = 2) -> Dict:
    """搜索知识图谱"""
    return graph_builder.search_subgraph(query, depth)
