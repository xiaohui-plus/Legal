# API Models Package
# This package contains all SQLAlchemy models

import sys
from pathlib import Path
import importlib.util

# Get the parent directory (api/)
parent_dir = Path(__file__).parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))

# Import all models from the parent-level models.py FIRST
# This ensures User is defined before personal_center models try to reference it
try:
    # Import from models module (which is api/models.py)
    spec = importlib.util.spec_from_file_location("_models", parent_dir / "models.py")
    _models_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(_models_module)
    
    # Export all model classes
    User = _models_module.User
    LoginAttempt = _models_module.LoginAttempt
    Document = _models_module.Document
    QAHistory = _models_module.QAHistory
    Feedback = _models_module.Feedback
    UploadedFile = _models_module.UploadedFile
    APILog = _models_module.APILog
    EvidenceFile = _models_module.EvidenceFile
    EvidenceAnalysis = _models_module.EvidenceAnalysis
    EvidenceChain = _models_module.EvidenceChain
    RiskAssessment = _models_module.RiskAssessment
    CaseSimulation = _models_module.CaseSimulation
    EvidenceEvaluationReport = _models_module.EvidenceEvaluationReport
    
except Exception as e:
    print(f"Warning: Could not import models from parent: {e}")
    # Fallback: import from database to avoid errors
    from api.database import Base
    from sqlalchemy import Column, Integer, String
    
    class User(Base):
        __tablename__ = "users_fallback"
        id = Column(Integer, primary_key=True)
        username = Column(String(50))

# IMPORTANT: Import personal center models AFTER User is defined
from .personal_center import *

__all__ = [
    'User',
    'LoginAttempt',
    'Document',
    'QAHistory',
    'Feedback',
    'UploadedFile',
    'APILog',
    'EvidenceFile',
    'EvidenceAnalysis',
    'EvidenceChain',
    'RiskAssessment',
    'CaseSimulation',
    'EvidenceEvaluationReport',
    # Personal center models
    'Consultation',
    'Message',
    'UserDocument',
    'UserDocumentVersion',
    'Evidence',
    'Favorite',
    'Calculation',
    'ServiceRequest',
    'UserFeedback',  # 重命名以避免与models.py中的Feedback冲突
    'LoginDevice',
    'DataExport',
]
