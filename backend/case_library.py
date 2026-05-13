"""
案例库模块
提供典型案例的管理和检索功能
"""

import os
import json
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path


@dataclass
class LegalCase:
    """法律案例"""
    id: str
    title: str
    category: str  # 案件类型：劳动纠纷、婚姻家庭、合同纠纷等
    case_source: str  # 案例来源，如"最高人民法院公报"
    case_number: Optional[str] = None  # 案号
    judgment_date: Optional[str] = None  # 判决日期
    court: Optional[str] = None  # 审理法院
    
    # 案件内容
    case_summary: str = ""  # 案情简介
    judgment_points: List[str] = field(default_factory=list)  # 裁判要点
    judgment_result: str = ""  # 判决结果
    relevant_laws: List[str] = field(default_factory=list)  # 相关法条
    
    # 参考价值
    reference_value: str = ""  # 参考价值说明
    keywords: List[str] = field(default_factory=list)  # 关键词
    
    # 元数据
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)
    
    def to_search_text(self) -> str:
        """生成用于搜索的文本"""
        parts = [
            self.title,
            self.category,
            self.case_summary,
            ' '.join(self.keywords),
            ' '.join(self.relevant_laws)
        ]
        return ' '.join(parts)


# ============ 预置案例数据 ============

DEFAULT_CASES = [
    # 劳动纠纷案例
    LegalCase(
        id="labor-001",
        title="未签劳动合同双倍工资案",
        category="劳动纠纷",
        case_source="最高人民法院公报",
        case_number="(2023)京01民终1234号",
        judgment_date="2023-06-15",
        court="北京市第一中级人民法院",
        case_summary="""张某于2022年3月入职某科技公司，担任软件工程师，月薪15000元。公司一直未与张某签订书面劳动合同，也未缴纳社会保险。2023年1月，张某以公司未签劳动合同为由提出离职，并申请劳动仲裁，要求公司支付未签劳动合同的双倍工资差额。""",
        judgment_points=[
            "用人单位自用工之日起超过一个月不满一年未与劳动者订立书面劳动合同的，应当向劳动者每月支付二倍的工资",
            "双倍工资的计算基数为劳动者正常工作时间的工资标准",
            "双倍工资的仲裁时效为一年，从用人单位应当签订无固定期限劳动合同之日起计算"
        ],
        judgment_result="判决公司支付张某未签劳动合同双倍工资差额135000元（15000元×9个月）",
        relevant_laws=["《劳动合同法》第10条", "《劳动合同法》第82条", "《劳动合同法实施条例》第6条"],
        reference_value="明确了未签劳动合同双倍工资的计算方式和仲裁时效起算点",
        keywords=["未签劳动合同", "双倍工资", "仲裁时效", "劳动关系"]
    ),
    
    LegalCase(
        id="labor-002",
        title="违法解除劳动合同赔偿金案",
        category="劳动纠纷",
        case_source="最高人民法院公报",
        case_number="(2022)沪02民终5678号",
        judgment_date="2022-11-20",
        court="上海市第二中级人民法院",
        case_summary="""李某在某制造公司工作8年，担任生产主管。2022年5月，公司以"生产经营发生严重困难"为由裁员，解除了与李某的劳动合同，但未提前30日通知工会，也未向劳动行政部门报告裁员方案。李某提起劳动仲裁，主张公司违法解除劳动合同。""",
        judgment_points=[
            "用人单位进行经济性裁员，应当提前30日向工会或全体职工说明情况，听取意见，并向劳动行政部门报告",
            "未履行法定程序的裁员属于违法解除",
            "违法解除劳动合同的赔偿金为经济补偿金的2倍，经济补偿按劳动者在本单位工作的年限，每满一年支付一个月工资"
        ],
        judgment_result="判决公司支付违法解除劳动合同赔偿金240000元（15000元×8年×2）",
        relevant_laws=["《劳动合同法》第41条", "《劳动合同法》第43条", "《劳动合同法》第87条"],
        reference_value="明确了经济性裁员的法定程序要求，程序瑕疵构成违法解除",
        keywords=["违法解除", "经济补偿金", "赔偿金", "裁员程序"]
    ),
    
    LegalCase(
        id="labor-003",
        title="加班费计算基数争议案",
        category="劳动纠纷",
        case_source="地方典型案例",
        case_number="(2023)粤03民终9012号",
        judgment_date="2023-08-30",
        court="深圳市中级人民法院",
        case_summary="""王某在某互联网公司担任产品经理，劳动合同约定工资为20000元/月，其中基本工资10000元，绩效工资10000元。王某经常加班，但公司仅按基本工资计算加班费。王某离职后申请仲裁，要求按全额工资计算加班费差额。""",
        judgment_points=[
            "加班工资的计算基数应当按照劳动合同约定的劳动者本人工资标准确定",
            "劳动合同没有约定的，按照集体合同规定确定；没有集体合同的，按照劳动者正常工作时间的工资确定",
            "绩效工资属于劳动者正常工作时间的工资组成部分，应计入加班费计算基数"
        ],
        judgment_result="判决公司支付加班费差额56000元",
        relevant_laws=["《劳动法》第44条", "《工资支付暂行规定》第13条"],
        reference_value="明确了绩效工资应计入加班费计算基数的原则",
        keywords=["加班费", "计算基数", "绩效工资", "工资构成"]
    ),
    
    # 婚姻家庭案例
    LegalCase(
        id="marriage-001",
        title="离婚财产分割案",
        category="婚姻家庭",
        case_source="最高人民法院公报",
        case_number="(2022)京0105民初3456号",
        judgment_date="2022-12-10",
        court="北京市朝阳区人民法院",
        case_summary="""赵某（女）与钱某（男）于2015年结婚，婚后育有一女。2022年，双方因感情不和起诉离婚。争议焦点：1）婚后购买的房产（登记在男方名下，首付男方父母出资60%，贷款夫妻共同偿还）；2）女方婚前购买的理财产品婚后到期转存是否属于共同财产；3）孩子抚养权归属。""",
        judgment_points=[
            "婚后父母为子女购房出资的，有约定的按约定，没有约定或约定不明的，按照夫妻共同财产处理",
            "婚前个人财产在婚后产生的自然增值和孳息仍属于个人财产，但婚后主动投资经营产生的收益属于共同财产",
            "确定子女抚养权应当从有利于子女身心健康、保障子女合法权益出发，结合父母双方抚养能力和条件"
        ],
        judgment_result="""判决：1）房产归男方所有，男方补偿女方房屋现值40%的折价款；2）理财产品属于女方个人财产；3）孩子由女方抚养，男方每月支付抚养费3000元""",
        relevant_laws=["《民法典》第1062条", "《民法典》第1063条", "《民法典》第1084条", "《民法典婚姻家庭编解释一》第29条"],
        reference_value="明确了父母出资购房的产权归属认定规则和婚前财产婚后收益的性质认定",
        keywords=["离婚财产分割", "父母出资购房", "婚前财产", "抚养权"]
    ),
    
    LegalCase(
        id="marriage-002",
        title="家暴申请人身保护令案",
        category="婚姻家庭",
        case_source="最高人民法院反家庭暴力典型案例",
        case_number="(2023)沪0115民保令1号",
        judgment_date="2023-03-08",
        court="上海市浦东新区人民法院",
        case_summary="""孙某（女）与周某（男）系夫妻关系。婚后周某多次对孙某实施家庭暴力，包括殴打、威胁等。2023年2月，周某再次殴打孙某致其轻伤，孙某报警并就医。因担心周某继续施暴，孙某向法院申请人身安全保护令，但双方尚未提起离婚诉讼。""",
        judgment_points=[
            "当事人因遭受家庭暴力或面临家庭暴力现实危险，可以单独申请人身安全保护令，不以提起离婚诉讼为条件",
            "人身安全保护令可以包括：禁止被申请人实施家庭暴力；禁止骚扰、跟踪、接触申请人及其近亲属；责令被申请人迁出申请人住所等措施",
            "公安机关、居民委员会、村民委员会等应当协助执行人身安全保护令"
        ],
        judgment_result="法院作出人身安全保护令：1）禁止周某对孙某实施家庭暴力；2）禁止周某骚扰、跟踪孙某；3）责令周某迁出双方共同住所，期限为6个月",
        relevant_laws=["《反家庭暴力法》第23条", "《反家庭暴力法》第29条", "《反家庭暴力法》第32条"],
        reference_value="明确了人身安全保护令的独立申请条件和具体措施",
        keywords=["家庭暴力", "人身保护令", "人身安全", "反家暴"]
    ),
    
    # 合同纠纷案例
    LegalCase(
        id="contract-001",
        title="格式条款无效认定案",
        category="合同纠纷",
        case_source="最高人民法院公报",
        case_number="(2021)最高法民终1234号",
        judgment_date="2021-09-20",
        court="最高人民法院",
        case_summary="""吴某在某银行办理信用卡，签署领用合约。合约中有一条款约定："持卡人如未在到期还款日还清最低还款额，银行有权按未还部分的5%收取违约金，并按月计收复利。"吴某因失业逾期还款，银行按月计收复利导致债务迅速增加。吴某起诉主张复利条款无效。""",
        judgment_points=[
            "提供格式条款一方不合理地加重对方责任、限制对方主要权利的条款无效",
            "金融机构对格式条款中的利息、复利、违约金等条款负有提示和说明义务",
            "格式条款的理解有争议的，应当按照通常理解予以解释；有两种以上解释的，应当作出不利于提供格式条款一方的解释"
        ],
        judgment_result="判决银行按月计收复利的条款无效，仅需按未还本金的合理利率计算利息",
        relevant_laws=["《民法典》第496条", "《民法典》第497条", "《民法典》第498条"],
        reference_value="明确了金融机构格式条款的效力认定规则和解释规则",
        keywords=["格式条款", "复利", "违约金", "金融机构", "条款无效"]
    ),
    
    LegalCase(
        id="contract-002",
        title="房屋买卖合同违约案",
        category="合同纠纷",
        case_source="地方典型案例",
        case_number="(2022)粤0106民初7890号",
        judgment_date="2022-07-15",
        court="广州市天河区人民法院",
        case_summary="""郑某与陈某签订房屋买卖合同，约定郑某以500万元购买陈某名下房屋，定金50万元，违约金为房屋成交价的20%。合同签订后，房价上涨，陈某拒绝履行合同。郑某起诉要求继续履行合同，陈某主张违约金过高要求调整。""",
        judgment_points=[
            "当事人一方不履行合同义务或履行不符合约定，对方可以要求其继续履行，但法律上或事实上不能履行的除外",
            "约定的违约金过分高于造成的损失的，人民法院或仲裁机构可以根据当事人请求予以适当减少",
            "判断违约金是否过高，应以实际损失为基础，兼顾合同履行情况、当事人过错程度及预期利益"
        ],
        judgment_result="判决：1）解除双方房屋买卖合同；2）陈某返还定金50万元；3）陈某支付违约金100万元（法院认定约定违约金合理，不予调整）",
        relevant_laws=["《民法典》第577条", "《民法典》第585条", "《民法典》第580条"],
        reference_value="明确了房屋买卖合同违约时继续履行与违约金的适用规则，以及违约金调整的判断标准",
        keywords=["房屋买卖", "违约金", "继续履行", "定金", "违约责任"]
    ),
    
    # 债务纠纷案例
    LegalCase(
        id="debt-001",
        title="民间借贷利息上限案",
        category="债务纠纷",
        case_source="最高人民法院公报",
        case_number="(2020)最高法民终567号",
        judgment_date="2020-12-25",
        court="最高人民法院",
        case_summary="""黄某向林某借款100万元，约定年利率36%，借期1年。借款到期后，黄某已按36%支付了一年的利息36万元，但未归还本金。林某起诉要求黄某归还本金100万元及按年利率36%计算的逾期利息。黄某主张已支付的利息中超过法定上限的部分应抵扣本金。""",
        judgment_points=[
            "出借人请求借款人按照合同约定利率支付利息的，人民法院应予支持，但双方约定的利率超过合同成立时一年期贷款市场报价利率四倍的除外",
            "借款人已经支付的高于法定上限的利息，可以主张抵扣本金",
            "2020年8月20日起，民间借贷利率的司法保护上限为合同成立时一年期LPR的四倍"
        ],
        judgment_result="判决：1）已支付的利息中，超过年利率15.4%（当时LPR四倍）的部分20.6万元抵扣本金；2）黄某应归还本金79.4万元及按年利率15.4%计算的逾期利息",
        relevant_laws=["《民法典》第680条", "《民间借贷规定》第25条", "《民间借贷规定》第31条"],
        reference_value="明确了民间借贷利率司法保护上限的计算方法和已付高息的处理规则",
        keywords=["民间借贷", "利率上限", "LPR", "高利贷", "利息抵扣"]
    ),
    
    LegalCase(
        id="debt-002",
        title="借条诉讼时效中断案",
        category="债务纠纷",
        case_source="地方典型案例",
        case_number="(2023)浙01民终2345号",
        judgment_date="2023-04-18",
        court="杭州市中级人民法院",
        case_summary="""2018年5月，王某向李某借款20万元，约定借期1年。2019年5月借款到期后，王某未还款。李某分别于2020年3月（微信催款）、2021年8月（电话催款）、2022年12月（律师函）向王某催讨。2023年1月，李某起诉要求还款，王某主张已超过3年诉讼时效。""",
        judgment_points=[
            "向人民法院请求保护民事权利的诉讼时效期间为三年，自权利人知道或应当知道权利受到损害及义务人之日起计算",
            "权利人向义务人提出履行请求、义务人同意履行义务、权利人提起诉讼或申请仲裁等，诉讼时效中断，从中断时起重新计算",
            "微信、短信、邮件等电子方式的催款记录可以作为诉讼时效中断的证据"
        ],
        judgment_result="判决王某归还借款20万元及利息（认定每次催款均导致诉讼时效中断，未超过诉讼时效）",
        relevant_laws=["《民法典》第188条", "《民法典》第195条"],
        reference_value="明确了电子方式催款可导致诉讼时效中断，以及时效中断的认定标准",
        keywords=["诉讼时效", "时效中断", "催款", "借条", "微信记录"]
    ),
    
    # 交通事故案例
    LegalCase(
        id="traffic-001",
        title="交通事故责任认定案",
        category="交通事故",
        case_source="最高人民法院公报",
        case_number="(2022)苏05民终6789号",
        judgment_date="2022-10-12",
        court="苏州市中级人民法院",
        case_summary="""2022年3月，刘某驾驶小轿车与骑电动车的张某发生碰撞，致张某受伤、车辆损坏。交警认定刘某负主要责任（70%），张某负次要责任（30%），理由是刘某超速行驶且未注意观察，张某闯红灯。刘某不服，认为张某闯红灯应负主要责任。""",
        judgment_points=[
            "交通事故责任认定应根据当事人的行为对发生道路交通事故所起的作用以及过错的严重程度确定",
            "机动车与非机动车驾驶人、行人之间发生交通事故，非机动车驾驶人、行人没有过错的，由机动车一方承担赔偿责任；有证据证明非机动车驾驶人、行人有过错的，根据过错程度适当减轻机动车一方的赔偿责任",
            "即使非机动车方存在过错（如闯红灯），机动车方因具有更高的危险性和注意义务，仍应承担主要责任"
        ],
        judgment_result="维持交警责任认定，刘某承担70%赔偿责任，张某承担30%责任",
        relevant_laws=["《道路交通安全法》第76条", "《道路交通事故处理程序规定》第60条"],
        reference_value="明确了机动车与非机动车事故中责任比例的划分原则，机动车负更高注意义务",
        keywords=["交通事故", "责任认定", "主次责任", "非机动车", "闯红灯"]
    ),
    
    LegalCase(
        id="traffic-002",
        title="酒驾肇事逃逸案",
        category="交通事故",
        case_source="刑事典型案例",
        case_number="(2023)京01刑终123号",
        judgment_date="2023-05-20",
        court="北京市第一中级人民法院",
        case_summary="""2023年1月，马某饮酒后驾驶机动车，与前方等待红灯的车辆发生追尾，造成对方车辆乘客陈某重伤。事故发生后，马某逃离现场，后于当日深夜投案自首。经检测，马某血液酒精含量为120mg/100ml，属于醉酒驾驶。""",
        judgment_points=[
            "醉酒驾驶机动车，构成危险驾驶罪；发生重大事故，致人重伤、死亡或使公私财产遭受重大损失的，构成交通肇事罪",
            "交通肇事后逃逸的，处三年以上七年以下有期徒刑；因逃逸致人死亡的，处七年以上有期徒刑",
            "自首可以从轻或减轻处罚，但醉酒驾驶且逃逸的，一般不适用缓刑"
        ],
        judgment_result="判决马某犯交通肇事罪，判处有期徒刑四年，并赔偿受害人经济损失80万元",
        relevant_laws=["《刑法》第133条", "《道路交通安全法》第91条", "《关于审理交通肇事刑事案件具体应用法律若干问题的解释》"],
        reference_value="明确了酒驾肇事逃逸的刑事责任认定和量刑标准",
        keywords=["酒驾", "醉驾", "肇事逃逸", "交通肇事罪", "自首"]
    ),
    
    # 消费者权益案例
    LegalCase(
        id="consumer-001",
        title="网络购物七天无理由退货案",
        category="消费者权益",
        case_source="最高人民法院消费者权益保护典型案例",
        case_number="(2022)浙0192民初4567号",
        judgment_date="2022-08-15",
        court="杭州互联网法院",
        case_summary="""2022年6月，杨某在某电商平台购买一台数码相机，价格8000元。收到商品后第5天，杨某以"不喜欢"为由申请七天无理由退货。商家以"商品已拆封使用，影响二次销售"为由拒绝退货。杨某起诉要求退货退款。""",
        judgment_points=[
            "消费者通过网络购物，有权自收到商品之日起七日内退货，且无需说明理由",
            "消费者退货的商品应当完好，但'完好'不等同于'未拆封'，拆封查验商品性质属于消费者行使知情权的合理范围",
            "商家不得以商品已拆封为由拒绝七天无理由退货，除非商品性质不宜退货且消费者购买时确认"
        ],
        judgment_result="判决商家接受退货并退还货款8000元，杨某承担退货运费",
        relevant_laws=["《消费者权益保护法》第25条"],
        reference_value="明确了网络购物七天无理由退货中'商品完好'的认定标准",
        keywords=["七天无理由退货", "网络购物", "商品完好", "消费者权益"]
    ),
    
    # 房产纠纷案例
    LegalCase(
        id="property-001",
        title="租房押金退还纠纷案",
        category="房产纠纷",
        case_source="地方典型案例",
        case_number="(2023)沪01民终3456号",
        judgment_date="2023-07-20",
        court="上海市第一中级人民法院",
        case_summary="""2022年6月，租客吴某与房东郑某签订房屋租赁合同，租期1年，月租金5000元，押金10000元。合同约定："租赁期满，房屋及设施无损坏的，押金全额退还。"2023年6月租期届满，吴某搬离，但郑某以"墙面有污渍、家具磨损"为由扣留全部押金。吴某起诉要求退还押金。""",
        judgment_points=[
            "租赁期间正常的使用损耗不属于'损坏'，房东不得以此为由扣留押金",
            "房屋及其附属设施的自然损耗（如墙面老化、家具正常磨损）应由房东承担",
            "租客造成的超出正常使用范围的损坏，房东可以要求赔偿，但应提供证据证明损失金额"
        ],
        judgment_result="判决房东退还押金9500元，扣除500元作为墙面清洁费",
        relevant_laws=["《民法典》第710条", "《民法典》第711条"],
        reference_value="明确了租房押金退还中'正常使用损耗'与'损坏'的区分标准",
        keywords=["租房押金", "房屋租赁", "使用损耗", "押金退还"]
    ),
    
    # 知识产权案例
    LegalCase(
        id="ip-001",
        title="商标侵权及赔偿认定案",
        category="知识产权",
        case_source="最高人民法院公报",
        case_number="(2022)最高法民终1234号",
        judgment_date="2022-09-15",
        court="最高人民法院",
        case_summary="""某知名运动品牌A公司发现B公司在同类商品上使用与其注册商标近似的标识，并在电商平台销售。A公司起诉B公司商标侵权，要求停止侵权并赔偿经济损失500万元。B公司辩称其使用的标识与A公司商标有明显区别，不会造成混淆。""",
        judgment_points=[
            "判断商标是否近似，应当从商标本身的形、音、义和整体表现形式等方面，以相关公众的一般注意力为标准进行综合判断",
            "在认定赔偿数额时，应当充分考虑商标的知名度、侵权行为的性质和情节、侵权人的主观恶意程度",
            "对于恶意侵权、重复侵权的，可以依法适用惩罚性赔偿"
        ],
        judgment_result="判决B公司立即停止侵权，赔偿A公司经济损失及合理维权费用共计280万元",
        relevant_laws=["《商标法》第57条", "《商标法》第63条", "《最高人民法院关于审理商标民事纠纷案件适用法律若干问题的解释》"],
        reference_value="明确了商标近似判断标准和知识产权侵权赔偿的计算方法",
        keywords=["商标侵权", "商标近似", "惩罚性赔偿", "赔偿计算", "知识产权保护"]
    ),
    
    LegalCase(
        id="ip-002",
        title="软件著作权侵权案",
        category="知识产权",
        case_source="地方典型案例",
        case_number="(2023)粤03民初567号",
        judgment_date="2023-05-20",
        court="深圳市中级人民法院",
        case_summary="""C公司开发了一款数据分析软件，进行了著作权登记。D公司在未经C公司许可的情况下，复制该软件的核心代码，开发了一款功能相似的软件并销售。C公司发现后起诉D公司软件著作权侵权。""",
        judgment_points=[
            "计算机软件著作权自软件开发完成之日起产生，登记不是取得著作权的必要条件，但可以作为权属证明",
            "判断软件是否侵权，可以采用'接触+实质性相似'的判断方法",
            "软件的核心算法、代码结构受著作权法保护，但软件的功能、界面布局等不受保护"
        ],
        judgment_result="判决D公司停止侵权，赔偿C公司经济损失150万元",
        relevant_laws=["《著作权法》第3条", "《著作权法》第54条", "《计算机软件保护条例》"],
        reference_value="明确了软件著作权侵权的认定标准和举证责任分配",
        keywords=["软件著作权", "代码抄袭", "实质性相似", "技术保护"]
    ),
    
    # 刑事咨询案例
    LegalCase(
        id="criminal-001",
        title="正当防卫与防卫过当界限案",
        category="刑事咨询",
        case_source="最高人民法院指导性案例",
        case_number="(2018)最高法刑申123号",
        judgment_date="2018-12-19",
        court="最高人民法院",
        case_summary="""于某与其母亲苏某因宅基地纠纷与邻居王某发生争执。王某先动手殴打苏某，于某见状上前制止，与王某发生肢体冲突。在冲突中，于某将王某推倒致其头部撞击地面，造成王某轻伤二级。检察机关以故意伤害罪提起公诉。""",
        judgment_points=[
            "为了使国家、公共利益、本人或他人的人身、财产和其他权利免受正在进行的不法侵害，而采取的制止不法侵害的行为，属于正当防卫",
            "正当防卫明显超过必要限度造成重大损害的，应当负刑事责任，但应当减轻或免除处罚",
            "判断是否'明显超过必要限度'，应当综合考虑不法侵害的性质、手段、强度、危害程度，以及防卫行为的性质、手段、强度、时机和造成的后果"
        ],
        judgment_result="法院认定于某的行为属于正当防卫，宣告无罪",
        relevant_laws=["《刑法》第20条", "《关于依法适用正当防卫制度的指导意见》"],
        reference_value="明确了正当防卫的认定标准和防卫限度的判断原则",
        keywords=["正当防卫", "防卫过当", "故意伤害", "无过当防卫"]
    ),
    
    LegalCase(
        id="criminal-002",
        title="帮助信息网络犯罪活动案",
        category="刑事咨询",
        case_source="最高人民法院典型案例",
        case_number="(2022)浙01刑终456号",
        judgment_date="2022-08-30",
        court="杭州市中级人民法院",
        case_summary="""何某明知他人可能利用信息网络实施犯罪，仍将自己的银行卡、手机卡出售给陌生人，获利3000元。后该银行卡被用于电信诈骗，涉案金额达200余万元。何某被公安机关抓获后，辩称其不知道对方具体用途。""",
        judgment_points=[
            "明知他人利用信息网络实施犯罪，为其提供互联网接入、服务器托管、网络存储、通讯传输等技术支持，或提供广告推广、支付结算等帮助，情节严重的，构成帮助信息网络犯罪活动罪",
            "'明知'包括确切知道和应当知道两种情形，可以根据行为人的认知能力、既往经历、交易对象、与信息网络犯罪行为人的关系等认定",
            "出售、出租银行卡、手机卡给他人使用，收取明显异常的费用，可以推定行为人应当知道他人可能用于犯罪"
        ],
        judgment_result="判决何某犯帮助信息网络犯罪活动罪，判处有期徒刑一年，缓刑一年六个月，并处罚金5000元",
        relevant_laws=["《刑法》第287条之二", "《关于办理电信网络诈骗等刑事案件适用法律若干问题的意见（二）》"],
        reference_value="明确了帮助信息网络犯罪活动罪中'明知'的认定标准和推定规则",
        keywords=["帮信罪", "帮助信息网络犯罪活动罪", "电信网络诈骗", "银行卡出租", "支付结算"]
    ),
    
    # 刑事咨询案例 - 盗窃
    LegalCase(
        id="criminal-003",
        title="多次盗窃入刑标准案",
        category="刑事咨询",
        case_source="地方典型案例",
        case_number="(2023)京0105刑初789号",
        judgment_date="2023-04-15",
        court="北京市朝阳区人民法院",
        case_summary="""冯某因生活困难，在一个月内先后三次在超市盗窃商品，总价值约800元。第一次盗窃价值200元的食品，第二次盗窃价值300元的生活用品，第三次盗窃价值300元的商品时被抓获。检察机关以盗窃罪提起公诉。""",
        judgment_points=[
            "盗窃公私财物，数额较大的，或多次盗窃、入户盗窃、携带凶器盗窃、扒窃的，构成盗窃罪",
            "'多次盗窃'是指两年内盗窃三次以上，不要求每次盗窃都达到数额较大的标准",
            "对于数额较小的多次盗窃，应当综合考虑行为人的主观恶性、社会危害性等因素量刑"
        ],
        judgment_result="判决冯某犯盗窃罪，判处拘役四个月，缓刑六个月，并处罚金1000元",
        relevant_laws=["《刑法》第264条", "《最高人民法院、最高人民检察院关于办理盗窃刑事案件适用法律若干问题的解释》"],
        reference_value="明确了多次盗窃的认定标准和量刑考量因素",
        keywords=["盗窃罪", "多次盗窃", "入刑标准", "量刑情节"]
    ),
    
    # 劳动纠纷 - 工伤认定
    LegalCase(
        id="labor-004",
        title="上下班途中交通事故工伤认定案",
        category="劳动纠纷",
        case_source="最高人民法院公报",
        case_number="(2022)沪01民终5678号",
        judgment_date="2022-09-20",
        court="上海市第一中级人民法院",
        case_summary="""陈某系某物流公司配送员，某日下班后骑电动车回家途中，与一辆小轿车发生碰撞，造成左腿骨折。交警认定小轿车司机负全责，陈某无责。公司认为陈某发生事故时已下班，不属于工作时间和工作场所，拒绝为其申请工伤认定。陈某自行向人社局申请工伤认定。""",
        judgment_points=[
            "在上下班途中，受到非本人主要责任的交通事故伤害的，应当认定为工伤",
            "'上下班途中'包括在合理时间内往返于工作地与住所地、经常居住地、单位宿舍的合理路线的途中",
            "工伤认定实行无过错责任原则，即使劳动者在事故中存在一般过失，也不影响工伤认定"
        ],
        judgment_result="人社局认定陈某所受伤害为工伤，公司不服提起行政诉讼，法院判决维持工伤认定决定",
        relevant_laws=["《工伤保险条例》第14条", "《最高人民法院关于审理工伤保险行政案件若干问题的规定》第6条"],
        reference_value="明确了上下班途中交通事故工伤认定的'合理时间、合理路线'标准",
        keywords=["工伤认定", "上下班途中", "交通事故", "无过错责任", "合理路线"]
    ),
    
    # 劳动纠纷 - 竞业限制
    LegalCase(
        id="labor-005",
        title="竞业限制违约金过高调整案",
        category="劳动纠纷",
        case_source="地方典型案例",
        case_number="(2023)粤03民终7890号",
        judgment_date="2023-06-15",
        court="深圳市中级人民法院",
        case_summary="""刘某原系某互联网公司高级技术总监，月薪5万元，与公司签订了竞业限制协议，约定离职后2年内不得从事同类业务，违约金为100万元。刘某离职后3个月入职竞争对手公司担任技术顾问。原公司起诉要求刘某支付违约金100万元并继续履行竞业限制义务。刘某主张违约金过高，请求法院调整。""",
        judgment_points=[
            "竞业限制的人员限于用人单位的高级管理人员、高级技术人员和其他负有保密义务的人员",
            "竞业限制期限不得超过二年，用人单位应当在竞业限制期限内按月给予劳动者经济补偿",
            "约定的违约金过分高于造成的损失的，人民法院可以根据用人单位的实际损失、劳动者的过错程度、竞业限制经济补偿的数额等因素予以适当调整"
        ],
        judgment_result="判决刘某继续履行竞业限制义务，违约金调整为30万元",
        relevant_laws=["《劳动合同法》第23条", "《劳动合同法》第24条", "《民法典》第585条"],
        reference_value="明确了竞业限制违约金过高时的司法调整标准和考量因素",
        keywords=["竞业限制", "违约金调整", "经济补偿", "高级管理人员"]
    ),
    
    # 婚姻家庭 - 彩礼返还
    LegalCase(
        id="marriage-003",
        title="未登记结婚彩礼返还案",
        category="婚姻家庭",
        case_source="最高人民法院婚姻家庭典型案例",
        case_number="(2023)豫01民终2345号",
        judgment_date="2023-02-14",
        court="郑州市中级人民法院",
        case_summary="""男方王某与女方李某经人介绍相识，按当地习俗举办婚礼并共同生活一年，王某给付彩礼18.8万元。双方未办理结婚登记手续。后因感情不和分居，王某起诉要求李某返还全部彩礼。李某主张双方已共同生活一年，彩礼不应返还或应部分返还。""",
        judgment_points=[
            "双方未办理结婚登记手续，当事人请求返还按照习俗给付的彩礼的，人民法院应当予以支持",
            "双方已共同生活的，应当根据共同生活时间、彩礼数额、是否生育子女、过错程度等因素，确定是否返还及返还比例",
            "彩礼返还并非全额返还，而应综合考虑各种因素酌情确定"
        ],
        judgment_result="判决李某返还彩礼10万元（返还比例约53%），综合考虑双方共同生活时间、彩礼用途及当地风俗",
        relevant_laws=["《最高人民法院关于适用〈民法典〉婚姻家庭编的解释（一）》第5条"],
        reference_value="明确了未登记结婚但已共同生活情况下彩礼返还的比例确定原则",
        keywords=["彩礼返还", "未登记结婚", "共同生活", "婚约财产"]
    ),
    
    # 婚姻家庭 - 夫妻共同债务
    LegalCase(
        id="marriage-004",
        title="婚姻关系存续期间个人举债认定案",
        category="婚姻家庭",
        case_source="最高人民法院公报",
        case_number="(2021)最高法民终1234号",
        judgment_date="2021-11-20",
        court="最高人民法院",
        case_summary="""赵某与钱某系夫妻关系。婚姻关系存续期间，赵某以个人名义向孙某借款200万元用于炒股，未告知钱某。后赵某投资失败无力偿还，孙某起诉要求赵某和钱某共同偿还。钱某主张对该借款不知情，且借款未用于家庭共同生活，不应认定为夫妻共同债务。""",
        judgment_points=[
            "夫妻一方在婚姻关系存续期间以个人名义超出家庭日常生活需要所负的债务，不属于夫妻共同债务",
            "债权人主张属于夫妻共同债务的，应当举证证明该债务用于夫妻共同生活、共同生产经营或者基于夫妻双方共同意思表示",
            "夫妻一方以个人名义举债用于赌博、炒股等高风险投资的，一般不认定为夫妻共同债务"
        ],
        judgment_result="判决该200万元债务为赵某个人债务，钱某不承担偿还责任",
        relevant_laws=["《民法典》第1064条", "《最高人民法院关于审理涉及夫妻债务纠纷案件适用法律有关问题的解释》"],
        reference_value="明确了超出家庭日常生活需要的大额举债的举证责任分配和认定标准",
        keywords=["夫妻共同债务", "个人举债", "举证责任", "家庭日常生活"]
    ),
    
    # 合同纠纷 - 保证责任
    LegalCase(
        id="contract-003",
        title="民间借贷保证人责任免除案",
        category="合同纠纷",
        case_source="地方典型案例",
        case_number="(2022)浙01民终4567号",
        judgment_date="2022-08-10",
        court="杭州市中级人民法院",
        case_summary="""张某向李某借款50万元，王某作为保证人在借条上签字，但未约定保证方式。借款到期后张某未还款，李某在借款到期后8个月才向王某主张保证责任。王某主张已超过保证期间，不应承担保证责任。""",
        judgment_points=[
            "当事人在保证合同中对保证方式没有约定或者约定不明确的，按照一般保证承担保证责任",
            "一般保证的保证人与债权人未约定保证期间的，保证期间为主债务履行期限届满之日起六个月",
            "债权人未在保证期间内对债务人提起诉讼或者申请仲裁的，保证人不再承担保证责任"
        ],
        judgment_result="判决王某免除保证责任，因李某未在6个月保证期间内主张权利",
        relevant_laws=["《民法典》第686条", "《民法典》第692条", "《民法典》第693条"],
        reference_value="明确了一般保证期间的起算和届满规则，以及债权人怠于主张权利的法律后果",
        keywords=["民间借贷", "保证责任", "保证期间", "一般保证", "责任免除"]
    ),
    
    # 合同纠纷 - 租赁
    LegalCase(
        id="contract-004",
        title="商铺租赁合同提前解除案",
        category="合同纠纷",
        case_source="地方典型案例",
        case_number="(2023)沪02民终3456号",
        judgment_date="2023-05-18",
        court="上海市第二中级人民法院",
        case_summary="""某餐饮公司与商场签订5年商铺租赁合同，约定月租金8万元，押金16万元。因商场周边道路施工导致客流量大幅下降，餐饮公司经营亏损，开业1年后提出解除合同。商场不同意，要求继续履行合同或赔偿剩余租期全部租金。""",
        judgment_points=[
            "当事人应当按照约定全面履行自己的义务，不得擅自变更或者解除合同",
            "情势变更原则：合同成立后，合同的基础条件发生了当事人在订立合同时无法预见的、不属于商业风险的重大变化，继续履行合同对于当事人一方明显不公平的，受不利影响的当事人可以请求人民法院变更或者解除合同",
            "违约方解除合同应当承担的违约责任包括赔偿损失，但赔偿范围不应超过违约方订立合同时预见到或应当预见到的因违约可能造成的损失"
        ],
        judgment_result="判决解除租赁合同，餐饮公司赔偿商场3个月租金24万元作为违约金，商场退还押金16万元",
        relevant_laws=["《民法典》第533条", "《民法典》第563条", "《民法典》第584条", "《民法典》第585条"],
        reference_value="明确了情势变更原则在商业租赁合同中的适用条件和违约解除的赔偿标准",
        keywords=["租赁合同", "情势变更", "提前解除", "违约金", "商业风险"]
    ),
    
    # 房产纠纷 - 延期交房
    LegalCase(
        id="property-002",
        title="商品房延期交房违约金案",
        category="房产纠纷",
        case_source="最高人民法院公报",
        case_number="(2022)最高法民终567号",
        judgment_date="2022-10-20",
        court="最高人民法院",
        case_summary="""王某与某开发商签订商品房买卖合同，约定2021年6月30日前交房，逾期交房按日支付已付房款万分之三的违约金。开发商因资金链断裂直至2022年3月才交房，逾期9个月。王某起诉要求支付违约金。开发商主张违约金过高，请求按同期银行贷款利率调整。""",
        judgment_points=[
            "出卖人应当按照约定的期限交付商品房，逾期交房的应当承担违约责任",
            "商品房买卖合同中约定的逾期交房违约金标准，原则上应当尊重当事人意思自治",
            "约定的违约金过分高于造成的损失的，当事人可以请求适当减少，但应当由违约方举证证明"
        ],
        judgment_result="判决开发商按合同约定标准支付违约金（已付房款×万分之三×逾期天数），驳回开发商调低违约金的请求",
        relevant_laws=["《民法典》第577条", "《民法典》第585条", "《最高人民法院关于审理商品房买卖合同纠纷案件适用法律若干问题的解释》"],
        reference_value="明确了商品房买卖合同中逾期交房违约金的认定标准和调整规则",
        keywords=["商品房买卖", "延期交房", "违约金", "格式条款", "举证责任"]
    ),
    
    # 房产纠纷 - 物业
    LegalCase(
        id="property-003",
        title="业主拒交物业费败诉案",
        category="房产纠纷",
        case_source="地方典型案例",
        case_number="(2023)京01民终1234号",
        judgment_date="2023-04-20",
        court="北京市第一中级人民法院",
        case_summary="""某小区业主赵某以物业服务不到位（楼道卫生差、电梯故障频繁、绿化养护不及时）为由，连续3年拒交物业费，累计欠费1.8万元。物业公司多次催缴无果后起诉。赵某主张物业公司服务不达标，应减免物业费。""",
        judgment_points=[
            "业主应当按照约定向物业服务人支付物业费，物业服务人已经按照约定和有关规定提供服务的，业主不得以未接受或者无需接受相关物业服务为由拒绝支付物业费",
            "物业服务存在瑕疵的，业主可以要求物业服务人承担继续履行、采取补救措施或者赔偿损失等违约责任，但一般不能直接拒交全部物业费",
            "业主对物业服务不满意应当通过正当途径（如向业委会反映、向主管部门投诉）解决，而非简单拒交物业费"
        ],
        judgment_result="判决赵某支付欠缴物业费1.8万元及滞纳金，同时判决物业公司限期整改电梯和绿化问题",
        relevant_laws=["《民法典》第944条", "《物业管理条例》"],
        reference_value="明确了业主拒交物业费的法律界限和物业服务瑕疵的救济途径",
        keywords=["物业费", "物业服务", "业主权利", "合同履行", "违约责任"]
    ),
    
    # 刑事咨询 - 电信诈骗
    LegalCase(
        id="criminal-004",
        title="电信诈骗数额认定与量刑案",
        category="刑事咨询",
        case_source="最高人民法院典型案例",
        case_number="(2022)浙刑终456号",
        judgment_date="2022-12-10",
        court="浙江省高级人民法院",
        case_summary="""黄某组织多人实施电信网络诈骗，通过冒充公检法人员拨打电话，骗取多名被害人共计86万元。其中，有3名被害人在诈骗团伙被抓获后才发现自己被骗并报案。黄某辩称该3笔共计20万元不应计入其诈骗数额。""",
        judgment_points=[
            "电信网络诈骗的数额以行为人实际骗取的数额计算，案发前已归还的数额应予扣除",
            "被害人发现被骗的时间不影响诈骗数额的认定，只要诈骗行为与财产损失之间存在因果关系即可",
            "诈骗数额50万元以上属于'数额特别巨大'，应处十年以上有期徒刑或者无期徒刑"
        ],
        judgment_result="判决黄某犯诈骗罪，判处有期徒刑十二年，并处罚金50万元，责令退赔被害人全部损失",
        relevant_laws=["《刑法》第266条", "《最高人民法院、最高人民检察院关于办理诈骗刑事案件具体应用法律若干问题的解释》"],
        reference_value="明确了电信网络诈骗数额认定的时间节点和共同犯罪中的责任承担",
        keywords=["电信诈骗", "数额认定", "量刑标准", "共同犯罪", "退赔"]
    ),
    
    # 刑事咨询 - 危险驾驶
    LegalCase(
        id="criminal-005",
        title="醉驾入刑与缓刑适用案",
        category="刑事咨询",
        case_source="地方典型案例",
        case_number="(2023)沪01刑终789号",
        judgment_date="2023-03-15",
        court="上海市第一中级人民法院",
        case_summary="""孙某在某餐厅聚餐后，驾驶私家车回家途中被交警查获。经检测，孙某血液酒精含量为142mg/100ml。孙某系初犯，认罪态度好，且未造成交通事故。孙某请求法院判处缓刑。检察机关认为孙某血液酒精含量超过140mg/100ml，原则上不适用缓刑。""",
        judgment_points=[
            "在道路上驾驶机动车，血液酒精含量达到80mg/100ml以上的，属于醉酒驾驶机动车，构成危险驾驶罪",
            "血液酒精含量是认定醉驾的主要依据，一般不考虑行为人的酒量大小和实际驾驶能力",
            "对于血液酒精含量在140mg/100ml以下的初犯，认罪悔罪态度好，未造成实际损害的，可以适用缓刑；超过140mg/100ml的，一般不适用缓刑"
        ],
        judgment_result="判决孙某犯危险驾驶罪，判处拘役二个月，并处罚金5000元，不适用缓刑",
        relevant_laws=["《刑法》第133条之一", "《最高人民法院、最高人民检察院、公安部关于办理醉酒驾驶机动车刑事案件适用法律若干问题的意见》"],
        reference_value="明确了醉驾案件中血液酒精含量与缓刑适用的关系",
        keywords=["危险驾驶罪", "醉驾", "血液酒精含量", "缓刑适用", "量刑情节"]
    ),
    
    # 行政法 - 行政处罚听证
    LegalCase(
        id="admin-001",
        title="行政处罚听证程序违法被撤销案",
        category="行政争议",
        case_source="最高人民法院行政审判典型案例",
        case_number="(2022)最高法行终1234号",
        judgment_date="2022-08-30",
        court="最高人民法院",
        case_summary="""某化工厂因超标排放污染物被生态环境局处以罚款100万元。化工厂在收到告知书后3日内提出听证申请。生态环境局以'案情简单、事实清楚'为由拒绝组织听证，直接作出处罚决定。化工厂不服，提起行政诉讼。""",
        judgment_points=[
            "行政机关作出责令停产停业、吊销许可证或者执照、较大数额罚款等行政处罚决定之前，应当告知当事人有要求举行听证的权利",
            "当事人要求听证的，行政机关应当组织听证，不得拒绝",
            "行政机关拒绝组织听证的，属于重大程序违法，行政处罚决定应予撤销"
        ],
        judgment_result="判决撤销生态环境局的行政处罚决定，责令其重新作出行政行为",
        relevant_laws=["《行政处罚法》第63条", "《行政处罚法》第64条", "《行政诉讼法》第70条"],
        reference_value="明确了行政处罚听证程序的法定性和行政机关拒绝听证的法律后果",
        keywords=["行政处罚", "听证程序", "程序违法", "撤销判决", "较大数额罚款"]
    ),
    
    # 知识产权 - 专利侵权
    LegalCase(
        id="ip-003",
        title="外观设计专利侵权判定案",
        category="知识产权",
        case_source="最高人民法院公报",
        case_number="(2022)最高法知民终567号",
        judgment_date="2022-11-15",
        court="最高人民法院知识产权法庭",
        case_summary="""A公司拥有一项手机外观设计专利，保护范围为手机背面摄像头模组的特定布局设计。B公司生产的某款手机采用了相似的摄像头模组布局，但在材质、颜色和整体比例上存在差异。A公司起诉B公司侵犯其外观设计专利权。""",
        judgment_points=[
            "外观设计专利权的保护范围以表示在图片或者照片中的该产品的外观设计为准",
            "判断外观设计是否相同或者近似，应当以一般消费者的知识水平和认知能力为标准，根据授权外观设计、被诉侵权设计的设计特征，以外观设计的整体视觉效果进行综合判断",
            "如果被诉侵权设计与授权外观设计在整体视觉效果上无差异或者无实质性差异，应当认定两者近似"
        ],
        judgment_result="判决B公司停止侵权并赔偿A公司经济损失80万元，认定两款手机摄像头模组布局在整体视觉效果上构成近似",
        relevant_laws=["《专利法》第64条", "《专利法》第71条", "《最高人民法院关于审理侵犯专利权纠纷案件应用法律若干问题的解释》"],
        reference_value="明确了外观设计专利侵权判定中'整体视觉效果'标准的具体适用",
        keywords=["外观设计专利", "专利侵权", "整体视觉效果", "近似判定", "赔偿数额"]
    )
]


class CaseLibrary:
    """案例库管理器"""
    
    # 数据文件路径
    DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "cases", "cases.json")
    
    def __init__(self, cases: List[LegalCase] = None):
        self.cases = cases or []
        self._build_index()
    
    def _build_index(self):
        """构建搜索索引"""
        self.case_by_id = {case.id: case for case in self.cases}
        self.cases_by_category = {}
        for case in self.cases:
            if case.category not in self.cases_by_category:
                self.cases_by_category[case.category] = []
            self.cases_by_category[case.category].append(case)
    
    @property
    def CATEGORIES(self) -> List[str]:
        """动态获取分类列表"""
        cats = sorted(set(case.category for case in self.cases))
        return ["全部"] + cats
    
    @classmethod
    def load_default_cases(cls) -> 'CaseLibrary':
        """加载预置案例（优先从磁盘加载）"""
        lib = cls()
        if os.path.exists(cls.DATA_FILE):
            lib.load_from_disk()
        else:
            lib.cases = DEFAULT_CASES.copy()
            lib._build_index()
            lib.save_to_disk()
        return lib
    
    def save_to_disk(self):
        """保存案例到 JSON 文件"""
        os.makedirs(os.path.dirname(self.DATA_FILE), exist_ok=True)
        data = [case.to_dict() for case in self.cases]
        with open(self.DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def load_from_disk(self):
        """从 JSON 文件加载案例"""
        with open(self.DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.cases = [LegalCase(**item) for item in data]
        self._build_index()
    
    def add_case(self, case: LegalCase) -> bool:
        """添加案例，ID 重复则覆盖"""
        if case.id in self.case_by_id:
            # 覆盖已有案例
            old_case = self.case_by_id[case.id]
            self.cases.remove(old_case)
            if old_case.category in self.cases_by_category:
                self.cases_by_category[old_case.category].remove(old_case)
        self.cases.append(case)
        self.case_by_id[case.id] = case
        if case.category not in self.cases_by_category:
            self.cases_by_category[case.category] = []
        self.cases_by_category[case.category].append(case)
        self.save_to_disk()
        return True
    
    def remove_case(self, case_id: str) -> bool:
        """删除案例"""
        if case_id not in self.case_by_id:
            return False
        case = self.case_by_id[case_id]
        self.cases.remove(case)
        del self.case_by_id[case_id]
        if case.category in self.cases_by_category:
            self.cases_by_category[case.category].remove(case)
        self.save_to_disk()
        return True
    
    def get_all_cases(self, category: str = None, limit: int = 100) -> List[LegalCase]:
        """获取案例列表"""
        if category and category != "全部":
            cases = self.cases_by_category.get(category, [])
        else:
            cases = self.cases
        return cases[:limit]
    
    def get_case_by_id(self, case_id: str) -> Optional[LegalCase]:
        """根据ID获取案例"""
        return self.case_by_id.get(case_id)
    
    def search_cases(self, query: str, category: str = None, limit: int = 10) -> List[Dict]:
        """
        搜索案例
        
        使用简单的关键词匹配
        """
        if not query:
            return []
        
        query_lower = query.lower()
        query_keywords = set(query_lower.split())
        
        results = []
        
        # 获取待搜索的案例列表
        if category and category != "全部":
            cases_to_search = self.cases_by_category.get(category, [])
        else:
            cases_to_search = self.cases
        
        for case in cases_to_search:
            # 计算匹配分数
            score = 0
            case_text = case.to_search_text().lower()
            
            # 标题匹配权重最高
            if query_lower in case.title.lower():
                score += 10
            
            # 关键词匹配
            for keyword in case.keywords:
                if keyword.lower() in query_lower:
                    score += 5
            
            # 全文关键词匹配
            for keyword in query_keywords:
                if keyword in case_text:
                    score += 1
            
            if score > 0:
                results.append({
                    "case": case,
                    "score": score
                })
        
        # 按分数排序
        results.sort(key=lambda x: x["score"], reverse=True)
        
        # 返回案例列表
        return [r["case"].to_dict() for r in results[:limit]]
    
    def get_categories(self) -> List[Dict[str, Any]]:
        """获取分类列表及每个分类的案例数量"""
        categories = [{"name": "全部", "count": len(self.cases)}]
        for cat in sorted(self.cases_by_category.keys()):
            categories.append({
                "name": cat,
                "count": len(self.cases_by_category.get(cat, []))
            })
        return categories
    
    def get_related_cases(self, keywords: List[str], exclude_id: str = None, limit: int = 5) -> List[Dict]:
        """根据关键词获取相关案例"""
        results = []
        
        for case in self.cases:
            if case.id == exclude_id:
                continue
            
            # 计算相关度
            score = 0
            for keyword in keywords:
                keyword_lower = keyword.lower()
                if keyword_lower in case.title.lower():
                    score += 3
                if keyword_lower in [k.lower() for k in case.keywords]:
                    score += 2
                if keyword_lower in case.category.lower():
                    score += 1
            
            if score > 0:
                results.append({
                    "case": case,
                    "score": score
                })
        
        results.sort(key=lambda x: x["score"], reverse=True)
        return [r["case"].to_dict() for r in results[:limit]]


# 全局案例库实例
case_library = CaseLibrary.load_default_cases()
