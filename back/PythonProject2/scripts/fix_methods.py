# -*- coding: utf-8 -*-
"""
修复方法定义
"""

with open('api/services/contract_review_service.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# 找到需要修复的位置（第430行左右）
for i in range(425, 435):
    if '"""' in lines[i] and 'def ' not in lines[i-1]:
        # 在这行之前插入方法定义
        lines[i] = '    def check_legal_rigor(self, text: str, basic_info: Dict) -> Dict:\n' + lines[i]
        print(f'在第 {i+1} 行插入了 check_legal_rigor 方法定义')
        break

# 类似地修复其他方法
method_signatures = [
    ('def analyze_fairness', 'analyze_fairness(self, text: str) -> Dict'),
    ('def _get_fairness_description', '_get_fairness_description(self, category: str) -> str'),
    ('def _get_fairness_suggestion', '_get_fairness_suggestion(self, category: str) -> str'),
    ('def generate_issue_list', 'generate_issue_list(self, risk_clauses: List[Dict], unfair_clauses: List[Dict], missing_elements: List[Dict], rigor_analysis: Dict, fairness_analysis: Dict) -> Dict'),
    ('def calculate_comprehensive_scores', 'calculate_comprehensive_scores(self, risk_clauses: List[Dict], unfair_clauses: List[Dict], missing_elements: List[Dict], rigor_analysis: Dict, fairness_analysis: Dict) -> Dict'),
    ('def generate_enhanced_suggestions', 'generate_enhanced_suggestions(self, contract_type: str, issues: Dict, scores: Dict) -> List[Dict]'),
    ('def generate_enhanced_summary', 'generate_enhanced_summary(self, contract_type: str, scores: Dict, issues: Dict) -> str'),
]

for search_text, signature in method_signatures:
    for i in range(len(lines)):
        if '"""' in lines[i] and search_text not in lines[i-1] and i > 430:
            # 检查前面几行是否有这个方法的关键词
            context = ''.join(lines[max(0, i-10):i])
            if any(keyword in context for keyword in signature.split('(')[0].split('_')):
                lines[i] = f'    def {signature}:\n' + lines[i]
                print(f'在第 {i+1} 行插入了 {signature.split("(")[0]} 方法定义')
                break

# 写回文件
with open('api/services/contract_review_service.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print('修复完成！')
