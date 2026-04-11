import os
import time
import json
from mcp.server.fastmcp import FastMCP

# Import underlying orchestration logic securely
from tools import ocr
from tools import cleanser
from tools import entity_detector as detector
from tools import policy_engine as policy
from tools import masking

# Create an MCP Server instance
mcp = FastMCP("GDPR_Privacy_Engine")

@mcp.tool()
def process_document(pdf_url_or_path: str, epsilon: float = 1.0, k_anonymity: int = 5) -> str:
    """
    Core MCP Tool: Analyzes a PDF document enforcing strict GDPR and NDA masking rules.
    Args:
        pdf_url_or_path: Local filesystem path to the PDF.
        epsilon: Differential Privacy budget (smaller = stricter).
        k_anonymity: K-Anonymity density requirement.
    Returns: Path to the generated secure PDF.
    """
    input_pdf = pdf_url_or_path
    if not os.path.exists(input_pdf):
        return f"Error: Cannot find document at path {input_pdf}"
        
    os.makedirs("output", exist_ok=True)
    output_pdf = r"output\final_secure_document.pdf"

    try:
        # OCR & Extraction
        ocr_orch = ocr.Orchestrator(
            tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            poppler_path=r"C:\Program Files\Poppler\poppler-25.12.0\Library\bin"
        )
        ocr_result = ocr_orch.process_document(input_pdf)
        ocr_out_path = r"output\ocr_output.json"
        with open(ocr_out_path, "w", encoding="utf-8") as f:
            json.dump(ocr_result, f, indent=4)
            
        # Text Cleanser
        clean_orch = cleanser.CleanserOrchestrator()
        clean_out_path = r"output\cleaned.json"
        clean_orch.process_file(ocr_out_path, clean_out_path)
        
        # Entity Detection
        det_orch = detector.EntityDetectorOrchestrator()
        det_out_path = r"output\entities.json"
        det_orch.process_file(clean_out_path, det_out_path)
        
        # Bayesian Policy Logic
        pol_orch = policy.PolicyOrchestrator()
        pol_out_path = r"output\policy_results.json"
        pol_orch.process_file(det_out_path, pol_out_path, epsilon=epsilon, k_anonymity=k_anonymity)
        
        # PyMuPDF Extractor/Masker
        mask_engine = masking.MaskingModule()
        mask_engine.process(pol_out_path, input_pdf, output_pdf)
        
        return f"SUCCESS: Secure Document generated at {output_pdf}"
    except Exception as e:
        return f"ERROR: Execution failed. Details: {str(e)}"

if __name__ == "__main__":
    # Exposes the server via standard STDIO streaming protocols as mandated by the MCP standard.
    # LLM clients (like Claude Desktop) connect to this via node stdio.
    mcp.run(transport='stdio')
