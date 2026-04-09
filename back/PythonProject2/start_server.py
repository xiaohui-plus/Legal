
"""
启动服务器脚本
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional

# 创建FastAPI应用
app = FastAPI(
    title="法律AI系统 API",
    description="提供法律问答、文书生成等智能法律服务",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求模型
class LegalQuestionRequest(BaseModel):
    question: str
    session_id: Optional[str] = None
    top_k: int = 3
    include_similar_cases: bool = True

# 健康检查接口
@app.get("/health")
def health_check():
    return {"status": "healthy"}

# 根路径
@app.get("/")
def root():
    return {
        "name": "法律AI系统 API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }

# QA接口
@app.post("/api/qa/ask", response_model=Dict[str, Any])
def ask_question(request: LegalQuestionRequest):
    """
    提交法律问题
    """
    return {
        "code": 200,
        "message": "问答成功",
        "data": {
            "answer": f"这是对问题\"{request.question}\"的测试回答。\n\n在实际系统中，这里会返回详细的法律分析，包括推理过程、核心结论、法律依据和行动建议。",
            "session_id": request.session_id or "test_session",
            "response_time": 1.23,
            "relevant_laws": [
                {
                    "law_name": "中华人民共和国民法典",
                    "article": "第710条",
                    "content": "承租人按照约定的方法或者根据租赁物的性质使用租赁物，致使租赁物受到损耗的，不承担赔偿责任。"
                }
            ],
            "similar_cases": [
                {
                    "case_id": "case_001",
                    "title": "房屋租赁合同纠纷案例",
                    "summary": "租户因房屋设施损坏与房东产生纠纷，法院依据民法典相关条款判决租户不承担赔偿责任。"
                }
            ]
        },
        "skip_history": True,
        "guest_mode": True
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "start_server:app",
        host="0.0.0.0",
        port=8001,
        reload=False,
        log_level="info"
    )
