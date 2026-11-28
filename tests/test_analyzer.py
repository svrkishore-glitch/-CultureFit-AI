"""Unit tests for CultureFit-AI schema validation and malformed AI response handling."""

import json
import os
import unittest
from unittest.mock import patch

from analyzer import (
    CheckInInput,
    get_sample_checkins,
    parse_analysis_response,
    resolve_groq_key,
)


class AnalyzerTests(unittest.TestCase):
    def test_sample_checkins_conform_to_input_schema(self):
        samples = get_sample_checkins()
        self.assertEqual(len(samples), 4)
        for item in samples:
            validated = CheckInInput.model_validate(item)
            self.assertEqual(validated.employee_id, item["employee_id"])

    def test_parse_valid_fenced_json_response(self):
        raw = """```json
        [
          {
            "employee_id": "EMP001",
            "risk_level": "High",
            "risk_score": 88,
            "key_signals": ["Burnout", "Exit intent"],
            "summary": "Reports persistent overload and considering other options.",
            "recommended_actions": ["Rebalance workload", "Schedule 1:1 check-in"]
          }
        ]
        ```"""
        parsed = parse_analysis_response(raw)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["risk_level"], "High")
        self.assertEqual(parsed[0]["risk_score"], 88)

    def test_parse_rejects_malformed_json_and_out_of_range_scores(self):
        with self.assertRaises(ValueError):
            parse_analysis_response("not json at all")

        bad_score = json.dumps([
            {
                "employee_id": "EMP001",
                "risk_level": "High",
                "risk_score": 150,
                "key_signals": ["Overload"],
                "summary": "Too high score",
                "recommended_actions": ["Check in"],
            }
        ])
        with self.assertRaises(ValueError):
            parse_analysis_response(bad_score)

        bad_level = json.dumps([
            {
                "employee_id": "EMP001",
                "risk_level": "Extreme",
                "risk_score": 50,
                "key_signals": ["Overload"],
                "summary": "Invalid risk level",
                "recommended_actions": ["Check in"],
            }
        ])
        with self.assertRaises(ValueError):
            parse_analysis_response(bad_level)

    def test_resolve_groq_key_prefers_sidebar_then_env(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": "env-key"}):
            self.assertEqual(resolve_groq_key(""), "env-key")
            self.assertEqual(resolve_groq_key("sidebar-key"), "sidebar-key")


if __name__ == "__main__":
    unittest.main()
