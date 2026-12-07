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
        self.assertGreater(sr["redemption_gpm"], sr["pay_gpm"])
        self.assertIsNotNone(sr["max_uv_cost_at_breakeven"])

    def test_checkup_metrics_c1_and_v43(self):
        sample = "不是价格贵而是你没算账——非常值得。\n你一定要看懂这三点。"
        out = checkup_metrics.analyze_script(sample, rate=220.0)
        self.assertEqual(out["c1_5s_char_limit_at_r"], 18)
        rules = {h["rule"] for h in out["v43_pattern_hits"]}
        self.assertIn("not_a_but_b", rules)
        self.assertIn("emphasis_adverb", rules)
        self.assertIn("imperative_preach", rules)

    def test_media_probe_rotation_and_ebur128(self):
        self.assertEqual(media_probe.compute_effective_resolution(1920, 1080, -90), (1080, 1920))
        self.assertEqual(media_probe.debounce_cuts([0.0, 2.5, 2.6, 5.2]), [2.5, 5.2])
        sil = media_probe.parse_silencedetect("[silencedetect] silence_start: 0.0\n[silencedetect] silence_end: 2.8 | silence_duration: 2.8")
        self.assertEqual(len(sil), 1)
        self.assertEqual(sil[0]["duration"], 2.8)


if __name__ == "__main__":
    unittest.main()
