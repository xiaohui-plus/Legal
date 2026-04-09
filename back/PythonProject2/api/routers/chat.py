"""
简化的聊天API路由
为前端提供简单的聊天接口
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Dict, Any
import time
import random
import asyncio

from logger import get_logger
from api_client import get_qwen_client, get_tencent_yuanqi_client, get_delilegal_client

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["聊天"]
)


class ChatRequest(BaseModel):
    message: str
    conversation_id: str = "default"
    model: str = "zhipu"  # zhipu、tencent_yuanqi 或 delilegal


class ChatResponse(BaseModel):
    success: bool
    response: str
    conversation_id: str
    timestamp: float


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    简化的聊天接口
    
    - **message**: 用户消息
    - **conversation_id**: 对话ID
    - **model**: 模型选择 (zhipu、tencent_yuanqi 或 delilegal)
    
    返回AI回复
    """
    try:
        logger.info(f"收到聊天请求: {request.message[:50]}... (模型: {request.model})")
        
        # 模拟处理时间
        await asyncio.sleep(0.5 + random.random())
        
        # 根据选择的模型生成回复
        if request.model == "tencent_yuanqi":
            # 使用腾讯元器智能体
            response = generate_tencent_yuanqi_response(request.message)
        elif request.model == "delilegal":
            # 使用得理AI
            response = generate_delilegal_response(request.message)
        else:
            # 默认使用智谱AI
            response = generate_zhipu_response(request.message)
        
        return ChatResponse(
            success=True,
            response=response,
            conversation_id=request.conversation_id,
            timestamp=time.time()
        )
        
    except Exception as e:
        logger.error(f"聊天处理异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="聊天处理失败，请稍后重试"
        )


def generate_zhipu_response(message: str) -> str:
    """使用智谱AI生成法律回复"""
    try:
        client = get_qwen_client()
        messages = [
            {
                "role": "user",
                "content": f"你是一位专业的中国法律顾问助手，需要根据用户的问题提供专业的法律分析和建议。用户的问题是：{message}"
            }
        ]
        response = client.create_chat_completion(messages)
        return response
    except Exception as e:
        logger.error(f"智谱AI调用失败: {e}")
        # 回退到默认回复
        return generate_legal_response(message)


def generate_tencent_yuanqi_response(message: str) -> str:
    """使用腾讯元器智能体生成法律回复"""
    try:
        client = get_tencent_yuanqi_client()
        # 直接传递用户的原始问题，不添加额外的提示词
        messages = [
            {
                "role": "user",
                "content": message
            }
        ]
        response = client.create_chat_completion(messages)
        # 直接返回响应，不添加任何前缀
        return response
    except Exception as e:
        logger.error(f"腾讯元器调用失败: {e}")
        # 回退到默认回复
        return generate_legal_response(message)


def generate_delilegal_response(message: str) -> str:
    """使用得理AI生成法律回复"""
    try:
        client = get_delilegal_client()
        # 直接传递用户的原始问题，不添加额外的提示词
        messages = [
            {
                "role": "user",
                "content": message
            }
        ]
        response = client.create_chat_completion(messages)
        # 直接返回响应，不添加任何前缀
        return response
    except Exception as e:
        logger.error(f"得理AI调用失败: {e}")
        # 回退到默认回复
        return generate_legal_response(message)


def generate_legal_response(message: str) -> str:
    """生成专业的法律回复"""
    
    # 根据关键词生成不同类型的回复
    if any(keyword in message for keyword in ["劳动", "合同", "试用期", "工资", "加班"]):
        return "劳动法律分析：\n\n根据您提到的劳动相关问题，我为您提供以下法律分析：\n\n适用法律条文：\n• 《劳动合同法》第19条：试用期规定\n• 《劳动法》第36条：工作时间规定\n• 《工资支付暂行规定》：工资支付标准\n\n具体分析：\n1. 试用期规定：劳动合同期限三个月以上不满一年的，试用期不得超过一个月；劳动合同期限一年以上不满三年的，试用期不得超过二个月；三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。\n\n2. 权利保护：\n   • 试用期内工资不得低于本单位相同岗位最低档工资的80%\n   • 试用期内用人单位不得随意解除劳动合同\n   • 加班应支付加班费，标准为平时工资的150%-300%\n\n建议措施：\n• 保留劳动合同、工资条等重要证据\n• 如遇违法情况，可向劳动监察部门投诉\n• 必要时申请劳动仲裁维护合法权益\n\n温馨提示：\n以上分析仅供参考，具体情况建议咨询专业劳动法律师。"

    elif any(keyword in message for keyword in ["离婚", "婚姻", "财产", "抚养", "赡养"]):
        return "婚姻家庭法律分析：\n\n针对您的婚姻家庭法律问题，我提供以下专业分析：\n\n适用法律条文：\n• 《民法典》婚姻家庭编相关条款\n• 《最高人民法院关于适用〈民法典〉婚姻家庭编的解释》\n\n具体分析：\n1. 离婚条件：\n   • 协议离婚：双方自愿，对子女抚养、财产分割达成一致\n   • 诉讼离婚：感情确已破裂，调解无效的情形\n\n2. 财产分割原则：\n   • 夫妻共同财产平等分割\n   • 照顾子女、女方和无过错方权益\n   • 个人财产归个人所有\n\n3. 子女抚养：\n   • 以有利于子女身心健康为原则\n   • 抚养费标准一般为月收入的20%-30%\n\n实务建议：\n• 收集夫妻共同财产证据\n• 保存有利于子女抚养的相关材料\n• 如有家庭暴力等情况，及时报警并保留证据\n\n后续建议：\n建议您详细咨询婚姻家庭专业律师，制定最适合的解决方案。"

    elif any(keyword in message for keyword in ["交通", "事故", "赔偿", "保险", "责任"]):
        return "交通事故法律分析：\n\n关于您的交通事故相关问题，我提供以下法律指导：\n\n适用法律条文：\n• 《道路交通安全法》\n• 《机动车交通事故责任强制保险条例》\n• 《最高人民法院关于审理道路交通事故损害赔偿案件适用法律若干问题的解释》\n\n责任认定原则：\n1. 全责：违反交通规则，负事故全部责任\n2. 主责：违法行为在事故中起主要作用\n3. 同责：双方违法行为作用相当\n4. 次责：违法行为在事故中起次要作用\n5. 无责：无违法行为或违法行为与事故无因果关系\n\n赔偿项目：\n• 医疗费、护理费、交通费等直接损失\n• 误工费、营养费、住院伙食补助费\n• 残疾赔偿金、精神损害抚慰金（如适用）\n• 财产损失：车辆维修费、物品损失等\n\n处理建议：\n• 及时报警，保护现场，配合调查\n• 收集证据：现场照片、监控录像、证人证言\n• 保留医疗费用票据和相关诊断证明\n• 与保险公司及时联系，启动理赔程序\n\n温馨提示：\n交通事故处理涉及多方利益，建议委托专业律师协助处理。"

    else:
        return "法律咨询回复：\n\n感谢您的咨询，根据您描述的情况，我为您提供以下法律分析：\n\n问题性质判断：\n您遇到的问题涉及相关法律关系，需要根据具体情况进行分析。\n\n一般处理原则：\n1. 证据收集：收集所有相关的书面材料、电子证据等\n2. 法律适用：确定适用的法律法规和相关司法解释\n3. 权利救济：选择合适的维权途径和解决方案\n\n建议步骤：\n• 详细梳理事实经过和争议焦点\n• 收集和整理相关证据材料\n• 咨询专业律师获取具体指导\n• 根据情况选择协商、调解或诉讼方式\n\n风险提示：\n⚠️ 注意相关时效期间，避免权利消灭\n⚠️ 保存好所有相关证据材料\n⚠️ 重要事项建议咨询专业律师\n\n后续建议：\n如需更详细的法律分析，请提供更具体的案情信息，或咨询专业律师获取针对性建议。\n\n免责声明：\n以上内容仅供参考，不构成具体的法律建议。具体案件请咨询专业律师。"

@router.get("/version")
async def get_version():
    """获取API版本信息"""
    return {
        "version": "1.0.0",
        "name": "法义AI助手API",
        "description": "专业的法律咨询和文书生成服务",
        "timestamp": time.time()
    }


# 添加健康检查路由
@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "法义AI助手",
        "timestamp": time.time(),
        "version": "1.0.0"
    }