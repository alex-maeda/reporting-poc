from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from enum import Enum

class DictationMode(str, Enum):
    GENERATIVE = "generative"
    FIELD_BY_FIELD = "field_by_field"

class SessionInitRequest(BaseModel):
    patient_metadata: Optional[Dict[str, Any]] = None
    dictation_mode: DictationMode = DictationMode.GENERATIVE
    template_type: Optional[str] = None

class SessionInitResponse(BaseModel):
    session_id: str
    dictation_mode: str
    template_type: Optional[str] = None
    patient_context: Optional[Dict[str, Any]] = None

class CorrectionRequest(BaseModel):
    correction_text: str
    target_field: Optional[str] = None
    context: Optional[str] = None

class PartialReportResponse(BaseModel):
    session_id: str
    report_fields: Dict[str, str]
    completion_percentage: float
    confidence_scores: Dict[str, float]
    template_type: str

class SessionStatusResponse(BaseModel):
    session_id: str
    is_active: bool
    dictation_mode: str
    transcript_count: int
    report_status: str
    last_activity: str
    exam_type: Optional[str] = None
    patient_metadata: Optional[Dict[str, Any]] = None

class FieldPromptResponse(BaseModel):
    field_name: str
    prompt_text: str
    current_value: Optional[str] = None
    is_complete: bool = False