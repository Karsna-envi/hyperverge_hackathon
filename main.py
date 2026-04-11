import argparse
import os
import json
import time

# Import all internal orchestration modules
from tools import ocr
from tools import cleanser
from tools import entity_detector as detector
from tools import policy_engine as policy
from tools import masking

def run_pipeline(input_pdf: str, output_pdf: str, epsilon: float, k_ano: int):
    print("\n" + "="*65)
    print("[!] INITIALIZING ENTIRE GDPR-COMPLIANT DOCUMENT PIPELINE")
    print("="*65 + "\n")
    
    if not os.path.exists(input_pdf):
        print(f"[!] FATAL: Input PDF '{input_pdf}' not found.")
        return
        
    os.makedirs("output", exist_ok=True)
    
    # Stage 1: Absolute Raw Extraction
    print(f"[1/5] Running OCR & Extraction on {os.path.basename(input_pdf)}...")
    start_time = time.time()
    
    ocr_orch = ocr.Orchestrator(
        tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        poppler_path=r"C:\Program Files\Poppler\poppler-25.12.0\Library\bin"
    )
    ocr_result = ocr_orch.process_document(input_pdf)
    ocr_out_path = r"output\ocr_output.json"
    with open(ocr_out_path, "w", encoding="utf-8") as f:
        json.dump(ocr_result, f, indent=4)
        
    print(f"      [OK] OCR completed in {time.time() - start_time:.2f}s")
    
    # Stage 2: OCR Quality Cleansing
    print(f"\n[2/5] Running Regex Pattern Cleanser...")
    start_time = time.time()
    clean_orch = cleanser.CleanserOrchestrator()
    clean_out_path = r"output\cleaned.json"
    clean_orch.process_file(ocr_out_path, clean_out_path)
    print(f"      [OK] Text cleansed in {time.time() - start_time:.2f}s")
    
    # Stage 3: Entity Discovery
    print(f"\n[3/5] Running Hybrid Entity Detector...")
    start_time = time.time()
    det_orch = detector.EntityDetectorOrchestrator()
    det_out_path = r"output\entities.json"
    # Suppress immense nested outputs to keep terminal clean layout
    det_orch.process_file(clean_out_path, det_out_path)
    print(f"      [OK] Entities successfully mapped in {time.time() - start_time:.2f}s")
    
    # Stage 4: Enterprise Privacy Processing
    print(f"\n[4/5] Running Bayesian Policy Engine (e={epsilon}, k={k_ano})...")
    start_time = time.time()
    pol_orch = policy.PolicyOrchestrator()
    pol_out_path = r"output\policy_results.json"
    # Note: policy internally handles its own printing logic, so you will see the threat log appear natively!
    pol_orch.process_file(det_out_path, pol_out_path, epsilon=epsilon, k_anonymity=k_ano)
    print(f"      [OK] Policies applied legally in {time.time() - start_time:.2f}s")
    
    # Stage 5: Physical PDF Geometry Execution
    print(f"\n[5/5] Executing Physical Document Masking...")
    start_time = time.time()
    mask_engine = masking.MaskingModule()
    mask_engine.process(pol_out_path, input_pdf, output_pdf)
    print(f"      [OK] PyMuPDF execution completed in {time.time() - start_time:.2f}s")
    
    print("\n" + "="*65)
    print("[OK] PIPELINE EXECUTION SUCCESSFUL")
    print(f"Final Secured PDF : {output_pdf}")
    print("="*65 + "\n")

# Master Test Case (For Hackathon Reviewers)
SAMPLE_PDF = r"C:\Users\Karsna\Desktop\hackathon\PII_DATA\hackathon_pdf_dataset\document_1421.pdf"

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="End-to-End GDPR Orchestrator Pipeline")
    # Setting the default PDF to automatically grab the Sample PDF requested
    parser.add_argument("--pdf", default=SAMPLE_PDF, help="Path to input original PDF document")
    parser.add_argument("--out", default=r"output\final_secure_document.pdf", help="Path to output secured PDF format")
    parser.add_argument("--epsilon", type=float, default=1.0, help="Differential Privacy scaling factor")
    parser.add_argument("--k_anonymity", type=int, default=5, help="K-anonymity density threshold")
    
    args = parser.parse_args()
    
    print(f"\n[*] Booting Pipeline Targeting Sample File: {os.path.basename(args.pdf)}")
    run_pipeline(args.pdf, args.out, args.epsilon, args.k_anonymity)