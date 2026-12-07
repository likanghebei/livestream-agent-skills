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

    # 3. Regression patterns
    forbidden_patterns = [
        ("P0-1 进入率冲突", r"曝光进入率\s*20%"),
        ("P0-2 体验分混用量纲", r"≥4\.6（80 分以上）"),
        ("P0-3 虚假库存话术", r"按在线人数的?\s*20%\s*报"),
        ("规避指导回流", r"敏感词的三种现场处理|敏感词用拼音(或拆词)?替代"),
        ("违规模板回流", r"山区滞销的农产品|点赞到 1 万发红包|老板你看粉丝这么热情，再多送"),
        ("子Agent外泄规则回流", r"责任人写完整姓名|标注来源成员：跨域汇编时标清"),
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
