import unittest

import numpy as np
import pandas as pd

from analysis.kc1_metrics import FEATURES, compute_kc1_metrics
from config import KC1_DATASET


class TestKc1Metrics(unittest.TestCase):
    def test_features_match_dataset(self):
        columns = list(pd.read_csv(KC1_DATASET, nrows=1).columns)
        self.assertEqual(FEATURES, columns[:-1])
        self.assertEqual(list(compute_kc1_metrics("int f(){return 1;}")), FEATURES)

    def test_formulas_hold_on_nasa_data(self):
        d = pd.read_csv(KC1_DATASET)
        d = d[(d.n > 0) & (d.uniq_Opnd > 0)]
        difficulty = d.uniq_Op / 2 * d.total_Opnd / d.uniq_Opnd
        volume = (d.total_Op + d.total_Opnd) * np.log2(d.uniq_Op + d.uniq_Opnd)
        for actual, expected in (
            (d.n, d.total_Op + d.total_Opnd), (d.v, volume), (d.d, difficulty),
            (d.e, d.v * difficulty), (d.t, d.e / 18),
        ):
            close = np.isclose(actual, expected, rtol=.05, atol=.06)
            self.assertGreater(close.mean(), 0.99)

    def test_known_function(self):
        m = compute_kc1_metrics(
            "int f(int a)\n{\n    if (a && 1) return a;\n    return 0;\n}"
        )
        self.assertEqual(m["loc"], 5)
        self.assertEqual(m["v(g)"], 3)
        self.assertEqual(m["branchCount"], 5)
        self.assertEqual(m["n"], m["total_Op"] + m["total_Opnd"])

    def test_comments_and_strings_are_not_code(self):
        m = compute_kc1_metrics(
            "int f()\n{\n    // if (x) while\n    /* for */\n\n"
            '    char *s = "if // for"; /* c */\n    return 0;\n}'
        )
        self.assertEqual(m["v(g)"], 1)
        self.assertEqual(m["lOComment"], 2)
        self.assertEqual(m["lOBlank"], 1)
        self.assertEqual(m["locCodeAndComment"], 1)

    def test_empty_code_does_not_crash(self):
        self.assertTrue(all(np.isfinite(v) for v in compute_kc1_metrics("").values()))


if __name__ == "__main__":
    unittest.main()
