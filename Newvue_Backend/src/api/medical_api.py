from fastapi import APIRouter, HTTPException, status
from src.model.schemas import (
    TranscriptionRequest, TranscriptionResponse, ReportResponse,
    SessionDataResponse, UpdateTranscriptionRequest, HealthCheckResponse,
    LiveProcessResponse
)
from src.core.medical_service import MedicalService
from src.utils.logging_config import logger
from datetime import datetime

router = APIRouter()
medical_service = MedicalService()

@router.get("/health", response_model=HealthCheckResponse)
def health_check():
    """Health check endpoint"""
    return HealthCheckResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        services={"s3": "healthy", "bedrock": "healthy", "transcribe": "healthy"}
    )

@router.post("/transcription", response_model=TranscriptionResponse, status_code=status.HTTP_201_CREATED)
def store_transcription(request: TranscriptionRequest):
    """Store transcription text in S3"""
    try:
        result = medical_service.store_transcription(request.transcript_text)
        return TranscriptionResponse(
            session_id=result["session_id"],
            timestamp=result["timestamp"],
            message="Transcription stored successfully"
        )
    except Exception as e:
        logger.error(f"Error storing transcription: {e}")
        raise HTTPException(status_code=500, detail="Failed to store transcription")

@router.get("/transcription/{session_id}", response_model=SessionDataResponse)
def get_transcription_data(session_id: str):
    """Get transcription data by session_id"""
    try:
        result = medical_service.get_transcription(session_id)
        if not result:
            raise HTTPException(status_code=404, detail="Transcription not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting transcription: {e}")
        raise HTTPException(status_code=500, detail="Failed to get transcription")

@router.get("/report/{session_id}", response_model=ReportResponse)
def get_report(session_id: str):
    """Get report by session_id"""
    try:
        result = medical_service.get_report(session_id)
        if not result:
            raise HTTPException(status_code=404, detail="Report not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting report: {e}")
        raise HTTPException(status_code=500, detail="Failed to get report")

@router.patch("/transcription/{session_id}", response_model=TranscriptionResponse)
def update_transcription(session_id: str, request: UpdateTranscriptionRequest):
    """Update transcription text"""
    try:
        result = medical_service.update_transcription(session_id, request.transcript_text)
        return TranscriptionResponse(
            session_id=session_id,
            timestamp=result["timestamp"],
            message="Transcription updated successfully"
        )
    except Exception as e:
        logger.error(f"Error updating transcription: {e}")
        raise HTTPException(status_code=500, detail="Failed to update transcription")

@router.patch("/report/{session_id}", response_model=ReportResponse)
def update_report(session_id: str, request: UpdateTranscriptionRequest):
    """Update report text in S3"""
    try:
        result = medical_service.update_report(session_id, request.transcript_text)
        return ReportResponse(
            session_id=session_id,
            report_text=request.transcript_text,
            timestamp=result["timestamp"]
        )
    except Exception as e:
        logger.error(f"Error updating report: {e}")
        raise HTTPException(status_code=500, detail="Failed to update report")

@router.post("/process", response_model=LiveProcessResponse, status_code=status.HTTP_201_CREATED)
def process_live_transcription(request: TranscriptionRequest):
    """Process live transcription and generate report
    
    Routes to appropriate prompt based on dictation_mode:
    - generative: Uses agent_prompt.py (full dictation processing)
    - field_by_field: Uses field_prompt.py (structured field-based processing)
    
    Template and dictation_mode can be provided in two ways:
    1. Directly via template_type parameter (MR_HEAD, CT_SPINE, or XR_CHEST)
    2. Via session_id (template and mode will be retrieved from session context)
    
    At least one must be provided.
    """
    try:
        # Log incoming request for debugging
        logger.info(f"Process request - session_id: {request.session_id}, template_type: {request.template_type}, transcript length: {len(request.transcript_text)}")
        
        # Check all active sessions for debugging
        from src.core.session_manager import session_manager
        from src.model.session_schemas import DictationMode
        active_sessions = list(session_manager.active_sessions.keys())
        logger.info(f"Active sessions: {active_sessions}")
        
        template_type = request.template_type
        dictation_mode = DictationMode.GENERATIVE  # Default mode
        
        # If session_id is provided, get template and mode from session
        if request.session_id:
            session = session_manager.get_session(request.session_id)
            if session:
                if not template_type and session.template_type:
                    template_type = session.template_type
                    logger.info(f"Using template from session {request.session_id}: {template_type}")
                
                # Get dictation mode from session
                dictation_mode = session.dictation_mode
                logger.info(f"Using dictation mode from session {request.session_id}: {dictation_mode.value}")
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Session {request.session_id} not found"
                )
        
        # WORKAROUND: If no session_id provided, try to find the most recent active session
        if not template_type and not request.session_id:
            if session_manager.active_sessions:
                # Get the most recently active session
                most_recent_session = max(
                    session_manager.active_sessions.values(),
                    key=lambda s: s.last_activity
                )
                if most_recent_session and most_recent_session.template_type:
                    template_type = most_recent_session.template_type
                    dictation_mode = most_recent_session.dictation_mode
                    logger.warning(
                        f"No session_id provided. Using template and mode from most recent session "
                        f"{most_recent_session.session_id}: {template_type}, {dictation_mode.value}"
                    )
        
        # Validate that template_type is available
        if not template_type:
            # TEMPORARY FALLBACK: Use XR_CHEST as default
            # TODO: Remove this fallback once frontend is updated to pass template_type or session_id
            template_type = "XR_CHEST"
            logger.warning(
                f"No template_type or session_id provided. Using default template: {template_type}. "
                "This is a temporary fallback. Frontend should be updated to pass template_type or session_id."
            )
        
        # Route based on dictation_mode
        logger.info(f"Processing with mode: {dictation_mode.value}, template: {template_type}")
        
        result = medical_service.process_live_transcription(
            request.transcript_text, 
            template_type=template_type,
            dictation_mode=dictation_mode
        )
        return LiveProcessResponse(
            session_id=result["session_id"],
            transcription_stored=True,
            report_generated=True,
            report_text=result["report"]["report_text"],
            timestamp=result["report"]["timestamp"]
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing transcription: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process transcription: {str(e)}")