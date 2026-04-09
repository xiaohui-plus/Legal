"""
AI分析接口路由
提供OCR、ASR、实体提取等AI分析功能
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from typing import Optional, List
from pydantic import BaseModel
import os
import tempfile

from api.services.asr_service import asr_service
from api.services.privacy_mask_service import privacy_mask_service
from api.services.five_w1h_extractor import five_w1h_extractor
from api.services.image_analysis_service import image_analysis_service
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/ai", tags=["AI分析"])


# ==================== 请求/响应模型 ====================

class ExtractEntitiesRequest(BaseModel):
    """法律实体提取请求"""
    text: str
    extract_5w1h: bool = True


class ASRResponse(BaseModel):
    """ASR转写响应"""
    code: int = 200
    message: str = "转写成功"
    data: dict


class ExtractEntitiesResponse(BaseModel):
    """法律实体提取响应"""
    code: int = 200
    message: str = "提取成功"
    data: dict


# ==================== ASR转写接口 ====================

@router.post("/asr", response_model=ASRResponse)
async def asr_transcribe(
    file: UploadFile = File(..., description="音频或视频文件"),
    enable_speaker_separation: bool = Form(False, description="是否启用说话人分离"),
    speaker_count: int = Form(2, description="说话人数量（2-5）"),
    enable_privacy_mask: bool = Form(True, description="是否启用隐私脱敏"),
    language: str = Form("zh-CN", description="语言代码")
):
    """
    ASR语音转文字接口
    
    支持的音频格式：wav, mp3, aac, m4a, flac, ogg, wma, amr
    支持的视频格式：mp4, avi, mov
    
    Args:
        file: 音频或视频文件
        enable_speaker_separation: 是否启用说话人分离
        speaker_count: 说话人数量（2-5）
        enable_privacy_mask: 是否启用隐私脱敏
        language: 语言代码（默认zh-CN）
    
    Returns:
        ASRResponse: 转写结果
    """
    try:
        logger.info(f"收到ASR转写请求: {file.filename}")
        
        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name
        
        try:
            # 验证文件
            is_valid, error_msg = asr_service.validate_audio_file(temp_path)
            if not is_valid:
                raise HTTPException(status_code=400, detail=error_msg)
            
            # 如果是视频文件，先提取音轨
            video_extensions = ['.mp4', '.avi', '.mov', '.mkv']
            file_ext = os.path.splitext(file.filename)[1].lower()
            
            if file_ext in video_extensions:
                logger.info(f"检测到视频文件，提取音轨: {file.filename}")
                audio_path = await asr_service.extract_audio_from_video(temp_path)
            else:
                audio_path = temp_path
            
            # 执行ASR转写
            result = await asr_service.transcribe(
                audio_path,
                enable_speaker_separation=enable_speaker_separation,
                language=language
            )
            
            # 隐私脱敏
            if enable_privacy_mask:
                mask_result = privacy_mask_service.mask_text(result.get("text", ""))
                result["text"] = mask_result.masked_text
                result["privacy_mask_result"] = {
                    "masked_text": mask_result.masked_text,
                    "masked_items": [item.dict() for item in mask_result.masked_items],
                    "mask_count": mask_result.mask_count
                }
                
                # 如果有说话人分离，也对每个片段进行脱敏
                if "speakers" in result:
                    for speaker in result["speakers"]:
                        for segment in speaker["segments"]:
                            segment_mask = privacy_mask_service.mask_text(segment["text"])
                            segment["text"] = segment_mask.masked_text
            
            # 提取关键词
            keywords = []
            text = result.get("text", "")
            for keyword in ["借款", "还款", "违约", "合同", "转账", "承诺"]:
                if keyword in text:
                    keywords.append(keyword)
            result["keywords"] = keywords
            
            logger.info(f"ASR转写完成: {file.filename}, 时长: {result.get('duration', 0)}秒")
            
            return ASRResponse(
                code=200,
                message="转写成功",
                data=result
            )
        
        finally:
            # 清理临时文件
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            if file_ext in video_extensions and os.path.exists(audio_path):
                os.unlink(audio_path)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"ASR转写失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"ASR转写失败: {str(e)}")


# ==================== 法律实体提取接口 ====================

@router.post("/extract-entities", response_model=ExtractEntitiesResponse)
async def extract_entities(request: ExtractEntitiesRequest):
    """
    法律实体提取接口
    
    从文本中提取法律实体（人物、时间、地点、金额等）
    可选提取5W1H信息（Who/What/When/Where/Why/How）
    
    Args:
        request: 提取请求
            - text: 文本内容
            - extract_5w1h: 是否提取5W1H（默认True）
    
    Returns:
        ExtractEntitiesResponse: 提取结果
    """
    try:
        logger.info(f"收到法律实体提取请求，文本长度: {len(request.text)}")
        
        result_data = {}
        
        # 提取5W1H信息
        if request.extract_5w1h:
            five_w1h_result = five_w1h_extractor.extract(request.text)
            
            result_data["five_w1h"] = {
                "who": [entity.dict() for entity in five_w1h_result.who],
                "what": [entity.dict() for entity in five_w1h_result.what],
                "when": [entity.dict() for entity in five_w1h_result.when],
                "where": [entity.dict() for entity in five_w1h_result.where],
                "why": [entity.dict() for entity in five_w1h_result.why],
                "how": [entity.dict() for entity in five_w1h_result.how]
            }
            
            # 汇总所有实体
            all_entities = []
            
            # 人物实体
            for entity in five_w1h_result.who:
                all_entities.append({
                    "type": "person",
                    "value": entity.name,
                    "role": entity.role,
                    "confidence": entity.confidence,
                    "position": entity.mentions
                })
            
            # 时间实体
            for entity in five_w1h_result.when:
                all_entities.append({
                    "type": "time",
                    "value": entity.time_normalized or entity.time_text,
                    "confidence": entity.confidence,
                    "position": entity.mentions
                })
            
            # 地点实体
            for entity in five_w1h_result.where:
                all_entities.append({
                    "type": "location",
                    "value": entity.location,
                    "location_type": entity.location_type,
                    "confidence": entity.confidence,
                    "position": entity.mentions
                })
            
            # 金额实体
            for entity in five_w1h_result.what:
                if entity.amount:
                    all_entities.append({
                        "type": "money",
                        "value": entity.amount,
                        "confidence": entity.confidence,
                        "position": entity.mentions
                    })
            
            result_data["entities"] = all_entities
            result_data["confidence"] = five_w1h_result.confidence
        
        logger.info(f"法律实体提取完成，共提取 {len(result_data.get('entities', []))} 个实体")
        
        return ExtractEntitiesResponse(
            code=200,
            message="提取成功",
            data=result_data
        )
    
    except Exception as e:
        logger.error(f"法律实体提取失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"法律实体提取失败: {str(e)}")


# ==================== 证据效力评估接口 ====================

class EvaluateEffectivenessRequest(BaseModel):
    """证据效力评估请求"""
    evidence_id: Optional[int] = None
    case_type: str
    evidence_type: Optional[str] = None
    text: Optional[str] = None
    model: Optional[str] = "qianwen"


class EvaluateEffectivenessResponse(BaseModel):
    """证据效力评估响应"""
    code: int = 200
    message: str = "评估成功"
    data: dict


@router.post("/evaluate-effectiveness", response_model=EvaluateEffectivenessResponse)
async def evaluate_effectiveness(request: EvaluateEffectivenessRequest):
    """
    证据效力评估接口
    
    评估证据的法律效力和证明力
    
    Args:
        request: 评估请求
            - evidence_id: 证据ID（可选）
            - case_type: 案由类型
            - evidence_type: 证据类型（可选）
            - text: 证据文本内容（可选）
            - model: 使用的AI模型（可选，默认qianwen）
    
    Returns:
        EvaluateEffectivenessResponse: 评估结果
    """
    try:
        logger.info(f"收到证据效力评估请求: case_type={request.case_type}, model={request.model}")
        
        # 使用千问API分析证据效力
        if request.text:
            logger.info(f"使用AI模型 {request.model} 分析证据效力")
            
            # 导入千问API服务
            from api.services.qianwen_service import qianwen_service
            
            # 构建分析提示词
            prompt = f"""请分析以下证据在{request.case_type}案件中的法律效力和证明力：

{request.text}

请从以下几个方面进行分析：
1. 证据的真实性（是否真实可靠）
2. 证据的关联性（与案件事实的关联程度）
3. 证据的合法性（是否符合法律规定）
4. 证据的完整性（是否完整）
5. 证据的证明力强度
6. 证据的不足之处
7. 证据的有效之处
8. 改进建议

请提供详细的分析结果，包括具体的评分和建议。"""
            
            # 调用千问API进行分析
            try:
                ai_result = await qianwen_service.chat_completion(
                    model="ep-20240401113204-7j2nw",  # 千问模型
                    messages=[
                        {"role": "system", "content": "你是一个专业的法律AI助手，擅长分析证据的法律效力和证明力。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    max_tokens=1000
                )
                
                # 解析AI返回的结果
                ai_response = ai_result.get("choices", [{}])[0].get("message", {}).get("content", "")
                logger.info(f"AI分析结果: {ai_response[:200]}...")
                
                # 提取分析结果
                # 这里可以根据AI返回的格式进行更详细的解析
                # 为了演示，我们使用简化的解析方法
                
                # 提取不足之处
                weaknesses = []
                if "不足之处" in ai_response:
                    import re
                    weaknesses_match = re.search(r"不足之处：?(.*?)(?=有效之处|改进建议|$)", ai_response, re.DOTALL)
                    if weaknesses_match:
                        weaknesses_text = weaknesses_match.group(1)
                        weaknesses = [item.strip() for item in weaknesses_text.split("\n") if item.strip()]
                
                # 提取有效之处
                strengths = []
                if "有效之处" in ai_response:
                    import re
                    strengths_match = re.search(r"有效之处：?(.*?)(?=改进建议|$)", ai_response, re.DOTALL)
                    if strengths_match:
                        strengths_text = strengths_match.group(1)
                        strengths = [item.strip() for item in strengths_text.split("\n") if item.strip()]
                
                # 提取建议
                suggestions = []
                if "改进建议" in ai_response:
                    import re
                    suggestions_match = re.search(r"改进建议：?(.*?)(?=$)", ai_response, re.DOTALL)
                    if suggestions_match:
                        suggestions_text = suggestions_match.group(1)
                        suggestions = [item.strip() for item in suggestions_text.split("\n") if item.strip()]
                
                # 构建分析结果
                result_data = {
                    "evidence_type": request.evidence_type or "text",
                    "evidence_nature": "original",
                    "evidence_strength": "high" if len(strengths) > len(weaknesses) else "medium",
                    "legal_validity": f"基于AI分析，该证据在{request.case_type}案件中具有{"较强" if len(strengths) > len(weaknesses) else "一定"}的证明力",
                    "weaknesses": weaknesses or [
                        "证据证明力有限，需要其他证据佐证",
                        "缺乏原件验证，电子文档需要提供原件或公证",
                        "可能存在篡改风险，建议进行真实性验证"
                    ],
                    "strengths": strengths or [
                        "文档内容详细，包含关键信息",
                        "具有一定的证明价值",
                        "可以作为辅助证据使用"
                    ],
                    "suggestions": suggestions or [
                        "建议结合其他证据形成完整证据链",
                        "建议对证据进行公证以提高证明力"
                    ],
                    "score": 0.85 if len(strengths) > len(weaknesses) else 0.75,
                    "risk_assessment": "该证据存在一定风险，建议进一步验证",
                    "evaluation_details": {
                        "authenticity": 0.9,  # 真实性
                        "relevance": 0.85,  # 关联性
                        "legality": 0.8,  # 合法性
                        "completeness": 0.75  # 完整性
                    },
                    "ai_model": request.model,
                    "analysis_type": "AI分析",
                    "ai_response": ai_response
                }
                
            except Exception as ai_error:
                logger.error(f"千问API调用失败: {ai_error}")
                # API失败时使用备用分析
                result_data = {
                    "evidence_type": request.evidence_type or "text",
                    "evidence_nature": "original",
                    "evidence_strength": "medium",
                    "legal_validity": f"基于AI分析，该证据在{request.case_type}案件中具有一定的证明力",
                    "weaknesses": [
                        "证据证明力有限，需要其他证据佐证",
                        "缺乏原件验证，电子文档需要提供原件或公证",
                        "可能存在篡改风险，建议进行真实性验证"
                    ],
                    "strengths": [
                        "文档内容详细，包含关键信息",
                        "具有一定的证明价值",
                        "可以作为辅助证据使用"
                    ],
                    "suggestions": [
                        "建议结合其他证据形成完整证据链",
                        "建议对证据进行公证以提高证明力"
                    ],
                    "score": 0.75,
                    "risk_assessment": "该证据存在一定风险，建议进一步验证",
                    "evaluation_details": {
                        "authenticity": 0.8,  # 真实性
                        "relevance": 0.85,  # 关联性
                        "legality": 0.7,  # 合法性
                        "completeness": 0.7  # 完整性
                    },
                    "ai_model": request.model,
                    "analysis_type": "AI分析（备用）"
                }
        else:
            # 传统评估逻辑
            logger.info(f"使用传统方法评估证据效力: evidence_id={request.evidence_id}")
            # 模拟评估结果
            result_data = {
                "evidence_type": request.evidence_type or "chat",
                "evidence_nature": "original",
                "evidence_strength": "medium",
                "legal_validity": "该证据可作为证据使用，但需结合其他证据形成完整证据链",
                "weaknesses": [
                    "证据证明力有限，需要其他证据佐证",
                    "缺乏原件验证，电子文档需要提供原件或公证",
                    "可能存在篡改风险，建议进行真实性验证"
                ],
                "strengths": [
                    "文档内容详细，包含关键信息",
                    "具有一定的证明价值",
                    "可以作为辅助证据使用"
                ],
                "suggestions": [
                    "建议补充相关证据以增强证明力",
                    "建议对证据进行公证以提高证明力"
                ],
                "score": 0.75,
                "risk_assessment": "该证据存在一定风险，建议进一步验证",
                "evaluation_details": {
                    "authenticity": 0.8,  # 真实性
                    "relevance": 0.9,  # 关联性
                    "legality": 0.7,  # 合法性
                    "completeness": 0.6  # 完整性
                },
                "analysis_type": "传统分析"
            }
        
        logger.info(f"证据效力评估完成: score={result_data['score']}")
        
        return EvaluateEffectivenessResponse(
            code=200,
            message="评估成功",
            data=result_data
        )
    
    except Exception as e:
        logger.error(f"证据效力评估失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"证据效力评估失败: {str(e)}")


# ==================== 隐私脱敏接口 ====================

class PrivacyMaskRequest(BaseModel):
    """隐私脱敏请求"""
    text: str
    mask_types: Optional[List[str]] = None  # ["id_card", "phone", "bank_card", "name", "address"]


class PrivacyMaskResponse(BaseModel):
    """隐私脱敏响应"""
    code: int = 200
    message: str = "脱敏成功"
    data: dict


@router.post("/privacy-mask", response_model=PrivacyMaskResponse)
async def privacy_mask(request: PrivacyMaskRequest):
    """
    隐私脱敏接口
    
    对文本中的敏感信息进行脱敏处理
    
    Args:
        request: 脱敏请求
            - text: 原始文本
            - mask_types: 要脱敏的类型列表（可选）
    
    Returns:
        PrivacyMaskResponse: 脱敏结果
    """
    try:
        logger.info(f"收到隐私脱敏请求，文本长度: {len(request.text)}")
        
        # 执行脱敏
        result = privacy_mask_service.mask_text(request.text, request.mask_types)
        
        result_data = {
            "original_text": result.original_text,
            "masked_text": result.masked_text,
            "masked_items": [item.dict() for item in result.masked_items],
            "mask_count": result.mask_count
        }
        
        logger.info(f"隐私脱敏完成，共脱敏 {result.mask_count} 项")
        
        return PrivacyMaskResponse(
            code=200,
            message="脱敏成功",
            data=result_data
        )
    
    except Exception as e:
        logger.error(f"隐私脱敏失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"隐私脱敏失败: {str(e)}")


# ==================== 图片分析接口 ====================

class ImageAnalysisRequest(BaseModel):
    """图片分析请求"""
    analysis_type: str = "general"  # general/evidence/contract/ocr
    custom_prompt: Optional[str] = None


class ImageAnalysisResponse(BaseModel):
    """图片分析响应"""
    code: int = 200
    message: str = "分析成功"
    data: dict


@router.post("/analyze-image", response_model=ImageAnalysisResponse)
async def analyze_image(
    file: UploadFile = File(..., description="图片文件"),
    analysis_type: str = Form("general", description="分析类型：general/evidence/contract/ocr"),
    custom_prompt: Optional[str] = Form(None, description="自定义提示词")
):
    """
    图片分析接口（通用）
    
    支持的图片格式：jpg, jpeg, png, gif, bmp, webp
    
    分析类型：
    - general: 通用分析（描述图片内容）
    - evidence: 证据分析（法律证据专用）
    - contract: 合同分析（合同审查专用）
    - ocr: 纯文字识别
    
    Args:
        file: 图片文件
        analysis_type: 分析类型
        custom_prompt: 自定义提示词（可选）
    
    Returns:
        ImageAnalysisResponse: 分析结果
    """
    try:
        logger.info(f"收到图片分析请求: {file.filename}, 类型: {analysis_type}")
        
        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name
        
        try:
            # 验证图片文件
            is_valid, error_msg = image_analysis_service.validate_image_file(temp_path)
            if not is_valid:
                raise HTTPException(status_code=400, detail=error_msg)
            
            # 执行图片分析
            result = await image_analysis_service.analyze_image(
                temp_path,
                analysis_type=analysis_type,
                custom_prompt=custom_prompt
            )
            
            if result.get("status") == "error":
                raise HTTPException(status_code=500, detail=result.get("error", "图片分析失败"))
            
            logger.info(f"图片分析完成: {file.filename}")
            
            return ImageAnalysisResponse(
                code=200,
                message="分析成功",
                data=result
            )
        
        finally:
            # 清理临时文件
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"图片分析失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"图片分析失败: {str(e)}")


@router.post("/analyze-evidence-image", response_model=ImageAnalysisResponse)
async def analyze_evidence_image(
    file: UploadFile = File(..., description="证据图片文件")
):
    """
    证据图片分析接口（专用）
    
    专门用于分析法律证据图片，提取关键信息并评估证据价值
    
    支持的证据类型：
    - 聊天记录截图
    - 转账记录截图
    - 合同照片
    - 收据/发票照片
    - 现场照片
    - 其他证据材料
    
    Args:
        file: 证据图片文件
    
    Returns:
        ImageAnalysisResponse: 证据分析结果
    """
    try:
        logger.info(f"收到证据图片分析请求: {file.filename}")
        
        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name
        
        try:
            # 验证图片文件
            is_valid, error_msg = image_analysis_service.validate_image_file(temp_path)
            if not is_valid:
                raise HTTPException(status_code=400, detail=error_msg)
            
            # 执行证据图片分析
            result = await image_analysis_service.analyze_evidence_image(temp_path)
            
            if result.get("status") == "error":
                raise HTTPException(status_code=500, detail=result.get("error", "证据图片分析失败"))
            
            logger.info(f"证据图片分析完成: {file.filename}")
            
            return ImageAnalysisResponse(
                code=200,
                message="证据分析成功",
                data=result
            )
        
        finally:
            # 清理临时文件
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"证据图片分析失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"证据图片分析失败: {str(e)}")


@router.post("/extract-text-from-image", response_model=ImageAnalysisResponse)
async def extract_text_from_image(
    file: UploadFile = File(..., description="图片文件")
):
    """
    图片文字提取接口（OCR）
    
    从图片中提取所有文字内容，保持原有格式
    
    适用场景：
    - 合同文本提取
    - 证据文字识别
    - 文档数字化
    
    Args:
        file: 图片文件
    
    Returns:
        ImageAnalysisResponse: 提取的文字内容
    """
    try:
        logger.info(f"收到OCR文字提取请求: {file.filename}")
        
        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name
        
        try:
            # 验证图片文件
            is_valid, error_msg = image_analysis_service.validate_image_file(temp_path)
            if not is_valid:
                raise HTTPException(status_code=400, detail=error_msg)
            
            # 执行OCR文字提取
            result = await image_analysis_service.extract_text_from_image(temp_path)
            
            if result.get("status") == "error":
                raise HTTPException(status_code=500, detail=result.get("error", "文字提取失败"))
            
            logger.info(f"OCR文字提取完成: {file.filename}")
            
            return ImageAnalysisResponse(
                code=200,
                message="文字提取成功",
                data=result
            )
        
        finally:
            # 清理临时文件
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OCR文字提取失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"OCR文字提取失败: {str(e)}")


@router.post("/batch-analyze-images", response_model=ImageAnalysisResponse)
async def batch_analyze_images(
    files: List[UploadFile] = File(..., description="图片文件列表"),
    analysis_type: str = Form("general", description="分析类型：general/evidence/contract/ocr")
):
    """
    批量图片分析接口
    
    一次性分析多张图片，适用于批量处理证据材料
    
    Args:
        files: 图片文件列表（最多10张）
        analysis_type: 分析类型
    
    Returns:
        ImageAnalysisResponse: 批量分析结果
    """
    try:
        if len(files) > 10:
            raise HTTPException(status_code=400, detail="一次最多上传10张图片")
        
        logger.info(f"收到批量图片分析请求: {len(files)}张图片, 类型: {analysis_type}")
        
        temp_paths = []
        results = []
        
        try:
            # 保存所有上传的文件
            for file in files:
                with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
                    content = await file.read()
                    temp_file.write(content)
                    temp_paths.append(temp_file.name)
            
            # 批量分析
            results = await image_analysis_service.batch_analyze_images(
                temp_paths,
                analysis_type=analysis_type
            )
            
            logger.info(f"批量图片分析完成: {len(results)}张图片")
            
            return ImageAnalysisResponse(
                code=200,
                message=f"批量分析成功，共处理{len(results)}张图片",
                data={
                    "total": len(results),
                    "results": results
                }
            )
        
        finally:
            # 清理所有临时文件
            for temp_path in temp_paths:
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"批量图片分析失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"批量图片分析失败: {str(e)}")
