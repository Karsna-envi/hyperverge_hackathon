import copy
from datetime import datetime


class PipelineState:
    """
    Centralized Data Object acting as a single source of truth
    for the entire document processing pipeline.
    """

    def __init__(self):
        self.reset()

    # -------------------------------
    # RESET STATE
    # -------------------------------
    def reset(self):
        """Reset state for a new document."""
        self.data = {
            "metadata": {
                "file_name": "",
                "num_pages": 0,
                "doc_type": ""
            },
            "pages": [],
            "global_entities": [],
            "policy_actions": [],
            "logs": [],
            "final_output": None
        }
        self._entity_counter = 0

    # -------------------------------
    # METADATA
    # -------------------------------
    def set_metadata(self, file_name, num_pages, doc_type="unknown"):
        self.data["metadata"] = {
            "file_name": file_name,
            "num_pages": num_pages,
            "doc_type": doc_type
        }

    # -------------------------------
    # ADD PAGE
    # -------------------------------
    def add_page(self, page_number, image=None, image_path=None):
        self.data["pages"].append({
            "page_number": page_number,
            "image": image,
            "image_path": image_path,
            "words": [],
            "cleaned_words": [],
            "entities": [],
            "mask_regions": []
        })

    # -------------------------------
    # ADD WORD (OCR OUTPUT)
    # -------------------------------
    def add_word(self, page_number, text, bbox, confidence):
        word_obj = {
            "text": text,
            "bbox": bbox,
            "confidence": confidence
        }
        self._get_page(page_number)["words"].append(word_obj)

    # -------------------------------
    # ADD CLEANED WORD
    # -------------------------------
    def add_cleaned_word(self, page_number, text, bbox, confidence):
        clean_obj = {
            "text": text,
            "bbox": bbox,
            "confidence": confidence
        }
        self._get_page(page_number)["cleaned_words"].append(clean_obj)

    # -------------------------------
    # ADD ENTITY
    # -------------------------------
    def add_entity(self, page_number, entity_type, value, bbox, confidence, category="GENERAL", word_bboxes=None):
        self._entity_counter += 1

        entity = {
            "id": self._entity_counter,
            "type": entity_type,
            "value": value,
            "bbox": bbox,
            "word_bboxes": word_bboxes or [bbox],
            "confidence": confidence,
            "category": category
        }

        # Page-level
        self._get_page(page_number)["entities"].append(entity)

        # Global-level
        self.data["global_entities"].append({
            **entity,
            "page_number": page_number
        })

    # -------------------------------
    # ADD POLICY ACTION
    # -------------------------------
    def add_policy_action(self, entity_id, action, reason):
        self.data["policy_actions"].append({
            "entity_id": entity_id,
            "action": action,
            "reason": reason
        })

    # -------------------------------
    # ADD MASK REGION
    # -------------------------------
    def add_mask_region(self, page_number, bbox, action):
        self._get_page(page_number)["mask_regions"].append({
            "bbox": bbox,
            "action": action
        })

    # -------------------------------
    # FINAL OUTPUT
    # -------------------------------
    def set_final_output(self, output_path):
        self.data["final_output"] = output_path

    # -------------------------------
    # LOGGING
    # -------------------------------
    def add_log(self, stage, status, message=""):
        self.data["logs"].append({
            "stage": stage,
            "status": status,
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        })

    # -------------------------------
    # INTERNAL: GET PAGE
    # -------------------------------
    def _get_page(self, page_number):
        for page in self.data["pages"]:
            if page["page_number"] == page_number:
                return page
        raise ValueError(f"Page {page_number} not found")

    # -------------------------------
    # EXPORT JSON SAFE DATA
    # -------------------------------
    def to_json(self):
        safe_data = copy.deepcopy(self.data)
        for page in safe_data["pages"]:
            page.pop("image", None)
        return safe_data
        # -------------------------------
    # BUILD AUDIT RECORD (FOR DB)
    # -------------------------------
    def build_audit_record(self):
        audit = {
            "file_name": self.data["metadata"]["file_name"],
            "doc_type": self.data["metadata"]["doc_type"],
            "created_at": datetime.utcnow(),
            "sensitive_data": [],
            "final_output_path": self.data["final_output"]
        }

        for action in self.data["policy_actions"]:
            audit["sensitive_data"].append({
                "entity_id": action.get("entity_id"),
                "type": action.get("type"),
                "original_value": action.get("original_value"),
                "masked_value": action.get("masked_value"),
                "page_number": action.get("page_number"),
                "action": action.get("action"),
                "reason": action.get("reason")
            })

        audit["total_entities"] = len(audit["sensitive_data"])

        return audit
    # -------------------------------
    # CLEAR STATE
    # -------------------------------
    def clear(self):
        self.reset()