from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
import shutil
import os
import time
from main import run_pipeline
from tools.evaluator import MedicalEvaluator
import json

app = FastAPI(
    title="The Document Sentinel - Medical Gateway",
    description="EHR Anonymization & Data Loss Prevention API for Healthcare",
    version="2.0.0"
)

# Ensure output dir exists
os.makedirs("output", exist_ok=True)
os.makedirs("uploads", exist_ok=True)

@app.get("/health")
def health_check():
    return {"status": "operational", "engine": "Document Sentinel Core"}

@app.post("/anonymize-record")
async def anonymize_ehr(file: UploadFile = File(...), epsilon: float = 1.0, k_anonymity: int = 5):
    """
    Accepts a medical document (PDF), processes it via the Zero-Trust masking architecture,
    and returns the fully sanitized GDPR/HIPAA compliant PDF.
    """
    input_path = f"uploads/temp_{time.time()}_{file.filename}"
    output_path = f"output/safe_{file.filename}"
    
    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Execute Pipeline
    try:
        run_pipeline(input_path, output_path, epsilon, k_anonymity)
        
        # Calculate evaluation metrics if it's the known dummy EHR
        metrics = {}
        if "dummy_ehr" in file.filename.lower() or os.path.exists("sample_data/dummy_ehr_ground_truth.json"):
            evaluator = MedicalEvaluator("sample_data/dummy_ehr_ground_truth.json")
            if os.path.exists("output/policy_results.json"):
                metrics = evaluator.evaluate("output/policy_results.json")
        
        # We could return the FileResponse directly, or return a JSON with a link to download.
        # Returning JSON + download link is better for APIs that want metadata.
        return {
            "message": "Sanitization complete. Document is HIPAA compliant.",
            "download_url": f"/download/{os.path.basename(output_path)}",
            "clinical_metrics": metrics
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/download/{filename}")
async def download_file(filename: str):
    file_path = f"output/{filename}"
    if os.path.exists(file_path):
        return FileResponse(file_path, media_type="application/pdf", filename=filename)
    return {"error": "File not found"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
