"""
标准证据目录API路由
提供证据目录生成、预览、下载等接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional

from api.database import get_db
from api.services.standard_evidence_catalog_service import StandardEvidenceCatalogService
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/evidence",
    tags=["标准证据目录"]
)


# ==================== 请求模型 ====================

class GenerateCatalogRequest(BaseModel):
    """生成证据目录请求"""
    court_format: str = Field(default="standard", description="法院格式（standard/beijing/shanghai/guangzhou）")
    include_description: bool = Field(default=True, description="是否包含证据描述")


# ==================== API接口 ====================

@router.post("/generate-catalog/{case_id}")
async def generate_catalog(
    case_id: int,
    request: GenerateCatalogRequest,
    db: Session = Depends(get_db)
):
    """
    生成证据目录
    
    根据案件ID生成标准证据目录，自动整理证据信息
    
    **参数**:
    - case_id: 案件ID
    
    **请求体**:
    ```json
    {
        "court_format": "standard",
        "include_description": true
    }
    ```
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "证据目录生成成功",
        "data": {
            "catalog_id": 123,
            "case_name": "民间借贷纠纷",
            "case_number": "(2024)京0108民初12345号",
            "plaintiff": "张三",
            "defendant": "李四",
            "evidence_count": 5,
            "evidence_list": [
                {
                    "序号": 1,
                    "证据名称": "借条",
                    "证据类型": "书证",
                    "证明目的": "证明借款合意、款项交付",
                    "页数/份数": "1页",
                    "备注": ""
                }
            ],
            "court_format": "standard",
            "generated_time": "2024-02-11T10:30:00"
        }
    }
    ```
    """
    try:
        service = StandardEvidenceCatalogService(db)
        result = service.generate_catalog(
            case_id=case_id,
            court_format=request.court_format,
            include_description=request.include_description
        )
        
        return {
            "code": 200,
            "message": "证据目录生成成功",
            "data": result
        }
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"生成证据目录失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"生成证据目录失败: {str(e)}")


@router.get("/catalog/preview/{catalog_id}")
async def preview_catalog(
    catalog_id: int,
    db: Session = Depends(get_db)
):
    """
    预览证据目录
    
    获取已生成的证据目录详细信息
    
    **参数**:
    - catalog_id: 证据目录ID
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "获取成功",
        "data": {
            "catalog_id": 123,
            "case_id": 456,
            "evidence_list": [...],
            "court_format": "standard",
            "generated_time": "2024-02-11T10:30:00",
            "case_name": "民间借贷纠纷",
            "case_number": "(2024)京0108民初12345号",
            "plaintiff": "张三",
            "defendant": "李四"
        }
    }
    ```
    """
    try:
        service = StandardEvidenceCatalogService(db)
        result = service.get_catalog_preview(catalog_id)
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": result
        }
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"获取证据目录预览失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取证据目录预览失败: {str(e)}")


@router.get("/catalog/download/{catalog_id}")
async def download_catalog(
    catalog_id: int,
    format: str = Query(default="docx", description="文件格式（docx/pdf）"),
    db: Session = Depends(get_db)
):
    """
    下载证据目录
    
    下载证据目录Word文档或PDF文件
    
    **参数**:
    - catalog_id: 证据目录ID
    - format: 文件格式（docx/pdf），默认docx
    
    **返回**:
    - 文件下载
    """
    try:
        service = StandardEvidenceCatalogService(db)
        
        if format.lower() == "docx":
            # 生成Word文档
            filepath = service.generate_word_document(catalog_id)
            
            return FileResponse(
                path=filepath,
                filename=f"证据目录_{catalog_id}.docx",
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
        
        elif format.lower() == "pdf":
            # TODO: 实现PDF生成
            raise HTTPException(status_code=501, detail="PDF格式暂未实现")
        
        else:
            raise HTTPException(status_code=400, detail=f"不支持的文件格式: {format}")
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"下载证据目录失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"下载证据目录失败: {str(e)}")

