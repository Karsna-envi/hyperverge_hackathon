import json
import argparse
import os
try:
    from data_object import PipelineState
except ImportError:
    from tools.data_object import PipelineState

class BayesianRiskEvaluator:
    """Computes the statistical combinatorial probability of a severe compliance breach."""
    def __init__(self, gdpr_map: dict, epsilon: float = 1.0, k_anonymity: int = 5):
        self.gdpr_map = gdpr_map
        self.epsilon = epsilon
        self.k_anonymity = k_anonymity

    def evaluate(self, entities):
        # Base drift probability shifted by strictness of k-anonymity demand
        p_base_breach = min(0.99, 0.05 * (self.k_anonymity / 5.0))
        p_not_breach = 1.0 - p_base_breach
        
        critical_flags = 0
        
        for ent in entities:
            if ent.get('category') == "OTHER_DATA" or ent.get('category') == "CONTRACT_DATA":
                continue
                
            e_type = ent.get('type')
            
            if e_type in self.gdpr_map:
                # Add probabilistic risk of exposure based on sensitivity
                p_ent = self.gdpr_map[e_type].get('risk_probability', 0.01)
                
                # DIFFERENTIAL PRIVACY MODIFIER: Epsilon regulates privacy budget
                # Smaller epsilon = stricter privacy budget = aggressively inflates risk values
                modifier = 1.0 / max(0.1, self.epsilon)
                p_ent_adj = min(0.99, p_ent * modifier)
                
                # Combine multiplicative probabilities: Product(1 - P)
                p_not_breach *= (1.0 - p_ent_adj)
                
                if p_ent_adj >= 0.80:
                    critical_flags += 1
            else:
                p_not_breach *= (1.0 - (0.05 / max(0.1, self.epsilon))) # drift risk scaled by epsilon
                
        # Ultimate probability that this document causes a PII breach if leaked
        p_breach = 1.0 - max(0.0, p_not_breach)
        
        if p_breach > 0.99 or critical_flags >= 1:
            level = "CRITICAL (QUARANTINE_REQUIRED)"
        elif p_breach > 0.85:
            level = "HIGH RISK"
        elif p_breach > 0.50:
            level = "MEDIUM RISK"
        else:
            level = "LOW RISK"
            
        return {
            "threat_probability": round(p_breach * 100, 2),
            "threat_level": level,
            "critical_flags": critical_flags,
            "privacy_parameters": {
                "epsilon": self.epsilon,
                "k_anonymity": self.k_anonymity
            }
        }

class PolicyEngineModule:
    """Hybrid Bayesian Engine tracking explicitly mapped GDPR rules."""
    def __init__(self, config_path: str = "config/gdpr_rules.json", epsilon: float = 1.0, k_anonymity: int = 5):
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Missing Regulatory Configuration: {config_path}")
            
        with open(config_path, "r", encoding="utf-8") as f:
            full_map = json.load(f)
            
        self.gdpr_rules = full_map.get("entity_enforcement_map", {})
        self.risk_evaluator = BayesianRiskEvaluator(self.gdpr_rules, epsilon, k_anonymity)
        
    def process(self, state: PipelineState, privacy_tier: str = "STANDARD"):
        entities = state.data.get("global_entities", [])
        
        # 1. Comprehensive Document Classification
        nda_keywords = {"TERM", "JURISDICTION", "EFFECTIVE_DATE", "PARTY", "ORGANIZATION", "CONTRACT_NUMBER"}
        medical_keywords = {"HEALTH_ID", "BLOOD_GROUP", "MEDICAL_CONDITION", "MEDICATION", "TREATMENT", "ICD_CODE"}
        financial_keywords = {"FINANCIAL", "INCOME_AMOUNT", "DEBT_EXPENSE", "CREDIT_CARD", "ACCOUNT_NUMBER", "TAX_ID", "CHEQUE_NUMBER"}
        
        is_nda = any(ent.get('type') in nda_keywords for ent in entities)
        is_medical = any(ent.get('type') in medical_keywords for ent in entities)
        is_financial = any(ent.get('type') in financial_keywords for ent in entities)
        
        if is_nda:
            state.add_log("PolicyEngine", "Context", "Detected NDA Legal Document")
            state.data["document_context"] = "NDA_AGREEMENT"
        elif is_medical:
            state.add_log("PolicyEngine", "Context", "Detected Medical Document")
            state.data["document_context"] = "MEDICAL_RECORD"
        elif is_financial:
            state.add_log("PolicyEngine", "Context", "Detected Financial Document / Bill")
            state.data["document_context"] = "FINANCIAL_BILL"
        else:
            state.data["document_context"] = "GENERAL_DOCUMENT"
        
        for ent in entities:
            # Bypass general text mappings completely so downstream can render safe layout manually
            if ent['category'] == "OTHER_DATA":
                continue
                
            # 2. Enforce explicit masking constraints legally over Business Data too!
            if ent['category'] == "CONTRACT_DATA":
                e_type = ent.get('type', '')
                
                # If we are in an NDA, business data parameters become strictly restricted.
                if is_nda:
                    if e_type == "TERM":
                        ent['policy_action'] = "MASK"
                        ent['gdpr_article'] = "NDA Confidentiality (Term Obfuscation)"
                    elif e_type == "JURISDICTION":
                        ent['policy_action'] = "REDACT"
                        ent['gdpr_article'] = "NDA Confidentiality (Territorial Masking)"
                    elif e_type == "EFFECTIVE_DATE":
                        ent['policy_action'] = "MASK"
                        ent['gdpr_article'] = "NDA Confidentiality (Timeframe Protection)"
                    elif e_type == "PARTY":
                        ent['policy_action'] = "ENCRYPT"
                        ent['gdpr_article'] = "NDA Confidentiality (Corporate Identity)"
                    else:
                        ent['policy_action'] = "MASK"
                        ent['gdpr_article'] = "NDA General Business Protection"
                else:
                    # Standard Non-NDA business logic
                    if e_type in ["TERM", "EFFECTIVE_DATE"]:
                        ent['policy_action'] = "MASK"
                        ent['gdpr_article'] = "Standard Business Obfuscation"
                    else:
                        ent['policy_action'] = "RETAIN"
                        ent['gdpr_article'] = "N/A (Public Business Data)"
                        
                continue
                
            # ENFORCE GDPR RULES - UNIVERSAL 100% MASKING FOR ALL PII ACROSS ALL DOCUMENTS
            e_type = ent['type']
            if e_type in self.gdpr_rules:
                rule = self.gdpr_rules[e_type]
                action = rule['policy_action']
                
                # Overriding any weak configuration boundaries to guarantee 100% strict visual GDPR encryption
                if action not in ["MASK", "REDACT", "ENCRYPT"]:
                    action = "MASK"
                
                ent['policy_action'] = action
                ent['gdpr_article'] = f"{rule['article']} (Universal PII Policy Enforced)"
            else:
                # Security failsafe for inherently sensitive data dynamically identified
                ent['policy_action'] = "MASK"
                ent['gdpr_article'] = "GDPR Article 4(1) - Generic Personal Data Failsafe"
                
        # Calculate hybrid Bayesian threat vector
        risk_profile = self.risk_evaluator.evaluate(entities)
        state.data["document_risk_profile"] = risk_profile
        
        state.add_log("PolicyEngine", "Completed", f"Processed Bayes Probability: {risk_profile['threat_probability']}% with Epsilon={self.risk_evaluator.epsilon}")

class PolicyOrchestrator:
    def process_file(self, input_path: str, output_path: str, epsilon: float, k_anonymity: int):
        if not os.path.exists(input_path):
            print(f"Error: {input_path} not found.")
            return {}
            
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        state = PipelineState()
        state.data = data
        
        engine = PolicyEngineModule(epsilon=epsilon, k_anonymity=k_anonymity)
        engine.process(state)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(state.to_json(), f, indent=4)
            
        return state.to_json()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="GDPR Bayesian Policy Engine")
    parser.add_argument("--input", default=r"output\entities.json", help="Input entity map")
    parser.add_argument("--output", default=r"output\policy_results.json", help="Output explicitly tagged definitions")
    parser.add_argument("--epsilon", type=float, default=1.0, help="Differential Privacy budget (e.g. 0.1 for high privacy, 10.0 for low privacy)")
    parser.add_argument("--k_anonymity", type=int, default=5, help="K-anonymity scaling factor threshold")
    args = parser.parse_args()
    
    orch = PolicyOrchestrator()
    res = orch.process_file(args.input, args.output, args.epsilon, args.k_anonymity)
    
    if not res:
        exit(1)
        
    risk = res.get("document_risk_profile", {})
    print(f"\n{'='*65}")
    print(f"[BAYESIAN ENGINE] DOCUMENT PRIVACY THREAT REPORT")
    print(f"{'='*65}")
    print(f"Differential Privacy EPSILON (e)       : {risk.get('privacy_parameters', {}).get('epsilon')}")
    print(f"Data Set K-ANONYMITY (k)       : {risk.get('privacy_parameters', {}).get('k_anonymity')}")
    print(f"-----------------------------------------------------------------")
    # Output context type
    print(f"[DOCUMENT CONTEXT]       : {risk.get('document_context', res.get('document_context', 'UNKNOWN'))}")
    print(f"[OVERALL THREAT LEVEL] : {risk.get('threat_level')}")
    print(f"[P(BREACH_PROBABILITY)]  : {risk.get('threat_probability')}%")
    print(f"[EXTREME VECTORS]      : {risk.get('critical_flags')} detected")
    print(f"{'='*65}\n")
    
    print(f"{'ACTION'.ljust(15)} | {'ENTITY TYPE'.ljust(20)} | {'GDPR LEGAL FRAMEWORK'}")
    print("-" * 80)
    for ent in res.get("global_entities", []):
        if ent['category'] == 'PII':
            act_str = f"[{ent['policy_action']}]".ljust(15)
            typ_str = f"{ent['type']}".ljust(20)
            art_str = f"{ent['gdpr_article']}"
            print(f"{act_str} | {typ_str} | {art_str}")
    
    print(f"\n[+] Explicit GDPR policies appended to pipeline without string-masking at {args.output}")
