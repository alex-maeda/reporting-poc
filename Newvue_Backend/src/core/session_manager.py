import uuid
from datetime import datetime
from typing import Dict, Optional, Any, List
from src.model.session_schemas import DictationMode
from src.utils.logging_config import logger

class SessionContext:
    def __init__(self, session_id: str, dictation_mode: DictationMode = DictationMode.GENERATIVE):
        self.session_id = session_id
        self.dictation_mode = dictation_mode
        self.patient_metadata: Optional[Dict[str, Any]] = None
        self.template_type: Optional[str] = None
        self.transcript_history: List[str] = []
        self.corrections: List[Dict[str, Any]] = []
        self.current_report_state: Dict[str, str] = {}
        self.confidence_scores: Dict[str, float] = {}
        self.partial_transcripts: List[str] = []
        self.is_active: bool = True
        self.is_paused: bool = False  # Track pause state
        self.created_at: datetime = datetime.now()
        self.last_activity: datetime = datetime.now()
        self.current_field: Optional[str] = None
        self.field_completion_status: Dict[str, bool] = {}
        self.field_transcripts: Dict[str, str] = {}  # Store transcripts per field
        self.pause_count: int = 0  # Track number of pauses
        self.total_pause_duration: float = 0.0  # Track total pause time
        self.last_pause_time: Optional[datetime] = None
        # Enhanced WebSocket format support
        self.commit_counter: int = 0  # Track commit sequence
        self.transcript_commits: List[Dict[str, Any]] = []  # Store commit history

    def add_transcript(self, transcript: str, is_partial: bool = False):
        """Add transcript to session history"""
        self.last_activity = datetime.now()
        if is_partial:
            self.partial_transcripts.append(transcript)
        else:
            self.transcript_history.append(transcript)
            self.partial_transcripts.clear()

    def generate_commit_id(self) -> str:
        """Generate unique commit ID for transcript versioning"""
        self.commit_counter += 1
        return f"commit-{self.session_id[-8:]}-{self.commit_counter:04d}"

    def add_transcript_commit(self, transcript: str, is_partial: bool = False, confidence: Optional[float] = None) -> str:
        """Add transcript with commit ID for enhanced WebSocket format"""
        commit_id = self.generate_commit_id()
        
        commit_data = {
            "commit_id": commit_id,
            "transcript": transcript,
            "is_partial": is_partial,
            "confidence": confidence,
            "timestamp": datetime.now().isoformat(),
            "sequence": self.commit_counter
        }
        
        self.transcript_commits.append(commit_data)
        self.last_activity = datetime.now()
        
        # Also update the regular transcript history for backward compatibility
        if is_partial:
            self.partial_transcripts.append(transcript)
        else:
            self.transcript_history.append(transcript)
            self.partial_transcripts.clear()
            
            # # For field-by-field mode, accumulate transcript in current field
            # if self.dictation_mode == DictationMode.FIELD_BY_FIELD and self.current_field:
            #     if self.current_field not in self.field_transcripts:
            #         self.field_transcripts[self.current_field] = ""
            #     # Append transcript to current field with space
            #     self.field_transcripts[self.current_field] += " " + transcript
            #     self.field_transcripts[self.current_field] = self.field_transcripts[self.current_field].strip()
        
        return commit_id

    def add_correction(self, correction_text: str, target_field: Optional[str] = None):
        """Add correction to session"""
        correction = {
            "text": correction_text,
            "target_field": target_field,
            "timestamp": datetime.now().isoformat(),
            "applied": False
        }
        self.corrections.append(correction)
        self.last_activity = datetime.now()

    def update_report_field(self, field_name: str, value: str, confidence: float = 1.0):
        """Update specific report field"""
        self.current_report_state[field_name] = value
        self.confidence_scores[field_name] = confidence
        self.last_activity = datetime.now()

    def get_full_transcript(self) -> str:
        """Get combined transcript text"""
        return " ".join(self.transcript_history)

    def pause(self):
        """Pause the session"""
        if not self.is_paused:
            self.is_paused = True
            self.last_pause_time = datetime.now()
            self.pause_count += 1
            self.last_activity = datetime.now()
            logger.info(f"Session {self.session_id} paused")

    def resume(self):
        """Resume the session"""
        if self.is_paused:
            self.is_paused = False
            if self.last_pause_time:
                pause_duration = (datetime.now() - self.last_pause_time).total_seconds()
                self.total_pause_duration += pause_duration
            self.last_pause_time = None
            self.last_activity = datetime.now()
            logger.info(f"Session {self.session_id} resumed")

    def get_completion_percentage(self) -> float:
        """Calculate report completion percentage"""
        if not self.template_type:
            return 0.0
        
        # Define expected fields per template
        template_fields = {
            "XR_CHEST": ["clinical_indication", "cardiomediastinal", "lungs_airspace", "pleura", "impression"],
            "CT_SPINE": ["clinical_indication", "alignment", "vertebrae", "impression"],
            "MR_HEAD": ["clinical_indication", "parenchyma_signal", "mass_enhancement", "impression"]
        }
        
        expected_fields = template_fields.get(self.template_type, [])
        if not expected_fields:
            return 0.0
        
        completed_fields = sum(1 for field in expected_fields if field in self.current_report_state and self.current_report_state[field].strip())
        return (completed_fields / len(expected_fields)) * 100

class SessionManager:
    def __init__(self):
        self.active_sessions: Dict[str, SessionContext] = {}

    def create_session(self, session_id: Optional[str] = None, 
                      patient_metadata: Optional[Dict[str, Any]] = None, 
                      dictation_mode: DictationMode = DictationMode.GENERATIVE,
                      template_type: Optional[str] = None) -> SessionContext:
        """Create new session"""
        if not session_id:
            session_id = str(uuid.uuid4())
        
        session = SessionContext(session_id, dictation_mode)
        
        # Set patient metadata first
        if patient_metadata:
            session.patient_metadata = patient_metadata
        
        # Set template type - EXPLICIT SELECTION ALWAYS TAKES PRIORITY
        if template_type:
            # User explicitly selected a template - use it regardless of patient metadata
            session.template_type = template_type
            logger.info(f"Using explicitly selected template: {template_type}")
        else:
            # For field-by-field mode, do NOT auto-detect from patient metadata
            # Only use templates defined in field_report_generator.py
            if dictation_mode == DictationMode.FIELD_BY_FIELD:
                # Default to DEFAULT_TEMPLATE if no explicit selection in field-by-field mode
                session.template_type = "DEFAULT_TEMPLATE"
                logger.info(f"Field-by-field mode: Using default DEFAULT_TEMPLATE")
            elif patient_metadata:
                # Auto-detect template from exam description only for generative mode
                exam_desc = patient_metadata.get("exam_description", "").lower()
                if "chest" in exam_desc and "xr" in exam_desc:
                    session.template_type = "XR_CHEST"
                elif "spine" in exam_desc and "ct" in exam_desc:
                    session.template_type = "CT_SPINE"
                elif "head" in exam_desc or "brain" in exam_desc:
                    session.template_type = "MR_HEAD"
                logger.info(f"Generative mode: Auto-detected template from patient metadata: {session.template_type}")
        
        self.active_sessions[session_id] = session
        logger.info(f"Created session {session_id} with mode {dictation_mode}")
        return session

    def get_session(self, session_id: str) -> Optional[SessionContext]:
        """Get session by ID"""
        return self.active_sessions.get(session_id)

    def update_session_mode(self, session_id: str, mode: DictationMode) -> bool:
        """Update session dictation mode"""
        session = self.get_session(session_id)
        if session:
            session.dictation_mode = mode
            session.last_activity = datetime.now()
            logger.info(f"Updated session {session_id} mode to {mode}")
            return True
        return False

    def reset_session(self, session_id: str) -> bool:
        """Reset session - clear all data and reinitialize"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        # Store original metadata
        patient_metadata = session.patient_metadata
        dictation_mode = session.dictation_mode
        template_type = session.template_type
        
        # Clear all session data
        session.transcript_history.clear()
        session.corrections.clear()
        session.current_report_state.clear()
        session.confidence_scores.clear()
        session.partial_transcripts.clear()
        session.field_transcripts.clear()
        session.field_completion_status.clear()
        
        # Reset state
        session.is_active = True
        session.is_paused = False
        session.pause_count = 0
        session.total_pause_duration = 0.0
        session.last_pause_time = None
        session.last_activity = datetime.now()
        
        # Reset field-by-field state
        if dictation_mode == DictationMode.FIELD_BY_FIELD and template_type:
            from src.core.realtime_processor import realtime_processor
            field_prompts = realtime_processor._get_field_prompts(template_type)
            if field_prompts:
                session.current_field = list(field_prompts.keys())[0]
        
        logger.info(f"Session {session_id} reset successfully")
        return True

    def cleanup_inactive_sessions(self, max_age_hours: int = 24):
        """Remove inactive sessions"""
        current_time = datetime.now()
        inactive_sessions = []
        
        for session_id, session in self.active_sessions.items():
            age_hours = (current_time - session.last_activity).total_seconds() / 3600
            if age_hours > max_age_hours:
                inactive_sessions.append(session_id)
        
        for session_id in inactive_sessions:
            del self.active_sessions[session_id]
            logger.info(f"Cleaned up inactive session {session_id}")

# Global session manager instance
session_manager = SessionManager()