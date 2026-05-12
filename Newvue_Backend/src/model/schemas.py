from pydantic import BaseModel, Field
from typing import Optional

class TranscriptionRequest(BaseModel):
    transcript_text: str = Field(..., min_length=1, max_length=10000)
    template_type: Optional[str] = Field(None, description="Template type: MR_HEAD, CT_SPINE, or XR_CHEST")
    session_id: Optional[str] = Field(None, description="Session ID to get template from session context")

class TranscriptionResponse(BaseModel):
    session_id: str
    timestamp: str
    message: str

class ReportResponse(BaseModel):
    session_id: str
    report_text: str
    timestamp: Optional[str] = None

class SessionDataResponse(BaseModel):
    session_id: str
    transcript_text: str
    timestamp: Optional[str] = None
    s3_key: str

class UpdateTranscriptionRequest(BaseModel):
    transcript_text: str = Field(..., min_length=1, max_length=10000)

class HealthCheckResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    services: dict

class LiveProcessResponse(BaseModel):
    session_id: str
    transcription_stored: bool
    report_generated: bool
    report_text: str
    timestamp: str

class STTMetadata(BaseModel):
    type: str
    session_id: Optional[str] = Field(None, description="Optional session_id for tracking")
    patient_metadata: Optional[dict] = Field(None, description="Patient metadata for context")
    dictation_mode: Optional[str] = Field("generative", description="Dictation mode: generative or field_by_field")
    template_type: Optional[str] = Field(None, description="Template type for field-by-field mode")