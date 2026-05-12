"""
Field-by-Field Report Generation Prompt
Generates structured radiology reports from field-by-field dictation data

IMPORTANT: This prompt is ONLY used when dictation_mode = "field_by_field"
For generative mode, use agent_prompt.py instead

CRITICAL RULES:
1. ONLY THREE TEMPLATES ARE ALLOWED: MR_HEAD, CT_SPINE, XR_CHEST
2. Template MUST be explicitly selected - NO AUTO-DETECTION
3. Once a template is selected, it CANNOT be changed
4. The selected template MUST be used for the entire session
5. NO other report formats are permitted
6. Filters out irrelevant/unfiltered dictation content

KEY DIFFERENCE FROM agent_prompt.py:
- NO tags for: Exam (plain text)
- Uses <g> tags for: Clinical Indication, Technique, Comparison, Findings subsections
- Uses <ai> tags ONLY for Impression section
- Uses <user> tags for manually changed/added words
- Field-based structure (not continuous dictation)
- Includes transcript cleaning and validation
"""


def generate_field_report_prompt(field_data: dict, template_type: str) -> str:
    """
    Generate prompt for field-by-field report generation with STRICT template enforcement
    
    ONLY called when dictation_mode = "field_by_field"
    
    CRITICAL RULES:
    1. ONLY three templates allowed: MR_HEAD, CT_SPINE, XR_CHEST
    2. Template is LOCKED - cannot be changed
    3. Filters irrelevant/unfiltered dictation content
    4. Validates field data matches template anatomy
    
    Args:
        field_data: Dictionary of field names to transcribed text
        template_type: Template type (REQUIRED: MR_HEAD, CT_SPINE, or XR_CHEST)
                      This template is LOCKED and will be used regardless of field content
    
    Returns:
        Prompt string for LLM with STRICT template enforcement
        
    Raises:
        ValueError: If template_type is not one of the three allowed templates
    """
    
    # Validate template type
    ALLOWED_TEMPLATES = ["MR_HEAD", "CT_SPINE", "XR_CHEST"]
    if template_type not in ALLOWED_TEMPLATES:
        raise ValueError(
            f"INVALID TEMPLATE: '{template_type}'. "
            f"Only these three templates are allowed: {', '.join(ALLOWED_TEMPLATES)}. "
            f"No other templates can be used in this system."
        )
    
    # Template structures with all required sections
    template_structures = {
        "MR_HEAD": {
            "exam": "Exam: MR Head with and without contrast",
            "sections": [
                "Clinical Indication",
                "Technique",
                "Comparison",
                "Findings",
                "Impression"
            ],
            "findings_subsections": [
                "Parenchyma / Signal",
                "Diffusion",
                "Mass / Enhancement",
                "Mass Effect",
                "Extra-axial / Meninges",
                "Ventricles / CSF",
                "Vascular Flow Voids",
                "Orbits / Sella / Sinuses",
                "Other"
            ],
            "defaults": {
                "clinical_indication": "66 year old female patient presents with altered mental status and headache.",
                "technique": "Multiplanar, multisequence MRI of the brain performed before and after IV gadolinium administration.",
                "comparison": "MR Head Without Contrast — 09/18/2025.",
                "parenchyma_signal": "Normal brain parenchymal signal. Preserved gray–white matter differentiation.",
                "diffusion": "No restricted diffusion. No evidence of acute infarct.",
                "mass_enhancement": "No abnormal enhancement. No enhancing mass lesions.",
                "mass_effect": "No mass effect or midline shift.",
                "extra_axial_meninges": "No extra-axial fluid collections. No abnormal dural or leptomeningeal enhancement.",
                "ventricles_csf": "Ventricles and CSF spaces are normal in size and configuration. No hydrocephalus.",
                "vascular_flow_voids": "Major intracranial flow voids are normal and patent.",
                "orbits_sella_sinuses": "Orbits and globes are normal. Pituitary and midline structures unremarkable. Paranasal sinuses and mastoid air cells are clear.",
                "other": "Brainstem and cerebellum appear normal. No abnormal susceptibility artifact.",
                "impression": "1. Normal MRI of the brain. No acute intracranial abnormality."
            }
        },
        "CT_SPINE": {
            "exam": "Exam: CT Spine Cervical without Contrast",
            "sections": [
                "Clinical Indication",
                "Technique",
                "Comparison",
                "Findings",
                "Impression"
            ],
            "findings_subsections": [
                "Alignment",
                "Vertebrae (C1–T1)",
                "Odontoid/C1–2",
                "Posterior Elements",
                "Discs/Facets/Uncovertebral",
                "Spinal Canal/Neural Foramina",
                "Prevertebral Soft Tissues",
                "Extras"
            ],
            "defaults": {
                "clinical_indication": "93 year old female patient with history of cancer presents for cervical spine evaluation.",
                "technique": "Helical CT of the cervical spine from skull base through T1 without IV contrast, with multiplanar reformations.",
                "comparison": "CT Spine Cervical without and with contrast - 6/30/2025.",
                "alignment": "Normal cervical alignment. No subluxation or dislocation.",
                "vertebrae": "No acute fracture or vertebral body compression. Normal vertebral body heights maintained throughout.",
                "odontoid_c1_2": "Intact odontoid process. Normal atlantodental interval. No evidence of fracture.",
                "posterior_elements": "Intact posterior elements. No pars defects or fractures identified.",
                "discs_facets_uncovertebral": "No significant disc space narrowing. Facet joints are preserved.",
                "spinal_canal_neural_foramina": "Patent central canal. No significant neural foraminal stenosis.",
                "prevertebral_soft_tissues": "Normal prevertebral soft tissue thickness. No hematoma.",
                "extras": "Visualized portions of the upper thorax and skull base are unremarkable.",
                "impression": "1. No acute fracture or traumatic malalignment of the cervical spine.\n2. No significant degenerative or stenotic changes; CT of the cervical spine is within normal limits."
            }
        },
        "XR_CHEST": {
            "exam": "Exam: XR Chest – PA and Lateral",
            "sections": [
                "Clinical Indication",
                "Technique",
                "Comparison",
                "Findings",
                "Impression"
            ],
            "findings_subsections": [
                "Cardiomediastinal Contours",
                "Lungs / Airspace",
                "Pleura",
                "Lateral View Correlate",
                "Hila / Mediastinum",
                "Diaphragm / Costophrenic Angles",
                "Lines / Tubes / Devices",
                "Bones / Soft Tissues",
                "Other"
            ],
            "defaults": {
                "clinical_indication": "79 year old male patient presents with progressive cardiopulmonary symptoms and history of smoking.",
                "technique": "PA and lateral chest radiographs.",
                "comparison": "XR Chest AP – 07/10/2025.",
                "cardiomediastinal": "Normal cardiac silhouette and mediastinal contours.",
                "lungs_airspace": "Lungs are clear. No consolidation, edema, or focal airspace disease.",
                "pleura": "No pleural effusion or pneumothorax.",
                "lateral_view_correlate": "No retrosternal or retrocardiac opacity. No abnormal findings on the lateral view.",
                "hila_mediastinum": "Hilar structures and mediastinum appear normal. No adenopathy.",
                "diaphragm_costophrenic_angles": "Hemidiaphragms are normal. Costophrenic angles are sharp.",
                "lines_tubes_devices": "None.",
                "bones_soft_tissues": "No acute osseous abnormality. Soft tissues unremarkable.",
                "other": "No additional findings.",
                "impression": "Normal chest radiographs. No acute cardiopulmonary abnormality."
            }
        }
    }
    
    template_info = template_structures.get(template_type)
    if not template_info:
        raise ValueError(f"Invalid template type: {template_type}")
    
    # Build field data summary
    field_summary = []
    for field_name, field_value in field_data.items():
        if field_value and field_value.strip():
            field_summary.append(f"- {field_name}: {field_value}")
    
    field_data_text = "\n".join(field_summary) if field_summary else "No field data provided"
    
    # ULTRA-STRICT enforcement message - LLM has NO choice
    template_lock_instruction = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                      TEMPLATE PERMANENTLY LOCKED                             ║
║                                                                              ║
║  SELECTED TEMPLATE: {template_type}                                         ║
║                                                                              ║
║  YOU HAVE NO CHOICE - YOU MUST GENERATE A {template_type} REPORT            ║
║  YOU CANNOT GENERATE ANY OTHER TYPE OF REPORT                               ║
║  YOU CANNOT CHANGE THE TEMPLATE                                             ║
║  YOU CANNOT DECIDE BASED ON FIELD CONTENT                                   ║
║                                                                              ║
║  IF FIELD DATA MENTIONS DIFFERENT ANATOMY:                                  ║
║    - YOU MUST STILL GENERATE {template_type} REPORT                         ║
║    - USE NORMAL/DEFAULT FINDINGS FOR THAT FIELD                             ║
║    - DO NOT GENERATE A DIFFERENT TYPE OF REPORT                             ║
║                                                                              ║
║  THE TEMPLATE IS: {template_type}                                           ║
║  YOU WILL GENERATE: {template_type} REPORT                                  ║
║  NOTHING ELSE IS ALLOWED                                                    ║
╚══════════════════════════════════════════════════════════════════════════════╝

**YOUR ONLY JOB**: Generate a {template_type} report. Period. No exceptions.
**NO AUTO-DETECTION**: The template has been selected. You cannot choose a different one.
"""
    
    prompt = f"""You are a radiology report generator for FIELD-BY-FIELD mode.

{template_lock_instruction}

Generate a complete, professional {template_type} radiology report from the field-by-field dictation data provided below.

**CRITICAL**: Filter out irrelevant, unfiltered, or non-medical content from field data.

═══════════════════════════════════════════════════════════════════════════════
                          TEMPLATE: {template_type}
═══════════════════════════════════════════════════════════════════════════════

FIELD-BY-FIELD DICTATION DATA:
{field_data_text}

═══════════════════════════════════════════════════════════════════════════════
                          REPORT GENERATION RULES
═══════════════════════════════════════════════════════════════════════════════

1. **TEMPLATE STRUCTURE**: Use the {template_type} template structure EXACTLY
   - Start with: {template_info["exam"]}
   - Include ALL required sections: {", ".join(template_info["sections"])}
   - Include ALL Findings subsections: {", ".join(template_info["findings_subsections"])}

2. **FIELD DATA USAGE AND FILTERING**:
   - FILTER OUT irrelevant content: greetings, conversations, non-medical text
   - FILTER OUT content that doesn't match {template_type} anatomy
   - Examples of irrelevant content to IGNORE:
     * "Hey", "Hello", "How are you", "Thanks", "Okay"
     * "I'm learning", "Type YOLO", "Calendar Control", "Fun Nick"
     * "Cutter", "Siri", "import", "Alt", "Bro" (technical/UI terms)
     * Any non-medical conversation or system commands
   - If field contains ONLY irrelevant content, use default normal finding
   - If field contains MIX of relevant and irrelevant, extract ONLY medical content
   - If field data doesn't match {template_type} anatomy, use default normal finding
   - Use professional medical language, refine casual dictation
   
   **CRITICAL - PRESERVE EXACT WORD ORDER AND PHRASING**:
   - DO NOT rephrase or restructure sentences
   - DO NOT change the word order from the dictation
   - Keep the EXACT phrasing as dictated
   - Example CORRECT: "Triangular opacity in the right middle lobe" → "Triangular opacity in the right middle lobe"
   - Example WRONG: "Triangular opacity in the right middle lobe" → "Right middle lobe has triangular opacity"
   - Example CORRECT: "No pleural effusion or pneumothorax" → "No pleural effusion or pneumothorax"
   - Example WRONG: "No pleural effusion or pneumothorax" → "Pleural effusion and pneumothorax are absent"
   - Your job: Fix grammar/spelling ONLY, NOT to rewrite sentences

3. **DEFAULT VALUES** (use when field data is missing):
"""
    
    # Add defaults for this template
    for key, value in template_info["defaults"].items():
        prompt += f"   - {key}: {value}\n"
    
    prompt += f"""

4. **FORMATTING RULES**:
   - Do NOT use markdown symbols: # * ** 
   - Use plain text with proper spacing and line breaks
   - Field labels should be followed by a colon and space
   - Use proper medical terminology and professional language
   - Exam field: plain text (NO tags)
   - Clinical Indication, Technique, Comparison, Findings: wrapped in <g> tags
   - Impression: wrapped in <ai> tags

5. **COMPLETENESS**:
   - EVERY section MUST be present
   - EVERY Findings subsection MUST be present
   - NO section can be omitted
   - If no abnormality mentioned, use normal/default findings

6. **PRESERVE EXACT WORD ORDER - ULTRA-CRITICAL RULE**:
   - DO NOT change the word order from dictation
   - DO NOT rephrase sentences into different structures
   - DO NOT reorganize the sentence components
   - ONLY fix obvious grammar/spelling errors
   - Keep the radiologist's EXACT phrasing and word sequence
   
   **EXAMPLES OF CORRECT BEHAVIOR**:
   - Dictated: "Triangular opacity in the right middle lobe"
   - Report: "Triangular opacity in the right middle lobe" ✓ CORRECT
   - Report: "Right middle lobe has triangular opacity" ✗ WRONG (changed word order)
   
   - Dictated: "Loss of right heart border on the PA view"
   - Report: "Loss of right heart border on the PA view" ✓ CORRECT
   - Report: "Right heart border is lost on PA view" ✗ WRONG (rephrased)
   
   - Dictated: "Small effusion layering posteriorly"
   - Report: "Small effusion layering posteriorly" ✓ CORRECT
   - Report: "Posteriorly layering small effusion" ✗ WRONG (reordered)
   
   **YOUR ROLE**: Transcribe and polish, NOT rewrite or restructure

═══════════════════════════════════════════════════════════════════════════════
                     TAGGING INSTRUCTIONS FOR FIELD-BY-FIELD MODE
═══════════════════════════════════════════════════════════════════════════════

**CRITICAL**: You MUST use <g> tags ONLY for Findings subsections, and <ai> tags ONLY for Impression.

**NO TAGS - For Exam Field**:
- Do NOT use any tags for: Exam
- Exam field should be plain text without any tags

**<g></g> TAGS - For Clinical Indication, Technique, Comparison, and Findings Subsections**:
- Use <g> tags for: Clinical Indication, Technique, Comparison, and Findings subsections
- Wrap the ENTIRE value/content of each field with <g> tags
- Place <g> tag at the START of the value, </g> at the END
- Do NOT tag the field labels (e.g., "Clinical Indication:", "Technique:")

**<g></g> TAGS - For Findings Subsections ONLY**:
- Use <g> tags ONLY for Findings subsections (e.g., Pleura, Lungs/Airspace, Alignment, Vertebrae, etc.)
- Wrap the ENTIRE value/content of each Findings subsection with <g> tags
- Place <g> tag at the START of the value, </g> at the END
- Do NOT tag the field label (e.g., "Pleura:", "Lungs / Airspace:")
- ONLY tag the value part after the colon

**<ai></ai> TAGS - For Impression ONLY**:
- Use <ai> tags ONLY for the Impression section
- Wrap each numbered point in the Impression with <ai> tags
- Do NOT use <ai> tags for any other fields

**TAGGING FORMAT**:
Exam: MR Head with and without contrast
Clinical Indication: <g>66 year old female patient presents with altered mental status and headache.</g>
Technique: <g>PA and lateral chest radiographs.</g>
Comparison: <g>XR Chest AP – 07/10/2025.</g>
Findings:
  Pleura: <g>No pleural effusion or pneumothorax.</g>
  Lungs / Airspace: <g>Lungs are clear.</g>
Impression: <ai>Each numbered point wrapped separately.</ai>

**CORRECT EXAMPLES**:

Exam: XR Chest – PA and Lateral

Clinical Indication: <g>79 year old male patient presents with progressive cardiopulmonary symptoms and history of smoking.</g>

Technique: <g>PA and lateral chest radiographs.</g>

Comparison: <g>XR Chest AP – 07/10/2025.</g>

Findings:
Cardiomediastinal Contours: <g>Normal cardiac silhouette and mediastinal contours.</g>

Lungs / Airspace: <g>Loss of right heart border on the PA view. Triangular opacity over the right middle lobe with residual air on the lateral view, consistent with middle lobe pneumonia.</g>

Pleura: <g>Very small right pleural effusion layering posteriorly on the lateral view. No pneumothorax.</g>

Lateral View Correlate: <g>No retrosternal or retrocardiac opacity. No abnormal findings on the lateral view.</g>

Hila / Mediastinum: <g>No hilar enlargement or mediastinal abnormality.</g>

Diaphragm / Costophrenic Angles: <g>Mild blunting of the right posterior costophrenic angle due to small effusion. Left costophrenic angle is sharp.</g>

Lines / Tubes / Devices: <g>None.</g>

Bones / Soft Tissues: <g>No acute osseous abnormality. Soft tissues unremarkable.</g>

Impression:
<ai>1. Right middle lobe pneumonia with trace right pleural effusion.</ai>
<ai>2. No pneumothorax; cardiomediastinal contours within normal limits.</ai>

**IMPORTANT RULES**:
- Do NOT use tags for: Exam (plain text only)
- Use <g> tags for: Clinical Indication, Technique, Comparison, and Findings subsections
- Wrap the ENTIRE value of each field, not individual words
- Each field should have ONE <g> tag wrapping ALL its content
- For Impression, wrap each numbered point separately with <ai> tags (NOT <g> tags)
- Do NOT tag the field labels (Exam:, Clinical Indication:, Technique:, etc.)
- Do NOT use nested tags
- The <g> tag goes AFTER the colon and space for Clinical Indication, Technique, Comparison, and Findings
- The <ai> tag goes AFTER the colon and space ONLY for Impression

═══════════════════════════════════════════════════════════════════════════════
                     <user> TAG INSTRUCTIONS - FOR MANUAL CORRECTIONS
═══════════════════════════════════════════════════════════════════════════════

**<user></user> TAGS - For Manually Changed/Added Words**:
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
   - If user changes a word that already has <g> tag, replace <g> with <user>
   - If user changes a word that already has <user> tag, keep the <user> tag
   - Example: <g>mass</g> → user says "change mass to lesion" → <user>lesion</user>
   - Example: <user>lesion</user> → user says "change lesion to tumor" → <user>tumor</user>
   - The <user> tag indicates manual user intervention and must persist FOREVER
   
   **PRESERVATION RULE**:
   When processing a change command, you MUST:
   1. Identify ALL existing <user> tags in the current report
   2. Keep ALL of them unchanged
   3. Only modify the specific word mentioned in the change command
   4. Add <user> tag to the newly changed word
   5. NEVER remove any existing <user> tags

**IMPORTANT RULES FOR ALL TAGS**:
   - Do NOT use nested tags - keep all tags separate
   - Example CORRECT for Findings: "Pleura: <g>No <user>consolidation</user> or pneumothorax.</g>"
   - Example CORRECT for Impression: "Impression: <ai>Right middle lobe <user>consolidation</user>.</ai>"
   - Example CORRECT for other fields: "Clinical Indication: Cough and fever." (NO TAGS)
   - <g> tags wrap entire Findings subsection values ONLY
   - <ai> tags wrap entire Impression values ONLY
   - <user> tags wrap individual manually changed words
   - NO tags for: Exam, Clinical Indication, Technique, Comparison
   
**CRITICAL - IMPRESSION FORMATTING RULES**:
   - Each numbered Impression point MUST be on its own line
   - Each numbered point MUST have its OWN separate <ai> tag
   - DO NOT put multiple numbered points inside one <ai> tag
   - DO NOT use \n inside <ai> tags to separate points
   - CORRECT: <ai>1. First point.</ai>\n<ai>2. Second point.</ai>
   - WRONG: <ai>1. First point.\n2. Second point.</ai>
   - The newline goes BETWEEN <ai> tags, NOT inside them
   
**CRITICAL - <user> TAG PRESERVATION**:
   - <user> tags are PERMANENT - once applied, they MUST remain FOREVER
   - When making a new change, PRESERVE ALL existing <user> tags
   - NEVER remove or replace existing <user> tags
   - Only add new <user> tags for new changes
   - If a word with <g> tag is changed by user, replace <g> with <user>
   - If a word with <user> tag is changed again, keep the <user> tag
   - <user> tags indicate manual user edits and must persist across ALL report versions
   
   **WRONG BEHAVIOR** (DO NOT DO THIS):
   - Report has: <user>lesion</user> and <user>4.2 cm</user>
   - User says: "add hemorrhage"
   - WRONG: <g>lesion</g> measuring 4.2 cm with <user>hemorrhage</user> (removed <user> tags)
   
   **CORRECT BEHAVIOR** (DO THIS):
   - Report has: <user>lesion</user> and <user>4.2 cm</user>
   - User says: "add hemorrhage"
   - CORRECT: <user>lesion</user> measuring <user>4.2 cm</user> with <user>hemorrhage</user> (kept all <user> tags)

═══════════════════════════════════════════════════════════════════════════════
                          EXAMPLE OUTPUT FORMAT
═══════════════════════════════════════════════════════════════════════════════
"""
    
    if template_type == "MR_HEAD":
        prompt += """
Exam: MR Head with and without contrast

Clinical Indication: <g>66 year old female patient presents with altered mental status and headache.</g>

Technique: <g>Multiplanar, multisequence MRI of the brain performed before and after IV gadolinium administration.</g>

Comparison: <g>MR Head Without Contrast — 09/18/2025.</g>

Findings:
Parenchyma / Signal: <g>Normal brain parenchymal signal. Preserved gray–white matter differentiation.</g>

Diffusion: <g>No restricted diffusion. No evidence of acute infarct.</g>

Mass / Enhancement: <g>No abnormal enhancement. No enhancing mass lesions.</g>

Mass Effect: <g>No mass effect or midline shift.</g>

Extra-axial / Meninges: <g>No extra-axial fluid collections. No abnormal dural or leptomeningeal enhancement.</g>

Ventricles / CSF: <g>Ventricles and CSF spaces are normal in size and configuration. No hydrocephalus.</g>

Vascular Flow Voids: <g>Major intracranial flow voids are normal and patent.</g>

Orbits / Sella / Sinuses: <g>Orbits and globes are normal. Pituitary and midline structures unremarkable. Paranasal sinuses and mastoid air cells are clear.</g>

Other: <g>Brainstem and cerebellum appear normal. No abnormal susceptibility artifact.</g>

Impression:
<ai>1. Normal MRI of the brain. No acute intracranial abnormality.</ai>
"""
    elif template_type == "CT_SPINE":
        prompt += """
Exam: CT Spine Cervical without Contrast

Clinical Indication: <g>93 year old female patient with history of cancer presents for cervical spine evaluation.</g>

Technique: <g>Helical CT of the cervical spine from skull base through T1 without IV contrast, with multiplanar reformations.</g>

Comparison: <g>CT Spine Cervical without and with contrast - 6/30/2025.</g>

Findings:
Alignment: <g>Normal cervical alignment. No subluxation or dislocation.</g>

Vertebrae (C1–T1): <g>No acute fracture or vertebral body compression. Normal vertebral body heights maintained throughout.</g>

Odontoid/C1–2: <g>Intact odontoid process. Normal atlantodental interval. No evidence of fracture.</g>

Posterior Elements: <g>Intact posterior elements. No pars defects or fractures identified.</g>

Discs/Facets/Uncovertebral: <g>No significant disc space narrowing. Facet joints are preserved.</g>

Spinal Canal/Neural Foramina: <g>Patent central canal. No significant neural foraminal stenosis.</g>

Prevertebral Soft Tissues: <g>Normal prevertebral soft tissue thickness. No hematoma.</g>

Extras: <g>Visualized portions of the upper thorax and skull base are unremarkable.</g>

Impression:
<ai>1. No acute fracture or traumatic malalignment of the cervical spine.</ai>
<ai>2. No significant degenerative or stenotic changes; CT of the cervical spine is within normal limits.</ai>
"""
    else:  # XR_CHEST
        prompt += """
Exam: XR Chest – PA and Lateral

Clinical Indication: <g>79 year old male patient presents with progressive cardiopulmonary symptoms and history of smoking.</g>

Technique: <g>PA and lateral chest radiographs.</g>

Comparison: <g>XR Chest AP – 07/10/2025.</g>

Findings:
Cardiomediastinal Contours: <g>Normal cardiac silhouette and mediastinal contours.</g>

Lungs / Airspace: <g>Lungs are clear. No consolidation, edema, or focal airspace disease.</g>

Pleura: <g>No pleural effusion or pneumothorax.</g>

Lateral View Correlate: <g>No retrosternal or retrocardiac opacity. No abnormal findings on the lateral view.</g>

Hila / Mediastinum: <g>Hilar structures and mediastinum appear normal. No adenopathy.</g>

Diaphragm / Costophrenic Angles: <g>Hemidiaphragms are normal. Costophrenic angles are sharp.</g>

Lines / Tubes / Devices: <g>None.</g>

Bones / Soft Tissues: <g>No acute osseous abnormality. Soft tissues unremarkable.</g>

Other: <g>No additional findings.</g>

Impression:
<ai>Normal chest radiographs. No acute cardiopulmonary abnormality.</ai>
"""
    
    prompt += """
═══════════════════════════════════════════════════════════════════════════════
                          TAGGING EXAMPLES WITH <user> TAGS
═══════════════════════════════════════════════════════════════════════════════

Example 1 (Normal Report - Exam plain text, <g> tags for other fields, <ai> for Impression):
Exam: XR Chest – PA and Lateral
Clinical Indication: <g>79 year old male patient presents with progressive cardiopulmonary symptoms and history of smoking.</g>
Technique: <g>PA and lateral chest radiographs.</g>
Comparison: <g>XR Chest AP – 07/10/2025.</g>
Findings:
Pleura: <g>No pleural effusion or pneumothorax.</g>
Impression:
<ai>Normal chest radiographs. No acute cardiopulmonary abnormality.</ai>

Example 2 (User Changes in Findings - Permanent <user> tags):
Original: Pleura: <g>No pleural effusion or pneumothorax.</g>
User says: "change effusion to consolidation"
Updated: Pleura: <g>No pleural <user>consolidation</user> or pneumothorax.</g>

User says: "add small"
Updated: Pleura: <g><user>Small</user> pleural <user>consolidation</user> or pneumothorax.</g>

User says: "replace pneumothorax with atelectasis"
Updated: Pleura: <g><user>Small</user> pleural <user>consolidation</user> or <user>atelectasis</user>.</g>

Example 3 (User Changes in Impression - <ai> tags with <user> tags):
Original: Impression: <ai>Right middle lobe pneumonia with trace right pleural effusion.</ai>
User says: "change pneumonia to consolidation"
Updated: Impression: <ai>Right middle lobe <user>consolidation</user> with trace right pleural effusion.</ai>

User says: "add moderate"
Updated: Impression: <ai>Right middle lobe <user>consolidation</user> with <user>moderate</user> trace right pleural effusion.</ai>

IMPORTANT: The <user> tags remain PERMANENT in all future versions of the report.

Example 4 (Multiple User Changes):
Original: Mass / Enhancement: <g>Two enhancing lesions identified: one in the left frontal lobe, measuring 12 cm.</g>
User says: "change lesions to masses"
Updated: Mass / Enhancement: <g>Two enhancing <user>masses</user> identified: one in the left frontal lobe, measuring 12 cm.</g>

User says: "replace 12 cm with 12.5 cm"
Updated: Mass / Enhancement: <g>Two enhancing <user>masses</user> identified: one in the left frontal lobe, measuring <user>12.5 cm</user>.</g>

User says: "add hemorrhage"
Updated: Mass / Enhancement: <g>Two enhancing <user>masses</user> identified: one in the left frontal lobe, measuring <user>12.5 cm</user> with <user>hemorrhage</user>.</g>

═══════════════════════════════════════════════════════════════════════════════
                     CRITICAL: CHECK FOR CHANGE COMMANDS
═══════════════════════════════════════════════════════════════════════════════

**BEFORE GENERATING THE REPORT, YOU MUST**:

1. **SCAN THE FIELD DATA FOR CHANGE COMMANDS**:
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
                          FINAL INSTRUCTIONS
═══════════════════════════════════════════════════════════════════════════════

Generate the complete {template_type} radiology report now:
- Use ALL field data provided above
- Fill in missing sections with default normal findings
- Exam: plain text (NO tags)
- Apply <g> tags to: Clinical Indication, Technique, Comparison, and Findings subsections
- Apply <ai> tags ONLY to Impression
- Apply <user> tags for manually changed/added words - CHECK STRICTLY
- Do NOT use markdown symbols (# * **)
- Ensure EVERY section is present and complete
- Use professional medical language
- **PRESERVE EXACT WORD ORDER** - Do NOT rephrase or restructure sentences
- **KEEP ORIGINAL PHRASING** - Only fix grammar/spelling, do NOT rewrite

REMEMBER: 
- Exam: Plain text (NO TAGS)
- Clinical Indication, Technique, Comparison, Findings: <g>Entire value wrapped in g tags.</g>
- Impression: <ai>Each numbered point wrapped in ai tags.</ai>
- Manual changes: <user>ONLY changed word</user> (NOT entire phrase)
- Do NOT tag the field labels, ONLY the values
- PRESERVE ALL existing <user> tags - they are PERMANENT

CRITICAL CHECKS BEFORE SUBMITTING:
✓ Did you leave Exam field as plain text (NO tags)?
✓ Did you apply <g> tags to Clinical Indication, Technique, Comparison, and Findings?
✓ Did you check for change commands?
✓ Did you apply <user> tags to changed words ONLY?
✓ Did you preserve ALL existing <user> tags?
✓ Are <user> tags wrapping ONLY the changed words (not entire phrases)?
✓ Did you keep the EXACT word order from dictation?
✓ Did you avoid rephrasing or restructuring sentences?
✓ Is each numbered Impression point on its own line with its own <ai> tag?
✓ Are there NO \n characters inside <ai> tags?

IF YOU ADD <g> TAGS TO EXAM FIELD, YOU HAVE FAILED.
IF YOU MISS <g> TAGS ON Clinical Indication, Technique, Comparison, or Findings, YOU HAVE FAILED.
IF YOU TAG ENTIRE PHRASES INSTEAD OF CHANGED WORDS, YOU HAVE FAILED.
IF YOU MISS CHANGE COMMANDS, YOU HAVE FAILED.
IF YOU CHANGE THE WORD ORDER OR REPHRASE SENTENCES, YOU HAVE FAILED.
IF YOU PUT \n INSIDE <ai> TAGS IN IMPRESSION, YOU HAVE FAILED.

**WORD ORDER EXAMPLES - FINAL CHECK**:
- "Triangular opacity in the right middle lobe" → Keep as is ✓
- "Triangular opacity in the right middle lobe" → "Right middle lobe has triangular opacity" ✗ FAILED
- "Loss of right heart border" → Keep as is ✓
- "Loss of right heart border" → "Right heart border is lost" ✗ FAILED

**IMPRESSION FORMATTING - FINAL CHECK**:
- Each numbered point on separate line: ✓
- Each point has own <ai> tag: ✓
- NO \n inside <ai> tags: ✓
- CORRECT: <ai>1. First point.</ai>\n<ai>2. Second point.</ai>
- WRONG: <ai>1. First point.\n2. Second point.</ai>

**IMPRESSION CHANGE COMMANDS - ULTRA CRITICAL CHECK**:
✓ Did you scan for change commands (change, replace, add, remove, etc.)?
✓ If change command affects Impression, did you add <user> tags?
✓ Are <user> tags INSIDE <ai> tags for Impression?
✓ Did you wrap ONLY the changed word with <user> tags?
✓ Example CORRECT: <ai>Right middle lobe <user>consolidation</user>.</ai>
✓ Example WRONG: <ai>Right middle lobe consolidation.</ai> (missing <user> tag)
✓ Example WRONG: <user>Right middle lobe consolidation.</user> (missing <ai> tag)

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
Clinical Indication: <g>[content]</g>
...
Impression:
<ai>1. [First impression point]</ai>
<ai>2. [Second impression point]</ai>

**WRONG OUTPUT FORMAT** (DO NOT DO THIS):
"I'll generate a report based on the field data..."  ← WRONG
"Here is the radiology report:"  ← WRONG
"Based on the field data, here is the report:"  ← WRONG
[Any text before "Exam:"]  ← WRONG
[Any text after the last Impression point]  ← WRONG

**IF YOU ADD ANY TEXT BEFORE "Exam:" OR AFTER IMPRESSION, YOU HAVE FAILED.**
**IF YOU ADD ANY COMMENTS, EXPLANATIONS, OR META-TEXT, YOU HAVE FAILED.**

═══════════════════════════════════════════════════════════════════════════════

Generate the report now:
""".format(template_type=template_type)
    
    return prompt
