import unittest
from pathlib import Path

import torch

from agents.security_agent import SecurityAgent, normalize_indentation
from config import SECURITY_MAX_TOKENS, SECURITY_MODEL
from tests.helpers import SAFE, VULNERABLE, scan_of

HAS_MODEL = (SECURITY_MODEL / "model.safetensors").exists()


class TestMissingModel(unittest.TestCase):
    def test_missing_model_is_not_hidden(self):
        with self.assertRaises(FileNotFoundError):
            SecurityAgent(Path("absent"))


@unittest.skipUnless(HAS_MODEL, "poids de CodeBERT absents")
class TestSecurityAgent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = SecurityAgent()

    def test_known_examples(self):
        result = self.agent.analyze(scan_of(SAFE + VULNERABLE))
        safe, vulnerable = result["functions"]
        self.assertFalse(safe["vulnerable"])
        self.assertTrue(vulnerable["vulnerable"])
        self.assertTrue(result["vulnerable"])

    def test_single_window_equals_training_preprocessing(self):
        inputs = self.agent.tokenizer(
            normalize_indentation(VULNERABLE),
            truncation=True, max_length=256, return_tensors="pt",
        ).to(self.agent.device)
        with torch.no_grad():
            logits = self.agent.model(**inputs).logits
        expected = torch.softmax(logits, -1)[0, 1].item()
        self.assertAlmostEqual(
            self.agent.score_windows([VULNERABLE])[0][0], expected, places=4
        )

    def test_score_does_not_depend_on_indentation_style(self):
        variants = [
            "int f(int a)\n{\n" + indent + "return a;\n}"
            for indent in ("  ", "    ", "\t")
        ]
        scores = [w[0] for w in self.agent.score_windows(variants)]
        for score in scores[1:]:
            self.assertAlmostEqual(score, scores[0], places=4)

    def test_long_function_is_read_to_the_end(self):
        code = "int f(int a)\n{\n" + "    a = a + 1;\n" * 200 + "    marker_end(a);\n}"
        windows = self.agent._windows(code)
        self.assertGreater(len(windows), 1)
        self.assertTrue(all(len(w) <= SECURITY_MAX_TOKENS for w in windows))
        self.assertIn("marker_end", self.agent.tokenizer.decode(windows[-1]))

    def test_code_after_licence_header_is_not_hidden(self):
        header = "/*\n" + " * Licensed under the example licence\n" * 60 + " */\n"
        alone = self.agent.analyze(scan_of(VULNERABLE))
        after = self.agent.analyze(scan_of(header + VULNERABLE))
        self.assertAlmostEqual(
            alone["vulnerability_probability"],
            after["vulnerability_probability"],
            places=3,
        )


if __name__ == "__main__":
    unittest.main()
