class MedicalDictationException(Exception):
    """Base exception for medical dictation system"""
    pass

class TranscriptionError(MedicalDictationException):
    """Transcription processing failed"""
    pass

class ReportGenerationError(MedicalDictationException):
    """Report generation failed"""
    pass