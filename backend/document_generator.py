"""
法律文书生成模块 - 专业版
支持：起诉状、答辩状、劳动仲裁申请书、强制执行申请书、上诉状等
基于专业律师文书模板设计
"""

import os
import re
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

from openai import OpenAI

from config import settings
from logger import get_logger

logger = get_logger("document_generator")


# ============ 专业文书模板定义 ============

DOCUMENT_TEMPLATES = {
    "民事起诉状": {
        "category": "民事诉讼",
        "description": "用于民事纠纷向法院提起诉讼",
        "required_fields": ["原告姓名", "被告姓名", "案由", "诉讼请求", "事实与理由", "证据清单"],
        "template": """民事起诉状

原告：{plaintiff_name}，{plaintiff_gender}，{plaintiff_ethnicity}，{plaintiff_birthdate}生，
      身份证号码：{plaintiff_id}，
      住址：{plaintiff_address}，
      联系电话：{plaintiff_phone}

被告：{defendant_name}，{defendant_gender}，{defendant_ethnicity}，{defendant_birthdate}生，
      身份证号码：{defendant_id}，
      住址：{defendant_address}，
      联系电话：{defendant_phone}

案由：{case_cause}

诉讼请求：
{claims}

事实与理由：
{facts_and_reasons}

证据清单：
{evidence}

此致
{court_name}

起诉人（签字/盖章）：{plaintiff_name}
{date}

附：
1. 本起诉状副本{copy_count}份；
2. 证据材料{evidence_count}份。
""",
        "prompt_template": """你是一位资深律师，请根据以下案情，提取关键信息并生成专业的民事起诉状。

【案情描述】
{case_description}

请仔细分析案情，提取以下信息并以JSON格式返回：
{{
    "plaintiff_name": "原告姓名（自然人）或名称（法人）",
    "plaintiff_gender": "性别：男/女（自然人就写，法人写'不适用'）",
    "plaintiff_ethnicity": "民族名称（仅一个字，如：汉、回、满。不要写'汉族'，只写'汉'）",
    "plaintiff_birthdate": "出生日期，格式：XXXX年XX月XX日",
    "plaintiff_id": "身份证号码或统一社会信用代码",
    "plaintiff_address": "详细住址或住所地",
    "plaintiff_phone": "联系电话",
    "defendant_name": "被告姓名或名称",
    "defendant_gender": "被告性别",
    "defendant_ethnicity": "被告民族（仅一个字，如：汉、回、满。不要写'汉族'，只写'汉'）",
    "defendant_birthdate": "被告出生日期",
    "defendant_id": "被告身份证号或统一社会信用代码",
    "defendant_address": "被告住址",
    "defendant_phone": "被告联系电话（如未知写'不详'）",
    "case_cause": "案由，使用规范法律术语，如：民间借贷纠纷、合同纠纷、侵权责任纠纷等",
    "claims": ["诉讼请求1", "诉讼请求2", "诉讼请求3"],
    "facts_and_reasons": "事实与理由部分，需要：1)详细叙述案件事实经过，按时间顺序；2)说明双方争议焦点；3)阐述法律依据和理由；4)总结合法性和合理性",
    "evidence": ["证据1：名称（证明目的）", "证据2：名称（证明目的）", "证据3：名称（证明目的）"],
    "court_name": "管辖法院名称，格式：XX省XX市XX区",
    "copy_count": "副本份数（仅写数字，如：1、2、3。不要写'2份'）",
    "evidence_count": "证据材料份数（仅写数字，如：1、2、3。不要写'3份'）"
}}

注意：
1. 如果某些信息未知，自然人写"不详"，法人可以省略
2. 诉讼请求要具体、明确、可执行，包含具体金额
3. 事实与理由要条理清晰，包含时间、地点、人物、事件经过、法律依据
4. 案由必须使用规范的法律术语
5. 证据清单要具体，写明证据名称和证明目的
6. 语言要正式、专业，符合法律文书规范
"""
    },
    
    "劳动仲裁申请书": {
        "category": "劳动争议",
        "description": "用于劳动争议向劳动仲裁委员会申请仲裁",
        "required_fields": ["申请人信息", "被申请人信息", "仲裁请求", "事实与理由"],
        "template": """劳动仲裁申请书

申请人：{applicant_name}，{applicant_gender}，{applicant_ethnicity}族，{applicant_birthdate}生
        身份证号码：{applicant_id}
        住址：{applicant_address}
        联系电话：{applicant_phone}

被申请人：{respondent_name}
          统一社会信用代码：{respondent_code}
          住所地：{respondent_address}
          法定代表人：{respondent_legal_person}
          职务：{respondent_position}
          联系电话：{respondent_phone}

仲裁请求：
{claims}

事实与理由：
{facts_and_reasons}

证据清单：
{evidence}

此致
{arbitration_committee}

申请人（签字/捺印）：{applicant_name}
{date}

附：
1. 本申请书副本{copy_count}份；
2. 证据材料{evidence_count}份；
3. 申请人身份证复印件{copy_count}份。
""",
        "prompt_template": """你是一位专业的劳动法律师，请根据以下劳动争议案情，提取关键信息并生成专业的劳动仲裁申请书。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "applicant_name": "申请人姓名",
    "applicant_gender": "性别",
    "applicant_ethnicity": "民族",
    "applicant_birthdate": "出生日期，格式：XXXX年XX月XX日",
    "applicant_id": "身份证号码",
    "applicant_address": "住址",
    "applicant_phone": "联系电话",
    "applicant_work_date": "入职日期",
    "applicant_position": "职位",
    "applicant_salary": "工资标准",
    "respondent_name": "被申请人（公司）全称",
    "respondent_code": "统一社会信用代码（如有）",
    "respondent_address": "公司注册地址或实际经营地址",
    "respondent_legal_person": "法定代表人姓名",
    "respondent_position": "法定代表人职务",
    "respondent_phone": "公司联系电话（如有）",
    "claims": ["仲裁请求1：如请求裁决被申请人支付拖欠工资人民币XXX元", "仲裁请求2：如请求裁决被申请人支付经济补偿金人民币XXX元", "仲裁请求3"],
    "facts_and_reasons": "事实与理由，需包含：1)入职时间、岗位、劳动合同签订情况；2)工资标准及发放情况；3)争议发生的具体经过；4)被申请人违法行为的具体表现；5)法律依据",
    "evidence": ["证据1：劳动合同（证明劳动关系及约定内容）", "证据2：工资条/银行流水（证明工资标准）", "证据3：考勤记录（证明出勤情况）", "其他证据"],
    "arbitration_committee": "劳动人事争议仲裁委员会名称，格式：XX市/区劳动人事争议仲裁委员会",
    "copy_count": "副本份数",
    "evidence_count": "证据材料份数"
}}

注意：
1. 仲裁请求可能包括：支付拖欠工资、支付经济补偿金、支付加班费、补缴社保、确认劳动关系等
2. 事实与理由要包含：入职时间、劳动合同签订情况、工资标准、争议发生经过、协商过程、法律依据
3. 证据通常包括：劳动合同、工资条、银行流水、考勤记录、社保缴纳记录、微信聊天记录等
4. 引用《劳动法》《劳动合同法》等相关法律规定
5. 语言正式、专业
"""
    },
    
    "离婚起诉状": {
        "category": "婚姻家庭",
        "description": "用于离婚诉讼",
        "required_fields": ["原告信息", "被告信息", "诉讼请求", "事实与理由"],
        "template": """民事起诉状（离婚）

原告：{plaintiff_name}，{plaintiff_gender}，{plaintiff_ethnicity}族，{plaintiff_birthdate}生
      身份证号码：{plaintiff_id}
      住址：{plaintiff_address}
      联系电话：{plaintiff_phone}

被告：{defendant_name}，{defendant_gender}，{defendant_ethnicity}族，{defendant_birthdate}生
      身份证号码：{defendant_id}
      住址：{defendant_address}
      联系电话：{defendant_phone}

案由：离婚纠纷

诉讼请求：
{claims}

事实与理由：
{facts_and_reasons}

夫妻共同财产清单：
{property_list}

此致
{court_name}人民法院

起诉人（签字/捺印）：{plaintiff_name}
{date}

附：
1. 本起诉状副本{copy_count}份；
2. 结婚证复印件{copy_count}份；
3. 身份证复印件{copy_count}份；
4. 子女出生证明{copy_count}份（如有）；
5. 财产证明材料{evidence_count}份。
""",
        "prompt_template": """你是一位专业的婚姻家事律师，请根据以下离婚案情，提取关键信息并生成专业的离婚起诉状。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "plaintiff_name": "原告姓名",
    "plaintiff_gender": "性别",
    "plaintiff_ethnicity": "民族",
    "plaintiff_birthdate": "出生日期",
    "plaintiff_id": "身份证号码",
    "plaintiff_address": "住址",
    "plaintiff_phone": "联系电话",
    "defendant_name": "被告姓名",
    "defendant_gender": "性别",
    "defendant_ethnicity": "民族",
    "defendant_birthdate": "出生日期",
    "defendant_id": "身份证号码",
    "defendant_address": "住址",
    "defendant_phone": "联系电话",
    "marriage_date": "结婚日期，格式：XXXX年XX月XX日",
    "marriage_registration": "结婚登记机关",
    "has_children": "是否有子女：是/否",
    "children_info": "子女信息：姓名、性别、出生日期",
    "claims": ["诉讼请求1：请求判决原告与被告离婚", "诉讼请求2：请求判决婚生子女由原告/被告抚养，对方每月支付抚养费XXX元", "诉讼请求3：请求依法分割夫妻共同财产", "诉讼请求4：请求判决被告承担本案诉讼费用"],
    "facts_and_reasons": "事实与理由，需包含：1)双方相识、结婚的时间和经过；2)婚后感情状况；3)导致感情破裂的具体事实（性格不合、家暴、婚外情、分居等）；4)子女抚养情况；5)协商情况",
    "property_list": ["财产1：房产地址、产权证号、购买时间、现值", "财产2：车辆品牌型号、车牌号、购买时间", "财产3：存款开户行、账号、金额", "其他财产"],
    "court_name": "管辖法院名称",
    "copy_count": "副本份数",
    "evidence_count": "财产证明材料份数"
}}

注意：
1. 诉讼请求通常包括：1)判决离婚；2)子女抚养权归属及抚养费；3)财产分割；4)诉讼费用承担
2. 感情破裂原因要具体，如：性格不合、家庭暴力、婚外情、分居满两年等
3. 涉及家暴的要提及报警记录、伤情鉴定等证据
4. 财产清单要详细列明房产、车辆、存款、股票等
5. 语言要正式、客观
"""
    },
    
    "借款纠纷起诉状": {
        "category": "债务纠纷",
        "description": "用于借款不还向法院起诉",
        "required_fields": ["原告信息", "被告信息", "借款事实", "诉讼请求"],
        "template": """民事起诉状（借款纠纷）

原告：{plaintiff_name}，{plaintiff_gender}，{plaintiff_ethnicity}，{plaintiff_birthdate}生
      身份证号码：{plaintiff_id}
      住址：{plaintiff_address}
      联系电话：{plaintiff_phone}

被告：{defendant_name}，{defendant_gender}，{defendant_ethnicity}，{defendant_birthdate}生
      身份证号码：{defendant_id}
      住址：{defendant_address}
      联系电话：{defendant_phone}

案由：民间借贷纠纷

诉讼请求：
{claims}

事实与理由：
{facts_and_reasons}

证据清单：
{evidence}

此致
{court_name}

起诉人（签字/盖章）：{plaintiff_name}
{date}

附：
1. 本起诉状副本{copy_count}份；
2. 证据材料{evidence_count}份。
""",
        "prompt_template": """你是一位专业的民商事律师，请根据以下借款纠纷案情，提取关键信息并生成专业的借款纠纷起诉状。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "plaintiff_name": "原告姓名（出借人）",
    "plaintiff_gender": "性别",
    "plaintiff_ethnicity": "民族",
    "plaintiff_birthdate": "出生日期",
    "plaintiff_id": "身份证号",
    "plaintiff_address": "住址",
    "plaintiff_phone": "联系电话",
    "defendant_name": "被告姓名（借款人）",
    "defendant_gender": "性别",
    "defendant_ethnicity": "民族",
    "defendant_birthdate": "出生日期",
    "defendant_id": "身份证号",
    "defendant_address": "住址",
    "defendant_phone": "联系电话（如未知写'不详'）",
    "loan_date": "借款日期，格式：XXXX年XX月XX日",
    "loan_amount": "借款金额（大写）",
    "loan_amount_num": "借款金额（小写数字）",
    "loan_purpose": "借款用途",
    "interest_rate": "约定利率（如有，如：年利率X%）",
    "repayment_date": "约定还款日期",
    "repayment_status": "还款情况",
    "overdue_days": "逾期天数（如已逾期）",
    "claims": ["诉讼请求1：请求判令被告偿还原告借款本金人民币XXX元", "诉讼请求2：请求判令被告支付借款利息人民币XXX元（自起息日起至实际清偿之日止，按约定利率计算）", "诉讼请求3：请求判令被告承担本案全部诉讼费用、保全费用"],
    "facts_and_reasons": "事实与理由，需包含：1)借款的时间、金额、用途、期限；2)借款交付方式（银行转账/现金）；3)借条/借款合同签订情况；4)还款情况及逾期事实；5)催讨经过；6)法律依据",
    "evidence": ["证据1：借条/借款合同（证明借贷关系及约定内容）", "证据2：银行转账凭证/收据（证明借款已实际交付）", "证据3：催款记录（证明催讨事实）", "证据4：被告还款记录（如有）"],
    "court_name": "管辖法院名称",
    "copy_count": "副本份数",
    "evidence_count": "证据材料份数"
}}

注意：
1. 诉讼请求通常包括：1)偿还借款本金；2)支付利息；3)承担诉讼费用
2. 利息计算要符合法律规定（不超过LPR的4倍）
3. 事实与理由要详细说明借款经过、交付方式、催讨情况
4. 证据通常包括：借条/借款合同、转账记录、聊天记录、催款记录等
5. 引用《民法典》合同编相关规定
"""
    },
    
    "强制执行申请书": {
        "category": "执行程序",
        "description": "用于判决生效后申请强制执行",
        "required_fields": ["申请人信息", "被执行人信息", "执行依据", "执行请求"],
        "template": """强制执行申请书

申请人：{applicant_name}，{applicant_gender}，{applicant_ethnicity}族，{applicant_birthdate}生
        身份证号码：{applicant_id}
        住址：{applicant_address}
        联系电话：{applicant_phone}

被执行人：{respondent_name}，{respondent_gender}，{respondent_ethnicity}族，{respondent_birthdate}生
          身份证号码：{respondent_id}
          住址：{respondent_address}
          联系电话：{respondent_phone}

执行依据：
{judgment_court}人民法院于{judgment_date}作出的（{case_number}）民事判决书/调解书/仲裁裁决书。

申请执行事项：
{claims}

事实与理由：
{facts_and_reasons}

被执行人财产线索：
{known_assets}

此致
{execution_court}人民法院

申请人（签字/盖章）：{applicant_name}
{date}

附：
1. 生效法律文书复印件{copy_count}份；
2. 申请人身份证明复印件{copy_count}份；
3. 被申请人财产线索材料{evidence_count}份。
""",
        "prompt_template": """你是一位专业的执行律师，请根据以下执行案情，提取关键信息并生成专业的强制执行申请书。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "applicant_name": "申请人姓名",
    "applicant_gender": "性别",
    "applicant_ethnicity": "民族",
    "applicant_birthdate": "出生日期",
    "applicant_id": "身份证号",
    "applicant_address": "住址",
    "applicant_phone": "联系电话",
    "respondent_name": "被执行人姓名",
    "respondent_gender": "性别",
    "respondent_ethnicity": "民族",
    "respondent_birthdate": "出生日期",
    "respondent_id": "身份证号",
    "respondent_address": "住址",
    "respondent_phone": "联系电话",
    "judgment_court": "作出生效判决的法院名称",
    "judgment_number": "判决书/调解书案号",
    "judgment_date": "判决/调解日期，格式：XXXX年XX月XX日",
    "effective_date": "生效日期",
    "case_number": "完整案号，格式：（XXXX）X民初字第XXX号",
    "judgment_content": "判决/调解主要内容",
    "performance_status": "履行情况：未履行/部分履行",
    "outstanding_amount": "未履行金额（大写和小写）",
    "claims": ["执行请求1：请求强制执行被申请人向申请人支付人民币XXX元", "执行请求2：请求强制执行被申请人支付迟延履行期间的债务利息", "执行请求3：请求强制执行被申请人承担本案执行费用"],
    "facts_and_reasons": "事实与理由，需包含：1)案件审理情况；2)判决/调解主要内容；3)生效时间；4)履行期限；5)被执行人拒不履行的事实；6)法律依据",
    "known_assets": ["财产线索1：房产地址、产权证号", "财产线索2：车辆品牌型号、车牌号", "财产线索3：银行账户开户行、账号", "其他财产线索"],
    "execution_court": "执行法院名称（通常为一审法院或被执行人财产所在地法院）",
    "copy_count": "副本份数",
    "evidence_count": "财产线索材料份数"
}}

注意：
1. 申请执行期限为两年，从法律文书规定履行期间的最后一日起计算
2. 执行请求要明确具体金额
3. 尽可能提供被执行人的财产线索（房产、车辆、银行账户等）
4. 引用《民事诉讼法》关于执行的规定
5. 说明迟延履行利息的计算方式
"""
    },
    
    "答辩状": {
        "category": "民事诉讼",
        "description": "用于被告对起诉进行答辩",
        "required_fields": ["答辩人信息", "被答辩人信息", "答辩意见", "事实与理由"],
        "template": """民事答辩状

答辩人：{defendant_name}，{defendant_gender}，{defendant_ethnicity}族，{defendant_birthdate}生
        身份证号码：{defendant_id}
        住址：{defendant_address}
        联系电话：{defendant_phone}

被答辩人（原告）：{plaintiff_name}，{plaintiff_gender}，{plaintiff_ethnicity}族

案由：{case_cause}纠纷一案，答辩人现提出答辩如下：

答辩意见：
{claims}

事实与理由：
{facts_and_reasons}

证据清单：
{evidence}

综上所述，{conclusion}

此致
{court_name}人民法院

答辩人（签字/盖章）：{defendant_name}
{date}

附：
1. 本答辩状副本{copy_count}份；
2. 证据材料{evidence_count}份。
""",
        "prompt_template": """你是一位专业的民事诉讼律师，请根据以下案情，生成专业的民事答辩状。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "defendant_name": "答辩人（被告）姓名",
    "defendant_gender": "性别",
    "defendant_ethnicity": "民族",
    "defendant_birthdate": "出生日期",
    "defendant_id": "身份证号",
    "defendant_address": "住址",
    "defendant_phone": "联系电话",
    "plaintiff_name": "被答辩人（原告）姓名",
    "plaintiff_gender": "原告性别",
    "plaintiff_ethnicity": "原告民族",
    "case_cause": "案由",
    "claims": ["答辩意见1：针对原告第一项诉讼请求的答辩", "答辩意见2：针对原告第二项诉讼请求的答辩"],
    "facts_and_reasons": "事实与理由，需包含：1)对原告诉称事实的承认或否认；2)补充说明对被告有利的事实；3)针对原告主张的反驳意见；4)支持答辩意见的法律依据；5)如有反诉，在此提出",
    "evidence": ["证据1：名称（证明目的）", "证据2：名称（证明目的）"],
    "conclusion": "结论性意见，如：恳请法院驳回原告的全部诉讼请求",
    "court_name": "受诉法院名称",
    "copy_count": "副本份数",
    "evidence_count": "证据材料份数"
}}

注意：
1. 答辩要针对原告的诉讼请求和事实理由逐条回应
2. 可以承认部分事实，否认部分事实，并提出自己的主张
3. 可以提出反诉（如有）
4. 要提供支持自己主张的证据线索
5. 引用相关法律法规支持答辩意见
6. 语言要有针对性、逻辑性强
"""
    },
    
    "上诉状": {
        "category": "上诉程序",
        "description": "用于对一审判决不服提起上诉",
        "required_fields": ["上诉人信息", "被上诉人信息", "上诉请求", "上诉理由"],
        "template": """民事上诉状

上诉人（原审{original_position}）：{appellant_name}，{appellant_gender}，{appellant_ethnicity}族，{appellant_birthdate}生
          身份证号码：{appellant_id}
          住址：{appellant_address}
          联系电话：{appellant_phone}

被上诉人（原审{original_position_other}）：{appellee_name}

上诉人因{case_cause}纠纷一案，不服{original_court}人民法院于{judgment_date}作出的（{case_number}）民事判决书，现提起上诉。

上诉请求：
{claims}

上诉理由：
{reasons}

综上所述，原审判决认定事实错误、适用法律不当，恳请二审法院依法撤销原判，改判支持上诉人的上诉请求。

此致
{appeal_court}人民法院

上诉人（签字/盖章）：{appellant_name}
{date}

附：
1. 本上诉状副本{copy_count}份；
2. 一审判决书复印件{copy_count}份；
3. 新证据材料{evidence_count}份（如有）。
""",
        "prompt_template": """你是一位专业的上诉审律师，请根据以下上诉案情，提取关键信息并生成专业的上诉状。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "appellant_name": "上诉人姓名",
    "appellant_gender": "性别",
    "appellant_ethnicity": "民族",
    "appellant_birthdate": "出生日期",
    "appellant_id": "身份证号",
    "appellant_address": "住址",
    "appellant_phone": "联系电话",
    "original_position": "原审地位：原告/被告/第三人",
    "appellee_name": "被上诉人姓名",
    "original_position_other": "被上诉人原审地位",
    "case_cause": "案由",
    "original_court": "原审法院名称",
    "judgment_date": "判决日期，格式：XXXX年XX月XX日",
    "case_number": "案号，格式：（XXXX）X民初字第XXX号",
    "claims": ["上诉请求1：请求撤销原审判决第X项", "上诉请求2：请求依法改判...", "上诉请求3：请求判令被上诉人承担本案一审、二审全部诉讼费用"],
    "reasons": "上诉理由，需分点阐述：1)原审判决认定事实错误（遗漏重要事实、认定事实与证据不符、证据采信不当等）；2)原审判决适用法律错误（引用法律条文不当、法律解释错误等）；3)原审程序违法（如有）",
    "appeal_court": "上诉法院名称（通常为原审法院的上一级法院）",
    "copy_count": "副本份数",
    "evidence_count": "新证据材料份数"
}}

注意：
1. 上诉期限为判决送达之日起15日内
2. 上诉理由要针对一审判决认定事实错误、适用法律错误或程序违法
3. 要有针对性地反驳一审判决的裁判理由
4. 引用《民事诉讼法》关于上诉的规定
5. 语言要有理有据、逻辑严密
"""
    },
    
    "再审申请书": {
        "category": "再审程序",
        "description": "用于对生效判决申请再审",
        "required_fields": ["申请人信息", "原审法院", "再审请求", "再审理由"],
        "template": """民事再审申请书

申请人（原审{original_position}）：{applicant_name}，{applicant_gender}，{applicant_ethnicity}族，{applicant_birthdate}生
        身份证号码：{applicant_id}
        住址：{applicant_address}
        联系电话：{applicant_phone}

被申请人（原审{original_position_other}）：{respondent_name}

申请人因{case_cause}纠纷一案，不服{original_court}人民法院于{judgment_date}作出的（{case_number}）民事判决书/裁定书，现申请再审。

再审请求：
{claims}

申请再审的法定事由：
{statutory_grounds}

事实与理由：
{reasons}

此致
{retrial_court}人民法院

申请人（签字/盖章）：{applicant_name}
{date}

附：
1. 本申请书副本{copy_count}份；
2. 原审判决书/裁定书复印件{copy_count}份；
3. 证据材料{evidence_count}份；
4. 申请人身份证明复印件{copy_count}份。
""",
        "prompt_template": """你是一位专业的审判监督律师，请根据以下再审案情，提取关键信息并生成专业的再审申请书。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "applicant_name": "申请人姓名",
    "applicant_gender": "性别",
    "applicant_ethnicity": "民族",
    "applicant_birthdate": "出生日期",
    "applicant_id": "身份证号",
    "applicant_address": "住址",
    "applicant_phone": "联系电话",
    "original_position": "原审地位：原告/被告/第三人",
    "respondent_name": "被申请人姓名",
    "original_position_other": "被申请人原审地位",
    "case_cause": "案由",
    "original_court": "原审法院名称",
    "judgment_date": "判决/裁定日期，格式：XXXX年XX月XX日",
    "case_number": "案号",
    "statutory_grounds": "符合再审的法定情形，如：有新的证据足以推翻原判决；原判决认定基本事实缺乏证据证明；原判决适用法律确有错误；审判组织不合法等",
    "claims": ["再审请求1：请求撤销原审判决/裁定", "再审请求2：请求对本案进行再审并依法改判...", "再审请求3：请求判令被申请人承担本案全部诉讼费用"],
    "reasons": "申请再审的具体理由，需详细阐述符合再审法定事由的具体事实和理由，说明原审裁判错误的具体内容及依据",
    "retrial_court": "受理再审申请的法院（作出生效裁判的法院或上一级法院）",
    "copy_count": "副本份数",
    "evidence_count": "证据材料份数"
}}

注意：
1. 申请再审期限为判决生效后六个月内
2. 再审法定情形包括：有新证据、原判决认定基本事实缺乏证据、适用法律错误、审判组织不合法等
3. 要明确指出原判决的错误之处
4. 引用《民事诉讼法》关于再审的规定
5. 语言要有理有据、针对性强
"""
    },
    
    "财产保全申请书": {
        "category": "民事诉讼",
        "description": "用于诉讼前或诉讼中申请财产保全",
        "required_fields": ["申请人信息", "被申请人信息", "保全请求", "保全理由"],
        "template": """财产保全申请书

申请人：{applicant_name}，{applicant_gender}，{applicant_ethnicity}族，{applicant_birthdate}生
        身份证号码：{applicant_id}
        住址：{applicant_address}
        联系电话：{applicant_phone}

被申请人：{respondent_name}，{respondent_gender}，{respondent_ethnicity}族，{respondent_birthdate}生
          身份证号码：{respondent_id}
          住址：{respondent_address}
          联系电话：{respondent_phone}

案由：{case_cause}纠纷

保全请求：
请求贵院依法查封/扣押/冻结被申请人价值人民币{preserve_amount}元的财产。

保全财产线索：
{property_clues}

事实与理由：
{facts_and_reasons}

担保方式：
{guarantee}

此致
{court_name}人民法院

申请人（签字/盖章）：{applicant_name}
{date}

附：
1. 起诉状/仲裁申请书复印件{copy_count}份（如已起诉）；
2. 保全财产线索材料{evidence_count}份；
3. 担保材料{guarantee_count}份；
4. 申请人身份证明复印件{copy_count}份。
""",
        "prompt_template": """你是一位专业的诉讼保全律师，请根据以下案情，提取关键信息并生成专业的财产保全申请书。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "applicant_name": "申请人姓名",
    "applicant_gender": "性别",
    "applicant_ethnicity": "民族",
    "applicant_birthdate": "出生日期",
    "applicant_id": "身份证号",
    "applicant_address": "住址",
    "applicant_phone": "联系电话",
    "respondent_name": "被申请人姓名",
    "respondent_gender": "性别",
    "respondent_ethnicity": "民族",
    "respondent_birthdate": "出生日期",
    "respondent_id": "身份证号",
    "respondent_address": "住址",
    "respondent_phone": "联系电话",
    "case_cause": "案由",
    "preserve_amount": "申请保全的金额（大写和小写）",
    "property_clues": ["财产线索1：银行账户开户行、账号、预计余额", "财产线索2：房产地址、产权证号、预估价值", "财产线索3：车辆品牌型号、车牌号、预估价值", "其他财产线索"],
    "facts_and_reasons": "事实与理由，需包含：1)案件基本情况（已起诉或即将起诉）；2)申请保全的必要性（被申请人可能转移财产的情形）；3)法律依据",
    "guarantee": "担保方式，如：申请人以名下的房产/车辆作为担保；或由担保人提供保证担保；或向法院缴纳保证金；或由保险公司出具保函担保",
    "court_name": "受理法院名称",
    "copy_count": "副本份数",
    "evidence_count": "保全财产线索材料份数",
    "guarantee_count": "担保材料份数"
}}

注意：
1. 财产保全可以在起诉前或起诉后申请
2. 诉前保全需要在采取保全措施后30日内起诉
3. 保全申请需要提供担保
4. 要说明被申请人可能转移、隐匿财产的风险
5. 引用《民事诉讼法》关于保全的规定
6. 尽可能提供详细的财产线索
"""
    },
    
    "行政复议申请书": {
        "category": "行政复议",
        "description": "用于对行政行为不服申请行政复议",
        "required_fields": ["申请人信息", "被申请人信息", "复议请求", "事实与理由"],
        "template": """行政复议申请书

申请人：{applicant_name}，{applicant_gender}，{applicant_ethnicity}族，{applicant_birthdate}生
        身份证号码：{applicant_id}
        住址：{applicant_address}
        联系电话：{applicant_phone}

被申请人：{respondent_name}
          地址：{respondent_address}
          法定代表人：{respondent_legal_person}
          职务：{respondent_position}

原行政行为：
行政行为名称：{administrative_act}
文号：{act_number}
作出日期：{act_date}
主要内容：{act_content}

复议请求：
{claims}

事实与理由：
{facts_and_reasons}

此致
{reconsideration_organ}
（被申请人的上一级主管部门或本级人民政府）

申请人（签字/盖章）：{applicant_name}
{date}

附：
1. 本申请书副本{copy_count}份；
2. 原行政决定书复印件{copy_count}份；
3. 证据材料{evidence_count}份；
4. 申请人身份证明复印件{copy_count}份。

【提示】行政复议申请期限为自知道该行政行为之日起六十日内。
""",
        "prompt_template": """你是一位专业的行政法律师，请根据以下行政争议案情，提取关键信息并生成专业的行政复议申请书。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "applicant_name": "申请人姓名（个人）或名称（单位）",
    "applicant_gender": "性别（个人）",
    "applicant_ethnicity": "民族（个人）",
    "applicant_birthdate": "出生日期（个人）",
    "applicant_id": "身份证号（个人）或统一社会信用代码（单位）",
    "applicant_address": "住址或住所地",
    "applicant_phone": "联系电话",
    "respondent_name": "被申请人（行政机关）全称",
    "respondent_address": "行政机关地址",
    "respondent_legal_person": "法定代表人",
    "respondent_position": "职务",
    "administrative_act": "具体行政行为名称，如：行政处罚决定、行政许可决定、行政强制决定等",
    "act_number": "行政决定文书编号",
    "act_date": "行政行为作出日期，格式：XXXX年XX月XX日",
    "act_content": "行政行为主要内容",
    "claims": ["复议请求1：请求撤销被申请人作出的XXX决定", "复议请求2（可选）：请求变更XXX决定", "复议请求3（可选）：请求确认XXX决定违法", "复议请求4（可选）：请求责令被申请人履行法定职责/重新作出行政行为", "复议请求5（可选）：请求赔偿因该行政行为造成的损失人民币XXX元"],
    "facts_and_reasons": "事实与理由，需分点阐述：1)案件事实经过（申请人何时、以何种方式知晓该行政行为，该行政行为对申请人权益的影响）；2)事实认定错误（被申请人在事实认定上存在的错误）；3)适用法律错误（被申请人在法律适用上存在的错误）；4)程序违法（如有）；5)超越职权或滥用职权（如有）",
    "reconsideration_organ": "复议机关名称（被申请人的上一级主管部门或本级人民政府）",
    "copy_count": "副本份数",
    "evidence_count": "证据材料份数"
}}

注意：
1. 申请复议期限为知道行政行为之日起60日内
2. 复议机关可以是作出机关的上一级机关或本级政府
3. 要具体说明行政行为的违法或不当之处
4. 复议期间一般不停止行政行为的执行
5. 引用《行政复议法》相关规定
6. 语言要有理有据、针对性强
"""
    },
    
    "管辖权异议申请书": {
        "category": "程序性文书",
        "description": "用于对案件管辖权提出异议",
        "required_fields": ["异议人信息", "异议请求", "异议理由"],
        "template": """管辖权异议申请书

异议人（{litigant_position}）：{applicant_name}，{applicant_gender}，{applicant_ethnicity}族，{applicant_birthdate}生
        身份证号码：{applicant_id}
        住址：{applicant_address}
        联系电话：{applicant_phone}

就{plaintiff_name}诉{defendant_name}{case_cause}纠纷一案（案号：{case_number}），异议人认为贵院对该案无管辖权，特提出异议。

异议请求：
{claims}

事实与理由：
{facts_and_reasons}

综上所述，本案应由{proper_court}人民法院管辖，请贵院依法将本案移送有管辖权的人民法院审理。

此致
{current_court}人民法院

异议人（签字/盖章）：{applicant_name}
{date}

附：
1. 本申请书副本{copy_count}份；
2. 证明管辖异议的相关证据材料{evidence_count}份；
3. 异议人身份证明复印件{copy_count}份。

【提示】管辖权异议应当在提交答辩状期间提出（收到起诉状副本之日起十五日内）。
""",
        "prompt_template": """你是一位专业的程序法律师，请根据以下案情，提取关键信息并生成专业的管辖权异议申请书。

【案情描述】
{case_description}

请提取以下信息并以JSON格式返回：
{{
    "applicant_name": "异议人姓名（通常是被告）",
    "applicant_gender": "性别",
    "applicant_ethnicity": "民族",
    "applicant_birthdate": "出生日期",
    "applicant_id": "身份证号",
    "applicant_address": "住址",
    "applicant_phone": "联系电话",
    "litigant_position": "异议人诉讼地位：原告/被告/第三人",
    "plaintiff_name": "原告姓名",
    "defendant_name": "被告姓名",
    "case_cause": "案由",
    "case_number": "案号，如：（XXXX）X民初字第XXX号",
    "claims": ["异议请求：请求贵院依法裁定将案件移送至有管辖权的XX人民法院审理"],
    "facts_and_reasons": "管辖权异议的具体理由，需分点阐述：1)级别管辖异议（如认为本案不应由贵院审理，应归上级或下级法院管辖）；2)地域管辖异议（被告住所地不在贵院辖区、合同履行地/侵权行为地不在贵院辖区、双方存在管辖协议等）；3)专属管辖异议（如涉及不动产纠纷、港口作业纠纷、继承纠纷等）；4)其他管辖异议理由",
    "proper_court": "有管辖权的法院名称",
    "current_court": "当前受理法院名称",
    "copy_count": "副本份数",
    "evidence_count": "证明管辖异议的相关证据材料份数"
}}

注意：
1. 管辖权异议应在提交答辩状期间提出（收到起诉状后15日内）
2. 异议理由可以是：被告住所地、合同履行地、侵权行为地、专属管辖、协议管辖等
3. 要提供支持异议主张的证据
4. 引用《民事诉讼法》关于管辖的规定
5. 语言要有理有据、针对性强
"""
    }
}


# ============ 文书生成器类 ============

class DocumentGenerator:
    """专业法律文书生成器"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.MOONSHOT_API_KEY
        self.client = None
        if self.api_key:
            self.client = OpenAI(
                api_key=self.api_key,
                base_url=settings.MOONSHOT_BASE_URL
            )
        else:
            logger.warning("未配置API Key，无法生成文书")
    
    def get_available_templates(self) -> List[Dict[str, str]]:
        """获取可用的文书模板列表"""
        templates = []
        for name, info in DOCUMENT_TEMPLATES.items():
            templates.append({
                "name": name,
                "category": info["category"],
                "description": info["description"],
                "required_fields": info["required_fields"]
            })
        return templates
    
    def generate(self, doc_type: str, case_description: str, 
                 additional_info: Dict = None) -> Dict[str, Any]:
        """
        生成法律文书
        
        Args:
            doc_type: 文书类型（如"民事起诉状"）
            case_description: 案情描述
            additional_info: 额外信息（如已知当事人信息等）
        
        Returns:
            生成的文书信息
        """
        if doc_type not in DOCUMENT_TEMPLATES:
            logger.error(f"不支持的文书类型: {doc_type}")
            raise ValueError(f"不支持的文书类型: {doc_type}。支持的类型: {list(DOCUMENT_TEMPLATES.keys())}")
        
        if not self.client:
            logger.error("未配置API Key，无法生成文书")
            raise ValueError("未配置API Key，无法生成文书")
        
        logger.info(f"开始生成文书: {doc_type}")
        template_info = DOCUMENT_TEMPLATES[doc_type]
        
        # 1. 使用大模型提取案情信息
        extracted_info = self._extract_case_info(doc_type, case_description, additional_info)
        
        # 1.5 规范化提取的信息（修复常见格式问题）
        extracted_info = self._normalize_info(extracted_info)
        
        # 2. 填充模板
        document_content = self._fill_template(doc_type, extracted_info)
        
        # 3. 生成摘要
        summary = self._generate_summary(doc_type, extracted_info)
        
        logger.info(f"文书生成完成: {doc_type}")
        
        return {
            "success": True,
            "doc_type": doc_type,
            "title": f"{doc_type}-{extracted_info.get('plaintiff_name') or extracted_info.get('applicant_name') or extracted_info.get('defendant_name') or '未命名'}-{datetime.now().strftime('%Y%m%d')}",
            "content": document_content,
            "case_info": extracted_info,
            "summary": summary,
            "generated_at": datetime.now().isoformat()
        }
    
    def _extract_case_info(self, doc_type: str, case_description: str, 
                          additional_info: Dict = None) -> Dict:
        """使用大模型从案情描述中提取结构化信息"""
        template_info = DOCUMENT_TEMPLATES[doc_type]
        prompt = template_info["prompt_template"].format(case_description=case_description)
        
        try:
            response = self.client.chat.completions.create(
                model=settings.MOONSHOT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一位资深的法律专业人士，精通各类法律文书的撰写。请从案情描述中提取准确、完整的信息，生成专业的法律文书内容。注意：1)信息提取要全面准确；2)法律术语要规范；3)内容要符合法律实务要求。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=4000
            )
            
            content = response.choices[0].message.content
            
            # 尝试解析JSON
            info = self._parse_json_content(content)
            
            # 合并额外信息
            if additional_info:
                info.update(additional_info)
            
            # 添加默认日期
            if 'date' not in info or not info['date']:
                info['date'] = datetime.now().strftime('%Y年%m月%d日')
            
            # 处理列表字段 - 转换为带序号的字符串
            list_fields = ['claims', 'evidence', 'known_assets', 'property_clues', 'property_list']
            for key in list_fields:
                if key in info:
                    if isinstance(info[key], list):
                        info[key] = '\n'.join([f'{i+1}. {item}' for i, item in enumerate(info[key]) if item])
                    elif not info[key]:
                        info[key] = "（待补充）"
            
            # 确保必填字段存在
            required_defaults = {
                'plaintiff_ethnicity': '汉',
                'defendant_ethnicity': '汉',
                'applicant_ethnicity': '汉',
                'respondent_ethnicity': '汉',
                'appellant_ethnicity': '汉',
                'appellee_ethnicity': '汉',
                'copy_count': '1',
                'evidence_count': '1',
                'guarantee_count': '1',
            }
            for key, default in required_defaults.items():
                if key not in info or not info[key]:
                    info[key] = default
            
            return info
            
        except Exception as e:
            logger.error(f"提取案情信息失败: {e}")
            # 返回基本信息
            return {
                "error": str(e),
                "case_description": case_description,
                "date": datetime.now().strftime('%Y年%m月%d日')
            }
    
    def _normalize_info(self, info: Dict) -> Dict:
        """规范化提取的信息，修复常见格式问题"""
        if not isinstance(info, dict):
            return info
        
        # 1. 修复民族字段：去掉末尾的"族"字（模板中已包含"族"）
        ethnicity_fields = [
            'plaintiff_ethnicity', 'defendant_ethnicity', 'applicant_ethnicity',
            'respondent_ethnicity', 'appellant_ethnicity', 'appellee_ethnicity'
        ]
        for field in ethnicity_fields:
            if field in info and isinstance(info[field], str):
                val = info[field].strip()
                if val.endswith('族') and len(val) > 1:
                    info[field] = val[:-1]
                elif val in ('', '未提供', '不详', '不适用'):
                    info[field] = '汉'
        
        # 2. 修复份数字段：去掉末尾的"份"字（模板中已包含"份"）
        count_fields = ['copy_count', 'evidence_count', 'guarantee_count']
        for field in count_fields:
            if field in info and isinstance(info[field], str):
                val = info[field].strip()
                # 去掉末尾的"份"字
                while val.endswith('份'):
                    val = val[:-1]
                # 去掉"本"、"申请书"等前缀，只保留数字
                val = re.sub(r'^[^\d]*', '', val)
                # 如果为空，设为默认值
                if not val or not val.strip():
                    val = '1'
                info[field] = val.strip()
            elif field in info and isinstance(info[field], int):
                info[field] = str(info[field])
        
        # 3. 清理列表字段中的多余序号
        list_fields = ['claims', 'evidence', 'known_assets', 'property_clues', 'property_list']
        for field in list_fields:
            if field in info and isinstance(info[field], str):
                # 去除空行，统一格式
                lines = [line.strip() for line in info[field].split('\n') if line.strip()]
                # 如果每行都以数字开头如 "1. xxx"，保持原样；否则重新编号
                cleaned = []
                for line in lines:
                    # 去除可能存在的多余序号前缀
                    line = re.sub(r'^(\d+[\.、])\s*\1\s*', r'\1 ', line)
                    cleaned.append(line)
                info[field] = '\n'.join(cleaned)
        
        # 4. 清理连续标点
        text_fields = ['facts_and_reasons', 'claims', 'evidence', 'reasons']
        for field in text_fields:
            if field in info and isinstance(info[field], str):
                info[field] = re.sub(r'，，+', '，', info[field])
                info[field] = re.sub(r'。。+', '。', info[field])
                info[field] = re.sub(r'；；+', '；', info[field])
        
        # 5. 确保日期字段存在
        if 'date' not in info or not info['date']:
            info['date'] = datetime.now().strftime('%Y年%m月%d日')
        
        return info
    
    def _parse_json_content(self, content: str) -> Dict:
        """解析LLM返回的JSON内容（增强版，支持多种格式）"""
        if not content or not content.strip():
            raise ValueError("模型返回内容为空")
        
        content = content.strip()
        
        # 策略1: 直接解析
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # 策略2: 从Markdown代码块中提取
        json_match = re.search(r'```(?:json)?\s*({[\s\S]*?})\s*```', content)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 策略3: 尝试找到最外层的JSON对象
        # 使用平衡括号算法找到最外层的大括号
        start = content.find('{')
        if start != -1:
            depth = 0
            end = -1
            for i, ch in enumerate(content[start:], start):
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
            if end > start:
                try:
                    return json.loads(content[start:end])
                except json.JSONDecodeError:
                    pass
        
        # 策略4: 尝试修复常见JSON错误后解析
        # 4.1 修复中文引号
        fixed = content.replace('"', '"').replace('"', '"').replace(''', "'").replace(''', "'")
        # 4.2 尝试提取并修复
        start = fixed.find('{')
        end = fixed.rfind('}')
        if start != -1 and end != -1 and end > start:
            fixed_json = fixed[start:end+1]
            # 修复缺少逗号的情况：}{ 之间缺少逗号
            fixed_json = re.sub(r'(\}[\s\S]*?)(\{)', r'\1,\2', fixed_json)
            # 修复 trailing comma
            fixed_json = re.sub(r',(\s*[}\]])', r'\1', fixed_json)
            try:
                return json.loads(fixed_json)
            except json.JSONDecodeError:
                pass
        
        # 策略5: 如果还是失败，尝试用正则提取关键字段
        logger.warning("JSON解析失败，尝试正则提取关键字段")
        return self._extract_fields_by_regex(content)
    
    def _extract_fields_by_regex(self, content: str) -> Dict:
        """当JSON解析完全失败时，用正则从文本中提取关键字段"""
        result = {"date": datetime.now().strftime('%Y年%m月%d日')}
        
        # 提取常见字段
        patterns = {
            "plaintiff_name": r'["\']?plaintiff_name["\']?\s*[:：]\s*["\']?([^"\'\n,，}]+)',
            "defendant_name": r'["\']?defendant_name["\']?\s*[:：]\s*["\']?([^"\'\n,，}]+)',
            "applicant_name": r'["\']?applicant_name["\']?\s*[:：]\s*["\']?([^"\'\n,，}]+)',
            "respondent_name": r'["\']?respondent_name["\']?\s*[:：]\s*["\']?([^"\'\n,，}]+)',
            "appellant_name": r'["\']?appellant_name["\']?\s*[:：]\s*["\']?([^"\'\n,，}]+)',
            "case_cause": r'["\']?case_cause["\']?\s*[:：]\s*["\']?([^"\'\n,，}]+)',
            "court_name": r'["\']?court_name["\']?\s*[:：]\s*["\']?([^"\'\n,，}]+)',
        }
        
        for field, pattern in patterns.items():
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                result[field] = match.group(1).strip().rstrip('"').rstrip("'")
        
        # 尝试提取claims和evidence列表
        claims_match = re.search(r'["\']?claims["\']?\s*[:：]\s*\[(.*?)\]', content, re.DOTALL)
        if claims_match:
            claims_text = claims_match.group(1)
            claims = re.findall(r'["\']([^"\']+)["\']', claims_text)
            if claims:
                result['claims'] = '\n'.join([f'{i+1}. {c}' for i, c in enumerate(claims)])
        
        evidence_match = re.search(r'["\']?evidence["\']?\s*[:：]\s*\[(.*?)\]', content, re.DOTALL)
        if evidence_match:
            evidence_text = evidence_match.group(1)
            evidences = re.findall(r'["\']([^"\']+)["\']', evidence_text)
            if evidences:
                result['evidence'] = '\n'.join([f'{i+1}. {e}' for i, e in enumerate(evidences)])
        
        # 提取 facts_and_reasons
        facts_match = re.search(r'["\']?facts_and_reasons["\']?\s*[:：]\s*["\']([^"\']+)["\']', content, re.DOTALL)
        if facts_match:
            result['facts_and_reasons'] = facts_match.group(1).strip()
        
        logger.info(f"正则提取到 {len(result)} 个字段")
        return result
    
    def _fill_template(self, doc_type: str, info: Dict) -> str:
        """填充文书模板"""
        template = DOCUMENT_TEMPLATES[doc_type]["template"]
        
        # 递归填充，处理缺失字段
        max_iterations = 50  # 防止无限递归
        iteration = 0
        
        while iteration < max_iterations:
            try:
                content = template.format(**info)
                return content.strip()
            except KeyError as e:
                missing_key = str(e).strip("'")
                # 为缺失字段提供合理的默认值
                info[missing_key] = self._get_default_value(missing_key)
                iteration += 1
            except Exception as e:
                logger.error(f"填充模板时发生错误: {e}")
                return template
        
        logger.warning("填充模板达到最大迭代次数，可能存在循环依赖")
        return template
    
    def _get_default_value(self, key: str) -> str:
        """根据字段名获取默认值"""
        defaults = {
            'plaintiff_name': '（原告姓名）',
            'plaintiff_gender': '（性别）',
            'plaintiff_ethnicity': '汉',
            'plaintiff_birthdate': '（出生日期）',
            'plaintiff_id': '（身份证号）',
            'plaintiff_address': '（住址）',
            'plaintiff_phone': '（联系电话）',
            'defendant_name': '（被告姓名）',
            'defendant_gender': '（性别）',
            'defendant_ethnicity': '汉',
            'defendant_birthdate': '（出生日期）',
            'defendant_id': '（身份证号）',
            'defendant_address': '（住址）',
            'defendant_phone': '不详',
            'applicant_name': '（申请人姓名）',
            'applicant_gender': '（性别）',
            'applicant_ethnicity': '汉',
            'applicant_birthdate': '（出生日期）',
            'applicant_id': '（身份证号）',
            'applicant_address': '（住址）',
            'applicant_phone': '（联系电话）',
            'respondent_name': '（被申请人姓名）',
            'respondent_gender': '（性别）',
            'respondent_ethnicity': '汉',
            'respondent_birthdate': '（出生日期）',
            'respondent_id': '（身份证号）',
            'respondent_address': '（住址）',
            'respondent_phone': '不详',
            'appellant_name': '（上诉人姓名）',
            'appellant_gender': '（性别）',
            'appellant_ethnicity': '汉',
            'appellant_birthdate': '（出生日期）',
            'appellant_id': '（身份证号）',
            'appellant_address': '（住址）',
            'appellant_phone': '（联系电话）',
            'appellee_name': '（被上诉人姓名）',
            'case_cause': '（案由）',
            'claims': '（诉讼请求/仲裁请求/申请事项）',
            'facts_and_reasons': '（事实与理由）',
            'evidence': '（证据清单）',
            'court_name': '（管辖法院）',
            'copy_count': '1',
            'evidence_count': '1',
            'guarantee_count': '1',
            'date': datetime.now().strftime('%Y年%m月%d日'),
            'respondent_code': '（统一社会信用代码）',
            'respondent_legal_person': '（法定代表人）',
            'respondent_position': '（职务）',
            'arbitration_committee': '（劳动人事争议仲裁委员会）',
            'marriage_date': '（结婚日期）',
            'marriage_registration': '（结婚登记机关）',
            'has_children': '是',
            'children_info': '（子女信息）',
            'property_info': '（共同财产情况）',
            'property_list': '（财产清单）',
            'loan_date': '（借款日期）',
            'loan_amount': '（借款金额）',
            'loan_amount_num': '（金额小写）',
            'loan_purpose': '（借款用途）',
            'interest_rate': '（利率）',
            'repayment_date': '（还款日期）',
            'repayment_status': '（还款情况）',
            'overdue_days': '（逾期天数）',
            'judgment_court': '（判决法院）',
            'judgment_number': '（判决书编号）',
            'judgment_date': '（判决日期）',
            'effective_date': '（生效日期）',
            'case_number': '（案号）',
            'judgment_content': '（判决内容）',
            'performance_status': '未履行',
            'outstanding_amount': '（未履行金额）',
            'known_assets': '（财产线索）',
            'execution_court': '（执行法院）',
            'plaintiff_claims': '（原告起诉要点）',
            'conclusion': '综上所述，恳请法院依法裁判。',
            'original_position': '（原审地位）',
            'original_position_other': '（对方原审地位）',
            'original_court': '（原审法院）',
            'appeal_court': '（上诉法院）',
            'reasons': '（上诉理由/再审理由）',
            'statutory_grounds': '（法定事由）',
            'retrial_court': '（受理法院）',
            'preserve_amount': '（保全金额）',
            'property_clues': '（财产线索）',
            'guarantee': '（担保方式）',
            'administrative_act': '（行政行为名称）',
            'act_number': '（文号）',
            'act_date': '（作出日期）',
            'act_content': '（主要内容）',
            'reconsideration_organ': '（复议机关）',
            'litigant_position': '被告',
            'current_court': '（当前法院）',
            'proper_court': '（有管辖权的法院）',
        }
        return defaults.get(key, f'（{key}）')
    
    def _generate_summary(self, doc_type: str, info: Dict) -> str:
        """生成文书摘要"""
        summaries = []
        
        # 原告/申请人信息
        if 'plaintiff_name' in info and info['plaintiff_name']:
            summaries.append(f"原告：{info['plaintiff_name']}")
        if 'applicant_name' in info and info['applicant_name']:
            summaries.append(f"申请人：{info['applicant_name']}")
        if 'appellant_name' in info and info['appellant_name']:
            summaries.append(f"上诉人：{info['appellant_name']}")
        if 'defendant_name' in info and info['defendant_name']:
            summaries.append(f"被告：{info['defendant_name']}")
        if 'respondent_name' in info and info['respondent_name']:
            summaries.append(f"被申请人：{info['respondent_name']}")
        if 'appellee_name' in info and info['appellee_name']:
            summaries.append(f"被上诉人：{info['appellee_name']}")
        
        # 案由
        if 'case_cause' in info and info['case_cause']:
            summaries.append(f"案由：{info['case_cause']}")
        
        return '，'.join(summaries) if summaries else "文书摘要"
    
    def preview(self, doc_type: str, case_info: Dict) -> str:
        """
        预览文书（使用已有的案情信息）
        
        Args:
            doc_type: 文书类型
            case_info: 案情信息（已提取的结构化数据）
        
        Returns:
            文书内容
        """
        if doc_type not in DOCUMENT_TEMPLATES:
            raise ValueError(f"不支持的文书类型: {doc_type}")
        
        # 确保日期存在
        if 'date' not in case_info or not case_info['date']:
            case_info['date'] = datetime.now().strftime('%Y年%m月%d日')
        
        return self._fill_template(doc_type, case_info)


# 便捷函数
def generate_document(doc_type: str, case_description: str, 
                     api_key: str = None, additional_info: Dict = None) -> Dict:
    """便捷函数：生成法律文书"""
    generator = DocumentGenerator(api_key)
    return generator.generate(doc_type, case_description, additional_info)


def get_document_templates() -> List[Dict[str, str]]:
    """便捷函数：获取可用模板"""
    generator = DocumentGenerator()
    return generator.get_available_templates()
