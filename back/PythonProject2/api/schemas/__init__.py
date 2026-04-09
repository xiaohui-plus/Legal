# API Schemas Package
# This package contains all Pydantic schemas for API validation

# The main schemas are in ../schemas.py (parent level)
# We need to import them here to make them available as api.schemas.*

import sys
from pathlib import Path

# Get the parent directory (api/)
parent_dir = Path(__file__).parent.parent
if str(parent_dir) not in sys.path:
    sys.path.insert(0, str(parent_dir))

# Import all schemas from the parent-level schemas.py
try:
    # Import from schemas module (which is api/schemas.py)
    import importlib.util
    spec = importlib.util.spec_from_file_location("_schemas", parent_dir / "schemas.py")
    _schemas_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(_schemas_module)
    
    # Export all public classes
    ResponseModel = _schemas_module.ResponseModel
    ErrorResponse = _schemas_module.ErrorResponse
    UserBase = _schemas_module.UserBase
    UserCreate = _schemas_module.UserCreate
    UserLogin = _schemas_module.UserLogin
    UserResponse = _schemas_module.UserResponse
    TokenResponse = _schemas_module.TokenResponse
    LegalQuestionRequest = _schemas_module.LegalQuestionRequest
    LegalAnswerResponse = _schemas_module.LegalAnswerResponse
    QAHistoryResponse = _schemas_module.QAHistoryResponse
    QARatingRequest = _schemas_module.QARatingRequest
    DocumentGenerateRequest = _schemas_module.DocumentGenerateRequest
    DocumentAnalyzeRequest = _schemas_module.DocumentAnalyzeRequest
    DocumentAnalyzeResponse = _schemas_module.DocumentAnalyzeResponse
    DocumentResponse = _schemas_module.DocumentResponse
    DocumentTemplateInfo = _schemas_module.DocumentTemplateInfo
    FileUploadResponse = _schemas_module.FileUploadResponse
    FeedbackCreate = _schemas_module.FeedbackCreate
    FeedbackResponse = _schemas_module.FeedbackResponse
    HealthCheckResponse = _schemas_module.HealthCheckResponse
    PaginationParams = _schemas_module.PaginationParams
    PaginatedResponse = _schemas_module.PaginatedResponse
    EvidenceUploadRequest = _schemas_module.EvidenceUploadRequest
    EvidenceFileResponse = _schemas_module.EvidenceFileResponse
    EvidenceUploadResponse = _schemas_module.EvidenceUploadResponse
    EvidenceAnalysisResponse = _schemas_module.EvidenceAnalysisResponse
    EvidenceChainNode = _schemas_module.EvidenceChainNode
    EvidenceChainEdge = _schemas_module.EvidenceChainEdge
    EvidenceChainData = _schemas_module.EvidenceChainData
    EvidenceChainResponse = _schemas_module.EvidenceChainResponse
    RiskAssessmentRequest = _schemas_module.RiskAssessmentRequest
    RiskDimensions = _schemas_module.RiskDimensions
    CompensationPrediction = _schemas_module.CompensationPrediction
    RiskAssessmentResponse = _schemas_module.RiskAssessmentResponse
    CaseSimulationRequest = _schemas_module.CaseSimulationRequest
    CaseSimulationResponse = _schemas_module.CaseSimulationResponse
    
except Exception as e:
    print(f"Warning: Could not import schemas from parent: {e}")
    # Fallback: define minimal schemas to avoid import errors
    from pydantic import BaseModel
    
    class ResponseModel(BaseModel):
        pass
    
    class UserCreate(BaseModel):
        pass
    
    class UserLogin(BaseModel):
        pass
    
    class UserResponse(BaseModel):
        pass
    
    class TokenResponse(BaseModel):
        pass

# Import personal center schemas from this package
from .personal_center import *

__all__ = [
    'ResponseModel',
    'ErrorResponse',
    'UserBase',
    'UserCreate',
    'UserLogin',
    'UserResponse',
    'TokenResponse',
    'LegalQuestionRequest',
    'LegalAnswerResponse',
    'QAHistoryResponse',
    'QARatingRequest',
    'DocumentGenerateRequest',
    'DocumentAnalyzeRequest',
    'DocumentAnalyzeResponse',
    'DocumentResponse',
    'DocumentTemplateInfo',
    'FileUploadResponse',
    'FeedbackCreate',
    'FeedbackResponse',
    'HealthCheckResponse',
    'PaginationParams',
    'PaginatedResponse',
    'EvidenceUploadRequest',
    'EvidenceFileResponse',
    'EvidenceUploadResponse',
    'EvidenceAnalysisResponse',
    'EvidenceChainNode',
    'EvidenceChainEdge',
    'EvidenceChainData',
    'EvidenceChainResponse',
    'RiskAssessmentRequest',
    'RiskDimensions',
    'CompensationPrediction',
    'RiskAssessmentResponse',
    'CaseSimulationRequest',
    'CaseSimulationResponse',
]
