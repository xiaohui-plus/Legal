"""
ASR (Automatic Speech Recognition) 语音转文字服务
支持讯飞、阿里云、腾讯云等ASR服务
"""

import os
import json
import hashlib
import sys
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import asyncio
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)

# 导入讯飞ASR客户端
try:
    from Ifasr_llm.Ifasr import XfyunAsrClient
    from Ifasr_llm import orderResult
    XFYUN_AVAILABLE = True
except ImportError as e:
    XFYUN_AVAILABLE = False
    logger.warning(f"讯飞ASR模块未找到，讯飞ASR功能将不可用: {e}")

logger = get_logger(__name__)


class ASRService:
    """ASR语音转文字服务"""
    
    def __init__(self, provider: str = "xfyun", cache_enabled: bool = True):
        """
        初始化ASR服务
        
        Args:
            provider: ASR服务提供商 (xfyun/aliyun/tencent/baidu)
            cache_enabled: 是否启用缓存
        """
        self.provider = provider
        self.cache_enabled = cache_enabled
        self.cache_dir = "cache/asr"
        self.config = get_config("api")
        
        # 创建缓存目录
        if cache_enabled:
            os.makedirs(self.cache_dir, exist_ok=True)
        
        # 法律术语词典
        self.legal_terms = self._load_legal_terms()
        
        logger.info(f"ASR服务初始化完成，提供商: {provider}")
    
    def _load_legal_terms(self) -> Dict[str, str]:
        """加载法律术语词典"""
        # 常见法律术语的正确写法
        return {
            "借款": ["借钱", "借款"],
            "还款": ["还钱", "还款"],
            "违约": ["违约", "毁约"],
            "合同": ["合同", "契约"],
            "诉讼": ["诉讼", "打官司"],
            "仲裁": ["仲裁", "仲裁"],
            "赔偿": ["赔偿", "赔钱"],
            "证据": ["证据", "证明"],
            "原告": ["原告", "起诉方"],
            "被告": ["被告", "被起诉方"],
        }
    
    def _get_cache_key(self, audio_path: str) -> str:
        """生成缓存键"""
        with open(audio_path, 'rb') as f:
            file_hash = hashlib.md5(f.read()).hexdigest()
        return f"{file_hash}_{self.provider}"
    
    def _get_cache_path(self, cache_key: str) -> str:
        """获取缓存文件路径"""
        return os.path.join(self.cache_dir, f"{cache_key}.json")
    
    def _load_from_cache(self, cache_key: str) -> Optional[Dict]:
        """从缓存加载结果"""
        if not self.cache_enabled:
            return None
        
        cache_path = self._get_cache_path(cache_key)
        if os.path.exists(cache_path):
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    logger.info(f"从缓存加载ASR结果: {cache_key}")
                    return json.load(f)
            except Exception as e:
                logger.error(f"加载缓存失败: {e}")
        return None
    
    def _save_to_cache(self, cache_key: str, result: Dict):
        """保存结果到缓存"""
        if not self.cache_enabled:
            return
        
        cache_path = self._get_cache_path(cache_key)
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            logger.info(f"ASR结果已缓存: {cache_key}")
        except Exception as e:
            logger.error(f"保存缓存失败: {e}")
    
    async def transcribe(
        self,
        audio_path: str,
        enable_speaker_separation: bool = False,
        language: str = "autodialect",
        enable_privacy_mask: bool = False
    ) -> Dict:
        """
        语音转文字
        
        Args:
            audio_path: 音频文件路径
            enable_speaker_separation: 是否启用说话人分离
            language: 语言代码 (zh-CN/en-US/autodialect)
            enable_privacy_mask: 是否启用隐私脱敏
            
        Returns:
            Dict: 转写结果
        """
        # 检查缓存
        cache_key = self._get_cache_key(audio_path)
        cached_result = self._load_from_cache(cache_key)
        if cached_result:
            return cached_result
        
        # 根据提供商调用相应的API
        if self.provider == "xfyun":
            result = await self._transcribe_xfyun(
                audio_path, enable_speaker_separation, language
            )
        elif self.provider == "aliyun":
            result = await self._transcribe_aliyun(
                audio_path, enable_speaker_separation, language
            )
        elif self.provider == "tencent":
            result = await self._transcribe_tencent(
                audio_path, enable_speaker_separation, language
            )
        elif self.provider == "baidu":
            result = await self._transcribe_baidu(
                audio_path, enable_speaker_separation, language
            )
        else:
            # 模拟结果（用于测试）
            result = await self._transcribe_mock(
                audio_path, enable_speaker_separation, language
            )
        
        # 优化法律术语
        result = self._optimize_legal_terms(result)
        
        # 隐私脱敏
        if enable_privacy_mask and result.get("text"):
            result = await self._mask_privacy(result)
        
        # 保存到缓存
        self._save_to_cache(cache_key, result)
        
        return result
    
    async def _transcribe_xfyun(
        self,
        audio_path: str,
        enable_speaker_separation: bool,
        language: str
    ) -> Dict:
        """
        使用讯飞ASR服务
        
        文档: https://www.xfyun.cn/doc/asr/lfasr/API.html
        """
        if not XFYUN_AVAILABLE:
            raise ImportError("讯飞ASR模块未安装，请检查Ifasr_llm文件夹")
        
        logger.info(f"使用讯飞ASR转写: {audio_path}")
        
        try:
            # 获取讯飞配置
            xfyun_config = self.config.get("xfyun_asr", {})
            appid = os.getenv("XFYUN_APPID") or xfyun_config.get("appid")
            api_key = os.getenv("XFYUN_API_KEY") or xfyun_config.get("api_key")
            api_secret = os.getenv("XFYUN_API_SECRET") or xfyun_config.get("api_secret")
            
            if not all([appid, api_key, api_secret]):
                raise ValueError(
                    "讯飞ASR配置不完整，请在.env���件中设置:\n"
                    "XFYUN_APPID=你的APPID\n"
                    "XFYUN_API_KEY=你的APIKey\n"
                    "XFYUN_API_SECRET=你的APISecret"
                )
            
            # 检查音频格式
            if not audio_path.lower().endswith('.wav'):
                raise ValueError("讯飞ASR目前仅支持WAV格式，请先转换音频格式")
            
            # 创建讯飞ASR客户端
            asr_client = XfyunAsrClient(
                appid=appid,
                access_key_id=api_key,
                access_key_secret=api_secret,
                audio_file_path=audio_path
            )
            
            # 在异步环境中运行同步代码
            loop = asyncio.get_event_loop()
            api_result = await loop.run_in_executor(
                None,
                asr_client.get_transcribe_result
            )
            
            # 解析转写结果
            text = orderResult.parse_order_result(api_result)
            
            # 提取详细信息
            order_info = api_result.get("content", {}).get("orderInfo", {})
            
            result = {
                "text": text,
                "provider": "xfyun",
                "language": language,
                "duration": order_info.get("originalDuration", 0) / 1000,  # 转换为秒
                "confidence": 0.95,  # 讯飞不返回置信度，给个默认值
                "order_id": order_info.get("orderId"),
                "status": "success",
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"讯飞ASR转写成功，文本长度: {len(text)}")
            return result
            
        except Exception as e:
            logger.error(f"讯飞ASR转写失败: {e}", exc_info=True)
            return {
                "text": "",
                "provider": "xfyun",
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def _transcribe_aliyun(
        self,
        audio_path: str,
        enable_speaker_separation: bool,
        language: str
    ) -> Dict:
        """
        使用阿里云ASR服务
        
        文档: https://help.aliyun.com/document_detail/84428.html
        """
        logger.info(f"使用阿里云ASR转写: {audio_path}")
        
        try:
            # TODO: 集成阿里云ASR SDK
            # from aliyunsdkcore.client import AcsClient
            # from aliyunsdknls.request.v20180518 import CreateTranscriptionRequest
            
            # 这里返回模拟结果
            return await self._transcribe_mock(
                audio_path, enable_speaker_separation, language
            )
        except Exception as e:
            logger.error(f"阿里云ASR转写失败: {e}")
            raise
    
    async def _transcribe_tencent(
        self,
        audio_path: str,
        enable_speaker_separation: bool,
        language: str
    ) -> Dict:
        """
        使用腾讯云ASR服务
        
        文档: https://cloud.tencent.com/document/product/1093
        """
        logger.info(f"使用腾讯云ASR转写: {audio_path}")
        
        try:
            # TODO: 集成腾讯云ASR SDK
            # from tencentcloud.common import credential
            # from tencentcloud.asr.v20190614 import asr_client, models
            
            # 这里返回模拟结果
            return await self._transcribe_mock(
                audio_path, enable_speaker_separation, language
            )
        except Exception as e:
            logger.error(f"腾讯云ASR转写失败: {e}")
            raise
    
    async def _transcribe_baidu(
        self,
        audio_path: str,
        enable_speaker_separation: bool,
        language: str
    ) -> Dict:
        """
        使用百度ASR服务
        
        文档: https://ai.baidu.com/ai-doc/SPEECH/Vk38lxily
        """
        logger.info(f"使用百度ASR转写: {audio_path}")
        
        try:
            # TODO: 集成百度ASR SDK
            # from aip import AipSpeech
            
            # 这里返回模拟结果
            return await self._transcribe_mock(
                audio_path, enable_speaker_separation, language
            )
        except Exception as e:
            logger.error(f"百度ASR转写失败: {e}")
            raise
    
    async def _transcribe_mock(
        self,
        audio_path: str,
        enable_speaker_separation: bool,
        language: str
    ) -> Dict:
        """模拟ASR转写（用于测试）"""
        logger.info(f"使用模拟ASR转写: {audio_path}")
        
        # 模拟处理延迟
        await asyncio.sleep(0.5)
        
        # 模拟转写结果
        result = {
            "text": "你好，我想借款10万元，用于购买房屋。我承诺在一年内还清，利息按照年利率5%计算。",
            "confidence": 0.95,
            "duration": 15.5,
            "language": language,
            "provider": "mock",
            "timestamp": datetime.now().isoformat()
        }
        
        # 如果启用说话人分离
        if enable_speaker_separation:
            result["speakers"] = [
                {
                    "speaker_id": "speaker_1",
                    "segments": [
                        {
                            "text": "你好，我想借款10万元，用于购买房屋。",
                            "start_time": 0.0,
                            "end_time": 5.5,
                            "confidence": 0.96
                        },
                        {
                            "text": "我承诺在一年内还清，利息按照年利率5%计算。",
                            "start_time": 6.0,
                            "end_time": 15.5,
                            "confidence": 0.94
                        }
                    ]
                }
            ]
        
        return result
    
    def _optimize_legal_terms(self, result: Dict) -> Dict:
        """优化法律术语"""
        text = result.get("text", "")
        
        # 替换常见口语为法律术语
        for standard_term, variants in self.legal_terms.items():
            for variant in variants:
                if variant in text and variant != standard_term:
                    text = text.replace(variant, standard_term)
                    logger.info(f"法律术语优化: {variant} -> {standard_term}")
        
        result["text"] = text
        result["optimized"] = True
        
        return result
    
    async def _mask_privacy(self, result: Dict) -> Dict:
        """隐私脱敏"""
        try:
            from api.services.privacy_mask_service import PrivacyMaskService
            
            mask_service = PrivacyMaskService()
            masked_result = mask_service.mask_text(result["text"])
            
            result["original_text"] = result["text"]
            result["text"] = masked_result["masked_text"]
            result["privacy_mask"] = {
                "enabled": True,
                "masked_items": masked_result.get("masked_items", [])
            }
        except Exception as e:
            logger.error(f"隐私脱敏失败: {e}")
            result["privacy_mask"] = {
                "enabled": False,
                "error": str(e)
            }
        
        return result
    
    async def extract_audio_from_video(
        self,
        video_path: str,
        output_path: Optional[str] = None
    ) -> str:
        """
        从视频中提取音轨
        
        Args:
            video_path: 视频文件路径
            output_path: 输出音频文件路径
            
        Returns:
            str: 音频文件路径
        """
        if output_path is None:
            output_path = video_path.rsplit('.', 1)[0] + '.wav'
        
        logger.info(f"从视频提取音轨: {video_path} -> {output_path}")
        
        try:
            # TODO: 使用ffmpeg提取音轨
            # import subprocess
            # subprocess.run([
            #     'ffmpeg', '-i', video_path,
            #     '-vn', '-acodec', 'pcm_s16le',
            #     '-ar', '16000', '-ac', '1',
            #     output_path
            # ])
            
            # 模拟提取
            await asyncio.sleep(0.5)
            logger.info(f"音轨提取完成: {output_path}")
            
            return output_path
        except Exception as e:
            logger.error(f"音轨提取失败: {e}")
            raise
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的音频格式"""
        if self.provider == "xfyun":
            return ['wav']  # 讯飞目前仅支持WAV
        return [
            'wav', 'mp3', 'aac', 'm4a',
            'flac', 'ogg', 'wma', 'amr'
        ]
    
    def validate_audio_file(self, audio_path: str) -> Tuple[bool, str]:
        """
        验证音频文件
        
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        # 检查文件是否存在
        if not os.path.exists(audio_path):
            return False, "文件不存在"
        
        # 检查文件格式
        ext = audio_path.rsplit('.', 1)[-1].lower()
        if ext not in self.get_supported_formats():
            return False, f"不支持的音频格式: {ext}，支持的格式: {', '.join(self.get_supported_formats())}"
        
        # 检查文件大小（限制100MB）
        file_size = os.path.getsize(audio_path)
        max_size = 100 * 1024 * 1024  # 100MB
        if file_size > max_size:
            return False, f"文件过大: {file_size / 1024 / 1024:.2f}MB (最大100MB)"
        
        return True, ""
    
    def get_audio_info(self, audio_path: str) -> Dict:
        """获取音频文件信息"""
        import wave
        
        try:
            with wave.open(audio_path, 'rb') as wav_file:
                n_channels = wav_file.getnchannels()
                sample_width = wav_file.getsampwidth()
                frame_rate = wav_file.getframerate()
                n_frames = wav_file.getnframes()
                duration = n_frames / frame_rate
                
                return {
                    "format": "wav",
                    "channels": n_channels,
                    "sample_width": sample_width,
                    "sample_rate": frame_rate,
                    "frames": n_frames,
                    "duration": duration,
                    "file_size": os.path.getsize(audio_path)
                }
        except Exception as e:
            logger.error(f"获取音频信息失败: {e}")
            return {
                "error": str(e),
                "file_size": os.path.getsize(audio_path) if os.path.exists(audio_path) else 0
            }


# 全局ASR服务实例
asr_service = ASRService(provider="xfyun", cache_enabled=True)


# 使用示例
async def example_usage():
    """使用示例"""
    # 1. 基本转写
    result = await asr_service.transcribe("audio.wav")
    print(f"转写结果: {result['text']}")
    print(f"置信度: {result['confidence']}")
    
    # 2. 启用说话人分离
    result = await asr_service.transcribe(
        "audio.wav",
        enable_speaker_separation=True
    )
    if "speakers" in result:
        for speaker in result["speakers"]:
            print(f"说话人 {speaker['speaker_id']}:")
            for segment in speaker["segments"]:
                print(f"  [{segment['start_time']:.1f}s] {segment['text']}")
    
    # 3. 从视频提取音轨并转写
    audio_path = await asr_service.extract_audio_from_video("video.mp4")
    result = await asr_service.transcribe(audio_path)
    print(f"视频转写结果: {result['text']}")


if __name__ == "__main__":
    # 运行示例
    asyncio.run(example_usage())
