#!/usr/bin/env python3
"""专家包完整性与 Agent Skills 规范校验器（零外部依赖，Python 3.8+）。

校验项（对齐 agentskills.io 规范与本包工程标准）：
1. plugin.json / settings.json / evals/evals.json JSON 合法性与路径存在性
2. SKILL.md frontmatter：name（小写连字符、≤64字符、与目录名一致）、description（非空、≤1024字符）、body ≤500行
3. agents/*.md frontmatter：name / description / skills 引用全部存在
4. SKILL.md 内所有 references/ 与 scripts/ 链接均可达
5. 超过 100 行的 references/*.md 必须包含 `## 目录`
6. 回归反模式检查：禁止旧 P0 矛盾与违规模板回流
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import List


def check_pack(root: Path) -> List[str]:
    errors: List[str] = []

    # 1. JSON schemas & paths
    for rel in [".codebuddy-plugin/plugin.json", "settings.json", "evals/evals.json"]:
        p = root / rel
        if not p.exists():
            errors.append(f"缺少文件: {rel}")
            continue
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"JSON 解析失败 {rel}: {exc}")

    plugin_path = root / ".codebuddy-plugin/plugin.json"
    if plugin_path.exists():
        plugin = json.loads(plugin_path.read_text(encoding="utf-8"))
        for a in plugin.get("agents", []):
            if not (root / a).exists():
                errors.append(f"plugin.json 指向不存在的 agent: {a}")
        for s in plugin.get("skills", []):
            if not (root / s / "SKILL.md").exists():
                errors.append(f"plugin.json 指向不存在的 skill: {s}")
        if plugin.get("avatar") and not (root / plugin["avatar"]).exists():
            errors.append(f"缺失团队头像: {plugin['avatar']}")
        for m in plugin.get("members", []):
            av = m.get("avatar")
            if av and not (root / av).exists():
                errors.append(f"缺失成员头像: {av}")

    # 2. Skills frontmatter & internal links
    skills_dir = root / "skills"
    for sd in sorted(skills_dir.iterdir()):
        if not sd.is_dir():
            continue
        smd = sd / "SKILL.md"
        if not smd.exists():
            errors.append(f"Skill 缺少 SKILL.md: {sd.name}")
            continue
        raw = smd.read_text(encoding="utf-8")
        lines = raw.splitlines()
        if len(lines) > 500:
            errors.append(f"{sd.name}/SKILL.md 超过 500 行 ({len(lines)})")
        m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", raw)
        if not m:
            errors.append(f"{sd.name}/SKILL.md 缺少 YAML frontmatter")
            continue
        fm = m.group(1)
        nm = re.search(r"^name:\s*(.+)$", fm, re.M)
        dm = re.search(r"^description:\s*(.+)$", fm, re.M)
        if not nm:
            errors.append(f"{sd.name}/SKILL.md 缺少 name")
        else:
            val = nm.group(1).strip().strip("\"'")
            if val != sd.name or not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", val) or len(val) > 64:
                errors.append(f"{sd.name}/SKILL.md name 不合规: {val}")
        if not dm:
            errors.append(f"{sd.name}/SKILL.md 缺少 description")
        else:
            dval = dm.group(1).strip().strip("\"'")
            if not dval or len(dval) > 1024:
                errors.append(f"{sd.name}/SKILL.md description 长度异常: {len(dval)}")

        for ref in re.findall(r"`((?:references|scripts)/[^`]+)`", raw):
            if not (sd / ref).exists():
                errors.append(f"{sd.name}/SKILL.md 死链: {ref}")

        ref_dir = sd / "references"
        if ref_dir.exists():
            for rf in sorted(ref_dir.glob("*.md")):
                rlines = rf.read_text(encoding="utf-8").splitlines()
                if len(rlines) > 100 and not any(re.match(r"^##\s*目录", l) for l in rlines):
                    errors.append(f"超过 100 行缺少目录: {sd.name}/references/{rf.name} ({len(rlines)} 行)")

    # 2b. Agents frontmatter & skills reference check
    agents_dir = root / "agents"
    if agents_dir.exists():
        for af in sorted(agents_dir.glob("*.md")):
            araw = af.read_text(encoding="utf-8")
            am = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", araw)
            if not am:
                errors.append(f"agents/{af.name} 缺少 YAML frontmatter")
                continue
            afm = am.group(1)
            anm = re.search(r"^name:\s*(.+)$", afm, re.M)
            adm = re.search(r"^description:\s*(.+)$", afm, re.M)
            if not anm:
                errors.append(f"agents/{af.name} 缺少 name")
            else:
                aval = anm.group(1).strip().strip("\"'")
                if aval != af.stem:
                    errors.append(f"agents/{af.name} name({aval}) 与文件名({af.stem})不一致")
            if not adm:
                errors.append(f"agents/{af.name} 缺少 description")
            asm = re.search(r"^skills:\s*\[([^\]]*)\]", afm, re.M)
            if asm:
                for sk in [s.strip().strip("\"'") for s in asm.group(1).split(",") if s.strip()]:
                    if not (skills_dir / sk / "SKILL.md").exists():
                        errors.append(f"agents/{af.name} 引用不存在的 skill: {sk}")

    # 3. Cross-layer invariant checks (manifest <-> agents <-> scripts <-> evals)
    if plugin_path.exists():
        plugin = json.loads(plugin_path.read_text(encoding="utf-8"))
        evals_path = root / "evals/evals.json"
        evals_data = json.loads(evals_path.read_text(encoding="utf-8")) if evals_path.exists() else {}
        p_ver = plugin.get("version")
        if evals_data and evals_data.get("version") != p_ver:
            errors.append(f"版本不一致: plugin.json({p_ver}) vs evals.json({evals_data.get('version')})")
        ops_skill = root / "skills/livestream-ops/SKILL.md"
        if ops_skill.exists():
            vm = re.search(r'version:\s*["\']?([^\s"\']+)', ops_skill.read_text(encoding="utf-8"))
            if vm and vm.group(1) != p_ver:
                errors.append(f"版本不一致: plugin.json({p_ver}) vs skills/livestream-ops/SKILL.md({vm.group(1)})")

        wr_skill = root / "skills/working-rules/SKILL.md"
        wr_root = root / "WORKING-RULES.md"
        if wr_skill.exists():
            wvm = re.search(r'version:\s*["\']?([^\s"\']+)', wr_skill.read_text(encoding="utf-8"))
            if wvm and wvm.group(1) != p_ver:
                errors.append(f"版本不一致: plugin.json({p_ver}) vs skills/working-rules/SKILL.md({wvm.group(1)})")
        if wr_skill.exists() and wr_root.exists():
            def _rules_body(p: Path) -> str:
                txt = p.read_text(encoding="utf-8").replace("\r\n", "\n")
                idx = txt.find("## 0.")
                return txt[idx:].strip() if idx != -1 else txt.strip()
            if _rules_body(wr_skill) != _rules_body(wr_root):
                errors.append("双份工作规则分叉: skills/working-rules/SKILL.md 与 WORKING-RULES.md 的 12 条正文不一致")

        member_ids = [m["id"] for m in plugin.get("members", [])]
        agent_stems = sorted(p.stem for p in (root / "agents").glob("*.md"))
        if sorted(member_ids) != agent_stems:
            errors.append(f"plugin.json members({sorted(member_ids)}) 与 agents/*.md({agent_stems}) 不一致")

        team_info = plugin.get("teamInfo", {})
        team_ids = sorted([team_info.get("leadAgent", "")] + list(team_info.get("memberAgents", [])))
        if team_ids != agent_stems:
            errors.append(f"plugin.json teamInfo({team_ids}) 与 agents/*.md({agent_stems}) 不一致")

        # evals owner validity & full 9-agent coverage
        if evals_data:
            eval_owners = {e.get("owner") for e in evals_data.get("evals", [])}
            unknown_owners = sorted(o for o in eval_owners if o not in set(agent_stems))
            if unknown_owners:
                errors.append(f"evals.json 存在未知 owner: {unknown_owners}")
            uncovered = sorted(set(agent_stems) - eval_owners)
            if uncovered:
                errors.append(f"evals.json 未覆盖的 Agent: {uncovered}")

        # render_html_report.py leak list sync & lead CLI flag sync
        render_py = root / "skills/livestream-ops/scripts/render_html_report.py"
        if render_py.exists():
            rtxt = render_py.read_text(encoding="utf-8")
            for m in plugin.get("members", []):
                for tok in (m["id"], m["name"]["zh"], m["name"]["en"]):
                    if tok not in rtxt:
                        errors.append(f"render_html_report.py 防外泄名单缺少成员标识: {tok}")
        lead_md = root / "agents/livestream-master-lead.md"
        if lead_md.exists():
            ltxt = lead_md.read_text(encoding="utf-8")
            if len(ltxt) > 8500:
                errors.append(f"agents/livestream-master-lead.md 超过精简预算 ({len(ltxt)} > 8500 字符)，防止规则过载回流")
            for flag in ("--require-field-pack", "--max-todos", "--auto-sanitize", "--verify-file", "--delivery-lock", "source_md", "replacements", "delivery_spec", "CANONICAL_NUMBERS", "终检停止条件", "交付锁定", "[DELIVERED]", "改后必重渲染", "合并/渲染后严禁再改数字口径"):
                if flag not in ltxt:
                    errors.append(f"agents/livestream-master-lead.md 缺少关键收口约束: {flag}")
        comp_md = root / "agents/live-compliance-reviewer.md"
        if comp_md.exists():
            ctxt = comp_md.read_text(encoding="utf-8")
            for tok in ("compliance_patches", "不打回给 Wave 2 专岗返工"):
                if tok not in ctxt:
                    errors.append(f"agents/live-compliance-reviewer.md 缺少合规 0 轮打回补丁约束: {tok}")
        for af in sorted((root / "agents").glob("*.md")):
            if af.stem in ("livestream-master-lead", "live-compliance-reviewer"):
                continue
            if "首轮提交即冻结口径" not in af.read_text(encoding="utf-8"):
                errors.append(f"agents/{af.name} 缺少首轮提交即冻结口径约束")

    # 3b. Backticked path check across ALL markdown files
    for md in sorted(root.rglob("*.md")):
        mtxt = md.read_text(encoding="utf-8")
        for ref in re.findall(r"`((?:skills/|references/|scripts/|agents/|evals/)[^ `\n]+?\.(?:md|py|json))`", mtxt):
            if "<" in ref or "*" in ref:
                continue
            candidates = [root / ref, md.parent / ref, md.parent.parent / ref]
            if md.parent.name == "agents":
                for sd in skills_dir.iterdir():
                    if sd.is_dir():
                        candidates.append(sd / ref)
            if not any(c.exists() for c in candidates):
                errors.append(f"死链: {md.relative_to(root)} -> {ref}")

    # 4. Regression patterns
    forbidden_patterns = [
        ("P0-1 进入率冲突", r"曝光进入率\s*20%"),
        ("P0-2 体验分混用量纲", r"≥4\.6（80 分以上）"),
        ("P0-3 虚假库存话术", r"按在线人数的?\s*20%\s*报"),
        ("规避指导回流", r"敏感词的三种现场处理|敏感词用拼音(或拆词)?替代"),
        ("违规模板回流", r"山区滞销的农产品|点赞到 1 万发红包|老板你看粉丝这么热情，再多送"),
        ("子Agent外泄规则回流", r"责任人写完整姓名|标注来源成员：跨域汇编时标清"),
        ("旧门禁口径漂移", r"四关终检|五关终检|4-point lead evaluator gate"),
        ("无停止条件返工回流", r"任一项不通过即返工修正"),
        ("禁写草稿文件反模式回流", r"不要写文件，只在回复正文输出"),
        ("旧分册汇编冲突回流", r"主文档只放索引与结论"),
        ("默认HTML覆盖显式格式回流", r"书面交付默认 HTML|完整汇编进最终单文件 HTML|拼装为可勾选 HTML"),
    ]
    for md in root.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        for label, pat in forbidden_patterns:
            if re.search(pat, text):
                errors.append(f"{label} 出现于 {md.relative_to(root)}")

    return errors


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    root = Path(__file__).resolve().parent.parent
    errs = check_pack(root)
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    print("validate_pack: ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
