from fastapi import APIRouter, HTTPException, status
from src.model.session_schemas import (
    SessionInitRequest, SessionInitResponse, CorrectionRequest,
    PartialReportResponse, SessionStatusResponse, FieldPromptResponse,
    DictationMode
)
from pydantic import BaseModel
from src.core.session_manager import session_manager
from src.core.realtime_processor import realtime_processor
from src.core.field_report_generator import generate_field_report, get_available_templates
from src.utils.logging_config import logger
from datetime import datetime

router = APIRouter()

@router.get("/templates")
async def get_templates():
    """Get list of available templates for field-by-field mode"""
    try:
        templates = get_available_templates()
        
        return {
            "templates": templates,
            "count": len(templates),
            "default": "XR_CHEST"
        }
    except Exception as e:
        logger.error(f"Error getting templates: {e}")
        raise HTTPException(status_code=500, detail="Failed to get templates")

@router.get("/templates/{template_id}")
async def get_template_details(template_id: str):
    """Get detailed information about a specific template"""
    try:
        templates = get_available_templates()
        template = next((t for t in templates if t["id"] == template_id), None)
        
        if not template:
            raise HTTPException(status_code=404, detail=f"Template {template_id} not found")
        
        # Add field prompts and template structure
        from src.core.field_report_generator import get_template_fields, get_template_structure
        field_prompts = get_template_fields(template_id)
        template_structure = get_template_structure(template_id)
        
        template["field_prompts"] = field_prompts
        template["structure"] = template_structure
        
        return template
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting template details: {e}")
        raise HTTPException(status_code=500, detail="Failed to get template details")

@router.post("/session/initialize", response_model=SessionInitResponse)
async def initialize_session(request: SessionInitRequest):
    """Initialize new session with patient metadata and dictation mode"""
    try:
        session = session_manager.create_session(
            patient_metadata=request.patient_metadata,
            dictation_mode=request.dictation_mode,
            template_type=request.template_type
        )
        
        return SessionInitResponse(
            session_id=session.session_id,
            dictation_mode=session.dictation_mode.value,
            template_type=session.template_type,
            patient_context=session.patient_metadata
        )
    except Exception as e:
        logger.error(f"Error initializing session: {e}")
        raise HTTPException(status_code=500, detail="Failed to initialize session")

@router.patch("/session/{session_id}/mode")
async def update_dictation_mode(session_id: str, mode: DictationMode):
    """Update session dictation mode"""
    try:
        success = session_manager.update_session_mode(session_id, mode)
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {"session_id": session_id, "dictation_mode": mode.value, "updated": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating session mode: {e}")
        raise HTTPException(status_code=500, detail="Failed to update session mode")

@router.post("/session/{session_id}/correct")
async def apply_correction(session_id: str, request: CorrectionRequest):
    """Apply real-time correction to session"""
    try:
        # Check if session exists first
        session = session_manager.get_session(session_id)
        logger.info(f"Looking for session {session_id}, found: {session is not None}")
        logger.info(f"Active sessions: {list(session_manager.active_sessions.keys())}")
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Apply correction directly to session
        session.add_correction(request.correction_text, request.target_field)
        
        # Create a basic response
        result = {
            "type": "correction_applied",
            "session_id": session_id,
            "updated_fields": session.current_report_state,
            "correction_text": request.correction_text
        }
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error applying correction: {e}")
        raise HTTPException(status_code=500, detail="Failed to apply correction")

@router.get("/session/{session_id}/status", response_model=SessionStatusResponse)
async def get_session_status(session_id: str):
    """Get session status and progress"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Determine report status
        completion = session.get_completion_percentage()
        if completion == 0:
            report_status = "not_started"
        elif completion < 50:
            report_status = "in_progress"
        elif completion < 100:
            report_status = "partial"
        else:
            report_status = "complete"
        
        return SessionStatusResponse(
            session_id=session_id,
            is_active=session.is_active,
            dictation_mode=session.dictation_mode.value,
            transcript_count=len(session.transcript_history),
            report_status=report_status,
            last_activity=session.last_activity.isoformat(),
            exam_type=session.template_type,
            patient_metadata=session.patient_metadata
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get session status")

@router.get("/session/{session_id}/partial-report", response_model=PartialReportResponse)
async def get_partial_report(session_id: str):
    """Get current partial report state"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return PartialReportResponse(
            session_id=session_id,
            report_fields=session.current_report_state,
            completion_percentage=session.get_completion_percentage(),
            confidence_scores=session.confidence_scores,
            template_type=session.template_type or "auto"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting partial report: {e}")
        raise HTTPException(status_code=500, detail="Failed to get partial report")

@router.get("/session/{session_id}/field-prompt", response_model=FieldPromptResponse)
async def get_current_field_prompt(session_id: str):
    """Get current field prompt for field-by-field mode"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if session.dictation_mode != DictationMode.FIELD_BY_FIELD:
            raise HTTPException(status_code=400, detail="Session not in field-by-field mode")
        
        # Get field prompts
        field_prompts = realtime_processor._get_field_prompts(session.template_type)
        
        if not session.current_field and field_prompts:
            session.current_field = list(field_prompts.keys())[0]
        
        current_field = session.current_field or "clinical_indication"
        prompt_text = field_prompts.get(current_field, "Please describe your findings")
        current_value = session.current_report_state.get(current_field, "")
        is_complete = session.field_completion_status.get(current_field, False)
        
        return FieldPromptResponse(
            field_name=current_field,
            prompt_text=prompt_text,
            current_value=current_value,
            is_complete=is_complete
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting field prompt: {e}")
        raise HTTPException(status_code=500, detail="Failed to get field prompt")

@router.post("/session/{session_id}/next-field")
async def advance_to_next_field(session_id: str):
    """Advance to next field in field-by-field mode"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if session.dictation_mode != DictationMode.FIELD_BY_FIELD:
            raise HTTPException(status_code=400, detail="Session not in field-by-field mode")
        
        # Get field prompts and advance to next
        field_prompts = realtime_processor._get_field_prompts(session.template_type)
        field_list = list(field_prompts.keys())
        
        if session.current_field in field_list:
            current_index = field_list.index(session.current_field)
            if current_index < len(field_list) - 1:
                session.current_field = field_list[current_index + 1]
            else:
                session.current_field = None  # All fields complete
        
        return {
            "session_id": session_id,
            "current_field": session.current_field,
            "fields_remaining": len(field_list) - (field_list.index(session.current_field) + 1) if session.current_field else 0
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error advancing field: {e}")
        raise HTTPException(status_code=500, detail="Failed to advance field")

@router.post("/session/{session_id}/generate-field-report")
async def generate_final_field_report(session_id: str):
    """Generate final report from field-by-field data using 3-tier approach"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if session.dictation_mode != DictationMode.FIELD_BY_FIELD:
            raise HTTPException(status_code=400, detail="Session not in field-by-field mode")
        
        if not session.template_type:
            raise HTTPException(status_code=400, detail="No template type specified")
        
        # Use field_transcripts if available, otherwise use current_report_state
        field_data = session.field_transcripts if session.field_transcripts else session.current_report_state
        
        if not field_data:
            raise HTTPException(status_code=400, detail="No field data available")
        
        # Process field-by-field report (store transcription and generate/store report)
        from src.core.medical_service import medical_service
        result = medical_service.process_field_by_field_report(
            session_id=session_id,
            field_data=field_data,
            template_type=session.template_type
        )
        
        return {
            "session_id": result["session_id"],
            "report_text": result["report"]["report_text"],
            "method_used": result["method_used"],
            "template_type": result["template_type"],
            "fields_used": result["fields_used"],
            "transcription_stored": True,
            "report_stored": True,
            "transcription_key": result["transcription"]["key"],
            "report_key": result["report"]["key"],
            "timestamp": result["report"]["timestamp"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating field report: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate field report: {str(e)}")

@router.post("/session/{session_id}/pause")
async def pause_session(session_id: str):
    """Pause dictation session"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if not session.is_active:
            raise HTTPException(status_code=400, detail="Session is not active")
        
        if session.is_paused:
            raise HTTPException(status_code=400, detail="Session is already paused")
        
        # Pause the session state
        session.pause()
        
        # Pause audio processing in STT service
        from src.core.stt_service import stt_service
        audio_paused = stt_service.pause_session_audio(session_id)
        
        return {
            "session_id": session_id,
            "status": "paused",
            "is_paused": True,
            "pause_count": session.pause_count,
            "audio_paused": audio_paused,
            "message": "Session and audio processing paused successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error pausing session: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to pause session: {str(e)}")

@router.post("/session/{session_id}/resume")
async def resume_session(session_id: str):
    """Resume paused dictation session"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if not session.is_active:
            raise HTTPException(status_code=400, detail="Session is not active")
        
        if not session.is_paused:
            raise HTTPException(status_code=400, detail="Session is not paused")
        
        # Resume the session state
        session.resume()
        
        # Resume audio processing in STT service
        from src.core.stt_service import stt_service
        audio_resumed = stt_service.resume_session_audio(session_id)
        
        return {
            "session_id": session_id,
            "status": "active",
            "is_paused": False,
            "total_pause_duration": session.total_pause_duration,
            "audio_resumed": audio_resumed,
            "message": "Session and audio processing resumed successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resuming session: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to resume session: {str(e)}")

@router.post("/session/{session_id}/stop")
async def stop_session(session_id: str):
    """Stop and finalize dictation session"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        if not session.is_active:
            raise HTTPException(status_code=400, detail="Session is already stopped")
        
        # Mark session as inactive
        session.is_active = False
        session.is_paused = False
        session.last_activity = datetime.now()
        
        # Calculate session duration
        session_duration = (datetime.now() - session.created_at).total_seconds()
        active_duration = session_duration - session.total_pause_duration
        
        return {
            "session_id": session_id,
            "status": "stopped",
            "is_active": False,
            "transcript_count": len(session.transcript_history),
            "session_duration": session_duration,
            "active_duration": active_duration,
            "pause_count": session.pause_count,
            "message": "Session stopped successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error stopping session: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to stop session: {str(e)}")

@router.post("/session/{session_id}/reset")
async def reset_session(session_id: str):
    """Reset session - clear all transcripts and reports, start fresh"""
    try:
        session = session_manager.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Reset the session
        success = session_manager.reset_session(session_id)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to reset session")
        
        return {
            "session_id": session_id,
            "status": "reset",
            "is_active": True,
            "is_paused": False,
            "transcript_count": 0,
            "dictation_mode": session.dictation_mode.value,
            "template_type": session.template_type,
            "current_field": session.current_field,
            "message": "Session reset successfully - ready for new dictation"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting session: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to reset session: {str(e)}")