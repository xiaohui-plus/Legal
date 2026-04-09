#!/usr/bin/env python3
"""
简化的法律AI后端启动脚本
避免复杂依赖，只提供基本的API服务
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import uvicorn
import json
import logging
import asyncio
from datetime import datetime
from legal_ai_enhanced import get_enhanced_legal_response

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="法律AI助手API - 增强版", version="2.0.0")

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求模型
class QuestionRequest(BaseModel):
    question: str
    session_id: str = None

class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    password: str
    email: str

# 响应模型
class ApiResponse(BaseModel):
    code: int
    message: str
    data: dict = None

def get_legal_response(question: str) -> str:
    """根据问题关键词返回相应的法律建议 - 使用增强版AI"""
    try:
        # 使用增强版法律AI系统
        return get_enhanced_legal_response(question)
    except Exception as e:
        logger.error(f"增强版AI处理失败: {str(e)}")
        # 降级到简单版本
        return get_simple_legal_response(question)

def get_simple_legal_response(question: str) -> str:
    """简单版法律回复（降级方案）"""
    question_lower = question.lower()
    
    # 基础关键词匹配
    if any(word in question_lower for word in ["劳动", "工作", "试用期", "工资"]):
        return "根据《劳动合同法》相关规定，建议您收集相关证据材料，必要时咨询专业律师。"
    elif any(word in question_lower for word in ["离婚", "婚姻", "夫妻"]):
        return "根据《民法典》婚姻家庭编相关规定，建议您了解协议离婚和诉讼离婚的不同程序。"
    elif any(word in question_lower for word in ["借", "欠", "债"]):
        return "根据《民法典》合同编相关规定，即使没有书面借条，借贷关系也可能成立，建议收集相关证据。"
    elif any(word in question_lower for word in ["熊猫", "野生动物"]):
        return "野生动物受法律严格保护，任何伤害行为都可能构成犯罪，请严格遵守相关法律法规。"
    else:
        return "感谢您的咨询。建议您：1.收集相关证据材料；2.咨询专业律师获取详细建议；3.了解相关法律法规。本解答仅为法律分析，不构成正式法律意见。"

@app.get("/")
async def root():
    return {"message": "法律AI助手API服务正在运行", "version": "1.0.0"}

@app.post("/api/v1/qa/ask-stream")
async def ask_question_stream(request: QuestionRequest):
    """流式法律问答接口"""
    async def generate_response():
        try:
            logger.info(f"收到流式问题: {request.question}")
            
            # 生成回答
            answer = get_legal_response(request.question)
            
            # 发送开始标记
            yield f"data: {json.dumps({'type': 'start', 'session_id': request.session_id or f'session_{datetime.now().timestamp()}'})}\n\n"
            
            # 逐字发送回答
            for i, char in enumerate(answer):
                await asyncio.sleep(0.03)  # 控制打字速度，30ms一个字符
                chunk_data = {
                    'type': 'chunk',
                    'content': char,
                    'index': i
                }
                yield f"data: {json.dumps(chunk_data)}\n\n"
            
            # 发送结束标记
            end_data = {
                'type': 'end',
                'timestamp': datetime.now().isoformat()
            }
            yield f"data: {json.dumps(end_data)}\n\n"
            
        except Exception as e:
            logger.error(f"流式处理问题时出错: {str(e)}")
            error_data = {
                'type': 'error',
                'message': '抱歉，服务暂时不可用，请稍后重试。'
            }
            yield f"data: {json.dumps(error_data)}\n\n"
    
    return StreamingResponse(
        generate_response(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "*",
        }
    )

@app.post("/api/v1/qa/ask")
async def ask_question(request: QuestionRequest):
    """法律问答接口"""
    start_time = datetime.now()
    try:
        logger.info(f"收到问题: {request.question}")
        
        # 生成回答
        answer = get_legal_response(request.question)
        
        # 计算处理时间
        processing_time = (datetime.now() - start_time).total_seconds()
        logger.info(f"问题处理完成，耗时: {processing_time:.3f}秒")
        
        response_data = {
            "answer": answer,
            "session_id": request.session_id or f"session_{datetime.now().timestamp()}",
            "timestamp": datetime.now().isoformat(),
            "processing_time": processing_time
        }
        
        return ApiResponse(
            code=200,
            message="success",
            data=response_data
        )
        
    except Exception as e:
        processing_time = (datetime.now() - start_time).total_seconds()
        logger.error(f"处理问题时出错: {str(e)}, 耗时: {processing_time:.3f}秒")
        raise HTTPException(status_code=500, detail="服务器内部错误")

@app.post("/api/v1/auth/login")
async def login(request: LoginRequest):
    """用户登录接口"""
    try:
        # 简单的模拟登录验证
        if request.username == "admin" and request.password == "admin":
            response_data = {
                "user_id": "1",
                "username": request.username,
                "access_token": f"token_{datetime.now().timestamp()}"
            }
            return ApiResponse(
                code=200,
                message="登录成功",
                data=response_data
            )
        else:
            raise HTTPException(status_code=401, detail="用户名或密码错误")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"登录时出错: {str(e)}")
        raise HTTPException(status_code=500, detail="服务器内部错误")

@app.post("/api/v1/auth/register")
async def register(request: RegisterRequest):
    """用户注册接口"""
    try:
        # 简单的模拟注册
        response_data = {
            "user_id": f"user_{datetime.now().timestamp()}",
            "username": request.username,
            "email": request.email
        }
        return ApiResponse(
            code=201,
            message="注册成功",
            data=response_data
        )
        
    except Exception as e:
        logger.error(f"注册时出错: {str(e)}")
        raise HTTPException(status_code=500, detail="服务器内部错误")

@app.get("/api/v1/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "legal-ai-backend"
    }

if __name__ == "__main__":
    print("启动法律AI助手后端服务...")
    print("API文档地址: http://localhost:8001/docs")
    print("健康检查: http://localhost:8001/api/v1/health")
    
    uvicorn.run(
        "start_simple:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )