"""
FastAPI 主应用入口
配置CORS、路由、中间件等
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("=" * 60)
    logger.info("法律AI系统 FastAPI 后端启动中...")
    logger.info("=" * 60)
    
    # 初始化数据库
    try:
        from api.database import init_db
        init_db()
        logger.info("[OK] 数据库初始化成功")
    except Exception as e:
        logger.error(f"[ERROR] 数据库初始化失败: {e}", exc_info=True)
        logger.warning("继续启动服务，部分功能可能受限")
        # 不抛出异常，继续启动服务
    
    # 验证配置
    try:
        db_path = get_config('database.vector_db.path')
        logger.info(f"[OK] 向量数据库路径: {db_path}")
        
        api_key = get_config('api.zhipu.api_key')
        if api_key:
            logger.info(f"[OK] 智谱AI API Key: {api_key[:10]}...")
        else:
            logger.warning("[WARNING] 智谱AI API Key未配置")
        
        logger.info("[OK] FastAPI 应用启动成功")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"❌ 启动失败: {e}", exc_info=True)
        raise
    
    yield
    
    # 关闭时执行
    logger.info("FastAPI 应用正在关闭...")
    try:
        from api.database import close_db
        close_db()
    except Exception as e:
        logger.error(f"数据库关闭异常: {e}")


# 创建FastAPI应用
app = FastAPI(
    title="法律AI系统 API",
    description="提供法律问答、文书生成等智能法律服务",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)


# ==================== CORS配置 ====================
# 支持uniapp和前端跨域请求
# 强制启用CORS，允许所有来源
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有HTTP方法
    allow_headers=["*"],  # 允许所有请求头
    expose_headers=["*"]  # 暴露所有响应头
)
logger.info("[OK] CORS中间件已配置（允许所有来源）")


# ==================== 添加全局OPTIONS处理 ====================
@app.options("/{full_path:path}")
async def options_handler(full_path: str):
    """处理所有OPTIONS预检请求"""
    return JSONResponse(
        content={"message": "OK"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Max-Age": "3600"
        }
    )


# ==================== 添加CORS响应头中间件 ====================
@app.middleware("http")
async def add_cors_headers(request: Request, call_next):
    """确保所有响应都包含CORS头（包括错误响应）"""
    response = await call_next(request)
    
    # 添加CORS头到所有响应
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    response.headers["Access-Control-Allow-Methods"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    response.headers["Access-Control-Expose-Headers"] = "*"
    
    return response


# ==================== Gzip压缩中间件 ====================
# 优化数据传输速度，减少带宽占用
from fastapi.middleware.gzip import GZipMiddleware

app.add_middleware(
    GZipMiddleware,
    minimum_size=1000  # 大于1KB的响应才压缩
)
logger.info("[OK] Gzip压缩中间件已配置")


# ==================== 全局异常处理 ====================
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """处理请求验证错误（Pydantic）"""
    errors = exc.errors()
    
    # 提取第一个错误信息
    first_error = errors[0] if errors else {}
    field = first_error.get('loc', [])[-1] if first_error.get('loc') else 'unknown'
    msg = first_error.get('msg', '验证失败')
    
    # 特殊处理密码验证错误
    if 'password' in str(field).lower() and '密码必须包含' in msg:
        error_code = 'WEAK_PASSWORD'
        error_message = '密码强度不足：需包含大写字母、小写字母、数字中的至少两种'
    elif 'email' in str(field).lower():
        error_code = 'INVALID_EMAIL'
        error_message = '邮箱格式不正确'
    elif 'username' in str(field).lower():
        error_code = 'INVALID_USERNAME'
        error_message = '用户名格式不正确（3-50字符）'
    else:
        error_code = 'VALIDATION_ERROR'
        error_message = msg
    
    logger.warning(f"请求验证失败: {field} - {msg}")
    
    return JSONResponse(
        status_code=422,
        content={
            "detail": {
                "code": error_code,
                "message": error_message,
                "field": field
            }
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    logger.error(f"未捕获的异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "message": "服务器内部错误",
            "data": None,
            "error": str(exc) if get_config('server.debug', False) else None
        }
    )


# ==================== 健康检查 ====================
@app.get("/", tags=["系统"])
async def root():
    """根路径 - API信息"""
    return {
        "name": "法律AI系统 API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health", tags=["系统"])
async def health_check():
    """健康检查接口"""
    try:
        # 检查向量数据库
        db_path = Path(get_config('database.vector_db.path'))
        db_exists = db_path.exists()
        
        # 检查API密钥
        api_key = get_config('api.zhipu.api_key')
        api_configured = bool(api_key and not api_key.startswith('${'))
        
        return {
            "status": "healthy",
            "checks": {
                "database": "ok" if db_exists else "error",
                "api_key": "ok" if api_configured else "error"
            }
        }
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )


# ==================== API路由 ====================
# 导入路由
from api.routers import (
    auth_router,
    qa_router,
    document_router,
    upload_router,
    feedback_router,
    law_search_router,
    chat_router,
    document_ai_router
)
from api.routers.contract_review import router as contract_review_router
from api.routers.document_generator import router as document_generator_router, document_router as frontend_document_router
from api.routers.evidence import router as evidence_router
from api.routers.personal_center import router as personal_center_router
from api.routers.ai_analysis import router as ai_analysis_router
from api.routers.law_detail import router as law_detail_router
# 证据链相关路由
from api.routers.evidence_chain import router as evidence_chain_router
from api.routers.evidence_validity import router as evidence_validity_router
from api.routers.evidence_effectiveness import router as evidence_effectiveness_router
# 暂时注释掉有编码问题的路由导入
# from api.routers.evidence_position import router as evidence_position_router
# from api.routers.case_type_knowledge import router as case_type_knowledge_router
# from api.routers.standard_evidence_catalog import router as standard_evidence_catalog_router

# 注册路由
app.include_router(auth_router)
app.include_router(qa_router)
app.include_router(document_router)
app.include_router(upload_router)
app.include_router(feedback_router)
app.include_router(law_search_router)
app.include_router(chat_router)
app.include_router(law_detail_router)
app.include_router(contract_review_router)
app.include_router(document_generator_router)
app.include_router(frontend_document_router)  # 前端兼容路由（/api/v1/document/preview 和 /api/v1/document/generate/direct）
app.include_router(evidence_router)  # 证据管理路由
app.include_router(personal_center_router)  # 个人中心路由（42个接口）
app.include_router(ai_analysis_router)  # AI分析路由（ASR、实体提取、隐私脱敏等）
app.include_router(evidence_chain_router)  # 证据链分析路由（构建、时序图、关系图谱）
app.include_router(evidence_validity_router)  # 证据效力分析路由（三性分析、场景判定、冲突检测）
app.include_router(evidence_effectiveness_router)  # 证据效力评估路由（稳定评分、批量评估）
app.include_router(document_ai_router)  # 文档AI智能分析路由（文件上传+AI分析）
# 暂时注释掉有编码问题的路由
# app.include_router(evidence_position_router)  # 证据位管理路由（标注、分析、覆盖情况）
# app.include_router(case_type_knowledge_router)  # 案由知识库路由（案由识别、知识查询、证据要求）
# app.include_router(standard_evidence_catalog_router)  # 标准证据目录路由（生成、预览、下载）

logger.info("[OK] 所有API路由已注册")

# ==================== 静态文件服务 ====================
# 配置前端静态文件服务
frontend_dir = project_root.parent.parent / "front" / "src"
logger.info(f"[DEBUG] 检查前端目录: {frontend_dir}")
if frontend_dir.exists():
    logger.info(f"[DEBUG] 前端目录存在，配置静态文件服务")
    app.mount("/front", StaticFiles(directory=str(frontend_dir)), name="front")
    logger.info(f"[OK] 静态文件服务已配置: {frontend_dir}")
else:
    logger.warning(f"[WARNING] 前端目录不存在: {frontend_dir}")


if __name__ == "__main__":
    import uvicorn
    
    # 从配置读取服务器参数
    host = get_config('server.host', '0.0.0.0')
    port = 8001  # 硬编码端口为8001
    debug = get_config('server.debug', False)
    reload = get_config('server.reload', False)
    
    logger.info(f"启动服务器: http://{host}:{port}")
    logger.info(f"API文档: http://{host}:{port}/docs")
    
    uvicorn.run(
        "api.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info" if not debug else "debug"
    )
