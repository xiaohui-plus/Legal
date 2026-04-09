#!/usr/bin/env python3
"""
简化版后端服务 - 用于测试前端
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from typing import Optional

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

class ChatResponse(BaseModel):
    success: bool
    response: str

class LoginRequest(BaseModel):
    phone: str
    password: str

class LoginResponse(BaseModel):
    success: bool
    token: Optional[str] = None
    user: Optional[dict] = None
    message: Optional[str] = None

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

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """聊天接口"""
    try:
        # 模拟AI回复
        response_text = f"您好！关于您提到的「{request.message}」，这是一个法律相关的问题。\n\n根据相关法律法规，我建议您：\n\n1. 首先了解相关的法律条文\n2. 收集相关证据材料\n3. 如有需要，可以咨询专业律师\n\n如果您需要生成相关的法律文书，可以使用我们的文书生成功能。还有其他问题吗？"
        
        return ChatResponse(success=True, response=response_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """登录接口"""
    try:
        # 验证测试账号
        if request.phone == "13800138000" and request.password == "123456":
            return LoginResponse(
                success=True,
                token="mock_token_123456",
                user=MOCK_USER,
                message="登录成功"
            )
        else:
            return LoginResponse(
                success=False,
                message="手机号或密码错误"
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/register", response_model=LoginResponse)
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
        
        return LoginResponse(
            success=True,
            token="mock_token_new_user",
            user=new_user,
            message="注册成功"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/templates")
async def get_templates():
    """获取文书模板列表"""
    templates = [
        {
            "id": 1,
            "title": "租赁合同",
            "description": "房屋租赁合同模板",
            "type": "contract",
            "icon": "🏠",
            "usage": 156
        },
        {
            "id": 2,
            "title": "劳动合同",
            "description": "标准劳动合同模板",
            "type": "contract", 
            "icon": "💼",
            "usage": 89
        },
        {
            "id": 3,
            "title": "离婚协议",
            "description": "离婚协议书模板",
            "type": "agreement",
            "icon": "📋",
            "usage": 67
        }
    ]
    return {"success": True, "data": templates}

if __name__ == "__main__":
    print("🚀 启动简化版法义AI助手后端服务...")
    print("📍 服务地址: http://localhost:8001")
    print("📖 API文档: http://localhost:8001/docs")
    print("🧪 测试账号: 13800138000 / 123456")
    print("=" * 50)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8001,
        log_level="info"
    )