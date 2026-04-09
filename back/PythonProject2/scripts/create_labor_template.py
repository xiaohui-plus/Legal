"""
创建劳动合同Word模板
"""
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_labor_contract_template():
    """创建劳动合同模板"""
    doc = Document()
    
    # 标题
    title = doc.add_heading('劳动合同', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()
    
    # 合同编号
    doc.add_paragraph('合同编号：__________________')
    doc.add_paragraph()
    
    # 甲方（用人单位）
    doc.add_heading('甲方（用人单位）', level=2)
    p = doc.add_paragraph()
    p.add_run('名称：').bold = True
    p.add_run('{{employer_name}}')
    
    p = doc.add_paragraph()
    p.add_run('法定代表人：').bold = True
    p.add_run('{{employer_legal_representative}}')
    
    p = doc.add_paragraph()
    p.add_run('地址：').bold = True
    p.add_run('{{employer_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：').bold = True
    p.add_run('{{employer_contact}}')
    
    doc.add_paragraph()
    
    # 乙方（劳动者）
    doc.add_heading('乙方（劳动者）', level=2)
    p = doc.add_paragraph()
    p.add_run('姓名：').bold = True
    p.add_run('{{employee_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号：').bold = True
    p.add_run('{{employee_id}}')
    
    p = doc.add_paragraph()
    p.add_run('住址：').bold = True
    p.add_run('{{employee_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：').bold = True
    p.add_run('{{employee_phone}}')
    
    doc.add_paragraph()
    
    # 前言
    doc.add_paragraph('根据《中华人民共和国劳动合同法》及有关法律法规的规定，甲、乙双方遵循合法、公平、平等自愿、协商一致、诚实信用的原则，订立本合同。')
    doc.add_paragraph()
    
    # 第一条：合同期限
    doc.add_heading('第一条 合同期限', level=2)
    p = doc.add_paragraph()
    p.add_run('1.1 合同类型：').bold = True
    p.add_run('{{contract_type}}劳动合同')
    
    p = doc.add_paragraph()
    p.add_run('1.2 合同期限：').bold = True
    p.add_run('自 {{contract_start_date}} 起至 {{contract_end_date}} 止')
    
    doc.add_paragraph()
    
    # 第二条：工作内容和工作地点
    doc.add_heading('第二条 工作内容和工作地点', level=2)
    p = doc.add_paragraph()
    p.add_run('2.1 工作岗位：').bold = True
    p.add_run('{{job_position}}')
    
    p = doc.add_paragraph()
    p.add_run('2.2 工作地点：').bold = True
    p.add_run('{{job_location}}')
    
    p = doc.add_paragraph()
    p.add_run('2.3 工作内容：').bold = True
    doc.add_paragraph('{{job_description}}')
    
    doc.add_paragraph()
    
    # 第三条：工作时间和休息休假
    doc.add_heading('第三条 工作时间和休息休假', level=2)
    p = doc.add_paragraph()
    p.add_run('3.1 工作时间制度：').bold = True
    p.add_run('{{working_hours_type}}')
    
    p = doc.add_paragraph()
    p.add_run('3.2 工作时间安排：').bold = True
    doc.add_paragraph('{{working_hours_detail}}')
    
    doc.add_paragraph('3.3 乙方依法享有法定节假日、年休假、婚假、产假、陪产假等假期。')
    
    doc.add_paragraph()
    
    # 第四条：劳动报酬
    doc.add_heading('第四条 劳动报酬', level=2)
    p = doc.add_paragraph()
    p.add_run('4.1 工资标准：').bold = True
    p.add_run('乙方月工资为人民币 {{salary_amount}} 元（税前）')
    
    p = doc.add_paragraph()
    p.add_run('4.2 工资构成：').bold = True
    doc.add_paragraph('{{salary_structure}}')
    
    p = doc.add_paragraph()
    p.add_run('4.3 工资发放：').bold = True
    p.add_run('甲方于 {{salary_payment_date}} 以货币形式支付乙方工资')
    
    p = doc.add_paragraph()
    p.add_run('4.4 奖金福利：').bold = True
    doc.add_paragraph('{{bonus_welfare}}')
    
    doc.add_paragraph()
    
    # 第五条：社会保险和福利待遇
    doc.add_heading('第五条 社会保险和福利待遇', level=2)
    p = doc.add_paragraph()
    p.add_run('5.1 社会保险：').bold = True
    doc.add_paragraph('{{social_insurance}}')
    
    p = doc.add_paragraph()
    p.add_run('5.2 住房公积金：').bold = True
    doc.add_paragraph('{{housing_fund}}')
    
    doc.add_paragraph()
    
    # 第六条：劳动保护和劳动条件
    doc.add_heading('第六条 劳动保护和劳动条件', level=2)
    doc.add_paragraph('{{labor_protection}}')
    
    doc.add_paragraph()
    
    # 第七条：试用期
    doc.add_heading('第七条 试用期', level=2)
    p = doc.add_paragraph()
    p.add_run('7.1 试用期期限：').bold = True
    p.add_run('{{probation_period}}')
    
    p = doc.add_paragraph()
    p.add_run('7.2 试用期工资：').bold = True
    p.add_run('试用期工资为人民币 {{probation_salary}} 元/月（不低于正式工资的80%）')
    
    doc.add_paragraph()
    
    # 第八条：劳动纪律
    doc.add_heading('第八条 劳动纪律', level=2)
    doc.add_paragraph('8.1 乙方应遵守甲方依法制定的规章制度和劳动纪律。')
    doc.add_paragraph('8.2 乙方违反劳动纪律，甲方可依据规章制度给予相应处理。')
    
    doc.add_paragraph()
    
    # 第九条：劳动合同的解除和终止
    doc.add_heading('第九条 劳动合同的解除和终止', level=2)
    doc.add_paragraph('9.1 双方解除或终止劳动合同应符合《劳动合同法》的规定。')
    doc.add_paragraph('9.2 解除或终止劳动合同时，甲方应依法出具解除或终止劳动合同的证明，并在十五日内为乙方办理档案和社会保险关系转移手续。')
    doc.add_paragraph('9.3 乙方应按照双方约定，办理工作交接。')
    
    doc.add_paragraph()
    
    # 第十条：保密和竞业限制
    doc.add_heading('第十条 保密和竞业限制', level=2)
    p = doc.add_paragraph()
    p.add_run('10.1 保密条款：').bold = True
    doc.add_paragraph('{{confidentiality_clause}}')
    
    p = doc.add_paragraph()
    p.add_run('10.2 竞业限制：').bold = True
    doc.add_paragraph('{{non_compete_clause}}')
    
    doc.add_paragraph()
    
    # 第十一条：培训
    doc.add_heading('第十一条 培训', level=2)
    doc.add_paragraph('{{training_agreement}}')
    
    doc.add_paragraph()
    
    # 第十二条：其他约定
    doc.add_heading('第十二条 其他约定', level=2)
    doc.add_paragraph('{{other_agreements}}')
    
    doc.add_paragraph()
    
    # 第十三条：争议解决
    doc.add_heading('第十三条 争议解决', level=2)
    doc.add_paragraph('13.1 双方因履行本合同发生争议，应协商解决；协商不成的，可向劳动争议仲裁委员会申请仲裁。')
    doc.add_paragraph('13.2 对仲裁裁决不服的，可向人民法院提起诉讼。')
    
    doc.add_paragraph()
    
    # 第十四条：合同生效
    doc.add_heading('第十四条 合同生效', level=2)
    doc.add_paragraph('14.1 本合同一式两份，甲、乙双方各执一份，具有同等法律效力。')
    doc.add_paragraph('14.2 本合同自双方签字盖章之日起生效。')
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 签署栏
    table = doc.add_table(rows=3, cols=2)
    table.style = 'Table Grid'
    
    # 第一行
    table.cell(0, 0).text = '甲方（用人单位）：'
    table.cell(0, 1).text = '乙方（劳动者）：'
    
    # 第二行
    table.cell(1, 0).text = '（盖章）\n\n\n'
    table.cell(1, 1).text = '（签字）\n\n\n'
    
    # 第三行
    cell_0 = table.cell(2, 0)
    cell_0.text = '法定代表人或委托代理人签字：\n\n__________________'
    cell_1 = table.cell(2, 1)
    cell_1.text = '签字：\n\n__________________'
    
    doc.add_paragraph()
    
    # 签订日期
    p = doc.add_paragraph()
    p.add_run('签订日期：').bold = True
    p.add_run('{{contract_date}}')
    
    # 保存文档
    doc.save('templates/labor_contract.docx')
    print("✅ 劳动合同模板创建成功：templates/labor_contract.docx")

if __name__ == '__main__':
    create_labor_contract_template()
