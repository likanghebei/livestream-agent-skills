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
        self.assertIn("CANONICAL_NUMBERS", render_html_report.scan_leaks(out_html + " CANONICAL_NUMBERS"))
        self.assertIn("TeamCreate", render_html_report.scan_leaks(out_html + " TeamCreate"))
        self.assertIn("SendMessage", render_html_report.scan_leaks(out_html + " SendMessage"))
        self.assertIn("delivery_spec", render_html_report.scan_leaks(out_html + " delivery_spec"))
        self.assertIn("compliance_patches", render_html_report.scan_leaks(out_html + " compliance_patches"))
        # User's own host named 小李 must NOT trigger false-positive leak block
        self.assertEqual(render_html_report.scan_leaks(out_html + " 主播小李负责开场"), [])
        self.assertEqual(render_html_report.validate_max_todos({"todos": [{}] * 5}, 5), [])
        self.assertEqual(len(render_html_report.validate_max_todos({"todos": [{}] * 6}, 5)), 1)

    def test_render_html_report_field_execution_pack_gate(self):
        out_html = render_html_report.render_html(render_html_report.SAMPLE_SCHEMA)
        self.assertEqual(render_html_report.validate_field_execution_pack(render_html_report.SAMPLE_SCHEMA, out_html), [])
        self.assertIn("<strong>触发条件：</strong>", out_html)
        self.assertIn("<strong>预设动作：</strong>", out_html)

        missing_pack = {
            "sections": [
                {
                    "id": "sec-only-table",
                    "title": "仅表格",
                    "blocks": [{"type": "table", "headers": ["A"], "rows": [["1"]]}],
                }
            ]
        }
        errs = render_html_report.validate_field_execution_pack(missing_pack, render_html_report.render_html(missing_pack))
        self.assertTrue(any("checklist" in e for e in errs))

    def test_render_html_report_markdown_assembly_patches_and_autosanitize(self):
        import json
        import subprocess
        import tempfile

        script = ROOT / "skills" / "livestream-ops" / "scripts" / "render_html_report.py"
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            drafts = td_path / "_drafts"
            drafts.mkdir()
            (drafts / "field.md").write_text(
                "### 开播前点检\n\n"
                "| 项目 | 标准 |\n|---|---|\n| 灯光 | 全网第一亮度 |\n\n"
                "- [ ] 每 30 分钟核查一次在线波动并执行预设动作\n"
                "- [x] 核对真实库存数量\n\n"
                "```yaml\nHANDOFF_BLOCK:\n  owner: live-room-controller\n  locked_facts: [\"测试\"]\n```\n",
                encoding="utf-8",
            )
            payload = {
                "title": "轻 JSON 拼装测试",
                "headline": "自动拼装与合规原地补丁",
                "verdict": {"summary": "结论", "points": ["点 1"]},
                "kpis": [{"label": "GPM", "value": "¥1,200", "note": "达标", "tone": "teal"}],
                "boundaries": [],
                "replacements": [{"from": "全网第一亮度", "to": "柔光均匀无暗角"}],
                "sections": [
                    {
                        "id": "sec-field",
                        "nav": "现场执行",
                        "title": "现场执行包",
                        "source_md": "_drafts/field.md",
                    }
                ],
                "todos": [
                    {
                        "priority": "必改",
                        "tone": "red",
                        "action": "核对灯光",
                        "roles": ["中控/场控"],
                        "when": "开播前 30 分钟",
                        "detail": "检查主灯与补光灯",
                        "accept": "画面清晰无过曝",
                    }
                ],
                "footer": "由李康统筹",
            }
            inp = td_path / "report.json"
            out = td_path / "final.html"
            inp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

            # Without --auto-sanitize: blocked by leaked 李康
            fail = subprocess.run(
                [sys.executable, str(script), "--input", str(inp), "--output", str(out), "--require-field-pack", "--max-todos", "5"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(fail.returncode, 2)
            self.assertIn("[FIX]", fail.stderr)

            # With --auto-sanitize: delivers cleanly, strips HANDOFF_BLOCK, applies replacement, passes --require-field-pack
            ok = subprocess.run(
                [sys.executable, str(script), "--input", str(inp), "--output", str(out), "--require-field-pack", "--max-todos", "5", "--auto-sanitize"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("[DELIVERED]", ok.stdout)
            self.assertIn("leaks=0", ok.stdout)
            self.assertIn("field_pack=PASS", ok.stdout)
            html_txt = out.read_text(encoding="utf-8")
            self.assertIn("柔光均匀无暗角", html_txt)
            self.assertNotIn("全网第一亮度", html_txt)
            self.assertNotIn("HANDOFF_BLOCK", html_txt)
            self.assertNotIn("李康", html_txt)
            self.assertIn("运营主管", html_txt)
            self.assertIn('type="checkbox"', html_txt)

    def test_render_markdown_output_and_verify_file_closure(self):
        import json
        import subprocess
        import tempfile

        script = ROOT / "skills" / "livestream-ops" / "scripts" / "render_html_report.py"
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            drafts = td_path / "_drafts"
            drafts.mkdir()
            (drafts / "field.md").write_text(
                "### 现场执行包\n\n"
                "- [ ] 每 15 分钟盯盘并按预设动作救场（李晨复核）\n\n"
                "原违规词：全网最低价\n\n"
                "```yaml\nHANDOFF_BLOCK:\n  owner: live-room-controller\n```\n",
                encoding="utf-8",
            )
            payload = {
                "title": "下场执行方案",
                "headline": "直接先给大概消耗区间",
                "verdict": {"summary": "中性预计单场消耗 3,000–5,000 元", "points": ["保守 2,000 元", "放量 8,000 元"]},
                "kpis": [{"label": "保本 ROI", "value": "2.10", "note": "基准测算"}],
                "boundaries": [],
                "replacements": [{"from": "全网最低价", "to": "本场专属福利价"}],
                "sections": [{"id": "sec-1", "title": "现场执行", "source_md": "_drafts/field.md"}],
                "todos": [{"priority": "必改", "action": "核对库存", "roles": ["中控/场控"], "when": "开播前", "detail": "按真实库存分批"}],
            }
            inp = td_path / "report.json"
            out_md = td_path / "output" / "final-report.md"
            inp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

            res = subprocess.run(
                [sys.executable, str(script), "--input", str(inp), "--output", str(out_md), "--require-field-pack", "--max-todos", "5", "--auto-sanitize"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("[DELIVERED]", res.stdout)
            self.assertIn("format=md", res.stdout)
            self.assertIn("leaks=0", res.stdout)
            self.assertIn("field_pack=PASS", res.stdout)
            md_txt = out_md.read_text(encoding="utf-8")
            self.assertIn("# 直接先给大概消耗区间", md_txt)
            self.assertIn("本场专属福利价", md_txt)
            self.assertNotIn("全网最低价", md_txt)
            self.assertNotIn("HANDOFF_BLOCK", md_txt)
            self.assertNotIn("李晨", md_txt)
            self.assertIn("中控/场控", md_txt)

            # Standalone --verify-file on a manually written markdown file
            manual_md = td_path / "output" / "manual.md"
            manual_md.write_text("# 手工稿\n\n由李涛核算。\n- [ ] 检查库存\n", encoding="utf-8")
            ver = subprocess.run(
                [sys.executable, str(script), "--verify-file", str(manual_md), "--require-field-pack", "--auto-sanitize"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(ver.returncode, 0, ver.stderr)
            self.assertIn("[DELIVERED]", ver.stdout)
            self.assertIn("format=md", ver.stdout)
            self.assertIn("leaks=0", ver.stdout)
            cleaned_manual = manual_md.read_text(encoding="utf-8")
            self.assertNotIn("李涛", cleaned_manual)
            self.assertIn("投手/投放", cleaned_manual)

    def test_render_delivery_lock_guarantees_landing(self):
        import json
        import subprocess
        import tempfile

        script = ROOT / "skills" / "livestream-ops" / "scripts" / "render_html_report.py"
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            payload = {
                "title": "交付锁定兜底测试",
                "headline": "命中非致命门禁仍须落盘",
                "verdict": {"summary": "先落盘可评成果物", "points": ["不无限返工"]},
                "sections": [
                    {
                        "id": "sec-1",
                        "title": "无勾选框章节",
                        "blocks": [{"type": "paragraph", "text": "由李峰复核并交李晨执行。"}],
                    }
                ],
                "todos": [
                    {"priority": "必改", "action": f"动作 {i}", "roles": ["主播"], "when": "开播前", "detail": "执行"}
                    for i in range(1, 8)
                ],
            }
            inp = td_path / "report.json"
            out_md = td_path / "output" / "locked.md"
            inp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

            res = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--input",
                    str(inp),
                    "--output",
                    str(out_md),
                    "--require-field-pack",
                    "--max-todos",
                    "5",
                    "--delivery-lock",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue(out_md.exists())
            self.assertIn("[DELIVERED]", res.stdout)
            self.assertIn("mode=delivery-lock", res.stdout)
            self.assertIn("todos=5", res.stdout)
            self.assertIn("leaks=0", res.stdout)
            self.assertIn("field_pack=WARN", res.stdout)
            md_txt = out_md.read_text(encoding="utf-8")
            self.assertNotIn("李峰", md_txt)
            self.assertNotIn("李晨", md_txt)
            self.assertIn("运营/操盘", md_txt)
            self.assertIn("中控/场控", md_txt)

            # Standalone --verify-file with --delivery-lock also lands cleanly
            manual_md = td_path / "output" / "manual_locked.md"
            manual_md.write_text("# 锁定手工稿\n\n李康确认执行。\n", encoding="utf-8")
            ver = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--verify-file",
                    str(manual_md),
                    "--require-field-pack",
                    "--delivery-lock",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(ver.returncode, 0, ver.stderr)
            self.assertIn("[DELIVERED]", ver.stdout)
            self.assertIn("mode=delivery-lock", ver.stdout)
            self.assertIn("field_pack=WARN", ver.stdout)
            self.assertNotIn("李康", manual_md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
