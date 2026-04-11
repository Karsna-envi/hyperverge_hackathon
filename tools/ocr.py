import cv2
import numpy as np
import pytesseract
import fitz
import json
import os
try:
    from data_object import PipelineState
except ImportError:
    from tools.data_object import PipelineState

class PDFLoaderModule:
    """Module responsible for loading a PDF and initializing the State pages."""
    def __init__(self, poppler_path=None):
        self.poppler_path = poppler_path

    def process(self, state: PipelineState, pdf_path: str):
        state.add_log("PDFLoaderModule", "Started", f"Loading PDF from {pdf_path}")
        
        # 1. Load native PDF layers with fitz instead of Poppler
        doc = fitz.open(pdf_path)
        
        # Update metadata using new setter
        state.set_metadata(
            file_name=os.path.basename(pdf_path),
            num_pages=len(doc),
            doc_type="pdf"
        )
        
        # Initialize pages in state using new setter format
        for i in range(len(doc)):
            page = doc[i]
            # Render at strictly 300 DPI to map directly to masking.py geometric execution
            pix = page.get_pixmap(dpi=300)
            
            # Convert raw physical bytes into CV2 numpy arrays natively across RGB boundaries
            # Handle grayscale (n=1) or rgb (n=3) flawlessly
            if pix.n - pix.alpha < 3:
                # grayscale
                img_np = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
                img_cv = cv2.cvtColor(img_np, cv2.COLOR_GRAY2BGR) if pix.n == 1 else img_np
            else:
                # RGB / RGBA
                img_np = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
                # cvtColor handles 3 or 4 channels intelligently
                img_cv = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR if pix.n == 3 else cv2.COLOR_RGBA2BGR)
                
            state.add_page(page_number=i+1, image=img_cv)
            
        print(f"[PDFLoaderModule] Loaded {len(doc)} pages from {pdf_path}.")
        state.add_log("PDFLoaderModule", "Completed", f"Loaded {len(doc)} pages")


class ImagePreprocessingModule:
    """Module responsible for denoising and thresholding images in the State."""
    def process(self, state: PipelineState):
        state.add_log("ImagePreprocessingModule", "Started", "")
        
        for page in state.data["pages"]:
            img_cv = page.get("image")
            if img_cv is None:
                continue
            
            # 1. Grayscale
            gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
            
            # 2. Denoising
            denoised = cv2.fastNlMeansDenoising(gray, h=10, templateWindowSize=7, searchWindowSize=21)
            
            # 3. Contrast enhancement using CLAHE
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            contrast_enhanced = clahe.apply(denoised)
            
            # 4. Thresholding
            _, thresh = cv2.threshold(contrast_enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Update the state with the preprocessed image so the next module runs on it
            page["image"] = thresh
            
        print("[ImagePreprocessingModule] Completed preprocessing for all pages.")
        state.add_log("ImagePreprocessingModule", "Completed", "")


class OCRModule:
    """Module responsible for extracting text and storing it in the State."""
    def __init__(self, tesseract_cmd=None):
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
            
        # Configure Tesseract to use standard page segmentation
        self.custom_config = r'--oem 3 --psm 3'

    def process(self, state: PipelineState):
        state.add_log("OCRModule", "Started", "")
        
        for page in state.data["pages"]:
            img = page.get("image")
            page_num = page["page_number"]
            
            if img is None:
                continue
                
            data = pytesseract.image_to_data(
                img, 
                config=self.custom_config, 
                output_type=pytesseract.Output.DICT
            )
            
            n_boxes = len(data['level'])
            
            for i in range(n_boxes):
                text = data['text'][i].strip()
                conf = data['conf'][i]
                
                # Tesseract sets conf = -1 for blocks/paragraphs/lines that are just structural
                if text and conf != '-1' and float(conf) > 0:
                    x = data['left'][i]
                    y = data['top'][i]
                    w = data['width'][i]
                    h = data['height'][i]
                    
                    # Use the new explicit add_word method!
                    state.add_word(
                        page_number=page_num,
                        text=text,
                        bbox=[x, y, w, h],
                        confidence=float(conf)
                    )
            
        print("[OCRModule] Completed OCR extraction for all pages.")
        state.add_log("OCRModule", "Completed", "")


class Orchestrator:
    """Manages the overall pipeline execution."""
    def __init__(self, tesseract_cmd=None, poppler_path=None):
        self.state = PipelineState()
        
        # Initialize modules
        self.loader = PDFLoaderModule(poppler_path=poppler_path)
        self.preprocessor = ImagePreprocessingModule()
        self.ocr = OCRModule(tesseract_cmd=tesseract_cmd)

    def process_document(self, pdf_path: str):
        # 1. Reset state for a fresh execution
        self.state.reset()
        self.state.add_log("Orchestrator", "Started", f"Processing document: {pdf_path}")
        
        # 2. Sequential execution of modules
        self.loader.process(self.state, pdf_path)
        self.preprocessor.process(self.state)
        self.ocr.process(self.state)
        
        # 3. Formulate the final output in the state
        self.state.set_final_output("output.json")
        self.state.add_log("Orchestrator", "Completed", "Pipeline completed successfully")
        
        return self.state.to_json()

# Execution boilerplate remains the same...
if __name__ == "__main__":
    pdf_path = r"C:\Users\Karsna\Desktop\hackathon\PII_DATA\hackathon_pdf_dataset\document_0112.pdf"

    orchestrator = Orchestrator(
        tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe",  # optional if already in PATH
        poppler_path=r"C:\Program Files\Poppler\poppler-25.12.0\Library\bin"
    )

    result = orchestrator.process_document(pdf_path)

    print("\nFinal Output JSON:\n")
    print(result)

    # Create output folder if not exists
    import os
    os.makedirs("output", exist_ok=True)

    # Save OCR result
    with open("output/ocr_output.json", "w", encoding="utf-8") as f:
      json.dump(result, f, indent=4)

    print("OCR output saved to output/ocr_output.json")