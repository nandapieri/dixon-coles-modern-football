import unittest

from scripts.validate_study4_protocol import validate


class Study4ProtocolTests(unittest.TestCase):
    def test_candidate_integrity_and_splits(self):
        result = validate()
        self.assertEqual(result["competitions"], 8)
        self.assertEqual(result["fixtures"], 5893)
        self.assertEqual(result["development"], 3663)
        self.assertEqual(result["validation"], 1082)
        self.assertEqual(result["test"], 1148)
        self.assertEqual(result["unique_fixture_keys"], 5893)
        self.assertEqual(result["missing_canonical_ids"], 0)
        self.assertEqual(result["connectivity_cycles"], 41)
