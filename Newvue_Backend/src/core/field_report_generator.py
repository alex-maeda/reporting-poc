"""
Field-by-Field Report Generator
Uses field_prompt.py for report generation
"""

from typing import Dict
from src.service.aws_services import bedrock_client
from src.utils.logging_config import logger
from src.prompt.field_prompt import generate_field_report_prompt


def generate_field_report(field_data: Dict[str, str], template_type: str) -> Dict[str, str]:
    """
    Generate final report from field-by-field data using field_prompt.py
    
    Args:
        field_data: Dictionary of field names to transcribed text
        template_type: Template type (CT_SPINE, MR_HEAD, XR_CHEST)
    
    Returns:
        Dictionary with 'report_text' and 'method_used'
    """
    
    try:
        # Use field_prompt.py for prompt generation
        prompt = generate_field_report_prompt(field_data, template_type)
        
        # Generate report using LLM
        messages = [{"role": "user", "content": [{"type": "text", "text": prompt}]}]
        report = bedrock_client.invoke_model(messages, max_tokens=4000, temperature=0.2)
        
        # Handle response format
        if isinstance(report, dict) and "output_text" in report:
            report = report["output_text"]
        
        if report and report.strip():
            logger.info(f"Field-by-field report generated for {template_type}")
            return {"report_text": report, "method_used": "field_prompt"}
        else:
            logger.error("Generated report is empty")
            return {"report_text": "Error: Generated report is invalid", "method_used": "error"}
            
    except Exception as e:
        logger.error(f"Field report generation failed: {e}")
        return {"report_text": f"Error generating report: {str(e)}", "method_used": "error"}


def get_template_fields(template_type: str) -> Dict[str, str]:
    """Get field prompts for a template type with exact heading names"""
    
    field_prompts = {
        "XR_CHEST": {
            "Cardiomediastinal Contours": "",
            "Lungs / Airspace": "",
            "Pleura": "",
            "Lateral View Correlate": "",
            "Hila / Mediastinum": "",
            "Diaphragm / Costophrenic Angles": "",
            "Lines / Tubes / Devices": "",
            "Bones / Soft Tissues": "",
            "Other": "",
            "Impression": ""
        },
        "CT_SPINE": {
            "Alignment": "",
            "Vertebrae (C1–T1)": "",
            "Odontoid/C1–2": "",
            "Posterior Elements": "",
            "Discs/Facets/Uncovertebral": "",
            "Spinal Canal/Neural Foramina": "",
            "Prevertebral Soft Tissues": "",
            "Extras": "",
            "Impression": ""
        },
        "MR_HEAD": {
            "Parenchyma / Signal": "",
            "Diffusion": "",
            "Mass / Enhancement": "",
            "Mass Effect": "",
            "Extra-axial / Meninges": "",
            "Ventricles / CSF": "",
            "Vascular Flow Voids": "",
            "Orbits / Sella / Sinuses": "",
            "Other": "",
            "Impression": ""
        }
    }
    
    return field_prompts.get(template_type, {})


def get_template_structure(template_id: str) -> str:
    """Get the visual structure/format of a template with proper tags
    
    Tags:
    - NO tags for: Exam
    - <g> tags for: Clinical Indication, Technique, Comparison, Findings subsections
    - <ai> tags for: Impression
    """
    
    template_structures = {
        "MR_HEAD": """Exam: MR Head with and without contrast

Clinical Indication: 66 year old female patient presents with altered mental status and headache.

Technique: Multiplanar, multisequence MRI of the brain performed before and after IV gadolinium administration.

Comparison: MR Head Without Contrast — 09/18/2025.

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
<g>1. Normal MRI of the brain. No acute intracranial abnormality.</g>
""",

        "CT_SPINE": """Exam: CT Spine Cervical without Contrast

Clinical Indication: 93 year old female patient with history of cancer presents for cervical spine evaluation.

Technique: Helical CT of the cervical spine from skull base through T1 without IV contrast, with multiplanar reformations.

Comparison: CT Spine Cervical without and with contrast - 6/30/2025.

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
<g>1. No acute fracture or traumatic malalignment of the cervical spine.</g>
<g>2. No significant degenerative or stenotic changes; CT of the cervical spine is within normal limits.</g>
""",

        "XR_CHEST": """Exam: XR Chest – PA and Lateral

Clinical Indication: 79 year old male patient presents with progressive cardiopulmonary symptoms and history of smoking.

Technique: PA and lateral chest radiographs.

Comparison: XR Chest AP – 07/10/2025.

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
<g>Normal chest radiographs. No acute cardiopulmonary abnormality.</g>
"""
    }
    
    return template_structures.get(template_id, "")


def get_available_templates() -> list:
    """Get list of available templates for field-by-field mode"""
    
    templates = [
        {
            "id": "XR_CHEST",
            "name": "XR Chest - PA and Lateral",
            "description": "Chest radiograph",
            "fields": list(get_template_fields("XR_CHEST").keys()),
            "field_count": len(get_template_fields("XR_CHEST")),
            "example_use": "Cough, fever, shortness of breath, chest pain"
        },
        {
            "id": "CT_SPINE",
            "name": "CT Spine Cervical without Contrast",
            "description": "Cervical spine imaging",
            "fields": list(get_template_fields("CT_SPINE").keys()),
            "field_count": len(get_template_fields("CT_SPINE")),
            "example_use": "Neck pain, trauma, cervical spine evaluation"
        },
        {
            "id": "MR_HEAD",
            "name": "MR Head with/without Contrast",
            "description": "Brain imaging",
            "fields": list(get_template_fields("MR_HEAD").keys()),
            "field_count": len(get_template_fields("MR_HEAD")),
            "example_use": "Seizures, headache, stroke, brain tumor evaluation"
        }
    ]
    
    return templates
