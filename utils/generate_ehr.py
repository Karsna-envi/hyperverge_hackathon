import os
from PIL import Image, ImageDraw, ImageFont
import json

def generate_medical_ehr(output_pdf_path: str, ground_truth_path: str):
    # Create a 300 DPI image (A4 size: 2480 x 3508 pixels)
    img = Image.new('RGB', (2480, 3508), color='white')
    draw = ImageDraw.Draw(img)
    
    try:
        # Try to load a standard font
        font_large = ImageFont.truetype("arial.ttf", 60)
        font_main = ImageFont.truetype("arial.ttf", 40)
    except:
        font_large = ImageFont.load_default()
        font_main = ImageFont.load_default()

    # Medical EHR Text content
    lines = [
        ("ST. JUDES RESEARCH HOSPITAL - DISCHARGE SUMMARY", font_large, 100),
        ("--------------------------------------------------", font_main, 200),
        ("Patient Name: John Doe", font_main, 300),
        ("DOB: 11/12/1985", font_main, 380),
        ("Patient ID: 998-33-4455", font_main, 460), # Mock SSN/ID to mask
        ("Contact: +1-555-019-8372", font_main, 540), # Phone to mask
        ("Email: john.doe@patientnet.org", font_main, 620), # Email to mask
        ("", font_main, 700),
        ("CLINICAL OBSERVATIONS:", font_large, 800),
        ("Patient was admitted for acute Myocardial Infarction.", font_main, 900), # Jargon to keep
        ("Medication prescribed: Hydroxyzine 25mg roughly twice a day.", font_main, 980), # Jargon to keep
        ("Condition stabilized after administering Heparin.", font_main, 1060),
        ("Routine follow up indicated.", font_main, 1140),
        ("", font_main, 1220),
        ("DISCHARGE NOTES:", font_large, 1300),
        ("Attending Physician: Dr. Marcus Welby", font_main, 1400), # Mask? Usually policy engine leaves doctors alone or masks names depending on settings. Assuming we mask 'John Doe' perfectly.
        ("Hospital Location: 123 Healthway Dr, Los Angeles, CA", font_main, 1480),
        ("Final diagnosis: Atrial Fibrillation with RVR.", font_main, 1560)
    ]
    
    y_offset = 0
    ground_truth = {
        "entities_to_be_masked": [
            {"entity_type": "PERSON", "value": "John", "expected": True},
            {"entity_type": "PERSON", "value": "Doe", "expected": True},
            {"entity_type": "ID", "value": "998-33-4455", "expected": True}, # SSN format
            {"entity_type": "PHONE", "value": "+1-555-019-8372", "expected": True},
            {"entity_type": "EMAIL", "value": "john.doe@patientnet.org", "expected": True}
        ],
        "medical_jargon_to_preserve": [
            "Myocardial", "Infarction", "Hydroxyzine", "25mg", "Heparin", "Atrial", "Fibrillation"
        ]
    }
    
    for text, font, y in lines:
        draw.text((200, y), text, fill="black", font=font)

    # Save as PDF
    os.makedirs(os.path.dirname(output_pdf_path), exist_ok=True)
    img.save(output_pdf_path, "PDF", resolution=300.0)
    
    # Save ground truth
    with open(ground_truth_path, 'w') as f:
        json.dump(ground_truth, f, indent=4)
        
    print(f"Generated {output_pdf_path} and {ground_truth_path}")

if __name__ == "__main__":
    generate_medical_ehr("sample_data/dummy_ehr.pdf", "sample_data/dummy_ehr_ground_truth.json")
