import asyncio
import json
import uuid
from fastapi import WebSocket, WebSocketDisconnect
from src.model.schemas import STTMetadata
from src.core.medical_service import MedicalService
from src.core.realtime_processor import realtime_processor
from src.config.settings import MEDICAL_SPECIALTY
from src.utils.logging_config import logger
from src.service.speechmatics_service import (
    speechmatics_service, start_medical_session, 
    stop_medical_session, get_final_transcripts
)

class STTService:
    def __init__(self):
        self.medical_service = MedicalService()
        self.active_sessions = {}

    async def start_transcription(self, websocket: WebSocket, language_code: str):
        session_id = None
        medical_audio_queue = None
        
        try:
            # Accept connection and get metadata
            await websocket.accept()
            logger.info("WebSocket connection accepted")
            
            # Receive metadata
            metadata_msg = await websocket.receive_text()
            metadata_obj = STTMetadata.parse_raw(metadata_msg)
            
            if metadata_obj.type != "metadata":
                await websocket.close(code=1008, reason="First message must be metadata")
                return
                
            session_id = metadata_obj.session_id or str(uuid.uuid4())
            
            # Initialize session in realtime processor with metadata
            patient_metadata = getattr(metadata_obj, 'patient_metadata', None)
            dictation_mode_str = getattr(metadata_obj, 'dictation_mode', 'generative')
            template_type = getattr(metadata_obj, 'template_type', None)
            
            # Convert string to enum
            from src.model.session_schemas import DictationMode
            dictation_mode = DictationMode.GENERATIVE
            if dictation_mode_str == "field_by_field":
                dictation_mode = DictationMode.FIELD_BY_FIELD
            
            session = realtime_processor.session_manager.create_session(
                session_id=metadata_obj.session_id,
                patient_metadata=patient_metadata,
                dictation_mode=dictation_mode,
                template_type=template_type
            )
            session_id = session.session_id
            
            # Send session confirmation with mode info
            session_info = {
                "session_id": session_id,
                "type": "session_info",
                "dictation_mode": session.dictation_mode.value,
                "template_type": session.template_type
            }
            await websocket.send_text(json.dumps(session_info))
            logger.info(f"Session started: {session_id} with mode {session.dictation_mode}")
            
            # Setup medical transcription
            medical_audio_queue = await self._setup_medical_transcription(websocket, session_id)
            if not medical_audio_queue:
                await websocket.send_json({"status": "error", "message": "Failed to setup medical transcription"})
                return
            
            # Store session info
            self.active_sessions[session_id] = {
                'websocket': websocket,
                'audio_queue': medical_audio_queue,
                'active': True
            }
            
            # Process audio stream
            await self._process_audio_stream(websocket, session_id, medical_audio_queue)
            
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected for session: {session_id}")
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
            try:
                if websocket.client_state.name == "CONNECTED":
                    await websocket.send_json({"status": "error", "message": str(e)})
            except:
                pass
        finally:
            # Cleanup session
            await self._cleanup_session(session_id, medical_audio_queue)

    async def _process_audio_stream(self, websocket: WebSocket, session_id: str, medical_audio_queue: asyncio.Queue):
        """Process incoming audio stream"""
        try:
            while session_id in self.active_sessions and self.active_sessions[session_id]['active']:
                try:
                    # Always receive audio data to keep WebSocket alive
                    data = await asyncio.wait_for(websocket.receive_bytes(), timeout=30.0)
                    
                    # Check if session is paused - if so, discard the audio
                    session = realtime_processor.session_manager.get_session(session_id)
                    if session and session.is_paused:
                        # Discard audio data while paused - don't queue it
                        logger.debug(f"Discarding audio data while session {session_id} is paused")
                        continue
                    
                    if data and len(data) > 0 and medical_audio_queue:
                        # Add to queue with overflow protection only when not paused
                        try:
                            medical_audio_queue.put_nowait(data)
                        except asyncio.QueueFull:
                            # Remove old data and add new (keep queue flowing)
                            try:
                                for _ in range(3):  # Remove fewer items to maintain continuity
                                    medical_audio_queue.get_nowait()
                                medical_audio_queue.put_nowait(data)
                            except asyncio.QueueEmpty:
                                medical_audio_queue.put_nowait(data)
                            
                except asyncio.TimeoutError:
                    logger.debug(f"Audio timeout for session: {session_id}")
                    break
                except WebSocketDisconnect:
                    logger.info(f"Client disconnected: {session_id}")
                    break
                except Exception as e:
                    logger.error(f"Error receiving audio: {e}")
                    break
                    
        except Exception as e:
            logger.error(f"Audio stream processing error: {e}")

    async def _setup_medical_transcription(self, websocket: WebSocket, session_id: str):
        """Setup Speechmatics medical transcription with proper error handling"""
        try:
            # Create audio queue with optimal size for real-time processing
            audio_queue = asyncio.Queue(maxsize=100)  # Reduced to prevent audio lag
            
            # Start Speechmatics transcription session
            success = await start_medical_session(session_id, websocket, audio_queue)
            
            if success:
                logger.info(f"Speechmatics transcription setup complete for session: {session_id}")
                return audio_queue
            else:
                logger.error(f"Failed to start Speechmatics session: {session_id}")
                return None
            
        except Exception as e:
            logger.error(f"Failed to setup Speechmatics transcription: {e}")
            return None

    def pause_session_audio(self, session_id: str) -> bool:
        """Pause audio processing for a session"""
        try:
            if session_id in self.active_sessions:
                # Clear any pending audio in the queue to prevent processing accumulated audio
                session_info = self.active_sessions[session_id]
                audio_queue = session_info.get('audio_queue')
                if audio_queue:
                    # Drain the queue
                    drained_count = 0
                    try:
                        while not audio_queue.empty():
                            audio_queue.get_nowait()
                            drained_count += 1
                    except:
                        pass
                    if drained_count > 0:
                        logger.info(f"Cleared {drained_count} pending audio chunks for paused session: {session_id}")
                
                logger.info(f"Audio processing paused for session: {session_id}")
                return True
        except Exception as e:
            logger.error(f"Error pausing audio for session {session_id}: {e}")
        return False
    
    def resume_session_audio(self, session_id: str) -> bool:
        """Resume audio processing for a session"""
        try:
            if session_id in self.active_sessions:
                # Just mark as resumed - the audio stream will handle the rest
                logger.info(f"Audio processing resumed for session: {session_id}")
                return True
        except Exception as e:
            logger.error(f"Error resuming audio for session {session_id}: {e}")
        return False

    async def _cleanup_session(self, session_id: str, medical_audio_queue: asyncio.Queue):
        """Clean up session resources"""
        try:
            if session_id and session_id in self.active_sessions:
                self.active_sessions[session_id]['active'] = False
                del self.active_sessions[session_id]
            
            # Signal end to Speechmatics transcription
            if medical_audio_queue:
                try:
                    medical_audio_queue.put_nowait(None)  # End signal
                except:
                    pass
            
            # Stop Speechmatics transcription session
            if session_id:
                stop_medical_session(session_id)
                
                # Process final transcripts
                final_transcripts = get_final_transcripts(session_id)
                if final_transcripts:
                    raw_text = " ".join([t["transcript"] for t in final_transcripts])
                    try:
                        await asyncio.to_thread(self.medical_service.process_live_transcription, raw_text)
                        logger.info(f"Processed final transcript for session: {session_id}")
                    except Exception as e:
                        logger.error(f"Failed to process final transcript: {e}")
                        
            logger.info(f"Session cleanup complete: {session_id}")
            
        except Exception as e:
            logger.error(f"Error during session cleanup: {e}")

# Global STT service instance
stt_service = STTService()