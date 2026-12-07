#!/usr/bin/env python3
"""专家包内置脚本与规范单元测试（python -m unittest discover tests）。"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "livestream-ops" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "script-structure" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "material-diagnosis" / "scripts"))
sys.path.insert(0, str(ROOT / "scripts"))

import checkup_metrics  # type: ignore
import media_probe  # type: ignore
import render_html_report  # type: ignore
import roi_calc  # type: ignore
import validate_pack  # type: ignore


class TestExpertPack(unittest.TestCase):
    def test_pack_validation_clean(self):
        self.assertEqual(validate_pack.check_pack(ROOT), [])

    def test_roi_six_calibers(self):
        res = roi_calc.calc_operating_model()
        be = res["breakeven_6_calibers"]
        self.assertEqual(
            [
                be["1_proportional"],
                be["2_fixed_ad"],
                be["3_prop_plus_platform_comm"],
                be["4_fixed_plus_platform_comm"],
                be["5_prop_strictest"],
                be["6_fixed_strictest"],
            ],
            [47, 105, 58, 119, 61, 123],
        )

    def test_store_redemption_mode(self):
        sr = roi_calc.calc_store_redemption(
            coupon_price=199.0,
            redemption_aov=3500.0,
            redemption_rate=0.20,
            daily_viewers=20844.0,
            coupon_cvr=0.0049,
            margin=0.45,
            refund_rate=0.10,
            fulfillment_rate=0.03,
            daily_ad=20000.0,
        )
        sr_custom = roi_calc.calc_store_redemption(
            coupon_price=199.0,
            redemption_aov=3500.0,
            redemption_rate=0.20,
            daily_viewers=20844.0,
            coupon_cvr=0.0049,
            margin=0.45,
            refund_rate=0.10,
            return_loss=0.50,
            fulfillment_rate=0.03,
            daily_ad=20000.0,
        )
        self.assertGreater(sr["redemption_gpm"], sr["pay_gpm"])
        self.assertIsNotNone(sr["max_uv_cost_at_breakeven"])
        self.assertGreater(sr_custom["breakeven_roi_redemption"], sr["breakeven_roi_redemption"])

    def test_decompose_gmv_goal(self):
        gd = roi_calc.decompose_gmv_goal(
            target_gmv=800000.0,
            sessions=26,
            hours_per_session=4.0,
            current_aov=205.0,
            target_aov=240.0,
            current_cvr=0.012,
            target_cvr=0.018,
            breakeven_roi=3.5,
        )
        self.assertGreater(gd["required_total_viewers"], 0)
        self.assertGreater(gd["required_viewers_per_session"], 0)
        self.assertEqual(gd["implied_gpm"], 4320.0)
        self.assertIsNotNone(gd["max_uv_cost_at_breakeven_roi"])
        self.assertEqual(gd["warnings"], [])

    def test_checkup_metrics_c1_and_v43(self):
        sample = "不是价格贵而是你没算账——非常值得。\n你一定要看懂这三点。"
        out = checkup_metrics.analyze_script(sample, rate=220.0)
        self.assertEqual(out["c1_5s_char_limit_at_r"], 18)
        rules = {h["rule"] for h in out["v43_pattern_hits"]}
        self.assertIn("not_a_but_b", rules)
        self.assertIn("emphasis_adverb", rules)
        self.assertIn("imperative_preach", rules)

        tagged = "[互动] 扣个一，看效果。 [演示] 倒上酱油，一擦就干净。"
        out_tagged = checkup_metrics.analyze_script(tagged, rate=160.0)
        self.assertEqual(out_tagged["total_spoken_chars"], 15)

        two_commas = "今天这款，价格很低，赶紧拍。"
        out_commas = checkup_metrics.analyze_script(two_commas, rate=160.0)
        self.assertEqual(len(out_commas["over_1_comma"]), 1)
        self.assertEqual(len(out_commas["over_2_commas"]), 0)

    def test_media_probe_rotation_and_ebur128(self):
        self.assertEqual(media_probe.compute_effective_resolution(1920, 1080, -90), (1080, 1920))
        self.assertEqual(media_probe.debounce_cuts([0.0, 2.5, 2.6, 5.2]), [2.5, 5.2])
        sil = media_probe.parse_silencedetect("[silencedetect] silence_start: 0.0\n[silencedetect] silence_end: 2.8 | silence_duration: 2.8")
        self.assertEqual(len(sil), 1)
        self.assertEqual(sil[0]["duration"], 2.8)

    def test_render_html_report_omits_boundaries_when_empty(self):
        sample = dict(render_html_report.SAMPLE_SCHEMA)
        sample["boundaries"] = []
        out_html = render_html_report.render_html(sample)
        self.assertNotIn("数据边界与口径声明", out_html)
        self.assertEqual(render_html_report.scan_leaks(out_html), [])
        self.assertIn("李峰", render_html_report.scan_leaks(out_html + " 李峰"))
        self.assertIn("Li Kang", render_html_report.scan_leaks(out_html + " Reviewed by Li Kang"))
        self.assertIn("_facts.json", render_html_report.scan_leaks(out_html + " see _facts.json"))
        self.assertIn("team-lead", render_html_report.scan_leaks(out_html + " routed by team-lead"))
        self.assertIn("HANDOFF_BLOCK", render_html_report.scan_leaks(out_html + " HANDOFF_BLOCK"))
        self.assertIn("FACTS_LOCK", render_html_report.scan_leaks(out_html + " FACTS_LOCK"))
        self.assertIn("小李", render_html_report.scan_leaks(out_html + " 找小李处理"))
        self.assertEqual(render_html_report.validate_max_todos({"todos": [{}] * 5}, 5), [])
        self.assertEqual(len(render_html_report.validate_max_todos({"todos": [{}] * 6}, 5)), 1)

    def test_render_html_report_field_execution_pack_gate(self):
        self.assertEqual(render_html_report.validate_field_execution_pack(render_html_report.SAMPLE_SCHEMA), [])
        out_html = render_html_report.render_html(render_html_report.SAMPLE_SCHEMA)
        self.assertIn("<strong>触发条件：</strong>", out_html)
        self.assertIn("<strong>预设动作：</strong>", out_html)
        self.assertIn("掉量救场只动预设动作", out_html)
        self.assertIn("库存按真实可售分批播报", out_html)

        missing_pack = {
            "sections": [
                {
                    "id": "sec-only-table",
                    "title": "仅表格",
                    "blocks": [{"type": "table", "headers": ["A"], "rows": [["1"]]}],
                }
            ]
        }
        errs = render_html_report.validate_field_execution_pack(missing_pack)
        self.assertTrue(any("checklist" in e for e in errs))

        incomplete_pack = {
            "sections": [
                {
                    "id": "sec-incomplete",
                    "title": "不完整触发卡",
                    "blocks": [
                        {
                            "type": "checklist",
                            "items": [{"title": "仅标题无配对与合规条款"}],
                        }
                    ],
                }
            ]
        }
        errs2 = render_html_report.validate_field_execution_pack(incomplete_pack)
        self.assertEqual(len(errs2), 4)

        callout_loophole = {
            "sections": [
                {
                    "id": "sec-loophole",
                    "title": "普通章节",
                    "callout": "掉量救场只动预设动作，库存按真实可售分批播报，每15分钟盯盘",
                    "blocks": [
                        {
                            "type": "checklist",
                            "items": [{"title": "占位", "trigger": "A", "action": "B"}],
                        }
                    ],
                }
            ]
        }
        errs3 = render_html_report.validate_field_execution_pack(callout_loophole)
        self.assertEqual(len(errs3), 3)


if __name__ == "__main__":
    unittest.main()
