"""
Speechmatics Real-time Transcription Service
Enhanced medical transcription with Speechmatics RT API
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, Callable
from speechmatics.rt import (
    AsyncClient, StaticKeyAuth, TranscriptionConfig, 
    AudioFormat, AudioEncoding, OperatingPoint,
    ServerMessageType, ClientMessageType
)
from src.config.settings import (
    SPEECHMATICS_API_KEY, SPEECHMATICS_RT_URL, SPEECHMATICS_LANGUAGE,
    SPEECHMATICS_OPERATING_POINT, SPEECHMATICS_MAX_DELAY, SPEECHMATICS_ENABLE_PARTIALS,
    MEDICAL_SPECIALTY
)
from src.utils.logging_config import logger
from src.utils.vocabulary_manager import vocabulary_manager


class SpeechmaticsTranscriptionService:
    """Speechmatics real-time transcription service optimized for medical use"""
    
    def __init__(self):
        self.active_sessions = {}
        self.final_transcripts = {}
        
        # Authentication
        self.auth = StaticKeyAuth(SPEECHMATICS_API_KEY)
        
        # Audio format optimized for medical transcription
        self.audio_format = AudioFormat(
            encoding=AudioEncoding.PCM_S16LE,  # 16-bit PCM, little-endian
            sample_rate=16000                  # Optimal for speech recognition
        )
        
        # Transcription config optimized for medical use
        operating_point = OperatingPoint.ENHANCED if SPEECHMATICS_OPERATING_POINT == "enhanced" else OperatingPoint.STANDARD
        
        # Get custom medical vocabulary
        custom_vocabulary = vocabulary_manager.get_custom_vocabulary_list()
        
        self.transcription_config = TranscriptionConfig(
            language=SPEECHMATICS_LANGUAGE,
            operating_point=operating_point,               # Enhanced for medical terminology
            max_delay=SPEECHMATICS_MAX_DELAY,              # Balance accuracy and latency
            max_delay_mode="flexible",                     # Allow smart formatting
            enable_partials=SPEECHMATICS_ENABLE_PARTIALS,  # Real-time UI updates
            enable_entities=True,                          # Better medical entity recognition
            additional_vocab=custom_vocabulary,            # Custom medical vocabulary
            punctuation_overrides={
                "permitted_marks": [".", ",", "?", "!"]    # Medical report appropriate
            }
        )
        
        logger.info(f"Initialized Speechmatics with {len(custom_vocabulary)} custom medical terms")
    
    async def start_transcription_session(
        self, 
        session_id: str, 
        websocket, 
        audio_queue: asyncio.Queue
    ) -> bool:
        """Start a new Speechmatics transcription session"""
        try:
            logger.info(f"Starting Speechmatics transcription for session: {session_id}")
            
            # Create async client
            client = AsyncClient(auth=self.auth)
            
            # Set up event handlers
            self._setup_event_handlers(client, session_id, websocket)
            
            # Store current session ID for error handling
            self._current_session_id = session_id
            
            # Start transcription task
            task = asyncio.create_task(
                self._run_transcription_session(client, session_id, audio_queue)
            )
            
            self.active_sessions[session_id] = {
                'task': task,
                'client': client,
                'active': True
            }
            
            logger.info(f"Speechmatics transcription started for session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start Speechmatics transcription: {e}")
            return False
    
    def _setup_event_handlers(self, client, session_id: str, websocket):
        """Set up event handlers for Speechmatics async client"""
        
        # Partial transcript handler
        def handle_partial_transcript(message):
            try:
                transcript_text = message.get('metadata', {}).get('transcript', '').strip()
                if transcript_text:
                    # Get session to determine study type for normalization
                    from src.core.realtime_processor import realtime_processor
                    session = realtime_processor.session_manager.get_session(session_id)
                    study_type = session.template_type if session else None
                    
                    # Filter out irrelevant words and filler phrases, then normalize
                    filtered_text = vocabulary_manager.filter_transcript(transcript_text, study_type)
                    
                    # Validate medical content
                    validation = vocabulary_manager.validate_medical_content(filtered_text)
                    
                    # Send enhanced format with report update
                    asyncio.create_task(self._send_enhanced_transcript_update(
                        websocket, session_id, filtered_text, True, None, transcript_text
                    ))
                    
            except Exception as e:
                logger.error(f"Error handling partial transcript: {e}")
        
        # Final transcript handler
        def handle_final_transcript(message):
            try:
                metadata = message.get('metadata', {})
                transcript_text = metadata.get('transcript', '').strip()
                
                if transcript_text:
                    # Calculate average confidence from results
                    results = message.get('results', [])
                    confidence = self._calculate_confidence(results)
                    
                    # Get session to determine study type for normalization
                    from src.core.realtime_processor import realtime_processor
                    session = realtime_processor.session_manager.get_session(session_id)
                    study_type = session.template_type if session else None
                    
                    # Filter out irrelevant words and filler phrases, then normalize
                    filtered_text = vocabulary_manager.filter_transcript(transcript_text, study_type)
                    
                    # Store final transcript for processing (backward compatibility)
                    if session_id not in self.final_transcripts:
                        self.final_transcripts[session_id] = []
                    
                    transcript_obj = {
                        "transcript": filtered_text,
                        "original_transcript": transcript_text,
                        "is_partial": False,
                        "confidence": confidence,
                        "session_id": session_id,
                        "start_time": metadata.get('start_time'),
                        "end_time": metadata.get('end_time')
                    }
                    self.final_transcripts[session_id].append(transcript_obj)
                    
                    # Send enhanced format with report update
                    asyncio.create_task(self._send_enhanced_transcript_update(
                        websocket, session_id, filtered_text, False, confidence, transcript_text
                    ))
                    
            except Exception as e:
                logger.error(f"Error handling final transcript: {e}")
        
        # Error handler
        def handle_error(message):
            logger.error(f"Speechmatics error for session {session_id}: {message}")
            asyncio.create_task(self._send_error_to_client(websocket, message))
        
        # Warning handler
        def handle_warning(message):
            logger.warning(f"Speechmatics warning for session {session_id}: {message}")
        
        # Register event handlers
        client.on(ServerMessageType.ADD_PARTIAL_TRANSCRIPT, handle_partial_transcript)
        client.on(ServerMessageType.ADD_TRANSCRIPT, handle_final_transcript)
        client.on(ServerMessageType.ERROR, handle_error)
        client.on(ServerMessageType.WARNING, handle_warning)
    
    async def _run_transcription_session(
        self, 
        client, 
        session_id: str, 
        audio_queue: asyncio.Queue
    ):
        """Run the transcription session with audio from queue"""
        try:
            logger.info(f"Starting Speechmatics async connection for session: {session_id}")
            
            # Start the session with configuration
            await client.start_session(
                transcription_config=self.transcription_config,
                audio_format=self.audio_format
            )
            
            try:
                # Process audio from queue
                while (session_id in self.active_sessions and 
                       self.active_sessions[session_id]['active']):
                    try:
                        # Get audio from queue with timeout
                        audio_chunk = await asyncio.wait_for(
                            audio_queue.get(), timeout=2.0
                        )
                        
                        if audio_chunk is None:  # End signal
                            logger.info(f"End signal received for session: {session_id}")
                            break
                            
                        if len(audio_chunk) > 0:
                            # Send audio to Speechmatics
                            await client.send_audio(audio_chunk)
                            
                    except asyncio.TimeoutError:
                        continue
                    except asyncio.CancelledError:
                        break
                    except Exception as e:
                        logger.error(f"Error processing audio: {e}")
                        break
                
                # Wait for final transcripts
                await asyncio.sleep(1.0)
                
            finally:
                # Close the client
                await client.close()
            
            logger.info(f"Speechmatics transcription completed for session: {session_id}")
            
        except Exception as e:
            logger.error(f"Speechmatics transcription error for session {session_id}: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
        finally:
            # Cleanup session
            if session_id in self.active_sessions:
                self.active_sessions[session_id]['active'] = False
    
    def _calculate_confidence(self, results: list) -> Optional[float]:
        """Calculate average confidence from Speechmatics results"""
        try:
            if not results:
                return None
                
            total_confidence = 0
            word_count = 0
            
            for result in results:
                if result.get('type') == 'word':
                    alternatives = result.get('alternatives', [])
                    if alternatives:
                        confidence = alternatives[0].get('confidence')
                        if confidence is not None:
                            total_confidence += confidence
                            word_count += 1
            
            return total_confidence / word_count if word_count > 0 else None
            
        except Exception as e:
            logger.error(f"Error calculating confidence: {e}")
            return None
    
    async def _send_to_client(self, websocket, transcript_obj: dict):
        """Safely send transcript to WebSocket client"""
        try:
            if websocket.client_state.name == "CONNECTED":
                await websocket.send_text(json.dumps(transcript_obj))
        except Exception as e:
            logger.error(f"Error sending transcript to client: {e}")

    async def _send_enhanced_transcript_update(self, websocket, session_id: str, filtered_text: str, 
                                             is_partial: bool, confidence: Optional[float], 
                                             original_text: str):
        """Send enhanced WebSocket message format with transcript and report update"""
        try:
            from src.core.realtime_processor import realtime_processor
            
            # Get session and generate commit ID
            session = realtime_processor.session_manager.get_session(session_id)
            if not session:
                logger.error(f"Session not found for enhanced message: {session_id}")
                return
            
            # Add transcript with commit ID
            commit_id = session.add_transcript_commit(filtered_text, is_partial, confidence)
            
            # Get current report state (process transcript for report update)
            report_update = None
            if filtered_text.strip():
                try:
                    # Process transcript for report generation
                    result = await realtime_processor.process_partial_transcript(session_id, filtered_text)
                    if result:
                        report_update = {
                            "fields": result.get("report_fields", {}),
                            "completion_percentage": result.get("completion_percentage", 0.0),
                            "confidence_scores": result.get("confidence_scores", {}),
                            "template_type": result.get("template_type", "auto")
                        }
                except Exception as e:
                    logger.error(f"Error processing transcript for report update: {e}")
                    # Fallback to current session state
                    report_update = {
                        "fields": session.current_report_state,
                        "completion_percentage": session.get_completion_percentage(),
                        "confidence_scores": session.confidence_scores,
                        "template_type": session.template_type or "auto"
                    }
            
            # Create enhanced message format
            enhanced_message = {
                "type": "transcript_update",
                "session_id": session_id,
                "transcript": {
                    "text": filtered_text,
                    "is_partial": is_partial,
                    "confidence": confidence,
                    "commit_id": commit_id,
                    "original_text": original_text  # Keep for debugging/reference
                }
            }
            
            # Add report update if available
            if report_update:
                enhanced_message["report_update"] = report_update
            
            # Send enhanced message
            if websocket.client_state.name == "CONNECTED":
                await websocket.send_text(json.dumps(enhanced_message))
                logger.debug(f"Sent enhanced transcript update: {commit_id} - {filtered_text[:50]}...")
                
        except Exception as e:
            logger.error(f"Error sending enhanced transcript update: {e}")
            # Fallback to original format
            try:
                fallback_obj = {
                    "transcript": filtered_text,
                    "is_partial": is_partial,
                    "confidence": confidence,
                    "session_id": session_id
                }
                await self._send_to_client(websocket, fallback_obj)
            except Exception as fallback_error:
                logger.error(f"Fallback message also failed: {fallback_error}")
    
    async def _send_error_to_client(self, websocket, error_message: dict):
        """Safely send error to WebSocket client using enhanced format"""
        try:
            if websocket.client_state.name == "CONNECTED":
                # Enhanced error format
                error_obj = {
                    "type": "error",
                    "session_id": getattr(self, '_current_session_id', 'unknown'),
                    "error": {
                        "message": error_message.get('reason', 'Unknown error'),
                        "code": error_message.get('code'),
                        "timestamp": datetime.now().isoformat()
                    }
                }
                await websocket.send_text(json.dumps(error_obj))
        except Exception as e:
            logger.error(f"Error sending error to client: {e}")

    async def _process_partial_for_report(self, session_id: str, transcript_text: str, websocket):
        """Process partial transcript for real-time report generation (legacy method)"""
        # This method is now handled within _send_enhanced_transcript_update
        # Keeping for backward compatibility if needed
        pass

    async def _process_final_for_report(self, session_id: str, transcript_text: str, websocket):
        """Process final transcript for report generation (legacy method)"""
        # This method is now handled within _send_enhanced_transcript_update
        # Keeping for backward compatibility if needed
        pass
    


    def stop_session(self, session_id: str):
        """Stop transcription session"""
        try:
            if session_id in self.active_sessions:
                session_info = self.active_sessions[session_id]
                session_info['active'] = False
                
                # Cancel the task
                if 'task' in session_info and not session_info['task'].done():
                    session_info['task'].cancel()
                
                del self.active_sessions[session_id]
                logger.info(f"Stopped Speechmatics session: {session_id}")
                
        except Exception as e:
            logger.error(f"Error stopping session {session_id}: {e}")
    
    def get_final_transcripts(self, session_id: str) -> list:
        """Get final transcripts for a session"""
        try:
            if session_id in self.final_transcripts:
                transcripts = self.final_transcripts[session_id]
                del self.final_transcripts[session_id]  # Clean up
                return transcripts
            return []
        except Exception as e:
            logger.error(f"Error getting final transcripts for session {session_id}: {e}")
            return []
    
    def get_session_status(self, session_id: str) -> dict:
        """Get status of a transcription session"""
        if session_id in self.active_sessions:
            session_info = self.active_sessions[session_id]
            return {
                "session_id": session_id,
                "active": session_info['active'],
                "task_done": session_info['task'].done() if 'task' in session_info else True
            }
        return {"session_id": session_id, "active": False, "task_done": True}


# Global service instance
speechmatics_service = SpeechmaticsTranscriptionService()


# Integration functions for backward compatibility
async def start_medical_session(session_id: str, websocket, audio_queue: asyncio.Queue) -> bool:
    """Start medical transcription session using Speechmatics"""
    return await speechmatics_service.start_transcription_session(session_id, websocket, audio_queue)


def stop_medical_session(session_id: str):
    """Stop medical transcription session"""
    speechmatics_service.stop_session(session_id)


def get_final_transcripts(session_id: str) -> list:
    """Get final transcripts for session"""
    return speechmatics_service.get_final_transcripts(session_id)
