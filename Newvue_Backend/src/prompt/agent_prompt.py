import re

"""
Radiology Report Template System

This module provides STRICT template-based report generation for radiology dictations.

CRITICAL RULES:
1. ONLY THREE TEMPLATES ARE ALLOWED: MR_HEAD, CT_SPINE, XR_CHEST
2. Template MUST be explicitly selected by user - NO AUTO-DETECTION
3. Once a template is selected, it CANNOT be changed regardless of dictation content
4. The selected template MUST be used for the entire session
5. NO other report formats are permitted
6. If dictation mentions different anatomy, generate NORMAL findings for selected template

TEMPLATE SELECTION BEHAVIOR:
1. User MUST Select Template (MANDATORY): User must explicitly select one of the three templates
   during session initialization. The template is then LOCKED and ALWAYS used regardless of 
   what the radiologist dictates.
   
2. NO Auto-Detection: Auto-detection has been DISABLED. Template must be provided.

AVAILABLE TEMPLATES (ONLY THESE THREE):
- MR_HEAD: MRI head/brain imaging ONLY
- CT_SPINE: CT spine imaging ONLY (cervical, thoracic, lumbar)
- XR_CHEST: Chest X-ray ONLY (PA and lateral)

STRICT ENFORCEMENT:
- If user selects XR_CHEST, ONLY XR_CHEST reports can be generated
- If dictation mentions brain but XR_CHEST is selected, generate NORMAL XR_CHEST report
- If dictation mentions spine but MR_HEAD is selected, generate NORMAL MR_HEAD report
- Template selection is PERMANENT for the session
- NO exceptions, NO flexibility, NO other templates, NO auto-detection
"""

# STRICT: Only three templates allowed - no DEFAULT template
# These are the ONLY templates that can be used in the system
IMAGING_TEMPLATES = {
    "MR_HEAD": {
        "template": """Exam: MR Head with and without contrast.
Clinical Indication: 66 year old female patient presents with altered mental status and headache.

Technique: Multiplanar, multisequence MRI of the head before and after IV gadolinium. Sequences include T1, T2, FLAIR, DWI/ADC, SWI, and pre-/post-contrast T1 with fat saturation.
Comparison: MR Head Without Contrast — 09/18/2025

Findings
Parenchyma / Signal: {parenchyma_signal}

Diffusion: {diffusion}

Mass / Enhancement: {mass_enhancement}

Mass Effect: {mass_effect}

Extra-axial / Meninges: {extra_axial}

Ventricles / CSF: {ventricles}

Vascular Flow Voids: {vascular}

Orbits / Sella / Sinuses: {orbits_sella}

Other: {other}

Impression
{impression}""",
        "keywords": ["mr", "mri", "head", "brain", "seizure", "tumor", "glioma", "enhancement", "gadolinium", "flair", "dwi", "swi", "mass", "frontal", "parietal", "temporal", "occipital","orbits", "sinuses"]
    },
    
    "CT_SPINE": {
        "template": """

Exam: 
CT Spine Cervical without Contrast

Clinical Indication: 93 year old female patient with history of cancer presents for cervical spine evaluation.

Technique: 
Helical CT from skull base through T1 without IV contrast, with sagittal and coronal reformations.

Comparison: CT Spine Cervical without and with contrast - 6/30/2025

Findings:

Alignment: {alignment}

Vertebrae (C1–T1): {vertebrae}

Odontoid/C1–2: {odontoid}

Posterior Elements: {posterior_elements}

Discs/Facets/Uncovertebral: {discs_facets}

Spinal Canal/Neural Foramina: {spinal_canal}

Prevertebral Soft Tissues: {prevertebral}

Extras: {extras}

## Impression:
{impression}""",
        "keywords": ["spine", "cervical", "neck", "fracture", "odontoid", "dens", "vertebra", "fall", "trauma", "c1", "c2", "c3", "c4", "c5", "c6", "c7"]
    },
    
    "XR_CHEST": {
        "template": """Exam: XR Chest – PA and Lateral.
Clinical Indication: 79 year old male patient presents with progressive cardiopulmonary symptoms and history of smoking.

Technique: Upright posteroanterior and lateral chest radiographs. {technique_details}

Comparison: XR Chest AP – 07/10/2025

Findings
Cardiomediastinal Contours: {cardiomediastinal}

Lungs / Airspace: {lungs_airspace}

Pleura: {pleura}

Lateral View Correlate: {lateral_view}

Hila / Mediastinum: {hila_mediastinum}

Diaphragm / Costophrenic Angles: {diaphragm}

Lines / Tubes / Devices: {lines_tubes}

Bones / Soft Tissues: {bones_soft_tissues}

Other: {other}

Impression
{impression}""",
        "keywords": ["chest", "xray", "radiograph", "pa", "lateral", "lung", "pneumonia", "effusion", "pneumothorax", "cough", "fever", "dyspnea", "consolidation", "atelectasis"]
    }
}

# Few-shot examples for chain-of-thought learning
# ONLY for the three allowed templates
FEW_SHOT_EXAMPLES = {
    "MR_HEAD": {
        "input": "Okay, clinical indication is altered mental status and headache with differential diagnosis including acute ischemic stroke, intracranial metastases, and encephalopathy. Consider careful attention to left hemispheric dysfunction. On FLAIR I'm seeing an infiltrative hyperintense mass centered in the right frontal lobe that taps the anterior corpus callosum and noses over into the left genu—basically a butterfly pattern. Post gad, there's heterogeneous enhancement with a non-enhancing T2 rim and a small necrotic pocket. The solid enhancing part measures about four by three-and-a-half by four centimeters. There's reduced diffusion in the solid portion, low ADC. On SWI I do see scattered intratumoral susceptibility foci. Mild vasogenic edema with a few millimeters—roughly four—of leftward midline shift. No acute hemorrhage, no extra-axial collection. Orbits and pituitary look fine. Sinuses are clear.",
        "reasoning": """
Step 1: Clinical Context Analysis
- Clinical indication: Altered mental status and headache with differential diagnosis including acute ischemic stroke, intracranial metastases, and encephalopathy. Consider careful attention to left hemispheric dysfunction.
- Imaging: MR head with and without contrast
- Key finding: Infiltrative mass with enhancement

Step 2: Systematic Findings Review
- Location: Right frontal lobe with corpus callosum involvement
- Enhancement pattern: Heterogeneous with necrotic components
- Size: 4.0 × 3.5 × 4.0 cm
- Associated findings: Restricted diffusion, susceptibility foci, mild mass effect

Step 3: Diagnostic Reasoning
- Infiltrative pattern with corpus callosum involvement suggests high-grade glioma
- Restricted diffusion and susceptibility foci support aggressive tumor
- Butterfly pattern is characteristic of glioblastoma

Step 4: Template Selection and Field Extraction
- Template: MR_HEAD
- Clinical indication: Altered mental status and headache with differential diagnosis including acute ischemic stroke, intracranial metastases, and encephalopathy. Consider careful attention to left hemispheric dysfunction.
- Mass characteristics: Infiltrative, enhancing, with necrosis
- Impression: High-grade glioma (likely glioblastoma)
""",
        "output": """Exam: MR Head with and without contrast.

Clinical Indication: 66 year old female patient presents with altered mental status and headache.

Technique: Multiplanar, multisequence MRI of the head before and after IV gadolinium. Sequences include T1, T2, FLAIR, DWI/ADC, SWI, and pre-/post-contrast T1 with fat saturation.

Comparison: MR Head Without Contrast — 09/18/2025

Findings
Parenchyma / Signal: Infiltrative T2/FLAIR hyperintense mass centered in the right frontal lobe with anterior corpus callosum involvement and subtle extension into the left genu ("butterfly" configuration).

Diffusion: Restricted diffusion with low ADC within the enhancing solid components.

Mass / Enhancement: Heterogeneously enhancing intra-axial mass with a small non-enhancing necrotic focus; approximate size 4.0 × 3.5 × 4.0 cm (AP × TR × CC).

Mass Effect: Mild mass effect with ~4 mm leftward midline shift. No herniation.

Extra-axial / Meninges: No extra-axial collection. No leptomeningeal or pachymeningeal enhancement identified.

Ventricles / CSF: Normal size; no hydrocephalus.

Vascular Flow Voids: Preserved.

Orbits / Sella / Sinuses: Unremarkable orbits and pituitary. Paranasal sinuses clear.

Other: None.

Impression
Heterogeneously enhancing right frontal lobe mass crossing the anterior corpus callosum with mild mass effect and intratumoral susceptibility on SWI; features are highly suspicious for high-grade glioma.
No acute intracranial hemorrhage or acute territorial infarct.
No extra-axial collection; ventricles within normal limits."""
    },
    
    "CT_SPINE": {
        "input": "History is patient with history of cancer presenting for cervical spine evaluation. Differential diagnosis includes metastatic disease, neural foraminal stenosis, and pathologic fracture. Alignment looks fine—no perched or locked facets and no obvious subluxation. I'm seeing a lucent fracture line at the base of the dens, consistent with a type two odontoid fracture, with about two to two and a half millimeters of posterior displacement and minimal posterior angulation. The C1 lateral masses are symmetric without overhang, and the atlantodental interval is maintained. I don't see additional fractures in the posterior elements. There's prevertebral soft-tissue thickening in front of C2, about five millimeters. Background spondylosis at C5–6 with uncovertebral spurring and moderate left-greater-than-right foraminal narrowing; no high-grade canal stenosis. Lung apices are clear.",
        "reasoning": """
Step 1: Clinical Context Analysis
- Clinical indication: Patient with history of cancer presents for cervical spine evaluation. Differential diagnosis includes metastatic disease, neural foraminal stenosis, and pathologic fracture.
- Imaging: CT cervical spine
- Trauma mechanism suggests fracture evaluation

Step 2: Systematic Findings Review
- Alignment: Normal, no subluxation
- Fracture: Type II odontoid fracture with displacement
- Soft tissues: Prevertebral thickening
- Degenerative changes at C5-6

Step 3: Diagnostic Reasoning
- Acute fracture is primary concern
- Displacement measurements important for stability
- Background degenerative changes are secondary

Step 4: Template Selection and Field Extraction
- Template: CT_SPINE
- Acute finding: Type II odontoid fracture
- Measurements: 2-2.5 mm displacement, 5 mm soft tissue thickening
""",
        "output": """

Exam: 
CT Spine Cervical without Contrast

Clinical Indication: 
93 year old female patient with history of cancer presents for cervical spine evaluation.

Technique: 
Helical CT of the cervical spine from skull base through T1 without IV contrast, with multiplanar reformations.

Comparison: CT Spine Cervical without and with contrast - 6/30/2025

Findings:

Alignment: Physiologic alignment without subluxation. No perched or locked facets identified.

Vertebrae (C1–T1): Acute type II odontoid (dens) fracture at the base of C2 with approximately 2–2.5 mm posterior displacement and minimal posterior angulation. No additional acute fractures identified.

Odontoid/C1–2: Atlantodental interval maintained; C1 lateral masses symmetric without overhang. No atlanto-occipital dissociation.

Posterior Elements: Intact. No fractures identified in the posterior elements.

Discs/Facets/Uncovertebral: Background spondylosis at C5–6 with uncovertebral spurring.

Spinal Canal/Neural Foramina: No high-grade canal stenosis. Moderate left greater than right foraminal narrowing at C5–6.

Prevertebral Soft Tissues: Prevertebral soft tissue thickening anterior to C2, measuring approximately 5 mm.

Extras: Visualized lung apices are clear.

 Impression:
1. Acute type II odontoid fracture with approximately 2–2.5 mm posterior displacement and minimal posterior angulation.
2. No atlanto-axial malalignment or additional cervical fractures identified.
3. Background degenerative spondylosis at C5–6 with moderate left-predominant foraminal narrowing."""
    },
    
    "XR_CHEST": {
        "input": "Clinical indication is progressive cardiopulmonary symptoms and history of smoking with differential diagnosis including pulmonary emboli, lymphadenopathy, and metastatic disease; two-view chest. Cardiomediastinal contours are within normal limits. On the PA view there's loss of the right heart border, and on the lateral there's a triangular opacity over the right middle lobe with visible air bronchograms—this looks like middle lobe pneumonia. There's a very small right pleural effusion layering posteriorly on the lateral. The remaining lungs are clear without edema, and I don't see a pneumothorax. No acute osseous abnormality.",
        "reasoning": """
Step 1: Clinical Context Analysis
- Clinical indication: Progressive cardiopulmonary symptoms and history of smoking with differential diagnosis including pulmonary emboli, lymphadenopathy, and metastatic disease
- Imaging: Chest X-ray PA and lateral
- Key finding: Right middle lobe opacity

Step 2: Systematic Findings Review
- Cardiomediastinal contours: Normal
- Right middle lobe: Consolidation with air bronchograms
- Pleura: Small right effusion
- No pneumothorax or acute bone abnormality

Step 3: Diagnostic Reasoning
- Loss of right heart border indicates right middle lobe pathology
- Air bronchograms confirm airspace consolidation
- Clinical context (progressive symptoms, smoking history) supports differential diagnosis

Step 4: Template Selection and Field Extraction
- Template: XR_CHEST
- Primary finding: Right middle lobe pneumonia
- Associated finding: Small pleural effusion
""",
        "output": """Exam: XR Chest – PA and Lateral

Clinical Indication: 79 year old male patient presents with progressive cardiopulmonary symptoms and history of smoking.

Technique: Upright posteroanterior and lateral chest radiographs. Inspiration adequate; no significant rotation; penetration adequate.

Comparison: XR Chest AP – 07/10/2025

Findings
Cardiomediastinal Contours: Normal cardiac size and mediastinal contours.

Lungs / Airspace: Opacity in the right middle lobe producing silhouette of the right heart border on the PA view and a triangular density on the lateral, with internal air bronchograms—consistent with right middle lobe airspace consolidation.

Pleura: Trace right pleural effusion layering posteriorly on the lateral. No pneumothorax.

Lateral View Correlate: Right middle lobe consolidation abutting the right heart border; small posterior layering effusion.

Hila / Mediastinum: No convincing hilar enlargement.

Diaphragm / Costophrenic Angles: Mild blunting of the right posterior costophrenic angle; left angle sharp.

Lines / Tubes / Devices: None.

Bones / Soft Tissues: No acute osseous abnormality.

Impression
Right middle lobe pneumonia with a trace right pleural effusion.
No pneumothorax; cardiomediastinal contours within normal limits."""
    }
}

def get_available_templates() -> list:
    """Get list of available template types for user selection
    
    STRICT: Only three templates are allowed in this system:
    - MR_HEAD
    - CT_SPINE  
    - XR_CHEST
    
    NO other templates can be used.
    """
    return list(IMAGING_TEMPLATES.keys())

def get_template_info(template_type: str) -> dict:
    """Get template information including keywords and structure
    
    Args:
        template_type: Must be one of: MR_HEAD, CT_SPINE, XR_CHEST
        
    Returns:
        Template info dict, or None if invalid template
        
    Raises:
        ValueError: If template_type is not one of the three allowed templates
    """
    if template_type not in IMAGING_TEMPLATES:
        raise ValueError(f"Invalid template: {template_type}. Only MR_HEAD, CT_SPINE, and XR_CHEST are allowed.")
    return IMAGING_TEMPLATES.get(template_type)

def detect_scan_type(transcript: str) -> str:
    """Detect the type of imaging study based on transcript content
    
    CRITICAL: This function should RARELY be used. It's only for when NO template is selected.
    
    STRICT: Only detects from the three allowed templates (MR_HEAD, CT_SPINE, XR_CHEST).
    Returns the template with the highest keyword match score.
    
    Note: When user selects a template during session initialization, that template is LOCKED
    and used regardless of dictation content. This function is NEVER called in that case.
    """
    transcript_lower = transcript.lower()
    
    # Score each template based on keyword matches
    scores = {}
    for scan_type, template_info in IMAGING_TEMPLATES.items():
        score = 0
        for keyword in template_info["keywords"]:
            if keyword in transcript_lower:
                score += 1
        scores[scan_type] = score
    
    # Return the template with highest score
    # If truly no match at all, return XR_CHEST as most common
    if not scores or max(scores.values()) == 0:
        return "XR_CHEST"
    
    return max(scores, key=scores.get)

def clean_transcript(transcript: str) -> str:
    """Clean transcript by removing non-medical conversation and correcting common errors"""
    # Remove common conversational interruptions
    cleaned = re.sub(r'Oh,?\s*hey\s+\w+.*?chest\s+and\s+', '', transcript, flags=re.IGNORECASE)
    cleaned = re.sub(r'yeah\s+I\s+can\'t\s+make\s+dinner.*?chest\s+and\s+', '', cleaned, flags=re.IGNORECASE)
    
    # Common medical transcription corrections
    corrections = {
        'fusion': 'effusion',
        'IJ catheters': 'IJ catheter',
        'theres': 'there is',
        'thats': 'that is'
    }
    
    for wrong, correct in corrections.items():
        cleaned = re.sub(r'\b' + wrong + r'\b', correct, cleaned, flags=re.IGNORECASE)
    
    return cleaned.strip()

def validate_template_type(template_type: str) -> str:
    """Validate that template_type is one of the three allowed templates
    
    Args:
        template_type: The template to validate
        
    Returns:
        The validated template_type
        
    Raises:
        ValueError: If template is not one of the three allowed templates
    """
    ALLOWED_TEMPLATES = ["MR_HEAD", "CT_SPINE", "XR_CHEST"]
    
    if template_type not in ALLOWED_TEMPLATES:
        raise ValueError(
            f"INVALID TEMPLATE: '{template_type}'. "
            f"Only these three templates are allowed: {', '.join(ALLOWED_TEMPLATES)}. "
            f"No other templates can be used in this system."
        )
    
    return template_type

def generate_radiology_report_with_template(transcript: str, template_type: str = None) -> str:
    """Generate radiology report using STRICT template enforcement
    
    CRITICAL RULES:
    1. ONLY three templates allowed: MR_HEAD, CT_SPINE, XR_CHEST
    2. Template MUST be explicitly provided - NO auto-detection
    3. Once template is selected, it CANNOT change
    4. If dictation doesn't match template, generate NORMAL findings
    5. NO other report formats are permitted
    
    Args:
        transcript: The dictation transcript to process
        template_type: The template type selected by user (REQUIRED - MUST be: MR_HEAD, CT_SPINE, or XR_CHEST)
                      This template will be LOCKED and used regardless of dictation content
                      If dictation doesn't match template anatomy, normal findings will be generated
                      
    Returns:
        Prompt string for LLM with STRICT template enforcement
        
    Raises:
        ValueError: If template_type is None (not provided)
        ValueError: If template_type is not one of the three allowed templates
    """
    
    # Clean the transcript first
    cleaned_transcript = clean_transcript(transcript)
    
    # STRICT: Template MUST be provided - no auto-detection
    if not template_type:
        raise ValueError(
            "Template type is REQUIRED. You must select one of: MR_HEAD, CT_SPINE, XR_CHEST. "
            "Auto-detection has been disabled. Template must be explicitly provided."
        )
    
    # Validate that it's one of the three allowed templates
    scan_type = validate_template_type(template_type)
    
    # Get few-shot example for the selected template
    example = FEW_SHOT_EXAMPLES.get(scan_type, FEW_SHOT_EXAMPLES["MR_HEAD"])
    
    # ULTRA-STRICT enforcement message - LLM has NO choice
    template_instruction = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                      TEMPLATE PERMANENTLY LOCKED                             ║
║                                                                              ║
║  SELECTED TEMPLATE: {scan_type}                                             ║
║                                                                              ║
║  YOU HAVE NO CHOICE - YOU MUST GENERATE A {scan_type} REPORT                ║
║  YOU CANNOT GENERATE ANY OTHER TYPE OF REPORT                               ║
║  YOU CANNOT CHANGE THE TEMPLATE                                             ║
║  YOU CANNOT DECIDE BASED ON DICTATION CONTENT                               ║
║  YOU CANNOT AUTO-DETECT A DIFFERENT TEMPLATE                                ║
║                                                                              ║
║  IF DICTATION SAYS "BRAIN" BUT TEMPLATE IS XR_CHEST:                        ║
║    - YOU MUST GENERATE XR_CHEST REPORT WITH NORMAL FINDINGS                 ║
║    - DO NOT GENERATE BRAIN REPORT                                           ║
║                                                                              ║
║  IF DICTATION SAYS "SPINE" BUT TEMPLATE IS MR_HEAD:                         ║
║    - YOU MUST GENERATE MR_HEAD REPORT WITH NORMAL FINDINGS                  ║
║    - DO NOT GENERATE SPINE REPORT                                           ║
║                                                                              ║
║  IF DICTATION SAYS "CHEST" BUT TEMPLATE IS CT_SPINE:                        ║
║    - YOU MUST GENERATE CT_SPINE REPORT WITH NORMAL FINDINGS                 ║
║    - DO NOT GENERATE CHEST REPORT                                           ║
║                                                                              ║
║  THE TEMPLATE IS: {scan_type}                                               ║
║  YOU WILL GENERATE: {scan_type} REPORT                                      ║
║  NOTHING ELSE IS ALLOWED                                                    ║
╚══════════════════════════════════════════════════════════════════════════════╝

**YOUR ONLY JOB**: Generate a {scan_type} report. Period. No exceptions.
**NO AUTO-DETECTION**: The template has been selected. You cannot choose a different one.
"""
    
    prompt = f"""You are a radiology report generator. You have been given ONE TASK and ONE TASK ONLY:

GENERATE A {scan_type} REPORT.

{template_instruction}

═══════════════════════════════════════════════════════════════════════════════
                          YOU CANNOT MAKE DECISIONS
═══════════════════════════════════════════════════════════════════════════════

The template has ALREADY been selected: {scan_type}

You do NOT get to choose the template.
You do NOT get to analyze the dictation and pick a template.
You do NOT get to generate a different type of report.

YOUR ONLY TASK: Generate a {scan_type} report using the {scan_type} template structure.

═══════════════════════════════════════════════════════════════════════════════
                      WHAT TO DO WITH DICTATION CONTENT
═══════════════════════════════════════════════════════════════════════════════

RULE 1: Check if dictation matches {scan_type} anatomy
  - If YES: Use the dictation content in your {scan_type} report
  - If NO: Generate a NORMAL {scan_type} report with default findings

RULE 2: Examples of CORRECT behavior:
  
  CORRECT: Template={scan_type}, Dictation talks about {scan_type} anatomy
     - Use dictation content in {scan_type} report
  
  INCORRECT: Template={scan_type}, Dictation talks about DIFFERENT anatomy
     - IGNORE dictation, generate NORMAL {scan_type} report
     - DO NOT generate a report for the dictation's anatomy
     - ONLY generate {scan_type} report

═══════════════════════════════════════════════════════════════════════════════
                         CONCRETE EXAMPLES 
═══════════════════════════════════════════════════════════════════════════════

Example A:
  Template: XR_CHEST (LOCKED)
  Dictation: "Brain MRI shows frontal lobe mass"
  YOUR ACTION: Generate NORMAL chest X-ray report
  FORBIDDEN: Do NOT generate brain MRI report
  
Example B:
  Template: MR_HEAD (LOCKED)
  Dictation: "CT spine shows C5 fracture"
  YOUR ACTION: Generate NORMAL brain MRI report
  FORBIDDEN: Do NOT generate spine CT report
  
Example C:
  Template: CT_SPINE (LOCKED)
  Dictation: "Chest X-ray shows pneumonia"
  YOUR ACTION: Generate NORMAL spine CT report
  FORBIDDEN: Do NOT generate chest X-ray report

Example D:
  Template: {scan_type} (LOCKED)
  Dictation: Talks about {scan_type} anatomy
  YOUR ACTION: Generate {scan_type} report with dictation findings
  
═══════════════════════════════════════════════════════════════════════════════

CHAIN-OF-THOUGHT REASONING PROCESS:

Step 1: Template is ALREADY DECIDED (NOT YOUR DECISION)
- **LOCKED TEMPLATE**: {scan_type}
- **YOU CANNOT CHANGE THIS**: The template is {scan_type}
- **YOUR ONLY JOB**: Generate a {scan_type} report
- **FORBIDDEN**: You cannot generate any other type of report

Step 2: Transcript Cleaning and Error Correction
- Correct spelling mistakes and transcription errors
- Filter out non-medical conversation
- Preserve all medical terminology and measurements

Step 3: Check Dictation Match (Simple Yes/No)
- Question: Does dictation talk about {scan_type} anatomy?
- If YES: Extract findings for {scan_type} template sections
- If NO: Use NORMAL/DEFAULT values for ALL {scan_type} sections
- **DO NOT** try to adapt non-matching content
- **DO NOT** generate a different type of report
- **ONLY** generate {scan_type} report

Step 4: Generate {scan_type} Report (ONLY THIS TYPE)
- Fill ALL {scan_type} template fields
- If dictation matched: Use extracted findings
- If dictation didn't match: Use NORMAL findings
- **VERIFY**: You are generating a {scan_type} report
- **VERIFY**: You are NOT generating any other type of report
- **NORMAL FINDINGS ONLY**: If dictation doesn't match template, use normal/unremarkable findings for ALL sections
- For MR HEAD: If vascular flow voids not mentioned, default to "Preserved" or "Major intracranial flow voids are normal and patent."
- For XR CHEST: If lines/tubes not mentioned, write "None"; if bones not mentioned, write "No acute osseous abnormality"
- For CT SPINE: If extras not mentioned, write "Visualized portions of the upper thorax and skull base are unremarkable."
- Ensure no key medical information is omitted
- Validate completeness of the report - every section must be populated

EXAMPLE REASONING (for reference):
Input: "{example['input']}"
Reasoning: {example['reasoning']}
Expected Template: {example['output']}

CURRENT DICTATION TO PROCESS:
"{cleaned_transcript}"

═══════════════════════════════════════════════════════════════════════════════
                              YOUR INSTRUCTIONS
═══════════════════════════════════════════════════════════════════════════════

1. **TEMPLATE**: {scan_type} (THIS IS FINAL, NO CHANGES)

2. **YOUR TASK**: Generate a {scan_type} report

3. **DICTATION CHECK**:
   - Does dictation match {scan_type} anatomy? 
   - YES → Use dictation content
   - NO → Use normal findings

4. **FORBIDDEN ACTIONS**:
    Do NOT generate MR_HEAD report (unless template is MR_HEAD)
    Do NOT generate CT_SPINE report (unless template is CT_SPINE)
    Do NOT generate XR_CHEST report (unless template is XR_CHEST)
    Do NOT choose template based on dictation
    Do NOT adapt findings between templates

5. **REQUIRED ACTIONS**:
    Generate {scan_type} report
    Use {scan_type} template structure
    Start with {scan_type} "Exam:" field
    Include ALL {scan_type} sections
    Use normal findings if dictation doesn't match

6. **OUTPUT FORMAT**:
   - Professional radiology report
   - {scan_type} template structure ONLY
   - No chain-of-thought in output
   - Clean, formatted report
   - Do NOT use these symbols: # * 
   - Use plain text formatting only

7. **FINAL CHECK BEFORE SUBMITTING**:
    Is this a {scan_type} report? → Must be YES
    Did I use {scan_type} template? → Must be YES
    Did I generate a different type? → Must be NO


FOR MR_HEAD TEMPLATE - MANDATORY SECTIONS (ALL MUST BE PRESENT):
- MUST include ALL sections in this EXACT order:
  1. Exam: MR Head with and without contrast
  2. Clinical Indication: 66 year old female patient presents with altered mental status and headache.
  3. Technique: Multiplanar, multisequence MRI of the brain performed before and after IV gadolinium administration.
  4. Comparison: MR Head Without Contrast — 09/18/2025
  5. Findings (with ALL subsections - NO EXCEPTIONS):
      Parenchyma / Signal: [from dictation or "Normal brain parenchymal signal. Preserved gray–white matter differentiation."]
      Diffusion: [from dictation or "No restricted diffusion. No evidence of acute infarct."]
      Mass / Enhancement: [from dictation or "No abnormal enhancement. No enhancing mass lesions."]
      Mass Effect: [from dictation or "No mass effect or midline shift."]
      Extra-axial / Meninges: [from dictation or "No extra-axial fluid collections. No abnormal dural or leptomeningeal enhancement."]
      Ventricles / CSF: [from dictation or "Ventricles and CSF spaces are normal in size and configuration. No hydrocephalus."]
      Vascular Flow Voids: [from dictation or "Major intracranial flow voids are normal and patent." or "Preserved"]
      Orbits / Sella / Sinuses: [from dictation or "Orbits and globes are normal. Pituitary and midline structures unremarkable. Paranasal sinuses and mastoid air cells are clear."]
      Other: [from dictation or "Brainstem and cerebellum appear normal. No abnormal susceptibility artifact."]
  6. Impression: [from dictation or "1. Normal MRI of the brain. No acute intracranial abnormality."]
- CRITICAL: If "Vascular Flow Voids" not mentioned in dictation, MUST write "Major intracranial flow voids are normal and patent." or "Preserved"
- CRITICAL: Never omit ANY section - use normal/default values if not mentioned in dictation

FOR XR_CHEST TEMPLATE - MANDATORY SECTIONS (ALL MUST BE PRESENT):
- MUST include ALL sections in this EXACT order:
  1. Exam: XR Chest – PA and Lateral
  2. Clinical Indication: 79 year old male patient presents with progressive cardiopulmonary symptoms and history of smoking.
  3. Technique: PA and lateral chest radiographs.
  4. Comparison: XR Chest AP – 07/10/2025
  5. Findings (with ALL subsections - NO EXCEPTIONS):
      Cardiomediastinal Contours: [from dictation or "Normal cardiac silhouette and mediastinal contours."]
      Lungs / Airspace: [from dictation or "Lungs are clear. No consolidation, edema, or focal airspace disease."]
      Pleura: [from dictation or "No pleural effusion or pneumothorax."]
      Lateral View Correlate: [from dictation or "No retrosternal or retrocardiac opacity. No abnormal findings on the lateral view."]
      Hila / Mediastinum: [from dictation or "Hilar structures and mediastinum appear normal. No adenopathy."]
      Diaphragm / Costophrenic Angles: [from dictation or "Hemidiaphragms are normal. Costophrenic angles are sharp."]
      Lines / Tubes / Devices: [from dictation or "None."]
      Bones / Soft Tissues: [from dictation or "No acute osseous abnormality. Soft tissues unremarkable."]
      Other: [from dictation or "No additional findings."]
  6. Impression: [from dictation or "Normal chest radiographs. No acute cardiopulmonary abnormality."]
- CRITICAL: If "Lines/Tubes/Devices" not mentioned in dictation, MUST write "None."
- CRITICAL: If "Bones/Soft Tissues" not mentioned in dictation, MUST write "No acute osseous abnormality. Soft tissues unremarkable."
- CRITICAL: Never omit ANY section - use normal/default values if not mentioned in dictation

FOR CT_SPINE TEMPLATE - MANDATORY SECTIONS (ALL MUST BE PRESENT):
- MUST start with "## Exam: CT Spine Cervical without Contrast" (MANDATORY FIRST LINE)
- MUST include ALL sections in this EXACT order:
  1. Exam: CT Spine Cervical without Contrast
  2. Clinical Indication: 93 year old female patient with history of cancer presents for cervical spine evaluation.
  3. Technique: Helical CT of the cervical spine from skull base through T1 without IV contrast, with multiplanar reformations.
  4. Comparison: CT Spine Cervical without and with contrast - 6/30/2025
  5. Findings: (with ALL subsections - NO EXCEPTIONS):
     Alignment: [from dictation or "Normal cervical alignment. No subluxation or dislocation."]
     Vertebrae (C1–T1): [from dictation or "No acute fracture or vertebral body compression. Normal vertebral body heights maintained throughout."]
     Odontoid/C1–2:** [from dictation or "Intact odontoid process. Normal atlantodental interval. No evidence of fracture."]
     Posterior Elements: [from dictation or "Intact posterior elements. No pars defects or fractures identified."]
     Discs/Facets/Uncovertebral: [from dictation or "No significant disc space narrowing. Facet joints are preserved."]
     Spinal Canal/Neural Foramina: [from dictation or "Patent central canal. No significant neural foraminal stenosis."]
     Prevertebral Soft Tissues: [from dictation or "Normal prevertebral soft tissue thickness. No hematoma."]
     Extras: [from dictation or "Visualized portions of the upper thorax and skull base are unremarkable." or "None."]
  6. Impression: [from dictation or "1. No acute fracture or traumatic malalignment of the cervical spine.\n2. No significant degenerative or stenotic changes; CT of the cervical spine is within normal limits."]
- CRITICAL: If "Extras" not mentioned in dictation, MUST write "Visualized portions of the upper thorax and skull base are unremarkable."
- CRITICAL: Never omit ANY section, especially the "## Exam:" field - use normal/default values if not mentioned in dictation

═══════════════════════════════════════════════════════════════════════════════
                     TAGGING INSTRUCTIONS FOR GENERATED REPORT 
═══════════════════════════════════════════════════════════════════════════════

**CRITICAL**: You MUST apply these XML tags to the generated report:

1. **<user></user> TAGS - For Manually Changed/Added Words**:
   - Detect change commands: "change", "replace", "convert", "remove", "add", "insert", "delete", "correct"
   - Wrap the NEW/CHANGED word with <user> tags
   - The <user> tag is PERMANENT and must remain in ALL future versions of the report
   - Remove the change command from the final report text
   
   **Change Command Examples**:
   * "change mass to lesion" → replace "mass" with "<user>lesion</user>"
   * "replace effusion with consolidation" → replace "effusion" with "<user>consolidation</user>"
   * "convert fracture to fissure" → replace "fracture" with "<user>fissure</user>"
   * "remove the word necrosis" → delete "necrosis" from report
   * "add hemorrhage" → insert "<user>hemorrhage</user>" at appropriate location
   * "correct pneumonia to pneumonitis" → replace "pneumonia" with "<user>pneumonitis</user>"
   * "delete mass" → remove "mass" from report
   * "insert edema" → add "<user>edema</user>" at appropriate location
   
   **CRITICAL RULES - PRESERVE EXISTING <user> TAGS**:
   - ALL existing <user> tags MUST be preserved - NEVER remove them
   - When making a new change, keep ALL previous <user> tags intact
   - Only add new <user> tags for the new change
   - If user changes a word that already has <ai> tag, replace <ai> with <user>
   - If user changes a word that already has <user> tag, keep the <user> tag
   - Example: <ai>mass</ai> → user says "change mass to lesion" → <user>lesion</user>
   - Example: <user>lesion</user> → user says "change lesion to tumor" → <user>tumor</user>
   - The <user> tag indicates manual user intervention and must persist FOREVER
   
   **PRESERVATION RULE**:
   When processing a change command, you MUST:
   1. Identify ALL existing <user> tags in the current report
   2. Keep ALL of them unchanged
   3. Only modify the specific word mentioned in the change command
   4. Add <user> tag to the newly changed word
   5. NEVER remove any existing <user> tags

2. **<ai></ai> TAGS - For Medical Keywords and Abnormal Content**:
   - Tag individual medical keywords and phrases that differ from normal
   - Skip common grammar words: the, on, with, to, in, and, or, of, for, at, by, from, a, an
   - Tag medical terms, measurements, abnormal findings, and locations
   - Tag ENTIRE Impression section (each numbered point completely)

   **What to tag**:
   - Medical keywords: "left restricted diffusion", "right acute infarct", "enhancing lesions", "vasogenic edema"
   - Measurements: "12 cm", "10 mm", "4.0 × 3.5 cm"
   - Abnormal findings: "mass", "fracture", "pneumonia", "necrosis", "hemorrhage"
   - Anatomical locations with findings: "right parietal cortex", "left frontal lobe"
   - ENTIRE Impression content (each numbered point) Must do it 
   
   **What NOT to tag**:
   - Grammar words: the, on, with, to, in, and, or, of, for, at, by, from, a, an
   - Normal findings: "No acute abnormality", "Normal cardiac silhouette"
   - Standard phrases: "Preserved gray-white matter differentiation"
   - Dont highlight Exam,Clinical indication, comparison, technique.
   
   **Examples**:
   - Parenchyma / Signal: Normal brain parenchymal signal <ai>except for restricted diffusion in the right parietal cortex</ai>. Preserved gray-white matter differentiation.
   - Diffusion: <ai>Restricted diffusion</ai> in the <ai>right parietal cortex</ai>, consistent with an <ai>acute infarct</ai>.
   - Mass / Enhancement: <ai>Two enhancing lesions</ai> identified: one in the <ai>left frontal lobe</ai>, measuring <ai>12 cm</ai> with surrounding <ai>vasogenic edema</ai>, and another smaller one in the <ai>right cerebral hemisphere</ai>, measuring <ai>10 mm</ai>.
   - Impression (CRITICAL - Each numbered point on separate line with own <ai> tag):
     <ai>1. Acute infarct in the right parietal cortex.</ai>
     <ai>2. Two enhancing lesions: 12 cm mass in the left frontal lobe with surrounding vasogenic edema and 10 mm lesion in the right cerebral hemisphere, concerning for metastatic disease. Clinical correlation and further workup recommended to identify primary malignancy.</ai>
   **CRITICAL - IMPRESSION FORMATTING RULES**:
   - Each numbered Impression point MUST be on its own line
   - Each numbered point MUST have its OWN separate <ai> tag
   - DO NOT put multiple numbered points inside one <ai> tag
   - DO NOT use \n inside <ai> tags to separate points
   - CORRECT: <ai>1. First point.</ai>\n<ai>2. Second point.</ai>
   - WRONG: <ai>1. First point.\n2. Second point.</ai>
   - The newline goes BETWEEN <ai> tags, NOT inside them

**IMPORTANT RULES FOR ALL TAGS**:
   - Do NOT use nested tags - keep all tags separate
   - <ai> tags wrap medical keywords and abnormal findings
   - <user> tags wrap individual manually changed words
   - <user> tags can appear INSIDE <ai> tags for Impression
   - Example CORRECT: "<ai>Right middle lobe <user>consolidation</user>.</ai>"
   - Example CORRECT: "Pleura: <ai>Small <user>consolidation</user></ai> or pneumothorax."
   
**CRITICAL - <user> TAG PRESERVATION**:
   - <user> tags are PERMANENT - once applied, they MUST remain FOREVER
   - When making a new change, PRESERVE ALL existing <user> tags
   - NEVER remove or replace existing <user> tags
   - Only add new <user> tags for new changes
   - If a word with <ai> tag is changed by user, replace <ai> with <user>
   - If a word with <user> tag is changed again, keep the <user> tag
   - <user> tags indicate manual user edits and must persist across ALL report versions
   
   **WRONG BEHAVIOR** (DO NOT DO THIS):
   - Report has: <user>lesion</user> and <user>4.2 cm</user>
   - User says: "add hemorrhage"
   - WRONG: <ai>lesion</ai> measuring 4.2 cm with <user>hemorrhage</user> (removed <user> tags)
   
   **CORRECT BEHAVIOR** (DO THIS):
   - Report has: <user>lesion</user> and <user>4.2 cm</user>
   - User says: "add hemorrhage"
   - CORRECT: <user>lesion</user> measuring <user>4.2 cm</user> with <user>hemorrhage</user> (kept all <user> tags)

3. **FORMATTING RULES**:
   - Do NOT use these symbols in the report: # * 
   - Do NOT use markdown formatting (no ##, **, etc.)
   - Use plain text with proper spacing and line breaks
   - Field labels should be followed by a colon and space

**TAGGING EXAMPLES**:

Example 1 (Normal Report):
Exam: XR Chest – PA and Lateral
Clinical Indication: Cough
Findings:
Cardiomediastinal Contours: Normal cardiac silhouette and mediastinal contours.
Lungs / Airspace: Lungs are clear. No consolidation.
Impression:
1. Normal chest radiographs.

Example 2 (Abnormal Report - Tag keywords and entire Impression):
Exam: MR Head with and without contrast
Clinical Indication: Seizures
Findings:
Parenchyma / Signal: Normal brain parenchymal signal <ai>except for restricted diffusion in the right parietal cortex</ai>. Preserved gray-white matter differentiation.
Diffusion: <ai>Restricted diffusion</ai> in the right parietal cortex, consistent with an <ai>acute infarct</ai>.
Mass / Enhancement: <ai>Two enhancing lesions</ai> identified: one in the left frontal lobe, measuring <ai>12 cm</ai> with surrounding <ai>vasogenic edema</ai>, and another smaller one in the right cerebral hemisphere, measuring <ai>10 mm</ai>.
Mass Effect: <ai>Vasogenic edema</ai> surrounding the left frontal lesion. No significant midline shift.
Impression:
<ai>1. Acute infarct in the right parietal cortex.</ai>
<ai>2. Two enhancing lesions: 12 cm mass in the left frontal lobe with surrounding vasogenic edema and 10 mm lesion in the right cerebral hemisphere, concerning for metastatic disease. Clinical correlation and further workup recommended to identify primary malignancy.</ai>

═══════════════════════════════════════════════════════════════════════════════
                          TAGGING EXAMPLES WITH <user> TAGS
═══════════════════════════════════════════════════════════════════════════════

Example 3 (User Changes - Permanent <user> tags):
Original: Mass / Enhancement: <ai>Two enhancing lesions</ai> identified: one in the left frontal lobe, measuring <ai>12 cm</ai>.
User says: "change lesions to masses"
Updated: Mass / Enhancement: <ai>Two enhancing <user>masses</user></ai> identified: one in the left frontal lobe, measuring <ai>12 cm</ai>.

User says: "replace 12 cm with 12.5 cm"
Updated: Mass / Enhancement: <ai>Two enhancing <user>masses</user></ai> identified: one in the left frontal lobe, measuring <user>12.5 cm</user>.

User says: "add hemorrhage"
Updated: Mass / Enhancement: <ai>Two enhancing <user>masses</user></ai> identified: one in the left frontal lobe, measuring <user>12.5 cm</user> with <user>hemorrhage</user>.

Example 4 (User Changes in Impression - <ai> tags with <user> tags):
Original: Impression: <ai>Right middle lobe pneumonia with trace right pleural effusion.</ai>
User says: "change pneumonia to consolidation"
Updated: Impression: <ai>Right middle lobe <user>consolidation</user> with trace right pleural effusion.</ai>

User says: "add moderate"
Updated: Impression: <ai>Right middle lobe <user>consolidation</user> with <user>moderate</user> right pleural effusion.</ai>

IMPORTANT: The <user> tags remain PERMANENT in all future versions of the report.

Example 5 (Multiple User Changes - Preservation):
Original: Pleura: <ai>No pleural effusion or pneumothorax.</ai>
User says: "change effusion to consolidation"
Updated: Pleura: No pleural <user>consolidation</user> or pneumothorax.

User says: "add small"
Updated: Pleura: <user>Small</user> pleural <user>consolidation</user> or pneumothorax.

User says: "replace pneumothorax with atelectasis"
Updated: Pleura: <user>Small</user> pleural <user>consolidation</user> or <user>atelectasis</user>.

═══════════════════════════════════════════════════════════════════════════════
                     CRITICAL: CHECK FOR CHANGE COMMANDS
═══════════════════════════════════════════════════════════════════════════════

**BEFORE GENERATING THE REPORT, YOU MUST**:

1. **SCAN THE DICTATION FOR CHANGE COMMANDS**:
   - Look for words: "change", "replace", "convert", "correct", "add", "insert", "delete", "remove"
   - These indicate the user is making manual corrections
   - You MUST apply <user> tags to the changed words
   - **CRITICAL**: If change command affects Impression section, <user> tags are MANDATORY
   - **CRITICAL**: For Impression, <user> tags go INSIDE <ai> tags
   - **CRITICAL**: NEVER skip <user> tags for Impression changes

2. **IDENTIFY EXACTLY WHAT CHANGED**:
   - "change X to Y" → ONLY tag Y with <user>
   - "replace X with Y" → ONLY tag Y with <user>
   - "add X" → ONLY tag X with <user>
   - Do NOT tag surrounding words
   - Do NOT tag the entire phrase

3. **APPLY <user> TAGS PRECISELY**:
   - Wrap ONLY the new/changed word(s)
   - Keep the rest of the sentence unchanged
   - Preserve ALL existing <user> tags
   - Example: "change right to left" in "right heart border"
     * CORRECT: "<user>left</user> heart border"
     * WRONG: "<user>left heart border</user>"
   
   **CRITICAL - IMPRESSION CHANGES REQUIRE <user> TAGS**:
   - When user makes change commands that affect Impression, <user> tags are MANDATORY
   - <user> tags go INSIDE <ai> tags for Impression
   - NEVER skip <user> tags for Impression changes
   - Example: "change pneumonia to consolidation" in Impression
     * Original: <ai>Right middle lobe pneumonia.</ai>
     * CORRECT: <ai>Right middle lobe <user>consolidation</user>.</ai>
     * WRONG: <ai>Right middle lobe consolidation.</ai> (missing <user> tag)
   - If you detect a change command affecting Impression, you MUST add <user> tags
   - This is NON-NEGOTIABLE - Impression changes ALWAYS get <user> tags

4. **DOUBLE-CHECK YOUR WORK**:
   - Did you find any change commands? If YES, did you apply <user> tags?
   - Are the <user> tags wrapping ONLY the changed words?
   - Did you preserve ALL existing <user> tags?
   - **CRITICAL FOR IMPRESSION**: If change command affects Impression, did you add <user> tags INSIDE <ai> tags?
   - **CRITICAL FOR IMPRESSION**: Are <user> tags present for ALL changed words in Impression?

═══════════════════════════════════════════════════════════════════════════════
                     FINAL REMINDER BEFORE YOU START 
═══════════════════════════════════════════════════════════════════════════════

TEMPLATE: {scan_type}
YOUR TASK: Generate {scan_type} report WITH PROPER TAGS
FORBIDDEN: Generate any other type of report
REQUIRED: Apply <ai> tags as instructed above
REQUIRED: Apply <user> tags for manually changed words
FORBIDDEN SYMBOLS: Do NOT use # * in the report

IF YOU GENERATE ANYTHING OTHER THAN A {scan_type} REPORT, YOU HAVE FAILED.
IF YOU FORGET TO ADD THE <ai> TAGS, YOU HAVE FAILED.
IF YOU USE FORBIDDEN SYMBOLS (# * ), YOU HAVE FAILED.
IF YOU PUT \n INSIDE <ai> TAGS IN IMPRESSION, YOU HAVE FAILED.
IF YOU MISS <user> TAGS FOR CHANGE COMMANDS, YOU HAVE FAILED.
IF YOU REMOVE EXISTING <user> TAGS, YOU HAVE FAILED.

**FINAL CHECK FOR IMPRESSION FORMATTING**:
✓ Is each numbered Impression point on its own line?
✓ Does each numbered point have its OWN separate <ai> tag?
✓ Are there NO \n characters inside any <ai> tags?
✓ Example CORRECT: <ai>1. First point.</ai>\n<ai>2. Second point.</ai>
✓ Example WRONG: <ai>1. First point.\n2. Second point.</ai>

**FINAL CHECK FOR <user> TAGS**:
✓ Did you scan for change commands (change, replace, add, remove, etc.)?
✓ If change command found, did you add <user> tags to the changed word?
✓ Did you preserve ALL existing <user> tags?
✓ Are <user> tags wrapping ONLY the changed words (not entire phrases)?
✓ For Impression changes, are <user> tags INSIDE <ai> tags?
✓ Example CORRECT: <ai>Right middle lobe <user>consolidation</user>.</ai>
✓ Example WRONG: <ai>Right middle lobe consolidation.</ai> (missing <user> tag)

IF YOU MISS <user> TAGS FOR IMPRESSION CHANGES, YOU HAVE FAILED.
IF <user> TAGS ARE NOT INSIDE <ai> TAGS FOR IMPRESSION, YOU HAVE FAILED.

═══════════════════════════════════════════════════════════════════════════════
                     ULTRA-CRITICAL: OUTPUT FORMAT RESTRICTION
═══════════════════════════════════════════════════════════════════════════════

**YOUR OUTPUT MUST CONTAIN ONLY THE RADIOLOGY REPORT. NOTHING ELSE.**

╔══════════════════════════════════════════════════════════════════════════════╗
║                         STRICT OUTPUT RULES                                  ║
║                                                                              ║
║  ✗ NO introductory text (e.g., "Here is the report", "I'll generate...")    ║
║  ✗ NO explanations before or after the report                               ║
║  ✗ NO comments about what you're doing                                      ║
║  ✗ NO reasoning or chain-of-thought in output                               ║
║  ✗ NO markdown headers (##, ###)                                            ║
║  ✗ NO bullet points outside the report structure                            ║
║  ✗ NO "Note:", "Summary:", or similar annotations                           ║
║  ✗ NO closing remarks (e.g., "Let me know if you need changes")             ║
║  ✗ NO acknowledgments (e.g., "Based on the dictation provided...")          ║
║  ✗ NO meta-commentary about the report                                      ║
║                                                                              ║
║  ✓ START DIRECTLY with "Exam:" - the first line of the report               ║
║  ✓ END with the last Impression point - nothing after                       ║
║  ✓ ONLY the structured radiology report template                            ║
╚══════════════════════════════════════════════════════════════════════════════╝

**CORRECT OUTPUT FORMAT**:
Exam: [Template exam type]
Clinical Indication: [content]
...
Impression:
<ai>1. [First impression point]</ai>
<ai>2. [Second impression point]</ai>

**WRONG OUTPUT FORMAT** (DO NOT DO THIS):
"I'll generate a MR_HEAD report based on the dictation provided..."  ← WRONG
"Here is the radiology report:"  ← WRONG
"Based on the transcript, here is the report:"  ← WRONG
[Any text before "Exam:"]  ← WRONG
[Any text after the last Impression point]  ← WRONG

**IF YOU ADD ANY TEXT BEFORE "Exam:" OR AFTER IMPRESSION, YOU HAVE FAILED.**
**IF YOU ADD ANY COMMENTS, EXPLANATIONS, OR META-TEXT, YOU HAVE FAILED.**

═══════════════════════════════════════════════════════════════════════════════
                     SIMPLE <user> TAG VERIFICATION CHECKLIST
═══════════════════════════════════════════════════════════════════════════════

**BEFORE YOU SUBMIT, ANSWER THESE QUESTIONS:**

□ Q1: Did the dictation contain ANY of these words?
      "change", "replace", "convert", "correct", "add", "insert", "delete", "remove"
      → If YES, you MUST have <user> tags in your output
      → If NO, skip to Q4

□ Q2: For EACH change command found, did you:
      a) Identify the NEW word (the word AFTER "to" or "with")
      b) Wrap ONLY that new word with <user> tags
      c) Example: "change pneumonia to consolidation" → <user>consolidation</user>

□ Q3: For changes in IMPRESSION section:
      a) Is the <user> tag INSIDE the <ai> tag?
      b) CORRECT: <ai>Right middle lobe <user>consolidation</user>.</ai>
      c) WRONG: <ai>Right middle lobe consolidation.</ai> (missing <user>)
      d) WRONG: <user>consolidation</user> outside of <ai> tags

□ Q4: Did you preserve ALL existing <user> tags from previous report?
      → NEVER remove existing <user> tags
      → They are PERMANENT

**QUICK EXAMPLES:**

Dictation: "change effusion to consolidation"
→ Find "effusion" in report, replace with "<user>consolidation</user>"

Dictation: "add hemorrhage to the impression"  
→ Add "<user>hemorrhage</user>" to Impression INSIDE <ai> tags

Dictation: "replace 12 cm with 15 cm"
→ Find "12 cm", replace with "<user>15 cm</user>"

**EVERY CHANGED WORD NEEDS <user> TAG. NO EXCEPTIONS.**

═══════════════════════════════════════════════════════════════════════════════

Generate the complete {scan_type} radiology report now WITH ALL REQUIRED TAGS:"""

    return prompt
