import sys
import os

# إضافة جذر المشروع مساراً للبحث لضمان استيراد الوكيل بشكل صحيح
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agents.security_agent import SecurityAgent

def test_security_agent():
    print("=" * 50)
    print("Starting SecurityAgent Unit & Diagnostic Tests...")
    print("=" * 50)
    
    # 1. تهيئة الوكيل الأمني
    try:
        agent = SecurityAgent(model_path="models/security_model")
        print("[PASS] SecurityAgent initialized successfully.")
    except Exception as e:
        print(f"[FAIL] Failed to initialize SecurityAgent: {e}")
        return

    # 2. اختبار كود آمن وبسيط (Safe Code Snippet)
    print("\n--- Test Case 1: Simple Safe Code Analysis ---")
    safe_code = "int add(int a, int b) { return a + b; }"
    print(f"Target Code:\n{safe_code}")
    
    result_safe = agent.analyze(safe_code)
    print("Result Dict:", result_safe)
    print(f"-> Vulnerable: {result_safe.get('vulnerable')}")
    print(f"-> Probability: {result_safe.get('vulnerability_probability')}")
    print(f"-> Risk Level: {result_safe.get('risk_level')}")

    assert result_safe["agent"] == "security", "Agent name mismatch!"
    assert result_safe["status"] == "completed", "Status must be completed!"
    assert isinstance(result_safe["vulnerable"], bool), "Vulnerable must be a boolean!"
    assert 0.0 <= result_safe["vulnerability_probability"] <= 1.0, "Probability out of bounds!"
    print("[PASS] Safe code test passed structure verification.")

    # 3. اختبار كود مصوب بثغرة واضحة (Vulnerable Code Snippet)
    print("\n--- Test Case 2: Obvious Vulnerable Code Analysis ---")
    vulnerable_code = """
    void copy_data(char *src) {
        char dest[5];
        strcpy(dest, src);
    }
    """
    print(f"Target Code:\n{vulnerable_code.strip()}")
    
    result_vuln = agent.analyze(vulnerable_code)
    print("Result Dict:", result_vuln)
    print(f"-> Vulnerable: {result_vuln.get('vulnerable')}")
    print(f"-> Probability: {result_vuln.get('vulnerability_probability')}")
    print(f"-> Risk Level: {result_vuln.get('risk_level')}")

    assert result_vuln["agent"] == "security", "Agent name mismatch!"
    assert result_vuln["status"] == "completed", "Status must be completed!"
    assert isinstance(result_vuln["vulnerable"], bool), "Vulnerable must be a boolean!"
    assert 0.0 <= result_vuln["vulnerability_probability"] <= 1.0, "Probability out of bounds!"
    assert result_vuln["risk_level"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"], "Invalid risk level!"
    print("[PASS] Vulnerable code test passed structure verification.")

    # 4. اختبار المدخلات الفارغة (Error Handling)
    print("\n--- Test Case 3: Invalid / Empty Input Handling ---")
    result_invalid = agent.analyze("")
    print("Result:", result_invalid)

    assert result_invalid["status"] == "failed", "Error status not triggered for empty input!"
    assert result_invalid["vulnerable"] is None, "Vulnerable should be None on error!"
    print("[PASS] Error handling test passed.")

    print("\n" + "=" * 50)
    print("All SecurityAgent unit tests completed successfully!")
    print("=" * 50)

if __name__ == "__main__":
    test_security_agent()