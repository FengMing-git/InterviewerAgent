"""Spec 工具共享层：从真实代码/测试/前端类型提取可复现事实。

只读代码，不修改业务行为。供 spec_gen.py / spec_check.py / spec_audit.py /
spec_prototype_bench.py 复用。
"""

from __future__ import annotations

import ast
import inspect
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

# 允许在缺少 .env / 密钥的机器上做静态契约提取：只补占位值，不打印、不外发。
for _key in (
    "LLM_API_KEY",
    "LLM_MODEL",
    "LLM_BASE_URL",
    "TAVILY_API_KEY",
    "JWT_SECRET",
    "APP_ENCRYPTION_KEY",
):
    os.environ.setdefault(_key, "spec-placeholder")

SPEC_DIR = ROOT / "docs" / "spec"
GENERATED_DIR = SPEC_DIR / "generated"

HEADER_NOTE = (
    "> 本文件由 `backend/scripts/spec_gen.py` 从代码事实自动生成，请勿手工修改；"
    "修改事实源后运行 `uv run python backend/scripts/spec_gen.py` 重新生成。"
)


def rel(path: Path | str) -> str:
    p = Path(path).resolve()
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def lineno_of(path: Path, pattern: str) -> int | None:
    """按正则找首行行号（1-based）；用于给生成文档标注来源。"""
    if not path.is_file():
        return None
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if re.search(pattern, line):
            return idx
    return None


def _format_value(value: Any) -> str:
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))
    if isinstance(value, (list, tuple)):
        return json.dumps(value, ensure_ascii=False, separators=(", ", ": "))
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    return repr(value)


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


# --------------------------------------------------------------------------- #
# 错误码 / 配置
# --------------------------------------------------------------------------- #
def _eval_const(node: ast.AST) -> Any:
    """安全求值只含字面量与基础算术的常量表达式（如 512 * 1024）。"""
    try:
        return ast.literal_eval(node)
    except Exception:
        pass
    code = compile(ast.Expression(body=node), filename="<spec_const>", mode="eval")
    allowed_builtins: dict[str, Any] = {"__builtins__": {}}
    return eval(code, allowed_builtins, {})  # noqa: S307 —— 仅限 AST 常量表达式，见上方 literal_eval 优先


def collect_errors() -> list[dict[str, Any]]:
    path = BACKEND / "app" / "core" / "errors.py"
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    tree = ast.parse(source)
    out: list[dict[str, Any]] = []
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or not target.id.isupper():
            continue
        try:
            value = _eval_const(node.value)
        except Exception:
            continue
        if not isinstance(value, int) or isinstance(value, bool):
            continue
        line = lines[node.lineno - 1]
        comment = line.split("#", 1)[1].strip() if "#" in line else ""
        out.append({
            "name": target.id,
            "value": value,
            "comment": comment,
            "source": f"{rel(path)}:{node.lineno}",
        })
    return out


def collect_config() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    path = BACKEND / "app" / "config.py"
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()
    tree = ast.parse(source)
    constants: list[dict[str, Any]] = []
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or not target.id.isupper():
            continue
        try:
            value = _eval_const(node.value)
        except Exception:
            continue
        comment = ""
        # 常量注释可能在同一行或上一行
        if "#" in lines[node.lineno - 1]:
            comment = lines[node.lineno - 1].split("#", 1)[1].strip()
        constants.append({
            "name": target.id,
            "value": _format_value(value),
            "raw": value,
            "comment": comment,
            "source": f"{rel(path)}:{node.lineno}",
        })

    from app.config import Settings  # noqa: PLC0415

    settings: list[dict[str, Any]] = []
    settings_line = lineno_of(path, r"^class Settings\(") or 1
    for name, field in Settings.model_fields.items():
        annotation = getattr(field, "annotation", None)
        default = getattr(field, "default", None)
        required = field.is_required()
        if required:
            default_text = "必填（无默认值）"
        elif callable(default) or type(default).__name__ == "PydanticUndefinedType":
            default_text = "<factory>"
        else:
            default_text = _format_value(default)
        type_text = str(annotation).replace("typing.", "") if annotation is not None else ""
        type_text = type_text.replace("<class 'str'>", "str").replace("<class 'bool'>", "bool")
        field_line = None
        for idx, line in enumerate(lines, 1):
            if re.match(rf"^\s+{re.escape(name)}\s*:", line):
                field_line = idx
                break
        settings.append({
            "name": name,
            "env": name.upper(),
            "type": type_text,
            "required": required,
            "default": default_text,
            "source": f"{rel(path)}:{field_line or settings_line}",
        })
    return constants, settings


def env_example_keys() -> list[str]:
    path = BACKEND / ".env.example"
    keys = []
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([A-Z][A-Z0-9_]*)=", line.strip())
        if match:
            keys.append(match.group(1))
    return sorted(keys)


# --------------------------------------------------------------------------- #
# Pydantic / ORM 契约
# --------------------------------------------------------------------------- #
def collect_schemas() -> list[dict[str, Any]]:
    from pydantic import BaseModel  # noqa: PLC0415

    import app.models.schemas as schemas_mod  # noqa: PLC0415

    source_path = Path(inspect.getsourcefile(schemas_mod) or "")
    out: list[dict[str, Any]] = []
    for name, obj in vars(schemas_mod).items():
        if not (inspect.isclass(obj) and issubclass(obj, BaseModel) and obj.__module__ == schemas_mod.__name__):
            continue
        try:
            line = inspect.getsourcelines(obj)[1]
        except (OSError, TypeError):
            line = None
        fields = []
        for field_name, field in obj.model_fields.items():
            annotation = field.annotation
            if isinstance(annotation, type):
                type_name = annotation.__name__
            else:
                type_name = str(annotation).replace("typing.", "")
            required = field.is_required()
            if required:
                default_text = "必填"
            else:
                default = field.default
                if callable(default):
                    default_text = "<factory>"
                else:
                    default_text = _format_value(default)
            constraints = ", ".join(repr(m) for m in field.metadata) or "—"
            fields.append({
                "name": field_name,
                "type": type_name,
                "required": required,
                "default": default_text,
                "constraints": constraints,
                "description": field.description or "",
            })
        raw_doc = obj.__dict__.get("__doc__") or ""
        doc = inspect.cleandoc(raw_doc).splitlines()[0] if raw_doc.strip() else ""
        out.append({
            "name": name,
            "source": f"{rel(source_path)}:{line}" if line else rel(source_path),
            "doc": doc,
            "fields": fields,
        })
    return out


def collect_orm() -> list[dict[str, Any]]:
    from sqlalchemy import inspect as sa_inspect  # noqa: PLC0415

    from app.models.orm import Base, Interview, Message, User  # noqa: PLC0415

    model_lines = {}
    for cls in (User, Interview, Message):
        try:
            model_lines[cls.__tablename__] = inspect.getsourcelines(cls)[1]
        except (OSError, TypeError):
            model_lines[cls.__tablename__] = None
    orm_path = BACKEND / "app" / "models" / "orm.py"
    tables = []
    for table in Base.metadata.sorted_tables:
        columns = []
        for col in table.columns:
            default = ""
            if col.default is not None:
                arg = getattr(col.default, "arg", None)
                if callable(arg):
                    default = f"{getattr(arg, '__name__', type(arg).__name__)}()"
                elif arg is not None:
                    default = str(arg)
                else:
                    default = str(col.default)
            server_default = ""
            if col.server_default is not None:
                server_default = str(getattr(col.server_default, "arg", col.server_default))
            fks = [f"{fk.column.table.name}.{fk.column.name}" for fk in col.foreign_keys]
            columns.append({
                "name": col.name,
                "type": str(col.type),
                "nullable": col.nullable,
                "primary_key": col.primary_key,
                "unique": bool(col.unique),
                "default": str(default) if default else "",
                "server_default": server_default,
                "foreign_keys": fks,
            })
        constraints = []
        for constraint in sorted(table.constraints, key=lambda c: (type(c).__name__, c.name or "")):
            if type(constraint).__name__ in ("PrimaryKeyConstraint", "ForeignKeyConstraint"):
                continue
            cols = ", ".join(c.name for c in getattr(constraint, "columns", []))
            constraints.append(f"{type(constraint).__name__}({constraint.name or ''}; {cols})")
        for index in sorted(table.indexes, key=lambda i: i.name or ""):
            constraints.append(f"Index({index.name}; {', '.join(c.name for c in index.columns)}; unique={index.unique})")
        tables.append({
            "name": table.name,
            "source": f"{rel(orm_path)}:{model_lines.get(table.name)}" if model_lines.get(table.name) else rel(orm_path),
            "columns": columns,
            "constraints": constraints,
        })
    return tables


# --------------------------------------------------------------------------- #
# API / OpenAPI / 路由
# --------------------------------------------------------------------------- #
def _depends_on(dependant: Any, func: Any) -> bool:
    if getattr(dependant, "call", None) is func:
        return True
    return any(_depends_on(sub, func) for sub in getattr(dependant, "dependencies", []))


def _schema_label(schema: dict[str, Any]) -> str:
    if "$ref" in schema:
        return schema["$ref"].rsplit("/", 1)[-1]
    if schema.get("type") == "array":
        return f"list[{_schema_label(schema.get('items', {}))}]"
    if schema.get("type") == "object":
        props = schema.get("properties")
        if props:
            return "{ " + ", ".join(props.keys()) + " }"
        extra = schema.get("additionalProperties")
        if isinstance(extra, dict):
            return f"dict[str, {_schema_label(extra)}]"
        if extra is True:
            return "dict[str, any]"
        return "object"
    primitives = {"string": "string", "boolean": "boolean", "integer": "integer", "number": "number", "null": "null"}
    if schema.get("type") in primitives:
        return primitives[schema["type"]]
    return json.dumps(schema, ensure_ascii=False) if schema else "—"


def _iter_api_routes(routes: list[Any], prefix: str = "") -> list[tuple[Any, str]]:
    """递归展开 FastAPI 新版本的 _IncludedRouter，返回 (APIRoute, 完整路径前缀)。"""
    from fastapi.routing import APIRoute  # noqa: PLC0415

    out: list[tuple[Any, str]] = []
    for route in routes:
        if isinstance(route, APIRoute):
            # 顶层 SPA fallback 等不在 /api/v1 下，保持在原始路径
            full = (prefix or "") + route.path
            out.append((route, full))
        elif type(route).__name__ == "_IncludedRouter":
            ctx = getattr(route, "include_context", None)
            orig = getattr(route, "original_router", None)
            ctx_prefix = getattr(ctx, "prefix", "") or ""
            orig_prefix = getattr(orig, "prefix", "") or ""
            if ctx_prefix:
                child_prefix = ctx_prefix
            else:
                child_prefix = (prefix or "") + orig_prefix
            out.extend(_iter_api_routes(list(getattr(orig, "routes", [])), child_prefix))
    return out


def collect_api() -> dict[str, Any]:
    from app.core.deps import get_current_user  # noqa: PLC0415
    from app.main import app  # noqa: PLC0415

    schema = app.openapi()
    routes = []
    for route, full_path in _iter_api_routes(app.routes):
        # 仅保留 OpenAPI 中的业务路由（排除 SPA fallback 等未声明的路由）
        if route.path == "/{full_path:path}" or full_path not in schema["paths"]:
            continue
        for method in sorted(route.methods):
            if method in ("HEAD", "OPTIONS"):
                continue
            op = schema["paths"].get(full_path, {}).get(method.lower(), {})
            responses = sorted(op.get("responses", {}).keys())
            request_schema = ""
            request_body = op.get("requestBody", {})
            content = request_body.get("content", {})
            if content:
                media = "multipart/form-data" if "multipart/form-data" in content else next(iter(content))
                ref = content[media].get("schema", {})
                if "$ref" in ref:
                    ref_name = ref["$ref"].rsplit("/", 1)[-1]
                    comp = schema.get("components", {}).get("schemas", {}).get(ref_name, {})
                    props = comp.get("properties", {})
                    if media == "multipart/form-data" and props:
                        request_schema = media + ": " + ", ".join(props.keys())
                    else:
                        request_schema = ref_name
                elif ref.get("properties"):
                    request_schema = media + ": " + ", ".join(ref["properties"].keys())
                else:
                    request_schema = media
            response_schema = "—"
            for code in ("200", "201", "202"):
                resp = op.get("responses", {}).get(code, {})
                resp_content = resp.get("content", {})
                if resp_content:
                    resp_schema = next(iter(resp_content.values())).get("schema", {})
                    if "$ref" in resp_schema:
                        response_schema = resp_schema["$ref"].rsplit("/", 1)[-1]
                    elif resp_schema:
                        response_schema = _schema_label(resp_schema)
                    break
            params = []
            for param in op.get("parameters", []):
                params.append(f"{param.get('in')}:{param.get('name')}{'?' if not param.get('required') else ''}")
            endpoint = route.endpoint
            try:
                line = inspect.getsourcelines(endpoint)[1]
            except (OSError, TypeError):
                line = None
            source_file = inspect.getsourcefile(endpoint)
            routes.append({
                "method": method,
                "path": full_path,
                "name": route.name,
                "status_codes": responses,
                "success_status": route.status_code or 200,
                "request": request_schema or "—",
                "response": response_schema,
                "params": params,
                "auth": _depends_on(route.dependant, get_current_user),
                "stream": endpoint.__name__ in {"start", "answer", "skip"},
                "source": f"{rel(source_file)}:{line}" if source_file and line else "",
            })
    routes.sort(key=lambda r: (r["path"], r["method"]))
    return {
        "title": schema.get("info", {}).get("title"),
        "version": schema.get("info", {}).get("version"),
        "routes": routes,
        "component_names": sorted(schema.get("components", {}).get("schemas", {}).keys()),
        "openapi_version": schema.get("openapi"),
    }


# --------------------------------------------------------------------------- #
# 测试清单
# --------------------------------------------------------------------------- #
def collect_tests() -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"pytest collect failed ({proc.returncode}): {proc.stdout[-1000:]}\n{proc.stderr[-1000:]}")
    node_ids = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if "::" in line and line.startswith("backend/tests/"):
            node_ids.append(line)
    by_file: dict[str, list[str]] = {}
    for node_id in sorted(set(node_ids)):
        file_part, rest = node_id.split("::", 1)
        by_file.setdefault(file_part, []).append(rest)
    manual_files: list[dict[str, Any]] = []
    for path in sorted((BACKEND / "tests").glob("*.py")):
        if path.name.startswith("test_"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        funcs = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")]
        if funcs:
            manual_files.append({"file": rel(path), "tests": funcs})
    return {
        "count": len(node_ids),
        "by_file": by_file,
        "node_ids": sorted(set(node_ids)),
        "manual_files": manual_files,
    }


# --------------------------------------------------------------------------- #
# 前端 TypeScript 类型（与后端共享模型字段一致性）
# --------------------------------------------------------------------------- #
TS_MODEL_MAP: dict[str, str] = {
    "TokenResponse": "TokenResponse",
    "RegisterRequest": "RegisterRequest",
    "LoginRequest": "LoginRequest",
    "UserProfileUpdate": "UserProfileUpdate",
    "UserOut": "UserOut",
    "LLMConfigUpdate": "LLMConfigUpdate",
    "StopGenerationResponse": "StopGenerationResponse",
    "BasicInfo": "BasicInfo",
    "ResumeProject": "ResumeProject",
    "Award": "Award",
    "Internship": "Internship",
    "ResumeProfile": "ResumeProfile",
    "RepoMeta": "RepoMeta",
    "KeyModule": "KeyModule",
    "Finding": "Finding",
    "ProjectReport": "ProjectReport",
    "RepoCandidate": "RepoCandidate",
    "InterviewConfig": "InterviewConfig",
    "Evidence": "Evidence",
    "VerificationItem": "VerificationItem",
    "Persona": "Persona",
    "QuestionDirection": "QuestionDirection",
    "TaskFailure": "TaskFailure",
    "StageProgress": "StageProgress",
    "InterviewProgress": "InterviewProgress",
    "InterviewOverview": "InterviewOverview",
    "InterviewSummary": "InterviewSummary",
    "InterviewDetail": "InterviewDetail",
    "InterviewCreated": "InterviewCreated",
    "ProfileConfirmRequest": "ProfileConfirmRequest",
    "RepoProjectMatch": "RepoProjectMatch",
    "RepoSelectionRequest": "RepoSelectionRequest",
    "RetryAccepted": "RetryAccepted",
    "AnswerRequest": "AnswerRequest",
    "AnswerVerification": "AnswerVerification",
    "InterviewMessage": "MessageOut",
    "ReportReferences": "ReportReferences",
    "ReportDimension": "ReportDimension",
    "MessageCitation": "MessageCitation",
    "EvidenceCitation": "EvidenceCitation",
    "InterviewReport": "InterviewReport",
}


def _strip_ts_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return text


def _unwrap_outer_braces(text: str) -> str:
    stripped = text.strip()
    if not stripped.startswith("{"):
        return text
    depth = 0
    for i, ch in enumerate(stripped):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                if i == len(stripped) - 1:
                    return stripped[1:-1]
                return text
    return text


def _fields_from_ts_block(body: str) -> dict[str, dict[str, Any]]:
    fields: dict[str, dict[str, Any]] = {}
    body = _unwrap_outer_braces(body)
    # 顶层字段：按分号 / 换行切分，忽略嵌套花括号内的内容
    segments = []
    cur = []
    depth = 0
    for ch in body:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        if ch in ";" and depth == 0:
            segments.append("".join(cur))
            cur = []
        elif ch == "\n" and depth == 0:
            # 没有分号的单行字段（通常每行一个）
            text = "".join(cur).strip()
            if text:
                segments.append(text)
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        segments.append("".join(cur))
    for seg in segments:
        seg = seg.strip()
        if not seg or seg.startswith("["):
            continue
        match = re.match(r"^([A-Za-z_]\w*)(\?)?\s*:\s*(.+)$", seg, flags=re.S)
        if not match:
            continue
        name, optional, type_text = match.group(1), bool(match.group(2)), " ".join(match.group(3).split())
        fields[name] = {"optional": optional, "type": type_text}
    return fields


def collect_frontend_types() -> dict[str, Any]:
    path = ROOT / "frontend" / "src" / "types" / "api.ts"
    source = _strip_ts_comments(path.read_text(encoding="utf-8"))
    interfaces: dict[str, dict[str, Any]] = {}
    aliases: dict[str, str] = {}
    alias_names: set[str] = set()
    # interface Name [extends Base] { ... }
    for match in re.finditer(r"export\s+interface\s+(\w+)(?:\s+extends\s+([^{]+))?\s*\{", source):
        name = match.group(1)
        start = match.end() - 1
        depth = 0
        end = len(source)
        for i in range(start, len(source)):
            if source[i] == "{":
                depth += 1
            elif source[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i
                    break
        body = source[start + 1:end]
        fields = _fields_from_ts_block(body)
        bases = [b.strip() for b in (match.group(2) or "").split(",") if b.strip()]
        interfaces[name] = {"fields": fields, "bases": bases}
    # type ReportIssue = ReportReferences & { problem: string };
    for match in re.finditer(r"export\s+type\s+(\w+)\s*=\s*", source):
        name = match.group(1)
        alias_names.add(name)
        i = match.end()
        depth = 0
        while i < len(source):
            ch = source[i]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            elif ch == ";" and depth == 0:
                break
            i += 1
        rhs = source[match.end():i].strip()
        if "&" in rhs and "{" in rhs:
            aliases[name] = rhs
    # 解析别名（base & { inline fields }）
    resolved: dict[str, dict[str, Any]] = {}
    for name, info in interfaces.items():
        fields = {}
        for base in info["bases"]:
            if base in interfaces:
                fields.update(resolved.get(base, interfaces[base]["fields"]))
        fields.update(info["fields"])
        resolved[name] = fields
    for name, rhs in aliases.items():
        fields = {}
        before_obj = rhs.split("{", 1)[0]
        for base in [b.strip() for b in before_obj.split("&") if b.strip()]:
            if base in resolved:
                fields.update(resolved[base])
        obj_body = "{" + rhs.split("{", 1)[1]
        fields.update(_fields_from_ts_block(obj_body))
        resolved[name] = fields
    return {"path": rel(path), "models": resolved, "aliases": alias_names}


def frontend_parity() -> list[dict[str, Any]]:
    """比较共享模型字段名/必填性；返回问题列表（空 = 一致）。"""
    from app.models import schemas  # noqa: PLC0415

    backend = {c["name"]: c for c in collect_schemas()}
    fe = collect_frontend_types()
    frontend = fe["models"]
    ts_aliases = fe["aliases"]
    issues: list[dict[str, Any]] = []
    for ts_name, py_name in sorted(TS_MODEL_MAP.items()):
        if ts_name not in frontend:
            issues.append({"level": "error", "model": ts_name, "message": "前端缺少类型定义"})
            continue
        model = getattr(schemas, py_name, None)
        if model is None:
            issues.append({"level": "error", "model": ts_name, "message": f"后端缺少模型 {py_name}"})
            continue
        py_fields = {f["name"]: f for f in backend[py_name]["fields"]}
        ts_fields = frontend[ts_name]
        missing_in_ts = sorted(set(py_fields) - set(ts_fields))
        extra_in_ts = sorted(set(ts_fields) - set(py_fields))
        if missing_in_ts:
            issues.append({
                "level": "error", "model": ts_name,
                "message": f"前端缺少字段：{', '.join(missing_in_ts)}",
            })
        if extra_in_ts:
            issues.append({
                "level": "error", "model": ts_name,
                "message": f"前端多出字段：{', '.join(extra_in_ts)}",
            })
        # 类型类别粗检：后端的 Literal / 字符串 vs 前端 string，不做过严的互操作判断。
        for field_name in sorted(set(py_fields) & set(ts_fields)):
            py = py_fields[field_name]
            ts = ts_fields[field_name]
            if py["required"] and ts["optional"]:
                issues.append({
                    "level": "warn", "model": ts_name,
                    "message": f"字段 {field_name} 后端必填，前端标为可选",
                })
            ts_type = ts["type"].strip()
            is_literal = ts_type.startswith(("\"", "'")) or ts_type in ts_aliases or "[" in ts_type
            if py["type"].startswith("Literal") and "|" not in ts_type and ts_type not in ("string",) and not is_literal:
                issues.append({
                    "level": "warn", "model": ts_name,
                    "message": f"字段 {field_name} 后端为枚举，前端类型为 {ts['type']}",
                })
    return issues


# --------------------------------------------------------------------------- #
# 渲染
# --------------------------------------------------------------------------- #
def render_api(api: dict[str, Any]) -> str:
    lines = [
        "# API 契约（由 OpenAPI 与路由事实生成）",
        "",
        HEADER_NOTE,
        "",
        f"- 来源：`backend/app/main.py` 的 `app.openapi()` + FastAPI 路由表（`{api['title']} v{api['version']}`，OpenAPI {api['openapi_version']}）",
        f"- 认证：`auth=是` 表示路由依赖链包含 `app.core.deps.get_current_user`",
        f"- 路由数：{len(api['routes'])}",
        "",
        "| 方法 | 路径 | 认证 | 成功码 | 请求/参数 | 响应模型 | 源码 |",
        "| --- | --- | :-: | --- | --- | --- | --- |",
    ]
    for route in api["routes"]:
        params = route["params"]
        request = route["request"]
        if params:
            request = (request + "；" if request and request != "—" else "") + ", ".join(params)
        response = route["response"]
        if route["stream"]:
            response = "SSE `text/event-stream`（事件见 `behavior.md`）"
        success = route["success_status"]
        lines.append(
            "| {method} | `{path}` | {auth} | {status} | {req} | {resp} | `{src}` |".format(
                method=route["method"],
                path=route["path"],
                auth="是" if route["auth"] else "否",
                status=success,
                req=_cell(request),
                resp=_cell(response),
                src=route["source"],
            )
        )
    lines.extend([
        "",
        "## OpenAPI 路由明细",
        "",
        "| 方法 | 路径 | 声明的响应码 | 路由函数 |",
        "| --- | --- | --- | --- |",
    ])
    for route in api["routes"]:
        lines.append(
            f"| {route['method']} | `{route['path']}` | {', '.join(route['status_codes'])} | `{route['name']}` |"
        )
    lines.extend([
        "",
        "## OpenAPI components 模型",
        "",
        "OpenAPI 自动导出的组件模型名（内部 Pydantic 模型见 `data.md`）：",
        "",
        ", ".join(f"`{name}`" for name in api["component_names"]),
        "",
    ])
    return "\n".join(lines)


def render_data(schemas: list[dict[str, Any]], orm: list[dict[str, Any]]) -> str:
    lines = [
        "# 数据契约（Pydantic 模型与 ORM 表）",
        "",
        HEADER_NOTE,
        "",
        "- 来源：`backend/app/models/schemas.py`（Pydantic）与 `backend/app/models/orm.py`（SQLAlchemy）",
        f"- Pydantic 模型数：{len(schemas)}；ORM 表数：{len(orm)}",
        "",
        "## Pydantic 模型",
        "",
    ]
    for model in schemas:
        lines.append(f"### `{model['name']}`")
        lines.append("")
        lines.append(f"- 来源：`{model['source']}`")
        if model["doc"]:
            lines.append(f"- 说明：{model['doc']}")
        lines.append("")
        lines.append("| 字段 | 类型 | 必填 | 默认值 | 约束 | 说明 |")
        lines.append("| --- | --- | :-: | --- | --- | --- |")
        for field in model["fields"]:
            lines.append(
                f"| `{field['name']}` | `{_cell(field['type'])}` | {'是' if field['required'] else '否'} | "
                f"`{_cell(field['default'])}` | {_cell(field['constraints'])} | {_cell(field['description'])} |"
            )
        lines.append("")
    lines.extend([
        "## ORM 表",
        "",
    ])
    for table in orm:
        lines.append(f"### `{table['name']}`")
        lines.append("")
        lines.append(f"- 来源：`{table['source']}`")
        lines.append("")
        lines.append("| 列 | 类型 | 可空 | 主键 | 唯一 | 默认 | 数据库默认 | 外键 |")
        lines.append("| --- | --- | :-: | :-: | :-: | --- | --- | --- |")
        for col in table["columns"]:
            lines.append(
                f"| `{col['name']}` | `{col['type']}` | {'是' if col['nullable'] else '否'} | "
                f"{'是' if col['primary_key'] else '否'} | {'是' if col['unique'] else '否'} | "
                f"{_cell(col['default'])} | {_cell(col['server_default'])} | {_cell(', '.join(col['foreign_keys']) or '—')} |"
            )
        lines.append("")
        if table["constraints"]:
            lines.append("约束/索引：")
            lines.append("")
            for item in table["constraints"]:
                lines.append(f"- `{item}`")
            lines.append("")
    return "\n".join(lines)


def render_errors_config(
    errors: list[dict[str, Any]],
    constants: list[dict[str, Any]],
    settings: list[dict[str, Any]],
) -> str:
    lines = [
        "# 错误码与配置契约",
        "",
        HEADER_NOTE,
        "",
        "- 来源：`backend/app/core/errors.py`、`backend/app/config.py`、`backend/.env.example`",
        "",
        "## 错误码",
        "",
        "| 名称 | 值 | 含义/注释 | 来源 |",
        "| --- | --- | --- | --- |",
    ]
    for item in errors:
        lines.append(f"| `{item['name']}` | `{item['value']}` | {_cell(item['comment'])} | `{item['source']}` |")
    lines.extend([
        "",
        "## 调参常量（`config.py`，不进 .env）",
        "",
        "| 常量 | 值 | 说明 | 来源 |",
        "| --- | --- | --- | --- |",
    ])
    for item in constants:
        lines.append(f"| `{item['name']}` | `{_cell(item['value'])}` | {_cell(item['comment'])} | `{item['source']}` |")
    lines.extend([
        "",
        "## Settings 环境变量（`backend/.env`）",
        "",
        "| 字段 | 环境变量 | 类型 | 必填 | 默认值 | 来源 |",
        "| --- | --- | --- | :-: | --- | --- |",
    ])
    for item in settings:
        lines.append(
            f"| `{item['name']}` | `{item['env']}` | `{_cell(item['type'])}` | "
            f"{'是' if item['required'] else '否'} | `{_cell(item['default'])}` | `{item['source']}` |"
        )
    lines.append("")
    lines.append(f".env.example 中声明的键：{', '.join(f'`{k}`' for k in env_example_keys())}")
    lines.append("")
    return "\n".join(lines)


def render_tests(tests: dict[str, Any]) -> str:
    lines = [
        "# 测试清单（由 pytest 收集结果生成）",
        "",
        HEADER_NOTE,
        "",
        "- 生成来源：`uv run pytest --collect-only -q`（当前自动收集范围，`pyproject.toml` 的 `testpaths = [\"backend/tests\"]`）",
        f"- 自动收集用例总数：{tests['count']}",
        "",
        "## 按文件统计",
        "",
        "| 测试文件 | 用例数 |",
        "| --- | ---: |",
    ]
    for file, tests_list in sorted(tests["by_file"].items()):
        lines.append(f"| `{file}` | {len(tests_list)} |")
    lines.extend([
        "",
        "## 用例节点清单",
        "",
    ])
    for file, tests_list in sorted(tests["by_file"].items()):
        lines.append(f"### `{file}`")
        lines.append("")
        for name in tests_list:
            lines.append(f"- `{name}`")
        lines.append("")
    if tests["manual_files"]:
        lines.extend([
            "## 默认收集之外的在线/手工测试文件",
            "",
            "这些文件不以 `test_` 命名，不会被 `pytest` 默认收集，需显式指定路径运行：",
            "",
        ])
        for item in tests["manual_files"]:
            lines.append(f"- `{item['file']}`：{', '.join(f'`{t}`' for t in item['tests'])}")
        lines.append("")
    return "\n".join(lines)


def gather_all() -> dict[str, Any]:
    constants, settings = collect_config()
    schemas = collect_schemas()
    orm = collect_orm()
    api = collect_api()
    tests = collect_tests()
    return {
        "errors": collect_errors(),
        "config_constants": constants,
        "config_settings": settings,
        "schemas": schemas,
        "orm": orm,
        "api": api,
        "tests": tests,
        "frontend": collect_frontend_types(),
        "frontend_parity": frontend_parity(),
    }
