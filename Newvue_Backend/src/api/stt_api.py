from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from src.core.stt_service import STTService
from src.utils.logging_config import logger

router = APIRouter()
stt_service = STTService()

@router.websocket("/realtime")
async def websocket_endpoint(websocket: WebSocket, language_code: str):
    """WebSocket endpoint for real-time transcription"""
    try:
        await stt_service.start_transcription(websocket, language_code=language_code)
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
        try:
            if websocket.client_state.name == "CONNECTED":
                await websocket.close(code=1000)
        except Exception as e:
            logger.error(f"Error closing WebSocket: {e}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            if websocket.client_state.name == "CONNECTED":
                await websocket.send_json({"status": "error", "message": str(e)})
                await websocket.close(code=1011)
        except Exception:
            pass