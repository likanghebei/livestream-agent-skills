#!/usr/bin/env python3
"""Unit tests for livestream-commerce-operator compliance_scan.py (Python 3.8+ stdlib only)."""

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path


SCRIPT_PATH = (
    Path(__file__).resolve().parent.parent
    / "skills"
    / "livestream-ops"
    / "scripts"
    / "compliance_scan.py"
)

spec = importlib.util.spec_from_file_location("compliance_scan", SCRIPT_PATH)
compliance_scan = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(compliance_scan)


class TestComplianceScan(unittest.TestCase):
    def test_clean_general_script_passes(self) -> None:
        text = "1号链接这款纯棉四件套今天直播间活动价199元，支持水洗机洗，有需要的朋友看清尺码下单。"
        res = compliance_scan.scan_text(text, "general")
        self.assertEqual(res["overall_status"], "PASS")
        self.assertEqual(res["findings_count"], 0)
        self.assertEqual(res["combo_alerts"], [])
        self.assertEqual(res["missing_required_fields"], [])

    def test_critical_combo_alert(self) -> None:
        text = "今天专给60岁以上老年人福利，1块钱拿走，年轻人别抢！"
        res = compliance_scan.scan_text(text, "general")
        self.assertEqual(res["overall_status"], "CRITICAL_BLOCK")
        self.assertTrue(res["combo_alerts"])
        rule_ids = {f["rule_id"] for f in res["findings"]}
        self.assertIn("ULTRA_LOW_PRICE", rule_ids)
        self.assertIn("ELDERLY_TARGETING", rule_ids)

    def test_high_risk_medical_and_evasion(self) -> None:
        text = "这款精华三天美白、根治色斑，99米带走，全网最低。"
        res = compliance_scan.scan_text(text, "general")
        self.assertEqual(res["overall_status"], "HIGH_RISK")
        rule_ids = {f["rule_id"] for f in res["findings"]}
        self.assertIn("MEDICAL_EFFICACY", rule_ids)
        self.assertIn("EVASION_TACTIC", rule_ids)
        self.assertIn("SUPERLATIVE", rule_ids)

    def test_category_required_fields_missing_and_complete(self) -> None:
        incomplete = "1号链接冬被今天活动价199元，手感柔软。"
        res_missing = compliance_scan.scan_text(incomplete, "home_textile")
        self.assertEqual(res_missing["overall_status"], "WARN_NEEDS_FIX")
        self.assertGreater(len(res_missing["missing_required_fields"]), 0)

        complete = (
            "1号链接纯棉冬被，面料成分100%棉，填充6斤聚酯纤维，"
            "执行标准GB/T 22796，安全类别A类，支持温和机洗。"
        )
        res_ok = compliance_scan.scan_text(complete, "home_textile")
        self.assertEqual(res_ok["overall_status"], "PASS")
        self.assertEqual(res_ok["missing_required_fields"], [])

    def test_render_markdown_and_cli_json(self) -> None:
        text = "加我微信私下转账，羽绒棉材质。"
        res = compliance_scan.scan_text(text, "general")
        md = compliance_scan.render_markdown(res)
        self.assertIn("合规扫描报告", md)
        self.assertIn("高风险", md)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--text", text, "--format", "json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        parsed = json.loads(proc.stdout)
        self.assertEqual(parsed["overall_status"], "HIGH_RISK")
        self.assertEqual(parsed["findings_count"], 1)


if __name__ == "__main__":
    unittest.main()
