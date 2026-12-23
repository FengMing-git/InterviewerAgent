"""防止规范文档与代码/测试/前端类型漂移的校验入口。

用法（仓库根目录）：
    uv run python backend/scripts/spec_check.py

退出码：0 全部一致；1 存在漂移/断链/引用失效（报告具体项与文件行号）。
校验范围：
  1. docs/spec/generated/*.md、requirements.md、traceability.md 与重新生成结果逐字一致
     （覆盖 OpenAPI、路由、Pydantic/ORM schema、错误码、配置常量/Settings、pytest 收集清单）
  2. requirements.yaml 结构、ID 唯一、状态合法、引用的测试节点真实存在
  3. 前端 frontend/src/types/api.ts 与后端共享模型字段一致（缺字段/多字段为 error）
  4. .env.example 键与 Settings 字段一一对应
  5. Plan.md / docs/spec 下 Markdown 相对链接目标存在
  6. behavior.md / decisions.md 中引用的测试节点存在
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec_gen as g  # noqa: E402
import spec_support as s  # noqa: E402

VALID_STATUSES = set(g.STATUS_LABELS)


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def print(self) -> None:
        for item in self.warnings:
            print(f"WARN  {item}")
        for item in self.errors:
            print(f"ERROR {item}")
        if self.errors:
            print(f"\nFAIL: {len(self.errors)} error(s), {len(self.warnings)} warning(s)")
        else:
            print(f"\nOK: 0 errors, {len(self.warnings)} warning(s)")


def first_diff(expected: str, actual: str) -> str:
    exp_lines = expected.splitlines()
    act_lines = actual.splitlines()
    for idx in range(max(len(exp_lines), len(act_lines))):
        exp = exp_lines[idx] if idx < len(exp_lines) else "<missing line>"
        act = act_lines[idx] if idx < len(act_lines) else "<missing line>"
        if exp != act:
            return f"line {idx + 1}: expected {exp!r} / actual {act!r}"
    return "content differs (whitespace/newline)"


def check_generated(report: Report, facts: dict[str, Any]) -> None:
    data = g.load_requirements()
    expected_outputs = {
        s.GENERATED_DIR / "api.md": s.render_api(facts["api"]),
        s.GENERATED_DIR / "data.md": s.render_data(facts["schemas"], facts["orm"]),
        s.GENERATED_DIR / "errors-config.md": s.render_errors_config(
            facts["errors"], facts["config_constants"], facts["config_settings"]
        ),
        s.GENERATED_DIR / "tests.md": s.render_tests(facts["tests"]),
        g.REQUIREMENTS_MD: g.render_requirements(data),
        g.TRACEABILITY_MD: g.render_traceability(data, facts["tests"]),
    }
    for path, expected in expected_outputs.items():
        if not path.is_file():
            report.error(f"{s.rel(path)} 缺失；请运行 uv run python backend/scripts/spec_gen.py")
            continue
        actual = path.read_text(encoding="utf-8")
        if actual != expected:
            report.error(
                f"{s.rel(path)} 与代码事实不一致（{first_diff(expected, actual)}）；"
                "请运行 uv run python backend/scripts/spec_gen.py 重新生成并检查契约变更"
            )


def check_requirements(report: Report, facts: dict[str, Any]) -> None:
    data = g.load_requirements()
    reqs = data.get("requirements") or []
    if not reqs:
        report.error("docs/spec/requirements.yaml 没有 requirements 条目")
        return
    node_ids = set(facts["tests"]["node_ids"])
    manual_ids = {
        f"{item['file']}::{name}"
        for item in facts["tests"]["manual_files"]
        for name in item["tests"]
    }
    seen: set[str] = set()
    for req in reqs:
        rid = req.get("id", "<no-id>")
        if rid in seen:
            report.error(f"requirements.yaml 重复需求 ID：{rid}")
        seen.add(rid)
        if not re.fullmatch(r"REQ-\d{3}", str(rid)):
            report.error(f"requirements.yaml 需求 ID 格式应为 REQ-xxx：{rid}")
        for key in ("title", "source", "priority", "status", "implementation", "acceptance"):
            if not req.get(key):
                report.error(f"{rid} 缺少必填字段：{key}")
        status = req.get("status")
        if status not in VALID_STATUSES:
            report.error(f"{rid} 状态非法：{status!r}（允许：{', '.join(sorted(VALID_STATUSES))}）")
        exempt_ids = req.get("exempt") or []
        if exempt_ids and status != "exempt":
            report.error(f"{rid} 带有 exempt 字段但状态不是 exempt：{status}")
        decisions_text = (s.SPEC_DIR / "decisions.md").read_text(encoding="utf-8") if (s.SPEC_DIR / "decisions.md").is_file() else ""
        for eid in exempt_ids:
            if not re.search(rf"\b{re.escape(eid)}\b", decisions_text):
                report.error(f"{rid} 引用的豁免编号在 decisions.md 中不存在：{eid}")
        verification = req.get("verification") or {}
        test_refs = verification.get("tests") or []
        manual = verification.get("manual") or []
        if status in ("implemented", "partial", "manual") and not (test_refs or manual):
            report.error(f"{rid} 状态为 {status}，但没有任何测试或人工验证入口")
        for ref in test_refs:
            if not g._test_ref_matches(ref, node_ids, manual_ids):
                report.error(f"{rid} 引用的测试节点不存在：{ref}")
    # 反向检查：所有需求测试引用覆盖的测试文件至少能被追溯（提示，不作为失败）
    traced_files = {
        ref.split("::", 1)[0]
        for req in reqs
        for ref in (req.get("verification") or {}).get("tests") or []
    }
    all_test_files = set(facts["tests"]["by_file"])
    untraced = sorted(all_test_files - traced_files)
    if untraced:
        report.warn(f"以下测试文件未被任何需求条目直接引用（可补充映射）：{', '.join(untraced)}")


def check_frontend(report: Report, facts: dict[str, Any]) -> None:
    issues = facts["frontend_parity"]
    for issue in issues:
        msg = f"前端类型 {issue['model']}：{issue['message']}"
        if issue["level"] == "error":
            report.error(msg)
        else:
            report.warn(msg)


def check_env_example(report: Report, facts: dict[str, Any]) -> None:
    settings_env = {item["env"] for item in facts["config_settings"]}
    example = set(s.env_example_keys())
    missing = sorted(settings_env - example)
    extra = sorted(example - settings_env)
    if missing:
        report.error(f"backend/.env.example 缺少 Settings 字段对应的键：{', '.join(missing)}")
    if extra:
        report.error(f"backend/.env.example 存在 Settings 未定义的键：{', '.join(extra)}")


def check_links(report: Report) -> None:
    files = [s.ROOT / "Plan.md", s.SPEC_DIR / "README.md", s.SPEC_DIR / "behavior.md", s.SPEC_DIR / "decisions.md"]
    files += sorted(s.SPEC_DIR.glob("generated/*.md"))
    files += sorted(s.SPEC_DIR.glob("audit/*.md"))
    files += sorted(s.SPEC_DIR.glob("experiments/*.md"))
    files += [g.REQUIREMENTS_MD, g.TRACEABILITY_MD]
    link_re = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
    for path in files:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        in_code = False
        for lineno, line in enumerate(text.splitlines(), 1):
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for match in link_re.finditer(line):
                target = match.group(1).strip()
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target_path = target.split("#", 1)[0]
                if not target_path:
                    continue
                resolved = (path.parent / target_path).resolve()
                if not resolved.exists():
                    report.error(f"{s.rel(path)}:{lineno} 断链：{target} -> {resolved}")


def check_behavior_refs(report: Report, facts: dict[str, Any]) -> None:
    ref_re = re.compile(r"(test_[A-Za-z0-9_]+\.py::test_[A-Za-z0-9_]+)")
    known = set()
    for node_id in facts["tests"]["node_ids"]:
        file_part, rest = node_id.split("::", 1)
        func = rest.split("[", 1)[0]
        known.add(f"{Path(file_part).name}::{func}")
    for item in facts["tests"]["manual_files"]:
        for name in item["tests"]:
            known.add(f"{Path(item['file']).name}::{name}")
    for path in (s.SPEC_DIR / "behavior.md", s.SPEC_DIR / "decisions.md"):
        if not path.is_file():
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "断链" in line:
                continue
            for match in ref_re.finditer(line):
                ref = match.group(1)
                if ref not in known:
                    report.error(f"{s.rel(path)}:{lineno} 引用的测试不存在：{ref}")


def run_check() -> Report:
    report = Report()
    facts = s.gather_all()
    check_generated(report, facts)
    check_requirements(report, facts)
    check_frontend(report, facts)
    check_env_example(report, facts)
    check_links(report)
    check_behavior_refs(report, facts)
    return report


def main() -> int:
    report = run_check()
    report.print()
    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
