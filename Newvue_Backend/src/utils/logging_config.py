import logging
import os

# Check if running in Lambda environment
is_lambda = bool(os.environ.get('AWS_LAMBDA_FUNCTION_NAME'))

if is_lambda:
    # Lambda environment - use only console logging (automatically goes to CloudWatch)
    handlers = [logging.StreamHandler()]
    # Set format optimized for CloudWatch
    log_format = "%(levelname)s - %(name)s - %(message)s"
else:
    # Local development - use file and console logging
    handlers = [logging.StreamHandler()]  # Always include console output
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    try:
        # Only create directories when NOT in Lambda
        LOGS_DIR = os.path.join(os.path.dirname(__file__), "../logs")
        os.makedirs(LOGS_DIR, exist_ok=True)
        LOG_FILE = os.path.join(LOGS_DIR, "backend.log")
        handlers.append(logging.FileHandler(LOG_FILE))
    except OSError as e:
        # If local logs directory creation fails, log warning but continue
        print(f"Warning: Could not create local log directory: {e}")
        print("Continuing with console logging only")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format=log_format,
    handlers=handlers,
    force=True  # Override any existing configuration
)

# Get a logger instance
logger = logging.getLogger("Radiology_Dictation_System")

# Log the environment for debugging
if is_lambda:
    logger.info("Running in AWS Lambda environment - using CloudWatch logging")
else:
    logger.info("Running in local environment - using file and console logging")
