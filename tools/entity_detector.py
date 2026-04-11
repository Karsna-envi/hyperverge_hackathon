import json
import re
import argparse
import spacy
from typing import List, Dict, Any, Tuple
try:
    from data_object import PipelineState
except ImportError:
    from tools.data_object import PipelineState

class EntityDetectorModule:
    """Hybrid Entity Detection Module (Regex + SpaCy + Rule-based)"""
    
    def __init__(self):
        # Load SpaCy model
        print("Loading SpaCy NLP model 'en_core_web_sm'...")
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("Model not found. In a real environment, please run: python -m spacy download en_core_web_sm")
            self.nlp = None

        # Domain Classification Keywords
        self.DOMAIN_KEYWORDS = {
            "HEALTH": ["hospital", "patient", "medical", "clinic", "diagnosis", "doctor", "health", "treatment", "prescription", "nhs", "medicare", "physician", "blood"],
            "FINANCE": ["bank", "financial", "loan", "deposit", "transaction", "credit", "debit", "account", "mortgage", "tax", "audit", "treasury", "revenue", "ledger"],
            "CORPORATE": ["employee", "employer", "hr ", "corporate", "company", "manager", "department", "payroll", "enterprise", "vendor", "contractor"],
            "EDUCATION": ["student", "university", "school", "college", "course", "grade", "campus", "tuition", "academic", "enrollment", "faculty", "alumni"],
            "LEGAL": ["court", "lawyer", "attorney", "judge", "plaintiff", "defendant", "litigation", "jurisdiction", "affidavit", "testimony", "tribunal"]
        }

        self.REGEX_PATTERNS = {
            # IDENTIFIERS & KYC DATA
            "EMAIL": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b',
            "PHONE": r'\b(?:\+?\d{1,3})?(?:[\s\-. (]*\d){10}(?: *x\d+)?\b',
            "SSN": r'\b\d{3}-\d{2}-\d{4}\b',
            "DOB": r'(?i)\b(?:DOB|Date\s+of\s+Birth|Birth\s*Date|Born\s*(?:On)?|D\.O\.B\.?)[\s:]*([0-9]{1,4}[-/\.][0-9]{1,2}[-/\.][0-9]{2,4}|[A-Za-z]{3,9}\s+\d{1,2}(?:st|nd|rd|th)?(?:,\s*)?\d{4}|\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}(?:,\s*)?\d{4})\b',
            "PASSPORT": r'\b[A-Z]{1,2}[0-9]{7,8}\b',
            "PAN_CARD": r'\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b',
            "AADHAAR": r'\b\d{4}\s?\d{4}\s?\d{4}\b',
            "VOTER_ID": r'\b[A-Z]{3}[0-9]{7}\b',
            "DRIVING_LICENSE": r'(?i)\b(?:Driver\'?s? License|DL No|License Number)[\s:]*([A-Z0-9\-\s]{5,16})\b',
            "NATIONAL_ID": r'(?i)\b(?:National ID|NID|Citizen ID)[\s:]*([A-Z0-9\-\s]{5,20})\b',
            "STUDENT_ID": r'(?i)\b(?:Student\s*ID|Enrollment\s*No|Roll\s*No|Matriculation\s*No)[\s:=]+([A-Za-z0-9\-\_]{4,15})\b',
            
            # DEMOGRAPHIC / SENSITIVE PII
            "GENDER": r'(?i)\b(?:Gender|Sex|Sexuality)[\s:]*(Male|Female|Non-Binary|Other|M|F)\b',
            "MARITAL_STATUS": r'(?i)\b(?:Marital\s+Status|Civil\s+Status)[\s:]*(Single|Married|Divorced|Widowed)\b',
            "NATIONALITY": r'(?i)\b(?:Nationality|Citizenship|Country\s+of\s+Origin)[\s:]*([A-Za-z\s\-]{3,20})\b',
            "RELIGION": r'(?i)\b(?:Religion|Belief|Faith)[\s:]*([A-Za-z\s\-]{3,20})\b',
            "RACE_ETHNICITY": r'(?i)\b(?:Race|Ethnicity|Origin|Descent)[\s:]*([A-Za-z\s\-]{3,20})\b',
            
            # FINANCIAL DATA
            "FINANCIAL": r'\$\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})?\b',
            "INCOME_AMOUNT": r'(?i)\b(?:Salary|Income|CTC|Revenue|Turnover|Net\s+Worth|Asset(?:s)?|Earnings|Wage(?:s)?|Compensation|Remuneration)\s*[:=]\s*([\$€£₹]?\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})?[kKmMbB]?)\b',
            "DEBT_EXPENSE": r'(?i)\b(?:Expense|Loss|Debt|Mortgage|Loan\s+Amount|Liability|Outgoing)\s*[:=]\s*([\$€£₹]?\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})?[kKmMbB]?)\b',
            "CREDIT_CARD": r'\b(?:\d[ -]*?){13,16}\b',
            "CVV": r'(?i)\b(?:CVV|CVC|CID)\D*(\d{3,4})\b',
            "CARD_EXPIRY": r'(?i)\b(?:Exp(?:iry)?(?: Date)?|Valid (?:Thru|From))[\s:]*(\d{2}[/-]\d{2,4})\b',
            "IBAN": r'\b[A-Z]{2}[0-9]{2}(?:\s?[a-zA-Z0-9]{4}){4}(?:\s?\d{1,3})?\b',
            "ACCOUNT_NUMBER": r'(?i:\b(?:Account|A[/\\]?C|Acc)\b\s*(?:Number|No\.?|#)?\s*[:=\-]*\s*)([A-Za-z0-9][A-Za-z0-9\s\-]{6,25})\b',
            "ROUTING_NUMBER": r'(?i)\b(?:Routing|RTN|ABA)\s*(?:Number|No\.?|#)?\s*[:\-]?\s*(\d{9})\b',
            "SWIFT_BIC": r'(?i)\b(?:SWIFT|BIC)(?:[\s:]*(?:code)?)?[\s:]+([A-Z0-9]{8,11})\b',
            "TRANSACTION_NUMBER": r'(?i)\b(?:Transaction|Txn|Transfer|Reference)\s*(?:Number|No\.?|ID|#)?\s*[:\-]?\s*([A-Z0-9\-\_]{8,24})\b',
            "IFSC_CODE": r'\b[A-Z]{4}0[A-Z0-9]{6}\b',
            "MICR_CODE": r'(?i)\b(?:MICR)[\s:]*(\d{9})\b',
            "SORT_CODE": r'(?i)\b(?:Sort\s+Code)[\s:]*(\d{2}[\s-]?\d{2}[\s-]?\d{2})\b',
            "BSB_NUMBER": r'(?i)\bBSB[\s:]*(\d{3}[\s-]?\d{3})\b',
            "TAX_ID": r'(?i)\b(?:Tax ID|EIN|TIN)[\s:]*(\d{2}-\d{7})\b',
            "VAT_NUMBER": r'(?i)\b(?:VAT|TVA|IVA|BTW)\s*(?:Number|No\.?|#)?[\s:]*([A-Z]{2}[A-Za-z0-9\-\.]{2,15})\b',
            "COMPANY_REGISTRATION": r'(?i)\b(?:Company Reg(?:istration)? No|CRN|CIN)[\s:]*([A-Za-z0-9\-\_]{6,21})\b',
            "ISIN_CODE": r'(?i)\b(?:ISIN)[\s:]*([A-Z]{2}[A-Za-z0-9]{9}[0-9])\b',
            "CUSIP_CODE": r'(?i)\b(?:CUSIP)[\s:]*([A-Za-z0-9]{9})\b',
            "LEI_CODE": r'(?i)\b(?:LEI(?: Code)?)[\s:]*([A-Za-z0-9]{18}\d{2})\b',
            "UPI_ID": r'\b[a-zA-Z0-9.\-_]{2,256}@[a-zA-Z]{2,64}\b',
            "CRYPTO_WALLET": r'\b(?:bc1|[13])[a-zA-HJ-NP-Z0-9]{25,39}\b|\b0x[a-fA-F0-9]{40}\b',
            "CHEQUE_NUMBER": r'(?i)\b(?:Cheque|Check)\s*(?:Number|No\.?|#)?[\s:]*\b(\d{6})\b',
            "LOAN_ACCOUNT": r'(?i)\b(?:Loan\s+A/?C|Loan\s+Acc(?:ount)?)[\s:]*([A-Za-z0-9\-\s]{5,20})\b',
            "DEMAT_ACCOUNT": r'(?i)\b(?:Demat|DP\s+ID|Client\s+ID)[\s:]*(\d{8,16})\b',
            "MUTUAL_FUND_FOLIO": r'(?i)\b(?:Folio[\sNo.:]*)(\d{5,15})\b',
            "INSURANCE_POLICY": r'(?i)\b(?:Insurance(?: Policy)?|Policy Number)[\s:]*([A-Za-z0-9\-\_]{5,20})\b',

            # ORGANIZATIONAL & CORPORATE DATA
            "EMPLOYEE_ID": r'(?i)\b(?:Employee\s*ID|Emp\s*ID|Staff\s*ID|Badge\s*No)[\s=:]+([A-Za-z0-9\-\_]{4,15})\b',
            "CONTRACT_NUMBER": r'(?i)\b(?:Contract\s*No|Agreement\s*No|PO\s*Number|Purchase\s*Order)[\s=:]+([A-Za-z0-9\-\_]{5,20})\b',
            "PATENT_NUMBER": r'(?i)\b(?:Patent\s*No|Patent\s*Number)[\s=:]+([A-Za-z0-9,\-]{6,15})\b',
            "COST_CENTER": r'(?i)\b(?:Cost\s*Center|Dept\s*Code|Department\s*ID)[\s=:]+([A-Za-z0-9\-\_]{3,10})\b',
            "PROJECT_CODE": r'(?i)\b(?:Project\s*Code|Project\s*ID|Code\s*Name)[\s=:]+([A-Za-z0-9\-\_]{3,20})\b',

            # HEALTH & MEDICAL DATA
            "HEALTH_ID": r'(?i)\b(?:NHS|Medicare|Health\s*ID|Beneficiary\s*(?:Number|No|ID)?|Patient\s*(?:ID|No\.?))[\s:=-]*([A-Za-z0-9\s\-]{6,20})\b',
            "BLOOD_GROUP": r'(?i)\b(?:Blood Type|Blood Group)[\s:]*(A|B|AB|O)[\+\-]\b',
            "MEDICAL_CONDITION": r'(?i)\b(?:Diagnosis|Disease|Illness|Condition|Disorder|Symptom(?:\s+Summary)?)[\s:]+([A-Za-z\s\-]{3,30})\b',
            "MEDICATION": r'(?i)\b(?:Medication|Prescription|Drug|Dose|Rx|Pills)[\s:]+([A-Za-z0-9\s\.\-]{3,30})\b',
            "TREATMENT": r'(?i)\b(?:Treatment|Therapy|Procedure|Surgery|Operation)[\s:]+([A-Za-z\s\-]{3,30})\b',
            "ICD_CODE": r'(?i)\bICD(?:-10)?[\s:]*([A-TV-Z][0-9][0-9AB]\.?[0-9A-TV-Z]{0,4})\b',

            # SECURITY & DIGITAL
            "PASSWORD": r'(?i)\b(?:Password|Passwd|Pwd|Passcode|Secret)[\s=:]+([^\s]{5,25})\b',
            "PIN_CODE": r'(?i)\b(?:PIN)[\s:]*(\d{4,6})\b',
            "API_KEY": r'(?i)\b(?:API[-_]?KEY|Auth(?:orization)?)[\s:=]+([A-Za-z0-9\-_]{16,64})\b',
            "JWT_TOKEN": r'\beyJ[A-Za-z0-9\-_]*[\.\s]*[A-Za-z0-9\-_]*[\.\s]*[A-Za-z0-9\-_]*\b',
            "AWS_ACCESS_KEY": r'\bAKIA[0-9A-Z]{16}\b',
            "AWS_SECRET_KEY": r'(?i)\b(?:AWS_SECRET|SECRET_ACCESS_KEY)[\s:=]+([a-zA-Z0-9/+=]{40})\b',
            "GITHUB_TOKEN": r'\b(?:ghp|gho|ghu|ghs|ghr)_[a-zA-Z0-9]{36}\b',
            "SLACK_TOKEN": r'\bxox[baprs]-[0-9]{10,13}-[a-zA-Z0-9]{24}\b',
            "OAUTH_BEARER": r'(?i)\b(?:Bearer|OAuth|Token)[\s:=]+([A-Za-z0-9\-\._~+\/]+=*)\b',
            "PRIVATE_KEY": r'(?i)(-----BEGIN (?:[A-Z\s]+)?PRIVATE KEY-----.*?-----END (?:[A-Z\s]+)?PRIVATE KEY-----)',
            "PUBLIC_CERTIFICATE": r'(?i)(-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----)',
            "MAC_ADDRESS": r'\b(?:[0-9A-Fa-f]{2}[:-]?\s*){5}(?:[0-9A-Fa-f]{2})\b',
            "IP_ADDRESS": r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b|\b(?:[A-Fa-f0-9]{1,4}[:\s]*){7}[A-Fa-f0-9]{1,4}\b|\b(?:[A-Fa-f0-9]{1,4}[:\s]*)*::(?:[A-Fa-f0-9]{1,4}[:\s]*)*\b',
            "IMEI_NUMBER": r'(?i)\b(?:IMEI|MEID|ESN)[\s:=]+(\d{15,17})\b',
            "UUID": r'\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b',
            "SESSION_COOKIE": r'(?i)\b(?:SessionID|Cookie|PHPSESSID|JSESSIONID|auth_token)[\s=:]+([A-Za-z0-9\-\_]{16,128})\b',
            "BIOMETRIC_DATA": r'(?i)\b(?:Fingerprint|Iris\s+Scan|Face\s+ID|Voice\s+Print|Retina|Biometric)[\s:=]+([A-Za-z0-9\-_]+)\b',
            
            # OTHER PI & GEOLOCATION
            "ADDRESS": (
                r'\b(?:\d{1,5}[a-zA-Z]?\s+)?(?:(?:[Nn]orth|[Ss]outh|[Ee]ast|[Ww]est|[NSEWnsew]{1,2})\.?\s+)?'
                r'(?:[A-Z][A-Za-z0-9#.-]*\s+){1,5}'
                r'\b(?:[Ss]treet|[Ss]t|[Aa]venue|[Aa]ve|[Bb]oulevard|[Bb]lvd|[Rr]oad|[Rr]d|[Ll]ane|[Ll]n|'
                r'[Dd]rive|[Dd]r|[Cc]ourt|[Cc]t|[Ss]quare|[Ss]q|[Pp]lace|[Pp]l|[Pp]arkway|[Pp]kwy|[Ww]ay|'
                r'[Cc]ircle|[Cc]ir|[Hh]ighway|[Hh]wy|[Pp]laza|[Pp]ark)\b\.?'
                r'(?:\s+(?:[Aa]pt|[Aa]partment|[Ss]uite|[Ss]te|[Uu]nit|[Bb]ldg|[Bb]uilding|[Ff]loor|[Ff]l|'
                r'[Rr]oom|[Rr]m|#)\.?\s*[A-Za-z0-9-]+)?'
                r'(?:,\s*[A-Z][A-Za-z\s.-]+)?(?:,\s*[A-Z]{2}\s+\d{5}(?:-\d{4})?)?'
                r'|\b(?:[Pp]\.?\s*[Oo]\.?\s*[Bb]ox|[Pp]ost\s*[Oo]ffice\s*[Bb]ox)\s+\d+\b'
                r'(?:,\s*[A-Z][A-Za-z\s.-]+)?(?:,\s*[A-Z]{2}\s+\d{5}(?:-\d{4})?)?'
                r'|\b(?:[A-Z][A-Za-z0-9#.-]*\s+){1,5}\b(?:[Ss]trasse|[Ss]tr|[Gg]asse|[Ww]eg|[Pp]latz)\b\.?\s+\d{1,5}[a-zA-Z]?\b'
            ),
            "GPS_COORDINATES": r'(?i)\b(?:Lat(?:itude)?|Lng|Longitude|Location|GPS)[\s:=]*([\-+]?\d{1,3}\.\d{3,8}[,\s]+[\-+]?\d{1,3}\.\d{3,8})\b',
            "SOCIAL_MEDIA_HANDLE": r'(?i)\b(?:Twitter|Instagram|LinkedIn|Snapchat|Telegram|TikTok|Facebook|Handle|IG)[\s:=]+@?([A-Za-z0-9_\.]{3,30})\b',
            
            # GENERIC IDs (MAPPED DYNAMICALLY)
            "GENERIC_ID": r'(?i)\b(?:ID|Identification|No\.?|Number|Ref\.?|Reference)[\s=:]+([A-Za-z0-9\-\_]{4,15})\b',
            
            # EXPLICIT FORM PATTERNS (CATCH-ALL) - Explicitly bound to key-value separation to prevent organic text noise
            "FIRST_NAME": r'(?i:\b(?:First\s+Name|Given\s+Name|F\.?\s*Name|Forename|Fname)\s*[:=]+\s*)([A-Z][a-z]+)\b',
            "LAST_NAME": r'(?i:\b(?:Last\s+Name|Surname|Family\s+Name|L\.?\s*Name|Lname)\s*[:=]+\s*)([A-Z][a-z]+)\b',
            "FULL_NAME": r'(?i:\b(?:Name|Customer|Client|Patient|Beneficiary|Employee|Participant|Member|User|Account\s*Holder|Full\s+Name)\s*[:=]+\s*)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b',
            "DATE_GENERIC": r'(?i:\b(?:Date|Signed\s+On|Dated|Creation\s+Date|Transaction\s+Date|DOB|Birth)\s*[:=]+\s*)(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b',
            "AGE_GENERIC": r'(?i:\b(?:Age|Years\s+Old|Age\s+in\s+Years)\s*[:=]+\s*)(\d{1,3})\b',
            "EMPLOYMENT_STATUS": r'(?i:\b(?:Employment\s+(?:Status|Type)|Occupation|Job\s+Title|Designation|Profession|Role)\s*[:=]+\s*)([A-Za-z\-]+)\b'
        }

        # Custom Rule Patterns
        self.CUSTOM_PATTERNS = {
            "LICENSE_PLATE": r'\b[A-Z]{2}[- ]?\d{1,2}[- ]?(?:[A-Z]{1,2})?[- ]?\d{4}\b',
            "VIN": r'\b[A-HJ-NPR-Z0-9]{17}\b',
            "PARTY": r'\b(?:[A-Z][A-Za-z0-9_]+[\s_]+)*(?:[A-Z][A-Za-z0-9_]+)[\s_]+(?:Corporation|Corp\.?|Inc\.?|LLC|Ltd\.?|Limited|Company|Co\.?)\b'
        }
        
        # GDPR PII Definition List
        self.PII_LABELS = {
            # Identification & KYC
            "PERSON", "EMAIL", "PHONE", "SSN", "DOB", "PASSPORT", "PAN_CARD", "AADHAAR", 
            "DRIVING_LICENSE", "VOTER_ID", "NATIONAL_ID", "STUDENT_ID",
            
            # Demographics
            "GENDER", "MARITAL_STATUS", "NATIONALITY", "RELIGION", "RACE_ETHNICITY",
            
            # Financial & Tax
            "FINANCIAL", "INCOME_AMOUNT", "DEBT_EXPENSE", "CREDIT_CARD", "CVV", "CARD_EXPIRY", 
            "IBAN", "ACCOUNT_NUMBER", "ROUTING_NUMBER", "SWIFT_BIC", "IFSC_CODE", "MICR_CODE", 
            "SORT_CODE", "BSB_NUMBER", "TAX_ID", "VAT_NUMBER", "COMPANY_REGISTRATION",
            "ISIN_CODE", "CUSIP_CODE", "LEI_CODE", "UPI_ID", "CRYPTO_WALLET", "CHEQUE_NUMBER", 
            "LOAN_ACCOUNT", "DEMAT_ACCOUNT", "MUTUAL_FUND_FOLIO", "INSURANCE_POLICY",
            
            # Healthcare (Extremely Sensitive PII only, retain jargon)
            "HEALTH_ID",
            
            # Security & Digital/Hardware
            "PASSWORD", "PIN_CODE", "API_KEY", "JWT_TOKEN", "AWS_ACCESS_KEY", "AWS_SECRET_KEY",
            "GITHUB_TOKEN", "SLACK_TOKEN", "OAUTH_BEARER", "PRIVATE_KEY", "PUBLIC_CERTIFICATE", 
            "MAC_ADDRESS", "IP_ADDRESS", "IMEI_NUMBER", "UUID", "SESSION_COOKIE", "BIOMETRIC_DATA",
            
            # Organizational & Corporate
            "EMPLOYEE_ID", "CONTRACT_NUMBER", "PATENT_NUMBER", "COST_CENTER", "PROJECT_CODE",
            
            # Location/Property/Web
            "ADDRESS", "LICENSE_PLATE", "VIN", "GPS_COORDINATES", "SOCIAL_MEDIA_HANDLE",
            
            "GENERIC_ID", "CASE_NUMBER"
        }

    def luhn_checksum(self, digits: str) -> bool:
        digits = re.sub(r'\D', '', digits)
        if not digits: return False
        checksum = 0
        double = False
        for i in range(len(digits) - 1, -1, -1):
            num = int(digits[i])
            if double:
                num *= 2
                if num > 9: num -= 9
            checksum += num
            double = not double
        return checksum % 10 == 0
        
    def is_valid_ip(self, ip: str) -> bool:
        if ":" in ip: return True # Bypass strict syntax check for IPv6
        parts = ip.split('.')
        if len(parts) != 4: return False
        return all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)

    def _identify_domain(self, text: str) -> str:
        text_lower = text.lower()
        domain_scores = {domain: 0 for domain in self.DOMAIN_KEYWORDS}
        for domain, keywords in self.DOMAIN_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    domain_scores[domain] += text_lower.count(kw)
        
        best_domain = max(domain_scores, key=domain_scores.get)
        return best_domain if domain_scores[best_domain] > 0 else "GENERAL"

    def process(self, state: PipelineState):
        state.add_log("EntityDetectorModule", "Started", "Detecting entities across pages")
        total_entities = 0

        for page in state.data.get("pages", []):
            page_num = page.get("page_number")
            words_to_process = page.get("cleaned_words", page.get("words", []))
            
            if not words_to_process:
                continue
                
            # Build full page text and character-to-word mapping
            page_text = ""
            char_to_word = {}
            word_list = []
            
            for word in words_to_process:
                start_idx = len(page_text)
                word_text = word.get("text", "")
                if not word_text: continue
                
                page_text += word_text + " "
                end_idx = len(page_text) - 1 # EXclude space
                
                word_list.append(word)
                for i in range(start_idx, end_idx):
                    char_to_word[i] = word

            found_entities = []
            occupied_indices = set()
            
            # Detect primary business domain of the page
            doc_domain = self._identify_domain(page_text)

            # 1. Regex Detection & Checksums
            all_candidates = []
            
            for label, pattern in self.REGEX_PATTERNS.items():
                for match in re.finditer(pattern, page_text):
                    if match.lastindex:
                        start, end = match.start(match.lastindex), match.end(match.lastindex)
                        text_val = match.group(match.lastindex)
                    else:
                        start, end = match.start(), match.end()
                        text_val = match.group()
                    
                    # Cryptographic Validation
                    if label in ["CREDIT_CARD", "IMEI_NUMBER"]:
                        if not self.luhn_checksum(text_val):
                            continue
                    elif label == "IP_ADDRESS":
                        if not self.is_valid_ip(text_val):
                            continue
                            
                    # DYNAMIC DOMAIN MAPPING FOR GENERIC IDs
                    final_label = label
                    if label == "GENERIC_ID":
                        if doc_domain == "HEALTH": final_label = "HEALTH_ID"
                        elif doc_domain == "CORPORATE": final_label = "EMPLOYEE_ID"
                        elif doc_domain == "EDUCATION": final_label = "STUDENT_ID"
                        elif doc_domain == "FINANCE": final_label = "ACCOUNT_NUMBER"
                        elif doc_domain == "LEGAL": final_label = "CASE_NUMBER"
                    elif label in ["FIRST_NAME", "LAST_NAME", "FULL_NAME", "EMPLOYMENT_STATUS"]:
                        final_label = "PERSON"
                    elif label in ["DATE_GENERIC", "AGE_GENERIC"]:
                        final_label = "DOB"
                    
                    all_candidates.append((100, "REGEX", final_label, text_val, start, end))

            # 2. Custom Rule Detection
            for label, pattern in self.CUSTOM_PATTERNS.items():
                for match in re.finditer(pattern, page_text):
                    if match.lastindex:
                        start, end = match.start(match.lastindex), match.end(match.lastindex)
                        text_val = match.group(match.lastindex)
                    else:
                        start, end = match.start(), match.end()
                        text_val = match.group()
                    all_candidates.append((90, "CUSTOM_RULE", label, text_val, start, end))

            # 3. NLP Detection with Spatial Heuristic Heading Suppression
            if self.nlp:
                doc = self.nlp(page_text)
                for ent in doc.ents:
                    if ent.label_ in ["PERSON", "ORG", "GPE", "DATE", "TIME", "FAC", "LOC", "MONEY", "LAW"]:
                        start, end = ent.start_char, ent.end_char
                        ent_text_clean = ent.text.strip()
                        
                        # Filter obvious False Positives
                        if ent_text_clean.isdigit() and ent.label_ != "DATE": continue
                        if ent_text_clean.upper() in ["CVV", "CVC", "CID", "PIN", "ID"]: continue
                        
                        # Remove strict false positives in SpaCy's parsing (Legal headers, cookies, verbs)
                        lower_val = ent_text_clean.lower()
                        fp_noise = {
                            "liability", "confidentiality", "dispute", "resolution", 
                            "effective", "guarantee", "product", "service", "agreement", 
                            "party", "parties", "client", "customer", "this", "legal",
                            "lesson", "objective", "target", "course", "audience",
                            "understand", "software", "hardware", "tool", "solution",
                            "incident", "id", "schedule", "limits", "terms", "signatures", 
                            "field", "date", "time", "type", "description", "assessment", 
                            "status", "payment", "due", "st.", "st", "hospital", "patient", "dob",
                            "contact", "email", "location", "diagnosis", "medication", "prescribed",
                            "condition", "stabilized", "administering", "heparin", "discharge", "notes",
                            "attending", "physician", "final"
                        }
                        # Explicit Form Blocklist: If ANY word inside the entity is a form structure word, ban it.
                        is_fp = False
                        for w in lower_val.split():
                            if w in fp_noise: is_fp = True
                        if is_fp or lower_val.startswith("path="):
                            continue
                        if ent.label_ == "LAW":
                            continue
                            
                        # LayoutParser-like Heuristic: Heading Suppression
                        # If the text is short, ends with colon, or is isolated title case, ban SpaCy
                        words = ent_text_clean.split()
                        if len(words) <= 4 and (ent_text_clean.endswith(':') or ent_text_clean.istitle()):
                            # Suppress mapping inside headers
                            continue
                        
                        # Contract & NDA Entity Mapping Rules
                        final_label = ent.label_
                        if final_label == "ORG": 
                            final_label = "PARTY"
                        elif final_label == "GPE": 
                            final_label = "JURISDICTION"
                        elif final_label in ["LOC", "FAC"]:
                            final_label = "ADDRESS"
                        elif final_label == "MONEY":
                            final_label = "FINANCIAL"
                        elif final_label == "PERSON":
                            final_label = "PERSON"
                        elif final_label in ["DATE", "TIME"]:
                            if any(x in ent_text_clean.lower() for x in ["month", "year", "days", "term"]):
                                final_label = "TERM"
                            else:
                                final_label = "EFFECTIVE_DATE"
                                
                        all_candidates.append((50, "NLP", final_label, ent.text, start, end))

            # Non-Maximal Suppression (NMS)
            all_candidates.sort(key=lambda x: (x[0], x[5] - x[4]), reverse=True)
            found_entities = []
            occupied_indices = set()
            
            for cand in all_candidates:
                priority, source, label, text_val, start, end = cand
                
                # Check for geometric coordinate overlap in string space
                overlap = len(set(range(start, end)).intersection(occupied_indices))
                if overlap == 0:
                    found_entities.append((source, label, text_val, start, end))
                    occupied_indices.update(range(start, end))

            # Deduplicate and register entities
            mapped_words_refs = []
            
            for source, label, text_val, start_idx, end_idx in found_entities:

                # Resolve BBox from characters
                involved_words = []
                for i in range(start_idx, end_idx):
                    if i in char_to_word and id(char_to_word[i]) not in [id(w) for w in involved_words]:
                        involved_words.append(char_to_word[i])
                        mapped_words_refs.append(id(char_to_word[i]))
                        
                if not involved_words:
                    continue  # Should rarely happen
                
                # Remove massive single-rectangle spanning block
                # Instead, pass granular multiline word_bboxes to the engine natively
                word_bboxes = [w.get("bbox") for w in involved_words if w.get("bbox")]
                merged_bbox = self._merge_bboxes(word_bboxes)
                avg_conf = sum(w.get("confidence", 100) for w in involved_words) / len(involved_words)
                
                # Assign to PII category if GDPR sensitive
                category = "PII" if label in self.PII_LABELS else "CONTRACT_DATA"
                
                # Register in state with native array tracking
                state.add_entity(
                    page_number=page_num,
                    entity_type=label,
                    value=text_val.strip(),
                    bbox=merged_bbox,
                    confidence=float(avg_conf),
                    category=category,
                    word_bboxes=word_bboxes
                )
                total_entities += 1
                
            # Guarantee 1-to-1 Mapping: Tag unmatched words as NON_ENTITY
            for word in word_list:
                if id(word) not in mapped_words_refs:
                    state.add_entity(
                        page_number=page_num,
                        entity_type="NON_ENTITY",
                        value=word.get("text", ""),
                        bbox=word.get("bbox", [0,0,0,0]),
                        confidence=100.0,
                        category="OTHER_DATA"
                    )
                
        print(f"[EntityDetectorModule] Processing complete. Detected {total_entities} global entities.")
        state.add_log("EntityDetectorModule", "Completed", f"Detected {total_entities} entities")

    def _merge_bboxes(self, bboxes: List[List[float]]) -> List[float]:
        if not bboxes: return [0, 0, 0, 0]
        # Bbox format typically [x, y, w, h] or similar depending on extract.
        # Assuming [x, y, w, h]:
        x_min = min(b[0] for b in bboxes)
        y_min = min(b[1] for b in bboxes)
        x_max = max(b[0] + b[2] for b in bboxes)
        y_max = max(b[1] + b[3] for b in bboxes)
        return [x_min, y_min, x_max - x_min, y_max - y_min]


class EntityDetectorOrchestrator:
    """CLI Runner for the Entity Detector Tool."""
    def __init__(self):
        self.detector = EntityDetectorModule()
        
    def process_file(self, input_json_path: str, output_json_path: str):
        with open(input_json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        state = PipelineState()
        state.data = data
        
        self.detector.process(state)
        
        with open(output_json_path, 'w', encoding='utf-8') as f:
            json.dump(state.to_json(), f, indent=4)
            
        return state.to_json()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tool for detecting entities via Regex, NLP, and rules.")
    parser.add_argument("--input", default=r"output\cleaned.json", help="Path to input JSON file from OCR/Cleanser stage")
    parser.add_argument("--output", default=r"output\entities.json", help="Path to output JSON file")
    
    args = parser.parse_args()
    
    orchestrator = EntityDetectorOrchestrator()
    result = orchestrator.process_file(args.input, args.output)
    
    entities = result.get("global_entities", [])
    
    print("\n===== DETECTED OTHER DATA (NON-ENTITIES) =====")
    other_entities = [e for e in entities if e['category'] == 'OTHER_DATA']
    print(f"Successfully mapped {len(other_entities)} unclassified words to [NON_ENTITY] blocks.")
    if len(other_entities) <= 20: 
        for e in other_entities: print(f"  -> {e['value']}")
    else:
        print("  -> (List too long for terminal, check 'entities.json' for the full 1-to-1 word grid!)")

    print("\n===== DETECTED PII (GDPR REGULATED) =====")
    pii_entities = [e for e in entities if e['category'] == 'PII']
    for e in pii_entities:
        print(f"[{e['type']}] {e['value']} (Conf: {e['confidence']:.2f})")
        
    print("\n===== DETECTED CONTRACT DATA =====")
    contract_entities = [e for e in entities if e['category'] == 'CONTRACT_DATA']
    for e in contract_entities:
        print(f"[{e['type']}] {e['value']} (Conf: {e['confidence']:.2f})")
    print("=========================================\n")
    
    print(f"Success. Entities appended and output written to {args.output}")
