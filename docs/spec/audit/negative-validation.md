# 防漂移校验负向验证记录

> 目的：证明 `backend/scripts/spec_check.py` 不是空跑——故意改动契约后检查确实失败，恢复后重新通过。
> 所有改动仅在验证过程中临时进行，验证后已还原（未改产品行为）。验证时间：2026-12-16。

## 基线正向校验

```bash
$ uv run python backend/scripts/spec_check.py
WARN  前端类型 Persona：字段 difficulty 后端为枚举，前端类型为 number
OK: 0 errors, 1 warning(s)
EXIT=0
```

（1 条 warn 是前端 `Persona.difficulty` 用 `number` 比后端 `Literal[1,2,3]` 宽，属于既有类型宽松；是否把 warn 升 error 见 `decisions.md` DEC-004（原 OPEN-008）。）

## 负向验证 1：修改错误码值

临时把 `backend/app/core/errors.py` 中 `REGISTRATION_CLOSED = 40302` 改为 `40309`，不改生成物，运行检查：

```text
=== NEGATIVE-1 error code 40302 -> 40309 ===
EXIT 1
ERROR docs/spec/generated/errors-config.md 与代码事实不一致（line 17: expected '| `REGISTRATION_CLOSED` | `40309` | 暂停公开注册 | `backend/app/core/errors.py:34` |' / actual '| `REGISTRATION_CLOSED` | `40302` | 暂停公开注册 | `backend/app/core/errors.py:34` |'）；请运行 uv run python backend/scripts/spec_gen.py 重新生成并检查契约变更
FAIL: 1 error(s), 1 warning(s)
```

结论：错误码漂移被 `generated/errors-config.md` 比对拦截（退出码 1）。

## 负向验证 2：给 Pydantic 模型新增字段（同时漏改前端类型与生成文档）

临时在 `backend/app/models/schemas.py` 的 `InterviewSummary` 中加 `source_len: int | None = None`，不改生成物与 `frontend/src/types/api.ts`，运行检查：

```text
=== NEGATIVE-2 add InterviewSummary.source_len ===
EXIT 1
ERROR docs/spec/generated/data.md 与代码事实不一致（line 262: expected '| `source_len` | `int \| None` | 否 | `null` | — |  |' / actual ''）；请运行 uv run python backend/scripts/spec_gen.py 重新生成并检查契约变更
ERROR 前端类型 InterviewSummary：前端缺少字段：source_len
FAIL: 2 error(s), 1 warning(s)
```

结论：数据契约（Pydantic schema）漂移与前端类型一致性问题同时被拦截（退出码 1）。

## 恢复后复验

```text
=== RESTORED CHECK ===
EXIT 0
OK: 0 errors, 1 warning(s)
```

`git diff` 中业务代码无残留改动；`spec_check.py` 可重复执行。
