"""关键性质与指标回归测试。

运行：python -B -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-lab"))

from bayes import estimate_network, infer  # noqa: E402
from data import load_dataset  # noqa: E402
from tree import build_tree, predict, rules, tree_size  # noqa: E402


class LabTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train, cls.test, cls.features, cls.labels = load_dataset()
        cls.network = estimate_network(cls.train, cls.features, cls.labels)
        cls.all_features = [*cls.features, "age", "sex"]
        cls.tree = build_tree(cls.train, cls.all_features, max_depth=4, min_leaf=8)

    def test_dataset_shape(self):
        self.assertEqual((len(self.train), len(self.test)), (4000, 1000))
        self.assertEqual((len(self.features), len(self.labels)), (16, 5))
        self.assertEqual(self.test[156]["label"], "urti")
        self.assertEqual(self.test[156]["x"]["age"], "18–39")

    def test_network_cpt_normalized(self):
        self.assertEqual(len(self.network), 17)
        table = self.network["E_123"]["cpt"]
        self.assertAlmostEqual(table["pneu", 0] + table["pneu", 1], 1.0, places=12)
        priors = [self.network["Disease"]["cpt"][(k,)] for k in self.labels]
        self.assertAlmostEqual(sum(priors), 1.0, places=12)

    def test_variable_elimination(self):
        posterior, z, trace = infer(
            self.network, "Disease", {"E_201": 1, "E_123": 0}
        )
        self.assertAlmostEqual(sum(p for _, p in posterior), 1.0, places=12)
        self.assertEqual(len(trace), 14)
        self.assertGreater(z, 0)
        self.assertEqual(posterior, sorted(posterior, key=lambda item: -item[1]))

    def test_elimination_order_invariance(self):
        evidence = {"E_201": 1, "E_123": 0, "E_88": 1}
        forward, _, _ = infer(self.network, "Disease", evidence)
        reverse, _, _ = infer(
            self.network, "Disease", evidence,
            order=[k for k in reversed(self.network) if k != "Disease" and k not in evidence],
        )
        for (_, p1), (_, p2) in zip(forward, reverse):
            self.assertAlmostEqual(p1, p2, places=12)

    def test_tree_shape(self):
        self.assertEqual(self.tree["feature"], "E_123")
        self.assertAlmostEqual(self.tree["gain"], 0.577, places=3)
        self.assertEqual(tree_size(self.tree), {"nodes": 17, "leaves": 9, "depth": 4})
        self.assertEqual(sum(rule["n"] for rule in rules(self.tree)), len(self.train))

    def test_missing_value_fallback(self):
        result = predict(self.tree, {})
        self.assertTrue(result["fallback"])
        self.assertEqual(result["label"], "bron")

    def test_accuracy(self):
        def bn(row):
            return infer(self.network, "Disease",
                         {k: row["x"][k] for k in self.features})[0][0][0]

        correct = sum(bn(row) == row["label"] for row in self.test) / len(self.test)
        tree_correct = sum(
            predict(self.tree, row["x"])["label"] == row["label"] for row in self.test
        ) / len(self.test)
        self.assertGreater(correct, 0.97)
        self.assertGreater(tree_correct, 0.85)


if __name__ == "__main__":
    unittest.main()
