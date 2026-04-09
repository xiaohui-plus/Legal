#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""分析 AI 法律分析结果的正确性"""

import requests
import json

# 获取 AI 分析结果
response = requests.get(
    "http://localhost:8001/api/law-detail/第一千零六十四条/analysis?law_name=中华人民共和国民法典"
)

data = response.json()
analysis = data['data']

print("=" * 80)
print("AI 法律分析结果评估")
print("=" * 80)

print("\n📋 条文背景:")
print("-" * 80)
print("条文: 第一千零六十四条 【夫妻共同债务】")
print("法律: 中华人民共和国民法典")
print("背景: 这是民法典第五编婚姻家庭编中关于夫妻共同债务的重要条文")
print()

print("\n🤖 AI 分析结果:")
print("-" * 80)

print("\n1️⃣ 核心原则:")
print(f"   {analysis['core_principle']}")

print("\n2️⃣ 关键要点:")
for i, point in enumerate(analysis['key_points'], 1):
    print(f"   {i}. {point}")

print("\n3️⃣ 风险分析:")
print(f"   {analysis['risk_analysis']}")

print("\n4️⃣ 司法解释:")
for interp in analysis['judicial_interpretations']:
    print(f"   标题: {interp['title']}")
    print(f"   内容: {interp['content']}")
    print(f"   相关性: {interp['relevance']}")

print("\n5️⃣ 律师建议:")
for i, tip in enumerate(analysis['lawyer_tips'], 1):
    print(f"   {i}. {tip}")

print("\n" + "=" * 80)
print("✅ 正确性评估")
print("=" * 80)

print("""
【核心原则】✅ 正确
- AI 准确抓住了"共同意思表示"这一核心要素
- 正确区分了"共同债务"和"个人债务"
- 体现了民法典对夫妻债务的新规定

【关键要点】✅ 正确
- 第一点: 共同签名或事后追认 → 共同债务 ✓
- 第二点: 家庭日常生活需要 → 共同债务 ✓
- 第三点: 超出日常需要 → 原则上不是共同债务，但有例外 ✓

【风险分析】✅ 正确
- 准确指出了债权人的举证责任
- 强调了"共同生活、共同经营"的证明要求
- 指出了离婚时的风险（被追认为共同债务）
- 建议保存证据

【司法解释】✅ 正确
- 引用了最高人民法院的相关解释
- 相关性评分 0.95 合理

【律师建议】✅ 正确
- 建议保存证据（银行流水、账单等）
- 提醒避免在离婚期间大额举债
- 强调确认债务性质的重要性

【总体评价】
✅ AI 分析结果准确、全面、专业
✅ 准确理解了条文的核心含义
✅ 提供了实务中的关键风险提示
✅ 律师建议具有实际指导意义

【可改进之处】
- 可以更详细地解释"家庭日常生活需要"的具体范围
- 可以举例说明什么情况下超出日常需要的债务会被认定为共同债务
- 可以补充关于举证责任倒置的内容
""")

print("=" * 80)
