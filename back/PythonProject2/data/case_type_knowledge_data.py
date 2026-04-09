"""
案由知识库数据
包含常见案由的法律要件、证据要求、举证责任等信息
"""

# 民间借贷纠纷知识库
CIVIL_LENDING_DISPUTE = {
    "case_type": "民间借贷纠纷",
    "case_category": "民事 > 合同纠纷 > 民间借贷纠纷",
    "keywords": "借款,借钱,借贷,欠款,还款,利息,借条,欠条,借据",
    "legal_provisions": [
        "《民法典》第667条：借款合同是借款人向贷款人借款，到期返还借款并支付利息的合同",
        "《民法典》第668条：借款合同应当采用书面形式，但是自然人之间借款另有约定的除外",
        "《民法典》第680条：禁止高利放贷，借款的利率不得违反国家有关规定",
        "《最高人民法院关于审理民间借贷案件适用法律若干问题的规定》"
    ],
    "legal_elements": [
        {
            "name": "借款合意",
            "is_required": True,
            "description": "证明双方存在借款的意思表示",
            "keywords": ["借款", "借钱", "借条", "借据", "欠条", "借款合同"],
            "evidence_types": ["借条", "借款合同", "微信聊天记录", "短信记录", "录音"],
            "proof_strength_ranking": ["借条（原件）", "借款合同", "微信聊天记录", "证人证言"]
        },
        {
            "name": "款项交付",
            "is_required": True,
            "description": "证明出借人已将款项交付给借款人",
            "keywords": ["转账", "汇款", "支付", "交付", "收到", "到账"],
            "evidence_types": ["银行转账记录", "现金收条", "第三方支付记录", "ATM凭条"],
            "proof_strength_ranking": ["银行转账记录", "现金收条", "第三方见证"]
        },
        {
            "name": "还款义务",
            "is_required": True,
            "description": "证明借款人负有还款义务",
            "keywords": ["还款", "归还", "偿还", "到期", "期限"],
            "evidence_types": ["借条约定", "借款合同"],
            "proof_strength_ranking": ["借条约定", "借款合同"]
        },
        {
            "name": "催款事实",
            "is_required": False,
            "description": "证明出借人已向借款人催收借款",
            "keywords": ["催款", "催收", "要求还款", "提醒", "催告"],
            "evidence_types": ["催款函", "催款短信", "催款录音", "微信聊天记录"],
            "proof_strength_ranking": ["催款函（邮寄凭证）", "催款短信", "催款录音"]
        }
    ],
    "burden_of_proof": {
        "plaintiff": ["证明借款合意", "证明款项交付"],
        "defendant": ["证明已还款", "证明借款不存在", "证明借款已过诉讼时效"]
    },
    "typical_cases": [
        {
            "case_number": "（2023）京0108民初12345号",
            "summary": "原告提供借条和转账记录，被告未能证明已还款，法院判决支持原告诉讼请求",
            "key_evidence": ["借条（原件）", "银行转账记录"]
        }
    ],
    "version": "1.0"
}

# 买卖合同纠纷知识库
SALES_CONTRACT_DISPUTE = {
    "case_type": "买卖合同纠纷",
    "case_category": "民事 > 合同纠纷 > 买卖合同纠纷",
    "keywords": "买卖,购买,销售,货物,交付,付款,质量,违约",
    "legal_provisions": [
        "《民法典》第595条：买卖合同是出卖人转移标的物的所有权于买受人，买受人支付价款的合同",
        "《民法典》第610条：因标的物不符合质量要求，致使不能实现合同目的的，买受人可以拒绝接受标的物或者解除合同",
        "《民法典》第612条：出卖人就交付的标的物，负有保证第三人对该标的物不享有任何权利的义务"
    ],
    "legal_elements": [
        {
            "name": "合同成立",
            "is_required": True,
            "description": "证明双方存在买卖合同关系",
            "keywords": ["合同", "订单", "协议", "购买", "销售"],
            "evidence_types": ["买卖合同", "订单", "发票", "收据"],
            "proof_strength_ranking": ["买卖合同（原件）", "订单", "发票"]
        },
        {
            "name": "标的物交付",
            "is_required": True,
            "description": "证明出卖人已交付标的物",
            "keywords": ["交付", "发货", "收货", "签收"],
            "evidence_types": ["发货单", "签收单", "物流单据"],
            "proof_strength_ranking": ["签收单", "物流单据", "发货单"]
        },
        {
            "name": "价款支付",
            "is_required": True,
            "description": "证明买受人已支付或应支付价款",
            "keywords": ["付款", "支付", "价款", "货款"],
            "evidence_types": ["转账记录", "发票", "收据"],
            "proof_strength_ranking": ["转账记录", "发票", "收据"]
        },
        {
            "name": "质量问题",
            "is_required": False,
            "description": "证明标的物存在质量问题",
            "keywords": ["质量", "瑕疵", "缺陷", "不合格"],
            "evidence_types": ["质检报告", "照片", "视频", "鉴定意见"],
            "proof_strength_ranking": ["质检报告", "鉴定意见", "照片视频"]
        }
    ],
    "burden_of_proof": {
        "plaintiff": ["证明合同成立", "证明已履行义务", "证明对方违约"],
        "defendant": ["证明已履行义务", "证明不存在违约", "证明免责事由"]
    },
    "typical_cases": [],
    "version": "1.0"
}

# 租赁合同纠纷知识库
LEASE_CONTRACT_DISPUTE = {
    "case_type": "租赁合同纠纷",
    "case_category": "民事 > 合同纠纷 > 租赁合同纠纷",
    "keywords": "租赁,出租,承租,房租,租金,押金,租期,违约",
    "legal_provisions": [
        "《民法典》第703条：租赁合同是出租人将租赁物交付承租人使用、收益，承租人支付租金的合同",
        "《民法典》第707条：租赁期限六个月以上的，应当采用书面形式",
        "《民法典》第722条：承租人无正当理由未支付或者迟延支付租金的，出租人可以请求承租人在合理期限内支付"
    ],
    "legal_elements": [
        {
            "name": "租赁合同成立",
            "is_required": True,
            "description": "证明双方存在租赁合同关系",
            "keywords": ["租赁合同", "租房", "出租", "承租"],
            "evidence_types": ["租赁合同", "租房协议"],
            "proof_strength_ranking": ["租赁合同（原件）", "租房协议"]
        },
        {
            "name": "租赁物交付",
            "is_required": True,
            "description": "证明出租人已交付租赁物",
            "keywords": ["交付", "交房", "入住", "钥匙"],
            "evidence_types": ["交接清单", "照片", "入住记录"],
            "proof_strength_ranking": ["交接清单", "照片", "证人证言"]
        },
        {
            "name": "租金支付",
            "is_required": True,
            "description": "证明承租人已支付或应支付租金",
            "keywords": ["租金", "房租", "支付", "付款"],
            "evidence_types": ["转账记录", "收据", "微信支付记录"],
            "proof_strength_ranking": ["转账记录", "收据", "微信支付记录"]
        },
        {
            "name": "违约事实",
            "is_required": False,
            "description": "证明一方存在违约行为",
            "keywords": ["违约", "逾期", "拖欠", "损坏"],
            "evidence_types": ["催款通知", "照片", "视频", "证人证言"],
            "proof_strength_ranking": ["催款通知", "照片视频", "证人证言"]
        }
    ],
    "burden_of_proof": {
        "plaintiff": ["证明租赁合同成立", "证明已履行义务", "证明对方违约"],
        "defendant": ["证明已履行义务", "证明不存在违约"]
    },
    "typical_cases": [],
    "version": "1.0"
}

# 劳动争议知识库
LABOR_DISPUTE = {
    "case_type": "劳动争议",
    "case_category": "民事 > 劳动争议 > 劳动合同纠纷",
    "keywords": "劳动,工资,加班,解除,辞退,赔偿,社保,工伤",
    "legal_provisions": [
        "《劳动合同法》第3条：订立劳动合同，应当遵循合法、公平、平等自愿、协商一致、诚实信用的原则",
        "《劳动合同法》第10条：建立劳动关系，应当订立书面劳动合同",
        "《劳动合同法》第47条：经济补偿按劳动者在本单位工作的年限，每满一年支付一个月工资的标准向劳动者支付"
    ],
    "legal_elements": [
        {
            "name": "劳动关系存在",
            "is_required": True,
            "description": "证明双方存在劳动关系",
            "keywords": ["劳动合同", "工作", "雇佣", "入职"],
            "evidence_types": ["劳动合同", "工资条", "社保记录", "考勤记录"],
            "proof_strength_ranking": ["劳动合同", "社保记录", "工资条"]
        },
        {
            "name": "工资支付",
            "is_required": True,
            "description": "证明用人单位应支付工资",
            "keywords": ["工资", "薪酬", "报酬", "拖欠"],
            "evidence_types": ["工资条", "银行流水", "劳动合同"],
            "proof_strength_ranking": ["工资条", "银行流水", "劳动合同"]
        },
        {
            "name": "解除劳动关系",
            "is_required": False,
            "description": "证明劳动关系已解除及解除原因",
            "keywords": ["解除", "辞退", "离职", "终止"],
            "evidence_types": ["解除通知", "离职证明", "辞职信"],
            "proof_strength_ranking": ["解除通知", "离职证明", "辞职信"]
        },
        {
            "name": "违法解除",
            "is_required": False,
            "description": "证明用人单位违法解除劳动合同",
            "keywords": ["违法", "非法", "无故", "辞退"],
            "evidence_types": ["解除通知", "录音", "证人证言"],
            "proof_strength_ranking": ["解除通知", "录音", "证人证言"]
        }
    ],
    "burden_of_proof": {
        "plaintiff": ["证明劳动关系存在", "证明工资标准", "证明违法解除"],
        "defendant": ["证明合法解除", "证明已支付工资"]
    },
    "typical_cases": [],
    "version": "1.0"
}

# 侵权纠纷知识库
TORT_DISPUTE = {
    "case_type": "侵权纠纷",
    "case_category": "民事 > 侵权纠纷 > 人身损害赔偿",
    "keywords": "侵权,损害,赔偿,责任,过错,伤害",
    "legal_provisions": [
        "《民法典》第1165条：行为人因过错侵害他人民事权益造成损害的，应当承担侵权责任",
        "《民法典》第1179条：侵害他人造成人身损害的，应当赔偿医疗费、护理费、交通费、营养费、住院伙食补助费等",
        "《民法典》第1183条：侵害自然人人身权益造成严重精神损害的，被侵权人有权请求精神损害赔偿"
    ],
    "legal_elements": [
        {
            "name": "侵权行为",
            "is_required": True,
            "description": "证明被告实施了侵权行为",
            "keywords": ["侵权", "伤害", "损害", "行为"],
            "evidence_types": ["照片", "视频", "证人证言", "报警记录"],
            "proof_strength_ranking": ["视频", "照片", "报警记录", "证人证言"]
        },
        {
            "name": "损害结果",
            "is_required": True,
            "description": "证明原告遭受了损害",
            "keywords": ["损害", "伤害", "损失", "受伤"],
            "evidence_types": ["医疗记录", "诊断证明", "鉴定意见", "发票"],
            "proof_strength_ranking": ["鉴定意见", "医疗记录", "诊断证明"]
        },
        {
            "name": "因果关系",
            "is_required": True,
            "description": "证明侵权行为与损害结果之间存在因果关系",
            "keywords": ["因果", "导致", "造成", "引起"],
            "evidence_types": ["鉴定意见", "医疗记录", "专家意见"],
            "proof_strength_ranking": ["鉴定意见", "专家意见", "医疗记录"]
        },
        {
            "name": "过错",
            "is_required": True,
            "description": "证明被告存在过错",
            "keywords": ["过错", "故意", "过失", "疏忽"],
            "evidence_types": ["证人证言", "录音", "视频", "书证"],
            "proof_strength_ranking": ["视频", "录音", "证人证言"]
        }
    ],
    "burden_of_proof": {
        "plaintiff": ["证明侵权行为", "证明损害结果", "证明因果关系", "证明过错"],
        "defendant": ["证明不存在过错", "证明免责事由"]
    },
    "typical_cases": [],
    "version": "1.0"
}

# 所有案由知识库数据
ALL_CASE_TYPES = [
    CIVIL_LENDING_DISPUTE,
    SALES_CONTRACT_DISPUTE,
    LEASE_CONTRACT_DISPUTE,
    LABOR_DISPUTE,
    TORT_DISPUTE
]
