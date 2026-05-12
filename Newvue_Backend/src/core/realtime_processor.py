import asyncio
from typing import Dict, Optional, Any
from src.core.session_manager import SessionManager, SessionContext
from src.core.medical_service import MedicalService
from src.model.session_schemas import DictationMode
from src.utils.logging_config import logger

class RealtimeProcessor:
    def __init__(self):
        from src.core.session_manager import session_manager
        self.session_manager = session_manager
        self.medical_service = MedicalService()
        self.processing_tasks: Dict[str, asyncio.Task] = {}

    async def process_partial_transcript(self, session_id: str, partial_text: str) -> Optional[Dict[str, Any]]:
        """Process partial transcript and generate incremental report"""
        session = self.session_manager.get_session(session_id)
        if not session:
            return None

        # Add partial transcript
        session.add_transcript(partial_text, is_partial=True)

        # Only process if we have enough content (>50 characters)
        full_text = session.get_full_transcript() + " " + partial_text
        if len(full_text.strip()) < 50:
            return None

        try:
            # Generate partial report based on current content
            partial_report = await self._generate_partial_report(session, full_text)
            
            return {
                "type": "partial_report",
                "session_id": session_id,
                "report_fields": partial_report,
                "completion_percentage": session.get_completion_percentage(),
                "confidence_scores": session.confidence_scores,
                "template_type": session.template_type or "auto"
            }
        except Exception as e:
            logger.error(f"Error processing partial transcript: {e}")
            return None

    async def _generate_partial_report(self, session: SessionContext, text: str) -> Dict[str, str]:
        """Generate partial report fields"""
        try:
            # Use existing medical service but with partial processing
            if session.dictation_mode == DictationMode.FIELD_BY_FIELD:
                return await self._process_field_by_field(session, text)
            else:
                return await self._process_generative_mode(session, text)
        except Exception as e:
            logger.error(f"Error generating partial report: {e}")
            return {}

    async def _process_generative_mode(self, session: SessionContext, text: str) -> Dict[str, str]:
        """Process in generative mode"""
        # Extract key information for partial report
        partial_fields = {}
        
        # Simple keyword-based field extraction for real-time processing
        text_lower = text.lower()
        
        # Clinical indication detection
        if any(word in text_lower for word in ["history", "indication", "clinical"]):
            clinical_start = max(
                text_lower.find("history"),
                text_lower.find("indication"),
                text_lower.find("clinical")
            )
            if clinical_start != -1:
                clinical_text = text[clinical_start:clinical_start+100].strip()
                partial_fields["clinical_indication"] = clinical_text
                session.update_report_field("clinical_indication", clinical_text, 0.7)

        # Findings detection
        if any(word in text_lower for word in ["shows", "demonstrates", "reveals", "there is"]):
            findings_keywords = ["shows", "demonstrates", "reveals", "there is"]
            for keyword in findings_keywords:
                if keyword in text_lower:
                    start_idx = text_lower.find(keyword)
                    findings_text = text[start_idx:start_idx+150].strip()
                    partial_fields["findings"] = findings_text
                    session.update_report_field("findings", findings_text, 0.6)
                    break

        # Impression detection
        if "impression" in text_lower or "consistent with" in text_lower:
            impression_start = max(text_lower.find("impression"), text_lower.find("consistent with"))
            if impression_start != -1:
                impression_text = text[impression_start:].strip()
                partial_fields["impression"] = impression_text
                session.update_report_field("impression", impression_text, 0.8)

        return partial_fields

    async def _process_field_by_field(self, session: SessionContext, text: str) -> Dict[str, str]:
        """Process in field-by-field mode - NO REAL-TIME MAPPING"""
        # In field-by-field mode, we don't do real-time field extraction
        # The frontend manages which field is active and accumulates transcripts
        # We just return the current report state without any processing
        # This eliminates the delay caused by keyword matching and field extraction
        
        # Just return current state - no mapping, no extraction, no delays
        return session.current_report_state

    def _get_field_prompts(self, template_type: Optional[str]) -> Dict[str, str]:
        """Get field prompts for template"""
        # Import here to avoid circular imports
        from src.core.field_report_generator import get_template_fields
        return get_template_fields(template_type)

    # def _extract_field_value(self, text: str, field_name: str) -> Optional[str]:
    #     """Extract value for specific field from text"""
    #     # Simple extraction based on field type
    #     text_lower = text.lower()
        
    #     if "indication" in field_name:
    #         for keyword in ["history", "indication", "clinical"]:
    #             if keyword in text_lower:
    #                 start = text_lower.find(keyword)
    #                 return text[start:start+100].strip()
        
    #     elif "impression" in field_name:
    #         for keyword in ["impression", "consistent with", "findings suggest"]:
    #             if keyword in text_lower:
    #                 start = text_lower.find(keyword)
    #                 return text[start:].strip()
        
    #     # Default: return recent text
    #     return text[-100:].strip() if len(text) > 20 else None

    async def apply_correction(self, session_id: str, correction_text: str, 
                             target_field: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Apply real-time correction"""
        session = self.session_manager.get_session(session_id)
        if not session:
            return None

        try:
            # Add correction to session
            session.add_correction(correction_text, target_field)

            # If target field specified, update it directly
            if target_field and target_field in session.current_report_state:
                # Regenerate field with correction context
                corrected_value = await self._apply_field_correction(
                    session.current_report_state[target_field], 
                    correction_text
                )
                session.update_report_field(target_field, corrected_value, 0.9)
            else:
                # Apply general correction to recent content
                full_text = session.get_full_transcript() + " " + correction_text
                partial_report = await self._generate_partial_report(session, full_text)

            return {
                "type": "correction_applied",
                "session_id": session_id,
                "updated_fields": session.current_report_state,
                "correction_text": correction_text
            }

        except Exception as e:
            logger.error(f"Error applying correction: {e}")
            return None

    async def _apply_field_correction(self, original_text: str, correction: str) -> str:
        """Apply correction to field text"""
        # Simple correction application - in production, use LLM
        if "no" in correction.lower() or "not" in correction.lower():
            return f"No {original_text.lower()}"
        elif "change" in correction.lower():
            return f"{original_text} (corrected: {correction})"
        else:
            return f"{original_text} {correction}"

# Global realtime processor instance
realtime_processor = RealtimeProcessor()