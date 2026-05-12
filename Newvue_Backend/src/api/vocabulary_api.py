"""
Vocabulary Management API
Endpoints for managing custom medical vocabulary
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from src.utils.vocabulary_manager import vocabulary_manager
from src.utils.logging_config import logger

router = APIRouter()


class AddTermsRequest(BaseModel):
    """Request model for adding custom terms"""
    terms: List[str] = Field(..., description="List of terms to add")
    category: str = Field("medical", description="Category: medical, anatomical, filler, irrelevant")


class FilterRequest(BaseModel):
    """Request model for filtering transcript"""
    transcript: str = Field(..., description="Transcript text to filter")


class ValidationRequest(BaseModel):
    """Request model for validating medical content"""
    transcript: str = Field(..., description="Transcript text to validate")


class VocabularyStats(BaseModel):
    """Vocabulary statistics"""
    medical_terms_count: int
    anatomical_terms_count: int
    filler_words_count: int
    irrelevant_phrases_count: int
    total_terms: int


@router.get("/vocabulary/stats", response_model=VocabularyStats, tags=["Vocabulary"])
async def get_vocabulary_stats():
    """
    Get vocabulary statistics
    
    Returns counts of different vocabulary categories
    """
    try:
        stats = VocabularyStats(
            medical_terms_count=len(vocabulary_manager.medical_terms),
            anatomical_terms_count=len(vocabulary_manager.anatomical_terms),
            filler_words_count=len(vocabulary_manager.filler_words),
            irrelevant_phrases_count=len(vocabulary_manager.irrelevant_phrases),
            total_terms=(
                len(vocabulary_manager.medical_terms) + 
                len(vocabulary_manager.anatomical_terms)
            )
        )
        
        logger.info(f"Vocabulary stats requested: {stats.total_terms} total terms")
        return stats
        
    except Exception as e:
        logger.error(f"Error getting vocabulary stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vocabulary/terms/{category}", tags=["Vocabulary"])
async def get_vocabulary_terms(category: str):
    """
    Get vocabulary terms by category
    
    Args:
        category: medical, anatomical, filler, or irrelevant
    
    Returns:
        List of terms in the specified category
    """
    try:
        if category == "medical":
            terms = sorted(list(vocabulary_manager.medical_terms))
        elif category == "anatomical":
            terms = sorted(list(vocabulary_manager.anatomical_terms))
        elif category == "filler":
            terms = sorted(list(vocabulary_manager.filler_words))
        elif category == "irrelevant":
            terms = sorted(list(vocabulary_manager.irrelevant_phrases))
        else:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid category: {category}. Use: medical, anatomical, filler, or irrelevant"
            )
        
        logger.info(f"Retrieved {len(terms)} terms from category: {category}")
        return {
            "category": category,
            "count": len(terms),
            "terms": terms
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting vocabulary terms: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vocabulary/add", tags=["Vocabulary"])
async def add_vocabulary_terms(request: AddTermsRequest):
    """
    Add custom terms to vocabulary
    
    Args:
        request: AddTermsRequest with terms and category
    
    Returns:
        Success message with added terms count
    """
    try:
        if not request.terms:
            raise HTTPException(status_code=400, detail="No terms provided")
        
        # Validate category
        valid_categories = ["medical", "anatomical", "filler", "irrelevant"]
        if request.category not in valid_categories:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid category. Use: {', '.join(valid_categories)}"
            )
        
        # Add terms
        vocabulary_manager.add_custom_terms(request.terms, request.category)
        
        # Save to file
        vocabulary_manager.save_vocabulary()
        
        logger.info(f"Added {len(request.terms)} terms to {request.category} vocabulary")
        
        return {
            "status": "success",
            "message": f"Added {len(request.terms)} terms to {request.category} vocabulary",
            "terms_added": request.terms,
            "category": request.category
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding vocabulary terms: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vocabulary/filter", tags=["Vocabulary"])
async def filter_transcript(request: FilterRequest):
    """
    Filter transcript to remove filler words and irrelevant phrases
    
    Args:
        request: FilterRequest with transcript text
    
    Returns:
        Original and filtered transcript
    """
    try:
        if not request.transcript:
            raise HTTPException(status_code=400, detail="No transcript provided")
        
        filtered = vocabulary_manager.filter_transcript(request.transcript)
        
        logger.info(f"Filtered transcript: {len(request.transcript)} -> {len(filtered)} chars")
        
        return {
            "original": request.transcript,
            "filtered": filtered,
            "original_length": len(request.transcript),
            "filtered_length": len(filtered),
            "reduction_percentage": round(
                (1 - len(filtered) / len(request.transcript)) * 100, 2
            ) if len(request.transcript) > 0 else 0
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error filtering transcript: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vocabulary/validate", tags=["Vocabulary"])
async def validate_medical_content(request: ValidationRequest):
    """
    Validate if transcript contains medical content
    
    Args:
        request: ValidationRequest with transcript text
    
    Returns:
        Validation results with medical confidence and terms found
    """
    try:
        if not request.transcript:
            raise HTTPException(status_code=400, detail="No transcript provided")
        
        validation = vocabulary_manager.validate_medical_content(request.transcript)
        
        logger.info(
            f"Validated transcript: is_medical={validation['is_medical']}, "
            f"confidence={validation['confidence']:.2f}"
        )
        
        return {
            "transcript": request.transcript,
            "is_medical": validation["is_medical"],
            "confidence": validation["confidence"],
            "medical_terms_found": validation["medical_terms_found"],
            "anatomical_terms_found": validation["anatomical_terms_found"],
            "total_words": validation["total_words"],
            "medical_word_count": validation["medical_word_count"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating medical content: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vocabulary/reload", tags=["Vocabulary"])
async def reload_vocabulary():
    """
    Reload vocabulary from file
    
    Useful after manual edits to medical_vocabulary.json
    
    Returns:
        Success message with vocabulary stats
    """
    try:
        vocabulary_manager.load_vocabulary()
        
        stats = {
            "medical_terms": len(vocabulary_manager.medical_terms),
            "anatomical_terms": len(vocabulary_manager.anatomical_terms),
            "filler_words": len(vocabulary_manager.filler_words),
            "irrelevant_phrases": len(vocabulary_manager.irrelevant_phrases)
        }
        
        logger.info(f"Vocabulary reloaded: {stats}")
        
        return {
            "status": "success",
            "message": "Vocabulary reloaded successfully",
            "stats": stats
        }
        
    except Exception as e:
        logger.error(f"Error reloading vocabulary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vocabulary/export", tags=["Vocabulary"])
async def export_vocabulary():
    """
    Export current vocabulary as JSON
    
    Returns:
        Complete vocabulary data
    """
    try:
        vocabulary_data = {
            "medical_terms": sorted(list(vocabulary_manager.medical_terms)),
            "anatomical_terms": sorted(list(vocabulary_manager.anatomical_terms)),
            "filler_words": sorted(list(vocabulary_manager.filler_words)),
            "irrelevant_phrases": sorted(list(vocabulary_manager.irrelevant_phrases))
        }
        
        logger.info("Vocabulary exported")
        
        return vocabulary_data
        
    except Exception as e:
        logger.error(f"Error exporting vocabulary: {e}")
        raise HTTPException(status_code=500, detail=str(e))
