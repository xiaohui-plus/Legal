"""
创建离婚协议Word模板
"""
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_divorce_agreement_template():
    """创建离婚协议模板"""
    doc = Document()
    
    # 标题
    title = doc.add_heading('离婚协议书', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()
    
    # 男方信息
    doc.add_heading('男方（甲方）', level=2)
    p = doc.add_paragraph()
    p.add_run('姓名：').bold = True
    p.add_run('{{husband_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号：').bold = True
    p.add_run('{{husband_id}}')
    
    p = doc.add_paragraph()
    p.add_run('出生日期：').bold = True
    p.add_run('{{husband_birthdate}}')
    
    p = doc.add_paragraph()
    p.add_run('民族：').bold = True
    p.add_run('{{husband_nationality}}')
    
    p = doc.add_paragraph()
    p.add_run('住址：').bold = True
    p.add_run('{{husband_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：').bold = True
    p.add_run('{{husband_phone}}')
    
    doc.add_paragraph()
    
    # 女方信息
    doc.add_heading('女方（乙方）', level=2)
    p = doc.add_paragraph()
    p.add_run('姓名：').bold = True
    p.add_run('{{wife_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号：').bold = True
    p.add_run('{{wife_id}}')
    
    p = doc.add_paragraph()
    p.add_run('出生日期：').bold = True
    p.add_run('{{wife_birthdate}}')
    
    p = doc.add_paragraph()
    p.add_run('民族：').bold = True
    p.add_run('{{wife_nationality}}')
    
    p = doc.add_paragraph()
    p.add_run('住址：').bold = True
    p.add_run('{{wife_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：').bold = True
    p.add_run('{{wife_phone}}')
    
    doc.add_paragraph()
    
    # 前言
    p = doc.add_paragraph()
    p.add_run('男方与女方于 ')
    run = p.add_run('{{marriage_date}}')
    run.bold = True
    p.add_run(' 在 ')
    run = p.add_run('{{marriage_registration_office}}')
    run.bold = True
    p.add_run(' 登记结婚。现因双方性格不合，无法共同生活，夫妻感情已完全破裂，经双方自愿协商，就离婚事宜达成如下协议：')
    
    doc.add_paragraph()
    
    # 第一条：自愿离婚
    doc.add_heading('第一条 自愿离婚', level=2)
    doc.add_paragraph('男女双方自愿离婚，双方均具有完全民事行为能力，完全同意本协议的各项安排，自愿解除婚姻关系。')
    
    doc.add_paragraph()
    
    # 第二条：子女抚养
    doc.add_heading('第二条 子女抚养', level=2)
    
    # 添加条件判断的占位符
    p = doc.add_paragraph()
    p.add_run('2.1 子女情况：').bold = True
    p.add_run('{{children_info}}')
    
    p = doc.add_paragraph()
    p.add_run('2.2 抚养权归属：').bold = True
    p.add_run('{{child_custody}}')
    
    p = doc.add_paragraph()
    p.add_run('2.3 抚养费：').bold = True
    p.add_run('{{child_support_amount}}')
    
    p = doc.add_paragraph()
    p.add_run('2.4 探视权：').bold = True
    p.add_run('{{child_visitation}}')
    
    doc.add_paragraph()
    
    # 第三条：财产分割
    doc.add_heading('第三条 夫妻共同财产分割', level=2)
    
    p = doc.add_paragraph()
    p.add_run('3.1 不动产分割：').bold = True
    doc.add_paragraph('{{real_estate_division}}')
    
    p = doc.add_paragraph()
    p.add_run('3.2 车辆分割：').bold = True
    doc.add_paragraph('{{vehicle_division}}')
    
    p = doc.add_paragraph()
    p.add_run('3.3 存款及理财产品分割：').bold = True
    doc.add_paragraph('{{deposit_division}}')
    
    p = doc.add_paragraph()
    p.add_run('3.4 其他财产分割：').bold = True
    doc.add_paragraph('{{other_property_division}}')
    
    p = doc.add_paragraph()
    p.add_run('3.5 财产分割声明：').bold = True
    doc.add_paragraph('{{no_property_statement}}')
    
    doc.add_paragraph()
    
    # 第四条：债务处理
    doc.add_heading('第四条 夫妻共同债务处理', level=2)
    
    p = doc.add_paragraph()
    p.add_run('4.1 债务承担：').bold = True
    doc.add_paragraph('{{debt_division}}')
    
    p = doc.add_paragraph()
    p.add_run('4.2 债务声明：').bold = True
    doc.add_paragraph('{{no_debt_statement}}')
    
    doc.add_paragraph()
    
    # 第五条：其他约定
    doc.add_heading('第五条 其他约定', level=2)
    doc.add_paragraph('{{other_agreements}}')
    
    doc.add_paragraph()
    
    # 第六条：协议生效
    doc.add_heading('第六条 协议生效', level=2)
    doc.add_paragraph('6.1 本协议一式三份，男女双方各执一份，婚姻登记机关存档一份。')
    doc.add_paragraph('6.2 本协议自双方在婚姻登记机关办理离婚登记手续后生效。')
    doc.add_paragraph('6.3 双方确认，本协议是在平等、自愿的基础上签订的，不存在欺诈、胁迫等情形。')
    
    doc.add_paragraph()
    
    # 法律提示
    doc.add_heading('重要提示', level=2)
    tips = doc.add_paragraph()
    tips_run = tips.add_run('1. 本协议必须双方自愿签订，不得有欺诈、胁迫情形；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('2. 协议签订后需到民政局办理离婚登记才生效；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('3. 涉及子女抚养的，应以子女利益最大化为原则；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('4. 财产分割应明确具体，避免日后纠纷；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('5. 建议在民政局工作人员见证下签署。')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 签署栏
    doc.add_heading('签署栏', level=2)
    
    # 创建签署表格
    table = doc.add_table(rows=3, cols=2)
    table.style = 'Table Grid'
    
    # 第一行 - 签署人
    table.cell(0, 0).text = '男方（甲方）签字：'
    table.cell(0, 1).text = '女方（乙方）签字：'
    
    # 第二行 - 签字栏（留空）
    table.cell(1, 0).text = '\n\n\n'
    table.cell(1, 1).text = '\n\n\n'
    
    # 第三行 - 手印提示
    cell_0 = table.cell(2, 0)
    cell_0.text = '（签字并按手印）'
    cell_1 = table.cell(2, 1)
    cell_1.text = '（签字并按手印）'
    
    doc.add_paragraph()
    
    # 见证人信息（可选）
    p = doc.add_paragraph()
    p.add_run('见证人信息：').bold = True
    p.add_run('{{witness_info}}')
    
    doc.add_paragraph()
    
    # 签订日期和地点
    p = doc.add_paragraph()
    p.add_run('签订日期：').bold = True
    p.add_run('{{agreement_date}}')
    
    p = doc.add_paragraph()
    p.add_run('签订地点：').bold = True
    p.add_run('{{signing_location}}')
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 法律依据
    doc.add_heading('法律依据', level=2)
    doc.add_paragraph('《中华人民共和国民法典》第一千零七十六条：夫妻双方自愿离婚的，应当签订书面离婚协议，并亲自到婚姻登记机关申请离婚登记。')
    doc.add_paragraph('《中华人民共和国民法典》第一千零七十七条：自婚姻登记机关收到离婚登记申请之日起三十日内，任何一方不愿意离婚的，可以向婚姻登记机关撤回离婚登记申请。前款规定期限届满后三十日内，双方应当亲自到婚姻登记机关申请发给离婚证；未申请的，视为撤回离婚登记申请。')
    
    doc.add_paragraph()
    
    # 免责声明
    disclaimer = doc.add_paragraph()
    disclaimer_run = disclaimer.add_run('免责声明：本协议模板仅供参考，具体内容应根据实际情况调整。离婚涉及重大权益，建议咨询专业律师。')
    disclaimer_run.font.color.rgb = RGBColor(128, 128, 128)
    disclaimer_run.font.size = Pt(9)
    
    # 保存文档
    doc.save('templates/divorce_agreement.docx')
    print("✅ 离婚协议模板创建成功：templates/divorce_agreement.docx")

if __name__ == '__main__':
    create_divorce_agreement_template()

