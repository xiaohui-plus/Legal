"""
帮助中心服务
"""

from typing import List, Optional, Dict, Any


class HelpService:
    """帮助中心服务"""
    
    # 模拟帮助文档数据（实际应该从数据库读取）
    HELP_DOCUMENTS = {
        "getting-started": {
            "id": "getting-started",
            "title": "快速开始",
            "category": "基础功能",
            "summary": "了解如何使用法律AI助手的基本功能",
            "content": """
# 快速开始

欢迎使用法律AI助手！本指南将帮助您快速上手。

## 1. 注册和登录
- 使用邮箱注册账号
- 设置安全密码
- 完成实名认证（可选）

## 2. 咨询法律问题
- 在首页输入您的法律问题
- AI助手会分析并给出专业建议
- 可以进行多轮对话深入讨论

## 3. 生成法律文书
- 选择文书类型（合同、协议等）
- 填写必要信息
- 系统自动生成专业文书

## 4. 管理证据材料
- 上传证据文件
- 系统自动加密保护
- 智能分析证据效力

## 5. 获取人工服务
- 遇到复杂问题可呼叫律师
- 专业律师一对一服务
- 全程跟踪服务进度
            """,
            "views": 1523,
            "updatedAt": "2026-02-09"
        },
        "consultation-guide": {
            "id": "consultation-guide",
            "title": "咨询功能使用指南",
            "category": "基础功能",
            "summary": "详细了解如何使用AI咨询功能",
            "content": """
# 咨询功能使用指南

## 如何提问
1. 描述清楚问题背景
2. 提供关键事实和证据
3. 说明您的诉求

## 咨询历史管理
- 查看历史咨询记录
- 搜索特定咨询
- 导出咨询记录

## 隐私保护
- 启用阅后即焚模式
- 设置加密锁
- 隐藏敏感咨询
            """,
            "views": 892,
            "updatedAt": "2026-02-08"
        },
        "document-generation": {
            "id": "document-generation",
            "title": "文书生成指南",
            "category": "文书管理",
            "summary": "学习如何生成和管理法律文书",
            "content": """
# 文书生成指南

## 支持的文书类型
- 租赁合同
- 离婚协议
- 劳动合同
- 遗嘱
- 起诉状
- 答辩状

## 生成步骤
1. 选择文书类型
2. 填写必要信息
3. 预览文书内容
4. 下载Word文档

## 版本管理
- 保存多个版本
- 对比版本差异
- 恢复历史版本
            """,
            "views": 756,
            "updatedAt": "2026-02-07"
        },
        "evidence-management": {
            "id": "evidence-management",
            "title": "证据管理指南",
            "category": "证据管理",
            "summary": "了解如何管理和保护证据材料",
            "content": """
# 证据管理指南

## 上传证据
- 支持图片、PDF、音频、视频
- 自动加密存储
- 生成缩略图

## 证据分类
- 按案件分类
- 添加标签
- 添加备注说明

## 证据分析
- OCR文字识别
- 语音转文字
- 证据效力评估

## 安全保护
- 端到端加密
- 访问权限控制
- 自动备份
            """,
            "views": 634,
            "updatedAt": "2026-02-06"
        },
        "privacy-security": {
            "id": "privacy-security",
            "title": "隐私与安全",
            "category": "安全设置",
            "summary": "了解平台的隐私保护和安全措施",
            "content": """
# 隐私与安全

## 数据加密
- 传输加密（HTTPS）
- 存储加密（AES-256）
- 端到端加密

## 隐私模式
- 阅后即焚：查看后自动删除
- 加密锁：需要密码才能查看
- 隐藏模式：不在列表显示

## 账号安全
- 强密码要求
- 设备管理
- 远程登出
- 实名认证

## 数据导出
- 导出所有个人数据
- 7天有效期
- 加密压缩包
            """,
            "views": 1234,
            "updatedAt": "2026-02-05"
        }
    }
    
    @staticmethod
    def get_help_categories() -> List[Dict[str, Any]]:
        """
        获取帮助分类
        
        Returns:
            分类列表
        """
        categories = {}
        
        for doc_id, doc in HelpService.HELP_DOCUMENTS.items():
            category = doc["category"]
            if category not in categories:
                categories[category] = []
            
            categories[category].append({
                "id": doc["id"],
                "title": doc["title"],
                "summary": doc["summary"],
                "views": doc["views"]
            })
        
        result = []
        for category_name, documents in categories.items():
            result.append({
                "name": category_name,
                "documents": documents
            })
        
        return result
    
    @staticmethod
    def get_help_document(document_id: str) -> Optional[Dict[str, Any]]:
        """
        获取帮助文档详情
        
        Args:
            document_id: 文档ID
            
        Returns:
            文档详情
        """
        doc = HelpService.HELP_DOCUMENTS.get(document_id)
        
        if not doc:
            return None
        
        # 增加浏览量
        doc["views"] += 1
        
        # 获取相关文档
        related_docs = []
        for other_id, other_doc in HelpService.HELP_DOCUMENTS.items():
            if other_id != document_id and other_doc["category"] == doc["category"]:
                related_docs.append({
                    "id": other_doc["id"],
                    "title": other_doc["title"],
                    "summary": other_doc["summary"],
                    "views": other_doc["views"]
                })
        
        return {
            "id": doc["id"],
            "title": doc["title"],
            "category": doc["category"],
            "content": doc["content"],
            "relatedDocs": related_docs[:3],  # 最多3个相关文档
            "views": doc["views"],
            "updatedAt": doc["updatedAt"]
        }
    
    @staticmethod
    def search_help(
        keyword: str,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        搜索帮助文档
        
        Args:
            keyword: 搜索关键词
            page: 页码
            page_size: 每页数量
            
        Returns:
            搜索结果
        """
        results = []
        
        for doc_id, doc in HelpService.HELP_DOCUMENTS.items():
            # 搜索标题和内容
            if keyword.lower() in doc["title"].lower() or keyword.lower() in doc["content"].lower():
                # 提取匹配内容
                content_lines = doc["content"].split('\n')
                matched_content = ""
                for line in content_lines:
                    if keyword.lower() in line.lower():
                        matched_content = line.strip()
                        break
                
                if not matched_content:
                    matched_content = doc["summary"]
                
                results.append({
                    "id": doc["id"],
                    "title": doc["title"],
                    "category": doc["category"],
                    "summary": doc["summary"],
                    "matchedContent": matched_content
                })
        
        # 分页
        total = len(results)
        start = (page - 1) * page_size
        end = start + page_size
        paginated_results = results[start:end]
        
        total_pages = (total + page_size - 1) // page_size
        
        return {
            "list": paginated_results,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": total_pages
        }
