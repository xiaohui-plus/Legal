"""
创建遗嘱Word模板
"""
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_will_template():
    """创建遗嘱模板"""
    doc = Document()
    
    # 标题
    title = doc.add_heading('遗嘱', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()
    
    # 立遗嘱人信息
    doc.add_heading('立遗嘱人信息', level=2)
    p = doc.add_paragraph()
    p.add_run('姓名：').bold = True
    p.add_run('{{testator_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号：').bold = True
    p.add_run('{{testator_id}}')
    
    p = doc.add_paragraph()
    p.add_run('出生日期：').bold = True
    p.add_run('{{testator_birthdate}}')
    
    p = doc.add_paragraph()
    p.add_run('民族：').bold = True
    p.add_run('{{testator_nationality}}')
    
    p = doc.add_paragraph()
    p.add_run('住址：').bold = True
    p.add_run('{{testator_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：').bold = True
    p.add_run('{{testator_phone}}')
    
    doc.add_paragraph()
    
    # 精神状态声明
    doc.add_heading('声明', level=2)
    p = doc.add_paragraph()
    p.add_run('{{testator_mental_state}}')
    
    doc.add_paragraph()
    
    # 前言
    p = doc.add_paragraph()
    p.add_run('本人 ')
    run = p.add_run('{{testator_name}}')
    run.bold = True
    p.add_run('，为避免日后发生遗产纠纷，保障继承人的合法权益，特立此遗嘱，对本人所有的财产进行处分。')
    
    doc.add_paragraph()
    
    # 第一条：遗产范围
    doc.add_heading('第一条 遗产范围', level=2)
    doc.add_paragraph('{{estate_description}}')
    
    doc.add_paragraph()
    
    # 第二条：继承人信息
    doc.add_heading('第二条 继承人信息', level=2)
    
    p = doc.add_paragraph()
    p.add_run('本人指定以下人员为遗产继承人：').bold = True
    
    doc.add_paragraph()
    
    # 第一继承人
    p = doc.add_paragraph()
    p.add_run('继承人一：').bold = True
    
    p = doc.add_paragraph()
    p.add_run('姓名：')
    p.add_run('{{heir_1_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号：')
    p.add_run('{{heir_1_id}}')
    
    p = doc.add_paragraph()
    p.add_run('与立遗嘱人关系：')
    p.add_run('{{heir_1_relationship}}')
    
    p = doc.add_paragraph()
    p.add_run('住址：')
    p.add_run('{{heir_1_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：')
    p.add_run('{{heir_1_phone}}')
    
    doc.add_paragraph()
    
    # 第二继承人（可选）
    p = doc.add_paragraph()
    p.add_run('继承人二：').bold = True
    
    p = doc.add_paragraph()
    p.add_run('姓名：')
    p.add_run('{{heir_2_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号：')
    p.add_run('{{heir_2_id}}')
    
    p = doc.add_paragraph()
    p.add_run('与立遗嘱人关系：')
    p.add_run('{{heir_2_relationship}}')
    
    p = doc.add_paragraph()
    p.add_run('住址：')
    p.add_run('{{heir_2_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：')
    p.add_run('{{heir_2_phone}}')
    
    doc.add_paragraph()
    
    # 其他继承人
    p = doc.add_paragraph()
    p.add_run('其他继承人：')
    doc.add_paragraph('{{additional_heirs}}')
    
    doc.add_paragraph()
    
    # 第三条：遗产分配
    doc.add_heading('第三条 遗产分配', level=2)
    
    p = doc.add_paragraph()
    p.add_run('本人对遗产作如下分配：').bold = True
    
    doc.add_paragraph()
    
    p = doc.add_paragraph()
    p.add_run('3.1 不动产分配：').bold = True
    doc.add_paragraph('{{real_estate_distribution}}')
    
    p = doc.add_paragraph()
    p.add_run('3.2 存款及理财产品分配：').bold = True
    doc.add_paragraph('{{deposit_distribution}}')
    
    p = doc.add_paragraph()
    p.add_run('3.3 车辆分配：').bold = True
    doc.add_paragraph('{{vehicle_distribution}}')
    
    p = doc.add_paragraph()
    p.add_run('3.4 证券股票分配：').bold = True
    doc.add_paragraph('{{securities_distribution}}')
    
    p = doc.add_paragraph()
    p.add_run('3.5 其他财产分配：').bold = True
    doc.add_paragraph('{{other_property_distribution}}')
    
    p = doc.add_paragraph()
    p.add_run('3.6 分配原则说明：').bold = True
    doc.add_paragraph('{{distribution_principle}}')
    
    doc.add_paragraph()
    
    # 第四条：债务处理
    doc.add_heading('第四条 债务处理', level=2)
    doc.add_paragraph('{{debt_handling}}')
    
    doc.add_paragraph()
    
    # 第五条：遗嘱执行人
    doc.add_heading('第五条 遗嘱执行人', level=2)
    
    p = doc.add_paragraph()
    p.add_run('本人指定 ')
    run = p.add_run('{{executor_name}}')
    run.bold = True
    p.add_run('（身份证号：')
    p.add_run('{{executor_id}}')
    p.add_run('，联系电话：')
    p.add_run('{{executor_phone}}')
    p.add_run('）为本遗嘱的执行人，负责按照本遗嘱的内容分配遗产。')
    
    doc.add_paragraph()
    
    # 第六条：撤销先前遗嘱
    doc.add_heading('第六条 撤销先前遗嘱', level=2)
    doc.add_paragraph('{{revocation_statement}}')
    
    doc.add_paragraph()
    
    # 第七条：特殊指示
    doc.add_heading('第七条 特殊指示', level=2)
    doc.add_paragraph('{{special_instructions}}')
    
    doc.add_paragraph()
    
    # 第八条：争议解决
    doc.add_heading('第八条 争议解决', level=2)
    doc.add_paragraph('{{dispute_resolution}}')
    
    doc.add_paragraph()
    
    # 第九条：遗嘱生效
    doc.add_heading('第九条 遗嘱生效', level=2)
    doc.add_paragraph('9.1 本遗嘱一式三份，由立遗嘱人、遗嘱执行人和见证人各执一份。')
    doc.add_paragraph('9.2 本遗嘱自立遗嘱人去世之日起生效。')
    doc.add_paragraph('9.3 本遗嘱为立遗嘱人的真实意思表示，不存在欺诈、胁迫等情形。')
    
    doc.add_paragraph()
    
    # 见证人信息
    doc.add_heading('见证人信息', level=2)
    
    p = doc.add_paragraph()
    p.add_run('见证人一：').bold = True
    
    p = doc.add_paragraph()
    p.add_run('姓名：')
    p.add_run('{{witness_1_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号：')
    p.add_run('{{witness_1_id}}')
    
    p = doc.add_paragraph()
    p.add_run('与立遗嘱人关系：')
    p.add_run('{{witness_1_relationship}}')
    
    p = doc.add_paragraph()
    p.add_run('住址：')
    p.add_run('{{witness_1_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：')
    p.add_run('{{witness_1_phone}}')
    
    doc.add_paragraph()
    
    p = doc.add_paragraph()
    p.add_run('见证人二：').bold = True
    
    p = doc.add_paragraph()
    p.add_run('姓名：')
    p.add_run('{{witness_2_name}}')
    
    p = doc.add_paragraph()
    p.add_run('身份证号：')
    p.add_run('{{witness_2_id}}')
    
    p = doc.add_paragraph()
    p.add_run('与立遗嘱人关系：')
    p.add_run('{{witness_2_relationship}}')
    
    p = doc.add_paragraph()
    p.add_run('住址：')
    p.add_run('{{witness_2_address}}')
    
    p = doc.add_paragraph()
    p.add_run('联系电话：')
    p.add_run('{{witness_2_phone}}')
    
    doc.add_paragraph()
    
    # 其他见证人
    p = doc.add_paragraph()
    p.add_run('其他见证人：')
    doc.add_paragraph('{{additional_witnesses}}')
    
    doc.add_paragraph()
    
    # 重要法律提示
    doc.add_heading('重要法律提示', level=2)
    tips = doc.add_paragraph()
    tips_run = tips.add_run('1. 遗嘱必须是立遗嘱人的真实意思表示，不得受欺诈、胁迫；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('2. 立遗嘱人必须具有完全民事行为能力（年满18周岁且精神正常）；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('3. 自书遗嘱必须由立遗嘱人亲笔书写、签名并注明年月日；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('4. 代书遗嘱和打印遗嘱应当有两个以上见证人在场见证；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('5. 见证人不能是继承人、受遗赠人或与其有利害关系的人；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('6. 遗嘱应当为缺乏劳动能力又没有生活来源的继承人保留必要份额；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('7. 公证遗嘱具有最高法律效力，建议重要遗嘱进行公证；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('8. 遗嘱可以撤销或变更，最后一份遗嘱为准；\n')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    tips_run = tips.add_run('9. 建议将遗嘱原件妥善保管，并告知执行人或继承人存放位置。')
    tips_run.font.color.rgb = RGBColor(255, 0, 0)
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 签署栏
    doc.add_heading('签署栏', level=2)
    
    # 创建签署表格
    table = doc.add_table(rows=4, cols=3)
    table.style = 'Table Grid'
    
    # 第一行 - 标题
    table.cell(0, 0).text = '立遗嘱人签字'
    table.cell(0, 1).text = '见证人一签字'
    table.cell(0, 2).text = '见证人二签字'
    
    # 第二行 - 签字栏（留空）
    table.cell(1, 0).text = '\n\n\n'
    table.cell(1, 1).text = '\n\n\n'
    table.cell(1, 2).text = '\n\n\n'
    
    # 第三行 - 手印提示
    table.cell(2, 0).text = '（签字并按手印）'
    table.cell(2, 1).text = '（签字并按手印）'
    table.cell(2, 2).text = '（签字并按手印）'
    
    # 第四行 - 日期
    table.cell(3, 0).text = '日期：'
    table.cell(3, 1).text = '日期：'
    table.cell(3, 2).text = '日期：'
    
    doc.add_paragraph()
    
    # 订立日期和地点
    p = doc.add_paragraph()
    p.add_run('订立日期：').bold = True
    p.add_run('{{will_date}}')
    
    p = doc.add_paragraph()
    p.add_run('订立地点：').bold = True
    p.add_run('{{signing_location}}')
    
    doc.add_paragraph()
    
    # 公证信息（可选）
    p = doc.add_paragraph()
    p.add_run('公证处名称：').bold = True
    p.add_run('{{notary_office}}')
    
    p = doc.add_paragraph()
    p.add_run('公证书编号：').bold = True
    p.add_run('{{notary_number}}')
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 法律依据
    doc.add_heading('法律依据', level=2)
    doc.add_paragraph('《中华人民共和国民法典》第一千一百三十三条：自然人可以依照本法规定立遗嘱处分个人财产，并可以指定遗嘱执行人。')
    doc.add_paragraph('《中华人民共和国民法典》第一千一百三十四条：自书遗嘱由遗嘱人亲笔书写，签名，注明年、月、日。')
    doc.add_paragraph('《中华人民共和国民法典》第一千一百三十五条：代书遗嘱应当有两个以上见证人在场见证，由其中一人代书，并由遗嘱人、代书人和其他见证人签名，注明年、月、日。')
    doc.add_paragraph('《中华人民共和国民法典》第一千一百四十一条：遗嘱应当为缺乏劳动能力又没有生活来源的继承人保留必要的遗产份额。')
    
    doc.add_paragraph()
    
    # 免责声明
    disclaimer = doc.add_paragraph()
    disclaimer_run = disclaimer.add_run('免责声明：本遗嘱模板仅供参考，具体内容应根据实际情况调整。遗嘱涉及重大财产权益，建议咨询专业律师。建议对重要遗嘱进行公证，以增强法律效力。')
    disclaimer_run.font.color.rgb = RGBColor(128, 128, 128)
    disclaimer_run.font.size = Pt(9)
    
    # 保存文档
    doc.save('templates/will.docx')
    print("✅ 遗嘱模板创建成功：templates/will.docx")

if __name__ == '__main__':
    create_will_template()
