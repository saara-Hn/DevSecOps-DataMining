import os
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

class SecurityAgent:
    def __init__(self, model_path="models/security_model"):
        self.model_path = model_path
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        try:
            if not os.path.exists(self.model_path):
                raise FileNotFoundError(f"Model path {self.model_path} does not exist.")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_path)
            self.model = AutoModelForSequenceClassification.from_pretrained(self.model_path)
            self.model.to(self.device)
            self.model.eval()
        except Exception as e:
            print(f"Warning: Could not load model from {model_path}: {e}")
            self.model = None
            self.tokenizer = None

    def analyze(self, source_code: str) -> dict:
        # معالجة المدخلات الفارغة أو غير الصالحة
        if not source_code or not isinstance(source_code, str):
            return {
                "agent": "security",
                "status": "failed",
                "repository": "saara-Hn/DevSecOps-DataMining",
                "vulnerable": None,
                "vulnerability_probability": None,
                "risk_level": "UNKNOWN",
                "details": "Invalid or empty source code provided."
            }
        
        # معالجة حالة عدم تحميل النموذج بدقة (لتجنب الاعتماد الخاطئ)
        if self.model is None or self.tokenizer is None:
            return {
                "agent": "security",
                "status": "failed",
                "repository": "saara-Hn/DevSecOps-DataMining",
                "vulnerable": None,
                "vulnerability_probability": None,
                "risk_level": "UNKNOWN",
                "details": "Model weights not loaded; analysis aborted."
            }

        try:
            inputs = self.tokenizer(
                source_code,
                return_tensors="pt",
                truncation=True,
                max_length=256,
                padding=True
            ).to(self.device)

            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits
                probabilities = torch.softmax(logits, dim=-1)

            vuln_prob = probabilities[0][1].item() if probabilities.shape[-1] > 1 else probabilities[0][0].item()
            is_vulnerable = vuln_prob >= 0.5

            if vuln_prob >= 0.8:
                risk_level = "CRITICAL"
            elif vuln_prob >= 0.5:
                risk_level = "HIGH"
            elif vuln_prob >= 0.2:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"

            result = {
                "agent": "security",
                "status": "completed",
                "repository": "saara-Hn/DevSecOps-DataMining",
                "vulnerable": bool(is_vulnerable),
                "vulnerability_probability": round(float(vuln_prob), 4),
                "risk_level": risk_level,
                "details": f"Analysis performed using CodeBERT Transformer. Probability: {vuln_prob:.4f}"
            }
            return result

        except Exception as e:
            return {
                "agent": "security",
                "status": "failed",
                "repository": "saara-Hn/DevSecOps-DataMining",
                "vulnerable": None,
                "vulnerability_probability": None,
                "risk_level": "UNKNOWN",
                "details": f"Error during inference execution: {str(e)}"
            }

if __name__ == "__main__":
    agent = SecurityAgent()
    sample_code = "int main() { char buf[10]; strcpy(buf, input); return 0; }"
    import json
    print(json.dumps(agent.analyze(sample_code), indent=4))