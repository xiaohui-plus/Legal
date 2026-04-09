"""
法律文书生成引擎

这是一个插件化的文书生成系统，支持：
- 动态加载文书配置
- 字段验证
- 交互式问答
- 模板渲染
- 法律效力检查
"""

from .registry import DocumentRegistry
from .validator import FieldValidator
from .interactive import InteractiveGuide
from .renderer import TemplateRenderer
from .legal_validity_checker import LegalValidityChecker
from .smart_guide import SmartGuide
from .engine import DocumentEngine

__version__ = "1.0.0"
__all__ = [
    "DocumentRegistry",
    "FieldValidator",
    "InteractiveGuide",
    "TemplateRenderer",
    "LegalValidityChecker",
    "SmartGuide",
    "DocumentEngine",
]
