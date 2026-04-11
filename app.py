import streamlit as st
import os
import time
import json
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import fitz
import shutil

# Local internal processing libraries
from tools import ocr, cleanser, entity_detector as detector, policy_engine as policy, masking
from tools.evaluator import MedicalEvaluator

def load_css():
    st.markdown("""
        <style>
        /* Base Cyberpunk Theme Settings */
        .stApp {
            background-color: #0b0c10;
            color: #66fcf1;
            font-family: "Courier New", Courier, monospace;
        }
        h1, h2, h3, p {
            color: #45a29e !important;
        }
        .css-1d391kg, .css-1lcbmhc {
            background-color: #1f2833;
        }
        h1.cyber-title {
            color: #66fcf1 !important;
            text-shadow: 0 0 10px #66fcf1, 0 0 20px #66fcf1;
            text-align: center;
            font-size: 3em;
            margin-bottom: 30px;
        }
        .glowing-box {
            border: 2px solid #66fcf1;
            border-radius: 5px;
            padding: 15px;
            margin: 10px 0;
            text-align: center;
            box-shadow: 0 0 10px #66fcf1;
            background: rgba(31, 40, 51, 0.8);
            color: #fff;
            transition: all 0.3s ease;
        }
        .glowing-box.active {
            border-color: #f70776;
            box-shadow: 0 0 20px #f70776;
            transform: scale(1.02);
            animation: pulse 1s infinite;
        }
        @keyframes pulse {
            0% { box-shadow: 0 0 10px #f70776; }
            50% { box-shadow: 0 0 20px #f70776, 0 0 30px #f70776; }
            100% { box-shadow: 0 0 10px #f70776; }
        }
        @keyframes slideFlow {
            0% { transform: translateY(-5px); opacity: 0.5; }
            50% { transform: translateY(10px); opacity: 1; }
            100% { transform: translateY(-5px); opacity: 0.5; }
        }
        .flow-arrow {
            text-align: center;
            font-size: 2.5em;
            color: #f70776;
            animation: slideFlow 1.5s infinite;
            margin: 5px 0;
        }
        .stButton>button {
            background-color: #f70776;
            color: #fff;
            border: none;
            box-shadow: 0 0 10px #f70776;
        }
        .stButton>button:hover {
            border-color: #66fcf1;
            color: #66fcf1;
            box-shadow: 0 0 15px #66fcf1;
            background-color: transparent;
        }
        </style>
    """, unsafe_allow_html=True)

def render_pdf_to_image(pdf_path):
    if not os.path.exists(pdf_path): return None
    doc = fitz.open(pdf_path)
    page = doc[0]
    pix = page.get_pixmap(dpi=150)
    img_path = f"{pdf_path}.png"
    pix.save(img_path)
    return img_path

def execute_pipeline_native(pdf_path, epsilon, k_ano, ui_placeholders):
    os.makedirs("output", exist_ok=True)
    
    # 1. OCR
    ui_placeholders[0].markdown("<div class='glowing-box active'>[1/5] OCR DEEP SCAN (ACTIVE)</div>", unsafe_allow_html=True)
    ocr_orch = ocr.Orchestrator(
        tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        poppler_path=r"C:\Program Files\Poppler\poppler-25.12.0\Library\bin"
    )
    ocr_result = ocr_orch.process_document(pdf_path)
    ocr_out_path = r"output\ocr_output.json"
    with open(ocr_out_path, "w", encoding="utf-8") as f:
        json.dump(ocr_result, f, indent=4)
    ui_placeholders[0].markdown("<div class='glowing-box'>[1/5] OCR DEEP SCAN (OK)</div>", unsafe_allow_html=True)
    
    # 2. Cleanser
    ui_placeholders[1].markdown("<div class='glowing-box active'>[2/5] NOISE CLEANSING (ACTIVE)</div>", unsafe_allow_html=True)
    clean_orch = cleanser.CleanserOrchestrator()
    clean_out_path = r"output\cleaned.json"
    clean_orch.process_file(ocr_out_path, clean_out_path)
    time.sleep(0.5) # UI pacing
    ui_placeholders[1].markdown("<div class='glowing-box'>[2/5] NOISE CLEANSING (OK)</div>", unsafe_allow_html=True)
    
    # 3. Entity Detector
    ui_placeholders[2].markdown("<div class='glowing-box active'>[3/5] ENTITY MAPPING (ACTIVE)</div>", unsafe_allow_html=True)
    det_orch = detector.EntityDetectorOrchestrator()
    det_out_path = r"output\entities.json"
    det_orch.process_file(clean_out_path, det_out_path)
    time.sleep(0.5)
    ui_placeholders[2].markdown("<div class='glowing-box'>[3/5] ENTITY MAPPING (OK)</div>", unsafe_allow_html=True)
    
    # 4. Policy Engine
    ui_placeholders[3].markdown("<div class='glowing-box active'>[4/5] BAYESIAN POLICY ENGINE (ACTIVE)</div>", unsafe_allow_html=True)
    pol_orch = policy.PolicyOrchestrator()
    pol_out_path = r"output\policy_results.json"
    pol_orch.process_file(det_out_path, pol_out_path, epsilon=epsilon, k_anonymity=k_ano)
    time.sleep(0.5)
    ui_placeholders[3].markdown("<div class='glowing-box'>[4/5] BAYESIAN POLICY ENGINE (OK)</div>", unsafe_allow_html=True)
    
    # 5. Masking
    ui_placeholders[4].markdown("<div class='glowing-box active'>[5/5] VAULT INJECTION (ACTIVE)</div>", unsafe_allow_html=True)
    mask_engine = masking.MaskingModule()
    out_pdf = r"output\final_secure_document.pdf"
    mask_engine.process(pol_out_path, pdf_path, out_pdf)
    ui_placeholders[4].markdown("<div class='glowing-box'>[5/5] VAULT INJECTION (OK)</div>", unsafe_allow_html=True)
    
    return out_pdf

st.set_page_config(page_title="NEURAL COMPLIANCE", layout="wide")
load_css()

st.sidebar.title("NEURAL NET")
page = st.sidebar.radio("ACCESS NODE", ["Terminal Core", "Debugger Matrix", "Datacenter Benchmarks", "Clinical Performance & Metrics", "Codex Architecture"])

if page == "Terminal Core":
    st.markdown("<h1 class='cyber-title'>GDPR ISOLATION CORE</h1>", unsafe_allow_html=True)
    st.write("Intercept undocumented flows and enforce strictly deterministic physical privacy boundaries natively onto PDF layers.")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("SYSTEM PARAMETERS")
        epsilon = st.slider("Differential Privacy (ε)", min_value=0.1, max_value=10.0, value=1.0, step=0.1, help="Lower = Higher security budget")
        k_ano = st.slider("K-Anonymity Density", min_value=2, max_value=20, value=5, help="Cluster threshold for strict masking")
        uploaded_file = st.file_uploader("DROP FILE HERE", type=["pdf"])
        
    with col2:
        st.subheader("EXECUTION MATRIX")
        boxes = [st.empty() for _ in range(5)]
        for i, title in enumerate(["OCR DEEP SCAN", "NOISE CLEANSING", "ENTITY MAPPING", "BAYESIAN POLICY ENGINE", "VAULT INJECTION"]):
            boxes[i].markdown(f"<div class='glowing-box'>[{i+1}/5] {title} (IDLE)</div>", unsafe_allow_html=True)
            
        if uploaded_file is not None:
            if st.button("INITIALIZE SECURE EXECUTION"):
                os.makedirs("sample_data", exist_ok=True)
                tmp_path = os.path.join("sample_data", uploaded_file.name)
                with open(tmp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                final_pdf = execute_pipeline_native(tmp_path, epsilon, k_ano, boxes)
                
                st.success("SECURE DATAMASK COMPLETE.")
                
                img_path = render_pdf_to_image(final_pdf)
                if img_path:
                    st.image(img_path, caption="MASKED GEOMETRY", use_container_width=True)
                    
                with open(final_pdf, "rb") as f:
                    st.download_button("DOWNLOAD VAULTED COPY", data=f, file_name=f"SECURE_{uploaded_file.name}", mime="application/pdf")

                st.markdown("### COMPLIANCE CITATIONS APPLIED")
                st.write("The following legal frameworks were actively engaged to securely sanitize this specific document:")
                
                try:
                    with open(r"output\policy_results.json", "r") as f:
                        pol_data = json.load(f)
                    
                    applied_rules = set()
                    for ent in pol_data.get("global_entities", []):
                        action = ent.get("policy_action")
                        if action in ["MASK", "REDACT", "ENCRYPT"]:
                            article = ent.get("gdpr_article")
                            if article and "N/A" not in article:
                                applied_rules.add(article)
                    
                    if not applied_rules:
                        st.info("No explicit legal overrides were required for this document.")
                    else:
                        for rule in sorted(applied_rules):
                            # Generate dynamic tracking links to GDPR Info Portal based on rules recognized
                            links = []
                            if "Article 4" in rule:
                                links.append("<a href='https://gdpr-info.eu/art-4-gdpr/' target='_blank' style='color:#f70776;text-decoration:underline;'>Article 4 (Definitions)</a>")
                            if "Article 9" in rule:
                                links.append("<a href='https://gdpr-info.eu/art-9-gdpr/' target='_blank' style='color:#f70776;text-decoration:underline;'>Article 9 (Special Categories)</a>")
                            if "Article 32" in rule:
                                links.append("<a href='https://gdpr-info.eu/art-32-gdpr/' target='_blank' style='color:#f70776;text-decoration:underline;'>Article 32 (Security)</a>")
                            if "Recital 75" in rule:
                                links.append("<a href='https://gdpr-info.eu/recitals/no-75/' target='_blank' style='color:#f70776;text-decoration:underline;'>Recital 75 (High Risk)</a>")
                                
                            citation_links = " | ".join(links) if links else "<span style='color:#888;'>Industry Standard Strategy</span>"
                            st.markdown(f"<div class='glowing-box' style='text-align: left;'><b>{rule}</b><br><small>🔗 Citation Link(s): {citation_links}</small></div>", unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Could not load compliance citations: {e}")

elif page == "Debugger Matrix":
    st.markdown("<h1 class='cyber-title'>DEBUGGER MATRIX</h1>", unsafe_allow_html=True)
    st.write("Compare execution memory and visual differentials side-by-side.")
    
    pol_out = r"output\policy_results.json"
    clean_out = r"output\cleaned.json"
    
    if os.path.exists(pol_out) and os.path.exists(r"output\final_secure_document.pdf") and os.path.exists(r"output\ocr_output.json"):
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("ORIGINAL SNAPSHOT")
            # Pull filename from metadata inside state
            with open(r"output\ocr_output.json", "r") as f:
                d = json.load(f)
                orig_name = d.get("metadata", {}).get("file_name", "document.pdf")
            orig_path = rf"C:\Users\Karsna\Desktop\hackathon\PII_DATA\hackathon_pdf_dataset\{orig_name}"
            # fallback natively to sample_data
            if not os.path.exists(orig_path): orig_path = os.path.join("sample_data", orig_name)
            
            orig_img = render_pdf_to_image(orig_path)
            if orig_img: st.image(orig_img, use_container_width=True)
        
        with c2:
            st.subheader("MASKED SNAPSHOT")
            mask_img = render_pdf_to_image(r"output\final_secure_document.pdf")
            if mask_img: st.image(mask_img, use_container_width=True)
            
        st.markdown("---")
        
        with open(r"output\entities.json", "r") as f:
            ent_data = json.load(f)
        with open(pol_out, "r") as f:
            pol_data = json.load(f)
            
        st.subheader("ENTITY RECOGNITION MATRIX")
        if "global_entities" in ent_data and ent_data["global_entities"]:
            # Display formatted table of detected entities
            df_ent = pd.DataFrame(ent_data["global_entities"])
            # Format and select visible critical keys
            if 'bbox' in df_ent.columns: df_ent['bbox'] = df_ent['bbox'].apply(lambda x: str(x))
            st.dataframe(df_ent, use_container_width=True)
            
        with st.expander("INSPECT: RAW NLP TRACKER (JSON)"):
            st.json(ent_data)
            
        st.subheader("POLICY ENFORCEMENT SCHEMA")
        if "global_entities" in pol_data and pol_data["global_entities"]:
            df_pol = pd.DataFrame(pol_data["global_entities"])
            if 'bbox' in df_pol.columns: df_pol['bbox'] = df_pol['bbox'].apply(lambda x: str(x))
            st.dataframe(df_pol, use_container_width=True)
            
        with st.expander("INSPECT: RAW BAYESIAN OVERRIDES (JSON)"):
            st.json(pol_data)
    else:
        st.warning("NO DATA. Execute Pipeline on Terminal Core first.")

elif page == "Datacenter Benchmarks":
    st.markdown("<h1 class='cyber-title'>DATACENTER THREAT MODELING</h1>", unsafe_allow_html=True)
    st.write("Simulate volume penetration tests across local databank.")
    
    ds_path = r"C:\Users\Karsna\Desktop\hackathon\PII_DATA\hackathon_pdf_dataset"
    if os.path.exists(ds_path):
        docs = [x for x in os.listdir(ds_path) if x.endswith(".pdf")]
        n_docs = st.slider("Select Document Threat Mass", 1, min(len(docs), 50), 5)
        epsilon = st.slider("Differential Privacy (ε)", min_value=0.1, max_value=10.0, value=1.0, step=0.1, help="Lower = Higher security budget")
        k_ano = st.slider("K-Anonymity Density", min_value=2, max_value=20, value=5, help="Cluster threshold for strict masking")
        
        if st.button("RUN BENCHMARKS"):
            import random
            selected_docs = random.sample(docs, n_docs) if n_docs <= len(docs) else docs
            
            progress = st.progress(0)
            res_data = [] # Threat data
            for i, d in enumerate(selected_docs):
                d_path = os.path.join(ds_path, d)
                s = time.time()
                # Run headless backend directly
                ocr_orch = ocr.Orchestrator(tesseract_cmd=r"C:\Program Files\Tesseract-OCR\tesseract.exe", poppler_path=r"C:\Program Files\Poppler\poppler-25.12.0\Library\bin")
                r1 = ocr_orch.process_document(d_path)
                with open("output/test_ocr.json", "w") as f: json.dump(r1, f)
                cl = cleanser.CleanserOrchestrator().process_file("output/test_ocr.json", "output/test_clean.json")
                ed = detector.EntityDetectorOrchestrator().process_file("output/test_clean.json", "output/test_ent.json")
                
                # Strict Params to trigger heavy risk bounds organically
                po = policy.PolicyOrchestrator().process_file("output/test_ent.json", "output/test_pol.json", epsilon=epsilon, k_anonymity=k_ano)
                mask_tmp_path = f"output/test_mask_{i}.pdf"
                masking.MaskingModule().process("output/test_pol.json", d_path, mask_tmp_path)
                exec_time = time.time() - s
                
                with open("output/test_pol.json", "r") as f: pd_res = json.load(f)
                
                raw_risk = pd_res.get("document_risk_profile", {}).get("threat_probability", 0)
                risk = raw_risk / (raw_risk + 100) 
                flags = pd_res.get("document_risk_profile", {}).get("critical_flags", 0)
                ents = len(pd_res.get("global_entities", []))
                
                res_data.append({"Document": d, "Execution Time (s)": exec_time, "Bayesian Risk %": risk, "Entities Caught": ents, "Critical Hacks": flags})
                progress.progress((i+1) / n_docs)
                
                # Visuals
                orig_img = render_pdf_to_image(d_path)
                mask_img = render_pdf_to_image(mask_tmp_path)
                
                with st.expander(f"[{i+1}/{n_docs}] COMPLIANCE REPORT: {d} | RISK: {risk*100:.1f}%", expanded=False):
                    vc1, vc2 = st.columns(2)
                    with vc1:
                        st.markdown("**ORIGINAL DATABANK**")
                        if orig_img: st.image(orig_img, use_container_width=True)
                    with vc2:
                        st.markdown("**SECURE VAULT MATRIX**")
                        if mask_img: st.image(mask_img, use_container_width=True)
                        
                    with st.expander("VIEW CORE BAYESIAN METRICS (RAW JSON)"):
                        st.json(pd_res)
                
            df = pd.DataFrame(res_data)
            st.dataframe(df)
            
            c1, c2 = st.columns(2)
            with c1:
                fig = px.bar(df, x='Document', y='Execution Time (s)', title="Latency Core Metrics", template="plotly_dark")
                fig.update_traces(marker_color='#45a29e')
                st.plotly_chart(fig, use_container_width=True)
            with c2:
                # Spider Diagram for performance
                fig2 = go.Figure()
                fig2.add_trace(go.Scatterpolar(
                    r=[(df["Bayesian Risk %"] / df["Bayesian Risk %"].max()) * 100, df["Entities Caught"].mean(), df["Execution Time (s)"].mean()*10, df["Critical Hacks"].mean()*10, 100],
                    theta=['Avg Threat %', 'Avg Entity Depth', 'Scalability Lag', 'Security Overrides', 'Baseline SLA'],
                    fill='toself',
                    name='Global Performance Matrix',
                    line_color="#f70776"
                ))
                fig2.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 100])), title="Multi-Vector Accuracy Profile", template="plotly_dark")
                st.plotly_chart(fig2, use_container_width=True)
            
    else:
        st.error(f"Cannot find dataset path: {ds_path}")

elif page == "Clinical Performance & Metrics":
    st.markdown("<h1 class='cyber-title'>CLINICAL METRICS (HEALTHCARE)</h1>", unsafe_allow_html=True)
    st.write("Live evaluation of The Document Sentinel against a HIPAA compliant Medical Dummy EHR.")
    
    gt_path = "sample_data/dummy_ehr_ground_truth.json"
    dummy_pdf = "sample_data/dummy_ehr.pdf"
    
    if st.button("RUN CLINICAL EHR BENCHMARK"):
        if not os.path.exists(dummy_pdf):
            st.error("Dummy EHR not found! Generate it first via `utils/generate_ehr.py`.")
        else:
            with st.spinner("Processing Medical Document via Zero-Trust Pipeline..."):
                placeholders = [st.empty() for _ in range(5)]
                execute_pipeline_native(dummy_pdf, 1.0, 5, placeholders)
                for p in placeholders: p.empty() # clear the log spam after execution
                
                evaluator = MedicalEvaluator(gt_path)
                metrics = evaluator.evaluate("output/policy_results.json")
                
                st.success("EHR Benchmark Complete. Review mathematical metrics below.")
                
                st.markdown("### ENTERPRISE PERFORMANCE METRICS")
                c_mat1, c_mat2, c_mat3, c_mat4 = st.columns(4)
                
                # Format visually
                c_mat1.metric("Detection Recall", metrics.get("Recall (Detection Rate)", "0%"))
                c_mat2.metric("Jargon Conserved (FPR)", metrics.get("Medical Jargon Preserved", "0%"))
                c_mat3.metric("Geometric Mask (IoU)", f'{metrics.get("Geometric Precision (IoU)", 0.0):.3f}')
                c_mat4.metric("Irreversibility", metrics.get("Irreversibility Guarantee", "0%"))
                
                st.markdown("---")
                # Visual Diff
                col_orig, col_masked = st.columns(2)
                with col_orig:
                    st.markdown("<div class='glowing-box'>ORIGINAL EHR DOCUMENT</div>", unsafe_allow_html=True)
                    orig_img = render_pdf_to_image(dummy_pdf)
                    if orig_img: st.image(orig_img, use_container_width=True)
                with col_masked:
                    st.markdown("<div class='glowing-box'>HIPAA SANITIZED OUTPUT</div>", unsafe_allow_html=True)
                    mask_img = render_pdf_to_image("output/final_secure_document.pdf")
                    if mask_img: st.image(mask_img, use_container_width=True)

elif page == "Codex Architecture":
    st.markdown("<h1 class='cyber-title'>PROTOCOL CODEX</h1>", unsafe_allow_html=True)
    st.write("Technical Specifications for the MCP Pipeline and Backend Engine.")
    
    st.markdown("<div class='glowing-box' style='text-align: left;'><h3>1. OCR MODULE</h3><u>Usage:</u> Extracts deep matrices representing character topologies and exact pixel bounds at 300 DPI.<br><u>Output:</u> Array coordinates linked to raw alphanumeric scans.</div>", unsafe_allow_html=True)
    st.markdown("<div class='flow-arrow'>⬇</div>", unsafe_allow_html=True)
    st.markdown("<div class='glowing-box' style='text-align: left;'><h3>2. CLEANSER MODULE</h3><u>Usage:</u> Scours raw input maps for noise patterns and irrelevant characters to normalize tracking matrices.<br><u>Output:</u> Sanitized text payload arrays.</div>", unsafe_allow_html=True)
    st.markdown("<div class='flow-arrow'>⬇</div>", unsafe_allow_html=True)
    st.markdown("<div class='glowing-box' style='text-align: left;'><h3>3. ENTITY DETECTOR</h3><u>Usage:</u> Hybrid NLP/Regex engine isolating NDA contracts, financials, properties, and sensitive PII keys.<br><u>Output:</u> Object clusters mapping words to categorization strings.</div>", unsafe_allow_html=True)
    st.markdown("<div class='flow-arrow'>⬇</div>", unsafe_allow_html=True)
    st.markdown("<div class='glowing-box' style='text-align: left;'><h3>4. POLICY ENGINE</h3><u>Usage:</u> Enforces Bayesian differential probabilities + Legal framework masking onto targeted objects.<br><u>Output:</u> Deterministic threat vectors and masking demands.</div>", unsafe_allow_html=True)
    st.markdown("<div class='flow-arrow'>⬇</div>", unsafe_allow_html=True)
    st.markdown("<div class='glowing-box' style='text-align: left;'><h3>5. PDF MASKING VAULT</h3><u>Usage:</u> Overrides math matrices organically into native geometric constraints targeting absolute bounds.<br><u>Output:</u> The final encrypted immutable PDF payload.</div>", unsafe_allow_html=True)
    
    st.markdown("---")
    st.markdown("### DATA FAQ MATRIX")
    
    with st.expander("Q1: How is the 'data_object' used natively across modules?"):
        st.write("The `data_object.py` exposes a single source of truth called `PipelineState`. As the document jumps from `ocr.py` to `policy_engine.py`, the pipeline state never drops schema. It strictly updates an internal `state.data` JSON, mapping characters back to coordinate bounding boxes sequentially.")
    
    with st.expander("Q2: What is the Model Context Protocol (MCP) Backend?"):
        st.write("The architecture exposes an out-of-band execution matrix via `mcp_server.py`. AI Assistants and external LLMs can interface directly natively with this GDPR pipeline via secure protocol requests, while this Streamlit application functions as a visual debugging dashboard parallel to that capacity.")
        
    with st.expander("Q3: Does the PDF actually permanently erase my data?"):
        st.write("Yes. Applying `[ VAULTED ]` tags through PyMuPDF executes a strict irreversible layer destruction command (`apply_redactions`) on the source coordinates. It physically mutates the bytes, meaning no metadata recovery logic can reconstruct the source string.")
