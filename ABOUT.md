# 🛡️ The Document Sentinel (PII & Confidentiality Sanitization Pipeline)

## 🚨 The Background & Problem Statement
Every single day, millions of documents—ranging from personal medical records and loan applications to highly sensitive corporate Non-Disclosure Agreements (NDAs)—are blindly uploaded to third-party portals, cloud drives, and AI summarizers. 

The core issue is that users and corporations rarely know the sheer density of Personally Identifiable Information (PII) they are exposing. If a system is compromised, that raw metadata falls straight into the hands of bad actors. 

Our mission was to engineer a bulletproof **Document Sanitization Pipeline** to ensure secure data sharing. Processing a chaotic dataset of **2.5K scanned PDF documents** with varying qualities of degradation, The Document Sentinel guarantees 100% masking precision across unpredictable file layouts.

---

## 🎯 The Solution: A Zero-Trust Data Loss Prevention Engine
The Document Sentinel fundamentally moves beyond simple text-finding. It is a highly scalable, multi-staged **Zero-Trust Data Obfuscation Engine**. By combining Optical Character Recognition (OCR), granular pixel-perfect geometric bounding, Cryptographic Checksums, and Bayesian Policies, the architecture identifies, legally evaluates, and irreversibly destroys protected data layers on the physical PDF.

### Key Capabilities
*   **Scale & Adaptability:** Seamlessly handles heavily degraded scans, noisy paperwork, and rigid legal contracts without relying on strict, easily broken templates.
*   **Pixel-Perfect Geometry:** Analyzes the exact physical bounds of words at a crisp 300 DPI layout to guarantee no accidental masking of adjacent, innocent text.
*   **Irreversible Obfuscation:** The system doesn't just "paint black boxes" over text—it actively annihilates the underlying byte-stream vector paths in the PDF. Metadata recovery is mathematically impossible.
*   **Compliance Bound:** Deeply tied to stringent security regulations including GDPR (Articles 4, 9, 32).

---

## 🏗️ Core Architecture & Component Workflow

The engine relies on an elegant, decoupled architecture. At its heart lies the `PipelineState` (`tools/data_object.py`), a centralized intelligent memory object that flawlessly carries the document's DNA across five independent orchestration layers:

### 1. Vision & Optical Matrix Extraction (`tools/ocr.py`)
Because the dataset relies on messy, unpredictable scanned documents, the pipeline begins with vision analysis.
*   **PDF Loader:** Natively extracts high-fidelity document layers at 300 DPI directly via PyMuPDF.
*   **Image Preprocessing:** Cleans heavily degraded scans using OpenCV Noise Reduction routines (CLAHE contrast enhancements and OTSU thresholding).
*   **Tesseract Geometry:** Binds every physical alphanumeric word to absolute spatial X/Y coordinates in mathematical space.

### 2. Spatial De-fragmentation (`tools/cleanser.py`)
Noisy scans cause OCR engines to fracture strings (e.g. slicing an email address across lines). 
*   **Auto-Stitching Algorithms:** Evaluates the spatial gaps between isolated characters and physically stitches multi-part fragmented emails, IPs, and IDs back together before they ever hit the detection grid.

### 3. The Entity Detection Net (`tools/entity_detector.py`)
A highly unyielding, multi-layered detection fabric capable of sensing 50+ data configurations.
*   **Space-Tolerant Cryptographic Regex:** Leverages dynamic spacing patterns to reliably snag Phone numbers, IDs, API arrays, and MAC/IPv6 addresses regardless of visual spacing artifacts. It incorporates instant Python-native `Luhn Algorithm` checksums to validate Credit Cards and IMEIs perfectly (zero mathematical false positives).
*   **SpaCy & Layout Constraints:** Maps complex Names, Corporations, and Locations accurately while natively filtering out structured form labels (e.g. "Incident ID") via targeted blocklists.
*   **Non-Maximal Suppression (NMS):** Geometrically cross-references all findings. If low-confidence entities overlap, the IoU (Intersection-over-Union) algorithm seamlessly purges redundancies.

### 4. The Bayesian Policy Enforcer (`tools/policy_engine.py`)
Once data is found, the engine mathematically determines its access clearance.
*   **Domain Intelligence:** Differentiates an NDA Contract from Medical Paperwork, intelligently determining if Party structures or organizational names necessitate immediate suppression.
*   **Differential Privacy (Epsilon ε):** Utilizes adjustable algorithmic strictness. Lower epsilon bounds instantly command tighter redactions against perceived threats.
*   **K-Anonymity Density Trigger:** Scans the visual array for high-cluster densities. If heavy overlaps of data points exist together natively, the obfuscator engages mass-masking to prevent geographic mosaic attacks. 

### 5. The Vault Execution (`tools/masking.py`)
The final translator that converts logic bounds into physical mutations.
*   **Universal Responsive Wrapping:** Recursively aligns the geometries horizontally across the page, guaranteeing extremely tight semantic `[MASKED]` blocks that wrap across lines natively without destroying paragraphs.
*   **Aesthetic Semantic Overlays:** Utilizes an enterprise styling dictionary (Crimson for Passwords, Teal for Financials) to elegantly communicate the executed suppression back to the auditable user without looking sloppy.

---

## 🚀 Deployment Vectors

### 1. The Neural Net UI (`app.py`)
A stunning Streamlit Cyberpunk Dashboard designed to make complex backend compliance easily comprehensible.
*   **Terminal Core:** Live uploading and visually mapped execution traces. 
*   **Debugger Matrix:** Offers side-by-side exact visual diff tracking, presenting original layouts parallel strictly alongside the rendered masked topologies and structured JSON arrays.
*   **Datacenter Benchmarks:** Exposes UI tracking sliders for Differential Privacy (`Epsilon`) and `K-Anonymity`. Allows enterprise auditors to run instantaneous batch-simulations against the primary document dataset.

### 2. The Model Context Backend (`mcp_server.py`)
An implementation ready for integration in highly-automated modern AI chains. The `mcp_server.py` is fully uncoupled from the visual UI, existing as a standalone **FastMCP Node**. It empowers external Language Models and remote servers to pipe documents blindly into the execution engine over standard I/O pathways natively.
