"""
文书生成服务
集成document_engine，提供API接口
"""

import uuid
import time
from typing import Dict, List, Any, Optional, Tuple
from sqlalchemy.orm import Session
from pathlib import Path
import json

from api.models import Document
from api.schemas import DocumentGenerateRequest, DocumentAnalyzeRequest
from config_loader import get_config
from logger import get_logger

# 导入文书引擎
import sys
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from document_engine.engine import DocumentEngine

logger = get_logger(__name__)


class DocumentService:
    """文书生成服务类"""
    
    def __init__(self, db: Session):
        self.db = db
        self.engine = DocumentEngine(
            config_dir=get_config('paths.document_configs', './document_configs'),
            template_dir=get_config('paths.templates', './templates'),
            output_dir=get_config('paths.outputs', './outputs')
        )
        # 会话管理
        self.sessions: Dict[str, Dict] = {}
    
    def get_template_list(self) -> List[Dict[str, Any]]:
        """
        获取所有可用的文书模板列表
        
        Returns:
            模板信息列表
        """
        try:
            templates = self.engine.list_document_types()
            
            # 格式化模板信息
            formatted_templates = []
            for template in templates:
                template_info = self.engine.get_document_info(template['document_type'])
                if template_info:
                    formatted_templates.append({
                        'template_id': template['document_type'],
                        'name': template['document_name'],
                        'category': template.get('category', '其他'),
                        'description': template.get('description', ''),
                        'version': template.get('version', '1.0'),
                        'required_fields': self._get_required_fields(template_info['fields']),
                        'optional_fields': self._get_optional_fields(template_info['fields']),
                        'has_workflow': template_info.get('has_workflow', False),
                        'legal_requirements': self._get_legal_requirements(template_info.get('legal_validity', {}))
                    })
            
            logger.info(f"获取到 {len(formatted_templates)} 个文书模板")
            return formatted_templates
            
        except Exception as e:
            logger.error(f"获取模板列表失败: {e}", exc_info=True)
            return []
    
    def get_template_info(self, template_id: str) -> Optional[Dict[str, Any]]:
        """
        获取指定模板的详细信息
        
        Args:
            template_id: 模板ID
            
        Returns:
            模板详细信息
        """
        try:
            template_info = self.engine.get_document_info(template_id)
            if not template_info:
                return None
            
            return {
                'template_id': template_id,
                'name': template_info['document_name'],
                'category': template_info.get('category', '其他'),
                'description': template_info.get('description', ''),
                'version': template_info.get('version', '1.0'),
                'fields': template_info['fields'],
                'has_workflow': template_info.get('has_workflow', False),
                'legal_validity': template_info.get('legal_validity', {}),
                'required_fields': self._get_required_fields(template_info['fields']),
                'optional_fields': self._get_optional_fields(template_info['fields'])
            }
            
        except Exception as e:
            logger.error(f"获取模板信息失败: {e}", exc_info=True)
            return None
    
    def start_interactive_generation(self, template_id: str, user_id: int, 
                                   initial_data: Optional[Dict] = None) -> Dict[str, Any]:
        """
        开始交互式文书生成
        
        Args:
            template_id: 模板ID
            user_id: 用户ID
            initial_data: 初始数据
            
        Returns:
            会话信息和第一个问题
        """
        try:
            success, session_id, first_question = self.engine.start_interactive_session(
                template_id, initial_data
            )
            
            if not success:
                raise ValueError(session_id)  # session_id包含错误信息
            
            # 保存会话到内存（也可以保存到数据库）
            self.sessions[session_id] = {
                'user_id': user_id,
                'template_id': template_id,
                'created_at': time.time(),
                'status': 'in_progress'
            }
            
            # 计算进度
            progress = self.engine.get_session_progress(session_id)
            
            return {
                'session_id': session_id,
                'template_id': template_id,
                'next_question': first_question,
                'progress': progress
            }
            
        except Exception as e:
            logger.error(f"开始交互式生成失败: {e}", exc_info=True)
            raise ValueError(f"开始生成失败: {str(e)}")
    
    def answer_question(self, session_id: str, user_id: int, 
                       field_name: str, value: Any) -> Dict[str, Any]:
        """
        回答问题并获取下一个问题
        
        Args:
            session_id: 会话ID
            user_id: 用户ID
            field_name: 字段名
            value: 字段值
            
        Returns:
            下一个问题和进度信息
        """
        try:
            # 验证会话权限
            if session_id not in self.sessions:
                raise ValueError("会话不存在")
            
            session = self.sessions[session_id]
            if session['user_id'] != user_id:
                raise ValueError("无权限访问此会话")
            
            # 回答问题
            success, error, next_question = self.engine.answer_question(
                session_id, field_name, value
            )
            
            if not success:
                raise ValueError(error)
            
            # 获取进度
            progress = self.engine.get_session_progress(session_id)
            
            return {
                'session_id': session_id,
                'next_question': next_question,
                'progress': progress,
                'is_completed': next_question is None
            }
            
        except Exception as e:
            logger.error(f"回答问题失败: {e}", exc_info=True)
            raise ValueError(f"回答问题失败: {str(e)}")
    
    def finish_generation(self, session_id: str, user_id: int) -> Dict[str, Any]:
        """
        完成文书生成
        
        Args:
            session_id: 会话ID
            user_id: 用户ID
            
        Returns:
            生成结果信息
        """
        try:
            # 验证会话权限
            if session_id not in self.sessions:
                raise ValueError("会话不存在")
            
            session = self.sessions[session_id]
            if session['user_id'] != user_id:
                raise ValueError("无权限访问此会话")
            
            # 生成文书
            success, message, output_path = self.engine.generate_from_session(session_id)
            
            if not success:
                raise ValueError(message)
            
            # 保存到数据库
            document_record = self._save_document_record(
                user_id=user_id,
                template_id=session['template_id'],
                session_id=session_id,
                file_path=output_path
            )
            
            # 清理会话
            self.sessions[session_id]['status'] = 'completed'
            
            return {
                'document_id': document_record.id,
                'filename': Path(output_path).name,
                'file_path': output_path,
                'download_url': f"/api/v1/document/download/{document_record.id}",
                'preview_url': f"/api/v1/document/preview/{document_record.id}",
                'created_at': document_record.created_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"完成生成失败: {e}", exc_info=True)
            raise ValueError(f"完成生成失败: {str(e)}")
    
    def analyze_document_data(self, template_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        分析文书数据完整性
        
        Args:
            template_id: 模板ID
            data: 文书数据
            
        Returns:
            分析结果
        """
        try:
            # 获取缺失字段
            missing_fields = self.engine.get_missing_fields(template_id, data)
            
            # 验证数据
            is_valid, errors = self.engine.validate_document_data(template_id, data)
            
            # 计算完成度
            template_info = self.engine.get_document_info(template_id)
            if template_info:
                total_required = len(self._get_required_fields(template_info['fields']))
                completed_required = total_required - len(missing_fields)
                completion_rate = completed_required / total_required if total_required > 0 else 1.0
            else:
                completion_rate = 0.0
            
            return {
                'missing_fields': missing_fields,
                'completion_rate': completion_rate,
                'can_generate': is_valid and len(missing_fields) == 0,
                'validation_errors': errors if not is_valid else [],
                'total_fields': len(template_info['fields']) if template_info else 0,
                'completed_fields': len(data)
            }
            
        except Exception as e:
            logger.error(f"分析文书数据失败: {e}", exc_info=True)
            raise ValueError(f"分析失败: {str(e)}")
    
    def generate_document_direct(self, template_id: str, user_id: int, 
                               data: Dict[str, Any]) -> Dict[str, Any]:
        """
        直接生成文书（非交互式）
        
        Args:
            template_id: 模板ID
            user_id: 用户ID
            data: 文书数据
            
        Returns:
            生成结果
        """
        try:
            # 生成文书
            success, message, output_path = self.engine.generate_document(
                template_id, data, validate=True
            )
            
            if not success:
                raise ValueError(message)
            
            # 保存到数据库
            document_record = self._save_document_record(
                user_id=user_id,
                template_id=template_id,
                session_id=None,
                file_path=output_path,
                data=data
            )
            
            return {
                'document_id': document_record.id,
                'filename': Path(output_path).name,
                'file_path': output_path,
                'download_url': f"/api/v1/document/download/{document_record.id}",
                'preview_url': f"/api/v1/document/preview/{document_record.id}",
                'created_at': document_record.created_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"直接生成文书失败: {e}", exc_info=True)
            raise ValueError(f"生成失败: {str(e)}")
    
    def get_user_documents(self, user_id: int, skip: int = 0, limit: int = 20) -> Dict[str, Any]:
        """
        获取用户的文书列表
        
        Args:
            user_id: 用户ID
            skip: 跳过数量
            limit: 返回数量
            
        Returns:
            文书列表
        """
        try:
            # 查询总数
            total = self.db.query(Document).filter(
                Document.user_id == user_id,
                Document.status != 'deleted'
            ).count()
            
            # 查询记录
            documents = self.db.query(Document).filter(
                Document.user_id == user_id,
                Document.status != 'deleted'
            ).order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
            
            items = []
            for doc in documents:
                items.append({
                    'document_id': doc.id,
                    'document_type': doc.document_type,
                    'title': doc.title,
                    'status': doc.status,
                    'created_at': doc.created_at.isoformat(),
                    'updated_at': doc.updated_at.isoformat(),
                    'download_url': f"/api/v1/document/download/{doc.id}",
                    'preview_url': f"/api/v1/document/preview/{doc.id}"
                })
            
            return {
                'total': total,
                'items': items,
                'skip': skip,
                'limit': limit
            }
            
        except Exception as e:
            logger.error(f"获取用户文书列表失败: {e}", exc_info=True)
            raise ValueError(f"获取文书列表失败: {str(e)}")
    
    def get_document_by_id(self, document_id: int, user_id: int) -> Optional[Document]:
        """
        根据ID获取文书记录
        
        Args:
            document_id: 文书ID
            user_id: 用户ID
            
        Returns:
            文书记录
        """
        return self.db.query(Document).filter(
            Document.id == document_id,
            Document.user_id == user_id,
            Document.status != 'deleted'
        ).first()
    
    def delete_document(self, document_id: int, user_id: int) -> bool:
        """
        删除文书
        
        Args:
            document_id: 文书ID
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        try:
            document = self.get_document_by_id(document_id, user_id)
            if not document:
                return False
            
            # 软删除
            document.status = 'deleted'
            self.db.commit()
            
            logger.info(f"用户 {user_id} 删除文书 {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"删除文书失败: {e}", exc_info=True)
            self.db.rollback()
            return False
    
    def _get_required_fields(self, fields: Dict) -> List[str]:
        """获取必填字段列表"""
        required = []
        for field_name, field_config in fields.items():
            if field_config.get('required', False):
                required.append(field_name)
        return required
    
    def _get_optional_fields(self, fields: Dict) -> List[str]:
        """获取可选字段列表"""
        optional = []
        for field_name, field_config in fields.items():
            if not field_config.get('required', False):
                optional.append(field_name)
        return optional
    
    def _get_legal_requirements(self, legal_validity: Dict) -> List[str]:
        """获取法律效力要求"""
        requirements = []
        if legal_validity:
            essential_elements = legal_validity.get('essential_elements', [])
            for element in essential_elements:
                if isinstance(element, dict):
                    requirements.append(element.get('description', ''))
                else:
                    requirements.append(str(element))
        return requirements
    
    def _save_document_record(self, user_id: int, template_id: str, 
                            session_id: Optional[str], file_path: str,
                            data: Optional[Dict] = None) -> Document:
        """保存文书记录到数据库"""
        try:
            # 获取模板信息
            template_info = self.engine.get_document_info(template_id)
            title = template_info['document_name'] if template_info else template_id
            
            document = Document(
                user_id=user_id,
                document_type=template_id,
                title=title,
                content=json.dumps(data, ensure_ascii=False) if data else None,
                file_path=file_path,
                status='completed'
            )
            
            self.db.add(document)
            self.db.commit()
            self.db.refresh(document)
            
            return document
            
        except Exception as e:
            logger.error(f"保存文书记录失败: {e}", exc_info=True)
            self.db.rollback()
            raise