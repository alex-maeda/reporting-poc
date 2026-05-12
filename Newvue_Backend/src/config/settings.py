import os
from dotenv import load_dotenv

load_dotenv()

# AWS Configuration (for Bedrock and S3 only)
AWS_REGION = os.getenv("AWS_REGION")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID")

# Speechmatics Configuration
SPEECHMATICS_API_KEY = os.getenv("SPEECHMATICS_API_KEY")
SPEECHMATICS_RT_URL = os.getenv("SPEECHMATICS_RT_URL", "wss://eu2.rt.speechmatics.com/v2")
SPEECHMATICS_LANGUAGE = os.getenv("SPEECHMATICS_LANGUAGE", "en")
SPEECHMATICS_OPERATING_POINT = os.getenv("SPEECHMATICS_OPERATING_POINT", "enhanced")
SPEECHMATICS_MAX_DELAY = float(os.getenv("SPEECHMATICS_MAX_DELAY", "1.5"))
SPEECHMATICS_ENABLE_PARTIALS = os.getenv("SPEECHMATICS_ENABLE_PARTIALS", "true").lower() == "true"

# Medical specialty context (for report generation)
MEDICAL_SPECIALTY = "RADIOLOGY"

def validate_medical_config():
    """Validate configuration for medical transcription and report generation"""
    required_vars = [AWS_REGION, S3_BUCKET_NAME, BEDROCK_MODEL_ID, SPEECHMATICS_API_KEY]
    if not all(required_vars):
        missing = [name for name, val in [
            ("AWS_REGION", AWS_REGION),
            ("S3_BUCKET_NAME", S3_BUCKET_NAME), 
            ("BEDROCK_MODEL_ID", BEDROCK_MODEL_ID),
            ("SPEECHMATICS_API_KEY", SPEECHMATICS_API_KEY)
        ] if not val]
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")
    return True