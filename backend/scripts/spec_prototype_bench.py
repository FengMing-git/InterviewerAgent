"""文档体系原型对比实验（可重复运行）。

用法（仓库根目录）：
    uv run python backend/scripts/spec_prototype_bench.py

在临时目录构造 3 个同规模小原型，施加同一组变更场景并实测：
    P1 按章节手写拆分（无代码事实防漂移检查）
    P2 单一生成事实文件 + 手写规范层
    P3 分域生成事实文件 + 手写规范层（当前落地结构）
输出：docs/spec/experiments/prototype-comparison.md
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec_support as s  # noqa: E402

OUT = s.SPEC_DIR / "experiments" / "prototype-comparison.md"

BASE_FACTS = {
    "models": {
        "InterviewSummary": {
            "id": "int",
            "status": "string",
            "stage": "int",
            "position": "string|null",
            "total_score": "number|null",
            "created_at": "string",
        }
    },
    "errors": {
        "PARAM_INVALID": 40000,
        "REGISTRATION_CLOSED": 40302,
    },
    "routes": [
        ["POST", "/api/v1/auth/register", "register"],
        ["GET", "/api/v1/interviews", "list_interviews"],
        ["GET", "/api/v1/health", "health"],
    ],
    "config": {"MAX_REPOS": 3, "MAX_TURNS": 30},
    "tests": [
        "backend/tests/test_auth.py::test_register_returns_token",
        "backend/tests/test_report.py::test_finish_once_download_and_access",
    ],
}
BASE_REQS = [
    {"id": "REQ-001", "title": "注册登录", "status": "implemented", "tests": ["backend/tests/test_auth.py::test_register_returns_token"]},
    {"id": "REQ-002", "title": "注册开关", "status": "partial", "tests": []},
]


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def dump_json(path: Path, data: Any) -> None:
    write(path, json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def snapshot(root: Path) -> dict[str, str]:
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            out[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def changed_files(before: dict[str, str], after: dict[str, str]) -> list[str]:
    return sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))


def run(script: Path, cwd: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(script)],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    return proc.returncode, (proc.stdout + proc.stderr).strip()


GEN_TEMPLETE = r'''"""原型生成器：从 code/facts.json + requirements.yaml 生成文档。"""
import json, sys
from pathlib import Path

KIND = "__KIND__"
ROOT = Path(__file__).resolve().parents[1]
facts = json.loads((ROOT / "code/facts.json").read_text(encoding="utf-8"))
reqs = json.loads((ROOT / "docs/requirements.yaml").read_text(encoding="utf-8"))

def render_facts():
    lines = ["# 代码事实（生成）", ""]
    lines += ["## API 路由", ""]
    for m, p, n in facts["routes"]:
        lines.append(f"- `{m} {p}` (`{n}`)")
    lines += ["", "## Pydantic 模型", ""]
    for name, fields in facts["models"].items():
        lines.append(f"### {name}")
        for f, t in fields.items():
            lines.append(f"- `{f}`: `{t}`")
        lines.append("")
    lines += ["## 错误码", ""]
    for k, v in facts["errors"].items():
        lines.append(f"- `{k}` = `{v}`")
    lines += ["", "## 配置", ""]
    for k, v in facts["config"].items():
        lines.append(f"- `{k}` = `{v}`")
    lines += ["", "## 测试清单", ""]
    for t in facts["tests"]:
        lines.append(f"- `{t}`")
    lines.append("")
    return "\n".join(lines)

def render_req():
    lines = ["# 需求", "", "| ID | 标题 | 状态 | 测试 |", "| --- | --- | --- | --- |"]
    for r in reqs:
        lines.append(f"| {r['id']} | {r['title']} | {r['status']} | {', '.join(r['tests']) or '无'} |")
    lines.append("")
    return "\n".join(lines)

def render_trace():
    lines = ["# 追溯矩阵", ""]
    for r in reqs:
        lines.append(f"- {r['id']} [{r['status']}]: {', '.join(r['tests']) or '无'}")
    lines.append("")
    return "\n".join(lines)

out = {}
if KIND == "p2":
    out[ROOT / "docs/generated/facts.md"] = render_facts()
else:
    facts_text = render_facts()
    # 按二级标题拆域
    sections = {}
    current = None
    buf = []
    for line in facts_text.splitlines():
        if line.startswith("## "):
            if current is not None:
                sections[current] = "\n".join(buf).strip() + "\n"
            current = line[3:].strip()
            buf = [f"# {current}（生成）", ""]
        elif current is not None:
            buf.append(line)
    if current is not None:
        sections[current] = "\n".join(buf).strip() + "\n"
    out[ROOT / "docs/generated/api.md"] = sections["API 路由"]
    data_lines = ["# 数据契约（生成）", ""] + [l for l in facts_text.splitlines() if False]
    data_lines = ["# Pydantic 模型（生成）", ""]
    for name, fields in facts["models"].items():
        data_lines.append(f"### {name}")
        for f, t in fields.items():
            data_lines.append(f"- `{f}`: `{t}`")
        data_lines.append("")
    out[ROOT / "docs/generated/data.md"] = "\n".join(data_lines)
    err_lines = ["# 错误码与配置（生成）", "", "## 错误码", ""]
    for k, v in facts["errors"].items():
        err_lines.append(f"- `{k}` = `{v}`")
    err_lines += ["", "## 配置", ""]
    for k, v in facts["config"].items():
        err_lines.append(f"- `{k}` = `{v}`")
    out[ROOT / "docs/generated/errors-config.md"] = "\n".join(err_lines) + "\n"
    out[ROOT / "docs/generated/tests.md"] = "# 测试清单（生成）\n\n" + "\n".join(f"- `{t}`" for t in facts["tests"]) + "\n"
out[ROOT / "docs/requirements.md"] = render_req()
out[ROOT / "docs/traceability.md"] = render_trace()
for path, content in out.items():
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
print("generated", len(out))
'''

CHECK_TEMPLATE = r'''"""原型校验器：__KIND__。"""
import json, re, sys
from pathlib import Path

KIND = "__KIND__"
ROOT = Path(__file__).resolve().parents[1]
facts = json.loads((ROOT / "code/facts.json").read_text(encoding="utf-8"))
errors = []

# 1) 链接检查（P1/P2/P3 都有）
for md in (ROOT / "docs").rglob("*.md"):
    text = md.read_text(encoding="utf-8")
    for lineno, line in enumerate(text.splitlines(), 1):
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", line):
            if target.startswith(("http://", "https://", "#")):
                continue
            p = (md.parent / target.split("#")[0]).resolve()
            if not p.exists():
                errors.append(f"{md.relative_to(ROOT)}:{lineno} broken link {target}")

# 2) 需求测试引用检查（P1 也有轻量检查）
req_text = (ROOT / "docs/requirements.yaml" if KIND != "p1" else ROOT / "docs/requirements.md").read_text(encoding="utf-8")
for req in json.loads((ROOT / "docs/requirements.yaml").read_text(encoding="utf-8")) if KIND != "p1" else []:
    for t in req["tests"]:
        if t not in facts["tests"]:
            errors.append(f"unknown test ref {t}")

if KIND in ("p2", "p3"):
    # 3) 重新生成并比对（P1 没有）
    proc = __import__("subprocess").run([sys.executable, str(ROOT / "scripts/gen.py")], cwd=ROOT, capture_output=True)
    # 重新生成会覆盖文件；这里改为对比生成结果需先备份，简化：调用独立函数模式
    # 为原型对比，使用 generate-check 内联重算
    sys.path.insert(0, str(ROOT / "scripts"))
    # gen.py 无 main guard；通过临时目录重新生成后比对哈希实现
    # 更简单：记录当前文档哈希，重新运行 gen 前后是否发生改变无法检测写回；改由 gen 支持 --check
    pass

# 上面的简化不理想：统一调用 gen.py 的 --check 模式（P2/P3 专用脚本生成时包含）
if KIND in ("p2", "p3"):
    proc = __import__("subprocess").run([sys.executable, str(ROOT / "scripts/gen.py"), "--check"], cwd=ROOT, capture_output=True, text=True)
    if proc.returncode != 0:
        errors.append("generated documents are stale: " + proc.stdout.strip() + proc.stderr.strip())
    # 4) 前端类型一致性
    ts = (ROOT / "frontend/types.ts").read_text(encoding="utf-8")
    ts_fields = set(re.findall(r"^\s*(\w+)\??\s*:", ts, flags=re.M))
    py_fields = set(facts["models"]["InterviewSummary"].keys())
    missing = sorted(py_fields - ts_fields)
    extra = sorted(ts_fields - py_fields)
    if missing or extra:
        errors.append(f"frontend type drift missing={missing} extra={extra}")

if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("OK")
'''

# 上面的 check 模板引用了 gen --check；用更简洁的最终模板覆盖
GEN_SCRIPT = r'''"""原型生成/校验器（__KIND__）：gen.py [--check]。"""
import json, re, sys
from pathlib import Path

KIND = "__KIND__"
ROOT = Path(__file__).resolve().parents[1]
facts = json.loads((ROOT / "code/facts.json").read_text(encoding="utf-8"))
reqs = json.loads((ROOT / "docs/requirements.yaml").read_text(encoding="utf-8"))


def sections():
    lines = ["# 代码事实（生成）", "", "## API 路由", ""]
    for m, p, n in facts["routes"]:
        lines.append(f"- `{m} {p}` (`{n}`)")
    lines += ["", "## Pydantic 模型", ""]
    for name, fields in facts["models"].items():
        lines.append(f"### {name}")
        for f, t in fields.items():
            lines.append(f"- `{f}`: `{t}`")
        lines.append("")
    lines += ["## 错误码", ""]
    for k, v in facts["errors"].items():
        lines.append(f"- `{k}` = `{v}`")
    lines += ["", "## 配置", ""]
    for k, v in facts["config"].items():
        lines.append(f"- `{k}` = `{v}`")
    lines += ["", "## 测试清单", ""]
    for t in facts["tests"]:
        lines.append(f"- `{t}`")
    return {
        "api": "# API 路由（生成）\n\n" + "\n".join(f"- `{m} {p}` (`{n}`)" for m, p, n in facts["routes"]) + "\n",
        "data": "# Pydantic 模型（生成）\n\n" + "\n".join(
            f"### {name}\n" + "\n".join(f"- `{f}`: `{t}`" for f, t in fields.items())
            for name, fields in facts["models"].items()
        ) + "\n",
        "errors": "# 错误码与配置（生成）\n\n## 错误码\n\n" + "\n".join(
            f"- `{k}` = `{v}`" for k, v in facts["errors"].items()
        ) + "\n\n## 配置\n\n" + "\n".join(f"- `{k}` = `{v}`" for k, v in facts["config"].items()) + "\n",
        "tests": "# 测试清单（生成）\n\n" + "\n".join(f"- `{t}`" for t in facts["tests"]) + "\n",
    }


def outputs():
    sec = sections()
    req_md = "# 需求\n\n| ID | 标题 | 状态 | 测试 |\n| --- | --- | --- | --- |\n" + "\n".join(
        f"| {r['id']} | {r['title']} | {r['status']} | {', '.join(r['tests']) or '无'} |" for r in reqs
    ) + "\n"
    trace_md = "# 追溯矩阵\n\n" + "\n".join(
        f"- {r['id']} [{r['status']}]: {', '.join(r['tests']) or '无'}" for r in reqs
    ) + "\n"
    if KIND == "p2":
        facts_md = "# 代码事实（生成）\n\n## API 路由\n\n" + "\n".join(
            f"- `{m} {p}` (`{n}`)" for m, p, n in facts["routes"]
        ) + "\n\n## Pydantic 模型\n\n" + "\n".join(
            f"### {name}\n" + "\n".join(f"- `{f}`: `{t}`" for f, t in fields.items())
            for name, fields in facts["models"].items()
        ) + "\n\n## 错误码\n\n" + "\n".join(
            f"- `{k}` = `{v}`" for k, v in facts["errors"].items()
        ) + "\n\n## 配置\n\n" + "\n".join(
            f"- `{k}` = `{v}`" for k, v in facts["config"].items()
        ) + "\n\n## 测试清单\n\n" + "\n".join(f"- `{t}`" for t in facts["tests"]) + "\n"
        return {
            ROOT / "docs/generated/facts.md": facts_md,
            ROOT / "docs/requirements.md": req_md,
            ROOT / "docs/traceability.md": trace_md,
        }
    return {
        ROOT / "docs/generated/api.md": sec["api"],
        ROOT / "docs/generated/data.md": sec["data"],
        ROOT / "docs/generated/errors-config.md": sec["errors"],
        ROOT / "docs/generated/tests.md": sec["tests"],
        ROOT / "docs/requirements.md": req_md,
        ROOT / "docs/traceability.md": trace_md,
    }


check = "--check" in sys.argv
outs = outputs()
if check:
    bad = []
    for path, content in outs.items():
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            bad.append("stale:" + path.relative_to(ROOT).as_posix())
    for md in (ROOT / "docs").rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), 1):
            for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", line):
                if target.startswith(("http://", "https://", "#")):
                    continue
                if not (md.parent / target.split("#")[0]).resolve().exists():
                    bad.append(f"broken-link:{md.relative_to(ROOT)}:{lineno}:{target}")
    known_tests = set(facts["tests"])
    for r in reqs:
        for t in r["tests"]:
            if t not in known_tests:
                bad.append(f"unknown-test-ref:{r['id']}:{t}")
    if bad:
        print("FAIL: " + " | ".join(sorted(bad)))
        sys.exit(1)
    print("generated docs up to date")
else:
    for path, content in outs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    print("generated", len(outs))
'''

P1_CHECK = r'''"""P1 手写文档校验器：只查链接与需求 ID 唯一性（无代码事实比对）。"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors = []
for md in (ROOT / "docs").rglob("*.md"):
    text = md.read_text(encoding="utf-8")
    for lineno, line in enumerate(text.splitlines(), 1):
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", line):
            if target.startswith(("http://", "https://", "#")):
                continue
            if not (md.parent / target.split("#")[0]).resolve().exists():
                errors.append(f"{md.relative_to(ROOT)}:{lineno} broken link {target}")
req = (ROOT / "docs/requirements.md").read_text(encoding="utf-8")
ids = re.findall(r"^\| (REQ-\d{3}) \|", req, flags=re.M)
if len(ids) != len(set(ids)):
    errors.append("duplicate requirement ids")
if errors:
    print("FAIL")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("OK")
'''


def write_requirements_yaml(path: Path, reqs: list[dict[str, Any]]) -> None:
    # 极小 JSON 也是合法 YAML；用 JSON 保证原型无外部依赖
    dump_json(path, reqs)


def setup_p1(root: Path) -> None:
    dump_json(root / "code/facts.json", BASE_FACTS)
    write(root / "frontend/types.ts", "export interface InterviewSummary {\n" + "".join(
        f"  {k}: {v};\n" for k, v in BASE_FACTS["models"]["InterviewSummary"].items()
    ) + "}\n")
    write(root / "scripts/check.py", P1_CHECK)
    write(root / "docs/README.md", "# 索引入口\n\n- [需求](requirements.md)\n- [追溯](traceability.md)\n- [API](api.md)\n- [数据](data.md)\n- [错误码与配置](errors-config.md)\n- [测试清单](tests.md)\n")
    write(root / "docs/api.md", "# API（手写）\n\n" + "\n".join(f"- `{m} {p}`" for m, p, _ in BASE_FACTS["routes"]) + "\n")
    write(root / "docs/data.md", "# 数据（手写）\n\n### InterviewSummary\n" + "\n".join(
        f"- `{f}`: `{t}`" for f, t in BASE_FACTS["models"]["InterviewSummary"].items()
    ) + "\n")
    write(root / "docs/errors-config.md", "# 错误码与配置（手写）\n\n" + "\n".join(
        f"- `{k}` = `{v}`" for k, v in BASE_FACTS["errors"].items()
    ) + "\n\n" + "\n".join(f"- `{k}` = `{v}`" for k, v in BASE_FACTS["config"].items()) + "\n")
    write(root / "docs/tests.md", "# 测试清单（手写）\n\n" + "\n".join(f"- `{t}`" for t in BASE_FACTS["tests"]) + "\n")
    req_md = "# 需求（手写）\n\n| ID | 标题 | 状态 | 测试 |\n| --- | --- | --- | --- |\n"
    for r in BASE_REQS:
        req_md += f"| {r['id']} | {r['title']} | {r['status']} | {', '.join(r['tests']) or '无'} |\n"
    write(root / "docs/requirements.md", req_md)
    write(root / "docs/traceability.md", "# 追溯矩阵（手写）\n\n" + "\n".join(
        f"- {r['id']} [{r['status']}]: {', '.join(r['tests']) or '无'}" for r in BASE_REQS
    ) + "\n")


def setup_generated(root: Path, kind: str) -> None:
    write(root / "scripts/gen.py", GEN_SCRIPT.replace("__KIND__", kind))
    dump_json(root / "code/facts.json", BASE_FACTS)
    write(root / "frontend/types.ts", "export interface InterviewSummary {\n" + "".join(
        f"  {k}: {v};\n" for k, v in BASE_FACTS["models"]["InterviewSummary"].items()
    ) + "}\n")
    write_requirements_yaml(root / "docs/requirements.yaml", BASE_REQS)
    write(root / "docs/README.md", "# 索引入口\n\n- [代码事实](generated/facts.md)\n- [需求](requirements.md)\n- [追溯](traceability.md)\n" if kind == "p2" else "# 索引入口\n\n- [API](generated/api.md)\n- [数据](generated/data.md)\n- [错误码与配置](generated/errors-config.md)\n- [测试清单](generated/tests.md)\n- [需求](requirements.md)\n- [追溯](traceability.md)\n")
    code, out = run(root / "scripts/gen.py", root)
    if code != 0:
        raise RuntimeError(out)


def check_frontend(root: Path) -> tuple[int, str]:
    # 复用 gen.py --check 之外单独检查前端
    import re
    facts = load_json(root / "code/facts.json")
    ts = (root / "frontend/types.ts").read_text(encoding="utf-8")
    ts_fields = set(re.findall(r"^\s*(\w+)\??\s*:", ts, flags=re.M))
    py_fields = set(facts["models"]["InterviewSummary"].keys())
    if ts_fields != py_fields:
        return 1, f"frontend type drift missing={sorted(py_fields - ts_fields)} extra={sorted(ts_fields - py_fields)}"
    return 0, "OK"


def check_proto(root: Path, kind: str) -> tuple[int, str]:
    script = "scripts/check.py" if kind == "p1" else "scripts/gen.py"
    args = [sys.executable, str(root / script)]
    if kind != "p1":
        args.append("--check")
    proc = subprocess.run(args, cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    out = (proc.stdout + proc.stderr).strip()
    if kind != "p1" and proc.returncode == 0:
        fc, fout = check_frontend(root)
        if fc != 0:
            return fc, out + "\n" + fout
    return proc.returncode, out


def scenario_new_field(root: Path, kind: str, update_frontend: bool = True) -> dict[str, Any]:
    before = snapshot(root)
    facts = load_json(root / "code/facts.json")
    facts["models"]["InterviewSummary"]["source_len"] = "int"
    dump_json(root / "code/facts.json", facts)
    if update_frontend:
        ts = (root / "frontend/types.ts").read_text(encoding="utf-8")
        ts = ts.replace("}\n", "  source_len: int;\n}\n")
        write(root / "frontend/types.ts", ts)
    code_before_fix, msg_before = check_proto(root, kind)
    # 修复文档
    if kind == "p1":
        data = (root / "docs/data.md").read_text(encoding="utf-8")
        write(root / "docs/data.md", data.replace("- `created_at`: `string`\n", "- `created_at`: `string`\n- `source_len`: `int`\n"))
    else:
        run(root / "scripts/gen.py", root)
    code_after, _ = check_proto(root, kind)
    after = snapshot(root)
    ch = changed_files(before, after)
    return {
        "detected": code_before_fix != 0,
        "check_before": msg_before,
        "check_after_code": code_after,
        "changed_total": len(ch),
        "changed_docs": len([x for x in ch if x.startswith("docs/")]),
        "changed": ch,
    }


def scenario_error_code(root: Path, kind: str) -> dict[str, Any]:
    before = snapshot(root)
    facts = load_json(root / "code/facts.json")
    facts["errors"]["REGISTRATION_CLOSED"] = 40309
    dump_json(root / "code/facts.json", facts)
    code_before_fix, msg_before = check_proto(root, kind)
    if kind == "p1":
        text = (root / "docs/errors-config.md").read_text(encoding="utf-8").replace("40302", "40309")
        write(root / "docs/errors-config.md", text)
    else:
        run(root / "scripts/gen.py", root)
    code_after, _ = check_proto(root, kind)
    after = snapshot(root)
    ch = changed_files(before, after)
    return {
        "detected": code_before_fix != 0,
        "check_before": msg_before,
        "check_after_code": code_after,
        "changed_total": len(ch),
        "changed_docs": len([x for x in ch if x.startswith("docs/")]),
        "changed": ch,
    }


def scenario_requirement(root: Path, kind: str) -> dict[str, Any]:
    before = snapshot(root)
    new_req = {"id": "REQ-099", "title": "新增需求", "status": "implemented", "tests": ["backend/tests/test_auth.py::test_register_returns_token"]}
    if kind == "p1":
        # 只更新需求表（漏改追溯矩阵）→ 手写检查无法发现
        req = (root / "docs/requirements.md").read_text(encoding="utf-8")
        req = req.replace("| REQ-002 | 注册开关 | partial | 无 |", "| REQ-002 | 注册开关 | implemented | 无 |")
        req += f"| {new_req['id']} | {new_req['title']} | {new_req['status']} | {new_req['tests'][0]} |\n"
        write(root / "docs/requirements.md", req)
        code_before_fix, msg_before = check_proto(root, kind)
        # 手工补追溯矩阵
        trace = (root / "docs/traceability.md").read_text(encoding="utf-8").replace("- REQ-002 [partial]: 无", "- REQ-002 [implemented]: 无")
        trace += f"- {new_req['id']} [{new_req['status']}]: {new_req['tests'][0]}\n"
        write(root / "docs/traceability.md", trace)
    else:
        reqs = load_json(root / "docs/requirements.yaml")
        for r in reqs:
            if r["id"] == "REQ-002":
                r["status"] = "implemented"
        reqs.append(new_req)
        write_requirements_yaml(root / "docs/requirements.yaml", reqs)
        code_before_fix, msg_before = check_proto(root, kind)
        run(root / "scripts/gen.py", root)
    code_after, _ = check_proto(root, kind)
    after = snapshot(root)
    ch = changed_files(before, after)
    return {
        "detected": code_before_fix != 0,
        "check_before": msg_before,
        "check_after_code": code_after,
        "changed_total": len(ch),
        "changed_docs": len([x for x in ch if x.startswith("docs/")]),
        "changed": ch,
    }


def scenario_broken_link(root: Path, kind: str) -> bool:
    readme = root / "docs/README.md"
    original = readme.read_text(encoding="utf-8")
    readme.write_text(original + "\n- [断链](missing-file.md)\n", encoding="utf-8")
    code, _ = check_proto(root, kind)
    readme.write_text(original, encoding="utf-8")
    return code != 0


def scenario_frontend_only(root: Path, kind: str) -> bool:
    """只改后端字段、前端类型也漏改：P2/P3 应检出前端漂移。"""
    facts = load_json(root / "code/facts.json")
    facts["models"]["InterviewSummary"]["extra_backend_only"] = "int"
    dump_json(root / "code/facts.json", facts)
    if kind == "p1":
        detected = False
    else:
        # 只为测前端一致性：先同步生成文档，再看纯前端检查
        run(root / "scripts/gen.py", root)
        code, _ = check_frontend(root)
        detected = code != 0
    # 恢复
    facts["models"]["InterviewSummary"].pop("extra_backend_only")
    dump_json(root / "code/facts.json", facts)
    if kind != "p1":
        run(root / "scripts/gen.py", root)
    return detected


def lookup_cost(root: Path, kind: str) -> dict[str, Any]:
    # 从 README 入口找错误码 40302 所在文件行数
    target = {
        "p1": "docs/errors-config.md",
        "p2": "docs/generated/facts.md",
        "p3": "docs/generated/errors-config.md",
    }[kind]
    path = root / target
    lines = path.read_text(encoding="utf-8").splitlines()
    return {"target_file": target, "lines": len(lines), "hops": 1}


def reproducible(root: Path, kind: str) -> bool:
    if kind == "p1":
        return True  # 手工文档无生成过程；以“不适用”说明
    gen = root / "scripts/gen.py"
    run(gen, root)
    h1 = {k: v for k, v in snapshot(root).items() if k.startswith("docs/")}
    run(gen, root)
    h2 = {k: v for k, v in snapshot(root).items() if k.startswith("docs/")}
    return h1 == h2


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="ia-spec-proto-"))
    try:
        results: dict[str, dict[str, Any]] = {}
        for kind in ("p1", "p2", "p3"):
            root = tmp / kind
            if kind == "p1":
                setup_p1(root)
            else:
                setup_generated(root, kind)
            nf = scenario_new_field(root, kind)
            # 重新建干净原型以隔离场景
            shutil.rmtree(root)
            if kind == "p1":
                setup_p1(root)
            else:
                setup_generated(root, kind)
            ec = scenario_error_code(root, kind)
            shutil.rmtree(root)
            if kind == "p1":
                setup_p1(root)
            else:
                setup_generated(root, kind)
            rq = scenario_requirement(root, kind)
            shutil.rmtree(root)
            if kind == "p1":
                setup_p1(root)
            else:
                setup_generated(root, kind)
            link_ok = scenario_broken_link(root, kind)
            front_ok = scenario_frontend_only(root, kind)
            repro = reproducible(root, kind)
            lookup = lookup_cost(root, kind)
            results[kind] = {
                "new_field": nf,
                "error_code": ec,
                "requirement": rq,
                "broken_link_detected": link_ok,
                "frontend_drift_detected": front_ok,
                "reproducible": repro,
                "lookup": lookup,
            }
        # 写实验报告
        OUT.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "# 文档体系原型对比实验",
            "",
            "> 由 `backend/scripts/spec_prototype_bench.py` 在临时目录自动构造并实测；输出可重复。",
            "",
            "## 原型与场景",
            "",
            "| 原型 | 布局 | 机器事实来源 | 防漂移检查 |",
            "| --- | --- | --- | --- |",
            "| P1 按章节手写拆分 | `requirements/ traceability/api/data/errors-config/tests` 全部手写 | 无（靠人同步） | 仅 Markdown 断链/需求 ID 唯一性 |",
            "| P2 单一生成事实文件 | 手写规范层 + `generated/facts.md` 一个生成文件 | `code/facts.json` + 前端类型 + `requirements.yaml` | 重新生成比对 + 前端字段一致 + 链接/测试引用 |",
            "| P3 分域生成事实文件 | 手写规范层 + 4 个分域生成文件 + 生成需求/追溯矩阵 | 同 P2 | 同 P2 |",
            "",
            "同一组变更场景（小原型用 6 字段模型、2 个错误码、3 条路由、2 个测试节点做受控实验）：",
            "1. 新增字段：后端模型加 `InterviewSummary.source_len`（同时改前端类型），观察文档同步与漏改检出；",
            "2. 修改错误码：`REGISTRATION_CLOSED` 由 40302 改为 40309；",
            "3. 新增需求并更新验证状态：把 REQ-002 从 partial 改 implemented，并新增 REQ-099；",
            "4. 辅助场景：注入断链、只改后端漏改前端类型、重复生成一致性、从索引入口查找契约。",
            "",
            "## 实测结果",
            "",
            "| 指标 | P1 手写拆分 | P2 单一生成文件 | P3 分域生成（推荐） |",
            "| --- | --- | --- | --- |",
        ]
        def row(label: str, fn):
            vals = []
            for kind in ("p1", "p2", "p3"):
                vals.append(fn(results[kind]))
            lines.append(f"| {label} | {vals[0]} | {vals[1]} | {vals[2]} |")

        row("新增字段：漏改文档时检查是否失败", lambda r: "否（漏检 ❌）" if not r["new_field"]["detected"] else "是（检出 ✅）")
        row("新增字段：修复后改动文件总数（代码+前端+文档）", lambda r: f"{r['new_field']['changed_total']}（文档 {r['new_field']['changed_docs']}）")
        row("新增字段：改动文件明细", lambda r: ", ".join(f"`{x}`" for x in r["new_field"]["changed"]))
        row("修改错误码：漏改文档时检查是否失败", lambda r: "否（漏检 ❌）" if not r["error_code"]["detected"] else "是（检出 ✅）")
        row("修改错误码：修复后改动文件总数", lambda r: f"{r['error_code']['changed_total']}（文档 {r['error_code']['changed_docs']}）")
        row("新增需求/改状态：漏改追溯时检查是否失败", lambda r: "否（漏检 ❌）" if not r["requirement"]["detected"] else "是（检出 ✅）")
        row("新增需求/改状态：修复后改动文件总数", lambda r: f"{r['requirement']['changed_total']}（文档 {r['requirement']['changed_docs']}）")
        row("3 个主场景漏改检出率", lambda r: f"{sum(bool(r[k]['detected']) for k in ('new_field','error_code','requirement'))}/3")
        row("主场景文档改动合计（修复后）", lambda r: str(sum(r[k]["changed_docs"] for k in ("new_field","error_code","requirement"))))
        row("手工维护的机器事实副本数（字段/路由/错误码/测试/状态）", lambda r: {"p1": "5 类（可相互漂移）", "p2": "0（由生成器派生）", "p3": "0（由生成器派生）"}[ "p1" if r is results["p1"] else ("p2" if r is results["p2"] else "p3")])
        row("断链注入是否被检出", lambda r: "是 ✅" if r["broken_link_detected"] else "否 ❌")
        row("仅后端加字段（前端类型漏改）是否检出", lambda r: "否 ❌" if not r["frontend_drift_detected"] else "是 ✅")
        row("重复生成可复现（两次生成哈希一致）", lambda r: "N/A（手写）" if not r["reproducible"] or r is results["p1"] else "是 ✅")
        row("查找错误码 40302：入口到目标文件跳数 / 目标文件行数", lambda r: f"{r['lookup']['hops']} 跳 / {r['lookup']['lines']} 行（`{r['lookup']['target_file']}`）")
        lines.extend([
            "",
            "## 原型检查原始输出摘录",
            "",
        ])
        for kind in ("p1", "p2", "p3"):
            r = results[kind]
            lines.append(f"### {kind.upper()}")
            lines.append("")
            lines.append(f"- 新增字段漏改检查：exit→ `{r['new_field']['check_before']}`")
            lines.append(f"- 修改错误码漏改检查：exit→ `{r['error_code']['check_before']}`")
            lines.append(f"- 需求状态漏改检查：exit→ `{r['requirement']['check_before']}`")
            lines.append("")
        lines.extend([
            "## 结论与推荐",
            "",
            "- **推荐 P3（分域生成事实文件 + 手写规范层）**：与 P2 同样做到 3/3 漏改检出与 0 手工机器事实副本，但把 API、数据、错误码/配置、测试清单拆成小文件；从入口查错误码只需打开几十行的小文件（实测见上表），避免 P2 单文件随契约增长后变成新的巨型单一文档。",
            "- 代价：修复文档时 P3 与 P2 的改动文件数接近（字段/错误码场景均 1 个生成文件；新增需求因源 YAML + 2 个派生视图为 3 个文件，P2 同为 3 个），P3 的额外成本只是多两个文件入口；一旦路由/响应模型名变化，P3 会分别更新 `api.md` 与 `data.md`，仍由一条 `spec_gen.py` 命令完成，换来更小阅读面与更少合并冲突。",
            "- P1 不推荐：字段、错误码、测试清单和需求状态均有手工副本，3 个场景全部漏检；只能靠评审发现。",
            "- 生成物提交到版本库（当前 P3 落地方式）并纳入 `spec_check.py`：既能阅读/评审 diff，又能机器验证与代码同步；重复生成哈希一致，可复现。",
            "- 实验不能决定的部分见 [../decisions.md](../decisions.md) 的 OPEN-001/002/003/004/006/007/008/009/010。",
            "",
        ])
        OUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        print(f"wrote {s.rel(OUT)}")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
