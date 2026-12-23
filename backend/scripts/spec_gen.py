"""生成 docs/spec 下的机器派生文档。

用法（仓库根目录）：
    uv run python backend/scripts/spec_gen.py

生成物：
    docs/spec/generated/api.md
    docs/spec/generated/data.md
    docs/spec/generated/errors-config.md
    docs/spec/generated/tests.md
    docs/spec/requirements.md      （由 docs/spec/requirements.yaml 渲染）
    docs/spec/traceability.md      （由 requirements.yaml + pytest 收集结果渲染）
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec_support as s  # noqa: E402

REQUIREMENTS_SOURCE = s.SPEC_DIR / "requirements.yaml"
REQUIREMENTS_MD = s.SPEC_DIR / "requirements.md"
TRACEABILITY_MD = s.SPEC_DIR / "traceability.md"
STATUS_LABELS = {
    "implemented": "已实现",
    "partial": "部分实现/未验证",
    "not_implemented": "未实现",
    "deferred": "暂不实现",
    "manual": "人工/部署验证",
    "exempt": "已实现（指标正式豁免）",
}


def load_requirements() -> dict[str, Any]:
    return yaml.safe_load(REQUIREMENTS_SOURCE.read_text(encoding="utf-8"))


def _cell(value: Any) -> str:
    return s._cell(value)


def _test_ref_matches(ref: str, node_ids: set[str], manual: set[str]) -> bool:
    if ref in node_ids:
        return True
    if "[" not in ref and any(n.startswith(ref + "[") for n in node_ids):
        return True
    return ref in manual


def render_requirements(data: dict[str, Any]) -> str:
    meta = data["meta"]
    reqs = data["requirements"]
    lines = [
        "# 需求与可测验收条件",
        "",
        "> 本文件由 `backend/scripts/spec_gen.py` 从手写源 `docs/spec/requirements.yaml` 渲染；请修改 YAML 后重新运行生成。",
        "",
        f"- 版本：{meta['version']}（更新 {meta['updated']}）",
        f"- 基线：{meta['baseline']}",
        "- 来源归属：SRS 原文 `docs/需求规格说明书.docx`；需求探索 `docs/需求分析.md`；模块编号 `docs/模块划分报告.md`；架构/算法/测试/部署分别见 `docs/概要设计说明书.docx`、`docs/详细设计说明书.docx`、`docs/测试计划.docx`、`docs/部署文档.md`。",
        "- 状态图例：`已实现` / `部分实现/未验证` / `未实现` / `暂不实现` / `人工/部署验证`。",
        "- 需求—测试—缺口对照：[traceability.md](traceability.md)；决策与豁免：[decisions.md](decisions.md)。",
        "",
        "## 需求清单总览",
        "",
        "| ID | 需求 | 来源 | 优先级 | 状态 |",
        "| --- | --- | --- | :-: | --- |",
    ]
    for req in reqs:
        lines.append(
            f"| [{req['id']}](#{req['id'].lower()}-{_anchor(req['title'])}) | {_cell(req['title'])} | "
            f"{_cell(req['source'])} | {_cell(req['priority'])} | {STATUS_LABELS[req['status']]} |"
        )
    lines.append("")
    for req in reqs:
        lines.extend([
            f"## {req['id']} {req['title']}",
            "",
            f"- **来源**：{req['source']}",
            f"- **优先级**：{req['priority']}",
            f"- **状态**：`{req['status']}`（{STATUS_LABELS[req['status']]}）",
            f"- **实现位置**：{req['implementation']}",
            "",
            "**验收条件（可测试）**",
            "",
        ])
        for item in req["acceptance"]:
            lines.append(f"- [ ] {item}")
        verification = req.get("verification") or {}
        lines.extend([
            "",
            "**验证入口**",
            "",
            f"- 自动化测试：{', '.join(f'`{t}`' for t in verification.get('tests') or []) or '无'}",
            f"- 人工/部署验证：{'；'.join(verification.get('manual') or []) or '无'}",
        ])
        if req.get("exempt"):
            lines.append("- 正式豁免：" + ", ".join(f"`{e}`" for e in req["exempt"]) + "（见 decisions.md）")
        if verification.get("gaps"):
            lines.append("- 已知缺口：")
            for gap in verification["gaps"]:
                lines.append(f"  - {gap}")
        if req.get("notes"):
            lines.extend(["", f"**备注**：{req['notes']}"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _anchor(text: str) -> str:
    # GitHub 风格标题锚点近似：小写、空格转 -、保留中文/字母数字/下划线/连字符
    import re

    slug = text.strip().lower()
    slug = re.sub(r"[^\w\u4e00-\u9fff\- ]", "", slug)
    slug = slug.replace(" ", "-")
    return slug


def render_traceability(data: dict[str, Any], tests: dict[str, Any]) -> str:
    reqs = data["requirements"]
    node_ids = set(tests["node_ids"])
    manual_ids = set()
    for item in tests["manual_files"]:
        for test_name in item["tests"]:
            manual_ids.add(f"{item['file']}::{test_name}")
    status_counts: dict[str, int] = {}
    for req in reqs:
        status_counts[req["status"]] = status_counts.get(req["status"], 0) + 1
    lines = [
        "# 需求覆盖与追溯矩阵",
        "",
        "> 本文件由 `backend/scripts/spec_gen.py` 从 `docs/spec/requirements.yaml` 与 `pytest --collect-only` 结果生成；请勿手工修改。",
        "",
        f"- 需求总数：{len(reqs)}",
        "- 状态统计：" + "；".join(f"{STATUS_LABELS[k]} `{k}` = {v}" for k, v in sorted(status_counts.items())),
        f"- 自动收集测试节点：{tests['count']}（来源：[generated/tests.md](generated/tests.md)；手工/在线文件：{[x['file'] for x in tests['manual_files']]}）",
        "",
        "## 覆盖矩阵",
        "",
        "| 需求 | 标题 | 状态 | 自动化测试引用数 | 人工验证 | 已知缺口 |",
        "| --- | --- | --- | ---: | --- | --- |",
    ]
    for req in reqs:
        verification = req.get("verification") or {}
        test_refs = verification.get("tests") or []
        matched = [ref for ref in test_refs if _test_ref_matches(ref, node_ids, manual_ids)]
        manual = verification.get("manual") or []
        gaps = verification.get("gaps") or []
        lines.append(
            f"| [{req['id']}](requirements.md#{req['id'].lower()}) | {_cell(req['title'])} | "
            f"`{req['status']}` | {len(matched)}/{len(test_refs)} | {len(manual)} | {len(gaps)} |"
        )
    lines.extend(["", "## 需求明细与验证映射", ""])
    for req in reqs:
        verification = req.get("verification") or {}
        lines.append(f"### {req['id']} {req['title']}")
        lines.append("")
        lines.append(f"- 状态：`{req['status']}`（{STATUS_LABELS[req['status']]}）")
        refs = verification.get("tests") or []
        if refs:
            lines.append("- 自动化验证节点：")
            for ref in refs:
                ok = _test_ref_matches(ref, node_ids, manual_ids)
                lines.append(f"  - `{ref}` {'✅ 已收集' if ok else '❌ 未找到'}")
        else:
            lines.append("- 自动化验证节点：无")
        for manual in verification.get("manual") or []:
            lines.append(f"- 人工/在线验证：{manual}")
        if req.get("exempt"):
            lines.append("- 正式豁免：" + ", ".join(f"`{e}`" for e in req["exempt"]))
        for gap in verification.get("gaps") or []:
            lines.append(f"- 缺口：{gap}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_all() -> dict[str, str]:
    facts = s.gather_all()
    data = load_requirements()
    outputs = {
        s.GENERATED_DIR / "api.md": s.render_api(facts["api"]),
        s.GENERATED_DIR / "data.md": s.render_data(facts["schemas"], facts["orm"]),
        s.GENERATED_DIR / "errors-config.md": s.render_errors_config(
            facts["errors"], facts["config_constants"], facts["config_settings"]
        ),
        s.GENERATED_DIR / "tests.md": s.render_tests(facts["tests"]),
        REQUIREMENTS_MD: render_requirements(data),
        TRACEABILITY_MD: render_traceability(data, facts["tests"]),
    }
    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    return {s.rel(path): content for path, content in outputs.items()}


def main() -> int:
    outputs = write_all()
    for path in sorted(outputs):
        print(f"generated {path} ({len(outputs[path].splitlines())} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
