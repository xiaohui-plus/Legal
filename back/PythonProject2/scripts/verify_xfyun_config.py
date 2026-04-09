#!/usr/bin/env python3
"""
验证讯飞API配置
"""

import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

print("=" * 50)
print("讯飞API配置验证")
print("=" * 50)

# 检查ASR配置
print("\n【讯飞ASR语音识别配置】")
xfyun_appid = os.getenv('XFYUN_APPID')
xfyun_api_key = os.getenv('XFYUN_API_KEY')
xfyun_api_secret = os.getenv('XFYUN_API_SECRET')

if xfyun_appid and xfyun_api_key and xfyun_api_secret:
    print(f"✅ APPID: {xfyun_appid}")
    print(f"✅ API_KEY: {xfyun_api_key[:10]}...{xfyun_api_key[-4:]}")
    print(f"✅ API_SECRET: {xfyun_api_secret[:10]}...{xfyun_api_secret[-4:]}")
else:
    print("❌ ASR配置不完整")

# 检查OCR配置
print("\n【讯飞OCR文字识别配置】")
xfyun_ocr_appid = os.getenv('XFYUN_OCR_APPID')
xfyun_ocr_api_key = os.getenv('XFYUN_OCR_API_KEY')
xfyun_ocr_api_secret = os.getenv('XFYUN_OCR_API_SECRET')
xfyun_ocr_host = os.getenv('XFYUN_OCR_HOST')

if xfyun_ocr_appid and xfyun_ocr_api_key and xfyun_ocr_api_secret and xfyun_ocr_host:
    print(f"✅ APPID: {xfyun_ocr_appid}")
    print(f"✅ API_KEY: {xfyun_ocr_api_key[:10]}...{xfyun_ocr_api_key[-4:]}")
    print(f"✅ API_SECRET: {xfyun_ocr_api_secret[:10]}...{xfyun_ocr_api_secret[-4:]}")
    print(f"✅ HOST: {xfyun_ocr_host}")
else:
    print("❌ OCR配置不完整")

print("\n" + "=" * 50)
print("配置验证完成")
print("=" * 50)
