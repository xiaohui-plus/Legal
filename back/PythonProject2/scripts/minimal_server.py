#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最简化版后端服务 - 兼容旧版本pydantic
集成向量搜索功能和智谱AI
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from typing import Optional, List
import os
from dotenv import load_dotenv
from fixed_vector_search import get_search_service

# 加载环境变量
load_dotenv()

app = FastAPI(title="法义AI助手API", version="1.0.0")

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 简单的数据模型
class ChatRequest(BaseModel):
    message: str
    
    class Config:
        # 确保UTF-8编码
        json_encoders = {
            str: lambda v: v.encode('utf-8').decode('utf-8') if isinstance(v, str) else v
        }

class LoginRequest(BaseModel):
    phone: str
    password: str

class VectorSearchRequest(BaseModel):
    keyword: str
    limit: Optional[int] = 10

# 初始化向量搜索服务
search_service = get_search_service()

# 模拟用户数据
MOCK_USER = {
    "id": 1,
    "phone": "13800138000",
    "nickname": "测试用户",
    "create_time": "2024-01-01T00:00:00Z"
}

@app.get("/")
async def root():
    return {"message": "法义AI助手后端服务运行中", "status": "ok"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "legal-ai-backend"}

@app.post("/api/chat")
async def chat(request: ChatRequest):
    """聊天接口 - 集成向量搜索，每个回答附上相关法律条文"""
    try:
        # 确保消息编码正确
        message = request.message
        # 尝试修复编码问题
        try:
            if '?' in message:
                # 如果包含问号，可能是编码问题，尝试从原始字节重新解码
                message_bytes = message.encode('latin1')
                message = message_bytes.decode('utf-8')
        except:
            pass
            
        message_lower = message.lower()
        
        # 使用向量搜索查找相关法律条文
        related_articles = search_service.search_by_keyword(message, limit=3)
        
        # 构建法律条文引用
        legal_references = ""
        if related_articles:
            legal_references = "\n\n📖 **相关法律条文**：\n"
            for i, article in enumerate(related_articles, 1):
                article_id = article['metadata'].get('article_id', '')
                content = article['pure_text']
                # 提取条文的核心内容（去掉重复的法律名称部分）
                if '》' in content:
                    core_content = content.split('》', 1)[1].strip()
                else:
                    core_content = content
                
                legal_references += f"\n**{article_id}** {core_content[:200]}{'...' if len(core_content) > 200 else ''}\n"
        
        # 根据关键词提供不同类型的回复
        if '法律条文' in message_lower or '条文查询' in message_lower or '法条' in message_lower:
            response_text = f"您好！关于「{message}」的法律条文查询，我为您提供以下信息：{legal_references}\n\n💡 **使用建议**：\n- 请提供具体的法律问题，我可以为您查找相关条文\n- 支持按关键词搜索法律条文\n- 提供司法解释和实施细则\n\n还有什么具体的法律条文需要查询吗？"
        elif '劳动' in message_lower or '试用期' in message_lower or '合同' in message_lower:
            response_text = f"您好！关于「{message}」，根据相关法律条文：{legal_references}\n\n💡 **要点总结**：\n- 试用期长度与合同期限挂钩\n- 试用期工资有最低保障\n- 试用期解除有严格限制\n\n需要了解其他劳动法条文吗？"
        elif '离婚' in message_lower or '婚姻' in message_lower:
            response_text = f"您好！关于「{message}」，根据相关法律条文：{legal_references}\n\n💡 **离婚方式**：\n- 协议离婚：双方自愿，签署协议\n- 诉讼离婚：一方起诉，法院判决\n\n需要了解具体的离婚程序或财产分割条文吗？"
        elif '交通事故' in message_lower or '事故处理' in message_lower:
            response_text = f"您好！关于「{message}」，根据相关法律条文：{legal_references}\n\n💡 **处理流程**：\n1. 立即停车，保护现场\n2. 抢救伤员，报警报保险\n3. 等待交警处理，确定责任\n4. 协商赔偿或诉讼解决\n\n需要了解具体的赔偿标准或责任认定条文吗？"
        else:
            # 默认回复
            response_text = (
                f"您好！关于您提到的「{message}」，这是一个法律相关的问题。{legal_references}\n\n"
                "根据相关法律法规，我建议您：\n\n"
                "1. 📖 查阅相关法律条文和司法解释\n"
                "2. 📋 收集相关证据材料\n"
                "3. ⚖️ 如有需要，可以咨询专业律师\n"
                "4. 📄 使用我们的文书生成功能制作相关文件\n\n"
                "💡 **温馨提示**：\n"
                "- 您可以点击\"法律条文查询\"获取具体条文\n"
                "- 支持按关键词搜索相关法规\n"
                "- 提供最新的法律法规和司法解释\n\n"
                "还有其他法律问题需要咨询吗？"
            )
        
        return {
            "success": True, 
            "response": response_text,
            "related_articles": related_articles  # 返回相关条文供前端使用
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/login")
async def login(request: LoginRequest):
    """登录接口"""
    try:
        # 验证测试账号
        if request.phone == "13800138000" and request.password == "123456":
            return {
                "success": True,
                "token": "mock_token_123456",
                "user": MOCK_USER,
                "message": "登录成功"
            }
        else:
            return {
                "success": False,
                "message": "手机号或密码错误"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/register")
async def register(request: LoginRequest):
    """注册接口"""
    try:
        # 模拟注册成功
        new_user = {
            "id": 2,
            "phone": request.phone,
            "nickname": f"用户{request.phone[-4:]}",
            "create_time": "2024-01-01T00:00:00Z"
        }
        
        return {
            "success": True,
            "token": "mock_token_new_user",
            "user": new_user,
            "message": "注册成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/documents")
async def get_user_documents():
    """获取用户文书列表"""
    documents = [
        {
            "id": 1,
            "name": "租赁合同_2024_001",
            "type": "rental_contract",
            "status": "completed",
            "create_time": "2024-01-15T10:30:00Z",
            "file_path": "/documents/rental_001.docx"
        },
        {
            "id": 2,
            "name": "劳动合同_张三",
            "type": "labor_contract", 
            "status": "draft",
            "create_time": "2024-01-10T14:20:00Z",
            "file_path": "/documents/labor_002.docx"
        }
    ]
    return {"success": True, "data": documents}

@app.post("/api/documents/generate")
async def generate_document(request: dict):
    """生成文书"""
    try:
        template_id = request.get("template_id")
        form_data = request.get("form_data", {})
        output_format = request.get("format", "docx")  # 支持 txt, docx, pdf
        
        # 模拟文书生成
        document = {
            "id": 3,
            "name": f"新生成文书_{template_id}",
            "type": "contract",
            "status": "completed",
            "create_time": "2024-01-20T16:45:00Z",
            "file_path": f"/documents/generated_{template_id}.{output_format}",
            "download_url": f"http://localhost:8001/api/documents/3/download?format={output_format}",
            "content": generate_document_content(template_id, form_data),
            "format": output_format
        }
        
        return {
            "success": True,
            "message": "文书生成成功",
            "data": document
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def generate_document_content(template_id, form_data):
    """根据模板ID和表单数据生成文书内容"""
    templates = {
        "1": {
            "name": "劳动合同",
            "template": """劳动合同

甲方（用人单位）：{company_name}
乙方（劳动者）：{employee_name}
身份证号：{id_number}

根据《中华人民共和国劳动法》、《中华人民共和国劳动合同法》等相关法律法规，甲乙双方在平等自愿、协商一致的基础上，签订本劳动合同。

一、合同期限
本合同为{contract_type}，合同期限自{start_date}起至{end_date}止。
试用期为{probation_period}个月。

二、工作内容和工作地点
1. 乙方同意根据甲方工作需要，担任{position}工作。
2. 工作地点：{work_location}

三、工作时间和休息休假
甲方安排乙方执行标准工时制，每日工作8小时，每周工作40小时。

四、劳动报酬
1. 乙方月工资为人民币{salary}元。
2. 甲方每月{pay_date}日前支付乙方上月工资。

五、社会保险
甲方依法为乙方缴纳社会保险费。

六、劳动纪律
乙方应遵守甲方依法制定的规章制度。

七、合同的变更、解除和终止
按照《劳动合同法》相关规定执行。

八、争议解决
因履行本合同发生的争议，双方可协商解决，也可向劳动争议仲裁委员会申请仲裁。

甲方（盖章）：________________    乙方（签字）：________________
日期：________________           日期：________________"""
        },
        "2": {
            "name": "租赁合同",
            "template": """房屋租赁合同

出租方（甲方）：{landlord_name}
承租方（乙方）：{tenant_name}
身份证号：{tenant_id}

根据《中华人民共和国民法典》等相关法律法规，甲乙双方就房屋租赁事宜，在平等、自愿、协商一致的基础上达成如下协议：

一、租赁房屋情况
房屋地址：{property_address}
房屋面积：{property_area}平方米
房屋用途：{property_usage}

二、租赁期限
租赁期限自{lease_start}起至{lease_end}止，共计{lease_duration}个月。

三、租金及支付方式
1. 月租金为人民币{monthly_rent}元。
2. 租金支付方式：{payment_method}
3. 每月{payment_date}日前支付当月租金。

四、押金
乙方应向甲方支付押金人民币{deposit}元。

五、房屋使用要求
1. 乙方应合理使用房屋，不得擅自改变房屋结构。
2. 乙方应按时缴纳水、电、燃气等费用。

六、合同解除
任何一方提前解除合同，应提前{notice_period}天书面通知对方。

七、争议解决
因本合同发生争议，双方协商解决；协商不成的，可向房屋所在地人民法院起诉。

甲方（签字）：________________    乙方（签字）：________________
日期：________________           日期：________________"""
        },
        "3": {
            "name": "借款合同",
            "template": """个人借款合同

出借人（甲方）：{lender_name}
借款人（乙方）：{borrower_name}
身份证号：{borrower_id}

甲乙双方本着平等自愿、诚实信用的原则，就借款事宜达成如下协议：

一、借款金额
借款金额为人民币{loan_amount}元（大写：{loan_amount_words}）。

二、借款期限
借款期限为{loan_term}个月，自{loan_start}起至{loan_end}止。

三、借款利率
年利率为{interest_rate}%，按{interest_calculation}计算利息。

四、还款方式
还款方式：{repayment_method}
每月还款日：{repayment_date}

五、借款用途
借款用途：{loan_purpose}
乙方保证将借款专款专用，不得挪作他用。

六、保证条款
{guarantee_clause}

七、违约责任
如乙方逾期还款，应按日支付逾期金额{penalty_rate}%的违约金。

八、争议解决
因本合同产生的争议，双方协商解决；协商不成的，提交{arbitration_location}仲裁委员会仲裁。

甲方（签字）：________________    乙方（签字）：________________
日期：________________           日期：________________"""
        }
    }
    
    template_info = templates.get(str(template_id))
    if not template_info:
        return "模板不存在"
    
    try:
        return template_info["template"].format(**form_data)
    except KeyError as e:
        return f"缺少必要字段: {e}"

@app.get("/api/documents/templates")
async def get_document_templates():
    """获取文书模板列表"""
    templates = [
        {
            "id": 1,
            "name": "劳动合同",
            "type": "labor_contract",
            "icon": "💼",
            "description": "标准劳动合同模板，适用于全职员工",
            "category": "劳动法",
            "fields": [
                {"name": "company_name", "label": "公司名称", "type": "text", "required": True, "placeholder": "请输入公司全称"},
                {"name": "employee_name", "label": "员工姓名", "type": "text", "required": True, "placeholder": "请输入员工姓名"},
                {"name": "id_number", "label": "身份证号", "type": "text", "required": True, "placeholder": "请输入18位身份证号"},
                {"name": "contract_type", "label": "合同类型", "type": "select", "required": True, "options": ["固定期限劳动合同", "无固定期限劳动合同", "以完成一定工作任务为期限的劳动合同"]},
                {"name": "start_date", "label": "合同开始日期", "type": "date", "required": True},
                {"name": "end_date", "label": "合同结束日期", "type": "date", "required": False},
                {"name": "probation_period", "label": "试用期(月)", "type": "number", "required": True, "min": 0, "max": 6},
                {"name": "position", "label": "工作岗位", "type": "text", "required": True, "placeholder": "请输入具体岗位名称"},
                {"name": "work_location", "label": "工作地点", "type": "text", "required": True, "placeholder": "请输入工作地址"},
                {"name": "salary", "label": "月薪(元)", "type": "number", "required": True, "min": 0},
                {"name": "pay_date", "label": "发薪日", "type": "number", "required": True, "min": 1, "max": 31}
            ]
        },
        {
            "id": 2,
            "name": "房屋租赁合同",
            "type": "rental_contract",
            "icon": "🏠",
            "description": "标准房屋租赁合同模板",
            "category": "房地产法",
            "fields": [
                {"name": "landlord_name", "label": "出租方姓名", "type": "text", "required": True, "placeholder": "请输入出租方姓名"},
                {"name": "tenant_name", "label": "承租方姓名", "type": "text", "required": True, "placeholder": "请输入承租方姓名"},
                {"name": "tenant_id", "label": "承租方身份证号", "type": "text", "required": True, "placeholder": "请输入18位身份证号"},
                {"name": "property_address", "label": "房屋地址", "type": "text", "required": True, "placeholder": "请输入详细地址"},
                {"name": "property_area", "label": "房屋面积(㎡)", "type": "number", "required": True, "min": 0},
                {"name": "property_usage", "label": "房屋用途", "type": "select", "required": True, "options": ["住宅", "商业", "办公", "其他"]},
                {"name": "lease_start", "label": "租赁开始日期", "type": "date", "required": True},
                {"name": "lease_end", "label": "租赁结束日期", "type": "date", "required": True},
                {"name": "lease_duration", "label": "租赁期限(月)", "type": "number", "required": True, "min": 1},
                {"name": "monthly_rent", "label": "月租金(元)", "type": "number", "required": True, "min": 0},
                {"name": "payment_method", "label": "支付方式", "type": "select", "required": True, "options": ["按月支付", "按季度支付", "按半年支付", "按年支付"]},
                {"name": "payment_date", "label": "每月付款日", "type": "number", "required": True, "min": 1, "max": 31},
                {"name": "deposit", "label": "押金(元)", "type": "number", "required": True, "min": 0},
                {"name": "notice_period", "label": "提前通知期(天)", "type": "number", "required": True, "min": 1, "max": 90}
            ]
        },
        {
            "id": 3,
            "name": "个人借款合同",
            "type": "loan_contract",
            "icon": "💰",
            "description": "个人间借款合同模板",
            "category": "金融法",
            "fields": [
                {"name": "lender_name", "label": "出借人姓名", "type": "text", "required": True, "placeholder": "请输入出借人姓名"},
                {"name": "borrower_name", "label": "借款人姓名", "type": "text", "required": True, "placeholder": "请输入借款人姓名"},
                {"name": "borrower_id", "label": "借款人身份证号", "type": "text", "required": True, "placeholder": "请输入18位身份证号"},
                {"name": "loan_amount", "label": "借款金额(元)", "type": "number", "required": True, "min": 0},
                {"name": "loan_amount_words", "label": "借款金额大写", "type": "text", "required": True, "placeholder": "如：壹万元整"},
                {"name": "loan_term", "label": "借款期限(月)", "type": "number", "required": True, "min": 1},
                {"name": "loan_start", "label": "借款开始日期", "type": "date", "required": True},
                {"name": "loan_end", "label": "借款结束日期", "type": "date", "required": True},
                {"name": "interest_rate", "label": "年利率(%)", "type": "number", "required": True, "min": 0, "max": 24},
                {"name": "interest_calculation", "label": "利息计算方式", "type": "select", "required": True, "options": ["按月计息", "按季计息", "到期一次性计息"]},
                {"name": "repayment_method", "label": "还款方式", "type": "select", "required": True, "options": ["等额本息", "等额本金", "先息后本", "到期一次性还款"]},
                {"name": "repayment_date", "label": "每月还款日", "type": "number", "required": True, "min": 1, "max": 31},
                {"name": "loan_purpose", "label": "借款用途", "type": "text", "required": True, "placeholder": "请说明借款用途"},
                {"name": "guarantee_clause", "label": "担保条款", "type": "textarea", "required": False, "placeholder": "如有担保，请详细说明"},
                {"name": "penalty_rate", "label": "违约金比例(%)", "type": "number", "required": True, "min": 0, "max": 10},
                {"name": "arbitration_location", "label": "仲裁地点", "type": "text", "required": True, "placeholder": "如：北京市"}
            ]
        }
    ]
    
    return {
        "success": True,
        "data": templates
    }

@app.get("/api/documents/{doc_id}/download")
async def download_document(doc_id: int, format: str = "docx"):
    """下载文书"""
    from fastapi.responses import Response
    import io
    
    try:
        # 这里应该从数据库获取文档内容，现在用模拟数据
        sample_content = """劳动合同

甲方（用人单位）：示例公司有限公司
乙方（劳动者）：张三
身份证号：110101199001011234

根据《中华人民共和国劳动法》、《中华人民共和国劳动合同法》等相关法律法规，甲乙双方在平等自愿、协商一致的基础上，签订本劳动合同。

一、合同期限
本合同为固定期限劳动合同，合同期限自2024年1月1日起至2026年12月31日止。
试用期为3个月。

二、工作内容和工作地点
1. 乙方同意根据甲方工作需要，担任软件工程师工作。
2. 工作地点：北京市朝阳区

三、工作时间和休息休假
甲方安排乙方执行标准工时制，每日工作8小时，每周工作40小时。

四、劳动报酬
1. 乙方月工资为人民币15000元。
2. 甲方每月15日前支付乙方上月工资。

五、社会保险
甲方依法为乙方缴纳社会保险费。

六、劳动纪律
乙方应遵守甲方依法制定的规章制度。

七、合同的变更、解除和终止
按照《劳动合同法》相关规定执行。

八、争议解决
因履行本合同发生的争议，双方可协商解决，也可向劳动争议仲裁委员会申请仲裁。

甲方（盖章）：________________    乙方（签字）：________________
日期：________________           日期：________________"""
        
        if format == "txt":
            return Response(
                content=sample_content.encode('utf-8'),
                media_type="text/plain; charset=utf-8",
                headers={"Content-Disposition": f"attachment; filename=document_{doc_id}.txt"}
            )
        elif format == "docx":
            # 简单的docx格式（实际应该使用python-docx库）
            return Response(
                content=sample_content.encode('utf-8'),
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f"attachment; filename=document_{doc_id}.docx"}
            )
        elif format == "pdf":
            # 简单的PDF格式（实际应该使用reportlab或其他PDF库）
            return Response(
                content=sample_content.encode('utf-8'),
                media_type="application/pdf",
                headers={"Content-Disposition": f"attachment; filename=document_{doc_id}.pdf"}
            )
        else:
            return {
                "success": False,
                "message": "不支持的文件格式"
            }
            
    except Exception as e:
        return {
            "success": False,
            "message": f"下载失败: {str(e)}"
        }

@app.get("/api/conversations")
async def get_conversations():
    """获取对话列表"""
    conversations = [
        {
            "id": 1,
            "title": "劳动合同咨询",
            "last_message": "谢谢您的解答，很有帮助！",
            "create_time": "2024-01-15T09:30:00Z",
            "update_time": "2024-01-15T10:45:00Z",
            "message_count": 8
        },
        {
            "id": 2,
            "title": "房屋租赁纠纷",
            "last_message": "我需要准备哪些证据材料？",
            "create_time": "2024-01-14T14:20:00Z", 
            "update_time": "2024-01-14T15:30:00Z",
            "message_count": 12
        }
    ]
    return {"success": True, "data": conversations}

@app.get("/api/conversations/{conv_id}/messages")
async def get_conversation_messages(conv_id: int):
    """获取对话消息"""
    messages = [
        {
            "id": 1,
            "type": "user",
            "content": "我想咨询劳动合同的问题",
            "timestamp": "2024-01-15T09:30:00Z"
        },
        {
            "id": 2,
            "type": "assistant",
            "content": "您好！我很乐意为您解答劳动合同相关的问题。请问您具体想了解哪方面的内容呢？",
            "timestamp": "2024-01-15T09:31:00Z"
        }
    ]
    return {"success": True, "data": messages}

@app.post("/api/feedback")
async def submit_feedback(request: dict):
    """提交反馈"""
    try:
        feedback_type = request.get("type", "general")
        content = request.get("content", "")
        rating = request.get("rating", 5)
        
        return {
            "success": True,
            "message": "反馈提交成功，感谢您的建议！"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/legal-articles")
async def get_legal_articles():
    """获取法律条文分类"""
    # 获取数据库信息
    db_info = search_service.get_database_info()
    
    categories = [
        {
            "id": 1,
            "name": "民法典",
            "description": "中华人民共和国民法典",
            "icon": "📖",
            "articles_count": db_info.get('document_count', 1260)
        },
        {
            "id": 2,
            "name": "劳动法",
            "description": "中华人民共和国劳动法",
            "icon": "💼",
            "articles_count": 107
        },
        {
            "id": 3,
            "name": "刑法",
            "description": "中华人民共和国刑法",
            "icon": "⚖️",
            "articles_count": 452
        },
        {
            "id": 4,
            "name": "行政法",
            "description": "行政法律法规",
            "icon": "🏛️",
            "articles_count": 328
        }
    ]
    return {
        "success": True, 
        "data": categories,
        "database_info": db_info
    }

@app.post("/api/vector-search")
async def vector_search(request: VectorSearchRequest):
    """向量搜索API - 专门用于向量搜索"""
    try:
        if not request.keyword:
            return {
                "success": False,
                "message": "请输入搜索关键词"
            }
        
        # 执行向量搜索
        results = search_service.search_by_keyword(request.keyword, limit=request.limit)
        
        return {
            "success": True,
            "data": {
                "results": results,
                "total": len(results),
                "keyword": request.keyword,
                "search_type": "vector"
            }
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": f"搜索失败: {str(e)}"
        }

@app.get("/api/database-info")
async def get_database_info():
    """获取数据库信息"""
    try:
        info = search_service.get_database_info()
        return {
            "success": True,
            "data": info
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"获取数据库信息失败: {str(e)}"
        }

@app.post("/api/legal-articles/search")
async def search_legal_articles(request: dict):
    """搜索法律条文 - 集成向量搜索"""
    try:
        keyword = request.get("keyword", "")
        category = request.get("category", "")
        limit = request.get("limit", 20)
        
        if not keyword:
            return {
                "success": False,
                "message": "请输入搜索关键词"
            }
        
        # 使用向量搜索
        vector_results = search_service.search_by_keyword(keyword, limit=limit)
        
        # 转换为前端期望的格式
        articles = []
        for i, result in enumerate(vector_results):
            # 提取条文号
            article_id = result['metadata'].get('article_id', '')
            if not article_id:
                # 从内容中提取条文号
                content = result['content']
                if '第' in content and '条' in content:
                    try:
                        start = content.find('第')
                        end = content.find('条', start) + 1
                        if start != -1 and end != -1:
                            article_id = content[start:end]
                    except:
                        article_id = f"条文{i+1}"
            
            # 提取章节信息
            content = result['content']
            chapter = ""
            if '第' in content and '章' in content:
                try:
                    parts = content.split('》')[1].strip() if '》' in content else content
                    if '第' in parts and '章' in parts:
                        chapter_start = parts.find('第')
                        chapter_end = parts.find('章', chapter_start) + 1
                        if chapter_start != -1 and chapter_end != -1:
                            chapter = parts[chapter_start:chapter_end]
                except:
                    pass
            
            # 清理内容，去掉重复的法律名称
            clean_content = result['pure_text']
            if '》' in clean_content:
                clean_content = clean_content.split('》', 1)[1].strip()
            
            article = {
                "id": i + 1,
                "title": article_id,
                "content": clean_content,
                "law_name": result['metadata'].get('law_name', '中华人民共和国民法典'),
                "chapter": chapter,
                "effective_date": "2021-01-01",
                "similarity": result.get('similarity', 0.0),
                "match_type": result.get('match_type', 'vector')
            }
            articles.append(article)
        
        return {
            "success": True,
            "data": {
                "articles": articles,
                "total": len(articles),
                "search_type": "vector_search",
                "keyword": keyword
            }
        }
        
    except Exception as e:
        # 如果向量搜索失败，回退到模拟数据
        return await search_legal_articles_fallback(request)

async def search_legal_articles_fallback(request: dict):
    """法律条文搜索的回退方案（原有的模拟数据）"""
    try:
        keyword = request.get("keyword", "")
        category = request.get("category", "")
        
        # 模拟法律条文数据库
        all_articles = [
            {
                "id": 1,
                "title": "第十九条 试用期规定",
                "content": "劳动合同期限三个月以上不满一年的，试用期不得超过一个月；劳动合同期限一年以上不满三年的，试用期不得超过二个月；三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。",
                "law_name": "劳动合同法",
                "chapter": "第二章 劳动合同的订立",
                "effective_date": "2008-01-01",
                "category_id": 2,
                "keywords": ["试用期", "劳动合同", "期限"]
            },
            {
                "id": 2,
                "title": "第二十条 试用期工资",
                "content": "劳动者在试用期的工资不得低于本单位相同岗位最低档工资或者劳动合同约定工资的百分之八十，并不得低于用人单位所在地的最低工资标准。",
                "law_name": "劳动合同法",
                "chapter": "第二章 劳动合同的订立",
                "effective_date": "2008-01-01",
                "category_id": 2,
                "keywords": ["试用期", "工资", "最低工资"]
            },
            {
                "id": 3,
                "title": "第一千零七十六条 协议离婚",
                "content": "夫妻双方自愿离婚的，应当签订书面离婚协议，并亲自到婚姻登记机关申请离婚登记。离婚协议应当载明双方自愿离婚的意思表示和对子女抚养、财产以及债务处理等事项协商一致的意见。",
                "law_name": "民法典",
                "chapter": "第五编 婚姻家庭",
                "effective_date": "2021-01-01",
                "category_id": 1,
                "keywords": ["离婚", "协议", "婚姻", "子女抚养", "财产"]
            }
        ]
        
        # 根据关键词和分类筛选
        filtered_articles = []
        
        for article in all_articles:
            # 分类筛选
            if category and article["category_id"] != category:
                continue
                
            # 关键词筛选
            if keyword:
                match_found = False
                # 在标题、内容、关键词中搜索 (不区分大小写)
                if (keyword in article["title"] or 
                    keyword in article["content"] or 
                    keyword in article["law_name"] or
                    any(keyword in kw for kw in article["keywords"])):
                    match_found = True
                
                if not match_found:
                    continue
            
            # 移除内部字段
            result_article = {k: v for k, v in article.items() if k not in ["category_id", "keywords"]}
            filtered_articles.append(result_article)
        
        return {
            "success": True,
            "data": {
                "articles": filtered_articles,
                "total": len(filtered_articles),
                "search_type": "fallback",
                "keyword": keyword
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
@app.get("/api/user/profile")
async def get_user_profile():
    """获取用户资料"""
    return {
        "success": True,
        "data": {
            "id": 1,
            "phone": "13800138000",
            "nickname": "测试用户",
            "avatar": "",
            "create_time": "2024-01-01T00:00:00Z",
            "document_count": 5,
            "conversation_count": 12,
            "usage_days": 30
        }
    }

@app.put("/api/user/profile")
async def update_user_profile(request: dict):
    """更新用户资料"""
    try:
        nickname = request.get("nickname", "")
        
        return {
            "success": True,
            "message": "资料更新成功",
            "data": {
                "nickname": nickname
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/user/profile")
async def update_user_profile(request: dict):
    """更新用户资料"""
    try:
        nickname = request.get("nickname", "")
        
        return {
            "success": True,
            "message": "资料更新成功",
            "data": {
                "nickname": nickname
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    print("🚀 启动最简化版法义AI助手后端服务...")
    print("📍 服务地址: http://localhost:8001")
    print("📖 API文档: http://localhost:8001/docs")
    print("🧪 测试账号: 13800138000 / 123456")
    print("🔍 向量搜索: 已集成ChromaDB向量数据库")
    print("=" * 50)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )