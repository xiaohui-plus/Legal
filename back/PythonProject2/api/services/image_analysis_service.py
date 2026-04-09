"""
图片分析服务
支持OCR文字识别和图片内容理解
使用智谱AI GLM-4V视觉模型进行图片分析
"""

import os
import base64
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path

from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)


class ImageAnalysisService:
    """图片分析服务"""
    
    def __init__(self):
        self.config = get_config("api")
        self.zhipu_config = self.config.get("zhipu", {})
        self.image_config = self.config.get("image_analysis", {})
        self.api_key = os.getenv("ZHIPU_API_KEY") or self.zhipu_config.get("api_key")
        
        if not self.api_key or self.api_key.startswith("${"):
            logger.warning("智谱AI API Key未配置，图片分析功能将不可用")
    
    def _encode_image_to_base64(self, image_path: str) -> str:
        """将图片编码为base64"""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    
    def _get_image_url(self, image_path: str) -> str:
        """获取图片URL（base64格式）"""
        base64_image = self._encode_image_to_base64(image_path)
        # 获取文件扩展名
        ext = Path(image_path).suffix.lower().replace('.', '')
        if ext == 'jpg':
            ext = 'jpeg'
        return f"data:image/{ext};base64,{base64_image}"
    
    async def analyze_image(
        self,
        image_path: str,
        analysis_type: str = "general",
        custom_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        分析图片内容
        
        Args:
            image_path: 图片文件路径
            analysis_type: 分析类型
                - general: 通用分析
                - evidence: 证据分析（法律证据专用）
                - contract: 合同分析
                - ocr: 纯文字识别
            custom_prompt: 自定义提示词
            
        Returns:
            分析结果
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")
        
        # 验证图片格式
        valid, error_msg = self.validate_image_file(image_path)
        if not valid:
            raise ValueError(error_msg)
        
        # 根据分析类型选择提示词
        if custom_prompt:
            prompt = custom_prompt
        else:
            prompt = self._get_prompt_by_type(analysis_type)
        
        # 根据配置选择服务
        primary_service = self.image_config.get("primary_service", "zhipu_vision")
        
        try:
            if primary_service == "local_ocr" and analysis_type == "ocr":
                # 使用本地OCR服务进行文字识别
                result = await self._analyze_with_local_ocr(image_path)
            elif primary_service == "xfyun_ocr" and analysis_type == "ocr":
                # 使用讯飞OCR服务进行文字识别
                result = await self._analyze_with_xfyun_ocr(image_path)
            else:
                # 使用智谱AI视觉模型
                result = await self._analyze_with_zhipu_vision(image_path, prompt)
            
            result["analysis_type"] = analysis_type
            result["image_path"] = image_path
            result["timestamp"] = datetime.now().isoformat()
            return result
        except Exception as e:
            logger.error(f"图片分析失败: {e}", exc_info=True)
            return {
                "status": "error",
                "error": str(e),
                "analysis_type": analysis_type,
                "image_path": image_path,
                "timestamp": datetime.now().isoformat()
            }
    
    def _get_prompt_by_type(self, analysis_type: str) -> str:
        """根据分析类型获取提示词"""
        prompts = {
            "general": "请详细描述这张图片的内容，包括主要对象、场景、文字信息等。",
            
            "evidence": """请作为法律证据专家分析这张图片：
1. 图片类型：识别这是什么类型的证据（聊天记录、转账记录、合同、收据、现场照片等）
2. 关键信息提取：
   - 时间信息（日期、时间戳）
   - 人物信息（姓名、身份）
   - 金额信息（如有）
   - 地点信息（如有）
   - 其他关键事实
3. 证据价值评估：
   - 证明力强度（高/中/低）
   - 可能证明的法律事实
   - 需要补充的证据
4. 潜在问题：
   - 是否存在模糊、不清晰的地方
   - 是否需要进一步核实
   - 是否存在真实性疑问

请以结构化的方式输出分析结果。""",
            
            "contract": """请作为合同审查专家分析这份合同图片：
1. 合同基本信息：
   - 合同类型
   - 合同双方
   - 签订日期
   - 合同金额
2. 关键条款识别：
   - 权利义务条款
   - 违约责任条款
   - 争议解决条款
3. 风险提示：
   - 不利条款
   - 模糊条款
   - 缺失条款
4. 建议：
   - 需要修改的地方
   - 需要补充的内容

请以结构化的方式输出分析结果。""",
            
            "ocr": "请识别并提取图片中的所有文字内容，保持原有的格式和排版。"
        }
        
        return prompts.get(analysis_type, prompts["general"])
    
    async def _analyze_with_zhipu_vision(
        self,
        image_path: str,
        prompt: str
    ) -> Dict[str, Any]:
        """
        使用智谱AI GLM-4V视觉模型分析图片
        
        Args:
            image_path: 图片路径
            prompt: 分析提示词
            
        Returns:
            分析结果
        """
        try:
            from zhipuai import ZhipuAI
            
            if not self.api_key or self.api_key.startswith("${"):
                raise ValueError("智谱AI API Key未配置，请在.env文件中设置ZHIPU_API_KEY")
            
            # 初始化客户端
            client = ZhipuAI(api_key=self.api_key)
            
            # 获取图片URL
            image_url = self._get_image_url(image_path)
            
            # 调用GLM-4V模型
            vision_config = self.image_config.get("zhipu_vision", {})
            model = vision_config.get("model", "glm-4v")
            max_tokens = vision_config.get("max_tokens", 2048)
            temperature = vision_config.get("temperature", 0.3)
            
            logger.info(f"使用智谱AI GLM-4V分析图片: {image_path}")
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image_url
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ],
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            # 提取分析结果
            analysis_text = response.choices[0].message.content
            
            result = {
                "status": "success",
                "analysis": analysis_text,
                "model": model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            }
            
            logger.info(f"图片分析成功，使用token: {result['usage']['total_tokens']}")
            return result
            
        except ImportError:
            logger.error("zhipuai库未安装，请运行: pip install zhipuai")
            return {
                "status": "error",
                "error": "zhipuai库未安装，请运行: pip install zhipuai"
            }
        except Exception as e:
            logger.error(f"智谱AI图片分析失败: {e}", exc_info=True)
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def _analyze_with_local_ocr(self, image_path: str) -> Dict[str, Any]:
        """
        使用本地OCR服务分析图片
        
        Args:
            image_path: 图片路径
            
        Returns:
            分析结果
        """
        try:
            from api.services.ocr_service import ocr_service
            
            if not ocr_service:
                raise RuntimeError("本地OCR服务不可用")
            
            # 使用本地OCR服务进行识别
            ocr_result = ocr_service.recognize_with_structure(image_path)
            
            # 提取文本
            extracted_text = ocr_result.get('full_text', '')
            
            return {
                "status": "success",
                "analysis": extracted_text,
                "model": "local_ocr",
                "raw_result": ocr_result
            }
            
        except ImportError:
            logger.error("本地OCR服务库未安装")
            return {
                "status": "error",
                "error": "本地OCR服务库未安装"
            }
        except Exception as e:
            logger.error(f"本地OCR图片分析失败: {e}", exc_info=True)
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def _analyze_with_xfyun_ocr(self, image_path: str) -> Dict[str, Any]:
        """
        使用讯飞OCR服务分析图片
        
        Args:
            image_path: 图片路径
            
        Returns:
            分析结果
        """
        try:
            import requests
            import hmac
            import base64
            import urllib.parse
            from datetime import datetime, timezone
            
            # 获取讯飞OCR配置
            xfyun_ocr_config = self.image_config.get("xfyun_ocr", {})
            appid = xfyun_ocr_config.get("appid")
            api_key = xfyun_ocr_config.get("api_key")
            api_secret = xfyun_ocr_config.get("api_secret")
            host = xfyun_ocr_config.get("host", "https://api.xf-yun.com/v1/private/sf8e6aca1")
            
            if not all([appid, api_key, api_secret]):
                raise ValueError("讯飞OCR配置不完整")
            
            # 读取图片文件并base64编码
            with open(image_path, "rb") as f:
                image_data = f.read()
            image_base64 = base64.b64encode(image_data).decode('utf-8')
            
            # 生成RFC1123格式的时间戳（GMT时区）
            date = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
            
            # 构建请求行
            request_line = "POST /v1/private/sf8e6aca1 HTTP/1.1"
            
            # 解析URL获取host和path
            url_obj = urllib.parse.urlparse(host)
            url_host = url_obj.hostname
            url_path = url_obj.path
            
            # 构建签名原始字符串（按照Java示例，完全一致）
            signature_origin = f"host: {url_host}\ndate: {date}\nPOST {url_path} HTTP/1.1"
            
            # 使用HMAC-SHA256算法生成签名
            signature_sha = hmac.new(api_secret.encode('utf-8'), signature_origin.encode('utf-8'), digestmod='sha256').digest()
            signature = base64.b64encode(signature_sha).decode('utf-8')
            
            # 构建Authorization参数
            authorization_origin = f'api_key="{api_key}", algorithm="hmac-sha256", headers="host date request-line", signature="{signature}"'
            authorization = base64.b64encode(authorization_origin.encode('utf-8')).decode('utf-8')
            
            # 构建请求头（按照文档要求，包含所有必要的头信息）
            headers = {
                "Content-Type": "application/json",
                "Host": url_host,
                "Date": date,
                "Authorization": authorization
            }
            
            # 使用原始host作为请求URL，不添加查询参数
            final_url = host
            
            # 构建请求体
            request_body = {
                "header": {
                    "app_id": appid,
                    "status": 3
                },
                "parameter": {
                    "sf8e6aca1": {
                        "category": "ch_en_public_cloud",
                        "result": {
                            "encoding": "utf8",
                            "compress": "raw",
                            "format": "json"
                        }
                    }
                },
                "payload": {
                    "sf8e6aca1_data_1": {
                        "encoding": "jpg",
                        "status": 3,
                        "image": image_base64
                    }
                }
            }
            
            logger.info(f"使用讯飞OCR识别图片: {image_path}")
            logger.info(f"请求URL: {final_url}")
            
            response = requests.post(final_url, headers=headers, json=request_body, timeout=30)
            response.raise_for_status()
            
            # 解析响应
            result = response.json()
            
            if result.get("header", {}).get("code") != 0:
                raise ValueError(f"讯飞OCR调用失败: {result.get('header', {}).get('message', '未知错误')}")
            
            # 提取识别结果
            text = ""
            if "payload" in result and "result" in result["payload"]:
                text_data = result["payload"]["result"].get("text", "")
                if text_data:
                    # base64解码
                    text_bytes = base64.b64decode(text_data)
                    text = text_bytes.decode('utf-8')
            
            return {
                "status": "success",
                "analysis": text,
                "model": "xfyun_ocr",
                "raw_result": result
            }
            
        except ImportError:
            logger.error("requests库未安装，请运行: pip install requests")
            return {
                "status": "error",
                "error": "requests库未安装，请运行: pip install requests"
            }
        except Exception as e:
            logger.error(f"讯飞OCR图片分析失败: {e}", exc_info=True)
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def extract_text_from_image(self, image_path: str) -> Dict[str, Any]:
        """
        从图片中提取文字（OCR）
        
        Args:
            image_path: 图片文件路径
            
        Returns:
            提取的文字内容
        """
        return await self.analyze_image(image_path, analysis_type="ocr")
    
    async def analyze_evidence_image(self, image_path: str) -> Dict[str, Any]:
        """
        分析证据图片
        
        Args:
            image_path: 图片文件路径
            
        Returns:
            证据分析结果
        """
        return await self.analyze_image(image_path, analysis_type="evidence")
    
    async def analyze_contract_image(self, image_path: str) -> Dict[str, Any]:
        """
        分析合同图片
        
        Args:
            image_path: 图片文件路径
            
        Returns:
            合同分析结果
        """
        return await self.analyze_image(image_path, analysis_type="contract")
    
    async def batch_analyze_images(
        self,
        image_paths: List[str],
        analysis_type: str = "general"
    ) -> List[Dict[str, Any]]:
        """
        批量分析图片
        
        Args:
            image_paths: 图片文件路径列表
            analysis_type: 分析类型
            
        Returns:
            分析结果列表
        """
        results = []
        for image_path in image_paths:
            try:
                result = await self.analyze_image(image_path, analysis_type)
                results.append(result)
            except Exception as e:
                logger.error(f"分析图片失败 {image_path}: {e}")
                results.append({
                    "status": "error",
                    "error": str(e),
                    "image_path": image_path
                })
        
        return results
    
    def validate_image_file(self, image_path: str) -> tuple[bool, str]:
        """
        验证图片文件
        
        Returns:
            (是否有效, 错误信息)
        """
        # 检查文件是否存在
        if not os.path.exists(image_path):
            return False, "文件不存在"
        
        # 检查文件格式
        supported_formats = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
        ext = Path(image_path).suffix.lower()
        if ext not in supported_formats:
            return False, f"不支持的图片格式: {ext}，支持的格式: {', '.join(supported_formats)}"
        
        # 检查文件大小（限制10MB）
        file_size = os.path.getsize(image_path)
        max_size = 10 * 1024 * 1024  # 10MB
        if file_size > max_size:
            return False, f"文件过大: {file_size / 1024 / 1024:.2f}MB (最大10MB)"
        
        return True, ""
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的图片格式"""
        return ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']


# 全局图片分析服务实例
image_analysis_service = ImageAnalysisService()


# 使用示例
async def example_usage():
    """使用示例"""
    # 1. 通用图片分析
    result = await image_analysis_service.analyze_image(
        "evidence.jpg",
        analysis_type="general"
    )
    print(f"分析结果: {result['analysis']}")
    
    # 2. 证据图片分析
    result = await image_analysis_service.analyze_evidence_image("evidence.jpg")
    print(f"证据分析: {result['analysis']}")
    
    # 3. OCR文字提取
    result = await image_analysis_service.extract_text_from_image("document.jpg")
    print(f"提取的文字: {result['analysis']}")
    
    # 4. 批量分析
    results = await image_analysis_service.batch_analyze_images(
        ["img1.jpg", "img2.jpg", "img3.jpg"],
        analysis_type="evidence"
    )
    for i, result in enumerate(results):
        print(f"图片{i+1}分析结果: {result['analysis']}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())
