from fastapi import FastAPI
from mangum import Mangum
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from src.api.medical_api import router as medical_router
from src.api.stt_api import router as stt_router
from src.api.session_api import router as session_router
from src.api.vocabulary_api import router as vocabulary_router
from src.config.settings import validate_medical_config
from src.utils.logging_config import logger
 
app = FastAPI(title="Radiologist Dictation to Report System")
lambda_handler = Mangum(app)
 
 
# Validate configuration on startup
try:
    validate_medical_config()
    logger.info("Speechmatics and medical configuration validated successfully")
except Exception as e:
    logger.error(f"Configuration validation failed: {e}")
    raise
 
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
 
app.include_router(medical_router, prefix="/api/v1", tags=["Radiology API"])
app.include_router(stt_router, prefix="/api/stt", tags=["Real-time STT"])
app.include_router(session_router, prefix="/api/v1", tags=["Session Management"])
app.include_router(vocabulary_router, prefix="/api/v1", tags=["Vocabulary Management"])
 
def run_server():
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        timeout_keep_alive=360,
        timeout_graceful_shutdown=360,
    )
   
if __name__ == "__main__":
    run_server()
