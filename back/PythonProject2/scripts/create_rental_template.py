"""
创建租赁合同Word模板
"""
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_rental_contract_template():
    """创建租赁合同模板"""
    doc = Document()
    
    # 标题
    title = doc.add_heading('房屋租赁合同', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 合同编号
    doc.add_paragraph('合同编号：__________________')
    doc.add_paragraph()
    
    # 甲方（出租方）
    doc.add_heading('甲方（出租方）', level=2)
    p = doc.add_paragraph()
    p.add_run('姓名/名称：').bold = True
    p.add_run('{{lessor_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号/统一社会信用代码：').bold = True
    p.add_run('{{lessor_id}}')
    
    p = doc.add_paragraph()
    p.add_run('联系地址：').bold = True
    p.add_run('{{lessor_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：').bold = True
    p.add_run('{{lessor_phone}}')
    
    doc.add_paragraph()
    
    # 乙方（承租方）
    doc.add_heading('乙方（承租方）', level=2)
    p = doc.add_paragraph()
    p.add_run('姓名/名称：').bold = True
    p.add_run('{{lessee_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号/统一社会信用代码：').bold = True
    p.add_run('{{lessee_id}}')
    
    p = doc.add_paragraph()
    p.add_run('联系地址：').bold = True
    p.add_run('{{lessee_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：').bold = True
    p.add_run('{{lessee_phone}}')
    
    doc.add_paragraph()
    
    # 前言
    doc.add_paragraph('根据《中华人民共和国民法典》及有关法律法规的规定，甲、乙双方在平等、自愿的基础上，就房屋租赁事宜协商一致，订立本合同。')
    doc.add_paragraph()
    
    # 第一条：租赁房屋
    doc.add_heading('第一条 租赁房屋', level=2)
    p = doc.add_paragraph()
    p.add_run('1.1 房屋地址：').bold = True
    p.add_run('{{property_address}}')
    
    p = doc.add_paragraph()
    p.add_run('1.2 房屋面积：').bold = True
    p.add_run('{{property_area}}平方米')
    
    p = doc.add_paragraph()
    p.add_run('1.3 房屋用途：').bold = True
    p.add_run('{{property_type}}')
    
    p = doc.add_paragraph()
    p.add_run('1.4 房屋结构：').bold = True
    p.add_run('{{property_structure}}')
    
    p = doc.add_paragraph()
    p.add_run('1.5 房屋设施：').bold = True
    p.add_run('{{property_facilities}}')
    
    doc.add_paragraph()
    
    # 第二条：租赁期限
    doc.add_heading('第二条 租赁期限', level=2)
    p = doc.add_paragraph()
    p.add_run('2.1 租赁期限为：').bold = True
    p.add_run('{{lease_duration}}')
    
    p = doc.add_paragraph()
    p.add_run('2.2 租赁期自：').bold = True
    p.add_run('{{lease_start_date}} 起至 {{lease_end_date}} 止')
    
    doc.add_paragraph()
    
    # 第三条：租金及支付方式
    doc.add_heading('第三条 租金及支付方式', level=2)
    p = doc.add_paragraph()
    p.add_run('3.1 租金标准：').bold = True
    p.add_run('每月人民币 {{rent_amount}} 元（大写：________________元整）')
    
    p = doc.add_paragraph()
    p.add_run('3.2 支付方式：').bold = True
    p.add_run('{{rent_payment_method}}')
    
    p = doc.add_paragraph()
    p.add_run('3.3 支付时间：').bold = True
    p.add_run('{{rent_payment_date}}')
    
    p = doc.add_paragraph()
    p.add_run('3.4 押金：').bold = True
    p.add_run('乙方应向甲方支付押金人民币 {{deposit_amount}} 元（大写：________________元整），租赁期满且乙方无违约行为的，甲方应在乙方交还房屋后____日内退还押金。')
    
    doc.add_paragraph()
    
    # 第四条：房屋使用及维护
    doc.add_heading('第四条 房屋使用及维护', level=2)
    doc.add_paragraph('4.1 乙方应合理使用并爱护房屋及其附属设施，不得擅自改变房屋结构及用途。')
    
    p = doc.add_paragraph()
    p.add_run('4.2 维修责任：').bold = True
    p.add_run('{{maintenance_responsibility}}')
    
    doc.add_paragraph()
    
    # 第五条：费用承担
    doc.add_heading('第五条 费用承担', level=2)
    p = doc.add_paragraph()
    p.add_run('5.1 水电费等日常费用：').bold = True
    p.add_run('{{utilities_responsibility}}')
    
    p = doc.add_paragraph()
    p.add_run('5.2 物业管理费：').bold = True
    p.add_run('{{property_tax_responsibility}}')
    
    doc.add_paragraph()
    
    # 第六条：转租
    doc.add_heading('第六条 转租', level=2)
    p = doc.add_paragraph()
    p.add_run('6.1 转租约定：').bold = True
    p.add_run('{{sublease_allowed}}')
    
    doc.add_paragraph()
    
    # 第七条：违约责任
    doc.add_heading('第七条 违约责任', level=2)
    p = doc.add_paragraph()
    p.add_run('7.1 违约责任：').bold = True
    p.add_run('{{breach_penalty}}')
    
    doc.add_paragraph('7.2 任何一方违反本合同约定，给对方造成损失的，应承担赔偿责任。')
    
    doc.add_paragraph()
    
    # 第八条：争议解决
    doc.add_heading('第八条 争议解决', level=2)
    doc.add_paragraph('8.1 本合同在履行过程中发生争议，由双方协商解决；协商不成的，可向房屋所在地人民法院起诉。')
    
    doc.add_paragraph()
    
    # 第九条：其他约定
    doc.add_heading('第九条 其他约定', level=2)
    p = doc.add_paragraph()
    p.add_run('9.1 特殊约定：').bold = True
    p.add_run('{{special_agreement}}')
    
    doc.add_paragraph()
    
    # 第十条：合同生效
    doc.add_heading('第十条 合同生效', level=2)
    doc.add_paragraph('10.1 本合同一式两份，甲、乙双方各执一份，自双方签字（盖章）之日起生效。')
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 签署栏
    # 甲方签署
    table = doc.add_table(rows=4, cols=2)
    table.style = 'Table Grid'
    
    # 第一行
    table.cell(0, 0).text = '甲方（出租方）：'
    table.cell(0, 1).text = '乙方（承租方）：'
    
    # 第二行
    table.cell(1, 0).text = '签字/盖章：__________________'
    table.cell(1, 1).text = '签字/盖章：__________________'
    
    # 第三行
    p = doc.add_paragraph()
    p.add_run('签订日期：').bold = True
    p.add_run('{{contract_date}}')
    
    # 第四行
    p = doc.add_paragraph()
    p.add_run('签订地点：').bold = True
    p.add_run('{{signing_location}}')
    
    # 保存文档
    doc.save('templates/rental_contract.docx')
    print("✅ 租赁合同模板创建成功：templates/rental_contract.docx")

if __name__ == '__main__':
    create_rental_contract_template()
