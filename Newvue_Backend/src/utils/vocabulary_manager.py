"""
Medical Vocabulary Manager
Handles custom vocabulary loading and transcript filtering
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Set
from src.utils.logging_config import logger


class VocabularyManager:
    """Manages medical vocabulary and filters irrelevant words"""
    
    def __init__(self, vocabulary_file: str = "medical_vocabulary.json"):
        self.vocabulary_file = vocabulary_file
        self.medical_terms: Set[str] = set()
        self.anatomical_terms: Set[str] = set()
        
        # Default filler words to filter
        self.filler_words: Set[str] = {
            "um", "uh", "like", "you know", "basically", "actually", 
            "literally", "sort of", "kind of", "i mean", "well", 
            "so", "la", "okay", "hmm", "err"
        }
        
        # Default irrelevant phrases to filter
        self.irrelevant_phrases: Set[str] = {
            "let me see", "hold on", "wait a minute", "give me a second",
            "one moment", "just a sec", "just a second"
        }
        
        # Initialize stabilizer normalize maps
        self._init_stabilizer_maps()
        
        self.load_vocabulary()
    
    def load_vocabulary(self):
        """Load vocabulary from JSON file (supports both formats)"""
        try:
            vocab_path = Path(self.vocabulary_file)
            if not vocab_path.exists():
                logger.warning(f"Vocabulary file not found: {self.vocabulary_file}")
                return
            
            with open(vocab_path, 'r', encoding='utf-8') as f:
                vocab_data = json.load(f)
            
            # Check if it's the new Speechmatics format (array of objects with Phrase)
            if isinstance(vocab_data, list) and len(vocab_data) > 0 and 'Phrase' in vocab_data[0]:
                # New format: array of {Phrase, SoundsLike, IPA, DisplayAs}
                for item in vocab_data:
                    phrase = item.get('Phrase', '').lower().replace('-', ' ')
                    if phrase:
                        # All phrases are medical terms by default
                        self.medical_terms.add(phrase)
                
                logger.info(f"Loaded Speechmatics vocabulary format: {len(self.medical_terms)} medical terms")
                
            else:
                # Old format: dictionary with categories
                self.medical_terms = set(term.lower() for term in vocab_data.get('medical_terms', []))
                self.anatomical_terms = set(term.lower() for term in vocab_data.get('anatomical_terms', []))
                self.filler_words = set(word.lower() for word in vocab_data.get('filler_words', []))
                self.irrelevant_phrases = set(phrase.lower() for phrase in vocab_data.get('irrelevant_phrases', []))
                
                logger.info(f"Loaded vocabulary: {len(self.medical_terms)} medical terms, "
                           f"{len(self.anatomical_terms)} anatomical terms, "
                           f"{len(self.filler_words)} filler words, "
                           f"{len(self.irrelevant_phrases)} irrelevant phrases")
            
        except Exception as e:
            logger.error(f"Error loading vocabulary: {e}")
    
    def get_custom_vocabulary_list(self) -> List[Dict[str, any]]:
        """
        Get custom vocabulary in Speechmatics format
        Returns list of vocabulary items with content and optional sounds_like
        """
        vocabulary_list = []
        
        # Try to load original format from file if it exists
        try:
            vocab_path = Path(self.vocabulary_file)
            if vocab_path.exists():
                with open(vocab_path, 'r', encoding='utf-8') as f:
                    vocab_data = json.load(f)
                
                # If it's already in Speechmatics format, return it directly
                if isinstance(vocab_data, list) and len(vocab_data) > 0 and 'Phrase' in vocab_data[0]:
                    # Convert to Speechmatics API format
                    for item in vocab_data:
                        phrase = item.get('Phrase', '').replace('-', ' ')
                        if phrase:
                            vocab_item = {"content": phrase}
                            
                            # Add sounds_like ONLY if provided and not null/empty
                            sounds_like = item.get('SoundsLike')
                            if sounds_like:
                                if isinstance(sounds_like, str):
                                    vocab_item["sounds_like"] = [sounds_like]
                                elif isinstance(sounds_like, list) and len(sounds_like) > 0:
                                    vocab_item["sounds_like"] = sounds_like
                            # Don't include sounds_like if it's null or empty
                            
                            vocabulary_list.append(vocab_item)
                    
                    logger.info(f"Generated custom vocabulary list with {len(vocabulary_list)} terms from Speechmatics format")
                    return vocabulary_list
        except Exception as e:
            logger.warning(f"Could not load original format, using in-memory terms: {e}")
        
        # Fallback: Use in-memory terms
        # Add medical terms (without sounds_like to avoid empty array error)
        for term in self.medical_terms:
            vocabulary_list.append({
                "content": term
            })
        
        # Add anatomical terms
        for term in self.anatomical_terms:
            vocabulary_list.append({
                "content": term
            })
        
        logger.info(f"Generated custom vocabulary list with {len(vocabulary_list)} terms")
        return vocabulary_list
    
    def filter_transcript(self, transcript: str, study_type: str = None) -> str:
        """
        Filter transcript to remove filler words and irrelevant phrases, then normalize
        
        Args:
            transcript: Raw transcript text
            study_type: Study type for specific normalization (MR_HEAD, CT_SPINE, XR_CHEST)
            
        Returns:
            Cleaned and normalized transcript text
        """
        if not transcript:
            return transcript
        
        # Step 1: Remove filler words and irrelevant phrases
        # cleaned = transcript.lower()
        cleaned = transcript
        
        # Remove irrelevant phrases first (longer patterns)
        for phrase in self.irrelevant_phrases:
            # Use word boundaries to avoid partial matches
            pattern = r'\b' + re.escape(phrase) + r'\b'
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        
        # Remove filler words
        words = cleaned.split()
        filtered_words = []
        
        for word in words:
            # Remove punctuation for comparison
            #clean_word = re.sub(r'[^\w\s]', '', word).lower()
            clean_word = re.sub(r'[^\w\s]', '', word)
            
            # Keep word if it's not a filler word
            if clean_word and clean_word not in self.filler_words:
                filtered_words.append(word)
        
        # Reconstruct sentence
        result = ' '.join(filtered_words)
        
        # Clean up extra spaces
        result = re.sub(r'\s+', ' ', result).strip()
        
        # Step 2: Apply normalization using stabilizer maps
        result = self.normalize_transcript(result, study_type)
        
        # Step 3: Restore proper capitalization for first letter (after normalization)
        # if result:
        #     result = result[0].upper() + result[1:]
        
        if result != transcript:
            logger.debug(f"Filtered and normalized transcript: '{transcript}' -> '{result}'")
        
        return result
    
    def validate_medical_content(self, transcript: str) -> Dict[str, any]:
        """
        Validate if transcript contains medical content
        
        Args:
            transcript: Transcript text to validate
            
        Returns:
            Dictionary with validation results
        """
        if not transcript:
            return {
                "is_medical": False,
                "confidence": 0.0,
                "medical_terms_found": [],
                "anatomical_terms_found": []
            }
        
        text_lower = transcript.lower()
        words = set(re.findall(r'\b\w+\b', text_lower))
        
        # Find medical terms
        medical_found = [term for term in self.medical_terms if term in text_lower]
        anatomical_found = [term for term in self.anatomical_terms if term in text_lower]
        
        # Calculate confidence based on medical term density
        total_words = len(words)
        medical_word_count = len(medical_found) + len(anatomical_found)
        
        confidence = min(medical_word_count / max(total_words, 1), 1.0) if total_words > 0 else 0.0
        
        is_medical = medical_word_count > 0 or confidence > 0.1
        
        return {
            "is_medical": is_medical,
            "confidence": confidence,
            "medical_terms_found": medical_found,
            "anatomical_terms_found": anatomical_found,
            "total_words": total_words,
            "medical_word_count": medical_word_count
        }
    
    def add_custom_terms(self, terms: List[str], category: str = "medical"):
        """
        Add custom terms to vocabulary dynamically
        
        Args:
            terms: List of terms to add
            category: Category (medical, anatomical, filler, irrelevant)
        """
        try:
            terms_lower = [term.lower() for term in terms]
            
            if category == "medical":
                self.medical_terms.update(terms_lower)
            elif category == "anatomical":
                self.anatomical_terms.update(terms_lower)
            elif category == "filler":
                self.filler_words.update(terms_lower)
            elif category == "irrelevant":
                self.irrelevant_phrases.update(terms_lower)
            
            logger.info(f"Added {len(terms)} terms to {category} vocabulary")
            
        except Exception as e:
            logger.error(f"Error adding custom terms: {e}")
    
    def save_vocabulary(self):
        """Save current vocabulary back to file"""
        try:
            vocab_data = {
                "medical_terms": sorted(list(self.medical_terms)),
                "anatomical_terms": sorted(list(self.anatomical_terms)),
                "filler_words": sorted(list(self.filler_words)),
                "irrelevant_phrases": sorted(list(self.irrelevant_phrases))
            }
            
            with open(self.vocabulary_file, 'w', encoding='utf-8') as f:
                json.dump(vocab_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved vocabulary to {self.vocabulary_file}")
            
        except Exception as e:
            logger.error(f"Error saving vocabulary: {e}")

    def _init_stabilizer_maps(self):
        """Initialize stabilizer normalize maps for different study types"""
        
        # Global normalize map (applies to all studies)
        self.global_normalize_map = {
            "t2 flair": "T2/FLAIR",
            "T2 flair": "T2/FLAIR",
            "pa": "PA",
            "xray": "X-ray",
            "x ray": "X-ray",
            "ct": "CT",
            "mr": "MR",
            "Mr": "MR",
            "xr": "XR",
            "us": "US",
            "cta": "CTA",
            "mra": "MRA",
            "mr head": "MR Head",
            "ct head": "CT Head",
            "xr chest": "XR Chest",
            "two view": "two-view",
            "dwi": "DWI",
            "swi": "SWI",
            "rcbv": "rCBV",
            "t1 weighted": "T1-weighted",
            "t2 weighted": "T2-weighted",
            "diffusion weighted imaging": "diffusion-weighted imaging",
            "susceptibility weighted imaging": "susceptibility-weighted imaging",
            "hounsfield units": "HU",
            "millimeter": "mm",
            "millimeters": "mm",
            "centimeter": "cm",
            "centimeters": "cm",
            "percent": "%",
            "noncontrast": "non-contrast",
            "non contrast": "non-contrast",
            "follow up": "follow-up",
            "post op": "postoperative",
            "birads": "BI-RADS",
            "bi rads": "BI-RADS",
            "li rads": "LI-RADS",
            "lirads": "LI-RADS",
            "pi rads": "PI-RADS",
            "pirads": "PI-RADS",
            "ti rads": "TI-RADS",
            "tirads": "TI-RADS",
            "rv lv ratio": "RV/LV ratio",
            "ml": "mL",
            "cc": "mL",
            "kvp": "kVp",
            "mas": "mAs",
            "ctdivol": "CTDIvol",
            "dlp": "DLP",
            "iv": "IV",
            "extra axial": "extra-axial",
            "next field": "next_field",
            "Next field": "next_field",
            "Nextfield": "next_field",
            "Import guidelines": "import_guidelines",
            "import guidelines": "import_guidelines",
            "Import Guidelines": "import_guidelines",
            "import Guidelines": "import_guidelines",
            "Insert guidelines": "insert_guidelines",
            "insert guidelines": "insert_guidelines",
            "Insert Guidelines": "insert_guidelines",
            "insert Guidelines": "insert_guidelines",
            "Click generate impression": "Click_generate_impression",
            "Click Generate impression": "Click_generate_impression",
            "Click generate Impression": "Click_generate_impression",
            "Generate Impression": "generate_impression",
            "generate impression": "generate_impression",
            "Centimetres" : "cm",
            "millimetres ": "mm",
            "centimetres" : "cm",
            "Millimetres.": "mm",
            "Millimetres. ": "mm",
            "Millimetres": "mm",
            "One": "1",
            "Two": "2",
            "Three": "3",
            "Four": "4",
            "Five": "5"
        }
        
        # Global regex rules
        self.global_regex_rules = [
            {"pattern": r"(\d)\s*\.\s*(\d)", "replace": r"\1.\2", "desc": "join spaced decimals (1 . 2 → 1.2)"},
            {"pattern": r"(\d+)\s*(mm|cm|mL|HU|%)\b", "replace": r"\1 \2", "desc": "normalize unit spacing (7mm → 7 mm)"},
            {"pattern": r"\b(?:bi[\s-]?rads?)\s*([0-6])\b", "replace": r"BI-RADS \1", "desc": "BI-RADS canonical form"},
            {"pattern": r"\b(?:li[\s-]?rads?)\s*([0-5][A-Za-z]?)\b", "replace": r"LI-RADS \1", "desc": "LI-RADS canonical form"},
            {"pattern": r"\b(?:pi[\s-]?rads?)\s*([1-5])\b", "replace": r"PI-RADS \1", "desc": "PI-RADS canonical form"},
            {"pattern": r"\b(?:ti[\s-]?rads?)\s*([1-5])\b", "replace": r"TI-RADS \1", "desc": "TI-RADS canonical form"},
            {"pattern": r"\baspects\s*(\d)\b", "replace": r"ASPECTS \1", "desc": "ASPECTS canonical form"},
            {"pattern": r"\brv\s*[/ ]\s*lv\s*ratio\b", "replace": r"RV/LV ratio", "desc": "RV/LV ratio canonical form"},
            {"pattern": r"(\d)\s*[-–]\s*(\d)", "replace": r"\1–\2", "desc": "use en dash for numeric ranges (4–6)"},
            {"pattern": r"(\d+)\s*[xX]\s*(\d+)\s*(cm|mm)\b", "replace": r"\1 × \2 \3", "desc": "2D dimensions: 4 x 3 cm → 4 × 3 cm"},
            {"pattern": r"(\d+)\s*[xX]\s*(\d+)\s*[xX]\s*(\d+)\s*(cm|mm)\b", "replace": r"\1 × \2 × \3 \4", "desc": "3D dimensions"},
            {"pattern": r"(<|>|≤|≥)\s*(\d)", "replace": r"\1\2", "desc": "compact inequalities (< 1 → <1)"},
            {"pattern": r"\s+([,.;:%])", "replace": r"\1", "desc": "trim space before punctuation"},
            {"pattern": r"([\\.!?,])\1+", "replace": r"\1", "desc": "collapse repeated punctuation"},
            {"pattern": r"\bct\b", "replace": "CT", "desc": "modality casing"},
            {"pattern": r"\bmr\b", "replace": "MR", "desc": "modality casing"},
            {"pattern": r"\bmr\b", "replace": "MR", "desc": "modality casing"},
            {"pattern": r"\bxr\b", "replace": "XR", "desc": "modality casing"},
            {"pattern": r"\bus\b", "replace": "US", "desc": "modality casing"},
            {"pattern": r"\bcta\b", "replace": "CTA", "desc": "modality casing"},
            {"pattern": r"\bmra\b", "replace": "MRA", "desc": "modality casing"},
            {"pattern": r"\bpet\s*/\s*ct\b", "replace": "PET/CT", "desc": "modality casing"}
        ]
        
        # Study-specific normalize maps
        self.study_normalize_maps = {
            "MR_HEAD": {
                "t2 flair": "T2/FLAIR",
                "dwi": "DWI",
                "adc": "ADC",
                "swi": "SWI",
                "mr spectroscopy": "MR spectroscopy",
                "rcbv": "rCBV",
                "pre contrast": "pre-contrast",
                "post contrast": "post-contrast",
                "post gad": "post-gadolinium",
                "lepto meningeal": "leptomeningeal",
                "pachy meningeal": "pachymeningeal",
                "vp shunt": "VP shunt",
                "evd": "EVD",
                "non enhancing": "non-enhancing"
            },
            "CT_SPINE": {
                "c spine": "cervical spine",
                "odontoid type ii": "type II odontoid",
                "odontoid type iii": "type III odontoid",
                "odontoid type 2": "type II odontoid",
                "odontoid type 3": "type III odontoid",
                "odontoid type two": "type II odontoid",
                "odontoid type three": "type III odontoid",
                "dens": "odontoid",
                "adi": "ADI",
                "opll": "OPLL",
                "dish": "DISH",
                "atlantodental interval": "atlantodental interval (ADI)",
                "atlanto occipital": "atlanto-occipital",
                "atlanto axial": "atlanto-axial",
                "c5-6": "C5–6",
                "c1-2": "C1–2",
                "c2-3": "C2–3",
                "c6-7": "C6–7",
                "mm posterior": "mm posterior",
                "foraminal stenosis": "foraminal narrowing",
                "facet arthrosis": "facet arthropathy"
            },
            "XR_CHEST": {
                "pa and lateral": "PA and lateral",
                "pa view": "PA view",
                "lateral view": "lateral view",
                "air space": "airspace",
                "kerley b lines": "Kerley B lines",
                "right heart border": "right heart border",
                "costophrenic angle": "costophrenic angle",
                "endotracheal tube": "ET tube",
                "orogastric tube": "OG tube",
                "nasogastric tube": "NG tube",
                "ij catheter": "IJ catheter",
                "no pneumothorax seen": "no pneumothorax",
                "post op": "postoperative"
            }
        }
        
        # Study-specific regex rules
        self.study_regex_rules = {
            "MR_HEAD": [
                {"pattern": r"(\d)\s*\.\s*(\d)", "replace": r"\1.\2", "desc": "join spaced decimals"},
                {"pattern": r"(\d+)\s*(mm|cm|%)\b", "replace": r"\1 \2", "desc": "unit spacing"},
                {"pattern": r"\b(anterior|posterior)\s*corpus\s*callosum\b", "replace": r"\1 corpus callosum", "desc": "collapse spacing variants"},
                {"pattern": r"\b(corpus\s*callosum)\s*(genu|splenium)\b", "replace": r"corpus callosum \2", "desc": "canonical phrasing"},
                {"pattern": r"\bextra\s*axial\b", "replace": "extra-axial", "desc": "hyphenation"}
            ],
            "CT_SPINE": [
                {"pattern": r"\bc(\d)\s*[-–]\s*c(\d)\b", "replace": r"C\1–C\2", "desc": "uppercase levels with en dash"},
                {"pattern": r"\bc(\d)\b", "replace": r"C\1", "desc": "uppercase single levels"},
                {"pattern": r"(\d)\s*\.\s*(\d)", "replace": r"\1.\2", "desc": "join spaced decimals"},
                {"pattern": r"(\d+)\s*(mm|cm|%)\b", "replace": r"\1 \2", "desc": "unit spacing"},
                {"pattern": r"\bpre\s*vertebral\b", "replace": "prevertebral", "desc": "collapse 'prevertebral'"},
                {"pattern": r"\bretrolisthesis\s*of\s*c(\d)\s*on\s*c(\d)\b", "replace": r"retrolisthesis of C\1 on C\2", "desc": "normalize level casing"}
            ],
            "XR_CHEST": [
                {"pattern": r"(\d)\s*\.\s*(\d)", "replace": r"\1.\2", "desc": "join spaced decimals"},
                {"pattern": r"\bpleural\s*effusions?\b", "replace": "pleural effusion", "desc": "singular phrasing in statements"},
                {"pattern": r"\bno\s*acute\s*cardiopulmonary\s*process\b", "replace": "no acute cardiopulmonary process", "desc": "canonical phrase"},
                {"pattern": r"\bheart\s*border\s*silhouette\b", "replace": "heart border silhouette", "desc": "collapse spacing"},
                {"pattern": r"\bposterior\s*layering\s*effusion\b", "replace": "posterior layering effusion", "desc": "canonical phrase order"}
            ]
        }

    def normalize_transcript(self, transcript: str, study_type: str = None) -> str:
        """
        Apply stabilizer normalize maps to transcript
        
        Args:
            transcript: Raw transcript text
            study_type: Study type for specific normalization (MR_HEAD, CT_SPINE, XR_CHEST)
            
        Returns:
            Normalized transcript text
        """
        if not transcript:
            return transcript
        
        try:
            result = transcript
            
            # Step 1: Apply global normalize map
            for pattern, replacement in self.global_normalize_map.items():
                # Use word boundaries for exact matches
                regex_pattern = r'\b' + re.escape(pattern) + r'\b'
                result = re.sub(regex_pattern, replacement, result, flags=re.IGNORECASE)
            
            # Step 2: Apply study-specific normalize map if provided
            if study_type and study_type in self.study_normalize_maps:
                study_map = self.study_normalize_maps[study_type]
                for pattern, replacement in study_map.items():
                    regex_pattern = r'\b' + re.escape(pattern) + r'\b'
                    result = re.sub(regex_pattern, replacement, result, flags=re.IGNORECASE)
            
            # Step 3: Apply global regex rules
            for rule in self.global_regex_rules:
                result = re.sub(rule["pattern"], rule["replace"], result, flags=re.IGNORECASE)
            
            # Step 4: Apply study-specific regex rules if provided
            if study_type and study_type in self.study_regex_rules:
                study_rules = self.study_regex_rules[study_type]
                for rule in study_rules:
                    result = re.sub(rule["pattern"], rule["replace"], result, flags=re.IGNORECASE)
            
            if result != transcript:
                logger.debug(f"Normalized transcript: '{transcript}' -> '{result}'")
            
            return result
            
        except Exception as e:
            logger.error(f"Error normalizing transcript: {e}")
            return transcript  # Return original if normalization fails


# Global vocabulary manager instance
vocabulary_manager = VocabularyManager()
