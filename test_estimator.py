import io, json, unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
import estimator as E

W = {"volume": 0.85, "autocomplete": 0.15}
NAN = float("nan")

def table(rows):
    return pd.DataFrame(rows, columns=["question", "phrase", "volume", "autocomplete"])

def run(rows):
    return E.estimate(table(rows), E.RUBRIC, W, runs=200).set_index("Question")

class TestPhrases(unittest.TestCase):
    def test_comparison_has_both_orders(self):
        out = E.phrases("Is Wakefit better than Sleepwell?")
        self.assertIn("wakefit vs sleepwell", out)
        self.assertIn("sleepwell vs wakefit", out)

    def test_price_is_normalised(self):
        self.assertIn("mattress under 20000", E.phrases("Which mattress should I buy under ₹20,000?"))

    def test_new_topic_works(self):
        self.assertIn("best phone for students", E.phrases("Which is the best phone for students?"))

    def test_features(self):
        self.assertIn("personal", E.features("Which mattress is good for back pain?"))
        self.assertIn("constraint", E.features("Which mattress should I buy under ₹20,000?"))
        self.assertIn("comparison", E.features("Is Wakefit better than Sleepwell?"))

class TestEstimate(unittest.TestCase):
    def test_more_volume_ranks_higher(self):
        r = run([("best a", "a", 9000, 0.5), ("best b", "b", 1000, 0.5)])
        self.assertEqual(r.loc["best a", "Demand index"], 100)
        self.assertLess(r.loc["best b", "Demand index"], 100)

    def test_missing_volume_lowers_confidence(self):
        r = run([("best a", "a", 9000, 0.5), ("best b", "b", NAN, 0.5)])
        self.assertEqual(r.loc["best b", "Confidence"], "Low")

    def test_question_without_data_is_not_zero(self):
        r = run([("best a", "a", 100, 0.5), ("best b", "b", NAN, NAN)])
        self.assertTrue(np.isnan(r.loc["best b", "Demand index"]))

    def test_no_data_at_all_raises(self):
        with self.assertRaises(ValueError):
            run([("best a", "a", NAN, NAN)])

    def test_same_input_same_output(self):
        rows = [("best a", "a", 500, 0.3), ("best b", "b", 400, 0.9)]
        pd.testing.assert_frame_equal(run(rows), run(rows))

    def test_duplicate_phrase_is_not_counted_twice(self):
        r = run([("best a", "a", 1000, 0.5), ("best a", "A?", 1000, 0.5)])
        once = run([("best a", "a", 1000, 0.5)])
        self.assertEqual(r.loc["best a", "AI prompts/month"], once.loc["best a", "AI prompts/month"])

class TestAutocomplete(unittest.TestCase):
    def test_counts_matching_suggestions(self):
        body = json.dumps(["q", ["best mattress india", "best mattress in india 2026", "pillow"]]).encode()
        with patch("urllib.request.urlopen", return_value=io.BytesIO(body)):
            self.assertEqual(E.autocomplete("best mattress india"), 0.2)

    def test_network_failure_returns_none(self):
        with patch("urllib.request.urlopen", side_effect=OSError):
            self.assertIsNone(E.autocomplete("x"))

if __name__ == "__main__":
    unittest.main()
