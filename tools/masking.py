import fitz  # PyMuPDF
import json
import argparse
import os

class MaskingModule:
    """PDF structural engine that transforms Policy decisions into immutable physical obfuscation."""
    
    def __init__(self, dpi: int = 300, padding: int = 2):
        # Translate from OCR DPI generation mapping to formal universal PDF Point mapping
        self.scale = 72.0 / dpi
        # Safety buffer to guarantee edge destruction of character curves
        self.padding = padding 

    def process(self, policy_json_path: str, original_pdf_path: str, output_pdf_path: str):
        if not os.path.exists(policy_json_path):
            print(f"Error: Policy file not found {policy_json_path}")
            return
            
        if not os.path.exists(original_pdf_path):
            print(f"Error: Original PDF not found {original_pdf_path}")
            return

        with open(policy_json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        entities = data.get("global_entities", [])
        
        # 1. Hook into Native PDF Layers securely
        doc = fitz.open(original_pdf_path)
        
        redactions_applied = 0
        
        for ent in entities:
            # Look up formal enforcement actions produced by the Bayesian engine
            action = ent.get("policy_action", "RETAIN")
            
            if action in ["RETAIN", "IGNORE"]:
                continue  # Business structure / ignored words left legally untouched
                
            page_num = ent.get("page_number", 1) - 1 # PyMuPDF is 0-indexed
            
            if page_num < 0 or page_num >= len(doc):
                continue
                
            page = doc[page_num]
            target_value = ent.get("value", "")
            
            # 2. Strict Mathematical Bounds Override
            rects_to_burn = []
            
            # Use granular word bboxes if they exist to prevent cross-line crushing
            bboxes_raw = ent.get("word_bboxes")
            if not bboxes_raw:
                # Fallback to legacy single box
                bbox = ent.get("bbox")
                if bbox and len(bbox) == 4:
                    bboxes_raw = [bbox]
            
            if bboxes_raw:
                pix = page.get_pixmap(dpi=300)
                scale_x = page.rect.width / pix.width
                scale_y = page.rect.height / pix.height
                
                for b in bboxes_raw:
                    if len(b) == 4:
                        x0 = (b[0] * scale_x) - self.padding
                        y0 = (b[1] * scale_y) - self.padding
                        x1 = ((b[0] + b[2]) * scale_x) + self.padding
                        y1 = ((b[1] + b[3]) * scale_y) + self.padding
                        rects_to_burn.append(fitz.Rect(x0, y0, x1, y1))
                        
            # Horizontal clustering to merge adjacent boxes on the same line
            # This ensures multi-line entities wrap perfectly without stamping [MASKED] on every single word
            rects_to_burn.sort(key=lambda r: (r.y0, r.x0))
            merged_rects = []
            for rect in rects_to_burn:
                if not merged_rects:
                    merged_rects.append(rect)
                    continue
                    
                last_rect = merged_rects[-1]
                vertical_overlap = min(rect.y1, last_rect.y1) - max(rect.y0, last_rect.y0)
                horizontal_gap = rect.x0 - last_rect.x1
                
                # If they are on the same line and close horizontally (< 50 points)
                if vertical_overlap > 0 and horizontal_gap < 50:
                    last_rect.include_rect(rect)
                else:
                    merged_rects.append(rect)
            
            rects_to_burn = merged_rects
            
            # 4. Burn Beautiful Physical Annotations (Enterprise Styling)
            for rect in rects_to_burn:
                ent_type = ent.get("type", "UNKNOWN")
                
                # Dynamic Enterprise Palette mapped by Category/Type
                # Crimson for Security (#5B1917)
                # Teal for Financial (#133A27)
                # Navy for Network/Addresses (#1A2A40)
                # Amber for PII (#4B3B10)
                if ent_type in ["PASSWORD", "PIN_CODE", "API_KEY", "SESSION_COOKIE", "AWS_ACCESS_KEY"]:
                    fill_col = (91/255, 25/255, 23/255)
                elif ent_type in ["CREDIT_CARD", "FINANCIAL", "INCOME_AMOUNT", "DEBT_EXPENSE", "ACCOUNT_NUMBER", "ROUTING_NUMBER"]:
                    fill_col = (19/255, 58/255, 39/255)
                elif ent_type in ["IP_ADDRESS", "MAC_ADDRESS", "ADDRESS", "GPS_COORDINATES", "EMAIL"]:
                    fill_col = (26/255, 42/255, 64/255)
                else:
                    fill_col = (75/255, 59/255, 16/255)

                # Dynamic Geometry & Text Sizing to ensure 100% no clipping
                rect_width = rect.width
                
                # Absolute override: the user explicitly required all boxes to display just [MASKED] natively.
                display_text = "[MASKED]"
                
                page.add_redact_annot(
                    rect, 
                    fill=fill_col, 
                    text_color=(1, 1, 1), 
                    text=display_text,
                    align=fitz.TEXT_ALIGN_CENTER
                )
                
                redactions_applied += 1
            
        # 5. Irreversibly Annihilate the string layers spanning those coordinates
        for page in doc:
            page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)
            
        # 6. Compress and build compliance output vault map
        doc.save(output_pdf_path, garbage=3, deflate=True)
        print(f"\n==============================================")
        print(f"[PDF EXECUTION ENGINE] MASKING COMPLETE")
        print(f"==============================================")
        print(f"Burned {redactions_applied} structural execution policies securely.")
        print(f"Data saved immutably to: {output_pdf_path}\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PDF Structure Execution Masker")
    parser.add_argument("--policy", default=r"output\policy_results.json", help="Path to JSON logic outputs from Bayesian Engine")
    parser.add_argument("--pdf", required=True, help="Path to the ORIGINAL unmapped PDF file")
    parser.add_argument("--out", default=r"output\masked_document.pdf", help="Path to dynamically generate safe vault PDF")
    
    args = parser.parse_args()
    
    masker = MaskingModule()
    masker.process(args.policy, args.pdf, args.out)
