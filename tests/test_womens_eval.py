import unittest
import hashlib
import json

import pandas as pd

from dixon_coles_modern.models import ModelSpec
from scripts.womens_eval.runner import GRID, OUT, ROOT, add_scores, model_specs, preflight


class WomensEvaluationTests(unittest.TestCase):
    def test_frozen_inputs_and_eight_validation_configurations(self):
        result = preflight()
        self.assertEqual(result["protocol"], "1.0.0")
        specs = model_specs(True)
        self.assertEqual(len(specs), 8)
        self.assertEqual(tuple(s.decay_xi for s in specs[2:]), GRID)

    def test_test_configuration_keeps_only_selected_decay(self):
        specs = model_specs(False, 0.0018)
        self.assertEqual([s.name for s in specs], ["poisson", "dixon_coles", "dixon_coles_weighted_xi_0.0018"])

    def test_scoring_retains_failed_rows_and_scores_successes(self):
        frame = pd.DataFrame([
            {"status":"ok","observed_outcome":"H","p_home":0.8,"p_draw":0.1,"p_away":0.1},
            {"status":"fit_failed","observed_outcome":"A","p_home":None,"p_draw":None,"p_away":None},
        ])
        result = add_scores(frame)
        self.assertAlmostEqual(result.loc[0,"log_loss"], -__import__("math").log(.8))
        self.assertTrue(pd.isna(result.loc[1,"log_loss"]))
        self.assertEqual(len(result), 2)

    def test_execution_manifest_and_validation_lock(self):
        lock=json.loads((OUT/"validation_lock.json").read_text())
        self.assertEqual(lock["protocol"],"1.0.0")
        self.assertEqual(lock["selections_sha256"],hashlib.sha256((OUT/"validation_selections.csv").read_bytes()).hexdigest())
        self.assertEqual(len(pd.read_csv(OUT/"validation_selections.csv")),8)
        features=pd.read_csv(OUT/"pretest_explanatory_features.csv")
        self.assertEqual(len(features),8)
        self.assertTrue(features.feature_periods.eq("development + validation only").all())
        manifest=pd.read_csv(OUT/"execution_manifest.csv")
        self.assertGreaterEqual(len(manifest),15)
        for row in manifest.itertuples():
            path=ROOT/row.file if row.file.startswith("results/") else OUT/row.file
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),row.sha256)
