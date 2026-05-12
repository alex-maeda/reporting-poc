import uuid
from datetime import datetime
from src.service.aws_services import bedrock_client, s3_client
from src.prompt.agent_prompt import generate_radiology_report_with_template
from src.utils.logging_config import logger
from src.utils.exceptions import TranscriptionError, ReportGenerationError

class MedicalService:
    """Core service for medical transcription and report generation"""
    
    def store_transcription(self, transcript_text: str) -> dict:
        """Store transcription in S3"""
        try:
            session_id = str(uuid.uuid4())
            timestamp = datetime.now()
            date_str = timestamp.strftime("%Y-%m-%d")
            time_str = timestamp.strftime("%H-%M-%S")
            
            key = f"transcription_input/{session_id}_{date_str}_{time_str}.txt"
            s3_client.put_object(key, transcript_text.encode("utf-8"))
            
            logger.info(f"Transcription stored: {session_id}")
            return {
                "session_id": session_id,
                "timestamp": timestamp.isoformat(),
                "key": key
            }
        except Exception as e:
            logger.error(f"Error storing transcription: {e}")
            raise TranscriptionError(f"Failed to store transcription: {e}")

    def get_transcription(self, session_id: str) -> dict:
        """Get transcription by session_id (returns most recent version)"""
        try:
            response = s3_client.list_objects(f"transcription_input/{session_id}")
            if "Contents" not in response or not response["Contents"]:
                return None
            
            # Get most recent transcription (sorted by LastModified)
            key = sorted(response["Contents"], key=lambda x: x["LastModified"])[-1]["Key"]
            obj = s3_client.get_object(key)
            text = obj["Body"].read().decode("utf-8")
            
            return {
                "session_id": session_id,
                "transcript_text": text,
                "timestamp": obj["LastModified"].isoformat(),
                "s3_key": key
            }
        except Exception as e:
            logger.error(f"Error getting transcription: {e}")
            raise TranscriptionError(f"Failed to get transcription: {e}")

    def generate_report(self, transcript_text: str, template_type: str = None, dictation_mode = None) -> str:
        """Generate report using AI with STRICT routing based on dictation_mode
        
        STRICT ROUTING:
        - generative: Uses agent_prompt.py (full dictation processing with <ai> and <user> tags)
        - field_by_field: Uses field_prompt.py (structured field-based processing with <g> tags)
        
        Args:
            transcript_text: The transcription text
            template_type: Template type (MR_HEAD, CT_SPINE, XR_CHEST)
            dictation_mode: DictationMode enum (generative or field_by_field)
        """
        try:
            # Import DictationMode here to avoid circular imports
            from src.model.session_schemas import DictationMode
            from src.prompt.field_prompt import generate_field_report_prompt
            
            # Check if transcript has sufficient content
            word_count = len(transcript_text.strip().split())
            if word_count < 10:
                logger.warning(f"Insufficient transcript content ({word_count} words), skipping report generation")
                return ""
            
            # STRICT ROUTING based on dictation_mode
            if dictation_mode == DictationMode.FIELD_BY_FIELD:
                # FIELD-BY-FIELD MODE: Use field_prompt.py with <g> tags
                logger.info(f"ROUTING: Using field_prompt.py for FIELD_BY_FIELD mode (template: {template_type})")
                
                # For field-by-field mode via /process endpoint, convert transcript to field data
                # Parse transcript into field data format
                field_data = self._parse_transcript_to_fields(transcript_text)
                prompt = generate_field_report_prompt(field_data, template_type)
            else:
                # GENERATIVE MODE (default): Use agent_prompt.py with <ai> and <user> tags
                logger.info(f"ROUTING: Using agent_prompt.py for GENERATIVE mode (template: {template_type})")
                prompt = generate_radiology_report_with_template(transcript_text, template_type)
            
            messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]
            
            report_text = bedrock_client.invoke_model(messages, max_tokens=4000, temperature=0.2)
            
            if isinstance(report_text, dict) and "output_text" in report_text:
                report_text = report_text["output_text"]
            
            # Filter out error/apology messages from LLM
            if report_text:
                report_lower = report_text.lower()
                error_phrases = [
                    "i'm unable to generate",
                    "i cannot generate",
                    "insufficient information",
                    "incomplete or truncated",
                    "i apologize",
                    "i'm sorry"
                ]
                
                if any(phrase in report_lower for phrase in error_phrases):
                    logger.warning("LLM returned error message, returning empty report")
                    return ""
                
            return report_text
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            raise ReportGenerationError(f"Failed to generate report: {e}")
    
    def _parse_transcript_to_fields(self, transcript_text: str) -> dict:
        """Parse transcript text into field data dictionary for field-by-field mode
        
        This is used when /process endpoint is called with field_by_field mode
        but the data comes as a single transcript string instead of structured fields.
        """
        field_data = {}
        
        # Try to parse if transcript has field: value format
        lines = transcript_text.strip().split('\n')
        for line in lines:
            if ':' in line:
                parts = line.split(':', 1)
                if len(parts) == 2:
                    field_name = parts[0].strip().lower().replace(' ', '_').replace('/', '_')
                    field_value = parts[1].strip()
                    if field_value:
                        field_data[field_name] = field_value
        
        # If no structured data found, treat entire transcript as clinical content
        if not field_data:
            field_data = {"clinical_content": transcript_text}
        
        return field_data

    def store_report(self, session_id: str, report_text: str) -> dict:
        """Store report in S3"""
        try:
            timestamp = datetime.now()
            date_str = timestamp.strftime("%Y-%m-%d")
            time_str = timestamp.strftime("%H-%M-%S")
            
            key = f"report_output/{session_id}_{date_str}_{time_str}.txt"
            s3_client.put_object(key, report_text.encode("utf-8"))
            
            logger.info(f"Report stored: {session_id}")
            return {
                "session_id": session_id,
                "report_text": report_text,
                "timestamp": timestamp.isoformat(),
                "key": key
            }
        except Exception as e:
            logger.error(f"Error storing report: {e}")
            raise ReportGenerationError(f"Failed to store report: {e}")

    def get_report(self, session_id: str) -> dict:
        """Get report by session_id"""
        try:
            response = s3_client.list_objects(f"report_output/{session_id}")
            if "Contents" not in response or not response["Contents"]:
                return None
                
            # Get most recent report
            key = sorted(response["Contents"], key=lambda x: x["LastModified"])[-1]["Key"]
            obj = s3_client.get_object(key)
            text = obj["Body"].read().decode("utf-8")
            
            return {
                "session_id": session_id,
                "report_text": text,
                "timestamp": obj["LastModified"].isoformat()
            }
        except Exception as e:
            logger.error(f"Error getting report: {e}")
            raise ReportGenerationError(f"Failed to get report: {e}")

    def update_transcription(self, session_id: str, transcript_text: str) -> dict:
        """Update transcription"""
        try:
            timestamp = datetime.now()
            date_str = timestamp.strftime("%Y-%m-%d")
            time_str = timestamp.strftime("%H-%M-%S")
            
            key = f"transcription_input/{session_id}_{date_str}_{time_str}_updated.txt"
            s3_client.put_object(key, transcript_text.encode("utf-8"))
            
            return {"timestamp": timestamp.isoformat()}
        except Exception as e:
            logger.error(f"Error updating transcription: {e}")
            raise TranscriptionError(f"Failed to update transcription: {e}")

    def update_report(self, session_id: str, report_text: str) -> dict:
        """Update report in S3"""
        try:
            timestamp = datetime.now()
            date_str = timestamp.strftime("%Y-%m-%d")
            time_str = timestamp.strftime("%H-%M-%S")
            
            key = f"report_output/{session_id}_{date_str}_{time_str}_updated.txt"
            s3_client.put_object(key, report_text.encode("utf-8"))
            
            logger.info(f"Report updated for session: {session_id}")
            return {"timestamp": timestamp.isoformat(), "key": key}
        except Exception as e:
            logger.error(f"Error updating report: {e}")
            raise ReportGenerationError(f"Failed to update report: {e}")

    def process_live_transcription(self, transcript_text: str, template_type: str = None, dictation_mode = None) -> dict:
        """Process transcription and generate report in one step
        
        Routes to appropriate prompt based on dictation_mode:
        - generative: Uses agent_prompt.py (full dictation processing)
        - field_by_field: Not typically used here (field_by_field uses process_field_by_field_report)
        
        Args:
            transcript_text: The transcription text to process
            template_type: Template type (REQUIRED: MR_HEAD, CT_SPINE, or XR_CHEST)
            dictation_mode: DictationMode enum (generative or field_by_field)
        """
        try:
            # Store transcription
            transcription_result = self.store_transcription(transcript_text)
            session_id = transcription_result["session_id"]
            
            # Generate report with template and mode
            report_text = self.generate_report(transcript_text, template_type, dictation_mode)
            
            # Only store report if we have content
            if report_text and report_text.strip():
                report_result = self.store_report(session_id, report_text)
            else:
                # Return empty report result without storing
                report_result = {
                    "session_id": session_id,
                    "report_text": "",
                    "timestamp": datetime.now().isoformat(),
                    "key": None
                }
            
            return {
                "session_id": session_id,
                "transcription": transcription_result,
                "report": report_result
            }
        except Exception as e:
            logger.error(f"Error processing live transcription: {e}")
            raise

    def process_field_by_field_report(self, session_id: str, field_data: dict, template_type: str) -> dict:
        """Process field-by-field data: store transcription and generate/store report"""
        try:
            from src.core.field_report_generator import generate_field_report
            
            # Convert field data to transcript text for storage
            transcript_lines = []
            for field_name, field_value in field_data.items():
                if field_value and field_value.strip():
                    transcript_lines.append(f"{field_name}: {field_value}")
            transcript_text = "\n".join(transcript_lines)
            
            # Store field transcription to S3
            timestamp = datetime.now()
            date_str = timestamp.strftime("%Y-%m-%d")
            time_str = timestamp.strftime("%H-%M-%S")
            
            transcription_key = f"transcription_input/{session_id}_{date_str}_{time_str}_field_by_field.txt"
            s3_client.put_object(transcription_key, transcript_text.encode("utf-8"))
            
            logger.info(f"Field-by-field transcription stored: {session_id}")
            
            transcription_result = {
                "session_id": session_id,
                "timestamp": timestamp.isoformat(),
                "key": transcription_key
            }
            
            # Generate report using 3-tier approach
            result = generate_field_report(field_data, template_type)
            report_text = result["report_text"]
            
            # Store report to S3
            report_result = self.store_report(session_id, report_text)
            
            return {
                "session_id": session_id,
                "transcription": transcription_result,
                "report": report_result,
                "method_used": result["method_used"],
                "template_type": template_type,
                "fields_used": list(field_data.keys())
            }
        except Exception as e:
            logger.error(f"Error processing field-by-field report: {e}")
            raise ReportGenerationError(f"Failed to process field-by-field report: {e}")

# Singleton instance for use across the application
medical_service = MedicalService()
