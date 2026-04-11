import json
import re
import argparse
import sys
try:
    from data_object import PipelineState
except ImportError:
    from tools.data_object import PipelineState

class TextCleanserModule:
    """Module responsible for cleaning OCR extracted words and storing them in the State."""
    
    def process(self, state: PipelineState):
        state.add_log("TextCleanserModule", "Started", "Cleaning extracted words")
        
        total_words = 0
        retained_words = 0
        
        for page in state.data.get("pages", []):
            page_num = page.get("page_number")
            
            # Reset cleaned words just in case
            page["cleaned_words"] = []
            
            for word_obj in page.get("words", []):
                total_words += 1
                text = word_obj.get("text", "")
                
                # Basic cleaning:
                # 1. Strip whitespace
                cleaned = text.strip()
                
                # 2. Additional logic can be added here
                # This regex keeps alphanumeric and common punctuation, removing weird unicode/control chars
                cleaned = re.sub(r'[^\w\s\.,\-\_@/&#%\(\)\[\]\{\}<>:\*\+=\'"!\$\?\\]', '', cleaned)
                
                # Add to cleaned_words if it's not empty after cleaning
                if cleaned:
                    state.add_cleaned_word(
                        page_number=page_num,
                        text=cleaned,
                        bbox=word_obj.get("bbox"),
                        confidence=word_obj.get("confidence")
                    )
                    retained_words += 1
                    
            # Post-Process: Space Defragmentation for broken OCR layouts (e.g. Broken Emails)
            stitched_words = []
            i = 0
            cw_list = page.get("cleaned_words", [])
            while i < len(cw_list):
                curr_w = cw_list[i]
                
                if i < len(cw_list) - 1:
                    nxt_w = cw_list[i+1]
                    # If current word has alphanum but NO @, and next word starts with @ AND bbox horizontal distance is very small
                    gap = nxt_w["bbox"][0] - (curr_w["bbox"][0] + curr_w["bbox"][2])
                    
                    if 0 <= gap <= 15:  # Extremely close proximity hinting OCR hallucinational space
                        cond_broken_email = ("@" in nxt_w["text"] and "@" not in curr_w["text"]) or (".com" in nxt_w["text"] and "@" in curr_w["text"])
                        if cond_broken_email:
                            # Stitch them!
                            merged_text = curr_w["text"] + nxt_w["text"]
                            merged_bbox = [
                                curr_w["bbox"][0],
                                min(curr_w["bbox"][1], nxt_w["bbox"][1]),
                                curr_w["bbox"][2] + gap + nxt_w["bbox"][2],
                                max(curr_w["bbox"][3], nxt_w["bbox"][3])
                            ]
                            merged_conf = (curr_w.get("confidence", 100) + nxt_w.get("confidence", 100)) / 2
                            stitched_words.append({
                                "page_number": page_num,
                                "text": merged_text,
                                "bbox": merged_bbox,
                                "confidence": merged_conf
                            })
                            i += 2
                            continue
                
                stitched_words.append(curr_w)
                i += 1
                
            page["cleaned_words"] = stitched_words
            
        print(f"[TextCleanserModule] Completed. Retained {retained_words}/{total_words} raw words.")


class CleanserOrchestrator:
    """Manages the execution of the text cleansing tool."""
    def __init__(self):
        self.cleanser = TextCleanserModule()

    def process_file(self, input_json_path: str, output_json_path: str):
        with open(input_json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        state = PipelineState()
        state.data = data
        
        self.cleanser.process(state)
        
        with open(output_json_path, 'w', encoding='utf-8') as f:
            json.dump(state.to_json(), f, indent=4)
            
        return state.to_json()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tool for cleaning extracted OCR words.")
    parser.add_argument("--input", required=True, help="Path to input JSON file from OCR stage")
    parser.add_argument("--output", default="cleaned_output.json", help="Path to output JSON file")
    
    args = parser.parse_args()
    
    orchestrator = CleanserOrchestrator()
    result = orchestrator.process_file(args.input, args.output)

    # Pretty print output in terminal
    # print("\n===== CLEANED OUTPUT =====\n")
    # print(json.dumps(result, indent=4))
    # print("\n==========================\n")
    
    print(f"Success. Cleaned data written to {args.output}")
